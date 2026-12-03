"""
api/services/practice/spoken_roleplay.py

Parte oral de uma secção de speaking do Practice (PracticeExercise do tipo
spoken_roleplay): a conversa corre por fases, o bot fala em cada fase e o
resumo do fim é feito pelo código.

Separação:
- o conteúdo é da fixture (situação, papéis, expressões-alvo, conversa modelo
  e a tarefa de cada fase) e as fases são contadas aqui, no servidor;
- o LLM só escreve a fala do bot, para a conversa andar. Nunca corrige, nunca
  avalia e nunca diz ao aluno se usou as expressões;
- o resumo do fim (que expressões o aluno disse, quantas fases completou) é
  contado pelo código sobre a transcrição, com a mesma normalização das
  respostas escritas (services/practice/bank_grading.py). Sem nota.

Falha do modelo não interrompe a conversa: a fala do bot passa a ser uma frase
fixa e a fase avança como estava previsto. Uma fala que narre a vez do aluno
(speaks_for_the_learner) é descartada pelo mesmo caminho de uma falha.
"""
from __future__ import annotations

import logging
import re

from ..ai.engines.ollama_client import ollama_text
from .bank_grading import normalize_loose_answer

logger = logging.getLogger("anglobot.practice_speaking")

# Frase do bot quando o modelo falha: leva a conversa para a fase seguinte sem
# inventar conteúdo de exercício.
BOT_FALLBACK = "Right, I see. Let's carry on."

# Turnos do aluno que entram no prompt, para o contexto ficar curto.
HISTORY_TURNS = 4

# Palavras mínimas de uma fase para ela contar como feita no resumo.
#
# O resumo conta fases, e uma fase é um turno do aluno. Uma transcrição de uma
# ou duas palavras não é um turno: é o reconhecimento a apanhar um som solto ou
# o aluno a desistir da fase. A contar, o resumo diz ao aluno que completou uma
# parte da conversa que não aconteceu — e é a contagem, não o conteúdo, que ele
# lê no fim.
#
# O limiar é o mínimo que distingue um turno de um resto de áudio, e não uma
# medida de qualidade: o resumo não avalia (ver o cabeçalho deste ficheiro).
MIN_PHASE_WORDS = 3


def expressions_said(transcript: str, expressions: list[str]) -> list[str]:
    """
    Expressões da lista que aparecem na transcrição, pela ordem da lista.

    A comparação ignora pontuação, maiúsculas e a diferença entre a forma
    curta e a longa (bank_grading.normalize_loose_answer), sobre o texto
    inteiro: "Got to go" conta em "Sorry, I've got to go now", e "I'm fine,
    thanks" conta em "I am fine thanks" — a transcrição não traz a pontuação
    do livro e o aluno diz muitas vezes a forma longa.

    Args:
        transcript:  o que o aluno disse, transcrito.
        expressions: expressões-alvo a procurar.

    Returns:
        As expressões encontradas, sem repetidos.
    """
    said = normalize_loose_answer(transcript or "")
    if not said:
        return []
    found: list[str] = []
    for expression in expressions:
        target = normalize_loose_answer(expression)
        if target and target in said and expression not in found:
            found.append(expression)
    return found


def _phase(content: dict, number: int) -> dict | None:
    """Fase com este número, ou None."""
    for phase in content.get("phases") or []:
        if phase.get("number") == number:
            return phase
    return None


# Como o bot fala em cada nível: frases do tamanho das do livro.
LEVEL_STYLE = {
    "A1": "Use only very simple, common words and very short sentences (up to 8 words), like the model conversation.",
    "A2": "Use simple, common words and short sentences (up to 12 words), like the model conversation.",
    "B1": "Use clear, everyday English and short sentences.",
}
DEFAULT_STYLE = "Speak naturally, at the level of the model conversation."


def _level_code(level: str | None) -> str:
    """Código do nível em duas letras e maiúsculas ("b2" ou "B2 First" dão "B2")."""
    return (level or "").upper()[:2]


