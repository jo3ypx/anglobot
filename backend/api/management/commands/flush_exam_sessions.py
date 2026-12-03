"""
Comando de gestão: flush_exam_sessions

Apaga sessões de exame de nível para facilitar testes em desenvolvimento.
Por omissão só apaga sessões in_progress.

Além das linhas de ExamSession, apaga:
  - os Exam gerados para essas sessões (as FKs da sessão são SET_NULL, por
    isso ficariam órfãos);
  - as gravações encriptadas de Speaking em exam_recordings/<user_id>/<session_id>/.
    --keep-recordings mantém os ficheiros.

O que não é desfeito:
  - COOLDOWN: exam_recent_session_get conta qualquer sessão dos últimos 7
    dias excepto technical_failure. Apagar só as in_progress não liberta o
    cooldown se houver uma completed/abandoned recente — usa --all, ou a flag
    exam_cooldown_bypassed.
  - PROGRESSO: um exame aprovado já actualizou UserProgress.level_tests e o
    nível actual.

Uso:
    python manage.py flush_exam_sessions
    python manage.py flush_exam_sessions --user joao
    python manage.py flush_exam_sessions --level C2 --variant uk
    python manage.py flush_exam_sessions --status completed
    python manage.py flush_exam_sessions --all
    python manage.py flush_exam_sessions --all --keep-recordings
    python manage.py flush_exam_sessions --dry-run
    python manage.py flush_exam_sessions --confirm
"""
from django.core.management.base import BaseCommand

from api.models import Exam, ExamSession

from ._data_commands_shared import (
    EXAM_RECORDINGS_ROOT,
    add_confirm_and_dry_run,
    ask_confirmation,
    delete_assessment_sessions,
    describe_session_deletion,
    normalize_level,
    normalize_variant,
)

# Valores aceites em --status.
STATUSES = [key for key, _ in ExamSession.STATUS_CHOICES]


class Command(BaseCommand):
    """
    Apaga sessões de exame de nível, os Exam gerados para elas e as
    gravações de Speaking em storage.
    """
    help = "Apaga sessões de exame (por defeito: todas as sessões in_progress)"

    def add_arguments(self, parser):
        """Filtros --user/--level/--variant/--status/--all, --keep-recordings, --dry-run e --confirm."""
        parser.add_argument("--user", default=None, help="Filtrar por username")
        parser.add_argument("--level", default=None, help="Filtrar por nível CEFR (ex: C2)")
        parser.add_argument("--variant", default=None, help="Filtrar por variante (uk/us)")
        parser.add_argument(
            "--status", default="in_progress", choices=STATUSES,
            help="Filtrar por status. Default: in_progress",
        )
        parser.add_argument(
            "--all", action="store_true",
            help="Apagar todas as sessões independentemente do status (necessário para libertar o cooldown)",
        )
        parser.add_argument(
            "--keep-recordings", action="store_true",
            help="Não apaga as gravações de Speaking em storage",
        )
        add_confirm_and_dry_run(parser)

    def handle(self, *args, **options):
        """Aplica os filtros, mostra o que vai ser apagado, pede confirmação e apaga sessões, exames gerados e gravações."""
        qs = ExamSession.objects.all()

        if not options["all"]:
            qs = qs.filter(status=options["status"])
        if options["user"]:
            qs = qs.filter(user__username=options["user"])
        level = normalize_level(options["level"])
        if level:
            qs = qs.filter(level=level)
        variant = normalize_variant(options["variant"])
        if variant:
            qs = qs.filter(variant=variant)

        keep_recordings = options["keep_recordings"]
        preview = describe_session_deletion(
            qs, recordings_root=EXAM_RECORDINGS_ROOT, keep_recordings=keep_recordings,
        )
        if preview["sessions"] == 0:
            self.stdout.write(self.style.WARNING("Nenhuma sessão encontrada com esses filtros."))
            return

        summary = [
            f"Sessões de exame a apagar: {preview['sessions']}",
            f"Exam gerados a apagar: {preview['generated_exams']}",
            (
                "Gravações de Speaking: mantidas (--keep-recordings)"
                if keep_recordings
                else f"Ficheiros de gravação a apagar: {preview['recordings']}"
            ),
        ]

        if options["dry_run"]:
            for line in summary:
                self.stdout.write(f"[dry-run] {line}")
            return

        if not ask_confirmation(self, summary_lines=summary, options=options):
            return

        result = delete_assessment_sessions(
            qs,
            exam_model=Exam,
            recordings_root=EXAM_RECORDINGS_ROOT,
            keep_recordings=keep_recordings,
        )
        self.stdout.write(self.style.SUCCESS(
            f"✓ {result['sessions']} sessão(ões), {result['generated_exams']} Exam "
            f"e {result['recordings']} gravação(ões) apagados."
        ))
        if not options["all"]:
            self.stdout.write(
                "Nota: sessões completed/abandoned recentes continuam a contar para o "
                "cooldown de 7 dias — usa --all para as apagar também."
            )
