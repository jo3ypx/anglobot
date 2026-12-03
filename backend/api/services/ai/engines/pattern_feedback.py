"""
api/services/ai/engines/pattern_feedback.py

Feedback qualitativo por padrão para os módulos pontuados item a item
(Listening, Reading, Use of English) do exame e do Progress Check. Writing e
Speaking têm avaliação por critérios em writing_scoring.py e
speaking_scoring.py.

O feedback diz o que correu bem e o que pode melhorar, nomeando a área
gramatical ou de vocabulário, sem nunca dizer que pergunta estava certa ou
errada.

Funcionamento:
  1. O modelo recebe, para cada item, o enunciado, a resposta certa e a
     resposta do aluno (_build_module_answer_context em services/exam/exam.py
     e _build_progress_check_answer_context em
     services/progress_check/progress_check.py). Esta informação nunca vai
     para o frontend.
  2. Para nomear a área, escolhe de uma lista fechada por nível
     (config/cefr_topics.py), para não inventar uma categoria gramatical.
  3. Só nomeia uma área específica quando o padrão se repete em 2 ou mais
     itens; um erro isolado fica descrito de forma geral.
  3b. O modelo devolve à parte, em "areas_used", os nomes que usou. O código
     confere-os contra as listas e regista um aviso no log por cada nome de
     fora. Não corta o texto: um nome inventado está dentro de uma frase, e
     tirá-lo de lá seria reescrever a frase — o que este motor não pode fazer
     sem voltar a perguntar ao modelo. O campo não vai no resultado, para o
     que fica gravado na sessão não mudar de forma.
  4. Nunca refere o número de uma pergunta nem cita o enunciado ou a
     resposta; descreve só o padrão.

A qualidade da escolha da área depende do modelo e deve ser confirmada com
sessões reais.
"""
from __future__ import annotations

import logging
from typing import Any

from ..config.cefr_topics import grammar_topics_for, vocabulary_topics_for
from .ollama_client import extract_json, ollama_chat

logger = logging.getLogger(__name__)


# O nome por que cada módulo do exame é apresentado no feedback.
MODULE_LABELS = {
    "listening": "Listening",
    "reading": "Reading",
    "use_of_english": "Use of English",
    "reading_use_of_english": "Reading & Use of English",
}


def _items_block(item_contexts: list[dict[str, Any]]) -> str:
    """
    Formata os itens para o prompt: estado (certo ou errado), tipo de
    exercício, contexto (até 300 caracteres), pergunta, resposta certa e,
    quando está errado, a resposta do aluno. O tipo de exercício dá ao modelo
    uma pista sobre o que o item avalia.
    """
    lines = []
    for i, item in enumerate(item_contexts, start=1):
        status = "CORRECT" if item.get("is_correct") else "INCORRECT"
        lines.append(f"Item {i} [{status}] (type: {item.get('exercise_type', '')})")
        if item.get("passage"):
            lines.append(f"  Passage/context: {item['passage'][:300]}")
        if item.get("stem"):
            lines.append(f"  Question: {item['stem']}")
        lines.append(f"  Correct answer: {item.get('correct_answer', '(unknown)')}")
        if not item.get("is_correct"):
            lines.append(f"  Student's answer: {item.get('user_answer', '(blank)')}")
        lines.append("")
    return "\n".join(lines)


def _log_areas_off_the_lists(used, allowed: list[str], level: str, module: str) -> None:
    """
    Regista as áreas que o modelo nomeou e que não estão nas listas do nível.

    Só regista. O texto fica como está: um nome inventado vive dentro de uma
    frase, e cortá-lo de lá seria reescrever a frase. O aviso serve para se
    saber com que frequência acontece antes de se decidir o que fazer.
    """
    if not isinstance(used, list):
        return
    known = {name.lower() for name in allowed}
    off = sorted({str(name).strip() for name in used if str(name).strip().lower() not in known})
    if off:
        logger.warning("[Pattern feedback] %s %s: areas outside the lists: %s", level, module, off)


