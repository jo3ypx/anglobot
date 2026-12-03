"""
Comando de gestão: unlock_steps

Marca steps de lição e a conclusão de uma unidade no percurso de uma conta, sem
os fazer, para se poder testar o que vem a seguir.

Para que serve: a unidade só fecha com o Progress Check aprovado, e um Progress
Check chumbado (ou feito com as protecções desligadas para tirar capturas) não
avança nada — o que é a regra certa, mas deixa quem está a testar sem forma de
chegar à unidade seguinte a não ser passar o Progress Check de verdade, de dois
em dois dias.

O que marca conta para a progressão da mesma maneira que o percurso a sério,
porque é escrito pelas mesmas funções:
  - os steps de lição por services/user/user_progress.py:steps_mark_completed,
    que escreve o mesmo que o motor das lições escreve no fim de um guião
    (a chave "<unidade>:<step>", a data, e o current_step_id no step seguinte);
  - a conclusão da unidade por progress_update(completed_step="progress_check",
    completed_unit=...), exactamente a chamada que a aprovação do Progress
    Check faz (services/progress_check/progress_check.py), com a regra de
    avançar a unidade ou o nível no mesmo sítio de sempre.

Por isso o que isto desbloqueia é tudo o que lê essas listas: os cartões do
roadmap, o Practice (os exercícios de uma unidade só aparecem com o step
correspondente concluído), as sugestões, o cartão do exame de nível e a secção
de lições concluídas do perfil.

O que **não** escreve: o relatório do fim de cada step, que não existe sem a
lição ter corrido, nem as tentativas dos exercícios. No perfil, esses steps
aparecem só com o nome, e as sugestões do Practice não têm desempenho deles
para ler.

--pass-check faz tudo o que a --complete-unit faz e mais uma coisa: escreve
uma tentativa aprovada no histórico, para o perfil não ficar a contradizer o
percurso. É uma ProgressCheckSession **nova**, e não a reescrita da que lá
está, porque é isso que aconteceria de verdade — cada tentativa é uma sessão, e
a chumbada não deixa de ter existido por o aluno passar à segunda. Fica marcada
com `feedback={"unlocked_by_command": True}`, que é o que o --undo procura para
saber quais apagar, e o que distingue no admin uma tentativa escrita aqui de
uma que alguém fez.

Nota sobre a acção do admin "Mark as passed (score = 100)": essa reescreve a
tentativa e **não** mexe no percurso — a unidade fica por concluir e a seguinte
por abrir. As duas coisas juntas são o que este comando faz de uma vez.

--pass-exam é o equivalente para o exame de nível, que é quem abre o nível
seguinte (services/exam/exam.py:exam_complete). Não copia a progressão: escreve
uma ExamSession com os componentes todos a 100 e chama o próprio exam_complete,
que a corrige, certifica o nível e move o aluno. O que acontece é portanto o
que aconteceria se o exame tivesse sido feito e passado — incluindo a entrada
em level_tests e a sessão no histórico do perfil.

--as-done escreve os steps como o aluno os deixa ao concluí-los, e não só
marcados: a LessonStepSession com os exercícios corrigidos pelo corrector do
banco sobre o conteúdo real do guião, e o fecho pelo
completion.step_completion_record — o que escreve o relatório do fim no
completed_steps_log e as tentativas para o Practice. É a diferença entre um
step que aparece no perfil só com o nome e um que mostra a contagem, as áreas e
o objectivo, como o aluno o vê. A --score diz a percentagem de itens certos (100
por omissão); as perguntas que falham são as últimas de cada exercício, sem
sorteio, para a mesma --score dar sempre o mesmo resultado. A conversa não fica:
`state["events"]` vazio, porque correr o guião a sério precisa do modelo — e o
relatório é contado pelo código, que não precisa dele.

--exam-scores dá as notas por componente ao --pass-exam, em vez dos 100 de
omissão: `--exam-scores reading=40 speaking=0` escreve uma reprovação, e uma
nota rente ao limiar escreve o caso em que o exame certifica o nível abaixo do
tentado. Os componentes que não forem nomeados ficam a 100, e nomear um que o
nível não tem à parte (o Use of English abaixo do B2) é erro.

--demo marca a sessão do --pass-exam como demonstração, que é o que a flag
"level_exam_unlocked" faz a um exame aberto com unidades por fazer: fica no
histórico com o crachá e o exam_complete não certifica nem mexe no percurso.

--undo desfaz as marcas deste comando: tira os steps das listas e, com
--complete-unit ou --pass-check, tira a unidade, apaga as tentativas que este
comando escreveu e põe o aluno outra vez nela, no Progress Check. Com
--pass-exam, apaga as sessões de exame que escreveu, tira a entrada de
level_tests e devolve o aluno à posição exacta de onde saiu — que vai guardada
na própria sessão, porque o --pass-exam tanto pode ser corrido no fim do nível
como a meio dele por engano. É o que deixa repetir o mesmo ensaio sem criar
outra conta.

Uso:
    python manage.py unlock_steps --user testuser --steps vocabulary grammar
    python manage.py unlock_steps --user testuser --all-steps
    python manage.py unlock_steps --user testuser --all-steps --complete-unit
    python manage.py unlock_steps --user testuser --pass-check
    python manage.py unlock_steps --user testuser --all-steps --pass-check
    python manage.py unlock_steps --user testuser --unit A1_U1 --complete-unit
    python manage.py unlock_steps --user testuser --pass-check --undo
    python manage.py unlock_steps --user testuser --pass-exam
    python manage.py unlock_steps --user testuser --level A1 --pass-exam --undo
    python manage.py unlock_steps --user testuser --all-steps --as-done
    python manage.py unlock_steps --user testuser --all-steps --as-done --score 60
    python manage.py unlock_steps --user testuser --pass-exam --exam-scores reading=40 speaking=0
    python manage.py unlock_steps --user testuser --pass-exam --demo
    python manage.py unlock_steps --user testuser --all-steps --dry-run
"""
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

