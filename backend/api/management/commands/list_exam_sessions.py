"""
Comando de gestão: list_exam_sessions

Lista sessões de exame de nível — ids, estado, notas por componente,
nível certificado e se a sessão ainda está a impor o cooldown. Par de
list_progress_check_sessions; útil antes de flush_exam_sessions.

A coluna COOLDOWN ATÉ segue exam_recent_session_get: qualquer estado
excepto technical_failure, 7 dias a contar de created_at, por
(utilizador, nível). Só a mais recente de cada par bloqueia de facto.

Uso:
    python manage.py list_exam_sessions
    python manage.py list_exam_sessions --user testuser_c2
    python manage.py list_exam_sessions --level B1 --status completed
    python manage.py list_exam_sessions --blocking
"""
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from api.models import ExamSession

from ._data_commands_shared import fmt_dt, fmt_score, normalize_level, normalize_variant, print_table

# Valores aceites em --status.
STATUSES = [key for key, _ in ExamSession.STATUS_CHOICES]

# Espelha o valor fixo em selectors/exam/exam.py:exam_recent_session_get
# (timedelta(days=7)) — lá não existe constante exportável.
EXAM_COOLDOWN_DAYS = 7


class Command(BaseCommand):
    """
    Lista sessões de exame de nível com o estado, as notas por componente,
    o nível certificado e até quando cada uma impõe o cooldown.
    """
    help = "Lista sessões de exame de nível (estado, notas, certificação, cooldown)"

    def add_arguments(self, parser):
        """Filtros --user/--level/--variant/--status, --blocking e --limit."""
        parser.add_argument("--user", default=None, help="Filtrar por username")
        parser.add_argument("--level", default=None, help="Filtrar por nível tentado (ex: C2)")
        parser.add_argument("--variant", default=None, help="Filtrar por variante (uk/us)")
        parser.add_argument("--status", default=None, choices=STATUSES, help="Filtrar por status")
        parser.add_argument(
            "--blocking", action="store_true",
            help="Só as sessões que estão neste momento a impor cooldown",
        )
        parser.add_argument("--limit", type=int, default=50, help="Máximo de linhas (default: 50)")

    def handle(self, *args, **options):
        """Lista as sessões mais recentes primeiro e calcula, para cada uma, se ainda impõe cooldown."""
        qs = ExamSession.objects.select_related("user")
        if options["user"]:
            qs = qs.filter(user__username=options["user"])
        level = normalize_level(options["level"])
        if level:
            qs = qs.filter(level=level)
        variant = normalize_variant(options["variant"])
        if variant:
            qs = qs.filter(variant=variant)
        if options["status"]:
            qs = qs.filter(status=options["status"])

        now = timezone.now()
        window = timedelta(days=EXAM_COOLDOWN_DAYS)
        qs = qs.order_by("-created_at")
        total = qs.count()

        seen_keys: set[tuple] = set()
        rows = []
        for s in qs.iterator():
            key = (s.user_id, s.level)
            counts_for_cooldown = s.status != "technical_failure" and s.created_at >= now - window
            is_latest = counts_for_cooldown and key not in seen_keys
            if counts_for_cooldown:
                seen_keys.add(key)

            if options["blocking"] and not is_latest:
                continue
            if is_latest:
                cooldown = fmt_dt(s.created_at + window)
            elif counts_for_cooldown:
                cooldown = "(substituída)"
            else:
                cooldown = "—"

            completed = s.status == "completed"
            rows.append([
                s.id, s.user.username, s.level, s.variant, s.status,
                fmt_score(s.reading_score), fmt_score(s.use_of_english_score),
                fmt_score(s.writing_score), fmt_score(s.listening_score), fmt_score(s.speaking_score),
                f"{s.percentage():.1f}" if completed else "—",
                (s.certified_level or "nenhum") if completed else "—",
                s.current_module if s.status == "in_progress" else "",
                fmt_dt(s.created_at), cooldown,
            ])
            if len(rows) >= options["limit"]:
                break

        if not rows:
            self.stdout.write(self.style.WARNING("Nenhuma sessão de exame encontrada."))
            return

        print_table(
            self,
            ["ID", "USER", "NÍVEL", "VAR", "STATUS", "R", "UoE", "W", "L", "S", "%",
             "CERTIFICADO", "MÓDULO", "INÍCIO", "COOLDOWN ATÉ"],
            rows,
        )
        suffix = "" if options["blocking"] else f" de {total}"
        self.stdout.write(f"\n{len(rows)}{suffix} sessão(ões) mostrada(s). Cooldown: {EXAM_COOLDOWN_DAYS} dias.")
