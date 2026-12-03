"""
api/services/ai/engines/speaking_scoring.py

Avaliação, pelo LLM, dos critérios do Speaking que se podem julgar só a
partir da transcrição. Cada critério vale 0-5 e é avaliado de forma
holística sobre todas as partes do exame juntas (o Writing é avaliado por
exercício), como no Speaking da Cambridge.

As partes dependem do nível (SPEAKING_PARTS_BY_LEVEL) e são as das fixtures de
cada um: duas no A1 e no A2, três do B1 para cima, com o B1 a ter tarefas
próprias que não são as do B2. O prompt e o descritor de GLOBAL ACHIEVEMENT
usam as partes do nível.

Os critérios também dependem do nível (TEXT_BASED_SPEAKING_CRITERIA_BY_LEVEL), e
são os do exame da Cambridge correspondente: C1 e C2 têm 5 (Grammatical Resource
e Lexical Resource separados, Discourse Management, Interactive Communication,
Global Achievement); B1 e B2 têm 4 (Grammar and Vocabulary num só critério, que
é o que o B1 Preliminary e o B2 First fazem, mais os outros três); A1 e A2 têm 3
(sem Discourse Management).

Pronunciation não faz parte desta avaliação: precisa do áudio e é avaliada em
services/ai/engines/pronunciation.py, sem o Ollama.
"""
from __future__ import annotations

import logging
from typing import Any

from ....core.exceptions import ScoringUnavailable
from .ollama_client import extract_json, ollama_chat
from ..config.exam_reference import NO_EXTERNAL_EXAM_RULE

logger = logging.getLogger("anglobot.speaking_scoring")

# Critérios avaliados a partir da transcrição, por nível (Pronunciation fica de
# fora: ver o docstring do módulo).
TEXT_BASED_SPEAKING_CRITERIA_BY_LEVEL: dict[str, list[str]] = {
    "A1": ["grammar_and_vocabulary", "interactive_communication", "global_achievement"],
    "A2": ["grammar_and_vocabulary", "interactive_communication", "global_achievement"],
    "B1": [
        "grammar_and_vocabulary", "discourse_management",
        "interactive_communication", "global_achievement",
    ],
    # O B2 tem os mesmos critérios do B1: no B2 First a gramática e o
    # vocabulário são um critério só, e a separação em Grammatical Resource e
    # Lexical Resource começa no C1 Advanced.
    "B2": [
        "grammar_and_vocabulary", "discourse_management",
        "interactive_communication", "global_achievement",
    ],
    "C1": [
        "grammatical_resource", "lexical_resource", "discourse_management",
        "interactive_communication", "global_achievement",
    ],
    "C2": [
        "grammatical_resource", "lexical_resource", "discourse_management",
        "interactive_communication", "global_achievement",
    ],
}


def _text_based_speaking_criteria(level: str) -> list[str]:
    """Critérios de texto do nível; um nível desconhecido usa os do C2."""
    return TEXT_BASED_SPEAKING_CRITERIA_BY_LEVEL.get(
        level, TEXT_BASED_SPEAKING_CRITERIA_BY_LEVEL["C2"],
    )


