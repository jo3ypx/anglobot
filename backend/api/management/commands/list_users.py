"""
Comando de gestão: list_users

Lista as contas de utilizador com o estado de onboarding e a posição no
roadmap.

Uso:
    python manage.py list_users
    python manage.py list_users --search test
    python manage.py list_users --superusers
"""
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db.models import Q

from ._data_commands_shared import fmt_dt, print_table

User = get_user_model()


class Command(BaseCommand):
    """
    Lista as contas de utilizador com o estado do onboarding e a posição
    no roadmap.
    """
    help = "Lista as contas de utilizador"

    def add_arguments(self, parser):
        """--search, --superusers e --limit."""
        parser.add_argument("--search", default=None, help="Filtra por parte do username ou do email")
        parser.add_argument("--superusers", action="store_true", help="Só superusers")
        parser.add_argument("--limit", type=int, default=100, help="Máximo de linhas (default: 100)")

    def handle(self, *args, **options):
        """Mostra uma linha por utilizador com perfil e progresso da variante activa."""
        from api.models import UserProgress

        users = User.objects.select_related("profile").order_by("id")
        if options["search"]:
            users = users.filter(Q(username__icontains=options["search"]) | Q(email__icontains=options["search"]))
        if options["superusers"]:
            users = users.filter(is_superuser=True)

        total = users.count()
        rows = []
        for user in users[: options["limit"]]:
            profile = getattr(user, "profile", None)
            variant = profile.active_variant if profile else ""
            progress = UserProgress.objects.filter(user=user, variant=variant).first() if profile else None
            rows.append([
                user.id, user.username, user.email,
                "sim" if user.is_superuser else "",
                "sim" if profile and profile.onboarding_completed else "não",
                variant,
                f"{progress.current_unit_code}/{progress.current_step_id}" if progress else "—",
                fmt_dt(user.last_login),
            ])

        if not rows:
            self.stdout.write(self.style.WARNING("Nenhum utilizador encontrado."))
            return
        print_table(self, ["ID", "USERNAME", "EMAIL", "SUPER", "ONBOARDING", "VAR", "POSIÇÃO", "ÚLTIMO LOGIN"], rows)
        self.stdout.write(f"\n{len(rows)} de {total} utilizador(es).")
