"""
api/services/ai/engines/open_answer_judgement.py

Juízo de uma resposta aberta de uma lição: respondeu à pergunta, deu a razão
quando ela era pedida, e há um erro de forma que valha a pena corrigir.

Porquê assim, e não a pedir ao modelo que fale com o aluno: o modelo local é um
Llama 3.1 de 8B. Já houve uma tentativa de o deixar reagir livremente às
respostas abertas e saiu sem sentido ("You're from a different place!"), o que
levou a que as falas passassem todas a ser fixas (open_checks.py). O
determinismo resolveu o disparate e trouxe outro problema: o bot deixou de
corrigir seja o que for.

A saída é a mesma do resto do projecto — o modelo decide, o código escreve:
  - cada decisão tem poucas saídas (sim/em parte/não, um tipo de erro de uma
    lista fechada), que é o que um 8B acerta com frequência alta;
  - o texto que o aluno lê é composto pelo browser a partir da i18n
    (components/chat/lesson/OpenAnswerNote.tsx), nunca escrito pelo modelo;
  - a única coisa que o modelo escreve e o aluno vê é a frase dele reescrita, e
    essa passa por VALIDATION abaixo antes de sair.

O modo de falha que interessa travar é o falso positivo: o bot a corrigir quem
escreveu bem. Contra isso há três travões — a pergunta invertida, a validação
da reescrita e o `above_level` do chamador.
"""
from __future__ import annotations

import logging
from typing import Any

from .ollama_client import extract_json, ollama_chat

logger = logging.getLogger(__name__)

# Tipos de erro que o modelo pode nomear. Fechada de propósito e curta: cada
# entrada tem de ter uma explicação escrita nas cinco línguas do lado do
# browser, e um 8B escolhe pior à medida que a lista cresce.
ERROR_TYPES = (
    "word_order",
    "verb_tense",
    "verb_form",
    "agreement",
    "article",
    "preposition",
    "plural",
    "word_choice",
    "spelling",
)

# Respostas possíveis à pergunta "respondeu ao que foi perguntado?".
ANSWERED_VALUES = ("yes", "partly", "no")

# Quantas palavras da resposta do aluno a reescrita tem de manter, em fracção.
# Uma reescrita que deite fora mais de um terço das palavras já não é uma
# correcção da frase dele: é outra frase.
MIN_WORD_OVERLAP = 0.65

# Palavras que a reescrita pode acrescentar sem serem do aluno. Uma correcção
# de forma mexe em pouco; acrescentar conteúdo é inventar.
MAX_NEW_WORDS = 3


def _words(text: str) -> list[str]:
    """Palavras do texto em minúsculas, sem pontuação."""
    return [word.strip(".,!?;:\"'()").lower() for word in (text or "").split() if word.strip(".,!?;:\"'()")]


def _rewrite_is_trustworthy(answer: str, fixed: str) -> bool:
    """
    A reescrita é uma correcção da frase do aluno, e não uma frase nova.

    Três condições: sobra alguma coisa, mantém a maior parte das palavras dele,
    e não traz mais do que MAX_NEW_WORDS palavras que ele não escreveu. Uma
    reescrita igual à original também não passa — não há nada para mostrar.
    """
    original, rewritten = _words(answer), _words(fixed)
    if not original or not rewritten or original == rewritten:
        return False
    kept = sum(1 for word in original if word in rewritten)
    if kept / len(original) < MIN_WORD_OVERLAP:
        return False
    new_words = [word for word in rewritten if word not in original]
    return len(new_words) <= MAX_NEW_WORDS


def _ask(prompt: str) -> dict[str, Any] | None:
    """Uma pergunta ao modelo, com a resposta já lida como JSON; None em qualquer falha."""
    try:
        response = ollama_chat(
            call="open_answer_judgement",
            messages=[{"role": "user", "content": prompt}],
            # A zero: são decisões de poucas saídas, e a variação entre
            # sessões só tornaria o resultado impossível de testar.
            temperature=0.0,
            top_p=1.0,
        )
        return extract_json(response["message"]["content"])
    except Exception as exc:
        logger.error("[Open answer] LLM judgement failed: %s", exc)
        return None