def evaluate_module_pattern_feedback(
    *, level: str, module: str, item_contexts: list[dict[str, Any]],
) -> dict[str, str]:
    """
    Gera feedback por padrão para um módulo pontuado item a item.

    Returns:
        {"strengths": str, "areas_to_improve": str}. Sem itens ou em
        qualquer falha do modelo, os dois textos vêm vazios; nunca lança
        excepção, para não bloquear a conclusão do exame.
    """
    fallback = {
        "strengths": "",
        "areas_to_improve": "",
    }

    if not item_contexts:
        return fallback

    grammar_topics = grammar_topics_for(level)
    vocabulary_topics = vocabulary_topics_for(level)
    module_label = MODULE_LABELS.get(module, module)

    topics_block = ""
    if grammar_topics:
        topics_block += "Grammar areas typical of this level:\n" + "\n".join(
            f"- {t}" for t in grammar_topics
        ) + "\n\n"
    if vocabulary_topics:
        topics_block += "Vocabulary domains typical of this level:\n" + "\n".join(
            f"- {t}" for t in vocabulary_topics
        ) + "\n\n"

    prompt = (
        f"You are an experienced English teacher writing brief, encouraging "
        f"feedback for a student who just completed the {module_label} "
        f"section of a {level}-level test.\n\n"
        f"Below is the real content of each item — the question, the "
        f"correct answer, and (for incorrect items) what the student "
        f"answered instead. This is for YOUR analysis only.\n\n"
        f"{_items_block(item_contexts)}\n\n"
        f"{topics_block}"
        f"Your job: identify PATTERNS across these items, and write two "
        f"short pieces of feedback:\n"
        f"1. strengths — what the student handled well (grammar areas, "
        f"vocabulary domains, or skills, drawing on consistently correct "
        f"items).\n"
        f"2. areas_to_improve — what the student could work on (drawing "
        f"on consistently incorrect items).\n\n"
        f"CRITICAL RULES:\n"
        f"- NEVER mention an item number, never quote the question text, "
        f"never state what the correct answer was or what the student "
        f"answered. The student must never be able to work out which "
        f"specific question you are talking about.\n"
        f"- Only name a specific grammar area or vocabulary domain when "
        f"the SAME pattern appears in 2 or more items. A single mistake "
        f"is not a pattern — describe it in more general terms instead "
        f"(e.g. 'a little inconsistency with verb forms' rather than "
        f"naming an exact tense) or simply omit it.\n"
        f"- Every area you name MUST be copied from the lists above, word "
        f"for word. Never invent a name and never reword one. If none of "
        f"them fits what you see, do not name an area at all: describe what "
        f"you saw in general terms instead.\n"
        f"- Write directly to the student ('you'), warm and specific, 2-4 "
        f"sentences per field. If there is truly nothing notable for one "
        f"field, write a short generic sentence instead of leaving it "
        f"empty.\n\n"
        f"Respond ONLY with valid JSON in this exact format, nothing else. "
        f'"areas_used" lists every area name you named in either field, '
        f"copied from the lists above; use an empty list if you named "
        f"none:\n"
        f'{{"strengths": "<2-4 sentences>", "areas_to_improve": "<2-4 sentences>", '
        f'"areas_used": ["<area>"]}}'
    )

    try:
        response = ollama_chat(
            call="pattern_feedback",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
            top_p=0.9,
        )
        raw = response["message"]["content"]
        parsed = extract_json(raw)
        _log_areas_off_the_lists(parsed.get("areas_used"), grammar_topics + vocabulary_topics, level, module)
        return {
            "strengths": str(parsed.get("strengths", "")).strip(),
            "areas_to_improve": str(parsed.get("areas_to_improve", "")).strip(),
        }
    except Exception as exc:
        logger.error("[Pattern feedback] LLM evaluation failed: %s", exc)
        return fallback
