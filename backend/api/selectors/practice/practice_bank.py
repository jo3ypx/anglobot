"""
api/selectors/practice/practice_bank.py

Leitura: escolhe o próximo PracticeExercise (models/practice/practice_exercise.py)
a mostrar ao aluno.

É a fonte dos exercícios do Practice em todos os skills.

Desbloqueio: um exercício só é elegível se o step correspondente da lição dessa
unidade estiver concluído (UserProgress.completed_steps, no formato
"unit_code:step_id", escrito por services/user/user_progress.py:progress_update).
Este módulo só lê o progresso; nunca o altera.

Rotação: usa PracticeCompletion, o registo de um exercício levado até ao fim
(models/practice/practice_completion.py). Prefere o primeiro exercício (pela
ordenação de PracticeExercise) que o aluno nunca concluiu; quando todos os
exercícios desbloqueados desse skill e variante já foram concluídos, volta
àquele cuja última conclusão é a mais antiga.

Concluído e tentado não são a mesma coisa: quem responde, vê a correcção e sai
antes de o bot fechar o exercício deixa uma LearningAttempt mas nenhuma
conclusão, e o exercício continua por fazer aqui e no cartão.

O exercício devolvido nunca inclui o que serve para corrigir ou dar feedback
(respostas, respostas aceites, pistas e definições) nem `source`: ver
content_for_learner.
"""
from __future__ import annotations

import re

import copy

from django.db.models import Max

from ...models import (
    CurriculumUnit,
    PracticeCompletion,
    PracticeExercise,
    ReferenceSheet,
    UserProgress,
)

# Skill → step_id da lição, quando os nomes diferem. Os restantes skills usam o
# mesmo nome do step.
SKILL_TO_LESSON_STEP: dict[str, str] = {
    "grammar": "grammar_in_context",
}

# Chaves de `content` que servem para corrigir ou dar feedback e não vão para o
# browser com o exercício: no topo do conteúdo e em cada pergunta. As
# definições, a transcrição de um listening, os verbos de cada item de um
# gap_verb_box (item_verbs, que diriam qual é a resposta) e os falantes das
# falas de um excerpt_order (speakers, cuja alternância diria metade da ordem)
# só chegam com a correcção final (services/practice/bank_grading.py). A
# resposta possível da chave de um guided_writing (possible_answer) só chega
# com o feedback da reescrita (POST /api/practice/writing/feedback/).
HIDDEN_CONTENT_KEYS = ("glosses", "transcript", "item_verbs", "possible_answer", "speakers")
HIDDEN_QUESTION_KEYS = ("answer", "accepted", "clue")

# Prefixo de LearningAttempt.item_key nas tentativas de exercícios do banco
# ("bank:<PracticeExercise.id>").
BANK_ITEM_PREFIX = "bank:"


def content_for_learner(content: dict | None) -> dict:
    """
    Cópia de PracticeExercise.content sem as chaves de correcção e feedback
    (HIDDEN_CONTENT_KEYS no topo, HIDDEN_QUESTION_KEYS em cada pergunta).
    O original não é alterado.
    """
    visible = copy.deepcopy(content) if isinstance(content, dict) else {}
    for key in HIDDEN_CONTENT_KEYS:
        visible.pop(key, None)
    for question in visible.get("questions") or []:
        if isinstance(question, dict):
            for key in HIDDEN_QUESTION_KEYS:
                question.pop(key, None)
    return visible


def unlocked_unit_codes(*, user, variant: str, level: str | None, skill: str) -> list[str]:
    """Códigos das unidades em que o step da lição correspondente ao skill está concluído."""
    progress = UserProgress.objects.filter(user=user, variant=variant).first()
    if not progress or not progress.completed_steps:
        return []

    step_id = SKILL_TO_LESSON_STEP.get(skill, skill)
    suffix = f":{step_id}"

    unit_codes = [
        step_key[: -len(suffix)]
        for step_key in progress.completed_steps
        if step_key.endswith(suffix)
    ]
    if not unit_codes:
        return []

    if level:
        unit_codes = list(
            CurriculumUnit.objects.filter(
                code__in=unit_codes, level__code=level,
            ).values_list("code", flat=True)
        )
    return unit_codes


def _last_completion_by_exercise(*, user, skill: str) -> dict[int, object]:
    """
    Data da última conclusão de cada exercício do banco que o aluno levou até ao
    fim nesse skill, por PracticeExercise.id.

    Um exercício corrigido e abandonado não tem linha nenhuma aqui: conta como
    por fazer.
    """
    rows = (
        PracticeCompletion.objects.filter(user=user, exercise__skill=skill)
        .values("exercise_id")
        .annotate(last_completion=Max("created_at"))
        .order_by()
    )
    return {row["exercise_id"]: row["last_completion"] for row in rows}


def practice_bank_next_exercise(
    *, user, variant: str = "UK", level: str | None = None, skill: str, exercise_id: int | None = None,
):
    """
    O próximo PracticeExercise do banco para o aluno (primeiro os nunca
    concluídos, depois o concluído há mais tempo), ou None se não houver nenhum desbloqueado
    para esse skill. Com `exercise_id`, esse exercício se estiver desbloqueado,
    activo e for do skill e da variante pedidos; senão None.

    Devolve o registo inteiro (com as respostas): é para o servidor. O browser
    recebe practice_bank_next.
    """
    unit_codes = unlocked_unit_codes(user=user, variant=variant, level=level, skill=skill)
    if not unit_codes:
        return None

    candidates = list(
        PracticeExercise.objects.filter(
            unit__code__in=unit_codes, variant=variant, skill=skill, active=True,
        ).select_related("unit__level")
    )
    if not candidates:
        return None

    if exercise_id is not None:
        return next((c for c in candidates if c.id == exercise_id), None)

    last_completions = _last_completion_by_exercise(user=user, skill=skill)

    never_done = [c for c in candidates if c.id not in last_completions]
    if never_done:
        return never_done[0]
    return min(candidates, key=lambda c: last_completions[c.id])


