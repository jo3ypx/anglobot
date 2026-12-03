"""
api/services/lesson/script/service.py

Escrita: um turno de um step de lição com guião, com o estado guardado em
LessonStepSession. A lógica do step está em engine.py (pura); aqui só se lê o
guião e o estado, se chama o motor e se grava.

Concorrência: o motor corre **fora** de qualquer transacção, porque pode
chamar o modelo (segundos). A gravação é que é atómica: volta a ler a linha
com select_for_update e só grava se o estado ainda for o que foi lido
(state["rev"]); se outro pedido o mudou entretanto (duplo clique, outro
separador), devolve 409 e o browser recarrega. Assim a base de dados nunca
fica bloqueada à espera do Ollama.

Acções (POST /api/lesson/script/):
  begin          abrir a página do step: um step por concluir recomeça do
                 início (nada do step fica
                 guardado antes de o concluir); um step concluído devolve a
                 conversa toda (rever);
  start          devolve a conversa como está (o browser recarrega o estado
                 depois de um 409, sem perder o que o aluno fez nesta visita);
  continue       passa o cartão lido, o áudio ouvido ou o exercício terminado;
  grade          corrige o exercício do bloco (answers, attempt "first"/"retry");
  answer         resposta a um momento aberto (block_id, text);
  message        pergunta livre do aluno (text);
  spoken_turn    fala do bot numa fase da parte oral (phase, transcript, history);
  spoken_finish  resumo da parte oral (transcripts);
  writing        feedback do texto do aluno (text, stage "first"/"rewrite").

Um step concluído não se altera: begin e start devolvem a conversa gravada, e
qualquer outra acção dá 409 (engine.ScriptStateError), sem gravar nada. É o que
garante que a cópia do step que o aluno revê é a que ficou no fim.

Cada turno regista o dia na sequência de dias do perfil (views/lesson/script.py).

**O servidor conclui o step.** Quando o motor chega ao fim do guião, a mesma
transacção que grava a sessão marca o step concluído no progresso, com o
relatório do fim, avança o step actual e grava as tentativas para o Practice
(completion.py:step_completion_record). O browser nunca marca steps: no
*Terminar* relê o progresso (hooks/chat/lesson/useLessonCompletion.ts).
"""
from __future__ import annotations

import copy

from django.db import transaction

from ....core.exceptions import ApplicationError
from ...moderation.strikes import assert_chat_not_blocked, moderate_chat
from ....models import CurriculumUnit, LessonStepContent, LessonStepSession
from . import engine
from .script_format import is_script
from .speech import ModelSpeaker
from .completion import step_completion_record

# As acções que o endpoint do guião aceita.
ACTIONS = (
    "begin", "start", "continue", "grade", "answer", "message",
    "spoken_turn", "spoken_finish", "writing",
)

# Acções que só lêem o estado (a fala do bot na parte oral não o muda).
READ_ONLY_ACTIONS = ("spoken_turn",)

# Acções que trazem texto escrito pelo aluno, e que por isso passam pela
# moderação. A parte oral e a escrita não entram: a primeira é transcrita de
# voz e a segunda é o texto do exercício, que o feedback já trata.
TEXT_ACTIONS = ("answer", "message")


def lesson_script_get(*, unit_code: str, step: str, variant: str) -> tuple[CurriculumUnit, dict]:
    """
    O guião de um step, ou 404 se o step não existe ou não é um guião.
    """
    row = (
        LessonStepContent.objects.select_related("unit__level")
        .filter(unit__code=unit_code, unit__active=True, variant=variant.upper(), step=step, active=True)
        .first()
    )
    if row is None or not is_script(row.content):
        raise ApplicationError("Lesson script not found", extra={"status": 404})
    return row.unit, row.content


def public_state(script: dict, state: dict) -> dict:
    """O que o browser precisa de saber do estado, sem respostas."""
    blocks = script["blocks"]
    position = min(state["position"], len(blocks))
    current = blocks[position] if position < len(blocks) else None
    interactive = [b for b in blocks if b["type"] in engine.INTERACTIVE]
    done_interactive = sum(1 for b in blocks[:position] if b["type"] in engine.INTERACTIVE)
    return {
        "waiting": state["waiting"],
        "block_id": current["id"] if current and state["waiting"] else None,
        "exercise_final": bool(current and state["final"].get(current["id"])),
        "done": state["done"],
        "progress": {"done": len(interactive) if state["done"] else done_interactive, "total": len(interactive)},
        "objective": script["objective"],
    }


def _run(action: str, script: dict, state: dict, speaker, params: dict) -> tuple[dict, list[dict], dict | None]:
    """Corre a acção no motor. Devolve (estado novo, eventos para o browser, resultado)."""
    result = None
    if action == "begin" and not state["done"]:
        # Abrir (ou refrescar) a página de um step por concluir recomeça-o.
        state = {**engine.new_state(), "rev": state.get("rev", 0)}
    if action in ("begin", "start"):
        engine.start(script, state, speaker)
        return state, engine.events_for_learner(state), None
    block_id = params["block_id"]
    if action == "continue":
        events = engine.continue_block(script, state, block_id, speaker)
    elif action == "grade":
        result, events = engine.grade(script, state, block_id, params["answers"], params["attempt"])
    elif action == "answer":
        events = engine.answer_open(
            script, state, block_id, params["text"], speaker, moderation=params["moderation"],
        )
    elif action == "message":
        events = engine.message(script, state, params["text"], speaker, moderation=params["moderation"])
    elif action == "spoken_turn":
        result = engine.spoken_turn(
            script, state, block_id, params["phase"], params["transcript"], params["history"], speaker,
        )
        events = []
    elif action == "spoken_finish":
        result, events = engine.spoken_finish(script, state, block_id, params["transcripts"], speaker)
    else:  # writing
        result, events = engine.writing_feedback(script, state, block_id, params["text"], params["stage"], speaker)
    return state, events, result


