"""
Comando de gestão: audit_word_bank

Mostra o estado do word bank (WordBankEntry): total, contagem por variante
e nível, uma amostra de entradas e uma palavra candidata a Word of the Day
para a combinação pedida.

Uso:
    python manage.py audit_word_bank
    python manage.py audit_word_bank --variant uk --level A1 --sample 10
"""
from __future__ import annotations

import random

from django.core.management.base import BaseCommand

from api.models import WordBankEntry

from ._data_commands_shared import LEVELS, VARIANTS, normalize_level, normalize_variant, print_table


class Command(BaseCommand):
    """
    Mostra o total de WordBankEntry, a contagem por variante e nível, uma
    amostra da combinação pedida e uma candidata aleatória a Word of the Day.
    """
    help = "Mostra o estado do word bank (Word of the Day)"

    def add_arguments(self, parser):
        """--variant e --level escolhem a combinação da amostra; --sample o tamanho."""
        parser.add_argument("--variant", default=None, help="Variante da amostra (uk/us, default: UK)")
        parser.add_argument("--level", default=None, help="Nível da amostra (default: A1)")
        parser.add_argument("--sample", type=int, default=5, help="Número de entradas na amostra (default: 5)")

    def handle(self, *args, **options):
        """Imprime a tabela de contagens e a amostra da combinação escolhida."""
        total = WordBankEntry.objects.count()
        self.stdout.write(f"Total de entradas: {total}")
        if total == 0:
            self.stdout.write(self.style.WARNING("Word bank vazio — corre load_word_bank."))
            return

        counts = {
            (variant, level): count
            for variant, level, count in _counts_by_variant_level()
        }
        print_table(
            self,
            ["NÍVEL", *VARIANTS],
            [[level, *(counts.get((variant, level), 0) for variant in VARIANTS)] for level in LEVELS],
        )

        variant = normalize_variant(options["variant"]) or "UK"
        level = normalize_level(options["level"]) or "A1"
        candidates = WordBankEntry.objects.filter(variant=variant, level=level)
        self.stdout.write(f"\nAmostra {variant}/{level} ({candidates.count()} candidatas):")
        for entry in candidates.order_by("?")[: options["sample"]]:
            self.stdout.write(f"  {entry.word} ({entry.word_type}, {entry.source_list})")

        ids = list(candidates.values_list("id", flat=True))
        if ids:
            pick = WordBankEntry.objects.get(id=random.choice(ids))
            self.stdout.write(f"\nCandidata aleatória a Word of the Day: {pick.word} ({pick.word_type})")


def _counts_by_variant_level():
    """Tuplos (variante, nível, número de entradas)."""
    from django.db.models import Count

    return [
        (row["variant"], row["level"], row["count"])
        for row in WordBankEntry.objects.values("variant", "level").annotate(count=Count("id"))
    ]