def practice_bank_next(
    *, user, variant: str = "UK", level: str | None = None, skill: str, exercise_id: int | None = None,
) -> dict | None:
    """
    Próximo exercício do banco para o aluno (practice_bank_next_exercise), na
    forma que vai para o browser, ou None.

    Returns:
        {"id", "unit_code", "level", "skill", "exercise_type", "media_folder",
        "study_section", "content"}, com `content` já sem respostas, pistas, definições,
        explicações e transcrição. `media_folder` é a pasta do exercício
        relativa às fixtures do Practice (ex.: "my_listening/B1/uk/unit_1/listening_01"),
        onde está o áudio: servido em /roadmap-media/practice/<media_folder>/<ficheiro>.
    """
    chosen = practice_bank_next_exercise(
        user=user, variant=variant, level=level, skill=skill, exercise_id=exercise_id,
    )
    return _exercise_payload(chosen) if chosen is not None else None


# Sufixo de ordem no nome do ficheiro de um exercício: "countries_01.txt" é o
# primeiro exercício da secção "countries".
_ORDER_SUFFIX = re.compile(r"_\d+$")


def exercise_section_id(fixture_key: str) -> str:
    """
    A secção da ficha que um exercício do banco trata, pelo nome do ficheiro.

    Os ficheiros do banco têm o nome da secção da ficha mais um número de
    ordem — `my_grammar/A1/uk/unit_1/be_he_she_they_01.txt` trata a secção
    `be_he_she_they` da ficha de gramática da A1_U1. É a única ligação que
    existe entre um exercício e a matéria dele, e o nome é escrito à mão na
    importação: um ficheiro cujo nome não corresponda a nenhuma secção fica
    sem material de estudo, em vez de abrir a ficha da unidade inteira.
    """
    stem = fixture_key.rsplit("/", 1)[-1].rsplit(".", 1)[0]
    return _ORDER_SUFFIX.sub("", stem)


def exercise_study_section(chosen) -> str | None:
    """
    A secção de estudo de um exercício, ou None quando não tem.

    None nos dois casos em que não há matéria para mostrar: a skill não tem
    ficha nenhuma (a leitura e a compreensão oral não têm), ou a ficha da
    unidade não tem a secção que o nome do ficheiro aponta.
    """
    section_id = exercise_section_id(chosen.fixture_key)
    if not section_id:
        return None
    sheet = (
        ReferenceSheet.objects.filter(
            unit=chosen.unit, variant=chosen.variant, skill=chosen.skill, active=True,
        )
        .only("content")
        .first()
    )
    if sheet is None:
        return None
    sections = (sheet.content or {}).get("sections") or []
    found = any(isinstance(s, dict) and s.get("id") == section_id for s in sections)
    return section_id if found else None


def _exercise_payload(chosen) -> dict:
    """Forma do exercício devolvida ao browser (sem nada que sirva para corrigir)."""
    return {
        "id": chosen.id,
        "unit_code": chosen.unit.code,
        "level": chosen.unit.level.code,
        "skill": chosen.skill,
        "exercise_type": chosen.exercise_type,
        "media_folder": chosen.fixture_key.rsplit("/", 1)[0] if "/" in chosen.fixture_key else "",
        # Secção da ficha que este exercício trata; null quando não há matéria
        # para mostrar, e aí o browser não desenha o botão do material de
        # estudo.
        "study_section": exercise_study_section(chosen),
        "content": content_for_learner(chosen.content),
    }


def practice_bank_list(*, user, variant: str = "UK", skill: str) -> list[dict]:
    """
    Os exercícios do banco desbloqueados para o skill (a página do skill no
    Practice), por nível e unidade: o que o aluno pode praticar, sem conteúdo
    (só o tema e o tipo) e sem respostas.

    `done` é "levado até ao fim", não "respondido": um exercício corrigido e
    abandonado continua a vir com False. `last_attempt` é a data da última
    conclusão (o nome da chave fica como está enquanto o browser não mudar).

    Returns:
        [{"id", "unit_code", "unit_title", "unit_order", "level",
          "exercise_type", "topic", "done": bool, "last_attempt": ISO | None}]
    """
    unit_codes = unlocked_unit_codes(user=user, variant=variant, level=None, skill=skill)
    if not unit_codes:
        return []
    exercises = list(
        PracticeExercise.objects.filter(
            unit__code__in=unit_codes, variant=variant, skill=skill, active=True,
        ).select_related("unit__level").order_by("unit__level__code", "unit__order", "id")
    )
    last_completions = _last_completion_by_exercise(user=user, skill=skill)
    return [
        {
            "id": exercise.id,
            "unit_code": exercise.unit.code,
            "unit_title": exercise.unit.title,
            # Número da unidade dentro do nível: é por ele que o aluno a conhece
            # no roadmap ("Unidade 2 — Going to extremes"), e o título sozinho
            # não diz onde ela fica.
            "unit_order": exercise.unit.order,
            "level": exercise.unit.level.code,
            "exercise_type": exercise.exercise_type,
            "topic": str((exercise.content or {}).get("topic") or ""),
            "done": exercise.id in last_completions,
            "last_attempt": (
                last_completions[exercise.id].isoformat() if exercise.id in last_completions else None
            ),
        }
        for exercise in exercises
    ]

