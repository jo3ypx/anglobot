"""
Comando de gestão: audit_exam_variety

Conta quantas opções activas (ExamExercise.number) existem por nível,
variante, módulo e parte. Uma parte com uma única opção repete sempre o
mesmo conteúdo, qualquer que seja a selecção de ExamManager.generate(); com
duas repete a cada duas tentativas.

Uso:
    python manage.py audit_exam_variety
    python manage.py audit_exam_variety --level C2 --variant uk
    python manage.py audit_exam_variety --module listening
    python manage.py audit_exam_variety --only-problems
"""
from __future__ import annotations

from django.core.management.base import BaseCommand

from api.models.exam.level_exam import ExamExercise

from ._data_commands_shared import normalize_level, normalize_variant

# Ordem de apresentação dos módulos.
MODULE_ORDER = ["listening", "reading_use_of_english", "writing", "speaking"]


class Command(BaseCommand):
    """
    Conta as opções activas de cada parte do exame e assinala as que só
    têm uma (repetição inevitável) ou duas (repete a cada duas tentativas).
    """
    help = "Audita quantas opções existem por parte do exame (onde a repetição é inevitável)"

    def add_arguments(self, parser):
        """Filtros --level/--variant/--module e --only-problems."""
        parser.add_argument("--level", default=None, help="Filtrar por nível (ex: C2)")
        parser.add_argument("--variant", default=None, help="Filtrar por variante (uk/us)")
        parser.add_argument("--module", default=None, choices=MODULE_ORDER, help="Filtrar por módulo")
        parser.add_argument("--only-problems", action="store_true", help="Só partes com uma única opção")

    def handle(self, *args, **options):
        """Agrupa as opções activas e mostra, por grupo, as partes e as suas opções."""
        qs = ExamExercise.objects.filter(active=True)
        level = normalize_level(options["level"])
        variant = normalize_variant(options["variant"])
        if level:
            qs = qs.filter(level=level)
        if variant:
            qs = qs.filter(variant=variant)
        if options["module"]:
            qs = qs.filter(module=options["module"])

        grouped: dict[tuple[str, str, str], dict[int, set[int]]] = {}
        for level_code, variant_code, module, part, number in qs.values_list("level", "variant", "module", "part", "number"):
            grouped.setdefault((level_code, variant_code, module), {}).setdefault(part, set()).add(number)

        if not grouped:
            self.stdout.write(self.style.WARNING("Nenhum ExamExercise activo com estes filtros."))
            return

        total_parts = single_option_parts = 0
        for key in sorted(grouped, key=lambda k: (k[0], k[1], MODULE_ORDER.index(k[2]) if k[2] in MODULE_ORDER else 99)):
            parts = grouped[key]
            total_parts += len(parts)
            single_option_parts += sum(1 for numbers in parts.values() if len(numbers) == 1)
            if options["only_problems"] and all(len(numbers) > 1 for numbers in parts.values()):
                continue

            header = f"{key[0]} / {key[1]} / {key[2]}"
            self.stdout.write(self.style.SUCCESS(f"\n{header}"))
            self.stdout.write("─" * len(header))
            for part in sorted(parts):
                numbers = sorted(parts[part])
                if options["only_problems"] and len(numbers) > 1:
                    continue
                label = f"  parte {part}: {len(numbers)} opção(ões) — {numbers}"
                if len(numbers) == 1:
                    self.stdout.write(self.style.ERROR(f"{label}  ⚠ repetição inevitável"))
                elif len(numbers) == 2:
                    self.stdout.write(self.style.WARNING(f"{label}  (repete a cada 2 tentativas)"))
                else:
                    self.stdout.write(label)

        self.stdout.write("\n" + "═" * 60)
        self.stdout.write(f"Partes analisadas: {total_parts}")
        if single_option_parts:
            self.stdout.write(self.style.ERROR(f"Partes com uma única opção: {single_option_parts}"))
        else:
            self.stdout.write(self.style.SUCCESS("Todas as partes têm pelo menos 2 opções."))
