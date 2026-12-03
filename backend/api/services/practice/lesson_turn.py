"""
api/services/practice/lesson_turn.py

Fala do AngloBot na aula de um exercício do banco do Practice: o
exercício é feito dentro do chat e o LLM conduz a aula à volta dele.

Divisão de trabalho:
- o exercício vem da fixture e a correcção é só do código (bank_grading.py,
  POST /api/practice/bank/answer/): pontuação, pistas, explicação das opções
  erradas, definições e respostas certas são escritas de lá;
- o LLM só conduz a aula: abre o exercício, responde a dúvidas de língua,
  incentiva e liga ao exercício seguinte;
- o prompt é montado a partir do conteúdo **já sem as chaves de correcção**
  (selectors/practice/practice_bank.py:content_for_learner) e sem o texto das
  perguntas: as respostas, as pistas, as definições, a
  transcrição, os verbos dos itens e o texto modelo do writing nunca entram no
  prompt, em nenhuma fase. O que o aluno quiser perguntar sobre uma pergunta
  concreta vem na mensagem dele.

A aula tem três fases (`stage`):
- "open": o bot apresenta o exercício, antes de o aluno responder;
- "message": o aluno escreveu algo na caixa de mensagem a meio do exercício;
- "after_check": a correcção do código já apareceu no ecrã e o bot fecha o
  exercício. Os únicos factos da correcção que entram no prompt são os números
  que o próprio servidor contou e devolveu ao browser (quantas certas de
  quantas), nunca as respostas.

Falha do modelo não trava a aula: a fala passa a ser a frase fixa da fase e o
aluno continua a responder ao exercício, que é servido pelo código.
"""
from __future__ import annotations

import logging
import re

from ..ai.engines.ollama_client import ollama_text
from ..ai.reply_guards import exercise_sources, strip_copied_sentences

logger = logging.getLogger("anglobot.practice_lesson")

# Fases da aula, na ordem em que acontecem.
STAGES = ("open", "message", "after_check")

# Fala do bot quando o modelo falha, por fase: enquadra sem inventar conteúdo
# de exercício e sem comentar o desempenho.
FALLBACKS: dict[str, str] = {
    "open": "Great! Let's look at this exercise. Read what it asks and answer when you're ready.",
    "message": "Let's carry on with the exercise.",
    "after_check": "Good work. That's this exercise done.",
}

# Turnos (aluno + bot) que entram no prompt, para o contexto ficar curto.
HISTORY_TURNS = 4

# Quanto pode falar o bot em cada fase (frases e caracteres). O modelo, à
# solta, escrevia o exercício todo antes de ele aparecer, com as frases
# numeradas e as lacunas em linhas de "______".
MAX_SENTENCES = {"open": 2, "after_check": 2, "message": 3}
MAX_REPLY_CHARS = 500

# Linhas que não podem chegar ao aluno: lacunas escritas à mão, marcadores de
# lacuna das fixtures, itens numerados ou em lista (é o exercício copiado) e
# títulos de markdown.
_BLANK_RUN = re.compile(r"_{3,}|\.{4,}")
_GAP_MARKER = re.compile(r"\[\[\s*\d+\s*\]\]|\(\(\s*\d+\s*\)\)")
_LIST_LINE = re.compile(r"^\s*(?:[-*•>#]|\d+[.)])\s+")

# Título entre aspas na fala de fecho (Here it is: "Food from around the
# world".): ou é o exercício feito copiado, ou é um seguinte que não existe,
# porque a aula acaba no exercício.
_QUOTED_TITLE = re.compile(r"[\"“'‘][^\"”'’]{6,}[\"”'’]")


def _clean_reply(text: str, stage: str, content: dict | None = None) -> str:
    """
    A fala do bot pronta para o chat: sem o exercício copiado e curta.

    Três passagens: as linhas com lacunas, marcadores ou numeração saem (é o
    exercício escrito outra vez); as frases que repetem o enunciado, as opções
    ou o texto do exercício saem também (reply_guards.py), mesmo quando o
    modelo as escreve seguidas e sem lacunas; e o que sobra é cortado ao fim de
    poucas frases. O exercício aparece no bloco dele, nunca na fala.
    """
    kept = []
    for line in (text or "").splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        if _BLANK_RUN.search(stripped) or _GAP_MARKER.search(stripped):
            continue
        if _LIST_LINE.match(stripped):
            continue
        kept.append(stripped)

    reply = " ".join(" ".join(kept).split())
    if stage == "after_check":
        # Nada de títulos entre aspas na despedida: ou é o exercício actual
        # copiado, ou é um seguinte que o modelo inventou.
        reply = " ".join(
            sentence
            for sentence in re.split(r"(?<=[.!?])\s+", reply)
            if sentence.strip() and not _QUOTED_TITLE.search(sentence)
        )
    reply = strip_copied_sentences(reply, exercise_sources(content))
    if not reply:
        return ""

    sentences = re.split(r"(?<=[.!?])\s+", reply)
    limit = MAX_SENTENCES.get(stage, 3)
    reply = " ".join(sentences[:limit]).strip()
    if len(reply) > MAX_REPLY_CHARS:
        cut = reply[:MAX_REPLY_CHARS]
        end = max(cut.rfind("."), cut.rfind("!"), cut.rfind("?"))
        reply = cut[: end + 1] if end > 0 else ""
    return reply

