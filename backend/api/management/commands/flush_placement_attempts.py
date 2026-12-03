"""
Comando de gestão: flush_placement_attempts

Apaga PlacementAttempt — os registos agregados de testes de
nivelamento concluídos (θ, SEM, nível final) que alimentam a Camada 3
do dashboard de analytics (/admin/analytics/).

Porque é preciso: PlacementAttempt não tem FK para User (minimização
de dados — ver models/placement/placement.py), por isso:
  - flush_users não os apaga;
  - `simulate_kpi_data --clear` apaga os utilizadores demo_*, mas as
    tentativas fictícias que criou ficam para sempre — cada nova
    execução do simulador acumula mais, indistinguíveis das reais.
Este comando é a única forma de os limpar sem reset_db.

Não confundir com flush_placement_questions (apaga o BANCO de perguntas).

Uso:
    python manage.py flush_placement_attempts
    python manage.py flush_placement_attempts --before 2026-09-01
    python manage.py flush_placement_attempts --level B1
    python manage.py flush_placement_attempts --dry-run
"""
from datetime import datetime, time

from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from api.models import PlacementAttempt

from ._data_commands_shared import add_confirm_and_dry_run, ask_confirmation, normalize_level


class Command(BaseCommand):
    """
    Apaga PlacementAttempt, os registos agregados de testes de nivelamento
    concluídos que alimentam os KPIs do painel de analytics.
    """
    help = "Apaga tentativas de placement concluídas (PlacementAttempt), usadas só nos KPIs agregados"

    def add_arguments(self, parser):
        """Filtros --before e --level, --dry-run e --confirm."""
        parser.add_argument(
            "--before", default=None,
            help="Só tentativas concluídas antes desta data (YYYY-MM-DD, hora local)",
        )
        parser.add_argument("--level", default=None, help="Filtrar por nível final classificado (ex: B1)")
        add_confirm_and_dry_run(parser)

    def handle(self, *args, **options):
        """Aplica os filtros, pede confirmação e apaga."""
        qs = PlacementAttempt.objects.all()
        filters_used = []

        if options["before"]:
            try:
                day = datetime.strptime(options["before"], "%Y-%m-%d").date()
            except ValueError as exc:
                raise CommandError("--before tem de ser YYYY-MM-DD") from exc
            cutoff = timezone.make_aware(datetime.combine(day, time.min))
            qs = qs.filter(completed_at__lt=cutoff)
            filters_used.append(f"antes de {day}")
        level = normalize_level(options["level"])
        if level:
            qs = qs.filter(final_level=level)
            filters_used.append(f"nível final={level}")

        count = qs.count()
        if count == 0:
            self.stdout.write(self.style.WARNING("Nenhuma tentativa de placement encontrada com esses filtros."))
            return

        scope = ", ".join(filters_used) if filters_used else "TODAS, sem filtros"
        summary = [
            f"PlacementAttempt a apagar: {count} ({scope})",
            "Os gráficos de placement do dashboard de analytics deixam de as contar.",
        ]

        if options["dry_run"]:
            self.stdout.write(f"[dry-run] {summary[0]}")
            return

        if not ask_confirmation(self, summary_lines=summary, options=options):
            return

        qs.delete()
        self.stdout.write(self.style.SUCCESS(f"✓ {count} tentativa(s) de placement apagada(s)."))
