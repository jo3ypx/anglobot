"""
api/services/practice/practice_bank.py

Escrita do banco de exercícios do Practice: corrigir as respostas a um
PracticeExercise, conduzir a parte oral de uma secção de speaking, dar a fala
do bot na aula do exercício e registar a tentativa. A escolha do exercício é
leitura e fica em selectors/practice/practice_bank.py.

A correcção tem duas fases (bank_grading.py): a 1.ª (`attempt="first"`) e,
se houver perguntas erradas que o permitam, uma nova tentativa
(`attempt="retry"`). Só a 1.ª é registada: um LearningAttempt por exercício
(item_type = skill, item_key = "bank:<id>", source "verified"), certo só se
todas as perguntas estiverem certas, com a pontuação parcial em score/max_score.
É o registo que mede o que o aluno sabia.

A tentativa não é a conclusão. O exercício só fica concluído quando o bot o
fecha com o feedback — a fase "after_check" de practice_bank_lesson_turn —, e é
aí que se escreve a PracticeCompletion que a rotação, a grelha do skill e as
sugestões lêem. Quem corrige e sai antes disso deixa a tentativa e nenhuma
conclusão, e o exercício continua por fazer.
"""
from __future__ import annotations

from ...core.exceptions import ApplicationError
from ...models import AudioRecording, PracticeCompletion, PracticeExercise
from ...selectors.practice.practice_bank import (
    BANK_ITEM_PREFIX,
    content_for_learner,
    unlocked_unit_codes,
)
from ..user.learning_attempts import attempt_record
from .area_feedback import practice_area_feedback
from .bank_grading import GRADABLE_TYPES, grade_exercise
from .lesson_turn import lesson_turn
from ..moderation.strikes import assert_chat_not_blocked, moderate_chat
from .spoken_long_turn import spoken_long_turn_summary, spoken_long_turn_turn
from .spoken_roleplay import spoken_roleplay_summary, spoken_roleplay_turn
from .writing_feedback import writing_feedback

# Tipos com parte oral (fases faladas, turno do bot e resumo do código).
SPOKEN_TYPES = ("spoken_roleplay", "spoken_long_turn")


def _practice_exercise_for(*, user, exercise_id: int, variant: str, exercise_type: str | tuple[str, ...] | None = None):
    """
    Exercício do banco que o aluno pode abrir agora, ou 404.

    Um exercício inexistente, inactivo, de outra variante, de uma unidade
    ainda bloqueada, ou de um tipo diferente do pedido, dá sempre o mesmo 404,
    para não revelar conteúdo bloqueado.
    """
    exercise = (
        PracticeExercise.objects.select_related("unit__level")
        .filter(id=exercise_id, active=True, variant=variant)
        .first()
    )
    if (
        exercise is None
        or (exercise_type is not None and exercise.exercise_type not in (
            exercise_type if isinstance(exercise_type, tuple) else (exercise_type,)
        ))
        or exercise.unit.code not in unlocked_unit_codes(
            user=user, variant=variant, level=None, skill=exercise.skill,
        )
    ):
        raise ApplicationError("Practice exercise not found", extra={"status": 404})
    return exercise


def practice_spoken_turn(
    *, user, exercise_id: int, variant: str = "UK", phase: int, transcript: str = "",
    history: list[dict] | None = None,
) -> dict:
    """
    Fala do bot na fase pedida da parte oral de uma secção de speaking (um
    roleplay ou um long turn).

    Returns:
        O resultado de spoken_roleplay.spoken_roleplay_turn (ou, num long turn,
        de spoken_long_turn.spoken_long_turn_turn, com a mesma forma), mais
        "exercise_id".

    Raises:
        ApplicationError: exercício que o aluno não pode abrir (404) ou fase
        que não existe neste exercício (400, code "practice_phase_not_found").
    """
    exercise = _practice_exercise_for(
        user=user, exercise_id=exercise_id, variant=variant, exercise_type=SPOKEN_TYPES,
    )
    level = exercise.unit.level.code if exercise.unit and exercise.unit.level else None
    try:
        if exercise.exercise_type == "spoken_long_turn":
            result = spoken_long_turn_turn(
                content=exercise.content, phase_number=phase, transcript=transcript, history=history,
            )
        else:
            result = spoken_roleplay_turn(
                content=exercise.content, phase_number=phase, transcript=transcript, history=history, level=level,
            )
    except ValueError as exc:
        raise ApplicationError(str(exc), code="practice_phase_not_found") from exc
    return {"exercise_id": exercise.id, **result}


