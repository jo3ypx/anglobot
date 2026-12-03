"""
Comando de gestão: create_test_user_from_placement

Cria ou repõe um utilizador de teste no estado em que fica logo a seguir ao
teste de nivelamento: colocado num nível, com a primeira unidade desse nível
como unidade actual (step lesson_intro) e nada feito dentro do nível.

Nada fica em completed_units: o roadmap começa no nível do placement, sem
completed_steps — a mesma regra do fim de onboarding real
(services/user/user_progress.py:progress_init). O onboarding fica
preenchido com dados reais (ver _test_user_shared.py).

Para colocar o utilizador noutra unidade, noutro step ou com o nível
concluído, usa create_test_user_at_step.

--reset-activity apaga a actividade anterior de um utilizador reaproveitado
(mesma lógica de flush_user_activity).

Uso:
    python manage.py create_test_user_from_placement --level B1
    python manage.py create_test_user_from_placement --level C1 --variant US --username tester
    python manage.py create_test_user_from_placement --all-levels
    python manage.py create_test_user_from_placement --all-levels --levels B1 B2 C1 --no-reset-password
"""
from __future__ import annotations

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from ._test_user_shared import reset_user_activity, setup_test_user_account

# Credenciais por omissão.
DEFAULT_USERNAME = "placeduser"
DEFAULT_EMAIL = "placeduser@anglobot.test"
DEFAULT_PASSWORD = "testpass123"

# Níveis CEFR, por ordem.
ALL_LEVELS = ["A1", "A2", "B1", "B2", "C1", "C2"]

# Valores aceites em --native-language (UserProfile.NATIVE_LANGUAGE_CHOICES).
NATIVE_LANGUAGES = ["pt-PT", "pt-BR", "es"]


class Command(BaseCommand):
    """
    Cria ou repõe um utilizador de teste no estado imediatamente a seguir
    ao teste de nivelamento: colocado num nível, na primeira unidade, sem
    nada feito dentro do nível.
    """
    help = "Cria ou repõe um utilizador de teste acabado de ser colocado num nível pelo placement"

    def add_arguments(self, parser):
        """Credenciais, nível, dados de perfil e modo --all-levels."""
        parser.add_argument("--username", default=DEFAULT_USERNAME)
        parser.add_argument("--email", default=DEFAULT_EMAIL)
        parser.add_argument("--password", default=DEFAULT_PASSWORD)
        parser.add_argument("--level", default="A1", choices=ALL_LEVELS, help="Nível atribuído (default: A1)")
        parser.add_argument("--variant", default="UK", choices=["UK", "US"], help="Variante (default: UK)")
        parser.add_argument("--native-language", default="pt-PT", choices=NATIVE_LANGUAGES)
        parser.add_argument("--no-reset-password", action="store_true", help="Mantém a password de um utilizador existente")
        parser.add_argument("--display-name", default="Test User", help="Nome mostrado (ignorado com --all-levels)")
        parser.add_argument(
            "--reset-activity", action="store_true",
            help="Apaga conversas, sessões, gravações e tentativas anteriores do utilizador",
        )
        parser.add_argument(
            "--all-levels", action="store_true",
            help="Cria um utilizador por nível ('<prefixo>_<nível>'). Ignora --username/--email/--display-name/--level",
        )
        parser.add_argument("--levels", nargs="+", default=ALL_LEVELS, choices=ALL_LEVELS, help="Níveis de --all-levels")
        parser.add_argument("--username-prefix", default=DEFAULT_USERNAME, help="Prefixo dos usernames de --all-levels")

    def handle(self, *args, **options):
        """Cria um utilizador, ou um por nível com --all-levels, e mostra o resumo."""
        common = {
            "password": options["password"],
            "variant": options["variant"],
            "native_language": options["native_language"],
            "no_reset_password": options["no_reset_password"],
            "reset_activity": options["reset_activity"],
        }
        if not options["all_levels"]:
            self._create_one(
                username=options["username"], email=options["email"], level_code=options["level"],
                display_name=options["display_name"], **common,
            )
            return

        usernames = []
        for level_code in options["levels"]:
            username = f"{options['username_prefix']}_{level_code.lower()}"
            self._create_one(
                username=username, email=f"{username}@anglobot.test", level_code=level_code,
                display_name=f"Placed {level_code}", **common,
            )
            usernames.append((level_code, username))
            self.stdout.write("")

        password = "(sem alteração)" if options["no_reset_password"] else options["password"]
        self.stdout.write(self.style.SUCCESS("✓ Utilizadores recém-colocados pelo placement:"))
        for level_code, username in usernames:
            self.stdout.write(f"  {level_code}: username='{username}'  password={password}")

    @transaction.atomic
    def _create_one(
        self, *, username, email, password, level_code, variant,
        native_language, no_reset_password, display_name, reset_activity,
    ):
        """
        Cria ou repõe um utilizador e grava o UserProgress de pós-placement.

        Raises:
            CommandError: nível inexistente/inactivo ou sem unidades activas.
        """
        from api.models import CurriculumLevel, CurriculumUnit, UserProgress

        curriculum_level = CurriculumLevel.objects.filter(code=level_code, active=True).first()
        if not curriculum_level:
            raise CommandError(f"CurriculumLevel {level_code} não existe ou está inactivo — corre load_lessons")
        first_unit = CurriculumUnit.objects.filter(level=curriculum_level, active=True).order_by("order").first()
        if not first_unit:
            raise CommandError(f"O nível {level_code} não tem unidades activas — corre load_lessons")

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

        progress, _ = UserProgress.objects.get_or_create(user=user, variant=variant)
        progress.placement_level = level_code
        progress.current_roadmap_level = level_code
        progress.current_level = curriculum_level
        progress.current_unit = first_unit
        progress.current_unit_code = first_unit.code
        progress.current_step_id = "lesson_intro"
        # Como no fim do onboarding real (services/user/user_progress:
        # progress_init): nada concluído, e o roadmap começa neste nível.
        progress.completed_units = []
        progress.completed_steps = []
        progress.progress_checks = {}
        progress.level_tests = {}
        if not progress.bot_voice:
            progress.bot_voice = bot_voice
        progress.save()

        self.stdout.write(self.style.SUCCESS("✓ Utilizador de teste pronto (acabado de colocar)"))
        self.stdout.write(f"  Username   : {username}")
        self.stdout.write(f"  Password   : {'(sem alteração)' if no_reset_password and not created else password}")
        self.stdout.write(f"  Email      : {email}")
        self.stdout.write(f"  Nível      : {level_code} ({variant}) — unidade actual {first_unit.code}")
        self.stdout.write(f"  Interesses : {profile.interests}")
        self.stdout.write(f"  Voz do bot : {progress.bot_voice}")
