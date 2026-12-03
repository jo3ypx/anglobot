"""
Comando de gestão: simulate_suggestions

Cria um utilizador por cada motivo que a página "Suggested for you" do Practice
sabe dar (selectors/practice/suggestions.py) e imprime as sugestões que o
selector devolve a cada um. Serve para ver a área inteira sem percorrer o
roadmap à mão, e para apanhar uma regra que deixou de disparar.

Os seis cenários, todos sobre a mesma unidade:
  lesson_miss      steps concluídos com erros e nenhum exercício do banco feito;
  low_score        steps limpos e um exercício do banco levado até ao fim com
                   má pontuação;
  saved_material   steps limpos e uma secção da ficha guardada;
  weak_skill       steps limpos e vários exercícios de um skill mal feitos,
                   deixando pelo menos um por fazer;
  not_started      steps limpos e nada mais;
  nothing_left     steps limpos e todos os exercícios corrigíveis da unidade
                   feitos sem erros — a lista sai vazia.

O estado é escrito pelos mesmos caminhos da app: `complete_lesson_step`
(_data_commands_shared.py) fecha cada step pelo `step_completion_record`, que
grava o relatório no completed_steps_log e as tentativas da lição; uma tentativa
do banco é o par `attempt_record` + PracticeCompletion que o
services/practice/practice_bank.py escreve. Nada aqui inventa uma forma de
registo própria.

Cada cenário diz que motivo espera, e a tabela do fim marca-o ✓ ou ✗. Um ✗ é
informação, não uma falha do comando: pode ser a unidade escolhida não ter
exercícios do skill preciso, e a linha de avisos di-lo.

As áreas a trabalhar de um step (report.feedback.to_work_on) são títulos de
cartões do guião e decidem qual exercício o motivo `lesson_miss` escolhe. Uma
unidade cujos steps não tenham cartões antes dos exercícios não produz áreas
nenhumas; o comando imprime as que encontrou, para a diferença se ver.

Uso:
    python manage.py simulate_suggestions --level A1 --variant uk
    python manage.py simulate_suggestions --level B1 --unit 2 --clear
    python manage.py simulate_suggestions --clear --only-clear
"""
from __future__ import annotations

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError

from ._data_commands_shared import (
    add_production_guard,
    complete_lesson_step,
    normalize_level,
    normalize_variant,
    print_table,
    refuse_in_production,
    unit_lookup,
)
from ._test_user_shared import setup_test_user_account, unit_steps

User = get_user_model()

# Prefixo dos usernames criados; é também o filtro de --clear.
DEMO_PREFIX = "sugg_"

# Percentagem de acerto dos steps de um cenário que quer erros na lição, e a
# dos que querem a lição limpa.
SCORE_WITH_MISSES = 40
SCORE_CLEAN = 100

# Pontuação de uma tentativa do banco dada como má, em perguntas certas de 10.
POOR_SCORE = 2

# Quantos exercícios do mesmo skill o cenário weak_skill faz mal. Abaixo do
# WEAK_SKILL_RATIO do selector e deixando candidatos por fazer.
WEAK_SKILL_ATTEMPTS = 2


