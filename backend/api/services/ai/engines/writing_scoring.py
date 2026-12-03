"""
api/services/ai/engines/writing_scoring.py

Avaliação do Writing do exame final pelo LLM local, usada por
exam_score_module (services/exam/exam.py). Há uma função por formato de
exercício.

Os descritores são parafraseados dos critérios de Writing da Cambridge
English e interpretados ao nível CEFR do exame. O prompt de cada formato leva
os factos de que o modelo precisa para julgar a tarefa (textos de input,
notas, rubrica, género da opção escolhida, número de palavras pedido); o
modelo nunca os adivinha.

Critérios por nível (WRITING_CRITERIA_BY_LEVEL), 0-5 cada: B1-C2 têm Content,
Communicative Achievement, Organisation e Language (20 por exercício); A1/A2
não têm Communicative Achievement (15 por exercício).
"""
from __future__ import annotations

import logging
from typing import Any

from ....core.exceptions import ScoringUnavailable
from .ollama_client import extract_json, ollama_chat
from ..config.exam_reference import NO_EXTERNAL_EXAM_RULE

logger = logging.getLogger("anglobot.writing_scoring")

# Os critérios por que o Writing é avaliado em cada nível. Abaixo do B1 não se
# avalia a adequação comunicativa.
WRITING_CRITERIA_BY_LEVEL: dict[str, list[str]] = {
    "A1": ["content", "organisation", "language"],
    "A2": ["content", "organisation", "language"],
    "B1": ["content", "communicative_achievement", "organisation", "language"],
    "B2": ["content", "communicative_achievement", "organisation", "language"],
    "C1": ["content", "communicative_achievement", "organisation", "language"],
    "C2": ["content", "communicative_achievement", "organisation", "language"],
}


def _writing_criteria(level: str) -> list[str]:
    """Critérios do nível; um nível desconhecido usa os do C2."""
    return WRITING_CRITERIA_BY_LEVEL.get(level, WRITING_CRITERIA_BY_LEVEL["C2"])


def max_writing_score(level: str) -> int:
    """
    Pontuação máxima de um exercício de Writing do nível: 15 no A1/A2
    (3 critérios × 5) e 20 no B1-C2 (4 × 5). Usado por services/exam/exam.py
    para o total possível de cada exercício.
    """
    return len(_writing_criteria(level)) * 5

# Descritores de cada critério, parafraseados dos critérios de Writing da
# Cambridge English, com as bandas da escala 0-5.
WRITING_CRITERIA_DESCRIPTORS: dict[str, str] = {
    "content": (
        "How fully and appropriately the response covers all the points "
        "required by the task, without irrelevant or missing content. "
        "Band 5: all content points fully and relevantly covered, nothing "
        "important missing or off-task. Band 3-4: most content points "
        "covered, minor omissions or slightly irrelevant material. "
        "Band 1-2: only some content points covered, or significant parts "
        "irrelevant to the task. Band 0: content bears little or no "
        "relation to the task."
    ),
    "communicative_achievement": (
        "How effectively the writing communicates with the reader, using "
        "register, tone and conventions appropriate to the genre and "
        "target audience specified in the task. Band 5: register and "
        "conventions fully appropriate, communicates complex ideas "
        "effectively. Band 3-4: register generally appropriate, "
        "communicates clearly with only minor lapses. Band 1-2: register "
        "inconsistent or often inappropriate, communication is patchy. "
        "Band 0: fails to communicate with the reader."
    ),
    "organisation": (
        "How the text is structured and organised: logical development of "
        "ideas, paragraphing, and use of a variety of cohesive devices to "
        "link ideas within and between sentences and paragraphs. Band 5: "
        "text is well-organised, paragraphed logically, cohesive devices "
        "used naturally and effectively. Band 3-4: generally well "
        "organised, some effective use of cohesive devices. Band 1-2: "
        "limited organisation, cohesive devices basic or repetitive, "
        "paragraphing weak or absent. Band 0: no discernible organisation."
    ),
    "language": (
        "The range and accuracy of grammatical forms and vocabulary used, "
        "and how effectively they are deployed to convey precise meaning. "
        "Band 5: wide range of grammar and vocabulary used accurately and "
        "naturally, any errors are minor and don't impede communication. "
        "Band 3-4: reasonable range of grammar and vocabulary, generally "
        "accurate with occasional errors. Band 1-2: limited range, "
        "frequent errors that sometimes impede communication. Band 0: "
        "severely limited range, errors consistently impede communication."
    ),
}


