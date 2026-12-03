"""
Comando de gestão: flush_progress_check_sessions

Apaga sessões de Progress Check para facilitar testes em desenvolvimento.
Espelha flush_exam_sessions (mesmos filtros, mesmo default de só apagar
sessões in_progress).

Além das linhas de ProgressCheckSession, apaga também:
  - os ProgressCheckExam gerados para essas sessões (as FKs da sessão
    são SET_NULL, por isso ficavam órfãos para sempre);
  - as gravações encriptadas de Speaking em
    progress_check_recordings/<user_id>/<session_id>/ (sem modelo
    próprio, nenhum CASCADE as apanha). --keep-recordings para as manter.

ATENÇÃO — o que este comando NÃO desfaz:
  - COOLDOWN: progress_check_recent_session_get conta QUALQUER sessão dos
    últimos 2 dias excepto "technical_failure". Apagar só as in_progress
    (o default) não liberta o cooldown se houver uma completed/abandoned
    recente — usa --all, ou liga a flag progress_check_cooldown_bypassed.
  - PROGRESSO: um Progress Check APROVADO já avançou o UserProgress
    (progress_update com completed_unit). Apagar a sessão não recua a
    unidade — para isso, create_test_user_at_step.
  - BROWSER: o frontend guarda "anglobot_progress_check_session_started_
    <unit_code>" em sessionStorage. Com o separador aberto, um refresh
    ainda pode redireccionar — fecha o separador depois do flush.

Uso:
    python manage.py flush_progress_check_sessions
    python manage.py flush_progress_check_sessions --user joao
    python manage.py flush_progress_check_sessions --level A1 --unit unit_1 --variant uk
    python manage.py flush_progress_check_sessions --unit A1_U1 --all
    python manage.py flush_progress_check_sessions --status abandoned
    python manage.py flush_progress_check_sessions --all --keep-recordings
    python manage.py flush_progress_check_sessions --dry-run
    python manage.py flush_progress_check_sessions --confirm
"""
from django.core.management.base import BaseCommand

from api.models import ProgressCheckExam, ProgressCheckSession

from ._data_commands_shared import (
    PROGRESS_CHECK_RECORDINGS_ROOT,
    add_confirm_and_dry_run,
    ask_confirmation,
    delete_assessment_sessions,
    describe_session_deletion,
    normalize_level,
    normalize_variant,
    unit_lookup,
)

# Valores aceites em --status.
STATUSES = [key for key, _ in ProgressCheckSession.STATUS_CHOICES]


class Command(BaseCommand):
    """
    Apaga sessões de Progress Check, os ProgressCheckExam gerados para elas
    e as gravações de Speaking em storage.
    """
    help = "Apaga sessões de Progress Check (por defeito: só as in_progress)"

    def add_arguments(self, parser):
        """Filtros --user/--level/--unit/--variant/--status/--all, --keep-recordings, --dry-run e --confirm."""
        parser.add_argument("--user", default=None, help="Filtrar por username")
        parser.add_argument("--level", default=None, help="Filtrar por nível CEFR da unidade (ex: A1)")
        parser.add_argument(
            "--unit", default=None,
            help="Filtrar por unidade: 'unit_1' / '1' (ordem, combina com --level) ou código 'A1_U1'",
        )
        parser.add_argument("--variant", default=None, help="Filtrar por variante (uk/us)")
        parser.add_argument(
            "--status", default="in_progress", choices=STATUSES,
            help="Filtrar por status. Default: in_progress",
        )
        parser.add_argument(
            "--all", action="store_true",
            help="Ignora --status e apaga sessões em qualquer estado (necessário para libertar o cooldown)",
        )
        parser.add_argument(
            "--keep-recordings", action="store_true",
            help="Não apaga as gravações de Speaking em storage",
        )
        add_confirm_and_dry_run(parser)

    def handle(self, *args, **options):
        """Aplica os filtros, mostra o que vai ser apagado, pede confirmação e apaga sessões, exames gerados e gravações."""
        qs = ProgressCheckSession.objects.all()

        if not options["all"]:
            qs = qs.filter(status=options["status"])
        if options["user"]:
            qs = qs.filter(user__username=options["user"])
        level = normalize_level(options["level"])
        if level:
            qs = qs.filter(unit__level__code=level)
        qs = qs.filter(**unit_lookup(options["unit"]))
        variant = normalize_variant(options["variant"])
        if variant:
            qs = qs.filter(variant=variant)

        keep_recordings = options["keep_recordings"]
        preview = describe_session_deletion(
            qs, recordings_root=PROGRESS_CHECK_RECORDINGS_ROOT, keep_recordings=keep_recordings,
        )
        if preview["sessions"] == 0:
            self.stdout.write(self.style.WARNING("Nenhuma sessão encontrada com esses filtros."))
            return

        summary = [
            f"Sessões de Progress Check a apagar: {preview['sessions']}",
            f"ProgressCheckExam gerados a apagar: {preview['generated_exams']}",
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
            exam_model=ProgressCheckExam,
            recordings_root=PROGRESS_CHECK_RECORDINGS_ROOT,
            keep_recordings=keep_recordings,
        )
        self.stdout.write(self.style.SUCCESS(
            f"✓ {result['sessions']} sessão(ões), {result['generated_exams']} "
            f"ProgressCheckExam e {result['recordings']} gravação(ões) apagados."
        ))
        if not options["all"]:
            self.stdout.write(
                "Nota: sessões completed/abandoned recentes continuam a contar para o "
                "cooldown de 2 dias — usa --all para as apagar também."
            )
