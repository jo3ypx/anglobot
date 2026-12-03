"""
Comando de gestão: list_feature_flags

Lista as feature flags com o valor gravado na BD e o valor efectivo que a
aplicação usa (get_feature_flags), incluindo a regra de
EXAM_GUARD_TOGGLE_ALLOWED para as flags protegidas.

get_feature_flags cria as linhas em falta das flags conhecidas, tal como
acontece no primeiro pedido ao endpoint.

Uso:
    python manage.py list_feature_flags
"""
from django.conf import settings
from django.core.management.base import BaseCommand

from ._data_commands_shared import fmt_dt, print_table


class Command(BaseCommand):
    """
    Lista as feature flags com o valor gravado na base de dados e o valor
    efectivo que a aplicação usa.
    """
    help = "Lista as feature flags (valor gravado e valor efectivo)"

    def handle(self, *args, **options):
        """Uma linha por flag na BD, marcando as desconhecidas pelo código e as protegidas."""
        from api.models import FeatureFlag
        from api.selectors.system.feature_flags import GUARDED_BY_MASTER_SWITCH, KNOWN_FLAGS, get_feature_flags

        effective = get_feature_flags()
        rows = []
        for flag in FeatureFlag.objects.order_by("key"):
            rows.append([
                flag.key,
                "sim" if flag.enabled else "não",
                fmt_dt(flag.enabled_until),
                ("sim" if effective[flag.key] else "não") if flag.key in effective else "—",
                "sim" if flag.key in GUARDED_BY_MASTER_SWITCH else "",
                "" if flag.key in KNOWN_FLAGS else "não usada no código",
            ])
        print_table(self, ["KEY", "ENABLED", "ATÉ", "EFECTIVO", "PROTEGIDA", "NOTA"], rows)
        self.stdout.write(f"\nEXAM_GUARD_TOGGLE_ALLOWED = {settings.EXAM_GUARD_TOGGLE_ALLOWED}")