def _criteria_json_schema(criteria: list[str]) -> str:
    """Linhas do objecto JSON pedido ao modelo, uma por critério."""
    lines = []
    for idx, c in enumerate(criteria):
        comma = "," if idx < len(criteria) - 1 else ""
        lines.append(
            f'  "{c}": {{"score": <integer 0-5>, "justification": "<one short sentence>"}}{comma}'
        )
    return "\n".join(lines)


def _criteria_descriptors_block(criteria: list[str]) -> str:
    """Descritores dos critérios dados, para o prompt."""
    return "\n\n".join(
        f"{c.upper().replace('_', ' ')}: {WRITING_CRITERIA_DESCRIPTORS[c]}"
        for c in criteria
    )


def _run_evaluation(prompt: str, criteria: list[str]) -> dict[str, dict[str, Any]]:
    """
    Envia o prompt ao modelo e lê a pontuação de cada critério.

    Cada pontuação é arredondada e limitada a 0-5; um critério em falta ou
    inválido na resposta do modelo fica com 0, que é a leitura possível de uma
    resposta que o modelo deu.

    Returns:
        {critério: {"score": 0-5, "justification": str}} com todos os
        critérios de `criteria`.

    Raises:
        ScoringUnavailable: a chamada falhou ou a resposta não se consegue
            ler. Zero não serve aqui: é uma nota, e a sessão fecharia com ela
            (core/exceptions.py: ScoringUnavailable).
    """
    try:
        response = ollama_chat(
            call="writing_scoring",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.2,
            top_p=0.9,
        )
        raw = response["message"]["content"]
        parsed = extract_json(raw)

        result: dict[str, dict[str, Any]] = {}
        for c in criteria:
            entry = parsed.get(c, {}) if isinstance(parsed, dict) else {}
            raw_score = entry.get("score", 0) if isinstance(entry, dict) else 0
            try:
                score = max(0, min(5, int(round(float(raw_score)))))
            except (TypeError, ValueError):
                score = 0
            justification = (
                str(entry.get("justification", "")).strip()
                if isinstance(entry, dict)
                else ""
            )
            result[c] = {"score": score, "justification": justification}
        return result
    except Exception as exc:
        logger.error("[Writing scoring] LLM evaluation failed: %s", exc)
        raise ScoringUnavailable("Writing scoring unavailable.") from exc


def total_score(evaluation: dict[str, dict[str, Any]], level: str = "C2") -> int:
    """
    Soma dos critérios do nível num exercício: 0 a 15 no A1/A2 e 0 a 20 no
    B1-C2. O nível é necessário porque os critérios mudam.
    """
    return sum(
        evaluation.get(c, {}).get("score", 0) for c in _writing_criteria(level)
    )


def evaluate_writing_essay(
    *, level: str, candidate_answer: str, input_texts: list[dict],
    word_count: str = "",
) -> dict[str, dict[str, Any]]:
    """
    Exercise 1: ensaio que resume 2 textos de input.

    O prompt leva os 2 textos, para o modelo julgar em Content se o
    candidato cobriu os pontos certos, e o número de palavras pedido
    (content["word_count"]). Como em todos os avaliadores deste módulo, o
    comprimento só é referido em Content quando a resposta é claramente
    curta, sem inventar quantas palavras faltam.
    """
    criteria = _writing_criteria(level)
    texts_block = "\n\n".join(
        f"INPUT TEXT {i + 1}"
        + (f' — "{t.get("title", "")}"' if t.get("title") else "")
        + f":\n{t.get('text', '')}"
        for i, t in enumerate(input_texts)
    )

    prompt = (
        f"You are an experienced Cambridge English examiner, marking a "
        f"Writing exam answer at {level} level of the CEFR.\n\n"
        f"TASK: the candidate read the two input texts below and had to "
        f"write a summary essay synthesising the key points from both, in "
        f"their own words.\n\n"
        f"{texts_block}\n\n"
        f"REQUIRED LENGTH: {word_count or 'not specified'}\n\n"
        f"CANDIDATE'S ANSWER:\n{candidate_answer or '(no answer submitted)'}\n\n"
        f"Assess the answer against these {len(criteria)} criteria, "
        f"interpreted at {level} level of the CEFR. Score each 0-5 "
        f"(integers only):\n\n"
        f"{_criteria_descriptors_block(criteria)}\n\n"
        f"Respond ONLY with valid JSON in this exact format, nothing else:\n"
        f"{{\n{_criteria_json_schema(criteria)}\n}}\n\n"
        f"Rules:\n"
        f"- Scores MUST be integers 0-5, never decimals.\n"
        f"- Justification: one short sentence per criterion, specific to "
        f"this answer.\n"
        f"- If the answer is noticeably shorter than the required length, "
        f"factor that into Content (an under-length answer usually can't "
        f"fully cover what's required) — but never invent an exact word "
        f"count or claim a precise number of words missing.\n"
        f"- If no answer was submitted, score everything 0.\n"
        f"- {NO_EXTERNAL_EXAM_RULE}\n"
        f"- Return ONLY the JSON object, no markdown, no explanation."
    )

    return _run_evaluation(prompt, criteria)


