"""
Comando de gestão: create_test_user_at_step

Cria ou repõe um utilizador de teste com o onboarding concluído e colocado
numa posição concreta do roadmap: nível, unidade e step.

Estado de progresso gravado (UserProgress da variante escolhida):
  - as unidades anteriores do mesmo nível ficam em completed_units, com todos
    os seus steps e o progress_check em completed_steps (os níveis abaixo não
    entram: o roadmap começa no nível do placement);
  - na unidade actual, os steps antes do step escolhido ficam em
    completed_steps;
  - progress_checks e level_tests ficam vazios.

Com --complete-level, todas as unidades do nível ficam concluídas e o step
passa a "level_exam", pronto para o exame de nível. --all-levels cria um
utilizador assim por nível.

O comando não apaga actividade anterior de um utilizador reaproveitado
(conversas, sessões recentes que impõem cooldown, tentativas do Practice).
--reset-activity apaga-a, com a mesma lógica de flush_user_activity.

Com --two-factor a conta fica com a verificação em dois passos já activa, e o
comando imprime o segredo, o URI otpauth:// e os códigos de recuperação. Serve
para testar o 2º passo da entrada sem ter de o activar antes pelas definições.

Uso:
    python manage.py create_test_user_at_step
    python manage.py create_test_user_at_step --level B2 --unit B2_U1 --step reading
    python manage.py create_test_user_at_step --level A1 --unit A1_U1 --step progress_check
    python manage.py create_test_user_at_step --level C2 --complete-level
    python manage.py create_test_user_at_step --username tester --password secret123 --reset-activity
    python manage.py create_test_user_at_step --level C1 --complete-level --no-reset-password
    python manage.py create_test_user_at_step --two-factor
    python manage.py create_test_user_at_step --all-levels
    python manage.py create_test_user_at_step --all-levels --levels A1 A2 B1 --variant US
"""
from __future__ import annotations

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from ._test_user_shared import (
    DEFAULT_UNIT_STEPS,
    completed_step_keys,
    reset_user_activity,
    setup_test_user_account,
    unit_steps,
)

# Credenciais por omissão do utilizador de teste.
DEFAULT_USERNAME = "testuser"
DEFAULT_EMAIL = "testuser@anglobot.test"
DEFAULT_PASSWORD = "testpass123"

# Níveis CEFR, por ordem.
ALL_LEVELS = ["A1", "A2", "B1", "B2", "C1", "C2"]

# Posições aceites em --step: os steps de lição, o Progress Check da unidade
# e o exame de nível.
ALL_STEPS = [*DEFAULT_UNIT_STEPS, "progress_check", "level_exam"]

# Valores aceites em --native-language (UserProfile.NATIVE_LANGUAGE_CHOICES).
NATIVE_LANGUAGES = ["pt-PT", "pt-BR", "es"]


