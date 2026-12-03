"""
Comando de gestão: flush_practice_exercises

Apaga PracticeExercise (banco curado de Practice) da base de dados —
equivalente standalone de `load_practice_exercises --flush`, com
confirmação, --dry-run e filtro por unidade (o --flush do load não
filtrava por --unit).

--with-attempts apaga também os LearningAttempt com item_key
"bank:<id>" destes exercícios — o registo de rotação usado por
practice_bank_next. Sem essa opção ficam na BD mas são inofensivos (os
ids nunca são reutilizados e o selector só olha para candidatos
existentes); usa a opção quando quiseres que o histórico de "já visto"
dos alunos também desapareça.

Uso:
    python manage.py flush_practice_exercises
    python manage.py flush_practice_exercises --level C2 --unit unit_1 --skill reading
    python manage.py flush_practice_exercises --unit C2_U1 --with-attempts
    python manage.py flush_practice_exercises --dry-run
"""
from django.core.management.base import BaseCommand
from django.db import transaction

from api.models import LearningAttempt, PracticeExercise

from ._data_commands_shared import (
    add_confirm_and_dry_run,
    ask_confirmation,
    normalize_level,
    normalize_variant,
    unit_lookup,
)

# Valores aceites em --skill.
SKILLS = [key for key, _ in PracticeExercise.SKILL_CHOICES]


class Command(BaseCommand):
    """
    Apaga PracticeExercise da base de dados, com filtros por nível,
    unidade, variante e skill, e opcionalmente as tentativas associadas.
    """
    help = "Apaga exercícios do banco de Practice (PracticeExercise), com filtros opcionais"

    def add_arguments(self, parser):
        """Filtros --level/--unit/--variant/--skill, --with-attempts, --dry-run e --confirm."""
        parser.add_argument("--level", default=None, help="Filtrar por nível (ex: C2)")
        parser.add_argument(
            "--unit", default=None,
            help="Filtrar por unidade: 'unit_1' / '1' (ordem, combina com --level) ou código 'A1_U1'",
        )
        parser.add_argument("--variant", default=None, help="Filtrar por variante (uk/us)")
        parser.add_argument("--skill", default=None, choices=SKILLS, help="Filtrar por skill")
        parser.add_argument(
            "--with-attempts", action="store_true",
            help="Apaga também os LearningAttempt 'bank:<id>' destes exercícios",
        )
        add_confirm_and_dry_run(parser)

    def handle(self, *args, **options):
        """Aplica os filtros, pede confirmação e apaga os exercícios (e as tentativas, com --with-attempts) numa transacção."""
        qs = PracticeExercise.objects.all()
        filters_used = []

        level = normalize_level(options["level"])
        if level:
            qs = qs.filter(unit__level__code=level)
            filters_used.append(f"level={level}")
        if options["unit"]:
            qs = qs.filter(**unit_lookup(options["unit"]))
            filters_used.append(f"unit={options['unit']}")
        variant = normalize_variant(options["variant"])
        if variant:
            qs = qs.filter(variant=variant)
            filters_used.append(f"variant={variant}")
        if options["skill"]:
            qs = qs.filter(skill=options["skill"])
            filters_used.append(f"skill={options['skill']}")

        exercise_ids = list(qs.values_list("id", flat=True))
        if not exercise_ids:
            self.stdout.write(self.style.WARNING("Nenhum exercício de Practice encontrado com esses filtros."))
            return

        attempts_qs = LearningAttempt.objects.filter(
            item_key__in=[f"bank:{pk}" for pk in exercise_ids],
        )
        attempts_count = attempts_qs.count()

        scope = ", ".join(filters_used) if filters_used else "TODOS, sem filtros"
        summary = [f"PracticeExercise a apagar: {len(exercise_ids)} ({scope})"]
        if options["with_attempts"]:
            summary.append(f"LearningAttempt 'bank:<id>' a apagar: {attempts_count}")
        elif attempts_count:
            summary.append(
                f"LearningAttempt 'bank:<id>' mantidos: {attempts_count} (usa --with-attempts para os apagar)"
            )

        if options["dry_run"]:
            for line in summary:
                self.stdout.write(f"[dry-run] {line}")
            return

        if not ask_confirmation(self, summary_lines=summary, options=options):
            return

        with transaction.atomic():
            if options["with_attempts"]:
                attempts_qs.delete()
            PracticeExercise.objects.filter(id__in=exercise_ids).delete()

        deleted_attempts = attempts_count if options["with_attempts"] else 0
        self.stdout.write(self.style.SUCCESS(
            f"✓ {len(exercise_ids)} exercício(s) de Practice e {deleted_attempts} tentativa(s) apagados."
        ))