def evaluate_essay_notes_opinions(
    *,
    level: str,
    candidate_answer: str,
    rubric: str,
    notes_title: str,
    notes: list[str],
    opinions_title: str,
    opinions: list[str],
    task: str,
    word_count: str = "",
) -> dict[str, dict[str, Any]]:
    """
    Exercise 1 do C1 (essay_notes_opinions, lido por
    _parse_essay_notes_opinions em load_exam_exercises.py): não há textos a
    resumir. O candidato parte de uma RUBRIC (o contexto de uma discussão de
    turma), de NOTES (pontos a considerar) e de OPINIONS (frases ditas nessa
    discussão) e escreve um ensaio sobre 2 desses pontos.

    Tem função própria porque a tarefa é diferente da de
    evaluate_writing_essay; os critérios e o formato da resposta são os
    mesmos.
    """
    criteria = _writing_criteria(level)

    context_block = f"RUBRIC: {rubric}"
    if notes:
        context_block += f"\n\n{notes_title}\n" + "\n".join(f"- {n}" for n in notes)
    if opinions:
        context_block += f"\n\n{opinions_title}\n" + "\n".join(f'- "{o}"' for o in opinions)

    prompt = (
        f"You are an experienced Cambridge English examiner, marking a "
        f"Writing exam answer at {level} level of the CEFR.\n\n"
        f"TASK: the candidate's class had a discussion, and they were "
        f"given the context, notes, and quoted opinions below. They had "
        f"to write an essay discussing TWO of the points in their notes, "
        f"explaining which one they think matters most (or would be "
        f"more effective/has contributed more, depending on the exact "
        f"task wording below), giving reasons for their opinion, in "
        f"their own words.\n\n"
        f"{context_block}\n\n"
        f"EXACT TASK GIVEN TO THE CANDIDATE: {task}\n\n"
        f"REQUIRED LENGTH: {word_count or 'not specified'}\n\n"
        f"CANDIDATE'S ANSWER:\n{candidate_answer or '(no answer submitted)'}\n\n"
        f"Assess the answer against these {len(criteria)} criteria, "
        f"interpreted at {level} level of the CEFR. Score each 0-5 "
        f"(integers only):\n\n"
        f"{_criteria_descriptors_block(criteria)}\n\n"
        f"Respond ONLY with valid JSON in this exact format, nothing else:\n"
        f"{{\n{_criteria_json_schema(criteria)}\n}}\n\n"
        f"Rules:\n"
        f"- Scores MUST be integers 0-5, never decimals.\n"
        f"- Justification: one short sentence per criterion, specific to "
        f"this answer.\n"
        f"- If the answer is noticeably shorter than the required length, "
        f"factor that into Content (an under-length answer usually can't "
        f"fully cover what's required) — but never invent an exact word "
        f"count or claim a precise number of words missing.\n"
        f"- If no answer was submitted, score everything 0.\n"
        f"- {NO_EXTERNAL_EXAM_RULE}\n"
        f"- Return ONLY the JSON object, no markdown, no explanation."
    )

    return _run_evaluation(prompt, criteria)