# Descritores de cada critério, parafraseados dos critérios do Speaking da
# Cambridge English, com as bandas da escala 0-5. O de global_achievement tem
# {n_parts} e {parts_list}, preenchidos com as partes do nível.
SPEAKING_CRITERIA_DESCRIPTORS: dict[str, str] = {
    "grammatical_resource": (
        "The accurate and effective use of grammatical forms, and how "
        "words are arranged in utterances. Band 5: a wide range of "
        "grammatical forms used appropriately and competently throughout, "
        "any errors don't impede communication. Band 3-4: a reasonable "
        "range of forms used with general accuracy, occasional errors. "
        "Band 1-2: limited range of forms, frequent errors that "
        "sometimes impede communication. Band 0: severely limited, "
        "errors consistently impede communication."
    ),
    "lexical_resource": (
        "The range and appropriateness of vocabulary used to meet the "
        "task requirements, including expressing precise meanings, "
        "attitudes and opinions. Band 5: wide, precise vocabulary used "
        "naturally, able to convey abstract ideas. Band 3-4: reasonable "
        "range of vocabulary, generally appropriate with occasional "
        "imprecision. Band 1-2: limited vocabulary, noticeably "
        "repetitive or imprecise. Band 0: severely limited vocabulary."
    ),
    # A1, A2, B1 e B2: gramática e vocabulário num único critério.
    "grammar_and_vocabulary": (
        "The accurate use of simple grammatical forms and a range of "
        "vocabulary appropriate to everyday topics and situations — "
        "grammar and vocabulary judged together as a single criterion at "
        "this level, not separately. Band 5: good control of simple "
        "grammatical forms, uses a range of appropriate vocabulary to "
        "talk about everyday situations. Band 3-4: sufficient control of "
        "simple grammatical forms and appropriate vocabulary for the "
        "task, with some errors or repetition that don't impede "
        "communication. Band 1-2: limited control, frequent errors or "
        "very basic/repetitive vocabulary that sometimes impedes "
        "communication. Band 0: severely limited, unable to convey basic "
        "meaning."
    ),
    "discourse_management": (
        "The ability to link utterances together into coherent, "
        "connected speech, relevant to the task and to what has been "
        "said before, at a level of complexity appropriate to the exam "
        "level, with contributions of an appropriate length. Band 5: "
        "coherent, well-developed contributions, logically organised, "
        "appropriate length throughout. Band 3-4: generally coherent, "
        "reasonably well organised, occasional lapses in relevance or "
        "length. Band 1-2: contributions are disjointed, repetitive, or "
        "too short/long for the task. Band 0: no coherent discourse."
    ),
    "interactive_communication": (
        "The ability to take an active part in the development of the "
        "discourse, showing sensitivity to turn-taking, initiating and "
        "responding appropriately, and maintaining or repairing "
        "interaction when needed. Band 5: interacts with ease, "
        "initiates and responds fully and appropriately throughout. "
        "Band 3-4: generally interacts well, occasional hesitation or "
        "over/under-reliance on the interlocutor. Band 1-2: limited "
        "interaction, mostly short responses, little initiation. Band "
        "0: fails to interact."
    ),
    "global_achievement": (
        "The candidate's overall effectiveness in dealing with the "
        "tasks across all {n_parts} parts of the speaking exam ({parts_list}) "
        "— a holistic judgement, not a simple average of the other "
        "criteria. Band 5: consistently effective throughout all "
        "parts. Band 3-4: generally effective, with minor unevenness "
        "across parts. Band 1-2: only partially effective, noticeable "
        "weaknesses in at least one part. Band 0: largely ineffective "
        "throughout."
    ),
}


# Partes do Speaking por nível, pela ordem do exame, e com o nome da tarefa
# que o candidato fez de facto.
#
# Os nomes entram no prompt da avaliação e no descritor de GLOBAL ACHIEVEMENT
# ({n_parts} e {parts_list}): o modelo julga a prova pela lista que esta tabela
# lhe dá. Cada linha corresponde aos exercise_type das fixtures do nível
# (management/commands/load_exam_exercises.py: DEFAULT_EXERCISE_TYPES e
# LEVEL_EXERCISE_TYPES), e tests/services/test_exam_speaking_parts.py prende as
# duas tabelas uma à outra.
#
# O A1 e o B1 descrevem duas pessoas a partir de fotografias separadas
# (picture_discussion_description); o A2 fala sobre uma imagem partilhada
# (picture_discussion); o B1 decide a partir de imagens
# (illustrated_collaborative_task), e não a partir de tópicos de texto.
SPEAKING_PARTS_BY_LEVEL: dict[str, list[str]] = {
    "A1": ["Interview", "Describing Two People"],
    "A2": ["Interview", "Picture Discussion"],
    "B1": ["Interview", "Describing Two People", "Collaborative Task with Pictures"],
    "B2": ["Interview", "Long Turn", "Collaborative Task"],
    "C1": ["Interview", "Long Turn", "Collaborative Task"],
    "C2": ["Interview", "Long Turn", "Collaborative Task"],
}


def _speaking_parts(level: str) -> list[str]:
    """Partes do Speaking do nível; um nível desconhecido usa as do C2."""
    return SPEAKING_PARTS_BY_LEVEL.get(level, SPEAKING_PARTS_BY_LEVEL["C2"])


def max_speaking_score(level: str) -> int:
    """
    Pontuação máxima do Speaking do nível: (critérios de texto +
    Pronunciation) × 5. 20 no A1/A2, 25 no B1/B2, 30 no C1/C2. Usado por
    services/exam/exam.py e services/progress_check/progress_check.py para o
    total possível do módulo.
    """
    return (len(_text_based_speaking_criteria(level)) + 1) * 5


def _criteria_json_schema(criteria: list[str]) -> str:
    """Linhas do objecto JSON pedido ao modelo, uma por critério."""
    lines = []
    for idx, c in enumerate(criteria):
        comma = "," if idx < len(criteria) - 1 else ""
        lines.append(
            f'  "{c}": {{"score": <integer 0-5>, "justification": "<one short sentence>"}}{comma}'
        )
    return "\n".join(lines)


def _criteria_descriptors_block(level: str) -> str:
    """Descritores dos critérios do nível para o prompt, com as partes do nível no de global_achievement."""
    parts = _speaking_parts(level)
    criteria = _text_based_speaking_criteria(level)
    lines = []
    for c in criteria:
        descriptor = SPEAKING_CRITERIA_DESCRIPTORS[c]
        if c == "global_achievement":
            descriptor = descriptor.format(
                n_parts=len(parts), parts_list=", ".join(parts),
            )
        lines.append(f"{c.upper().replace('_', ' ')}: {descriptor}")
    return "\n\n".join(lines)


