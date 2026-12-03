"""
Comando de gestão: list_progress_check_exercises

Lista os exercícios de Progress Check (ProgressCheckExercise).

Por omissão mostra um resumo por unidade, variante e módulo: número de
partes, de opções activas e inactivas, e os tipos usados. Uma parte com uma
única opção é marcada, porque repete sempre o mesmo conteúdo. --detail
mostra uma linha por opção.

Uso:
    python manage.py list_progress_check_exercises
    python manage.py list_progress_check_exercises --level A1 --unit unit_1
    python manage.py list_progress_check_exercises --unit C1_U1 --module listening --detail
"""
from django.core.management.base import BaseCommand

from ._data_commands_shared import normalize_level, normalize_variant, print_table, unit_lookup

# Ordem de apresentação dos módulos.
MODULE_ORDER = ["listening", "reading_use_of_english", "writing", "speaking"]


class Command(BaseCommand):
    """
    Lista os ProgressCheckExercise, em resumo por unidade/variante/módulo
    ou em detalhe com uma linha por opção.
    """
    help = "Lista os exercícios de Progress Check (resumo ou detalhe)"

    def add_arguments(self, parser):
        """Filtros --level/--unit/--variant/--module/--part/--type, --inactive e --detail."""
        parser.add_argument("--level", default=None, help="Filtrar por nível")
        parser.add_argument("--unit", default=None, help="'unit_1' / '1' (com --level) ou código 'A1_U1'")
        parser.add_argument("--variant", default=None, help="Filtrar por variante (uk/us)")
        parser.add_argument("--module", default=None, choices=MODULE_ORDER, help="Filtrar por módulo")
        parser.add_argument("--part", type=int, default=None, help="Filtrar por exercício (exercise_N)")
        parser.add_argument("--type", default=None, help="Filtrar por exercise_type")
        parser.add_argument("--inactive", action="store_true", help="Só opções inactivas")
        parser.add_argument("--detail", action="store_true", help="Uma linha por opção")

    def handle(self, *args, **options):
        """Aplica os filtros e mostra o resumo ou o detalhe."""
        from api.models import ProgressCheckExercise

        qs = ProgressCheckExercise.objects.filter(**unit_lookup(options["unit"]))
        level = normalize_level(options["level"])
        variant = normalize_variant(options["variant"])
        if level:
            qs = qs.filter(unit__level__code=level)
        if variant:
            qs = qs.filter(variant=variant)
        for field in ("module", "part"):
            if options[field] is not None:
                qs = qs.filter(**{field: options[field]})
        if options["type"]:
            qs = qs.filter(exercise_type=options["type"])
        if options["inactive"]:
            qs = qs.filter(active=False)

        rows_data = list(qs.values_list(
            "id", "unit__code", "unit__level__cefr_order", "unit__order", "variant",
            "module", "part", "number", "exercise_type", "active",
        ))
        if not rows_data:
            self.stdout.write(self.style.WARNING("Nenhum exercício de Progress Check encontrado."))
            return
        module_index = lambda m: MODULE_ORDER.index(m) if m in MODULE_ORDER else 99  # noqa: E731
        rows_data.sort(key=lambda r: (r[2], r[3], r[4], module_index(r[5]), r[6], r[7]))

        if options["detail"]:
            print_table(
                self, ["ID", "UNIDADE", "VAR", "MÓDULO", "PARTE", "OPÇÃO", "TIPO", "ACTIVO"],
                [[r[0], r[1], r[4], r[5], r[6], r[7], r[8], "sim" if r[9] else "não"] for r in rows_data],
            )
        else:
            summary: dict[tuple, dict] = {}
            for _, unit_code, _o1, _o2, var, module, part, number, etype, active in rows_data:
                entry = summary.setdefault((unit_code, var, module), {"options": {}, "active": 0, "inactive": 0, "types": []})
                entry["options"].setdefault(part, set()).add(number)
                entry["active" if active else "inactive"] += 1
                if etype not in entry["types"]:
                    entry["types"].append(etype)
            print_table(
                self, ["UNIDADE", "VAR", "MÓDULO", "PARTES", "ACTIVAS", "INACTIVAS", "PARTES C/ 1 OPÇÃO", "TIPOS"],
                [[
                    k[0], k[1], k[2], len(v["options"]), v["active"], v["inactive"],
                    ", ".join(str(p) for p, n in sorted(v["options"].items()) if len(n) == 1) or "—",
                    ", ".join(v["types"]),
                ] for k, v in summary.items()],
            )
        self.stdout.write(f"\n{len(rows_data)} opção(ões).")