def _bot_prompt(*, content: dict, phase: dict, transcript: str, history: list[dict], level: str | None = None,
                next_phase: dict | None = None) -> str:
    """
    Prompt da fala do bot: papel, situação, a conversa modelo do livro (o tom e
    o tamanho das falas), a tarefa da fase, a da fase seguinte (a fala do bot
    tem de a preparar: \"The new person says his name\" → o bot diz o nome) e
    os últimos turnos.

    O prompt proíbe o bot de usar as expressões-alvo (são a matéria do aluno) e
    de comentar o desempenho, e pede uma ou duas frases ao nível da unidade.
    """
    model = content.get("model") or []
    lines = [
        f"You are role-playing with an English learner. Your role: {content['role_bot']}",
        f"Situation: {content['situation']}",
    ]
    if model:
        lines.append("Model conversation from the coursebook (copy its style and length, and use these names):")
        lines += [f"{line.get('speaker', '')}: {line.get('text', '')}" for line in model if isinstance(line, dict)]
    lines.append(f"The learner is now doing this: {phase['task']}")
    if next_phase is not None:
        lines.append(
            f"After your reply, the learner will do this: {next_phase['task']} "
            "Your reply must make that possible (for example, say what the learner needs to answer)."
        )
    if history:
        lines.append("Conversation so far:")
        for turn in history[-HISTORY_TURNS * 2:]:
            speaker = "Learner" if turn.get("role") == "user" else "You"
            lines.append(f"{speaker}: {turn.get('content', '')}")
    if transcript:
        lines.append(f'The learner just said: "{transcript}"')
    lines.extend([
        LEVEL_STYLE.get(_level_code(level), DEFAULT_STYLE),
        "Reply in one or two short sentences, in character. Write only your words: no name before them, "
        "no quotation marks, no stage directions.",
        "Never use these expressions yourself, because they are the learner's "
        f"to practise: {', '.join(content.get('targets') or [])}.",
        "Never say whether the learner was right or wrong, never correct them "
        "and never mention the exercise, the phases or the expressions.",
        "Speak only as your own character: never write the learner's words, never speak for another "
        "person and never write instructions to the learner, in brackets or otherwise.",
        "Use the learner's name only if they said it and exactly as they said it; if you are not sure "
        "of it, do not use a name at all.",
    ])
    return "\n".join(lines)


# Indicação de cena entre parêntesis: o modelo escrevia instruções ao aluno no
# meio da fala ("(Now it's your turn to respond to Karl)"), que numa conversa
# falada não fazem sentido nenhum.
_STAGE_DIRECTION = re.compile(r"\s*[(\[][^)\]]*[)\]]")


def _clean_reply(reply: str, content: dict) -> str:
    """Tira aspas, indicações de cena e o nome do falante que o modelo às vezes põe."""
    text = " ".join(_STAGE_DIRECTION.sub(" ", reply or "").split())
    names = {str(line.get("speaker", "")).strip() for line in content.get("model") or [] if isinstance(line, dict)}
    names |= {"You", "Bot", "AngloBot"}
    for name in names:
        if name and text.lower().startswith(name.lower() + ":"):
            text = text[len(name) + 1:].strip()
    return text.strip().strip('"').strip("\u201c\u201d").replace('"', "").strip()


# Aberturas de uma fala que conta o que o aluno fez ou disse. O bot fala com o
# aluno; não narra a vez dele nem lhe põe palavras na boca.
#
# O prompt já o proíbe, e há um teste que o prende. Esta é a segunda barreira,
# do lado do código, como a das perguntas em services/lesson/script/speech.py:
# uma regra escrita no prompt é uma regra que o modelo pode não seguir, e a
# fala sai para o ecrã na mesma.
_SPEAKS_FOR_LEARNER = re.compile(
    # O sujeito, com ou sem contracção ("I've just heard", "I'd found"), e a
    # seguir um verbo de narrar ou de opinar.
    r"^\s*(?:i|we)(?:['\u2019](?:ve|d|m|ll))?\s+"
    r"(?:was|were|had|have|just|saw|went|told|said|think|thought|heard|"
    r"remember|remembered|found|got|met|wanted|tried|felt)\b",
    re.IGNORECASE,
)


