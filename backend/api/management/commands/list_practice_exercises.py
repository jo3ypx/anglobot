"""
Comando de gestão: list_practice_exercises

Lista os exercícios do banco de Practice (PracticeExercise) com o número de
tentativas registadas (LearningAttempt com item_key "bank:<id>").

Uso:
    python manage.py list_practice_exercises
    python manage.py list_practice_exercises --level C2 --unit unit_1 --skill reading
"""
from django.core.management.base import BaseCommand

from ._data_commands_shared import normalize_level, normalize_variant, print_table, unit_lookup


class Command(BaseCommand):
    """
    Lista os PracticeExercise do banco de Practice com o número de
    tentativas registadas em cada um.
    """
    help = "Lista os exercícios do banco de Practice"

    def add_arguments(self, parser):
        """Filtros --level/--unit/--variant/--skill e --limit."""
        parser.add_argument("--level", default=None, help="Filtrar por nível")
        parser.add_argument("--unit", default=None, help="'unit_1' / '1' (com --level) ou código 'A1_U1'")
        parser.add_argument("--variant", default=None, help="Filtrar por variante (uk/us)")
        parser.add_argument("--skill", default=None, help="Filtrar por skill")
        parser.add_argument("--limit", type=int, default=200, help="Máximo de linhas (default: 200)")

    def handle(self, *args, **options):
        """Aplica os filtros e mostra uma linha por exercício."""
        from api.models import LearningAttempt, PracticeExercise

        qs = PracticeExercise.objects.select_related("unit").filter(**unit_lookup(options["unit"]))
        level = normalize_level(options["level"])
        variant = normalize_variant(options["variant"])
        if level:
            qs = qs.filter(unit__level__code=level)
        if variant:
            qs = qs.filter(variant=variant)
        if options["skill"]:
            qs = qs.filter(skill=options["skill"].lower())

        total = qs.count()
        exercises = list(qs.order_by("unit__level__cefr_order", "unit__order", "variant", "skill", "id")[: options["limit"]])
        if not exercises:
            self.stdout.write(self.style.WARNING("Nenhum exercício de Practice encontrado — corre load_practice_exercises."))
            return

        attempts: dict[str, int] = {}
        for item_key in LearningAttempt.objects.filter(
            item_key__in=[f"bank:{e.id}" for e in exercises],
        ).values_list("item_key", flat=True):
            attempts[item_key] = attempts.get(item_key, 0) + 1

        print_table(
            self, ["ID", "UNIDADE", "VAR", "SKILL", "TIPO", "ACTIVO", "TENTATIVAS", "FICHEIRO"],
            [[e.id, e.unit.code, e.variant, e.skill, e.exercise_type, "sim" if e.active else "não",
              attempts.get(f"bank:{e.id}", 0), e.fixture_key] for e in exercises],
        )
        self.stdout.write(f"\n{len(exercises)} de {total} exercício(s).")