class Command(BaseCommand):
    """
    Cria ou repõe um utilizador de teste com o onboarding concluído e
    colocado num nível, unidade e step concretos do roadmap.
    """
    help = "Cria ou repõe um utilizador de teste numa posição do roadmap (ou um por nível com --all-levels)"

    def add_arguments(self, parser):
        """Credenciais, posição no roadmap, dados de perfil e modos --complete-level/--all-levels."""
        parser.add_argument("--username", default=DEFAULT_USERNAME)
        parser.add_argument("--email", default=DEFAULT_EMAIL)
        parser.add_argument("--password", default=DEFAULT_PASSWORD)
        parser.add_argument("--level", default="A1", choices=ALL_LEVELS, help="Nível (default: A1)")
        parser.add_argument("--variant", default="UK", choices=["UK", "US"], help="Variante (default: UK)")
        parser.add_argument(
            "--unit", default=None,
            help="Código da unidade (ex: B2_U1), tem de pertencer a --level. Default: primeira unidade do nível",
        )
        parser.add_argument("--step", default="lesson_intro", choices=ALL_STEPS, help="Step actual (default: lesson_intro)")
        parser.add_argument("--native-language", default="pt-PT", choices=NATIVE_LANGUAGES)
        parser.add_argument("--no-reset-password", action="store_true", help="Mantém a password de um utilizador existente")
        parser.add_argument("--display-name", default="Test User", help="Nome mostrado (ignorado com --all-levels)")
        parser.add_argument(
            "--complete-level", action="store_true",
            help="Marca o nível inteiro como concluído e coloca o utilizador no exame de nível",
        )
        parser.add_argument(
            "--reset-activity", action="store_true",
            help="Apaga conversas, sessões, gravações e tentativas anteriores do utilizador",
        )
        parser.add_argument(
            "--all-levels", action="store_true",
            help=(
                "Cria um utilizador por nível ('<prefixo>_<nível>'), cada um com o nível concluído. "
                "Ignora --username/--email/--unit/--step/--display-name/--level/--complete-level"
            ),
        )
        parser.add_argument("--levels", nargs="+", default=ALL_LEVELS, choices=ALL_LEVELS, help="Níveis de --all-levels")
        parser.add_argument("--username-prefix", default=DEFAULT_USERNAME, help="Prefixo dos usernames de --all-levels")
        parser.add_argument(
            "--two-factor", action="store_true",
            help=(
                "Deixa a conta com a verificação em dois passos já activa. Imprime o segredo "
                "e o URI otpauth:// para ler na aplicação de autenticação, e um lote de "
                "códigos de recuperação"
            ),
        )

    def handle(self, *args, **options):
        """Cria um utilizador, ou um por nível com --all-levels, e mostra o resumo."""
        common = {
            "password": options["password"],
            "variant": options["variant"],
            "native_language": options["native_language"],
            "no_reset_password": options["no_reset_password"],
            "reset_activity": options["reset_activity"],
            "two_factor": options["two_factor"],
        }
        if not options["all_levels"]:
            self._create_one(
                username=options["username"], email=options["email"], level_code=options["level"],
                unit_code=options["unit"], step_id=options["step"], display_name=options["display_name"],
                complete_level=options["complete_level"], **common,
            )
            return

        usernames = []
        for level_code in options["levels"]:
            username = f"{options['username_prefix']}_{level_code.lower()}"
            self._create_one(
                username=username, email=f"{username}@anglobot.test", level_code=level_code,
                unit_code=None, step_id="level_exam", display_name=f"Test {level_code}",
                complete_level=True, **common,
            )
            usernames.append((level_code, username))
            self.stdout.write("")

        password = "(sem alteração)" if options["no_reset_password"] else options["password"]
        self.stdout.write(self.style.SUCCESS("✓ Utilizadores prontos para o exame de nível:"))
        for level_code, username in usernames:
            self.stdout.write(f"  {level_code}: username='{username}'  password={password}")

    @transaction.atomic
    def _create_one(
        self, *, username, email, password, level_code, variant, unit_code, step_id,
        native_language, no_reset_password, display_name, complete_level, reset_activity,
        two_factor,
    ):
        """
        Cria ou repõe um utilizador e grava o seu UserProgress.

        Raises:
            CommandError: nível ou unidade inexistente/inactiva, unidade de outro
            nível, step que não existe na unidade, ou "level_exam" sem
            --complete-level.
        """
        from api.models import CurriculumLevel, CurriculumUnit, UserProgress

        if complete_level:
            step_id = "level_exam"
        elif step_id == "level_exam":
            raise CommandError("--step level_exam exige --complete-level")

        curriculum_level = CurriculumLevel.objects.filter(code=level_code, active=True).first()
        if not curriculum_level:
            raise CommandError(f"CurriculumLevel {level_code} não existe ou está inactivo — corre load_lessons")

        level_units = list(CurriculumUnit.objects.filter(level=curriculum_level, active=True).order_by("order"))
        if not level_units:
            raise CommandError(f"O nível {level_code} não tem unidades activas — corre load_lessons")

        if unit_code:
            current_unit = next((unit for unit in level_units if unit.code == unit_code), None)
            if current_unit is None:
                raise CommandError(f"A unidade {unit_code} não existe, está inactiva ou não pertence a {level_code}")
        else:
            current_unit = level_units[0]

        current_unit_steps = unit_steps(current_unit)
        if step_id in DEFAULT_UNIT_STEPS and step_id not in current_unit_steps:
            raise CommandError(
                f"A unidade {current_unit.code} não tem o step {step_id} (steps: {', '.join(current_unit_steps)})"
            )

        # Só as unidades deste nível: o roadmap começa no nível do placement e
        # os níveis abaixo não aparecem nem contam como concluídos
        # (selectors/curriculum:roadmap_floor_level).
        if complete_level:
            finished_units = list(level_units)
        else:
            finished_units = [u for u in level_units if u.order < current_unit.order]

        completed_steps: list[str] = []
        for unit in finished_units:
            completed_steps += completed_step_keys(unit, [*unit_steps(unit), "progress_check"])
        if not complete_level:
            if step_id == "progress_check":
                completed_steps += completed_step_keys(current_unit, current_unit_steps)
            else:
                completed_steps += completed_step_keys(
                    current_unit, current_unit_steps[:current_unit_steps.index(step_id)],
                )

        user, profile, bot_voice, created, interests_warning = setup_test_user_account(
            username=username, email=email, password=password, variant=variant,
            native_language=native_language, no_reset_password=no_reset_password,
            display_name=display_name,
        )
        self.stdout.write(
            self.style.SUCCESS(f"Utilizador '{username}' criado") if created
            else self.style.WARNING(f"Utilizador '{username}' já existia — actualizado")
        )
        if interests_warning:
            self.stdout.write(self.style.WARNING(f"  {interests_warning}"))
        if reset_activity:
            reset_user_activity(user)
            self.stdout.write("  Actividade anterior apagada")

        # Com --two-factor a conta fica no mesmo estado em que o fluxo de
        # activação a deixaria: segredo gravado (encriptado pelo campo),
        # códigos de recuperação em hash, e a intenção do registo já cumprida.
        # É o que permite correr os testes do 2º passo da entrada sem ter de
        # passar antes pelas definições do perfil.
        two_factor_secret = None
        two_factor_uri = None
        two_factor_codes: list[str] = []
        if two_factor:
            from django.contrib.auth.hashers import make_password

            from api.services.account.totp import (
                build_provisioning_uri, generate_backup_codes, generate_totp_secret,
            )

            two_factor_secret = generate_totp_secret()
            two_factor_codes = generate_backup_codes()
            two_factor_uri = build_provisioning_uri(two_factor_secret, username)
            profile.totp_secret = two_factor_secret
            profile.totp_backup_codes = [make_password(c) for c in two_factor_codes]
            profile.two_factor_enabled = True
            profile.two_factor_requested = False
            profile.save(update_fields=[
                "totp_secret", "totp_backup_codes",
                "two_factor_enabled", "two_factor_requested",
            ])

        progress, _ = UserProgress.objects.get_or_create(user=user, variant=variant)
        progress.placement_level = level_code
        progress.current_roadmap_level = level_code
        progress.current_level = curriculum_level
        progress.current_unit = current_unit
        progress.current_unit_code = current_unit.code
        progress.current_step_id = step_id
        progress.completed_units = [unit.code for unit in finished_units]
        progress.completed_steps = completed_steps
        progress.progress_checks = {}
        progress.level_tests = {}
        if not progress.bot_voice:
            progress.bot_voice = bot_voice
        progress.save()

        self.stdout.write(self.style.SUCCESS("✓ Utilizador de teste pronto"))
        self.stdout.write(f"  Username   : {username}")
        self.stdout.write(f"  Password   : {'(sem alteração)' if no_reset_password and not created else password}")
        self.stdout.write(f"  Email      : {email}")
        self.stdout.write(f"  Nível      : {level_code} ({variant})")
        self.stdout.write(f"  Unidade    : {current_unit.code} — {current_unit.title}")
        self.stdout.write(f"  Step       : {step_id}")
        self.stdout.write(f"  Unidades concluídas: {len(finished_units)}  |  steps concluídos: {len(completed_steps)}")
        self.stdout.write(f"  Interesses : {profile.interests}")
        self.stdout.write(f"  Voz do bot : {progress.bot_voice}")
        if two_factor:
            self.stdout.write(self.style.WARNING("  2FA        : activa"))
            self.stdout.write(f"    Segredo  : {two_factor_secret}")
            self.stdout.write(f"    URI      : {two_factor_uri}")
            self.stdout.write(f"    Códigos  : {', '.join(two_factor_codes)}")
            self.stdout.write(self.style.WARNING(
                "    Estes valores só aparecem aqui. Não os ponhas no relatório."
            ))