def evaluate_essay_notes(
    *,
    level: str,
    candidate_answer: str,
    rubric: str,
    essay_title: str,
    notes_title: str,
    notes_intro: str,
    notes: list[str],
    task: str,
    word_count: str = "",
) -> dict[str, dict[str, Any]]:
    """
    Exercise 1 do B2 (essay_notes, lido por _parse_essay_notes em
    load_exam_exercises.py): não há textos a resumir nem OPINIONS. O
    candidato parte de uma RUBRIC (contexto da aula), de um ESSAY_TITLE (a
    pergunta a que responde com a sua opinião) e de NOTES com 3 pontos, o
    terceiro em branco para uma ideia sua, e tem de usar todos os pontos
    (no C1 escolhe 2).
    """
    criteria = _writing_criteria(level)

    context_block = f"RUBRIC: {rubric}\n\nTITLE: {essay_title}"
    if notes:
        intro = f" {notes_intro}" if notes_intro else ""
        context_block += f"\n\n{notes_title}{intro}\n" + "\n".join(f"- {n}" for n in notes)

    prompt = (
        f"You are an experienced Cambridge English examiner, marking a "
        f"Writing exam answer at {level} level of the CEFR.\n\n"
        f"TASK: the candidate's class had a discussion, and they were "
        f"given the context and notes below, ending with a quoted "
        f"statement or question (TITLE) asking for their opinion. They "
        f"had to write a discursive essay giving their own point of "
        f"view on that statement or question, using ALL the notes "
        f"provided (not just some of them) and giving reasons for "
        f"their opinion, in their own words. One of the notes is "
        f"always left blank for the candidate to supply their own "
        f"idea — a good answer should include a third point of this "
        f"kind, not just the two given.\n\n"
        f"{context_block}\n\n"
        f"EXACT TASK GIVEN TO THE CANDIDATE: {task}\n\n"
        f"REQUIRED LENGTH: {word_count or 'not specified'}\n\n"
        f"CANDIDATE'S ANSWER:\n{candidate_answer or '(no answer submitted)'}\n\n"
        f"Assess the answer against these {len(criteria)} criteria, "
        f"interpreted at {level} level of the CEFR. Score each 0-5 "
        f"(integers only):\n\n"
        f"{_criteria_descriptors_block(criteria)}\n\n"
        f"Respond ONLY with valid JSON in this exact format, nothing else:\n"
        f"{{\n{_criteria_json_schema(criteria)}\n}}\n\n"
        f"Rules:\n"
        f"- Scores MUST be integers 0-5, never decimals.\n"
        f"- Justification: one short sentence per criterion, specific to "
        f"this answer.\n"
        f"- If the answer is noticeably shorter than the required length, "
        f"factor that into Content (an under-length answer usually can't "
        f"fully cover what's required) — but never invent an exact word "
        f"count or claim a precise number of words missing.\n"
        f"- If no answer was submitted, score everything 0.\n"
        f"- {NO_EXTERNAL_EXAM_RULE}\n"
        f"- Return ONLY the JSON object, no markdown, no explanation."
    )

    return _run_evaluation(prompt, criteria)


