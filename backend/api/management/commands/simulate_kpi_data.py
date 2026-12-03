"""
Comando de gestão: simulate_kpi_data

Gera utilizadores e actividade fictícios para os KPIs agregados do dashboard
de analytics (/admin/analytics/, selectors/analytics.py) terem dados para
mostrar.

Os utilizadores são repartidos por PROFILES, que são os oito tipos de aluno
que fazem os painéis ter degraus: quem se inscreveu e nunca verificou o email,
quem verificou e não passou do onboarding, o aluno regular, quem desistiu a
meio de um exame, quem teve uma falha técnica, quem está preso no mesmo
Progress Check, quem levou avisos no free talk e quem está bloqueado agora. A
repartição é feita por profile_plan, sem sorteio: com a mesma --num-users sai
sempre o mesmo número de cada.

Cada utilizador com o onboarding terminado tem username com o prefixo
DEMO_PREFIX e:
  - um nível de placement e um nível actual sorteados com LEVEL_WEIGHTS, com
    as unidades concluídas só entre os dois (mais utilizadores em
    níveis baixos);
  - todas as unidades dos níveis anteriores concluídas, cada uma com
    Progress Checks (a maioria passa à primeira; ~30% falha 1–2 vezes antes)
    e um exame de nível aprovado por nível;
  - parte das unidades do nível actual concluídas, com a sessão de cada step
    de lição que tenha guião, o relatório do fim de cada step no
    completed_steps_log, e tentativas do banco do Practice levadas até ao fim
    (LearningAttempt + PracticeCompletion);
  - streak, tempo de estudo e datas espalhadas pelos últimos 120 dias;
  - uma tentativa de placement.

O resultado do exame (nível certificado, aprovação) é calculado com
determine_certified_level, a mesma função usada pelo exame real. As frases a
rever de um step saem de engine.correct_sentence, a mesma que o resumo do fim
mostra ao aluno, sobre os guiões verdadeiros; as tentativas do Practice
apontam para PracticeExercise reais, porque practice_activity_get descarta em
silêncio qualquer item_key que não aponte para um exercício que exista.

O que estas sessões de lição **não** trazem é a conversa: `state["events"]`
fica vazio, porque correr o guião a sério precisa do modelo. Os painéis lêem
`state["scores"]`, `state["misses"]` e `completed`, e é isso que fica escrito.

--clear apaga antes os utilizadores DEMO_PREFIX* e, por CASCADE, a sua
actividade. PlacementAttempt não tem utilizador associado e não é apagado
por --clear; para limpar as tentativas acumuladas usa flush_placement_attempts.
Sem --clear, correr o comando outra vez acrescenta sessões e tentativas aos
mesmos utilizadores, e as contagens dos painéis sobem sem os alunos mudarem.

Uso:
    python manage.py simulate_kpi_data --clear
    python manage.py simulate_kpi_data --num-users 100 --clear
    python manage.py simulate_kpi_data --seed 7 --clear
    python manage.py simulate_kpi_data --clear --num-users 0     só apaga os utilizadores demo
"""
from __future__ import annotations

import hashlib
import random
from dataclasses import dataclass
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from ._data_commands_shared import add_production_guard, refuse_in_production

User = get_user_model()

# Prefixo de todos os usernames criados; é também o filtro de --clear.
DEMO_PREFIX = "demo_"

# Níveis CEFR, por ordem.
LEVEL_ORDER = ["A1", "A2", "B1", "B2", "C1", "C2"]

# Peso relativo de cada nível de LEVEL_ORDER no sorteio do nível actual.
LEVEL_WEIGHTS = [30, 25, 20, 12, 8, 5]

# Campos de pontuação por componente de ExamSession.
SCORE_COMPONENTS = [
    "reading_score", "use_of_english_score", "writing_score",
    "listening_score", "speaking_score",
]

# Limites de θ usados para converter θ sorteado num nível fictício:
# θ < -2.0 → A1, < -1.0 → A2, < 0.0 → B1, < 1.0 → B2, < 2.0 → C1, resto → C2.
THETA_LEVEL_BOUNDS = [-2.0, -1.0, 0.0, 1.0, 2.0]