def evaluate_speaking_holistic(
    *, level: str, full_transcript: str,
) -> dict[str, dict[str, Any]]:
    """
    Avalia os critérios de texto do nível (3 no A1/A2, 4 no B1, 5 no B2-C2)
    numa só chamada, sobre a transcrição de todas as partes do Speaking.

    Sem transcrição, devolve 0 em tudo sem chamar o modelo: o aluno não falou,
    e isso é uma nota e não uma avaria.

    Returns:
        {critério: {"score": 0-5, "justification": str}}.

    Raises:
        ScoringUnavailable: o modelo falhou ou devolveu resposta que não se
            consegue ler (core/exceptions.py: ScoringUnavailable).
    """
    criteria = _text_based_speaking_criteria(level)

    if not full_transcript.strip():
        return {
            c: {"score": 0, "justification": "No spoken answers were recorded."}
            for c in criteria
        }

    parts = _speaking_parts(level)
    parts_list = ", ".join(parts)
    n_parts = len(parts)

    prompt = (
        f"You are an experienced Cambridge English examiner, marking a "
        f"Speaking exam at {level} level of the CEFR. Below is the full "
        f"transcript of everything the candidate said across the "
        f"{n_parts} parts of the exam ({parts_list}).\n\n"
        f"TRANSCRIPT:\n{full_transcript}\n\n"
        f"Assess the candidate HOLISTICALLY — across all {n_parts} parts "
        f"together, not part by part — against these {len(criteria)} "
        f"criteria, interpreted at {level} level of the CEFR. Score each "
        f"0-5 (integers only):\n\n"
        f"{_criteria_descriptors_block(level)}\n\n"
        f"Respond ONLY with valid JSON in this exact format, nothing else:\n"
        f"{{\n{_criteria_json_schema(criteria)}\n}}\n\n"
        f"Rules:\n"
        f"- Scores MUST be integers 0-5, never decimals.\n"
        f"- Justification: one short sentence per criterion, specific to "
        f"this candidate's transcript.\n"
        f"- GLOBAL ACHIEVEMENT is a holistic judgement across all "
        f"{n_parts} parts, not a simple average of the others.\n"
        f"- This is a TRANSCRIPT — never comment on pronunciation, "
        f"accent, or audio quality, you cannot assess that from text.\n"
        f"- {NO_EXTERNAL_EXAM_RULE}\n"
        f"- Return ONLY the JSON object, no markdown, no explanation."
    )

    try:
        response = ollama_chat(
            call="speaking_scoring",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.2,
            top_p=0.9,
        )
        raw = response["message"]["content"]
        parsed = extract_json(raw)

        result: dict[str, dict[str, Any]] = {}
        for c in criteria:
            # O extract_json garante o objecto de topo; cada critério dentro
            # dele é que pode vir com outra forma.
            entry = parsed.get(c, {})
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
        logger.error("[Speaking scoring] LLM evaluation failed: %s", exc)
        raise ScoringUnavailable("Speaking scoring unavailable.") from exc


def build_full_transcript(answers: dict[str, str], *, level: str = "C2") -> str:
    """
    Junta as transcrições das respostas do candidato, agrupadas por parte do
    Speaking do nível, para a avaliação holística distinguir o que foi dito
    em cada parte.

    A chave de cada resposta começa pelo número da parte ("1-...", "2-...").
    Os rótulos das partes vêm de SPEAKING_PARTS_BY_LEVEL; respostas vazias ou
    de partes que o nível não tem ficam de fora.
    """
    part_names = _speaking_parts(level)
    parts: dict[str, list[str]] = {str(i + 1): [] for i in range(len(part_names))}
    for key in sorted(answers.keys()):
        prefix = key.split("-")[0]
        value = (answers.get(key) or "").strip()
        if prefix in parts and value:
            parts[prefix].append(value)

    labels = {
        str(i + 1): f"PART {i + 1} — {name}"
        for i, name in enumerate(part_names)
    }
    blocks = []
    for p in sorted(parts.keys(), key=int):
        if parts[p]:
            blocks.append(f"{labels[p]}:\n" + "\n".join(parts[p]))
    return "\n\n".join(blocks)


def total_score(evaluation: dict[str, dict[str, Any]], level: str = "C2") -> int:
    """
    Soma dos critérios de texto do nível: 0 a 15 no A1/A2, 0 a 20 no B1 e
    0 a 25 no B2-C2. O nível é necessário porque os critérios mudam.
    """
    return sum(
        evaluation.get(c, {}).get("score", 0)
        for c in _text_based_speaking_criteria(level)
    )
