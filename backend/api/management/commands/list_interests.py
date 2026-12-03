"""
Comando de gestão: list_interests

Lista os interesses do catálogo de onboarding (Interest) e quantos
perfis escolheram cada um.

Uso:
    python manage.py list_interests
    python manage.py list_interests --all      inclui os inactivos
"""
from django.core.management.base import BaseCommand

from ._data_commands_shared import print_table


class Command(BaseCommand):
    """
    Lista os Interest do catálogo de onboarding e quantos perfis
    escolheram cada um.
    """
    help = "Lista os interesses do catálogo de onboarding"

    def add_arguments(self, parser):
        """--all inclui interesses inactivos."""
        parser.add_argument("--all", action="store_true", help="Inclui interesses inactivos")

    def handle(self, *args, **options):
        """Uma linha por interesse; a contagem de perfis vem de UserProfile.interests (lista de slugs)."""
        from api.models import Interest, UserProfile

        interests = Interest.objects.all() if options["all"] else Interest.objects.filter(active=True)
        interests = list(interests.order_by("order", "slug"))
        if not interests:
            self.stdout.write(self.style.WARNING("Nenhum interesse encontrado."))
            return

        usage: dict[str, int] = {}
        for slugs in UserProfile.objects.values_list("interests", flat=True):
            for slug in slugs or []:
                usage[slug] = usage.get(slug, 0) + 1

        print_table(
            self,
            ["ID", "SLUG", "LABEL", "ICON", "ORDER", "ESTADO", "PERFIS"],
            [[i.pk, i.slug, i.label, i.icon, i.order, "activo" if i.active else "inactivo", usage.get(i.slug, 0)]
             for i in interests],
        )
        self.stdout.write(f"\nTotal: {len(interests)} interesse(s).")