# Motivos de abandono que o servidor recebe do browser
# (frontend/src/hooks/chat/assessment/useAssessmentGuard.ts, AbandonReason).
ABANDON_REASONS = ["visibility_lost", "fullscreen_exit", "manual_exit"]

# Probabilidade de falhar uma pergunta, antes de entrar a capacidade do aluno.
EASIEST_QUESTION = 0.05
HARDEST_QUESTION = 0.60

# Capacidade de um aluno: multiplica a dificuldade de cada pergunta. Abaixo de
# 1 falha menos do que a média, acima falha mais.
ABILITY_RANGE = (0.5, 1.6)

# Tecto da probabilidade de falha depois de entrar a capacidade: ninguém falha
# tudo, nem no pior par de aluno e pergunta.
MAX_MISS_CHANCE = 0.9

# Exercícios do banco que cada aluno faz por unidade concluída.
PRACTICE_PER_UNIT = (3, 8)


# ─── PERFIS ─────────────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class Profile:
    """
    Um tipo de aluno demo: até onde chegou e o que o prende.

    `weight` é a quota do perfil no total de utilizadores (ver profile_plan).
    Um perfil sem o onboarding terminado não tem UserProgress nenhum, porque é
    progress_init que o cria no fim do onboarding: fica no funil e fora de
    learner_ids, que é o que faz o funil ter degraus.
    """

    name: str
    weight: int
    # O que a linha de resumo do comando escreve sobre o perfil.
    label: str
    email_verified: bool = True
    onboarding_completed: bool = True
    # Estado da sessão de exame do nível actual: "" deixa-a ao sorteio.
    exam_status: str = ""
    # True deixa a unidade seguinte com três reprovações e nenhuma aprovação.
    stuck_on_progress_check: bool = False
    # "" sem moderação, "warned" com avisos em vigor, "blocked" bloqueado agora.
    moderation: str = ""


# Os sete tipos de aluno e a quota de cada um. Os pesos somam 100, por isso
# lêem-se como percentagens.
PROFILES = (
    Profile("signed_up", 8, "conta criada, email por verificar",
            email_verified=False, onboarding_completed=False),
    Profile("verified", 7, "email verificado, onboarding por terminar",
            onboarding_completed=False),
    Profile("regular", 52, "a estudar"),
    Profile("exam_dropout", 12, "desistiu a meio do exame", exam_status="abandoned"),
    Profile("exam_failure", 4, "exame com falha técnica", exam_status="technical_failure"),
    Profile("stuck", 9, "preso no mesmo Progress Check", stuck_on_progress_check=True),
    Profile("warned", 5, "com avisos no free talk", moderation="warned"),
    Profile("blocked", 3, "bloqueado no free talk agora", moderation="blocked"),
)


def profile_plan(num_users: int) -> list[Profile]:
    """
    Reparte `num_users` pelos perfis, pelo método dos maiores restos: cada
    perfil leva a parte inteira da sua quota e os lugares que sobram vão para
    os maiores restos, por ordem.

    Não há sorteio nenhum aqui: com o mesmo número de utilizadores sai sempre
    a mesma contagem por perfil, e é isso que permite declarar a composição da
    amostra debaixo de uma figura. Com poucos utilizadores, os perfis de quota
    mais pequena podem não sair nenhuma vez.

    Returns:
        A lista dos perfis, um por utilizador, pela ordem de PROFILES.
    """
    total = sum(p.weight for p in PROFILES)
    quotas = [(p, num_users * p.weight / total) for p in PROFILES]
    plano = [p for p, quota in quotas for _ in range(int(quota))]
    sobras = sorted(quotas, key=lambda par: (-(par[1] - int(par[1])), par[0].name))
    while len(plano) < num_users and sobras:
        plano.append(sobras[len(plano) % len(sobras)][0])
    return plano