def _recordings_are_clear(*, user, recording_ids: list[int]) -> bool | None:
    """
    Veredicto de inteligibilidade do conjunto, **se já estiver calculado**.

    A análise é feita a pedido, gravação a gravação
    (services/user/audio_recordings.py:recording_clarity), e não aqui: o Whisper
    leva segundos e o aluno ficaria à espera no fecho da parte oral. Este resumo
    só lê o que já esteja guardado; sem nenhuma análise pedida devolve None
    ("não sei") e o resumo não diz nada sobre pronúncia.

    False assim que uma das gravações analisadas não se percebeu; True quando
    há análises e todas se perceberam.
    """
    if not recording_ids:
        return None
    verdicts = [
        (recording.feedback or {}).get("clear")
        for recording in AudioRecording.objects.filter(
            user=user, id__in=recording_ids, recording_type="speaking",
        )
    ]
    known = [verdict for verdict in verdicts if verdict is not None]
    if not known:
        return None
    return all(bool(verdict) for verdict in known)


def practice_spoken_finish(
    *, user, exercise_id: int, variant: str = "UK", transcripts: dict,
    recording_ids: list[int] | None = None, attempt: str = "first", seconds: float | None = None,
) -> dict:
    """
    Fecha a parte oral: resumo contado pelo código e registo da 1.ª tentativa.

    Args:
        transcripts: transcrição do aluno por fase, com a fase como chave.
        recording_ids: gravações desta parte oral (as que o cliente guardou);
                     o servidor é que decide se a fala foi percebida.
        attempt:     "first" (registada) ou "retry" (repetição, não registada).
        seconds:     num long turn, a duração das gravações da fase 1, medida
                     no browser (None se não foi possível medir).

    Returns:
        O resumo de spoken_roleplay.spoken_roleplay_summary, mais "exercise_id"
        e "attempt". Sem nota: o registo guarda as expressões ditas em
        score/max_score só para a rotação do banco saber o que já foi feito.

    Raises:
        ApplicationError: exercício que o aluno não pode abrir (404).
    """
    exercise = _practice_exercise_for(
        user=user, exercise_id=exercise_id, variant=variant, exercise_type=SPOKEN_TYPES,
    )
    by_phase = {int(number): str(text or "") for number, text in (transcripts or {}).items()}
    if exercise.exercise_type == "spoken_long_turn":
        # Long turn: o resumo conta o tempo e as ideias do cartão; o registo
        # guarda as ideias referidas em score/max_score, só para a rotação.
        summary = spoken_long_turn_summary(
            content=exercise.content,
            transcripts=by_phase,
            seconds=seconds,
            clear=_recordings_are_clear(user=user, recording_ids=recording_ids or []),
        )
        if attempt != "retry":
            attempt_record(
                user=user,
                item_type=exercise.skill,
                item_key=f"{BANK_ITEM_PREFIX}{exercise.id}",
                correct=summary["phases_done"] == summary["phases_total"],
                unit_code=exercise.unit.code,
                variant=variant,
                source="verified",
                score=len(summary["ideas_mentioned"]),
                max_score=len((exercise.content.get("card") or {}).get("bullets") or []),
            )
        return {"exercise_id": exercise.id, "attempt": attempt, **summary}
    summary = spoken_roleplay_summary(
        content=exercise.content,
        transcripts=by_phase,
        clear=_recordings_are_clear(user=user, recording_ids=recording_ids or []),
    )
    if attempt != "retry":
        attempt_record(
            user=user,
            item_type=exercise.skill,
            item_key=f"{BANK_ITEM_PREFIX}{exercise.id}",
            correct=summary["phases_done"] == summary["phases_total"] and bool(summary["said"]),
            unit_code=exercise.unit.code,
            variant=variant,
            source="verified",
            score=len(summary["said"]),
            max_score=len(exercise.content.get("targets") or []),
        )
    return {"exercise_id": exercise.id, "attempt": attempt, **summary}