class Command(BaseCommand):
    """Utilizadores de demonstração para a página "Suggested for you" do Practice."""

    help = "Cria um utilizador por motivo das sugestões do Practice e imprime o que o selector devolve."

    # Cenário -> (percentagem de acerto dos steps, motivo esperado).
    SCENARIOS = {
        "lesson_miss": (SCORE_WITH_MISSES, "lesson_miss"),
        "low_score": (SCORE_CLEAN, "low_score"),
        "saved_material": (SCORE_CLEAN, "saved_material"),
        "weak_skill": (SCORE_CLEAN, "weak_skill"),
        "not_started": (SCORE_CLEAN, "not_started_skill"),
        "nothing_left": (SCORE_CLEAN, None),
    }

    def add_arguments(self, parser):
        """Opções do comando."""
        parser.add_argument("--level", default="A1", help="Nível CEFR da unidade (A1 por omissão).")
        parser.add_argument("--variant", default="UK", help="Variante de inglês: uk ou us.")
        parser.add_argument(
            "--unit", default="1",
            help="Unidade: a ordem ('2', 'unit_2') ou o código ('A1_U2'). A 1 por omissão.",
        )
        parser.add_argument("--password", default="Teste1234!", help="Password dos utilizadores criados.")
        parser.add_argument(
            "--clear", action="store_true",
            help=f"Apaga antes os utilizadores {DEMO_PREFIX}* e, por CASCADE, a actividade deles.",
        )
        parser.add_argument(
            "--only-clear", action="store_true",
            help="Só apaga; não cria nenhum utilizador. Exige --clear.",
        )
        add_production_guard(parser)

    def handle(self, *args, **options):
        """Apaga os utilizadores anteriores se pedido, cria os cenários e imprime as sugestões."""
        refuse_in_production("simulate_suggestions", options)

        if options["only_clear"] and not options["clear"]:
            raise CommandError("--only-clear exige --clear.")

        if options["clear"]:
            apagados, _ = User.objects.filter(username__startswith=DEMO_PREFIX).delete()
            self.stdout.write(f"Apagados {apagados} registos de utilizadores {DEMO_PREFIX}*.")
        if options["only_clear"]:
            return

        level = normalize_level(options["level"])
        variant = normalize_variant(options["variant"]) or "UK"
        unit = self._resolve_unit(level=level, unit_value=options["unit"])
        steps = unit_steps(unit)
        if not steps:
            raise CommandError(f"A unidade {unit.code} não tem steps — corre load_lessons.")

        exercises = self._gradable_exercises(unit=unit, variant=variant)
        if not exercises:
            raise CommandError(
                f"A unidade {unit.code} ({variant}) não tem exercícios corrigíveis no banco — "
                "corre load_practice_exercises."
            )

        self.stdout.write(
            f"Unidade {unit.code} — {unit.title} ({variant}): "
            f"{len(steps)} steps, {len(exercises)} exercícios corrigíveis."
        )

        rows = []
        avisos = []
        for scenario, (score, expected) in self.SCENARIOS.items():
            user = self._build(
                scenario=scenario, unit=unit, variant=variant, steps=steps,
                score=score, exercises=exercises, password=options["password"],
            )
            sugestoes = self._suggestions(user=user, variant=variant, level=unit.level.code if unit.level else None)
            codes = [s["reason"]["code"] for s in sugestoes]
            ok = (expected is None and not sugestoes) or (expected in codes)
            rows.append([
                scenario,
                user.username,
                "✓" if ok else "✗",
                expected or "(nenhuma sugestão)",
                ", ".join(codes) or "—",
                ", ".join(f"{s['skill']}#{s['exercise_id']}" for s in sugestoes) or "—",
            ])
            if not ok:
                avisos.append(f"{scenario}: esperava '{expected}' e saiu '{', '.join(codes) or 'nada'}'.")

        print_table(
            self,
            ["cenário", "utilizador", "", "motivo esperado", "motivos obtidos", "sugestões"],
            rows,
        )

        areas = self._areas_found(unit=unit, variant=variant, steps=steps)
        self.stdout.write(
            f"\nÁreas a trabalhar que os steps produziram: {', '.join(areas) if areas else 'nenhuma'}"
        )
        if not areas:
            self.stdout.write(self.style.WARNING(
                "  Sem áreas, o motivo lesson_miss escolhe o primeiro exercício da unidade e não "
                "o do tema falhado: os steps desta unidade não têm cartões antes dos exercícios."
            ))
        for aviso in avisos:
            self.stdout.write(self.style.WARNING(f"  {aviso}"))
        self.stdout.write(f"\nPassword de todos: {options['password']}")

    # ─── PREPARAÇÃO ─────────────────────────────────────────────────────────────

    @staticmethod
    def _resolve_unit(*, level: str | None, unit_value: str):
        """A CurriculumUnit activa do nível e da unidade pedidos."""
        from api.models import CurriculumUnit

        lookup = unit_lookup(unit_value, prefix="")
        if not lookup:
            raise CommandError(f"--unit inválida: '{unit_value}'.")
        if level:
            lookup["level__code"] = level
        unidades = list(CurriculumUnit.objects.filter(active=True, **lookup).select_related("level"))
        if not unidades:
            raise CommandError(f"Não há unidade activa para --level {level} --unit {unit_value}.")
        if len(unidades) > 1:
            codigos = ", ".join(u.code for u in unidades)
            raise CommandError(f"--unit '{unit_value}' apanha mais do que uma unidade ({codigos}); usa --level.")
        return unidades[0]

    @staticmethod
    def _gradable_exercises(*, unit, variant: str) -> list:
        """
        Os exercícios do banco da unidade que o servidor corrige sozinho, pela
        ordem do banco. São os mesmos candidatos que o selector das sugestões
        considera (GRADABLE_TYPES).
        """
        from api.models import PracticeExercise
        from api.services.practice.bank_grading import GRADABLE_TYPES

        return list(
            PracticeExercise.objects.filter(
                unit=unit, variant=variant, active=True, exercise_type__in=GRADABLE_TYPES,
            ).order_by("skill", "id")
        )

    def _areas_found(self, *, unit, variant: str, steps: list[str]) -> list[str]:
        """
        As áreas a trabalhar que os relatórios dos steps do cenário lesson_miss
        produziram, sem repetições. Vazio quando os guiões não dão nenhuma.
        """
        from api.models import UserProgress

        progress = UserProgress.objects.filter(
            user__username=f"{DEMO_PREFIX}lesson_miss", variant=variant,
        ).first()
        nomes: list[str] = []
        for entry in (progress.completed_steps_log if progress else None) or []:
            report = entry.get("report") if isinstance(entry, dict) else None
            feedback = report.get("feedback") if isinstance(report, dict) else None
            for nome in (feedback or {}).get("to_work_on") or []:
                if nome not in nomes:
                    nomes.append(nome)
        return nomes

    # ─── CONSTRUÇÃO DE CADA CENÁRIO ─────────────────────────────────────────────

    def _build(self, *, scenario: str, unit, variant: str, steps: list[str],
               score: int, exercises: list, password: str):
        """
        Cria o utilizador do cenário e deixa-o no estado que o motivo esperado
        exige. Devolve o User.
        """
        from api.models import UserProgress

        username = f"{DEMO_PREFIX}{scenario}"
        user, _profile, bot_voice, _created, _aviso = setup_test_user_account(
            username=username, email=f"{username}@example.com", password=password,
            variant=variant, native_language="pt-PT", no_reset_password=False,
            display_name=scenario.replace("_", " ").title(),
        )

        progress, _ = UserProgress.objects.get_or_create(user=user, variant=variant)
        progress.placement_level = unit.level.code if unit.level else ""
        progress.current_roadmap_level = unit.level.code if unit.level else ""
        progress.current_level = unit.level
        progress.current_unit = unit
        progress.current_unit_code = unit.code
        progress.current_step_id = steps[0]
        if not progress.bot_voice:
            progress.bot_voice = bot_voice
        progress.save()

        for step in steps:
            complete_lesson_step(user=user, unit=unit, variant=variant, step=step, score=score)

        if scenario == "low_score":
            self._bank_attempt(user=user, exercise=exercises[0], variant=variant, correct_count=POOR_SCORE)
        elif scenario == "saved_material":
            self._save_section(user=user, unit=unit, variant=variant, skill=exercises[0].skill)
        elif scenario == "weak_skill":
            self._weak_skill(user=user, variant=variant, exercises=exercises)
        elif scenario == "nothing_left":
            for exercise in exercises:
                self._bank_attempt(user=user, exercise=exercise, variant=variant, correct_count=None)

        return user

    @staticmethod
    def _bank_attempt(*, user, exercise, variant: str, correct_count: int | None) -> None:
        """
        Uma tentativa do banco levada até ao fim: o par `attempt_record` +
        PracticeCompletion que services/practice/practice_bank.py escreve. Sem
        os dois, o selector das sugestões não a vê.

        Args:
            correct_count: perguntas certas; None para todas certas.
        """
        from api.models import PracticeCompletion
        from api.selectors.practice.practice_bank import BANK_ITEM_PREFIX
        from api.services.user.learning_attempts import attempt_record

        total = len((exercise.content or {}).get("questions") or []) or 1
        certas = total if correct_count is None else min(correct_count, total)
        attempt_record(
            user=user, item_type=exercise.skill, item_key=f"{BANK_ITEM_PREFIX}{exercise.id}",
            correct=certas == total, source="verified",
            unit_code=exercise.unit.code if exercise.unit else "", variant=variant,
            score=certas, max_score=total,
        )
        # PracticeCompletion é um log sem restrição de unicidade: a conclusão
        # só se escreve se ainda não houver uma, para correr o comando duas
        # vezes sem --clear não encher a rotação de duplicados.
        if not PracticeCompletion.objects.filter(user=user, exercise=exercise).exists():
            PracticeCompletion.objects.create(user=user, exercise=exercise)

    def _weak_skill(self, *, user, variant: str, exercises: list) -> None:
        """
        Deixa um skill abaixo do WEAK_SKILL_RATIO: faz mal os primeiros
        exercícios do skill que tiver mais exercícios na unidade, e deixa pelo
        menos um por fazer para haver o que sugerir.
        """
        por_skill: dict[str, list] = {}
        for exercise in exercises:
            por_skill.setdefault(exercise.skill, []).append(exercise)
        skill = max(por_skill, key=lambda nome: len(por_skill[nome]))
        do_skill = por_skill[skill]
        quantos = min(WEAK_SKILL_ATTEMPTS, max(0, len(do_skill) - 1))
        for exercise in do_skill[:quantos]:
            self._bank_attempt(user=user, exercise=exercise, variant=variant, correct_count=POOR_SCORE)

    @staticmethod
    def _save_section(*, user, unit, variant: str, skill: str) -> None:
        """Uma secção da ficha guardada, como o botão *Guardar* do Practice a escreve."""
        from api.models import SavedSection

        SavedSection.objects.get_or_create(
            user=user, unit=unit, variant=variant, skill=skill,
            defaults={"section_id": "demo_section"},
        )

    # ─── LEITURA ────────────────────────────────────────────────────────────────

    @staticmethod
    def _suggestions(*, user, variant: str, level: str | None) -> list[dict]:
        """As sugestões do utilizador, pelo mesmo selector que a página lê."""
        from api.selectors.practice.suggestions import practice_suggestions

        return practice_suggestions(user=user, variant=variant, level=level)
