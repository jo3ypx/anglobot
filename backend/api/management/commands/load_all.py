"""
Comando de gestão: load_all

Carrega todo o conteúdo da aplicação pela ordem certa, chamando os
comandos load_* individuais.

Ordem (STEPS):
  interests                  load_interests
  lessons                    load_lessons — cria CurriculumLevel/CurriculumUnit,
                             de que os passos seguintes dependem
  exam_exercises             load_exam_exercises
  progress_check_exercises   load_progress_check_exercises
  practice_exercises         load_practice_exercises
  placement_questions        load_placement_questions
  feature_flags              load_feature_flags
  word_bank                  load_word_bank (o mais lento: lê os PDFs)

--overwrite é passado aos passos que o suportam. Um passo falha quando o
comando termina com CommandError; por omissão load_all pára aí, e com
--keep-going continua e lista os passos falhados no fim. Erros num ficheiro
concreto são contados e mostrados pelo próprio passo e não o fazem falhar.

Uso:
    python manage.py load_all
    python manage.py load_all --overwrite
    python manage.py load_all --skip word_bank
    python manage.py load_all --only lessons exam_exercises
"""
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError

# (nome do passo, comando, aceita --overwrite), pela ordem de execução.
STEPS = [
    ("interests", "load_interests", False),
    ("lessons", "load_lessons", True),
    ("exam_exercises", "load_exam_exercises", True),
    ("progress_check_exercises", "load_progress_check_exercises", True),
    ("practice_exercises", "load_practice_exercises", True),
    ("placement_questions", "load_placement_questions", False),
    ("feature_flags", "load_feature_flags", False),
    ("word_bank", "load_word_bank", False),
]

# Nomes válidos para --only/--skip.
STEP_NAMES = [name for name, _, _ in STEPS]


class Command(BaseCommand):
    """
    Chama os comandos load_* pela ordem em que as dependências entre eles
    o exigem, parando ou continuando conforme --keep-going.
    """
    help = "Carrega todo o conteúdo (lições, exames, Progress Check, Practice, placement, word bank...)"

    def add_arguments(self, parser):
        """--only/--skip, --overwrite e --keep-going."""
        parser.add_argument("--only", nargs="+", choices=STEP_NAMES, default=None, help="Só estes passos")
        parser.add_argument("--skip", nargs="+", choices=STEP_NAMES, default=[], help="Saltar estes passos")
        parser.add_argument("--overwrite", action="store_true", help="Passa --overwrite aos passos que o aceitam")
        parser.add_argument("--keep-going", action="store_true", help="Continua depois de um passo falhar")

    def handle(self, *args, **options):
        """Corre os passos seleccionados por ordem e mostra o resumo."""
        selected = [
            step for step in STEPS
            if (options["only"] is None or step[0] in options["only"]) and step[0] not in options["skip"]
        ]
        if not selected:
            raise CommandError("Nenhum passo seleccionado.")

        failed: list[str] = []
        for name, command, supports_overwrite in selected:
            self.stdout.write(self.style.MIGRATE_HEADING(f"\n══ {name} ({command}) ══"))
            kwargs = {"overwrite": True} if supports_overwrite and options["overwrite"] else {}
            try:
                call_command(command, stdout=self.stdout, stderr=self.stderr, **kwargs)
            except CommandError as exc:
                failed.append(name)
                self.stderr.write(self.style.ERROR(f"Passo {name} falhou: {exc}"))
                if not options["keep_going"]:
                    raise CommandError(f"Parado no passo {name}. Usa --keep-going para continuar depois de falhas.") from exc

        if failed:
            raise CommandError(f"Passos falhados: {', '.join(failed)}")
        self.stdout.write(self.style.SUCCESS(f"\n✓ {len(selected)} passo(s) concluído(s)."))
