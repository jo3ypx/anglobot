"""
Comando de gestão: unblock_chat

Levanta o bloqueio de conversas de uma ou mais contas, escrito em
FreeTalkModeration por services/moderation/strikes.py.

Para que serve: à 3.ª ofensa de linguagem nas últimas 24 horas a conta fica
bloqueada durante uma hora (BLOCK_MINUTES), e o bloqueio fecha cinco
actividades — um step do roadmap, uma aula de exercícios do Practice, o free
talk, o exame de nível e o Progress Check —, porque a contagem é da conta e não
da conversa. Durante os testes isso obriga a esperar a hora ou a mexer na base
de dados à mão; este comando faz o mesmo em condições.

O que limpa, por omissão:
  blocked_until      o bloqueio em vigor
  warnings           os avisos ainda válidos
  meaning_asked_at   a primeira pergunta sobre o significado de um palavrão

Com --keep-warnings limpa só o blocked_until. Nota que uma conta já bloqueada
tem a lista de avisos vazia: o strikes.py limpa-a quando aplica o bloqueio. Os
avisos só existem em contas que vão em 1 ou 2 ofensas, ainda sem bloqueio — e
nessas a opção faz diferença, porque a ofensa seguinte volta a bloquear.

NUNCA mexe em: User, UserProfile, UserProgress, conversas, nem apaga linhas —
só repõe a zero os campos da moderação. Corre com DEBUG=False: levantar um
bloqueio é uma acção de suporte legítima, ao contrário dos comandos que
fabricam dados.

Uso:
    python manage.py unblock_chat --user testuser
    python manage.py unblock_chat --user testuser_a1 testuser_b2
    python manage.py unblock_chat --user testuser --keep-warnings
    python manage.py unblock_chat --all-users --dry-run
    python manage.py unblock_chat --all-users --confirm
"""
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from api.models import FreeTalkModeration

from ._data_commands_shared import add_confirm_and_dry_run, ask_confirmation

User = get_user_model()


def _describe(row, now) -> str:
    """Uma linha a dizer o estado de moderação da conta: bloqueio e avisos."""
    if row.blocked_until and row.blocked_until > now:
        falta = int((row.blocked_until - now).total_seconds() // 60)
        estado = f"bloqueada até {row.blocked_until:%Y-%m-%d %H:%M:%S} (faltam {falta} min)"
    elif row.blocked_until:
        estado = f"bloqueio já expirado em {row.blocked_until:%Y-%m-%d %H:%M:%S}"
    else:
        estado = "sem bloqueio"
    avisos = len(row.warnings or [])
    sufixo = "" if row.meaning_asked_at is None else ", pergunta de significado usada"
    return f"{row.user.username}: {estado}, {avisos} aviso(s){sufixo}"


class Command(BaseCommand):
    """Levanta o bloqueio de conversas de uma ou mais contas e limpa os avisos."""

    help = "Levanta o bloqueio de conversas (FreeTalkModeration) de uma ou mais contas"

    def add_arguments(self, parser):
        """--user ou --all-users, --keep-warnings, e os --dry-run/--confirm comuns."""
        who = parser.add_mutually_exclusive_group(required=True)
        who.add_argument("--user", nargs="+", default=None, help="Um ou mais usernames")
        who.add_argument(
            "--all-users", action="store_true",
            help="Todas as contas não-superuser com estado de moderação",
        )
        parser.add_argument(
            "--keep-warnings", action="store_true",
            help="Levanta só o bloqueio e mantém os avisos ainda válidos",
        )
        add_confirm_and_dry_run(parser)

    def handle(self, *args, **options):
        """Resolve as contas, mostra o estado, pede confirmação e limpa a moderação."""
        now = timezone.now()

        if options["all_users"]:
            users = list(User.objects.filter(is_superuser=False))
        else:
            pedidos = options["user"]
            users = list(User.objects.filter(username__in=pedidos))
            em_falta = sorted(set(pedidos) - {u.username for u in users})
            if em_falta:
                raise CommandError(
                    f"Não existe nenhuma conta com o username: {', '.join(em_falta)}."
                )

        rows = list(
            FreeTalkModeration.objects
            .filter(user__in=users)
            .select_related("user")
            .order_by("user__username")
        )
        por_limpar = [
            row for row in rows
            if row.blocked_until is not None
            or row.warnings
            or row.meaning_asked_at is not None
        ]

        if not por_limpar:
            self.stdout.write("Nada a fazer: nenhuma destas contas tem bloqueio nem avisos.")
            return

        campos = ["blocked_until"] if options["keep_warnings"] else [
            "blocked_until", "warnings", "meaning_asked_at",
        ]
        self.stdout.write(f"Contas com estado de moderação ({len(por_limpar)}):")
        for row in por_limpar:
            self.stdout.write(f"  {_describe(row, now)}")
        self.stdout.write(f"Campos a repor: {', '.join(campos)}")

        if options["dry_run"]:
            self.stdout.write(self.style.WARNING("--dry-run: nada foi alterado."))
            return

        if not ask_confirmation(
            self,
            summary_lines=[f"Vai levantar o bloqueio de {len(por_limpar)} conta(s)."],
            options=options,
        ):
            return

        with transaction.atomic():
            for row in por_limpar:
                row.blocked_until = None
                if not options["keep_warnings"]:
                    row.warnings = []
                    row.meaning_asked_at = None
                row.save(update_fields=[*campos, "updated_at"])

        self.stdout.write(self.style.SUCCESS(f"✓ {len(por_limpar)} conta(s) desbloqueada(s)"))
        if options["keep_warnings"]:
            self.stdout.write(
                "  Os avisos ficaram: a ofensa seguinte dentro das 24 horas volta a bloquear."
            )
