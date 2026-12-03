"""
api/services/user/learning_attempts.py

Operações de escrita sobre LearningAttempt — o log de desempenho que
alimenta o Practice (ver docstring completa do modelo em
models/user/learning.py): uma tentativa do banco (attempt_record) e as de um
step de lição concluído (lesson_attempts_record). Sem update/delete — cada tentativa é um registo imutável no
tempo (mesmo raciocínio de VocabularyEntry/AudioRecording: nunca se
edita o passado, só se acumula histórico).
"""
from __future__ import annotations

from ...models import CurriculumUnit, LearningAttempt


def attempt_record(
    *, user, item_type: str, item_key: str, correct: bool,
    source: str,
    unit_code: str = "", variant: str = "UK",
    score: int | None = None, max_score: int | None = None,
) -> LearningAttempt | None:
    """
    `source` é obrigatório: diz como foi decidido se a resposta estava
    certa (LearningAttempt.SOURCE_CHOICES). unit_code pode vir vazio —
    nesse caso grava sem unit/level associados.
    item_key é sempre normalizado aqui (nunca confiado tal como vem do
    caller) — mesma palavra/ponto tem de bater sempre com a mesma
    chave, independentemente de maiúsculas/espaços à volta.
    """
    item_key = (item_key or "").strip().lower()
    if not item_key:
        return None

    unit = None
    level = ""
    if unit_code:
        unit = CurriculumUnit.objects.filter(code=unit_code, active=True).select_related("level").first()
        if unit and unit.level:
            level = unit.level.code

    return LearningAttempt.objects.create(
        user=user,
        unit=unit,
        unit_code=unit_code or "",
        level=level,
        variant=variant,
        item_type=item_type,
        item_key=item_key,
        correct=correct,
        source=source,
        score=score,
        max_score=max_score,
    )


# Prefixo de LearningAttempt.item_key nos exercícios das lições
# ("lesson:<step>:<bloco>").
LESSON_ITEM_PREFIX = "lesson:"

# Step da lição → skill (LearningAttempt.item_type). A Introduction não tem
# skill e não grava.
LESSON_STEP_SKILLS = {
    "vocabulary": "vocabulary",
    "grammar_in_context": "grammar",
    "reading": "reading",
    "listening": "listening",
    "speaking": "speaking",
    "writing": "writing",
}


def lesson_attempts_record(*, user, unit, variant: str, step: str, scores: dict) -> int:
    """
    Um LearningAttempt por exercício de um step de lição acabado de concluir,
    com os acertos da 1.ª correcção (`state["scores"]`, {bloco: {"correct",
    "total"}}). Chamado uma vez, na transacção que marca o step concluído
    (services/lesson/script/service.py): um step por concluir recomeça do zero
    e um concluído não se altera, por isso nunca se grava duas vezes.

    Returns:
        Quantas tentativas foram gravadas.
    """
    skill = LESSON_STEP_SKILLS.get(step)
    if not skill:
        return 0
    rows = []
    for block_id, score in (scores or {}).items():
        if not isinstance(score, dict):
            continue
        total = int(score.get("total", 0) or 0)
        if total <= 0:
            continue
        correct = max(0, min(int(score.get("correct", 0) or 0), total))
        rows.append(LearningAttempt(
            user=user, unit=unit, unit_code=unit.code, level=unit.level.code if unit.level else "",
            variant=variant, item_type=skill,
            item_key=f"{LESSON_ITEM_PREFIX}{step}:{block_id}".lower(),
            correct=correct == total, score=correct, max_score=total, source="verified",
        ))
    LearningAttempt.objects.bulk_create(rows)
    return len(rows)