def _confirms_the_error(answer: str) -> bool:
    """
    Segunda opinião sobre a frase do aluno, com a pergunta ao contrário: em vez
    de "onde está o erro?", que convida o modelo a encontrar um, pergunta-se se
    a frase está correcta. Só se ele disser que não é que a correcção sai.

    Sem resposta de confiança, devolve False: na dúvida não se corrige.
    """
    parsed = _ask(
        "Here is one sentence written by a learner of English.\n\n"
        f"Sentence: {answer.strip()}\n\n"
        "Is this sentence acceptable English? Informal wording, a short answer "
        "and a personal opinion are all acceptable. Say it is not acceptable "
        "only for a clear grammar or spelling mistake, never for style.\n\n"
        'Respond ONLY with valid JSON, nothing else:\n{"acceptable": true}'
    )
    return bool(parsed) and parsed.get("acceptable") is False


def judge_open_answer(
    *, question: str, answer: str, wants_reason: bool = False,
) -> dict[str, Any]:
    """
    Julga uma resposta aberta.

    Args:
        question:     a pergunta do bot, tal como o aluno a leu.
        answer:       o que o aluno escreveu.
        wants_reason: a pergunta pedia também a razão ("...and why?").

    Returns:
        {"answered": "yes"|"partly"|"no"|None,
         "gave_reason": bool|None,
         "error_type": <de ERROR_TYPES>|None,
         "fixed": str|None}

        Um campo a None é "não se sabe", e o browser não escreve nada sobre
        ele. `error_type` e `fixed` andam sempre juntos: ou vêm os dois, ou
        nenhum. Nunca levanta excepção.
    """
    unknown: dict[str, Any] = {"answered": None, "gave_reason": None, "error_type": None, "fixed": None}
    if not answer.strip() or not question.strip():
        return unknown

    parsed = _ask(
        "You are an English teacher looking at one answer a learner wrote to "
        "one question. Judge it; do not write a message to the learner.\n\n"
        f"Question: {question.strip()}\n"
        f"Learner's answer: {answer.strip()}\n\n"
        "Decide three things:\n"
        '1. answered — did the answer address the question? "yes", "partly" '
        'or "no". A short answer still counts as "yes" if it addresses the '
        "question. Judge the content, never the length or the style.\n"
        "2. gives_reason — does the answer say WHY? true or false.\n"
        "3. error — if there is a clear grammar or spelling mistake, name its "
        f"type, exactly one of: {', '.join(ERROR_TYPES)}. Then write the "
        "learner's own sentence again with that one mistake fixed, changing "
        "nothing else: same words, same meaning, same length. If the sentence "
        "is acceptable English, or the only thing you would change is style, "
        'use null for both fields.\n\n'
        "Respond ONLY with valid JSON in this exact format, nothing else:\n"
        '{"answered": "yes", "gives_reason": true, "error_type": null, "fixed": null}'
    )
    if not parsed:
        return unknown

    answered = str(parsed.get("answered", "")).strip().lower()
    result: dict[str, Any] = {
        "answered": answered if answered in ANSWERED_VALUES else None,
        # Só se pergunta pela razão onde o momento a pede: fora disso a
        # resposta do modelo não tem onde ser usada e seria ruído.
        "gave_reason": bool(parsed.get("gives_reason")) if wants_reason else None,
        "error_type": None,
        "fixed": None,
    }

    error_type = str(parsed.get("error_type") or "").strip().lower()
    fixed = str(parsed.get("fixed") or "").strip()
    if error_type not in ERROR_TYPES or not fixed:
        return result
    if not _rewrite_is_trustworthy(answer, fixed):
        logger.info("[Open answer] rewrite dropped, too far from the learner's own words")
        return result
    if not _confirms_the_error(answer):
        logger.info("[Open answer] error dropped, second opinion found the sentence acceptable")
        return result

    result["error_type"] = error_type
    result["fixed"] = fixed
    return result
