"""
Comando de gestão: flush_lessons

Apaga LessonStepContent da base de dados — equivalente standalone de
`load_lessons --flush`, com confirmação, --dry-run e filtros por
unidade e step (o --flush do load_lessons não filtra por nenhum dos dois).

Não apaga:
  - CurriculumLevel/CurriculumUnit (semeados pelo load_lessons, mas
    apagá-los faria CASCADE sobre Progress Check, sessões e Practice);
  - unit.data["steps"] — o roadmap continua a desenhar os cards dos
    steps; abrir um step sem conteúdo dá 404. O load_lessons reescreve
    essa lista.
  - LessonStepSession dos alunos nesses steps — ver flush_user_activity.

Uso:
    python manage.py flush_lessons
    python manage.py flush_lessons --level A2
    python manage.py flush_lessons --level A1 --unit unit_1 --variant us
    python manage.py flush_lessons --unit B1_U1 --step grammar_in_context
    python manage.py flush_lessons --dry-run
"""
from django.core.management.base import BaseCommand

from api.models import LessonStepContent

from ._data_commands_shared import (
    add_confirm_and_dry_run,
    ask_confirmation,
    normalize_level,
    normalize_variant,
    unit_lookup,
)


class Command(BaseCommand):
    """
    Apaga LessonStepContent da base de dados, com filtros por nível,
    unidade, variante e step.
    """
    help = "Apaga conteúdo de lições (LessonStepContent), com filtros opcionais"

    def add_arguments(self, parser):
        """Filtros --level/--unit/--variant/--step, --dry-run e --confirm."""
        parser.add_argument("--level", default=None, help="Filtrar por nível (ex: A1)")
        parser.add_argument(
            "--unit", default=None,
            help="Filtrar por unidade: 'unit_1' / '1' (ordem, combina com --level) ou código 'A1_U1'",
        )
        parser.add_argument("--variant", default=None, help="Filtrar por variante (uk/us)")
        parser.add_argument("--step", default=None, help="Filtrar por step (ex: vocabulary, reading)")
        add_confirm_and_dry_run(parser)

    def handle(self, *args, **options):
        """Aplica os filtros, pede confirmação e apaga."""
        qs = LessonStepContent.objects.all()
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
        if options["step"]:
            qs = qs.filter(step=options["step"].strip().lower())
            filters_used.append(f"step={options['step']}")

        count = qs.count()
        if count == 0:
            self.stdout.write(self.style.WARNING("Nenhum step de lição encontrado com esses filtros."))
            return

        scope = ", ".join(filters_used) if filters_used else "TODOS, sem filtros"
        summary = [f"LessonStepContent a apagar: {count} ({scope})"]

        if options["dry_run"]:
            self.stdout.write(f"[dry-run] {summary[0]}")
            return

        if not ask_confirmation(self, summary_lines=summary, options=options):
            return

        qs.delete()
        self.stdout.write(self.style.SUCCESS(f"✓ {count} step(s) de lição apagado(s)."))
        self.stdout.write("Para voltar a carregar: python manage.py load_lessons")