User = get_user_model()


class Command(BaseCommand):
    """Marca steps e a conclusão de uma unidade no percurso de uma conta de teste."""

    help = "Marca steps de lição e a conclusão de uma unidade, para testar o que vem a seguir"

    def add_arguments(self, parser):
        """A conta, a unidade, que steps marcar e se a unidade fecha."""
        parser.add_argument("--user", required=True, help="Username da conta")
        parser.add_argument(
            "--variant", default=None,
            help="Variante do percurso (UK/US). Omitida, usa a variante activa do perfil",
        )
        parser.add_argument(
            "--unit", default=None,
            help="Código da unidade (ex: A1_U1). Omitido, usa a unidade actual do aluno",
        )
        parser.add_argument(
            "--steps", nargs="+", default=[],
            help="Ids dos steps de lição a marcar (ex: vocabulary grammar reading)",
        )
        parser.add_argument(
            "--all-steps", action="store_true",
            help="Marca todos os steps de lição que a unidade tem",
        )
        parser.add_argument(
            "--complete-unit", action="store_true",
            help=(
                "Fecha a unidade como o Progress Check aprovado a fecharia: marca o step "
                "'progress_check' e avança a unidade (ou o nível, se for a última)"
            ),
        )
        parser.add_argument(
            "--pass-check", action="store_true",
            help=(
                "O mesmo que --complete-unit e ainda uma tentativa aprovada no histórico, "
                "para o perfil não contradizer o percurso"
            ),
        )
        parser.add_argument(
            "--pass-exam", action="store_true",
            help=(
                "Dá o exame de nível por feito e passado: corrige uma sessão com 100 em "
                "todos os componentes pelo exam_complete, que abre o nível seguinte"
            ),
        )
        parser.add_argument(
            "--level", default=None,
            help="Nível do exame em --pass-exam (ex: A1). Omitido, usa o nível actual do roadmap",
        )
        parser.add_argument(
            "--exam-scores", nargs="+", default=[], metavar="MÓDULO=NOTA",
            help=(
                "Notas por componente em --pass-exam (ex: reading=40 speaking=0). "
                "Os que não forem indicados ficam a 100"
            ),
        )
        parser.add_argument(
            "--demo", action="store_true",
            help=(
                "Marca a sessão de --pass-exam como demonstração, como a flag "
                "level_exam_unlocked a marca: fica no histórico e não certifica nível nenhum"
            ),
        )
        parser.add_argument(
            "--as-done", action="store_true",
            help=(
                "Escreve os steps como o aluno os deixa ao concluí-los: a sessão com os "
                "exercícios corrigidos, o relatório do fim e as tentativas para o Practice"
            ),
        )
        parser.add_argument(
            "--score", type=int, default=100, metavar="N",
            help="Percentagem de itens certos em --as-done (0 a 100; por omissão 100)",
        )
        parser.add_argument(
            "--undo", action="store_true",
            help="Desfaz as marcas em vez de as pôr",
        )
        parser.add_argument(
            "--dry-run", action="store_true",
            help="Diz o que faria e não grava nada",
        )

    def handle(self, *args, **options):
        """Resolve a conta e a unidade, confere os steps pedidos e grava."""
        if not settings.DEBUG:
            raise CommandError("Este comando só corre com DEBUG=True.")

        from api.models import CurriculumUnit, ProgressCheckSession, UserProfile, UserProgress
        from api.services.lesson.script.completion import unit_steps
        from api.services.user.user_progress import progress_update, steps_mark_completed

        # --pass-check é a --complete-unit mais a tentativa: o percurso é
        # escrito pelo mesmo sítio, não por outro.
        fechar_unidade = options["complete_unit"] or options["pass_check"]

        user = User.objects.filter(username=options["user"]).first()
        if not user:
            raise CommandError(f"Não existe nenhuma conta com o username '{options['user']}'.")

        variant = (options["variant"] or "").upper()
        if not variant:
            profile = UserProfile.objects.filter(user=user).first()
            variant = (profile.active_variant if profile else "UK") or "UK"

        progress = UserProgress.objects.filter(user=user, variant=variant).first()
        if not progress:
            raise CommandError(
                f"A conta '{user.username}' não tem percurso na variante {variant}. "
                f"Variantes com percurso: "
                f"{', '.join(UserProgress.objects.filter(user=user).values_list('variant', flat=True)) or 'nenhuma'}."
            )

        # O exame é de um nível, não de uma unidade: trata-se aqui e sai.
        if options["pass_exam"]:
            self._exam(
                user=user, variant=variant, progress=progress,
                level_code=(options["level"] or progress.current_roadmap_level or "").upper(),
                undo=options["undo"], dry_run=options["dry_run"],
                scores=self._exam_scores(options["exam_scores"]), demo=options["demo"],
            )
            return

        unit_code = options["unit"] or progress.current_unit_code
        if not unit_code:
            raise CommandError("O aluno não tem unidade actual; indica uma com --unit.")
        unit = CurriculumUnit.objects.select_related("level").filter(code=unit_code).first()
        if not unit:
            raise CommandError(f"Não existe nenhuma unidade com o código '{unit_code}'.")

        existentes = unit_steps(unit)
        if options["all_steps"]:
            pedidos = list(existentes)
        else:
            pedidos = list(options["steps"])
            # "progress_check" não é um step de lição: quem o fecha é a
            # --complete-unit, que escreve o step e a unidade de uma vez.
            if "progress_check" in pedidos:
                raise CommandError(
                    "O 'progress_check' não se marca com --steps: usa --complete-unit, "
                    "que escreve o step e fecha a unidade pela mesma função da aprovação real."
                )
            desconhecidos = [step for step in pedidos if step not in existentes]
            if desconhecidos:
                raise CommandError(
                    f"A unidade {unit.code} não tem o(s) step(s) {', '.join(desconhecidos)}. "
                    f"Tem: {', '.join(existentes) or 'nenhum (unidade sem guiões carregados)'}."
                )

        if not pedidos and not fechar_unidade:
            raise CommandError(
                "Não há nada a fazer: indica --steps, --all-steps, --complete-unit ou --pass-check."
            )

        self.stdout.write(f"Conta   : {user.username} ({variant})")
        self.stdout.write(f"Unidade : {unit.code} — {unit.title}")
        self.stdout.write(f"Agora   : unidade {progress.current_unit_code or '—'}, step {progress.current_step_id}")

        if options["dry_run"]:
            acção = "tiraria" if options["undo"] else "marcaria"
            self.stdout.write(self.style.WARNING(f"[dry-run] {acção}: {', '.join(pedidos) or '(nenhum step)'}"))
            if fechar_unidade:
                self.stdout.write(self.style.WARNING(
                    f"[dry-run] {acção} a conclusão da unidade {unit.code}"
                ))
            if options["pass_check"]:
                alvo = (
                    "apagaria as tentativas escritas por este comando"
                    if options["undo"]
                    else "escreveria uma tentativa aprovada"
                )
                self.stdout.write(self.style.WARNING(f"[dry-run] {alvo} na unidade {unit.code}"))
            return

        if options["undo"]:
            if options["pass_check"]:
                apagadas, _ = ProgressCheckSession.objects.filter(
                    user=user, unit=unit, variant=variant, feedback__unlocked_by_command=True,
                ).delete()
                self.stdout.write(self.style.SUCCESS(
                    f"✓ Tentativas escritas por este comando apagadas: {apagadas}"
                ))
            self._undo(progress=progress, unit=unit, steps=pedidos, complete_unit=fechar_unidade)
        elif options["as_done"]:
            novos = self._steps_as_done(
                user=user, variant=variant, unit=unit, steps=pedidos, score=options["score"],
            )
            if novos:
                self.stdout.write(self.style.SUCCESS(
                    f"✓ Steps concluídos com sessão, relatório e tentativas: {', '.join(novos)}"
                ))
            elif pedidos:
                self.stdout.write("  Steps: já estavam todos concluídos.")
        else:
            novos = steps_mark_completed(user=user, variant=variant, unit=unit, steps=pedidos)
            if novos:
                self.stdout.write(self.style.SUCCESS(f"✓ Steps marcados: {', '.join(novos)}"))
            elif pedidos:
                self.stdout.write("  Steps: já estavam todos marcados.")
            if options["pass_check"]:
                sessão = ProgressCheckSession.objects.create(
                    user=user, unit=unit, variant=variant,
                    status="completed", score=100.0, passed=True, completed_at=timezone.now(),
                    listening_score=100.0, reading_use_of_english_score=100.0,
                    writing_score=100.0, speaking_score=100.0,
                    # A marca que o --undo procura, e que no admin distingue
                    # esta tentativa de uma que alguém fez.
                    feedback={"unlocked_by_command": True},
                )
                self.stdout.write(self.style.SUCCESS(
                    f"✓ Tentativa aprovada escrita no histórico (sessão {sessão.id}, 100%)"
                ))
            if fechar_unidade:
                progress_update(
                    user=user, variant=variant,
                    completed_step="progress_check", completed_unit=unit.code,
                )
                self.stdout.write(self.style.SUCCESS(f"✓ Unidade {unit.code} concluída"))

        progress.refresh_from_db()
        self.stdout.write(f"Fica    : unidade {progress.current_unit_code or '—'}, step {progress.current_step_id}")
        self.stdout.write(f"  Nível do roadmap : {progress.current_roadmap_level}")
        self.stdout.write(f"  Unidades feitas  : {', '.join(progress.completed_units) or 'nenhuma'}")
        if fechar_unidade and not options["undo"] and unit.code != progress.current_unit_code:
            self.stdout.write(self.style.WARNING(
                "  A unidade entrou nas concluídas mas o aluno não avançou: "
                "só avança quando a unidade concluída é a actual (a regra do percurso a sério)."
            ))


    def _steps_as_done(self, *, user, variant, unit, steps, score):
        """
        Escreve cada step como o aluno o deixa ao concluí-lo, pelo
        `complete_lesson_step` de _data_commands_shared.py, que usa as mesmas
        funções de uma lição a sério: o `grade_exercise` do banco sobre o
        conteúdo real do guião, as frases a rever do `engine.correct_sentence`,
        a LessonStepSession com esse estado e o fecho por
        `completion.step_completion_record`, que escreve o relatório no
        completed_steps_log e grava as tentativas para o Practice.

        Um step já concluído é saltado, e um sem guião nesta variante fica por
        concluir, com um aviso.

        Returns:
            Os steps concluídos agora, pela ordem da unidade.
        """
        from api.models import UserProgress

        from ._data_commands_shared import complete_lesson_step

        # Conferido aqui e não só no helper, para o erro nomear a opção.
        if not 0 <= score <= 100:
            raise CommandError(f"--score está entre 0 e 100; recebeu {score}.")

        progresso = UserProgress.objects.filter(user=user, variant=variant).first()
        feitos = set((progresso.completed_steps if progresso else []) or [])
        concluidos = []
        for step in steps:
            if f"{unit.code}:{step}" in feitos:
                continue
            if not complete_lesson_step(
                user=user, unit=unit, variant=variant, step=step, score=score,
            ):
                self.stdout.write(self.style.WARNING(
                    f"  {step}: sem guião carregado nesta variante — não é concluído."
                ))
                continue
            concluidos.append(step)
        return concluidos

    # Marca com que as sessões escritas aqui se reconhecem. Vai em
    # partial_answers, que é o estado de uma sessão a decorrer e não diz nada
    # numa já concluída, e com o prefixo "_" que o exam.py já usa nesse campo
    # para as suas chaves internas (services/exam/exam.py:_long_turn_generated).
    # O valor da marca é a posição do aluno antes do exame: nível, nível do
    # roadmap, unidade e step. Sem isto o --undo tinha de adivinhar para onde
    # devolvê-lo e devolvia-o sempre ao fim do nível, que estava errado para
    # quem corresse o --pass-exam a meio dele.
    MARCA_DO_COMANDO = "_unlocked_by_command"

    # Os componentes que uma nota de --exam-scores pode nomear, e o campo de
    # cada um na ExamSession.
    EXAM_SCORE_FIELDS = {
        "reading": "reading_score",
        "use_of_english": "use_of_english_score",
        "writing": "writing_score",
        "listening": "listening_score",
        "speaking": "speaking_score",
    }

    def _exam_scores(self, pares: list[str]) -> dict[str, float]:
        """
        As notas de --exam-scores, como {componente: nota}. Vazio sem nenhuma.

        Raises:
            CommandError: componente desconhecido, formato sem "=" ou nota fora
            de 0–100.
        """
        notas: dict[str, float] = {}
        for par in pares:
            if "=" not in par:
                raise CommandError(f"--exam-scores espera MÓDULO=NOTA; recebeu '{par}'.")
            modulo, _, valor = par.partition("=")
            modulo = modulo.strip().lower()
            if modulo not in self.EXAM_SCORE_FIELDS:
                raise CommandError(
                    f"Componente desconhecido '{modulo}'. "
                    f"Conhecidos: {', '.join(sorted(self.EXAM_SCORE_FIELDS))}."
                )
            try:
                nota = float(valor)
            except ValueError as exc:
                raise CommandError(f"A nota de '{modulo}' não é um número: '{valor}'.") from exc
            if not 0 <= nota <= 100:
                raise CommandError(f"A nota de '{modulo}' tem de estar entre 0 e 100; recebeu {nota}.")
            notas[modulo] = nota
        return notas

    def _exam(self, *, user, variant, progress, level_code, undo, dry_run, scores=None, demo=False):
        """
        Dá o exame desse nível por feito e passado, ou desfaz o que este
        comando escreveu.

        A progressão não é escrita aqui: a sessão leva 100 em todos os
        componentes e é o próprio exam_complete que a corrige, decide o nível
        certificado e move o aluno. Copiar essa regra para dentro de um comando
        de teste era garantir que as duas divergiam.
        """
        from api.models import CurriculumLevel, CurriculumUnit, ExamSession
        from api.services.exam.exam import READING_NO_SEPARATE_USE_OF_ENGLISH_LEVELS, exam_complete

        nivel = CurriculumLevel.objects.filter(code=level_code).first()
        if not nivel:
            raise CommandError(f"Não existe nenhum nível com o código '{level_code}'.")

        self.stdout.write(f"Conta   : {user.username} ({variant})")
        self.stdout.write(f"Exame   : {nivel.code} — {nivel.title}")
        self.stdout.write(f"Agora   : nível {progress.current_roadmap_level}, "
                          f"unidade {progress.current_unit_code or '—'}, step {progress.current_step_id}")

        marcadas = ExamSession.objects.filter(
            user=user, level=nivel.code, variant=variant,
            partial_answers__has_key=self.MARCA_DO_COMANDO,
        )

        if dry_run:
            if undo:
                self.stdout.write(self.style.WARNING(
                    f"[dry-run] apagaria {marcadas.count()} sessão(ões) de exame escritas por este "
                    f"comando e devolveria o aluno à posição guardada em cada uma"
                ))
            else:
                self.stdout.write(self.style.WARNING(
                    f"[dry-run] escreveria e corrigiria um exame de {nivel.code} com 100 em todos "
                    f"os componentes"
                ))
            return

        if undo:
            # A posição guardada é a da sessão mais antiga: correr o --pass-exam
            # duas vezes e desfazer uma vez devolve o aluno ao antes de tudo.
            anterior = marcadas.order_by("created_at").first()
            guardada = (anterior.partial_answers or {}).get(self.MARCA_DO_COMANDO) if anterior else None
            apagadas, _ = marcadas.delete()
            progress.level_tests = {k: v for k, v in (progress.level_tests or {}).items() if k != nivel.code}
            campos = ["level_tests"]

            if isinstance(guardada, dict) and guardada.get("unit_code"):
                unidade = CurriculumUnit.objects.select_related("level").filter(
                    code=guardada["unit_code"],
                ).first()
                if unidade:
                    progress.current_level = unidade.level
                    progress.current_unit = unidade
                    progress.current_unit_code = unidade.code
                    progress.current_step_id = guardada.get("step_id") or "lesson_intro"
                    progress.current_roadmap_level = guardada.get("roadmap_level") or nivel.code
                    campos += [
                        "current_level", "current_unit", "current_unit_code",
                        "current_step_id", "current_roadmap_level",
                    ]
            else:
                # Sessão escrita antes de a posição passar a ser guardada: o
                # aluno não é movido, porque adivinhar para onde é como este
                # comando já estragou um percurso uma vez.
                self.stdout.write(self.style.WARNING(
                    "  A sessão não trazia a posição anterior: a nota saiu de level_tests, mas o "
                    "aluno fica onde está. Repõe-no com --unit <código> --complete-unit --undo."
                ))

            progress.save(update_fields=[*campos, "updated_at"])
            self.stdout.write(self.style.SUCCESS(
                f"✓ Sessões de exame apagadas: {apagadas}; nota de {nivel.code} retirada de level_tests"
            ))
        else:
            notas = {
                "reading_score": 100.0, "writing_score": 100.0,
                "listening_score": 100.0, "speaking_score": 100.0,
            }
            # O Use of English só é componente à parte do B2 para cima; nos
            # níveis abaixo fica a NULL, como num exame a sério.
            if nivel.code not in READING_NO_SEPARATE_USE_OF_ENGLISH_LEVELS:
                notas["use_of_english_score"] = 100.0
            for modulo, nota in (scores or {}).items():
                campo = self.EXAM_SCORE_FIELDS[modulo]
                if campo not in notas:
                    raise CommandError(
                        f"O {nivel.code} não tem o componente '{modulo}' à parte; "
                        f"tem: {', '.join(sorted(k for k, c in self.EXAM_SCORE_FIELDS.items() if c in notas))}."
                    )
                notas[campo] = nota
            sessão = ExamSession.objects.create(
                user=user, level=nivel.code, variant=variant, status="in_progress",
                curriculum_level=nivel, mic_available=True,
                # A mesma marca que o exam_start põe numa sessão aberta pela
                # flag level_exam_unlocked com unidades por fazer: o
                # exam_complete lê-a e não certifica nem mexe no percurso.
                demo=demo,
                partial_answers={self.MARCA_DO_COMANDO: {
                    "roadmap_level": progress.current_roadmap_level,
                    "unit_code": progress.current_unit_code,
                    "step_id": progress.current_step_id,
                }},
                **notas,
            )
            resultado = exam_complete(user=user, session_id=sessão.id)
            self.stdout.write(self.style.SUCCESS(
                f"✓ Exame de {nivel.code} corrigido pelo exam_complete (sessão {sessão.id}): "
                f"{resultado['percentage']:.0f}%, certifica {resultado['certified_level'] or 'nada'}"
            ))

        progress.refresh_from_db()
        self.stdout.write(f"Fica    : nível {progress.current_roadmap_level}, "
                          f"unidade {progress.current_unit_code or '—'}, step {progress.current_step_id}")
        self.stdout.write(f"  Níveis com exame feito: {', '.join(sorted(progress.level_tests)) or 'nenhum'}")

    def _undo(self, *, progress, unit, steps: list[str], complete_unit: bool) -> None:
        """
        Tira as marcas deste comando.

        Escreve as listas directamente, e não por um serviço: nenhum caminho da
        app desmarca um step, por isso não há regra de negócio a reutilizar
        aqui. Com `complete_unit`, o aluno volta a ficar nesta unidade, no
        Progress Check, que é o estado de onde o ensaio se repete.
        """
        chaves = {f"{unit.code}:{step}" for step in steps}
        if complete_unit:
            chaves.add(f"{unit.code}:progress_check")

        with transaction.atomic():
            progress.completed_steps = [key for key in (progress.completed_steps or []) if key not in chaves]
            progress.completed_steps_log = [
                entry for entry in (progress.completed_steps_log or [])
                if entry.get("step_key") not in chaves
            ]
            fields = ["completed_steps", "completed_steps_log"]

            if complete_unit:
                progress.completed_units = [
                    code for code in (progress.completed_units or []) if code != unit.code
                ]
                progress.completed_units_log = [
                    entry for entry in (progress.completed_units_log or [])
                    if entry.get("unit_code") != unit.code
                ]
                progress.current_level = unit.level
                progress.current_unit = unit
                progress.current_unit_code = unit.code
                progress.current_step_id = "progress_check"
                if unit.level:
                    progress.current_roadmap_level = unit.level.code
                fields += [
                    "completed_units", "completed_units_log", "current_level",
                    "current_unit", "current_unit_code", "current_step_id",
                    "current_roadmap_level",
                ]
            progress.save(update_fields=[*fields, "updated_at"])

        self.stdout.write(self.style.SUCCESS(
            f"✓ Marcas retiradas: {', '.join(sorted(chaves)) or 'nenhuma'}"
        ))
