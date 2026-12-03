"""
Comando de gestão: flush_orphan_exams

Apaga Exam e ProgressCheckExam órfãos: gerados por
Exam/ProgressCheckExam.objects.generate() mas já sem nenhuma sessão ligada.

As 4 FKs de ExamSession/ProgressCheckSession para os exames gerados são
SET_NULL, por isso apagar uma sessão por outra via que não
flush_exam_sessions/flush_progress_check_sessions (flush_users, apagar no
admin, simulate_kpi_data --clear) deixa o exame para trás. Um exame sem
sessão não é usado por nenhuma parte da aplicação.

Só considera exames criados há mais de --min-age-minutes (default 60): o
início de uma sessão cria o exame e só depois grava a FK, por isso um exame
acabado de criar pode estar momentaneamente sem sessão.

Uso:
    python manage.py flush_orphan_exams
    python manage.py flush_orphan_exams --only exam
    python manage.py flush_orphan_exams --only progress_check
    python manage.py flush_orphan_exams --min-age-minutes 0 --dry-run
"""
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from api.models import Exam, ProgressCheckExam

from ._data_commands_shared import add_confirm_and_dry_run, ask_confirmation

# related_name das 4 FKs (iguais nos dois modelos de sessão — ver
# models/exam/session.py e models/progress_check/session.py).
SESSION_RELATIONS = (
    "listening_sessions", "reading_use_of_english_sessions", "writing_sessions", "speaking_sessions",
)
# Valor de --only → (nome para mensagens, modelo).
TARGETS = {"exam": ("Exam", Exam), "progress_check": ("ProgressCheckExam", ProgressCheckExam)}


def orphan_queryset(model, *, min_age_minutes: int):
    """Exames de `model` sem nenhuma sessão ligada e criados há mais de `min_age_minutes` minutos."""
    cutoff = timezone.now() - timedelta(minutes=min_age_minutes)
    return model.objects.filter(
        created_at__lt=cutoff,
        **{f"{rel}__isnull": True for rel in SESSION_RELATIONS},
    )


class Command(BaseCommand):
    """
    Apaga Exam e ProgressCheckExam que já não estão ligados a nenhuma
    sessão e foram criados há mais tempo do que --min-age-minutes.
    """
    help = "Apaga Exam/ProgressCheckExam gerados que já não pertencem a nenhuma sessão"

    def add_arguments(self, parser):
        """--only, --min-age-minutes, --dry-run e --confirm."""
        parser.add_argument("--only", choices=list(TARGETS), default=None, help="Limitar a um dos dois tipos")
        parser.add_argument(
            "--min-age-minutes", type=int, default=60,
            help="Só exames criados há mais de N minutos (default: 60)",
        )
        add_confirm_and_dry_run(parser)

    def handle(self, *args, **options):
        """Conta os órfãos de cada tipo, pede confirmação e apaga."""
        keys = [options["only"]] if options["only"] else list(TARGETS)
        querysets = {
            key: orphan_queryset(TARGETS[key][1], min_age_minutes=options["min_age_minutes"])
            for key in keys
        }
        counts = {key: qs.distinct().count() for key, qs in querysets.items()}

        if not any(counts.values()):
            self.stdout.write(self.style.SUCCESS("Nenhum exame órfão encontrado."))
            return

        summary = [f"{TARGETS[key][0]} órfãos a apagar: {counts[key]}" for key in keys]

        if options["dry_run"]:
            for line in summary:
                self.stdout.write(f"[dry-run] {line}")
            return

        if not ask_confirmation(self, summary_lines=summary, options=options):
            return

        for key, qs in querysets.items():
            ids = list(qs.values_list("id", flat=True).distinct())
            TARGETS[key][1].objects.filter(id__in=ids).delete()
        self.stdout.write(self.style.SUCCESS(
            "✓ " + ", ".join(f"{counts[k]} {TARGETS[k][0]}" for k in keys) + " apagados."
        ))