def lesson_script_turn(
    *,
    user,
    unit_code: str,
    step: str,
    variant: str,
    action: str,
    block_id: str = "",
    text: str = "",
    answers: dict[str, str] | None = None,
    attempt: str = "first",
    phase: int = 1,
    transcript: str = "",
    history: list[dict] | None = None,
    transcripts: dict | None = None,
    stage: str = "first",
    ui_language: str = "en-GB",
) -> dict:
    """
    Um turno do step.

    Returns:
        {"events": [...] (em begin/start: todos; nas outras acções: os novos
         e os que mudaram), "state": public_state, "result": resultado da
         correcção, da fala da parte oral, do resumo oral ou do feedback}

    Raises:
        ApplicationError: 404 sem guião; 409 (code "lesson_script_stale") quando
        a acção não corresponde ao momento do step ou o estado mudou entretanto
        (o browser recarrega com start).
    """
    if action not in ACTIONS:
        raise ApplicationError(f"Unknown action {action!r}", extra={"status": 400})
    # O bloqueio da conta fecha todas as conversas, e um step é uma delas
    # (services/moderation/strikes.py).
    assert_chat_not_blocked(user=user)

    variant = variant.upper()
    unit, script = lesson_script_get(unit_code=unit_code, step=step, variant=variant)
    speaker = ModelSpeaker(level=unit.level.code, variant=variant, ui_language=ui_language)
    # Linguagem ofensiva: decide-se aqui, que é onde há utilizador. A contagem
    # é da conta e é a mesma de todas as conversas; a terceira ofensa bloqueia
    # e o step morre com ela — um step por concluir recomeça do princípio na
    # próxima abertura (ver o "begin" em _run), por isso não há nada a apagar.
    moderation = None
    if action in TEXT_ACTIONS and text.strip():
        outcome = moderate_chat(user=user, text=text)
        if outcome is not None:
            if outcome.kind == "blocked":
                raise ApplicationError(
                    "Chat is blocked", code="chat_blocked",
                    extra={"status": 403, "blocked_until": outcome.blocked_until.isoformat()},
                )
            moderation = {**outcome.as_dict(), "limit": 0}

    params = {
        "block_id": block_id, "text": text, "answers": answers or {}, "attempt": attempt,
        "phase": phase, "transcript": transcript, "history": history or [],
        "transcripts": transcripts or {}, "stage": stage, "moderation": moderation,
    }

    session, _ = LessonStepSession.objects.get_or_create(
        user=user, unit=unit, variant=variant, step=step,
        defaults={"state": engine.new_state()},
    )
    read_rev = (session.state or {}).get("rev", 0)
    state = {**engine.new_state(), **copy.deepcopy(session.state or {})}
    # Um estado gravado antes de o `items` deixar de ser escrito ainda o traz:
    # sai aqui, para não voltar a ser gravado. Sai antes do `original`, de
    # propósito — assim uma acção que não muda nada continua a não gravar, e o
    # campo desaparece da linha na primeira gravação que houver por outra razão
    # (engine.py:_grade_exercise_block diz porque é que ele saiu).
    state.pop("items", None)
    original = copy.deepcopy(state)

    # Um step que recomeça não leva as gravações da vez anterior: nada de um
    # step por concluir fica guardado. São provisórias, da leitura e da parte
    # oral; as de um step concluído nunca passam por aqui, porque
    # `state["done"]` é verdadeiro e um step concluído não recomeça. A decisão
    # lê-se aqui porque o _run do `begin` substitui o estado.
    restarting = action == "begin" and not state["done"] and state["events"]

    # O motor (e o modelo) correm sem transacção aberta.
    try:
        state, events, result = _run(action, script, state, speaker, params)
    except engine.ScriptStateError as exc:
        raise ApplicationError(str(exc), code="lesson_script_stale", extra={"status": 409}) from exc

    # Depois do motor, e não antes: um `begin` que não chegue a reiniciar o
    # step deixaria o aluno com o estado antigo e sem as gravações dele.
    if restarting:
        # Import local: services/user/audio_recordings.py traz o storage de
        # ficheiros do Django atrás, e este módulo é sobre o guião e o estado.
        # Ao topo, obrigava quem só quer correr o motor a montar o storage.
        from ...user.audio_recordings import step_recordings_clear

        step_recordings_clear(user=user, unit_code=unit.code, variant=variant, step=step)

    # Retomar (start num step começado) e a fala da parte oral não mudam nada.
    if action not in READ_ONLY_ACTIONS and state != original:
        with transaction.atomic():
            locked = LessonStepSession.objects.select_for_update().get(pk=session.pk)
            if (locked.state or {}).get("rev", 0) != read_rev:
                raise ApplicationError(
                    "The lesson changed in another request", code="lesson_script_stale", extra={"status": 409},
                )
            state["rev"] = read_rev + 1
            locked.state = state
            locked.completed = state["done"]
            locked.save(update_fields=["state", "completed", "updated_at"])
            # O step acabou de ficar concluído: o servidor marca-o no progresso
            # e grava as tentativas, na mesma transacção — uma vez só, porque um
            # step concluído não muda.
            if state["done"] and not original["done"]:
                step_completion_record(
                    user=user, unit=unit, variant=variant, step=step, script=script, state=state,
                )

    response = {"events": events, "state": public_state(script, state)}
    if result is not None:
        response["result"] = result
    return response