def practice_bank_answer_check(
    *, user, exercise_id: int, answers: dict[str, str], variant: str = "UK", attempt: str = "first",
) -> dict:
    """
    Corrige as respostas do aluno a um exercício do banco e regista a tentativa.

    Args:
        attempt: "first" (1.ª correcção, registada) ou "retry" (nova tentativa,
                 mostra tudo e não é registada).

    Na 1.ª correcção vai também "feedback": o juízo por área que o modal de
    conclusão mostra (area_feedback.py), ou None. É só na 1.ª porque é essa que
    diz o que o aluno sabia — na nova tentativa as respostas já foram corrigidas
    e o juízo seria de um aluno que acertou tudo. O browser guarda-o com a
    pontuação da 1.ª correcção e usa-o no fim.

    Returns:
        O resultado de bank_grading.grade_exercise, mais "exercise_id" e "attempt".

    Raises:
        ApplicationError: exercício inexistente, inactivo, de outra variante ou
        de uma unidade que o aluno ainda não desbloqueou (404, para não revelar
        conteúdo bloqueado); tipo sem correcção automática (400,
        code "practice_type_not_gradable").
    """
    exercise = _practice_exercise_for(user=user, exercise_id=exercise_id, variant=variant)

    if exercise.exercise_type not in GRADABLE_TYPES:
        raise ApplicationError(
            f"Practice exercise type {exercise.exercise_type} has no automatic grading",
            code="practice_type_not_gradable",
        )

    is_retry = attempt == "retry"
    result = grade_exercise(exercise.exercise_type, exercise.content, answers, reveal=is_retry)
    if not is_retry:
        attempt_record(
            user=user,
            item_type=exercise.skill,
            item_key=f"{BANK_ITEM_PREFIX}{exercise.id}",
            correct=result["all_correct"],
            unit_code=exercise.unit.code,
            variant=variant,
            source="verified",
            score=result["correct_count"],
            max_score=result["total"],
        )
        return {
            "exercise_id": exercise.id,
            "attempt": attempt,
            **result,
            "feedback": practice_area_feedback(exercise=exercise, results=result["results"]),
        }
    return {"exercise_id": exercise.id, "attempt": attempt, **result}