def question_difficulty(key: str) -> float:
    """
    Dificuldade de uma pergunta, entre EASIEST_QUESTION e HARDEST_QUESTION,
    derivada da sua chave.

    A dificuldade tem de ser a mesma para todos os alunos, ou o painel das
    lições mostrava ruído em vez das perguntas que custam mesmo. Vem de um
    resumo criptográfico e não do hash() do Python: esse é aleatorizado a cada
    processo, e a mesma --seed dava listas de erros diferentes em cada corrida.

    Args:
        key: identifica a pergunta ("A1_U1:vocabulary:jobs:3").
    """
    resumo = hashlib.blake2b(key.encode("utf-8"), digest_size=8).digest()
    fraccao = int.from_bytes(resumo, "big") / (2 ** 64 - 1)
    return EASIEST_QUESTION + fraccao * (HARDEST_QUESTION - EASIEST_QUESTION)


def missed_questions(questions: list[dict], prefix: str, ability: float) -> list[dict]:
    """
    As perguntas que este aluno falha à primeira.

    Args:
        questions: as perguntas do exercício, como estão no guião.
        prefix:    o que identifica o exercício, para a chave da dificuldade.
        ability:   multiplica a dificuldade de cada pergunta (ABILITY_RANGE).
    """
    falhadas = []
    for question in questions:
        chance = min(MAX_MISS_CHANCE, question_difficulty(f"{prefix}:{question.get('number')}") * ability)
        if random.random() < chance:
            falhadas.append(question)
    return falhadas


