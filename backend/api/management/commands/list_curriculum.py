"""
Comando de gestão: list_curriculum

Lista os níveis e unidades do currículo com a quantidade de conteúdo
carregado em cada unidade, por variante: steps de lição, exercícios de
Progress Check e exercícios do banco de Practice (activos).

Uso:
    python manage.py list_curriculum
    python manage.py list_curriculum --level B1
"""
from django.core.management.base import BaseCommand
from django.db.models import Count, Q

from ._data_commands_shared import VARIANTS, normalize_level, print_table


class Command(BaseCommand):
    """
    Lista os níveis e unidades do currículo com a quantidade de conteúdo
    carregado em cada unidade, por variante.
    """
    help = "Lista níveis e unidades do currículo com o conteúdo carregado"

    def add_arguments(self, parser):
        """--level."""
        parser.add_argument("--level", default=None, help="Filtrar por nível")

    def handle(self, *args, **options):
        """Uma linha por unidade; as contagens vêm de agregações por variante."""
        from api.models import CurriculumUnit

        units = CurriculumUnit.objects.select_related("level").order_by("level__cefr_order", "order")
        level = normalize_level(options["level"])
        if level:
            units = units.filter(level__code=level)

        annotations = {}
        for variant in VARIANTS:
            annotations[f"lesson_{variant}"] = Count(
                "lesson_step_contents", filter=Q(lesson_step_contents__variant=variant, lesson_step_contents__active=True), distinct=True,
            )
            annotations[f"pc_{variant}"] = Count(
                "progress_check_exercises", filter=Q(progress_check_exercises__variant=variant, progress_check_exercises__active=True), distinct=True,
            )
            annotations[f"practice_{variant}"] = Count(
                "practice_exercises", filter=Q(practice_exercises__variant=variant, practice_exercises__active=True), distinct=True,
            )

        rows = []
        for unit in units.annotate(**annotations):
            rows.append([
                unit.level.code, unit.order, unit.code, unit.title[:30],
                "" if unit.active and unit.level.active else "inactiva",
                len((unit.data or {}).get("steps") or []),
                *(f"{getattr(unit, f'lesson_{v}')}/{getattr(unit, f'pc_{v}')}/{getattr(unit, f'practice_{v}')}" for v in VARIANTS),
            ])

        if not rows:
            self.stdout.write(self.style.WARNING("Nenhuma unidade encontrada — corre load_lessons."))
            return
        print_table(self, ["NÍVEL", "ORDER", "CÓDIGO", "TÍTULO", "ESTADO", "STEPS", *(f"{v} LIÇÃO/PC/PRACTICE" for v in VARIANTS)], rows)
        self.stdout.write(f"\n{len(rows)} unidade(s). STEPS = CurriculumUnit.data['steps'].")
