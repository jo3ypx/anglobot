"""
api/services/placement/placement_session.py

Orquestra o fluxo do Placement Test: gere a sessão (guardada em cache
via pickle, TTL de 2 horas) e delega o cálculo IRT ao motor em
placement_engine.py (start_placement / submit_placement_answer /
PlacementState).

Padrão start/submit: cada etapa é um pedido HTTP independente, com o
estado intermédio guardado explicitamente entre elas em cache (ao
contrário de Exam/ProgressCheck, cujo estado vive numa sessão
persistida em BD).

Ao completar um teste, cria-se um PlacementAttempt (ver
models/placement/placement.py) antes de apagar a sessão de cache —
é o único ponto onde o resultado agregado (θ, SEM, nível final)
sobrevive para além da sessão em si. Um teste que acaba pelo relógio
passa pelo mesmo sítio (placement_time_up).
"""
from __future__ import annotations

import logging
import pickle

from django.core.cache import cache

from ...core.exceptions import ApplicationError
from ...models import PlacementAttempt
from ...selectors.placement.placement import placement_question_get, placement_questions_active_list
from .placement_engine import (
    PlacementState,
    completion_payload,
    start_placement,
    submit_placement_answer,
)
from .irt_model import compute_sem

logger = logging.getLogger("anglobot.placement")

_SESSION_TTL = 60 * 60 * 2  # 2 horas
_SESSION_PREFIX = "placement_session:"


def _session_key(session_id: str) -> str:
    """Chave da sessão em cache, com o prefixo do domínio."""
    return f"{_SESSION_PREFIX}{session_id}"


def _session_get(session_id: str) -> PlacementState | None:
    """
    Estado da sessão guardado em cache, ou None se não existir, tiver expirado
    ou não puder ser lido.
    """
    raw = cache.get(_session_key(session_id))
    if raw is None:
        return None
    try:
        return pickle.loads(raw)
    except Exception:
        return None


def _session_set(session_id: str, state: PlacementState) -> None:
    """Grava o estado da sessão em cache, com o prazo de _SESSION_TTL."""
    cache.set(_session_key(session_id), pickle.dumps(state), _SESSION_TTL)


def _session_delete(session_id: str) -> None:
    """Apaga a sessão da cache; apagar uma sessão inexistente não é erro."""
    cache.delete(_session_key(session_id))


def placement_abandon(*, session_id: str) -> None:
    """
    Apaga a sessão de cache correspondente a um Placement Test
    abandonado. Idempotente por desenho: uma sessão já expirada pelo
    TTL, ou já removida por placement_submit_answer ao terminar, não é
    um erro — é só mais uma forma de a sessão já não existir. Chamado
    em reacção a um evento do browser (mudança de separador, saída de
    fullscreen); nunca deve levantar excepção por a sessão já ter
    desaparecido por outra via normal.

    Sem user= — mesma decisão de anonimato do resto deste ficheiro.
    Nenhum registo persistente é criado para uma tentativa abandonada;
    só existe PlacementAttempt de tentativas completas.
    """
    _session_delete(session_id)


def placement_start() -> dict:
    """
    Começa um teste de nivelamento e devolve a primeira pergunta.

    Cria o estado em cache com um UUID próprio e escolhe a pergunta inicial pelo
    motor adaptativo.

    Returns:
        {"session_id", "question", "question_number", "theta"}.

    Sem "estimated_level": a estimativa de abertura é sempre a mesma (θ = 0, que
    dá B1) e não passou por regra nenhuma, e enviá-la punha no estado do browser
    um nível que uma tentativa interrompida mostraria como resultado.

    Raises:
        ApplicationError: 404 se não houver perguntas activas, ou se o motor não
        conseguir escolher nenhuma.
    """
    questions = placement_questions_active_list()
    if not questions:
        raise ApplicationError("No placement questions available. Import them first.", extra={"status": 404})

    state, first_question = start_placement(questions)
    _session_set(state.session_id, state)

    if first_question is None:
        raise ApplicationError("Could not select a placement question.", extra={"status": 404})

    return {
        "session_id": state.session_id,
        "question": first_question,
        "question_number": state.current_question_number,
        "theta": state.theta,
    }


def placement_submit_answer(*, session_id, question_id, answer: str = "") -> dict:
    """
    Regista a resposta a uma pergunta e devolve a seguinte, ou o resultado
    final.

    No fim do teste, grava o PlacementAttempt e apaga a sessão da cache.

    Args:
        session_id: o UUID da sessão em cache.
        question_id: a chave primária da pergunta respondida.
        answer: a resposta dada pelo aluno.

    Raises:
        ApplicationError: 400 se a sessão for inválida ou tiver expirado; 404 se
        a pergunta não existir.
    """
    state = _session_get(session_id) if session_id else None
    if not state:
        raise ApplicationError("Invalid or expired placement session.", extra={"status": 400})

    question = placement_question_get(question_id=question_id)
    if not question:
        raise ApplicationError("Placement question not found.", extra={"status": 404})

    all_questions = placement_questions_active_list()
    result = submit_placement_answer(
        state=state, question=question, user_answer=answer, all_questions=all_questions,
    )
    _session_set(session_id, state)

    if result.get("completed"):
        _session_delete(session_id)
        _record_placement_attempt(result=result)

    return result


def placement_time_up(*, session_id: str) -> dict:
    """
    O cronómetro do Placement chegou a zero: fecha a sessão com as respostas
    que houver, classifica-a pela mesma regra de um teste que acaba sozinho
    (completion_payload → final_level_from_evidence) e grava o
    PlacementAttempt.

    O fim por tempo não pode ser só do lado do browser: o
    usePlacementFlow.ts:forceComplete marca o estado local como concluído, e
    sem esta chamada o candidato recebia um nível sem nada ficar registado, o
    que tirava dos KPIs agregados precisamente as tentativas de quem fica sem
    tempo. Uma sessão que não existe (expirou, ou a última resposta fechou o
    teste antes de o relógio chegar ao fim) não é erro: devolve
    `recorded: False` e o frontend fica com a estimativa que já tinha.
    """
    state = _session_get(session_id) if session_id else None
    if not state or state.completed or not state.responses:
        return {"completed": True, "recorded": False}

    result = completion_payload(state, compute_sem(state.responses, state.theta),
                                is_correct=False, score=0.0)
    _session_delete(session_id)
    _record_placement_attempt(result=result)
    # `correct` e `score` são da última resposta corrigida, e aqui não houve
    # nenhuma: ficam de fora do que volta ao frontend.
    return {**{k: v for k, v in result.items() if k not in ("correct", "score")},
            "recorded": True}


def _record_placement_attempt(*, result: dict) -> None:
    """
    Persiste o resultado final de um Placement Test completo. Nunca
    propaga uma excepção: uma falha ao gravar o registo analítico não
    deve impedir o candidato de receber o resultado do teste, que é o
    que importa nesse momento. Deliberadamente sem utilizador associado
    — ver docstring de PlacementAttempt em models/placement/placement.py.
    """
    try:
        PlacementAttempt.objects.create(
            final_level=result.get("estimated_level", ""),
            theta=result.get("theta", 0.0),
            sem=result.get("sem", 0.0),
            ci_low=result.get("ci_low", ""),
            ci_high=result.get("ci_high", ""),
            total_questions=result.get("total_questions", 0),
            correct_count=result.get("correct_count", 0),
        )
    except Exception:
        logger.exception("Failed to record PlacementAttempt")
