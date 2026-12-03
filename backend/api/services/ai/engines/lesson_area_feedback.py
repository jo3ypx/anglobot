"""
api/services/ai/engines/lesson_area_feedback.py

Juízo do fim de um exercício do Practice: que áreas de gramática ou de
vocabulário o aluno dominou nos itens e quais tem a trabalhar.

O nome do módulo é o da sua origem; o único consumidor é o
practice/area_feedback.py. O fim de um step de lição não passa por aqui: tira
as áreas dos títulos dos cartões do próprio step, sem modelo
(lesson/script/engine.py, _areas_by_card).

Porque não devolve texto: o modelo local é um Llama 3.1 de 8B. Escolher de uma
lista fechada é uma tarefa que acerta com frequência alta; escrever duas a
quatro frases de português europeu não é — deriva para o português do Brasil e
diz generalidades. Este motor devolve **nomes de áreas**, e o browser compõe as
frases a partir da i18n (components/chat/lesson/StepReport.tsx). O
pattern_feedback.py, que escreve texto, continua a servir o exame e o Progress
Check, onde o feedback é em inglês.

O nome de cada área vem de config/cefr_topics.py, e o que o modelo devolver
fora dessas listas é deitado fora — a lista fechada é a garantia de que ele não
inventa uma categoria gramatical.

Regras que o código impõe depois de o modelo responder, e não só lhe pede:
  - nomes fora das listas do nível saem;
  - uma área nas duas listas sai das duas, porque a contradição diz que o
    juízo não é de confiar;
  - no máximo MAX_AREAS de cada lado, para o modal não virar inventário.
"""
from __future__ import annotations

import logging
from typing import Any

from ..config.cefr_topics import grammar_topics_for, vocabulary_topics_for
from .ollama_client import extract_json, ollama_chat
from .pattern_feedback import _items_block

logger = logging.getLogger(__name__)

# Áreas mostradas de cada lado do modal, no máximo.
MAX_AREAS = 2

# Itens seguidos com o mesmo padrão para o modelo poder nomear a área. Um erro
# isolado não é padrão: o prompt di-lo e o modal fica sem o lado de "a
# trabalhar" quando não há nada de firme a dizer.
MIN_ITEMS_FOR_A_PATTERN = 2


def _clean(names: Any, allowed: dict[str, str]) -> list[str]:
    """
    Os nomes que o modelo devolveu, reduzidos aos que existem nas listas do
    nível, sem repetições e pela ordem em que vieram.
    """
    if not isinstance(names, list):
        return []
    kept: list[str] = []
    for name in names:
        key = str(name).strip().lower()
        if key in allowed and allowed[key] not in kept:
            kept.append(allowed[key])
    return kept


def evaluate_lesson_area_feedback(*, level: str, item_contexts: list[dict[str, Any]]) -> dict[str, list[str]]:
    """
    Gera o juízo por área de um step de lição.

    Args:
        level:         nível do aluno ("A1" … "C2"), para escolher as listas.
        item_contexts: itens corrigidos, no formato de _items_block
                       (enunciado, resposta certa, resposta do aluno). Nunca
                       sai numa resposta HTTP: só entra no prompt.

    Returns:
        {"strong": [nome, …], "to_work_on": [nome, …]}, cada lista com 0 a
        MAX_AREAS nomes tirados de config/cefr_topics.py. Sem itens, sem listas
        para o nível ou em qualquer falha do modelo, as duas vêm vazias; nunca
        levanta excepção, para não travar a conclusão do step.
    """
    empty: dict[str, list[str]] = {"strong": [], "to_work_on": []}
    if not item_contexts:
        return empty

    topics = [*grammar_topics_for(level), *vocabulary_topics_for(level)]
    if not topics:
        return empty
    # Minúsculas → o nome como está na lista, para devolver a grafia oficial
    # seja qual for a que o modelo escreveu.
    allowed = {topic.lower(): topic for topic in topics}

    prompt = (
        f"You are an experienced English teacher looking at the exercises a "
        f"{level}-level student has just finished in a lesson.\n\n"
        f"Below is each item — the question, the correct answer, and (for "
        f"incorrect items) what the student answered instead. This is for "
        f"YOUR analysis only.\n\n"
        f"{_items_block(item_contexts)}\n\n"
        f"These are the only area names you may use:\n"
        + "\n".join(f"- {topic}" for topic in topics)
        + "\n\n"
        f"Your job: decide which of those areas the student clearly handled "
        f"well, and which ones the student should work on.\n\n"
        f"CRITICAL RULES:\n"
        f"- Copy the area names EXACTLY as written above. Never invent a "
        f"name, never reword one, never translate one.\n"
        f"- Only list an area when the SAME pattern appears in "
        f"{MIN_ITEMS_FOR_A_PATTERN} or more items. One mistake is not a "
        f"pattern.\n"
        f"- Never put the same area in both lists.\n"
        f"- At most {MAX_AREAS} names in each list. An empty list is a valid "
        f"and useful answer: leave a list empty rather than filling it with a "
        f"weak guess.\n\n"
        f"Respond ONLY with valid JSON in this exact format, nothing else:\n"
        f'{{"strong": ["<area>"], "to_work_on": ["<area>"]}}'
    )

    try:
        response = ollama_chat(
            call="lesson_area_feedback",
            messages=[{"role": "user", "content": prompt}],
            # A zero: é uma escolha de uma lista fechada, e a variação entre
            # sessões só tornaria o resultado impossível de testar.
            temperature=0.0,
            top_p=1.0,
        )
        # extract_json levanta ValueError quando a resposta não é um objecto
        # JSON, e cai aqui como o JSON partido.
        parsed = extract_json(response["message"]["content"])
    except Exception as exc:
        logger.error("[Lesson area feedback] LLM evaluation failed: %s", exc)
        return empty

    strong = _clean(parsed.get("strong"), allowed)[:MAX_AREAS]
    to_work_on = _clean(parsed.get("to_work_on"), allowed)[:MAX_AREAS]
    # A mesma área dos dois lados é uma contradição: o modelo não decidiu, e
    # mostrar as duas seria dizer ao aluno que domina o que tem a trabalhar.
    both = set(strong) & set(to_work_on)
    if both:
        logger.warning("[Lesson area feedback] areas on both sides, dropped: %s", sorted(both))
        strong = [name for name in strong if name not in both]
        to_work_on = [name for name in to_work_on if name not in both]
    return {"strong": strong, "to_work_on": to_work_on}
