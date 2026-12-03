"""
Comando de gestão: flush_progress_check_exercises

Apaga ProgressCheckExercise da base de dados — equivalente standalone
de `load_progress_check_exercises --flush`, com confirmação, --dry-run e
filtros mais finos (--part/--option). Espelha flush_exam_exercises.

Só mexe na BD: as fixtures em fixtures/dashboard/roadmap/progress_check/
nunca são tocadas. CurriculumUnit/CurriculumLevel também não (apagá-las
faria CASCADE sobre lições, sessões e o banco de Practice).

Efeitos colaterais a ter em conta:
  - Os ProgressCheckExam já gerados perdem as ligações M2M. Uma sessão
    in_progress que os esteja a usar fica sem conteúdo para pontuar — o
    comando conta-as e avisa. Apaga-as antes com
    `flush_progress_check_sessions`.
  - O histórico de "opções já vistas" das sessões passadas perde-se.

Uso:
    python manage.py flush_progress_check_exercises
    python manage.py flush_progress_check_exercises --level A1
    python manage.py flush_progress_check_exercises --level A1 --unit unit_1 --variant us
    python manage.py flush_progress_check_exercises --unit B1_U1 --module speaking
    python manage.py flush_progress_check_exercises --unit C2_U1 --module writing --part 2 --option 1
    python manage.py flush_progress_check_exercises --dry-run
    python manage.py flush_progress_check_exercises --confirm
"""
from django.core.management.base import BaseCommand
from django.db.models import Q

from api.models import ProgressCheckExercise, ProgressCheckSession

from ._data_commands_shared import (
    EXAM_FK_FIELDS,
    add_confirm_and_dry_run,
    ask_confirmation,
    normalize_level,
    normalize_variant,
    unit_lookup,
)

# Valores aceites em --module.
MODULES = [key for key, _ in ProgressCheckExercise.MODULE_CHOICES]


class Command(BaseCommand):
    """
    Apaga ProgressCheckExercise da base de dados, com filtros por nível,
    unidade, variante, módulo, parte e opção.
    """
    help = "Apaga exercícios de Progress Check (ProgressCheckExercise), com filtros opcionais"

    def add_arguments(self, parser):
        """Filtros --level/--unit/--variant/--module/--part/--option, --dry-run e --confirm."""
        parser.add_argument("--level", default=None, help="Filtrar por nível (ex: A1)")
        parser.add_argument(
            "--unit", default=None,
            help="Filtrar por unidade: 'unit_1' / '1' (ordem, combina com --level) ou código 'A1_U1'",
        )
        parser.add_argument("--variant", default=None, help="Filtrar por variante (uk/us)")
        parser.add_argument("--module", default=None, choices=MODULES, help="Filtrar por módulo")
        parser.add_argument("--part", type=int, default=None, help="Filtrar por exercício (exercise_N)")
        parser.add_argument("--option", type=int, default=None, help="Filtrar por opção (option_N)")
        add_confirm_and_dry_run(parser)

    def handle(self, *args, **options):
        """Aplica os filtros, avisa sobre sessões em curso afectadas, pede confirmação e apaga."""
        qs = ProgressCheckExercise.objects.all()
        filters_used = []

        level = normalize_level(options["level"])
        if level:
            qs = qs.filter(unit__level__code=level)
            filters_used.append(f"level={level}")
        if options["unit"]:
            qs = qs.filter(**unit_lookup(options["unit"]))
            filters_used.append(f"unit={options['unit']}")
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
            self.stdout.write(self.style.WARNING(
                "Nenhum exercício de Progress Check encontrado com esses filtros."
            ))
            return

        if not level and "unit__order" in unit_lookup(options["unit"]):
            self.stdout.write(self.style.NOTICE(
                f"--unit {options['unit']} sem --level apanha essa unidade em TODOS os níveis."
            ))

        affected_in_progress = self._in_progress_sessions_using(qs)
        scope = ", ".join(filters_used) if filters_used else "TODOS, sem filtros"

        summary = [f"ProgressCheckExercise a apagar: {count} ({scope})"]
        if affected_in_progress:
            summary.append(
                f"⚠ {affected_in_progress} sessão(ões) de Progress Check in_progress usam estes "
                "exercícios e ficam sem conteúdo para pontuar — corre flush_progress_check_sessions antes."
            )

        if options["dry_run"]:
            for line in summary:
                self.stdout.write(f"[dry-run] {line}")
            return

        if not ask_confirmation(self, summary_lines=summary, options=options):
            return

        qs.delete()
        self.stdout.write(self.style.SUCCESS(f"✓ {count} exercício(s) de Progress Check apagado(s)."))
        self.stdout.write("Para voltar a carregar: python manage.py load_progress_check_exercises")

    @staticmethod
    def _in_progress_sessions_using(exercise_qs) -> int:
        """Número de sessões in_progress cujo exame gerado, em qualquer módulo, contém algum destes exercícios."""
        condition = Q()
        for field in EXAM_FK_FIELDS:
            condition |= Q(**{f"{field}__exercises__in": exercise_qs})
        return (
            ProgressCheckSession.objects.filter(status="in_progress")
            .filter(condition)
            .distinct()
            .count()
        )