class Command(BaseCommand):
    """
    Gera utilizadores e actividade fictícios para os KPIs agregados do
    painel de analytics terem dados para mostrar.
    """
    help = "Gera utilizadores e actividade fictícios para os KPIs agregados"

    def add_arguments(self, parser):
        """--num-users, --clear, --seed e a guarda de produção."""
        parser.add_argument("--num-users", type=int, default=60, help="Utilizadores a gerar (default: 60; 0 com --clear só limpa)")
        parser.add_argument("--clear", action="store_true", help=f"Apaga antes os utilizadores {DEMO_PREFIX}*")
        parser.add_argument("--seed", type=int, default=42, help="Semente aleatória, para resultados reprodutíveis")
        add_production_guard(parser)

    def handle(self, *args, **options):
        """Gera os utilizadores numa transacção e mostra a composição da amostra."""
        from api.models import CurriculumLevel, CurriculumUnit

        refuse_in_production("simulate_kpi_data", options)
        if options["num_users"] < 0:
            raise CommandError("--num-users não pode ser negativo")
        random.seed(options["seed"])
        # Guiões e exercícios do banco por (unidade, variante), lidos à medida
        # que forem precisos: um aluno do A1 não faz ler o currículo todo.
        self._scripts: dict[tuple, list] = {}
        self._exercises: dict[tuple, list] = {}

        levels = {lvl.code: lvl for lvl in CurriculumLevel.objects.filter(active=True)}
        if not levels:
            raise CommandError("Nenhum CurriculumLevel activo — corre load_lessons primeiro.")
        units_by_level = {
            code: list(CurriculumUnit.objects.filter(level=lvl, active=True).order_by("order"))
            for code, lvl in levels.items()
        }

        plan = profile_plan(options["num_users"])
        # A ordem baralha-se para os índices dos usernames não agruparem os
        # perfis; a contagem de cada um não muda.
        random.shuffle(plan)

        with transaction.atomic():
            if options["clear"]:
                count, _ = User.objects.filter(username__startswith=DEMO_PREFIX).delete()
                self.stdout.write(self.style.WARNING(f"Removidos {count} registo(s) de utilizadores {DEMO_PREFIX}*"))
            for index, profile in enumerate(plan):
                self._create_demo_user(index, profile, levels, units_by_level)

        self.stdout.write(self.style.SUCCESS(f"✓ {len(plan)} utilizador(es) demo criado(s)/actualizado(s)"))
        for candidate in PROFILES:
            total = sum(1 for profile in plan if profile is candidate)
            if total:
                self.stdout.write(f"  {total:4}  {candidate.label}")
        self.stdout.write("KPIs em /admin/analytics/")

    # ─── UM UTILIZADOR ──────────────────────────────────────────────────────────

    def _create_demo_user(self, index: int, profile: Profile, levels: dict, units_by_level: dict) -> None:
        """
        Cria ou actualiza o utilizador demo número `index` com o perfil dado.

        Quem não terminou o onboarding fica-se pela conta e pelo UserProfile:
        sem UserProgress não há percurso, e é assim que o funil perde gente
        entre a conta criada e o primeiro step.
        """
        from api.models import StudyDay, UserProfile, UserProgress

        now = timezone.now()
        username = f"{DEMO_PREFIX}user_{index:04d}"
        joined_at = now - timedelta(days=random.randint(1, 120))

        user, _ = User.objects.get_or_create(username=username, defaults={"email": f"{username}@demo.anglobot.test"})
        user.set_unusable_password()
        user.save()
        # date_joined não é alterável via save() com um valor atribuído depois da criação; update() escreve directo.
        User.objects.filter(pk=user.pk).update(date_joined=joined_at)

        variant = random.choice(["UK", "US"])
        account, _ = UserProfile.objects.get_or_create(user=user)
        account.display_name = f"Demo User {index:04d}"
        account.native_language = random.choice(["pt-PT", "pt-BR", "es"])
        account.active_variant = variant
        account.email_verified = profile.email_verified
        account.onboarding_completed = profile.onboarding_completed
        account.save()

        if not profile.onboarding_completed:
            return

        ability = random.uniform(*ABILITY_RANGE)
        reached_index = random.choices(range(len(LEVEL_ORDER)), weights=LEVEL_WEIGHTS, k=1)[0]
        current_level_code = LEVEL_ORDER[reached_index]
        # O teste de nivelamento pode ter colocado o utilizador em qualquer
        # nível até ao que ele atingiu, e os níveis abaixo desse nunca são
        # feitos: o roadmap começa no nível do placement
        # (selectors/curriculum:roadmap_floor_level). A distribuição é a mesma
        # dos níveis atingidos, limitada ao nível actual.
        placement_index = random.choices(
            range(reached_index + 1), weights=LEVEL_WEIGHTS[: reached_index + 1], k=1,
        )[0]
        placement_level_code = LEVEL_ORDER[placement_index]
        streak = self._realistic_streak()

        progress, _ = UserProgress.objects.get_or_create(user=user, variant=variant)
        progress.placement_level = placement_level_code
        progress.current_roadmap_level = current_level_code
        progress.current_level = levels.get(current_level_code)
        progress.current_streak = streak
        progress.longest_streak = streak + random.randint(0, 10)
        progress.last_activity_date = (now - timedelta(days=random.randint(0, 2))).date()
        progress.last_study_at = now - timedelta(hours=random.randint(1, 48))
        # O estudo por dia (StudyDay) dos últimos `streak` dias, que alimenta a
        # retenção e os activos por semana do painel; o total é a soma.
        study_total = 0
        for back in range(streak):
            seconds = random.randint(300, 1800)
            study_total += seconds
            StudyDay.objects.update_or_create(
                user=user, variant=variant, date=progress.last_activity_date - timedelta(days=back),
                defaults={"seconds": seconds},
            )
        progress.total_study_seconds = study_total

        completed_units: list[str] = []
        completed_units_log: list[dict] = []
        completed_steps: list[str] = []
        completed_steps_log: list[dict] = []
        walk_date = joined_at

        def complete_unit(unit) -> None:
            """Regista a conclusão de uma unidade com tudo o que ela produz, avançando walk_date."""
            nonlocal walk_date
            walk_date += timedelta(days=random.randint(1, 5))
            completed_units.append(unit.code)
            completed_units_log.append({"unit_code": unit.code, "completed_at": walk_date.isoformat()})
            steps = self._create_lesson_sessions(
                user=user, unit=unit, variant=variant, ability=ability, date=walk_date, unfinished=None,
            )
            for step, report in steps:
                step_key = f"{unit.code}:{step}"
                completed_steps.append(step_key)
                # "step_key" e não "step": é por esta chave que o perfil
                # (selectors/user/progress.py) e o --undo do unlock_steps lêem o
                # log, e uma entrada com outra chave é saltada em silêncio.
                completed_steps_log.append({
                    "step_key": step_key,
                    "completed_at": walk_date.isoformat(),
                    "report": report,
                })
            self._create_practice_attempts(
                user=user, unit=unit, variant=variant, ability=ability, date=walk_date,
            )
            self._create_progress_checks(user=user, unit=unit, variant=variant, date=walk_date)

        for level_code in LEVEL_ORDER[placement_index:reached_index]:
            for unit in units_by_level.get(level_code, []):
                complete_unit(unit)
            walk_date += timedelta(days=random.randint(1, 7))
            self._create_exam_session(
                user=user, level_code=level_code, variant=variant, date=walk_date,
                status="completed", force_pass=True,
            )

        current_units = units_by_level.get(current_level_code, [])
        done_here = random.randint(0, max(0, len(current_units) - 1))
        for unit in current_units[:done_here]:
            complete_unit(unit)

        # A unidade onde o aluno está agora: o step a meio é o que faz a taxa
        # de conclusão dos steps não ser 100% em lado nenhum.
        current_unit = current_units[done_here] if done_here < len(current_units) else None
        if current_unit is not None:
            walk_date += timedelta(days=random.randint(1, 4))
            self._create_lesson_sessions(
                user=user, unit=current_unit, variant=variant, ability=ability,
                date=walk_date, unfinished=not profile.stuck_on_progress_check,
            )
            if profile.stuck_on_progress_check:
                self._create_progress_checks(
                    user=user, unit=current_unit, variant=variant, date=walk_date, stuck=True,
                )
            progress.current_unit = current_unit
            progress.current_unit_code = current_unit.code
            progress.current_step_id = random.choice(
                [step for step, _script, _exercises in self._unit_scripts(current_unit, variant)]
                or ["vocabulary"],
            )

        self._create_current_level_exam(
            user=user, profile=profile, level_code=current_level_code, variant=variant, date=walk_date,
        )

        progress.completed_units = completed_units
        progress.completed_units_log = completed_units_log
        progress.completed_steps = completed_steps
        progress.completed_steps_log = completed_steps_log
        progress.save()

        if profile.moderation:
            self._create_moderation(user=user, kind=profile.moderation, now=now)
        self._create_placement_attempt(date=joined_at, level_code=placement_level_code)

    @staticmethod
    def _realistic_streak() -> int:
        """Streak em dias: 60% entre 0 e 5, 30% entre 6 e 20, 10% entre 21 e 60."""
        roll = random.random()
        if roll < 0.6:
            return random.randint(0, 5)
        if roll < 0.9:
            return random.randint(6, 20)
        return random.randint(21, 60)

    # ─── LIÇÕES COM GUIÃO ───────────────────────────────────────────────────────

    def _unit_scripts(self, unit, variant: str) -> list[tuple]:
        """
        Os steps com guião de uma unidade e variante, em cache.

        Returns:
            [(step, guião, [(id do bloco, exercise_type, content)])] — só os
            steps cujo guião está no motor novo. O guião inteiro é preciso para
            o `summary_report` contar as áreas do relatório do fim.
        """
        from api.models import LessonStepContent

        key = (unit.id, variant)
        if key not in self._scripts:
            steps = []
            rows = LessonStepContent.objects.filter(
                unit=unit, variant=variant, active=True, content__engine=2,
            ).values_list("step", "content")
            for step, content in rows:
                blocks = content.get("blocks") or []
                exercises = [
                    (block.get("id"), block.get("exercise_type"), block.get("content") or {})
                    for block in blocks
                    if block.get("type") == "exercise" and block.get("content")
                ]
                steps.append((step, content, exercises))
            self._scripts[key] = steps
        return self._scripts[key]

    def _create_lesson_sessions(self, *, user, unit, variant: str, ability: float, date, unfinished) -> list[str]:
        """
        Cria a sessão de cada step com guião de uma unidade.

        Args:
            unfinished: None conclui todos os steps; True deixa o último por
                acabar, com só parte dos exercícios corrigidos; False concluiu
                todos, mas sem contar como unidade concluída.

        Returns:
            [(step concluído, relatório do fim)].
        """
        from api.models import LessonStepSession
        from api.services.lesson.script.engine import correct_sentence, new_state, summary_report

        steps = self._unit_scripts(unit, variant)
        concluidos = []
        for index, (step, script, exercises) in enumerate(steps):
            total_blocks = len(script.get("blocks") or [])
            last = index == len(steps) - 1
            completed = not (unfinished and last)
            state = new_state()
            # Num step a meio, o aluno só corrigiu os exercícios até onde
            # chegou; num step concluído, todos.
            feitos = exercises if completed else exercises[: max(1, len(exercises) // 2)]
            for block_id, exercise_type, content in feitos:
                questions = content.get("questions") or []
                if not questions:
                    continue
                falhadas = missed_questions(questions, f"{unit.code}:{step}:{block_id}", ability)
                state["scores"][block_id] = {"correct": len(questions) - len(falhadas), "total": len(questions)}
                state["misses"][block_id] = [
                    correct_sentence(exercise_type, content, question) for question in falhadas
                ]
                state["attempts"][block_id] = 2 if falhadas else 1
                state["final"][block_id] = True
            state["position"] = total_blocks if completed else max(1, total_blocks // 2)
            state["done"] = completed
            # O relatório do fim, como o motor o conta: é dele que saem as áreas
            # a trabalhar que o perfil mostra e que as sugestões do Practice
            # usam para escolher o exercício (selectors/practice/suggestions.py).
            report = summary_report(script, state) if completed else None
            if report is not None:
                state["report"] = report
            session, _ = LessonStepSession.objects.update_or_create(
                user=user, unit=unit, variant=variant, step=step,
                defaults={"state": state, "completed": completed},
            )
            # created_at e updated_at são automáticos; o updated_at é o último
            # turno que o aluno deu no step e é por ele que se sabe há quanto
            # tempo está parado.
            LessonStepSession.objects.filter(pk=session.pk).update(created_at=date, updated_at=date)
            if completed:
                concluidos.append((step, report))
        return concluidos

    # ─── PRACTICE ───────────────────────────────────────────────────────────────

    def _unit_exercises(self, unit, variant: str) -> list[tuple]:
        """
        Os exercícios do banco de uma unidade e variante, em cache.

        Só entram os que têm perguntas: practice_activity_get mede os acertos
        à 1.ª por score/max_score, e nos tipos orais max_score conta ideias ou
        expressões ditas, que este comando não simula.

        Returns:
            [(id, skill, tema, [perguntas])]
        """
        from api.models import PracticeExercise

        key = (unit.id, variant)
        if key not in self._exercises:
            rows = PracticeExercise.objects.filter(
                unit=unit, variant=variant, active=True,
            ).values_list("id", "skill", "content")
            self._exercises[key] = [
                (exercise_id, skill, (content or {}).get("topic") or str(exercise_id),
                 (content or {}).get("questions") or [])
                for exercise_id, skill, content in rows
                if (content or {}).get("questions")
            ]
        return self._exercises[key]

    def _create_practice_attempts(self, *, user, unit, variant: str, ability: float, date) -> None:
        """
        Cria as 1.ªs tentativas do banco do Practice de uma unidade concluída.

        O aluno faz entre PRACTICE_PER_UNIT exercícios dos que a unidade tem. A
        chave é "bank:<id>" de um PracticeExercise verdadeiro, e cada tentativa
        leva a PracticeCompletion ao lado, como as escreve
        services/practice/practice_bank.py: sem ela o exercício conta como
        corrigido e abandonado, e a rotação, a grelha do skill e as sugestões
        não o vêem.
        """
        from api.models import LearningAttempt, PracticeCompletion

        exercises = self._unit_exercises(unit, variant)
        if not exercises:
            return
        quantos = min(len(exercises), random.randint(*PRACTICE_PER_UNIT))
        level = unit.level.code if unit.level else ""
        tentativas = []
        for exercise_id, skill, topic, questions in random.sample(exercises, quantos):
            # A chave da dificuldade sai do tema e nao do id da linha: o id
            # muda a cada load_all e a lista dos exercicios com menos acertos
            # mudava com ele, sem o conteudo ter mudado.
            falhadas = missed_questions(questions, f"{unit.code}:{skill}:{topic}", ability)
            tentativas.append(LearningAttempt(
                user=user, unit=unit, unit_code=unit.code, level=level, variant=variant,
                item_type=skill, item_key=f"bank:{exercise_id}", correct=not falhadas,
                score=len(questions) - len(falhadas), max_score=len(questions), source="verified",
            ))
        criadas = LearningAttempt.objects.bulk_create(tentativas)
        LearningAttempt.objects.filter(pk__in=[t.pk for t in criadas]).update(created_at=date)
        conclusoes = PracticeCompletion.objects.bulk_create([
            PracticeCompletion(user=user, exercise_id=int(t.item_key.removeprefix("bank:")))
            for t in criadas
        ])
        PracticeCompletion.objects.filter(pk__in=[c.pk for c in conclusoes]).update(created_at=date)

    # ─── AVALIAÇÕES ─────────────────────────────────────────────────────────────

    @staticmethod
    def _create_progress_checks(*, user, unit, variant: str, date, stuck: bool = False) -> None:
        """
        Cria as tentativas de Progress Check de uma unidade.

        Com `stuck`, três tentativas seguidas reprovadas e nenhuma aprovação —
        é o aluno que não sai da mesma unidade. Sem ele, 70% dos casos têm uma
        tentativa aprovada e 30% têm 2 ou 3, todas reprovadas excepto a última;
        um em cada oito deixa também uma tentativa abandonada. As notas ficam
        de um lado e do outro de PROGRESS_CHECK_PASS_THRESHOLD, e é dela que
        `passed` é derivado.
        """
        from api.models import ProgressCheckSession
        from api.selectors.progress_check.progress_check import PROGRESS_CHECK_PASS_THRESHOLD

        limiar = PROGRESS_CHECK_PASS_THRESHOLD
        if stuck:
            notas = [round(random.uniform(25, limiar - 1), 1) for _ in range(3)]
        else:
            attempts = random.randint(2, 3) if random.random() < 0.3 else 1
            notas = [round(random.uniform(25, limiar - 1), 1) for _ in range(attempts - 1)]
            notas.append(round(random.uniform(limiar + 1, 98), 1))
        for attempt, score in enumerate(notas):
            session = ProgressCheckSession.objects.create(
                user=user, unit=unit, variant=variant, status="completed",
                score=score, passed=score >= limiar,
            )
            attempt_date = date + timedelta(hours=attempt)
            ProgressCheckSession.objects.filter(pk=session.pk).update(
                started_at=attempt_date, completed_at=attempt_date,
            )
        if not stuck and random.random() < 0.125:
            session = ProgressCheckSession.objects.create(
                user=user, unit=unit, variant=variant, status="abandoned",
                abandoned_reason=random.choice(ABANDON_REASONS),
            )
            ProgressCheckSession.objects.filter(pk=session.pk).update(
                started_at=date - timedelta(hours=1), completed_at=None,
            )

    def _create_current_level_exam(self, *, user, profile: Profile, level_code: str, variant: str, date) -> None:
        """
        Cria a sessão de exame do nível actual, se houver.

        O perfil manda: quem desistiu deixa uma sessão abandonada e quem teve
        falha técnica deixa uma marcada como tal — nenhuma das duas tem notas,
        porque nenhum componente chegou a ser avaliado. Os restantes tentam o
        exame em cerca de um terço dos casos, com pontuação baixa, e um em
        vinte fica com o exame a meio.
        """
        if profile.exam_status:
            self._create_exam_session(
                user=user, level_code=level_code, variant=variant,
                date=date + timedelta(days=random.randint(1, 5)),
                status=profile.exam_status, force_pass=False,
            )
            return
        roll = random.random()
        if roll < 0.05:
            status = "in_progress"
        elif roll < 0.35:
            status = "completed"
        else:
            return
        self._create_exam_session(
            user=user, level_code=level_code, variant=variant,
            date=date + timedelta(days=random.randint(1, 5)),
            status=status, force_pass=False,
        )

    @staticmethod
    def _create_exam_session(*, user, level_code: str, variant: str, date, status: str, force_pass: bool) -> None:
        """
        Cria uma sessão de exame no estado dado.

        Só uma sessão concluída leva as 5 pontuações por componente: nas outras
        os campos ficam a NULL, como ficam quando o aluno sai a meio. Com
        force_pass as pontuações ficam à volta de 58–90 (maioria certifica o
        nível, parte desce um nível, poucos reprovam); sem force_pass à volta
        de 35–65. Nível certificado e aprovação vêm de determine_certified_level.
        """
        from api.models import ExamSession
        from api.models.exam.session import determine_certified_level

        campos: dict = {}
        if status == "completed":
            base = random.uniform(58, 90) if force_pass else random.uniform(35, 65)
            scores = {
                component: round(max(0.0, min(100.0, base + random.uniform(-12, 12))), 1)
                for component in SCORE_COMPONENTS
            }
            certified_level, _ = determine_certified_level(level_code, round(sum(scores.values()) / len(scores), 1))
            campos = {**scores, "certified_level": certified_level, "passed": certified_level is not None}
        elif status == "abandoned":
            campos = {"abandoned_reason": random.choice(ABANDON_REASONS)}

        session = ExamSession.objects.create(
            user=user, level=level_code, variant=variant, status=status, **campos,
        )
        ExamSession.objects.filter(pk=session.pk).update(
            created_at=date, completed_at=date if status == "completed" else None,
        )

    # ─── MODERAÇÃO E PLACEMENT ──────────────────────────────────────────────────

    @staticmethod
    def _create_moderation(*, user, kind: str, now) -> None:
        """
        Cria o estado de moderação do free talk de um aluno.

        Os dois estados são exclusivos, como em services/moderation/strikes.py:
        o terceiro palavrão bloqueia e esvazia a lista de avisos, por isso um
        aluno bloqueado não tem avisos em vigor. Os avisos ficam dentro das
        últimas 24 horas, que é a janela que conta.
        """
        from api.models import FreeTalkModeration

        if kind == "blocked":
            defaults = {
                "warnings": [],
                "blocked_until": now + timedelta(minutes=random.randint(5, 55)),
                "meaning_asked_at": None,
            }
        else:
            quantos = random.randint(1, 2)
            defaults = {
                "warnings": [(now - timedelta(hours=random.randint(1, 20))).isoformat() for _ in range(quantos)],
                "blocked_until": None,
                "meaning_asked_at": now - timedelta(hours=random.randint(1, 20)) if random.random() < 0.4 else None,
            }
        FreeTalkModeration.objects.update_or_create(user=user, defaults=defaults)

    @staticmethod
    def _create_placement_attempt(*, date, level_code: str) -> None:
        """
        Cria uma tentativa de placement com θ, SEM, número de perguntas e
        acertos plausíveis.

        O nível final é o nível onde o utilizador ficou colocado (o mesmo de
        UserProgress.placement_level, que decide onde o roadmap começa), e o θ
        é sorteado dentro da faixa desse nível em THETA_LEVEL_BOUNDS, para a
        tentativa e o progresso do mesmo utilizador não apontarem para níveis
        diferentes.
        """
        from api.models import PlacementAttempt

        index = LEVEL_ORDER.index(level_code)
        low = THETA_LEVEL_BOUNDS[index - 1] if index > 0 else -2.5
        high = THETA_LEVEL_BOUNDS[index] if index < len(THETA_LEVEL_BOUNDS) else 2.8
        theta = random.uniform(low, high)
        final_level = level_code
        num_questions = random.randint(14, 30)
        attempt = PlacementAttempt.objects.create(
            final_level=final_level, theta=round(theta, 3), sem=round(random.uniform(0.25, 0.9), 3),
            ci_low=final_level, ci_high=final_level, total_questions=num_questions,
            correct_count=random.randint(int(num_questions * 0.4), num_questions),
        )
        PlacementAttempt.objects.filter(pk=attempt.pk).update(completed_at=date)
