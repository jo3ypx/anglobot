"""
Comando de gestão: list_progress_check_sessions

Lista sessões de Progress Check — para ver ids, estado, notas por
módulo e se a sessão ainda está a bloquear o cooldown, antes de decidir
o que apagar com flush_progress_check_sessions.

A coluna COOLDOWN ATÉ usa a mesma regra de
progress_check_recent_session_get: conta qualquer estado excepto
technical_failure, durante PROGRESS_CHECK_COOLDOWN_DAYS. Só a sessão
MAIS RECENTE de cada (utilizador, unidade, variante) é que bloqueia de
facto — as outras aparecem com "(substituída)".

Uso:
    python manage.py list_progress_check_sessions
    python manage.py list_progress_check_sessions --user testuser
    python manage.py list_progress_check_sessions --level A1 --unit unit_1 --status in_progress
    python manage.py list_progress_check_sessions --blocking
    python manage.py list_progress_check_sessions --limit 200
"""
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from api.models import ProgressCheckSession
from api.selectors.progress_check.progress_check import PROGRESS_CHECK_COOLDOWN_DAYS

from ._data_commands_shared import fmt_dt, fmt_score, normalize_level, normalize_variant, print_table, unit_lookup

# Valores aceites em --status.
STATUSES = [key for key, _ in ProgressCheckSession.STATUS_CHOICES]


class Command(BaseCommand):
    """
    Lista sessões de Progress Check com o estado, as notas por módulo e
    até quando cada uma impõe o cooldown.
    """
    help = "Lista sessões de Progress Check (estado, notas, cooldown)"

    def add_arguments(self, parser):
        """Filtros --user/--level/--unit/--variant/--status, --blocking e --limit."""
        parser.add_argument("--user", default=None, help="Filtrar por username")
        parser.add_argument("--level", default=None, help="Filtrar por nível (ex: A1)")
        parser.add_argument("--unit", default=None, help="'unit_1' / '1' (com --level) ou código 'A1_U1'")
        parser.add_argument("--variant", default=None, help="Filtrar por variante (uk/us)")
        parser.add_argument("--status", default=None, choices=STATUSES, help="Filtrar por status")
        parser.add_argument(
            "--blocking", action="store_true",
            help="Só as sessões que estão neste momento a impor cooldown",
        )
        parser.add_argument("--limit", type=int, default=50, help="Máximo de linhas (default: 50)")

    def handle(self, *args, **options):
        """Lista as sessões mais recentes primeiro e calcula, para cada uma, se ainda impõe cooldown."""
        qs = ProgressCheckSession.objects.select_related("user", "unit")
        if options["user"]:
            qs = qs.filter(user__username=options["user"])
        level = normalize_level(options["level"])
        if level:
            qs = qs.filter(unit__level__code=level)
        qs = qs.filter(**unit_lookup(options["unit"]))
        variant = normalize_variant(options["variant"])
        if variant:
            qs = qs.filter(variant=variant)
        if options["status"]:
            qs = qs.filter(status=options["status"])

        now = timezone.now()
        window = timedelta(days=PROGRESS_CHECK_COOLDOWN_DAYS)
        qs = qs.order_by("-started_at")

        seen_keys: set[tuple] = set()
        rows = []
        total = qs.count()
        for s in qs.iterator():
            key = (s.user_id, s.unit_id, s.variant)
            counts_for_cooldown = s.status != "technical_failure" and s.started_at >= now - window
            is_latest = counts_for_cooldown and key not in seen_keys
            if counts_for_cooldown:
                seen_keys.add(key)

            if options["blocking"] and not is_latest:
                continue
            if is_latest:
                cooldown = fmt_dt(s.started_at + window)
            elif counts_for_cooldown:
                cooldown = "(substituída)"
            else:
                cooldown = "—"

            rows.append([
                s.id, s.user.username, s.unit.code, s.variant, s.status,
                fmt_score(s.listening_score), fmt_score(s.reading_use_of_english_score),
                fmt_score(s.writing_score), fmt_score(s.speaking_score),
                fmt_score(s.score) if s.status == "completed" else "—",
                ("sim" if s.passed else "não") if s.status == "completed" else "—",
                s.current_module if s.status == "in_progress" else "",
                fmt_dt(s.started_at), cooldown,
            ])
            if len(rows) >= options["limit"]:
                break

        if not rows:
            self.stdout.write(self.style.WARNING("Nenhuma sessão de Progress Check encontrada."))
            return

        print_table(
            self,
            ["ID", "USER", "UNIT", "VAR", "STATUS", "L", "R&UoE", "W", "S", "TOTAL",
             "PASSOU", "MÓDULO", "INÍCIO", "COOLDOWN ATÉ"],
            rows,
        )
        shown = len(rows)
        suffix = "" if options["blocking"] else f" de {total}"
        self.stdout.write(f"\n{shown}{suffix} sessão(ões) mostrada(s). Cooldown: {PROGRESS_CHECK_COOLDOWN_DAYS} dias.")
