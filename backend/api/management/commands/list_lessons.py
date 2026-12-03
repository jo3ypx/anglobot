"""
Comando de gestão: list_lessons

Mostra, por unidade e variante, que steps de lição têm conteúdo
(LessonStepContent) carregado, numa matriz com uma coluna por step.

  ✓  conteúdo activo
  ·  sem conteúdo
  x  conteúdo inactivo

Uso:
    python manage.py list_lessons
    python manage.py list_lessons --level A1 --variant uk
"""
from django.core.management.base import BaseCommand

from ._data_commands_shared import normalize_level, normalize_variant, print_table
from .load_lessons import CANONICAL_STEP_ORDER, _order_steps


class Command(BaseCommand):
    """
    Desenha uma matriz de unidades por step a dizer que LessonStepContent
    está carregado, activo ou em falta, por variante.
    """
    help = "Matriz de steps de lição carregados por unidade e variante"

    def add_arguments(self, parser):
        """--level e --variant."""
        parser.add_argument("--level", default=None, help="Filtrar por nível")
        parser.add_argument("--variant", default=None, help="Filtrar por variante (uk/us)")

    def handle(self, *args, **options):
        """Agrupa os LessonStepContent por (unidade, variante) e desenha a matriz."""
        from api.models import LessonStepContent

        qs = LessonStepContent.objects.select_related("unit__level")
        level = normalize_level(options["level"])
        variant = normalize_variant(options["variant"])
        if level:
            qs = qs.filter(unit__level__code=level)
        if variant:
            qs = qs.filter(variant=variant)

        cells: dict[tuple, dict[str, bool]] = {}
        sort_keys: dict[tuple, tuple] = {}
        steps: set[str] = set(CANONICAL_STEP_ORDER)
        for content in qs:
            key = (content.unit.code, content.variant)
            cells.setdefault(key, {})[content.step] = content.active
            sort_keys[key] = (content.unit.level.cefr_order, content.unit.order, content.variant)
            steps.add(content.step)

        if not cells:
            self.stdout.write(self.style.WARNING("Nenhum conteúdo de lição encontrado — corre load_lessons."))
            return

        ordered_steps = _order_steps(steps)
        rows = [
            [unit_code, variant_code, *(
                "·" if step not in cells[(unit_code, variant_code)]
                else ("✓" if cells[(unit_code, variant_code)][step] else "x")
                for step in ordered_steps
            )]
            for unit_code, variant_code in sorted(cells, key=sort_keys.get)
        ]
        print_table(self, ["UNIDADE", "VAR", *ordered_steps], rows)