# O que o aluno vai fazer em cada tipo, em linguagem corrente: o modelo precisa
# de saber a forma do exercício para o apresentar, sem lhe dar o conteúdo.
TYPE_IN_WORDS: dict[str, str] = {
    "reading_multiple_choice": "read a text and choose the right option for each question",
    "reading_open_response": "read a text and answer questions in their own words",
    "gap_multiple_choice": "choose the option that completes each sentence",
    "gap_word_box": "complete each sentence with a word from a box, using each word once",
    "gap_verb_box": "choose a verb from a box and write it in the right form in each sentence",
    "word_order": "put the words in the right order to make a sentence",
    "letter_order": "put the letters in the right order to spell the missing word in each sentence",
    "word_insertion": "add the missing word to each sentence",
    "sentence_correction": "correct each sentence, which is already written in the answer box",
    "gap_verb_form": "write each verb in the right form",
    "dialogue_multiple_choice": "choose the words that complete a conversation",
    "guided_writing": "write a short text following a task",
    "listening_multiple_choice": "listen to a recording and answer each question by choosing an option or a word from a box",
    "spoken_roleplay": "have a conversation out loud, phase by phase",
    "excerpt_order": "put the parts of an explanation or the lines of a conversation in the right order",
    "statement_choice": "decide, for each statement in a table, which option is right (for example, good or bad advice)",
    "matching": "match each item with one option from a list, using each option only once",
    "key_word_transformation": "complete each new sentence with three to eight words, including a given key word, so that it means the same as the original sentence",
    "word_formation": "form a word from the word in capitals to fill each gap in a text",
    "gapped_sentences": "find one word that fits the gap in all three sentences of each set",
    "spoken_long_turn": "talk about a question on a card for about two minutes, then discuss it with another speaker",
}


def _facts(*, content: dict, skill: str, level: str, exercise_type: str) -> list[str]:
    """
    Factos do exercício que podem ir para o prompt.

    Só o enquadramento: nível, skill, forma do exercício, tema, instruções do
    livro, quantas perguntas tem e, no writing, a tarefa e os tópicos a
    referir, que o aluno já tem à frente dos olhos. Nunca o texto das
    perguntas nem nada do que serve para corrigir.
    """
    lines = [
        f"The learner is at CEFR level {level}." if level else "",
        f"This is a {skill} exercise where the learner will "
        f"{TYPE_IN_WORDS.get(exercise_type, 'answer the questions')}.",
    ]
    topic = str(content.get("topic") or "").strip()
    if topic:
        lines.append(f'Topic of the exercise: "{topic}".')
    instructions = str(content.get("instructions") or "").strip()
    if instructions:
        lines.append(f'Instructions the learner can see: "{instructions}".')
    questions = content.get("questions") or []
    if questions:
        lines.append(f"It has {len(questions)} question(s).")
    task = str(content.get("task") or "").strip()
    if task:
        lines.append(f'Writing task the learner can see: "{task}".')
    notes = [str(note).strip() for note in (content.get("notes") or []) if str(note).strip()]
    if notes:
        lines.append(f"Points the task asks them to cover: {'; '.join(notes)}.")
    return [line for line in lines if line]


def _score_line(score: dict | None) -> str:
    """
    Frase com o resultado que o código contou, ou "" quando não há resultado.

    Só números: nunca que respostas eram, nem quais estavam erradas.
    """
    if not isinstance(score, dict):
        return ""
    correct, total = score.get("correct"), score.get("total")
    if not isinstance(correct, int) or not isinstance(total, int) or total <= 0:
        return ""
    correct = max(0, min(correct, total))
    return (
        f"The app has already marked the exercise and shown the learner the "
        f"result: {correct} out of {total} correct."
    )