def speaks_for_the_learner(reply: str) -> bool:
    """
    True numa fala do bot que conta, na primeira pessoa, o que o aluno viveu.

    Mede o princípio da frase, que é onde o sujeito está: o bot pode dizer "I
    see" ou "I'm sorry to hear that" — são reacções e não relatos — e por isso
    a lista é dos verbos de narrar e de opinar, não de qualquer "I".
    """
    for frase in re.split(r"(?<=[.!?])\s+", (reply or "").strip()):
        if _SPEAKS_FOR_LEARNER.match(frase):
            return True
    return False


def spoken_roleplay_turn(
    *, content: dict, phase_number: int, transcript: str, history: list[dict] | None = None, level: str | None = None,
) -> dict:
    """
    Fala do bot na fase pedida e a fase seguinte.

    Args:
        content:      PracticeExercise.content do spoken_roleplay.
        phase_number: fase em curso, a começar em 1.
        transcript:   o que o aluno acabou de dizer nesta fase (vazio na abertura).
        history:      turnos anteriores [{"role": "user"|"assistant", "content"}].
        level:        nível da unidade (A1…C2): o tamanho e as palavras das
                      falas do bot.

    Returns:
        {"reply", "phase", "next_phase" | None, "said": [expressão],
         "model_failed"}

        `said` são as expressões-alvo desta fase que a transcrição traz — só
        para o resumo, nunca mostradas como correcção a meio da conversa.
        `next_phase` é None quando esta era a última.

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
            call="practice_spoken_roleplay",
            messages=[{"role": "user", "content": _bot_prompt(
                content=content, phase=phase, transcript=transcript, history=safe_history, level=level,
                next_phase=_phase(content, phase_number + 1),
            )}],
            temperature=0.6,
            top_p=0.9,
        )
    except Exception as exc:  # noqa: BLE001 — a conversa nunca depende do modelo
        logger.warning("practice spoken roleplay turn failed: %s", exc)
        reply = ""
        model_failed = True
    reply = _clean_reply(reply, content)
    # A fala que narra a vez do aluno é descartada como uma falha do modelo: o
    # BOT_FALLBACK leva a conversa à fase seguinte sem inventar o que ele viveu.
    if speaks_for_the_learner(reply):
        logger.warning("practice spoken roleplay turn spoke for the learner: %r", reply[:120])
        reply = ""
    if not reply:
        reply, model_failed = BOT_FALLBACK, True

    phases = content.get("phases") or []
    next_phase = phase_number + 1 if phase_number < len(phases) else None
    return {
        "reply": reply,
        "phase": phase_number,
        "next_phase": next_phase,
        "said": expressions_said(transcript, phase.get("targets") or []),
        "model_failed": model_failed,
    }


def spoken_roleplay_summary(*, content: dict, transcripts: dict[int, str], clear: bool | None = None) -> dict:
    """
    Resumo do fim, contado pelo código: sem nota, sem texto do modelo.

    Args:
        content:     PracticeExercise.content do spoken_roleplay.
        transcripts: transcrição do aluno por fase ({1: "...", 2: "..."}).
        clear:       o áudio foi percebido (porteiro de inteligibilidade do
                     Whisper, services/ai/engines/pronunciation.py); None
                     quando a análise não correu.

    Returns:
        {"phases_done", "phases_total", "said": [expressão],
         "missing": [expressão], "by_phase": {fase: [expressão]}, "clear"}

        `said` são as expressões-alvo do exercício que aparecem em qualquer
        fase; `missing` as que ficaram por dizer.

        `phases_done` conta as fases com um turno do aluno — pelo menos
        MIN_PHASE_WORDS palavras na transcrição dela. As expressões contam-se
        em todas as fases, com turno ou sem ele: uma expressão dita é uma
        expressão dita.
    """
    phases = content.get("phases") or []
    targets = content.get("targets") or []

    by_phase: dict[int, list[str]] = {}
    for phase in phases:
        number = phase.get("number")
        by_phase[number] = expressions_said(transcripts.get(number, ""), targets)

    said = [expression for expression in targets if any(expression in found for found in by_phase.values())]
    return {
        "phases_done": sum(
            1 for number in by_phase
            if len((transcripts.get(number) or "").split()) >= MIN_PHASE_WORDS
        ),
        "phases_total": len(phases),
        "said": said,
        "missing": [expression for expression in targets if expression not in said],
        "by_phase": by_phase,
        "clear": clear,
    }
