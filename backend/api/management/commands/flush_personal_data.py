"""
Comando de gestão: flush_personal_data

Tarefa periódica de retenção de dados pessoais. Apaga:
  - PasswordResetToken usados ou com mais de PASSWORD_RESET_TOKEN_LIFETIME;
  - EmailVerificationToken usados ou com mais de EMAIL_VERIFICATION_TOKEN_LIFETIME;
  - UserProfile.totp_secret de contas sem a verificação em dois passos activa;
  - registos de login do django-axes (com IP) mais antigos que --axes-days;
  - tokens JWT expirados da blacklist do simplejwt (comando flushexpiredtokens).

Não toca em conteúdo de aprendizagem (exames, progresso, gravações), que é
mantido enquanto a conta existir.

Pensado para correr uma vez por dia (cron ou tarefa agendada).

Uso:
    python manage.py flush_personal_data
    python manage.py flush_personal_data --axes-days 90
    python manage.py flush_personal_data --dry-run
"""
from __future__ import annotations

from datetime import timedelta

from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.utils import timezone

# Validade dos tokens, igual a is_valid() em models/account/auth_token.py.
PASSWORD_RESET_TOKEN_LIFETIME = timedelta(minutes=30)
EMAIL_VERIFICATION_TOKEN_LIFETIME = timedelta(hours=24)

# Modelos do django-axes com dados de login e o campo de data usado no corte.
AXES_MODELS = (
    ("axes.models", "AccessAttempt", "attempt_time"),
    ("axes.models", "AccessLog", "attempt_time"),
    ("axes.models", "AccessFailureLog", "attempt_time"),
)


class Command(BaseCommand):
    """
    Apaga os dados pessoais fora do prazo de retenção: tokens de
    autenticação usados ou expirados, segredos TOTP de activações
    abandonadas, registos de login do django-axes antigos e JWT expirados
    da blacklist.
    """
    help = "Apaga tokens de autenticação inválidos, segredos TOTP órfãos, logs de login antigos e JWT expirados"

    def add_arguments(self, parser):
        """--axes-days (retenção dos logs de login) e --dry-run."""
        parser.add_argument(
            "--axes-days", type=int, default=90,
            help="Apaga logs de login do django-axes com mais de N dias (default: 90)",
        )
        parser.add_argument("--dry-run", action="store_true", help="Só mostra quantos registos seriam apagados")

    def handle(self, *args, **options):
        """Corre as quatro limpezas por ordem."""
        dry_run = options["dry_run"]
        self._cleanup_auth_tokens(dry_run=dry_run)
        self._cleanup_orphan_totp_secrets(dry_run=dry_run)
        self._cleanup_axes_logs(dry_run=dry_run, days=options["axes_days"])
        self._cleanup_jwt_blacklist(dry_run=dry_run)

    def _cleanup_auth_tokens(self, *, dry_run: bool) -> None:
        """
        Apaga os tokens de reposição de password e de verificação de email
        que já não podem ser usados: marcados como usados ou fora do prazo.
        """
        from api.models import EmailVerificationToken, PasswordResetToken

        now = timezone.now()
        querysets = {
            "PasswordResetToken": (
                PasswordResetToken.objects.filter(created_at__lt=now - PASSWORD_RESET_TOKEN_LIFETIME)
                | PasswordResetToken.objects.filter(used=True)
            ),
            "EmailVerificationToken": (
                EmailVerificationToken.objects.filter(created_at__lt=now - EMAIL_VERIFICATION_TOKEN_LIFETIME)
                | EmailVerificationToken.objects.filter(used=True)
            ),
        }
        counts = {name: qs.count() for name, qs in querysets.items()}
        summary = ", ".join(f"{count} {name}" for name, count in counts.items())

        if dry_run:
            self.stdout.write(f"[dry-run] Apagaria {summary} (usados ou expirados)")
            return
        for qs in querysets.values():
            qs.delete()
        self.stdout.write(self.style.SUCCESS(f"✓ Apagados {summary} (usados ou expirados)"))

    def _cleanup_orphan_totp_secrets(self, *, dry_run: bool) -> None:
        """
        Limpa o segredo TOTP das contas sem a verificação em dois passos
        activa.

        SECURITY: o segredo é gravado por two_factor_setup_start (ver
        services/account/two_factor.py) no momento em que o QR code é
        mostrado, e só two_factor_disable o apaga. Quem comece a activação e
        desista — saltando o passo do primeiro acesso, carregando em cancelar
        nas definições, ou apenas fechando o separador — deixa-o gravado numa
        conta que entra só com a password.

        Limpar aqui, e não no acto de desistir, é o que cobre os três
        caminhos: só um deles fala com o servidor, e mesmo esse só limpa a
        intenção do registo (o Saltar faz PATCH /api/auth/me/
        {two_factor_requested: false}, em pages/onboarding/
        TwoFactorSetupStep.tsx). O cancelar das definições só mexe no estado
        do browser e não há endpoint que o receba. Não há perda para quem
        volte ao passo, porque o two_factor_setup_start substitui sempre o
        segredo anterior.
        """
        from api.models import UserProfile

        orphans = UserProfile.objects.filter(
            two_factor_enabled=False,
        ).exclude(totp_secret="")
        count = orphans.count()

        if dry_run:
            self.stdout.write(f"[dry-run] Limparia {count} segredo(s) TOTP de activações abandonadas")
            return
        # update() em vez de save(): a coluna encriptada passa pelo
        # get_prep_value do EncryptedCharField na mesma (models/fields.py), e o
        # updated_at do perfil fica como está — isto é arrumação, não uma
        # alteração de dados feita pelo aluno.
        orphans.update(totp_secret="")
        self.stdout.write(self.style.SUCCESS(
            f"✓ Limpos {count} segredo(s) TOTP de activações abandonadas"
        ))

    def _cleanup_axes_logs(self, *, dry_run: bool, days: int) -> None:
        """
        Apaga registos do django-axes anteriores a `days` dias.

        Um modelo que não exista na versão instalada é ignorado; um campo de
        data inexistente é reportado em stderr e esse modelo é saltado.
        """
        cutoff = timezone.now() - timedelta(days=days)
        deleted_total = 0

        for module_path, class_name, timestamp_field in AXES_MODELS:
            try:
                module = __import__(module_path, fromlist=[class_name])
                model = getattr(module, class_name)
            except (ImportError, AttributeError):
                continue

            old_records = model.objects.filter(**{f"{timestamp_field}__lt": cutoff})
            try:
                count = old_records.count()
            except Exception:  # noqa: BLE001 — FieldError com nomes de campo de outras versões do axes
                self.stderr.write(self.style.WARNING(
                    f"Não foi possível filtrar {module_path}.{class_name} por '{timestamp_field}' — saltado."
                ))
                continue

            if dry_run:
                self.stdout.write(f"[dry-run] Apagaria {count} registo(s) de {class_name}")
                continue
            old_records.delete()
            deleted_total += count

        if not dry_run:
            self.stdout.write(self.style.SUCCESS(
                f"✓ Apagados {deleted_total} registo(s) de login com mais de {days} dias"
            ))

    def _cleanup_jwt_blacklist(self, *, dry_run: bool) -> None:
        """Corre flushexpiredtokens do simplejwt; em dry-run só o indica."""
        if dry_run:
            self.stdout.write("[dry-run] Correria flushexpiredtokens (tokens JWT expirados)")
            return
        call_command("flushexpiredtokens", stdout=self.stdout, stderr=self.stderr)
