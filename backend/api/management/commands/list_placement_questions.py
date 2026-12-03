"""
Comando de gestão: list_placement_questions

Lista o banco de perguntas do teste de nivelamento (PlacementQuestion).

Por omissão mostra, por nível, o número de perguntas activas por skill, o
total de inactivas, as âncoras e o intervalo de dificuldade. --detail
mostra uma linha por pergunta.

Uso:
    python manage.py list_placement_questions
    python manage.py list_placement_questions --level B2 --detail
"""
from django.core.management.base import BaseCommand

from ._data_commands_shared import LEVELS, normalize_level, print_table


class Command(BaseCommand):
    """
    Lista o banco de PlacementQuestion, em resumo por nível ou em detalhe
    com uma linha por pergunta.
    """
    help = "Lista o banco de perguntas do teste de nivelamento"

    def add_arguments(self, parser):
        """--level, --skill e --detail."""
        parser.add_argument("--level", default=None, help="Filtrar por nível")
        parser.add_argument("--skill", default=None, help="Filtrar por skill")
        parser.add_argument("--detail", action="store_true", help="Uma linha por pergunta")

    def handle(self, *args, **options):
        """Aplica os filtros e mostra o resumo ou o detalhe."""
        from api.models import PlacementQuestion

        qs = PlacementQuestion.objects.all()
        level = normalize_level(options["level"])
        if level:
            qs = qs.filter(level=level)
        if options["skill"]:
            qs = qs.filter(skill=options["skill"])
        questions = list(qs.order_by("level", "difficulty", "id"))
        if not questions:
            self.stdout.write(self.style.WARNING("Nenhuma pergunta de placement — corre load_placement_questions."))
            return

        if options["detail"]:
            print_table(
                self, ["ID", "NÍVEL", "PK", "SKILL", "DIFIC.", "ÂNCORA", "ACTIVA", "RESPOSTA", "PROMPT"],
                [[q.id, q.level, q.source_pk if q.source_pk is not None else "—", q.skill, f"{q.difficulty:.2f}",
                  "sim" if q.anchor_item else "", "sim" if q.active else "não", q.correct_answer,
                  q.prompt.replace("\n", " ")[:60]] for q in questions],
            )
        else:
            skills = sorted({q.skill for q in questions})
            rows = []
            for level_code in LEVELS:
                in_level = [q for q in questions if q.level == level_code]
                if not in_level:
                    continue
                active = [q for q in in_level if q.active]
                difficulties = [q.difficulty for q in active] or [0.0]
                rows.append([
                    level_code,
                    *(sum(1 for q in active if q.skill == skill) for skill in skills),
                    len(in_level) - len(active),
                    sum(1 for q in active if q.anchor_item),
                    f"{min(difficulties):.2f} … {max(difficulties):.2f}",
                ])
            print_table(self, ["NÍVEL", *(s.upper() for s in skills), "INACTIVAS", "ÂNCORAS", "DIFICULDADE"], rows)
        self.stdout.write(f"\n{len(questions)} pergunta(s).")
