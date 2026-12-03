"""
Comando de gestão: list_exam_exercises

Lista os exercícios do exame de nível (ExamExercise).

Por omissão mostra um resumo por nível, variante e módulo: número de
partes, de opções activas e inactivas, e os tipos usados. --detail mostra
uma linha por opção.

Uso:
    python manage.py list_exam_exercises
    python manage.py list_exam_exercises --level B1 --variant uk
    python manage.py list_exam_exercises --level C2 --module listening --detail
    python manage.py list_exam_exercises --type key_word_transformation --detail
"""
from django.core.management.base import BaseCommand

from ._data_commands_shared import normalize_level, normalize_variant, print_table

# Ordem de apresentação dos módulos.
MODULE_ORDER = ["listening", "reading_use_of_english", "writing", "speaking"]


class Command(BaseCommand):
    """
    Lista os ExamExercise, em resumo por nível/variante/módulo ou em
    detalhe com uma linha por opção.
    """
    help = "Lista os exercícios do exame de nível (resumo ou detalhe)"

    def add_arguments(self, parser):
        """Filtros --level/--variant/--module/--part/--type, --inactive e --detail."""
        parser.add_argument("--level", default=None, help="Filtrar por nível")
        parser.add_argument("--variant", default=None, help="Filtrar por variante (uk/us)")
        parser.add_argument("--module", default=None, choices=MODULE_ORDER, help="Filtrar por módulo")
        parser.add_argument("--part", type=int, default=None, help="Filtrar por exercício (exercise_N)")
        parser.add_argument("--type", default=None, help="Filtrar por exercise_type")
        parser.add_argument("--inactive", action="store_true", help="Só opções inactivas")
        parser.add_argument("--detail", action="store_true", help="Uma linha por opção")

    def handle(self, *args, **options):
        """Aplica os filtros e mostra o resumo ou o detalhe."""
        from api.models import ExamExercise

        qs = ExamExercise.objects.all()
        level = normalize_level(options["level"])
        variant = normalize_variant(options["variant"])
        if level:
            qs = qs.filter(level=level)
        if variant:
            qs = qs.filter(variant=variant)
        for field in ("module", "part"):
            if options[field] is not None:
                qs = qs.filter(**{field: options[field]})
        if options["type"]:
            qs = qs.filter(exercise_type=options["type"])
        if options["inactive"]:
            qs = qs.filter(active=False)

        rows_data = list(qs.values_list("id", "level", "variant", "module", "part", "number", "exercise_type", "active", "updated_at"))
        if not rows_data:
            self.stdout.write(self.style.WARNING("Nenhum exercício de exame encontrado."))
            return
        module_index = lambda m: MODULE_ORDER.index(m) if m in MODULE_ORDER else 99  # noqa: E731
        rows_data.sort(key=lambda r: (r[1], r[2], module_index(r[3]), r[4], r[5]))

        if options["detail"]:
            print_table(
                self, ["ID", "NÍVEL", "VAR", "MÓDULO", "PARTE", "OPÇÃO", "TIPO", "ACTIVO"],
                [[r[0], r[1], r[2], r[3], r[4], r[5], r[6], "sim" if r[7] else "não"] for r in rows_data],
            )
        else:
            summary: dict[tuple, dict] = {}
            for _, lvl, var, module, part, _number, etype, active in (r[:8] for r in rows_data):
                entry = summary.setdefault((lvl, var, module), {"parts": set(), "active": 0, "inactive": 0, "types": []})
                entry["parts"].add(part)
                entry["active" if active else "inactive"] += 1
                if etype not in entry["types"]:
                    entry["types"].append(etype)
            print_table(
                self, ["NÍVEL", "VAR", "MÓDULO", "PARTES", "ACTIVAS", "INACTIVAS", "TIPOS"],
                [[k[0], k[1], k[2], len(v["parts"]), v["active"], v["inactive"], ", ".join(v["types"])] for k, v in summary.items()],
            )
        self.stdout.write(f"\n{len(rows_data)} opção(ões).")
