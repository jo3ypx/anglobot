"""
Comando de gestão: flush_word_bank

Apaga todas as entradas de WordBankEntry, a tabela de onde sai a Word of
the Day. As entradas de WordOfTheDayEntry já geradas ficam.

Uso:
    python manage.py flush_word_bank
    python manage.py flush_word_bank --dry-run
    python manage.py flush_word_bank --confirm
"""
from django.core.management.base import BaseCommand

from api.models import WordBankEntry

from ._data_commands_shared import add_confirm_and_dry_run, ask_confirmation


class Command(BaseCommand):
    """Apaga todas as WordBankEntry; as WordOfTheDayEntry já geradas ficam."""
    help = "Apaga todas as entradas do word bank"

    def add_arguments(self, parser):
        """--dry-run e --confirm."""
        add_confirm_and_dry_run(parser)

    def handle(self, *args, **options):
        """Conta, pede confirmação e apaga."""
        count = WordBankEntry.objects.count()
        if count == 0:
            self.stdout.write(self.style.WARNING("Nenhuma entrada no word bank."))
            return

        summary = [f"WordBankEntry a apagar: {count}"]
        if options["dry_run"]:
            self.stdout.write(f"[dry-run] {summary[0]}")
            return
        if not ask_confirmation(self, summary_lines=summary, options=options):
            return

        WordBankEntry.objects.all().delete()
        self.stdout.write(self.style.SUCCESS(f"✓ {count} entrada(s) do word bank apagada(s)."))
