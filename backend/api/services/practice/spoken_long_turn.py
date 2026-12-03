"""
api/services/practice/spoken_long_turn.py

Long turn falado do Practice (PracticeExercise do tipo spoken_long_turn, o
formato do exame de Proficiency): o aluno fala cerca de dois minutos sobre a
pergunta de um cartão; depois o bot, como o outro candidato, responde, e
segue-se uma discussão por fases.

Separação, como na parte oral dos roleplays (spoken_roleplay.py):
- o conteúdo é da fixture (cartão, papel do bot, a tarefa do aluno e o que o
  bot faz em cada fase) e as fases são contadas aqui;
- o LLM só escreve a fala do bot. Nunca corrige, nunca avalia e nunca diz ao
  aluno se falou bem;
- o resumo do fim é do código, sem nota: tempo falado no long turn contra o
  tempo pedido, ideias do cartão referidas (procuradas na transcrição), fases
  feitas e o veredicto de inteligibilidade do Whisper.

Falha do modelo não interrompe a conversa: a fala do bot passa a ser uma frase
fixa e a fase avança.
"""
from __future__ import annotations

import logging
import re

from ..ai.engines.ollama_client import ollama_text

logger = logging.getLogger("anglobot.practice_speaking")

# A fala usada quando o modelo não responde.
BOT_FALLBACK = "That's an interesting point. Let's keep going."
# Quantos turnos da conversa entram no pedido ao modelo.
HISTORY_TURNS = 4
# O long turn é longo: o que o aluno disse entra no prompt cortado a este tamanho.
TRANSCRIPT_LIMIT = 3000


def _compact(text: str) -> str:
    """Só letras e algarismos, em minúsculas: \"e-mail\" e \"email\" ficam iguais."""
    return re.sub(r"[^a-z0-9]", "", (text or "").lower().replace("\u2019", "'"))


def idea_mentioned(transcript: str, idea: str) -> bool:
    """
    A ideia do cartão aparece na transcrição?

    Compara sem espaços, hífenes nem maiúsculas (\"e-mail\" conta em \"emails\",
    \"chat rooms\" em \"chatrooms\"). Uma ideia de várias palavras conta também
    pelas duas últimas (\"Internet chat rooms\" conta com \"chat rooms\"), e um
    plural também pelo singular. É um indicador para o resumo, não uma nota.
    """
    said = _compact(transcript)
    if not said:
        return False
    words = idea.split()
    candidates = {_compact(idea), _compact(" ".join(words[-2:]))}
    candidates |= {candidate[:-1] for candidate in candidates if candidate.endswith("s") and len(candidate) > 4}
    return any(candidate and candidate in said for candidate in candidates)


def _phase(content: dict, number: int) -> dict | None:
    """Fase com este número dentro do conteúdo do exercício, ou None."""
    for phase in content.get("phases") or []:
        if phase.get("number") == number:
            return phase
    return None


def _bot_prompt(*, content: dict, phase: dict, transcript: str, history: list[dict]) -> str:
    """
    Prompt da fala do bot depois de o aluno falar numa fase: o papel, o cartão,
    o que o bot faz nesta fase (da fixture) e os últimos turnos.
    """
    card = content.get("card") or {}
    lines = [
        f"You are {content['role_bot']}, talking with an English learner in a speaking task.",
        f"The question on the card: {card.get('title', '')}",
        f"Ideas printed on the card: {', '.join(card.get('bullets') or [])}.",
        f"The learner has just done this: {phase['task']}",
    ]
    if history:
        lines.append("Conversation so far:")
        for turn in history[-HISTORY_TURNS * 2:]:
            speaker = "Learner" if turn.get("role") == "user" else "You"
            lines.append(f"{speaker}: {turn.get('content', '')}")
    if transcript:
        lines.append(f'The learner just said: "{transcript[:TRANSCRIPT_LIMIT]}"')
    lines.extend([
        f"Now do this: {phase['bot']}",
        "Speak naturally, as another candidate would, in three or four sentences at most.",
        "Never say whether the learner was right or wrong, never correct their English, "
        "never give them a mark or feedback, and never mention the exercise or the phases.",
    ])
    return "\n".join(lines)


def spoken_long_turn_turn(*, content: dict, phase_number: int, transcript: str, history: list[dict] | None = None) -> dict:
    """
    Fala do bot depois de o aluno falar na fase pedida, e a fase seguinte.

    Returns:
        {"reply", "phase", "next_phase" | None, "said": [], "model_failed"}
        (a mesma forma do turno da parte oral; `said` fica vazio, porque aqui
        não há expressões-alvo).

    Raises:
        ValueError: fase que não existe no conteúdo.
    """
    phase = _phase(content, phase_number)
    if phase is None:
        raise ValueError(f"phase {phase_number} not in this exercise")
    safe_history = [
        {"role": turn.get("role"), "content": str(turn.get("content", ""))}
        for turn in (history or [])
        if isinstance(turn, dict) and turn.get("role") in ("user", "assistant")
    ]
    model_failed = False
    try:
        reply = ollama_text(
            call="practice_spoken_long_turn",
            messages=[{"role": "user", "content": _bot_prompt(
                content=content, phase=phase, transcript=transcript, history=safe_history,
            )}],
            temperature=0.6,
            top_p=0.9,
        )
    except Exception as exc:  # noqa: BLE001 — a conversa nunca depende do modelo
        logger.warning("practice spoken long turn failed: %s", exc)
        reply = ""
        model_failed = True
    if not reply:
        reply, model_failed = BOT_FALLBACK, True
    phases = content.get("phases") or []
    return {
        "reply": reply,
        "phase": phase_number,
        "next_phase": phase_number + 1 if phase_number < len(phases) else None,
        "said": [],
        "model_failed": model_failed,
    }


def spoken_long_turn_summary(
    *, content: dict, transcripts: dict[int, str], seconds: float | None = None, clear: bool | None = None,
) -> dict:
    """
    Resumo do fim, contado pelo código: sem nota, sem texto do modelo.

    Args:
        transcripts: transcrição do aluno por fase ({1: "...", 2: "..."}).
        seconds:     duração das gravações do long turn (fase 1), medida no
                     browser; None quando não foi possível medir.
        clear:       veredicto de inteligibilidade do Whisper, ou None.

    Returns:
        {"phases_done", "phases_total", "seconds" | None, "target_seconds",
         "ideas_mentioned": [ideia], "ideas_missing": [ideia], "clear",
         "possible_answer": [{"speaker", "text"}] | None}

        As ideias procuram-se no long turn (fase 1). A resposta possível só
        chega aqui, no fim.
    """
    phases = content.get("phases") or []
    bullets = (content.get("card") or {}).get("bullets") or []
    long_turn = transcripts.get(1, "")
    mentioned = [idea for idea in bullets if idea_mentioned(long_turn, idea)]
    return {
        "phases_done": sum(1 for phase in phases if (transcripts.get(phase.get("number")) or "").strip()),
        "phases_total": len(phases),
        "seconds": round(seconds) if seconds is not None else None,
        "target_seconds": content.get("speaking_seconds"),
        "ideas_mentioned": mentioned,
        "ideas_missing": [idea for idea in bullets if idea not in mentioned],
        "clear": clear,
        "possible_answer": content.get("possible_answer"),
    }