def evaluate_writing_task_choice(
    *, level: str, candidate_answer: str, option: dict, word_count: str = "",
) -> dict[str, dict[str, Any]]:
    """
    Exercise 2: o candidato escolhe uma de várias opções (carta, review,
    relatório, artigo, ensaio), cada género com as suas convenções.

    O prompt leva o género e a rubrica da opção escolhida, para o modelo
    julgar Content e Communicative Achievement contra a tarefa certa, e o
    excerto citado (quote_title, quote_text) quando a tarefa responde a um
    artigo ou anúncio, e a obra a que a tarefa se refere (set_text). Numa
    opção de um grupo sobre obras (group_instructions), o prompt diz ao
    modelo que não conhece a obra e que avalia só a coerência e o
    cumprimento da rubrica, nunca a exactidão sobre a obra.
    """
    criteria = _writing_criteria(level)
    genre = option.get("type", "essay")
    rubric = option.get("rubric", "")
    set_text = option.get("set_text")
    group_instructions = option.get("group_instructions")
    # Excerto (artigo ou anúncio) a que o candidato responde, separado da
    # rubrica por _parse_writing_task_choice.
    quote_title = option.get("quote_title")
    quote_text = option.get("quote_text")

    task_block = f"TASK ({genre.upper()}): {rubric}"
    if quote_text:
        task_block += "\n\nThe candidate was shown this excerpt as part of the task"
        if quote_title:
            task_block += f' (titled "{quote_title}")'
        task_block += f":\n{quote_text}"
    if set_text:
        task_block += f"\nThe task refers to: {set_text}"

    work_warning = ""
    if group_instructions:
        work_warning = (
            "\n\nIMPORTANT: this task refers to a specific book, film, or "
            "other work by name. You do NOT know the actual content, plot, "
            "or characters of that work — do NOT judge the answer's "
            "factual accuracy about it, and do NOT penalise or reward it "
            "based on whether details about the work sound right to you. "
            "Only assess whether the response is internally coherent, "
            "plausible, and fulfils the rubric's requirements (register, "
            "structure, the content points the rubric actually asks for)."
        )

    prompt = (
        f"You are an experienced Cambridge English examiner, marking a "
        f"Writing exam answer at {level} level of the CEFR.\n\n"
        f"{task_block}{work_warning}\n\n"
        f"REQUIRED LENGTH: {word_count or 'not specified'}\n\n"
        f"CANDIDATE'S ANSWER (genre: {genre}):\n"
        f"{candidate_answer or '(no answer submitted)'}\n\n"
        f"Assess the answer against these {len(criteria)} criteria, "
        f"interpreted at {level} level of the CEFR — pay particular "
        f"attention to whether the register and conventions match a "
        f"{genre}. Score each 0-5 (integers only):\n\n"
        f"{_criteria_descriptors_block(criteria)}\n\n"
        f"Respond ONLY with valid JSON in this exact format, nothing else:\n"
        f"{{\n{_criteria_json_schema(criteria)}\n}}\n\n"
        f"Rules:\n"
        f"- Scores MUST be integers 0-5, never decimals.\n"
        f"- Justification: one short sentence per criterion, specific to "
        f"this answer.\n"
        f"- If the answer is noticeably shorter than the required length, "
        f"factor that into Content (an under-length answer usually can't "
        f"fully cover what's required) — but never invent an exact word "
        f"count or claim a precise number of words missing.\n"
        f"- If no answer was submitted, score everything 0.\n"
        f"- {NO_EXTERNAL_EXAM_RULE}\n"
        f"- Return ONLY the JSON object, no markdown, no explanation."
    )

    return _run_evaluation(prompt, criteria)


def evaluate_email_with_notes(
    *, level: str, candidate_answer: str, rubric: str,
    email_from: str, email_to: str, email_subject: str, email_text: str,
    word_count: str = "",
) -> dict[str, dict[str, Any]]:
    """
    Exercise 1 do B1 (email_with_notes, lido por _parse_email_with_notes em
    load_exam_exercises.py): o candidato lê um email com notas no próprio
    texto ("[[NOTE: ...]]") e escreve a resposta usando todas as notas.
    """
    criteria = _writing_criteria(level)

    email_block = f"RUBRIC: {rubric}\n\nEMAIL FROM: {email_from}"
    if email_to:
        email_block += f"\nEMAIL TO: {email_to}"
    email_block += f"\nSUBJECT: {email_subject}\n\n{email_text}"

    prompt = (
        f"You are an experienced Cambridge English examiner, marking a "
        f"Writing exam answer at {level} level of the CEFR (a reply "
        f"email that must use all the handwritten notes embedded "
        f"inline in the original email below, marked [[NOTE: ...]]).\n\n"
        f"ORIGINAL EMAIL:\n{email_block}\n\n"
        f"REQUIRED LENGTH: {word_count or 'not specified'}\n\n"
        f"CANDIDATE'S REPLY:\n{candidate_answer or '(no answer submitted)'}\n\n"
        f"Assess the answer against these {len(criteria)} criteria, "
        f"interpreted at {level} level of the CEFR. Score each 0-5 "
        f"(integers only):\n\n"
        f"{_criteria_descriptors_block(criteria)}\n\n"
        f"Respond ONLY with valid JSON in this exact format, nothing else:\n"
        f"{{\n{_criteria_json_schema(criteria)}\n}}\n\n"
        f"Rules:\n"
        f"- Content should reflect whether the reply addresses EVERY "
        f"one of the [[NOTE: ...]] points from the original email — "
        f"missing one or more notes is a clear Content weakness.\n"
        f"- Scores MUST be integers 0-5, never decimals.\n"
        f"- Justification: one short sentence per criterion, specific to "
        f"this answer.\n"
        f"- If the answer is noticeably shorter than the required length, "
        f"factor that into Content (an under-length answer usually can't "
        f"fully cover what's required) — but never invent an exact word "
        f"count or claim a precise number of words missing.\n"
        f"- If no answer was submitted, score everything 0.\n"
        f"- {NO_EXTERNAL_EXAM_RULE}\n"
        f"- Return ONLY the JSON object, no markdown, no explanation."
    )

    return _run_evaluation(prompt, criteria)