def _lesson_prompt(
    *, stage: str, content: dict, skill: str, level: str, exercise_type: str,
    message: str, history: list[dict], score: dict | None,
) -> str:
    """
    Prompt da fala do bot: papel, factos do exercício, fase e regras.

    As regras proíbem dar ou sugerir respostas, corrigir o aluno e dizer se
    uma tentativa está certa — isso é do código, depois de o aluno pedir a
    correcção.
    """
    lines = [
        "You are AngloBot, an English teacher taking a learner through one "
        "practice exercise inside a chat.",
        *_facts(content=content, skill=skill, level=level, exercise_type=exercise_type),
    ]
    if history:
        lines.append("Conversation so far:")
        for turn in history[-HISTORY_TURNS * 2:]:
            speaker = "Learner" if turn.get("role") == "user" else "You"
            lines.append(f"{speaker}: {turn.get('content', '')}")

    if stage == "open":
        lines.append(
            "The exercise is about to appear below your message. In two "
            "sentences: open with a short, warm line (something like "
            '"Great!" or "Right then —"), then say in your own words what '
            "the learner has to do in it."
        )
        lines.append(
            "The learner can already read the instructions on screen, so "
            "never repeat them word for word and never quote them: say the "
            "same thing more briefly and in different words."
        )
    elif stage == "after_check":
        score_line = _score_line(score)
        if score_line:
            lines.append(score_line)
        # A aula do Practice tem um exercício e acaba nele: a seguir a esta
        # fala o aluno vê o botão que a conclui, e nenhum tipo de exercício
        # navega para outro. Oferecer o seguinte põe o aluno à espera do que
        # não vem.
        lines.append(
            "The exercise is finished, and so is the lesson: there is no next "
            "exercise. In one or two sentences, say a warm word about the "
            "work and close the lesson. Never offer, mention or hint at "
            "another exercise, and never ask a question. Do not go through "
            "the answers: the learner already has the app's feedback on "
            "screen."
        )
    else:
        lines.append(f'The learner has just written to you: "{message}"')
        lines.append(
            "Answer them in one to three sentences and send them back to the "
            "exercise."
        )

    lines.extend([
        "Rules:",
        "- Never give, spell out, hint at or narrow down the answer to any "
        "question in this exercise, and never say whether what the learner "
        "wrote is right or wrong. The app marks the exercise when the learner "
        "asks for it.",
        "- You may explain a word or a grammar point in general terms, with an "
        "example of your own that is not from the exercise.",
        "- Never invent extra questions, options or exercises.",
        "- Never write out the exercise: do not copy or rewrite its "
        "sentences, do not number them and never write blanks (______ or "
        "[[1]]). The app shows the exercise on screen below your message.",
        "- Write in English, plain and short, at the learner's level. No "
        "markdown, no lists, no emoji.",
    ])
    return "\n".join(lines)


def lesson_turn(
    *, stage: str, content: dict, skill: str, level: str = "", exercise_type: str = "",
    message: str = "", history: list[dict] | None = None, score: dict | None = None,
    moderation: dict | None = None,
) -> dict:
    """
    Fala do bot nesta fase da aula.

    Args:
        content:       conteúdo do exercício **já sem as chaves de correcção**
                       (content_for_learner). Passar o conteúdo completo daria
                       as respostas ao modelo.
        skill:         skill do exercício ("vocabulary", "grammar", ...).
        level:         nível CEFR da unidade ("B1", ...), ou "".
        exercise_type: tipo do exercício (PracticeExercise.EXERCISE_TYPE_CHOICES).
        stage:         "open", "message" ou "after_check".
        message:       o que o aluno escreveu (só em "message").
        history:       turnos anteriores [{"role": "user"|"assistant", "content"}].
        score:         {"correct": int, "total": int} da correcção que o
                       servidor já fez (só em "after_check").
        moderation:    aviso já decidido e gravado por quem chama, quando a
                       mensagem do aluno é ofensiva; None quando não é.

    Returns:
        {"stage", "reply", "model_failed"}, mais "moderation" (mensagem
        ofensiva: reply vazio, o browser mostra o aviso) ou "language_hint"
        (mensagem em português ou espanhol).

    Raises:
        ValueError: fase que não existe.
    """
    if stage not in STAGES:
        raise ValueError(f"unknown lesson stage {stage!r}")

    # Linguagem ofensiva e língua (decide o código): uma mensagem ofensiva não
    # vai ao modelo e dá um aviso; uma mensagem em português ou espanhol recebe
    # a resposta em inglês e a pista de como a dizer em inglês.
    #
    # A ofensa é contada por quem chama (services/practice/practice_bank.py:
    # practice_bank_lesson_turn), que tem o utilizador: a contagem é da conta e
    # a terceira ofensa bloqueia todas as conversas. Aqui só se desenha o
    # aviso que ela devolveu.
    hint = None
    if stage == "message":
        from ..moderation.hints import language_hint

        if moderation is not None:
            return {"stage": stage, "reply": "", "model_failed": False, "moderation": moderation}
        hint = language_hint(message)

    safe_history = [
        {"role": turn.get("role"), "content": str(turn.get("content", ""))}
        for turn in (history or [])
        if isinstance(turn, dict) and turn.get("role") in ("user", "assistant")
    ]

    model_failed = False
    try:
        reply = ollama_text(
            call="practice_lesson_turn",
            messages=[{"role": "user", "content": _lesson_prompt(
                stage=stage, content=content or {}, skill=skill, level=level,
                exercise_type=exercise_type, message=message, history=safe_history,
                score=score,
            )}],
            temperature=0.5,
            top_p=0.9,
        )
    except Exception as exc:  # noqa: BLE001 — a aula nunca depende do modelo
        logger.warning("practice lesson turn failed: %s", exc)
        reply = ""
        model_failed = True
    reply = _clean_reply(reply, stage, content or {})
    if not reply:
        reply, model_failed = FALLBACKS[stage], True

    result = {"stage": stage, "reply": reply, "model_failed": model_failed}
    if hint is not None:
        result["language_hint"] = hint
    return result