def practice_writing_feedback(
    *, user, exercise_id: int, answer: str, variant: str = "UK", stage: str = "first", ui_language: str = "en-GB",
) -> dict:
    """
    Feedback do writing de um exercício `guided_writing` do banco.

    Só a 1.ª entrega (stage "first") é registada, como `llm_judge` e sem
    pontuação: o texto não tem resposta certa.

    Raises:
        ApplicationError: exercício inexistente, inactivo, de outra variante ou
        de unidade bloqueada (404); tipo diferente de guided_writing (400,
        code "practice_type_not_writing").
    """
    exercise = (
        PracticeExercise.objects.select_related("unit__level")
        .filter(id=exercise_id, active=True, variant=variant)
        .first()
    )
    if exercise is None or exercise.unit.code not in unlocked_unit_codes(
        user=user, variant=variant, level=None, skill=exercise.skill,
    ):
        raise ApplicationError("Practice exercise not found", extra={"status": 404})
    if exercise.exercise_type != "guided_writing":
        raise ApplicationError(
            f"Practice exercise type {exercise.exercise_type} has no writing feedback",
            code="practice_type_not_writing",
        )

    feedback = writing_feedback(
        level=exercise.unit.level.code if exercise.unit.level else "B1",
        content=exercise.content,
        answer=answer,
        stage=stage,
        feedback_language=ui_language,
    )
    # Uma avaria do modelo não é um juízo. Sem critérios não há veredicto, e
    # registar a tentativa punha-a como errada: era dela que as sugestões se
    # alimentavam, e o aluno levava treino por causa de uma falha do servidor.
    # O ecrã já avisa que o comentário não está disponível
    # (WritingFeedbackView.tsx), e o exercício fecha sem registo — é o que as
    # avaliações fazem com uma falha técnica.
    if stage != "rewrite" and feedback["criteria"]:
        attempt_record(
            user=user,
            item_type=exercise.skill,
            item_key=f"{BANK_ITEM_PREFIX}{exercise.id}",
            correct=all(criterion["met"] for criterion in feedback["criteria"]),
            unit_code=exercise.unit.code,
            variant=variant,
            source="llm_judge",
        )
    return {"exercise_id": exercise.id, **feedback}


def practice_bank_lesson_turn(
    *, user, exercise_id: int, variant: str = "UK", stage: str = "open",
    message: str = "", history: list[dict] | None = None, score: dict | None = None,
) -> dict:
    """
    Fala do bot na aula de um exercício do banco, dentro do chat.

    O conteúdo que vai para o prompt passa por content_for_learner: o modelo vê
    o mesmo que o browser, nunca as respostas nem as pistas. A correcção
    continua a ser feita por practice_bank_answer_check.

    Args:
        stage:   "open", "message" ou "after_check" (lesson_turn.STAGES).
        message: o que o aluno escreveu, na fase "message".
        history: turnos anteriores da aula.
        score:   {"correct", "total"} da correcção já feita, na fase
                 "after_check".

    A fase "after_check" é o fim do exercício: além da fala do bot, escreve a
    PracticeCompletion que o marca como feito. Escreve-a mesmo quando o modelo
    falha, porque nessa fase a fala passa a ser a frase fixa de recurso e o
    exercício fecha na mesma — a conclusão do aluno não pode depender de o
    Ollama responder.

    Returns:
        O resultado de lesson_turn.lesson_turn, mais "exercise_id".

    Raises:
        ApplicationError: exercício que o aluno não pode abrir (404); fase
        desconhecida (400, code "practice_stage_not_found").
    """
    # A aula de um exercício é uma conversa: o bloqueio da conta fecha-a, e uma
    # ofensa escrita aqui conta para esse bloqueio como qualquer outra
    # (services/moderation/strikes.py).
    assert_chat_not_blocked(user=user)
    moderation = None
    if stage == "message" and message:
        outcome = moderate_chat(user=user, text=message)
        if outcome is not None:
            if outcome.kind == "blocked":
                raise ApplicationError(
                    "Chat is blocked", code="chat_blocked",
                    extra={"status": 403, "blocked_until": outcome.blocked_until.isoformat()},
                )
            moderation = outcome.as_dict()
    exercise = _practice_exercise_for(user=user, exercise_id=exercise_id, variant=variant)
    try:
        result = lesson_turn(
            stage=stage,
            content=content_for_learner(exercise.content),
            skill=exercise.skill,
            level=exercise.unit.level.code if exercise.unit.level else "",
            exercise_type=exercise.exercise_type,
            message=message,
            history=history,
            score=score,
            moderation=moderation,
        )
    except ValueError as exc:
        raise ApplicationError(str(exc), code="practice_stage_not_found") from exc

    if stage == "after_check":
        PracticeCompletion.objects.create(user=user, exercise=exercise)

    return {"exercise_id": exercise.id, **result}