def evaluate_guided_email(
    *, level: str, candidate_answer: str, task: str, context: str,
    notes: list[str] | None, source: dict | None, word_count: str = "",
) -> dict[str, dict[str, Any]]:
    """
    Exercise 1 do A1/A2: email guiado, por notas (pontos a incluir) ou em
    resposta a um email recebido. Usa os critérios do nível (sem
    Communicative Achievement).
    """
    criteria = _writing_criteria(level)

    task_block = f"CONTEXT: {context}\nTASK: {task}"
    if notes:
        task_block += "\n\nThe candidate was asked to include these points:\n" + "\n".join(
            f"- {n}" for n in notes
        )
    if source:
        task_block += (
            f"\n\nThe candidate was replying to this email from "
            f"{source.get('from', 'a friend')}:\n{source.get('text', '')}"
        )

    prompt = (
        f"You are an experienced Cambridge English examiner, marking a "
        f"Writing exam answer at {level} level of the CEFR (a short "
        f"guided email/message task).\n\n"
        f"{task_block}\n\n"
        f"REQUIRED LENGTH: {word_count or 'not specified'}\n\n"
        f"CANDIDATE'S ANSWER:\n{candidate_answer or '(no answer submitted)'}\n\n"
        f"Assess the answer against these {len(criteria)} criteria, "
        f"interpreted at {level} level of the CEFR. Score each 0-5 "
        f"(integers only):\n\n"
        f"{_criteria_descriptors_block(criteria)}\n\n"
        f"Respond ONLY with valid JSON in this exact format, nothing else:\n"
        f"{{\n{_criteria_json_schema(criteria)}\n}}\n\n"
        f"Rules:\n"
        f"- Scores MUST be integers 0-5, never decimals.\n"
        f"- Justification: one short sentence per criterion, specific to "
        f"this answer.\n"
        f"- If the answer is noticeably shorter than the required length, "
        f"factor that into Content (an under-length answer usually can't "
        f"fully cover what's required) — but never invent an exact word "
        f"count or claim a precise number of words missing.\n"
        f"- If no answer was submitted, score everything 0.\n"
        f"- {NO_EXTERNAL_EXAM_RULE}\n"
        f"- Return ONLY the JSON object, no markdown, no explanation."
    )

    return _run_evaluation(prompt, criteria)


def evaluate_picture_story(
    *, level: str, candidate_answer: str, word_count: str = "",
) -> dict[str, dict[str, Any]]:
    """
    Exercise 2 do A1/A2: história curta a partir de 3 imagens. Usa os
    critérios do nível (sem Communicative Achievement). O modelo não recebe
    a descrição das imagens, por isso Content é julgada pela coerência da
    história, não pela correspondência com as imagens.
    """
    criteria = _writing_criteria(level)

    prompt = (
        f"You are an experienced Cambridge English examiner, marking a "
        f"Writing exam answer at {level} level of the CEFR (a short "
        f"story based on a sequence of three pictures).\n\n"
        f"REQUIRED LENGTH: {word_count or 'not specified'}\n\n"
        f"CANDIDATE'S ANSWER:\n{candidate_answer or '(no answer submitted)'}\n\n"
        f"You have not seen the pictures — judge CONTENT by whether the "
        f"answer reads as a coherent, plausible short story with a clear "
        f"beginning, middle and end, not by matching it against specific "
        f"images.\n\n"
        f"Assess the answer against these {len(criteria)} criteria, "
        f"interpreted at {level} level of the CEFR. Score each 0-5 "
        f"(integers only):\n\n"
        f"{_criteria_descriptors_block(criteria)}\n\n"
        f"Respond ONLY with valid JSON in this exact format, nothing else:\n"
        f"{{\n{_criteria_json_schema(criteria)}\n}}\n\n"
        f"Rules:\n"
        f"- Scores MUST be integers 0-5, never decimals.\n"
        f"- Justification: one short sentence per criterion, specific to "
        f"this answer.\n"
        f"- If the answer is noticeably shorter than the required length, "
        f"factor that into Content (an under-length answer usually can't "
        f"fully cover what's required) — but never invent an exact word "
        f"count or claim a precise number of words missing.\n"
        f"- If no answer was submitted, score everything 0.\n"
        f"- {NO_EXTERNAL_EXAM_RULE}\n"
        f"- Return ONLY the JSON object, no markdown, no explanation."
    )

    return _run_evaluation(prompt, criteria)
