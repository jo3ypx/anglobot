"""
Comando de gestão: flush_placement_questions

Apaga todas as perguntas do teste de nivelamento (PlacementQuestion). O
teste fica sem banco de perguntas até se correr load_placement_questions.

Os PlacementAttempt (resultados agregados) não são afectados; para esses
existe flush_placement_attempts.

Uso:
    python manage.py flush_placement_questions
    python manage.py flush_placement_questions --dry-run
    python manage.py flush_placement_questions --confirm
"""
from django.core.management.base import BaseCommand

from api.models import PlacementQuestion

from ._data_commands_shared import add_confirm_and_dry_run, ask_confirmation


class Command(BaseCommand):
    """
    Apaga todas as PlacementQuestion, deixando o teste de nivelamento sem
    banco de perguntas até se correr load_placement_questions.
    """
    help = "Apaga todas as perguntas do teste de nivelamento"

    def add_arguments(self, parser):
        """--dry-run e --confirm."""
        add_confirm_and_dry_run(parser)

    def handle(self, *args, **options):
        """Conta, pede confirmação e apaga."""
        count = PlacementQuestion.objects.count()
        if count == 0:
            self.stdout.write(self.style.WARNING("Nenhuma pergunta de placement encontrada."))
            return

        summary = [
            f"PlacementQuestion a apagar: {count}",
            "O teste de nivelamento fica sem perguntas até correr load_placement_questions.",
        ]
        if options["dry_run"]:
            self.stdout.write(f"[dry-run] {summary[0]}")
            return
        if not ask_confirmation(self, summary_lines=summary, options=options):
            return

        PlacementQuestion.objects.all().delete()
        self.stdout.write(self.style.SUCCESS(f"✓ {count} pergunta(s) de placement apagada(s)."))
