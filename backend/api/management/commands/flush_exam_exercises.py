"""
Comando de gestão: flush_exam_exercises

Apaga ExamExercise da base de dados — equivalente standalone de
`load_exam_exercises --flush`, mas com confirmação, --dry-run e filtros
mais finos (--part/--option), para limpar sem reimportar logo a seguir.

Só mexe na BD: as fixtures em fixtures/dashboard/roadmap/level_exam/
(TXT, áudio, imagens) são a fonte de verdade e nunca são tocadas.

Efeitos colaterais a ter em conta:
  - Os Exam já gerados perdem as ligações M2M a estes exercícios. Uma
    sessão in_progress que os esteja a usar fica sem conteúdo para
    pontuar — o comando conta-as e avisa. Apaga-as antes com
    `flush_exam_sessions`.
  - O histórico de "opções já vistas" (exam_exclude_numbers_build lê
    exam.exercises) perde-se para as sessões passadas: depois de
    reimportar, qualquer opção pode voltar a sair a qualquer utilizador.

Uso:
    python manage.py flush_exam_exercises
    python manage.py flush_exam_exercises --level C2
    python manage.py flush_exam_exercises --level B1 --variant us --module listening
    python manage.py flush_exam_exercises --level A1 --module writing --part 2 --option 1
    python manage.py flush_exam_exercises --dry-run
    python manage.py flush_exam_exercises --confirm
"""
from django.core.management.base import BaseCommand
from django.db.models import Q

from api.models import ExamExercise, ExamSession

from ._data_commands_shared import (
    EXAM_FK_FIELDS,
    add_confirm_and_dry_run,
    ask_confirmation,
    normalize_level,
    normalize_variant,
)

# Valores aceites em --module.
MODULES = [key for key, _ in ExamExercise.MODULE_CHOICES]


class Command(BaseCommand):
    """
    Apaga ExamExercise da base de dados, com filtros por nível, variante,
    módulo, parte e opção, e aviso quando há sessões in_progress a usá-los.
    """
    help = "Apaga exercícios de exame (ExamExercise), com filtros opcionais"

    def add_arguments(self, parser):
        """Filtros --level/--variant/--module/--part/--option, --dry-run e --confirm."""
        parser.add_argument("--level", default=None, help="Filtrar por nível (ex: C2)")
        parser.add_argument("--variant", default=None, help="Filtrar por variante (uk/us)")
        parser.add_argument("--module", default=None, choices=MODULES, help="Filtrar por módulo")
        parser.add_argument("--part", type=int, default=None, help="Filtrar por exercício (exercise_N)")
        parser.add_argument("--option", type=int, default=None, help="Filtrar por opção (option_N)")
        add_confirm_and_dry_run(parser)

    def handle(self, *args, **options):
        """Aplica os filtros, avisa sobre sessões em curso afectadas, pede confirmação e apaga."""
        qs = ExamExercise.objects.all()
        filters_used = []

        level = normalize_level(options["level"])
        if level:
            qs = qs.filter(level=level)
            filters_used.append(f"level={level}")
        variant = normalize_variant(options["variant"])
        if variant:
            qs = qs.filter(variant=variant)
            filters_used.append(f"variant={variant}")
        if options["module"]:
            qs = qs.filter(module=options["module"])
            filters_used.append(f"module={options['module']}")
        if options["part"] is not None:
            qs = qs.filter(part=options["part"])
            filters_used.append(f"part={options['part']}")
        if options["option"] is not None:
            qs = qs.filter(number=options["option"])
            filters_used.append(f"option={options['option']}")

        count = qs.count()
        if count == 0:
            self.stdout.write(self.style.WARNING("Nenhum exercício de exame encontrado com esses filtros."))
            return

        affected_in_progress = self._in_progress_sessions_using(qs)
        scope = ", ".join(filters_used) if filters_used else "TODOS, sem filtros"

        summary = [f"ExamExercise a apagar: {count} ({scope})"]
        if affected_in_progress:
            summary.append(
                f"⚠ {affected_in_progress} sessão(ões) de exame in_progress usam estes exercícios "
                "e ficam sem conteúdo para pontuar — corre flush_exam_sessions antes."
            )

        if options["dry_run"]:
            for line in summary:
                self.stdout.write(f"[dry-run] {line}")
            return

        if not ask_confirmation(self, summary_lines=summary, options=options):
            return

        qs.delete()
        self.stdout.write(self.style.SUCCESS(f"✓ {count} exercício(s) de exame apagado(s)."))
        self.stdout.write("Para voltar a carregar: python manage.py load_exam_exercises")

    @staticmethod
    def _in_progress_sessions_using(exercise_qs) -> int:
        """Número de sessões in_progress cujo exame gerado, em qualquer módulo, contém algum destes exercícios."""
        condition = Q()
        for field in EXAM_FK_FIELDS:
            condition |= Q(**{f"{field}__exercises__in": exercise_qs})
        return (
            ExamSession.objects.filter(status="in_progress")
            .filter(condition)
            .distinct()
            .count()
        )
