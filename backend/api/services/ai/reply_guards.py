"""
api/services/ai/reply_guards.py

O que o modelo não pode dizer ao aluno: o exercício.

O exercício aparece no bloco dele, no ecrã. Quando o modelo o escrevia outra
vez na mensagem — as frases numeradas, as lacunas em linhas de "______", o
título entre aspas —, o aluno via a mesma coisa duas vezes e, pior, via-a mal
formatada. As regras do prompt ajudam mas não chegam: um modelo de 8B copia na
mesma de vez em quando.

Este módulo é a rede: compara a fala do modelo com o conteúdo do exercício e
deita fora as frases que o copiam. Sem nada para dizer, quem chama usa a frase
fixa da fase.

Uso:
    from ..ai.reply_guards import strip_copied_sentences, exercise_sources

    reply = strip_copied_sentences(reply, exercise_sources(content))
"""
from __future__ import annotations

import re

# Palavras seguidas iguais que chegam para considerar a frase copiada. Quatro
# apanha "I want to visit the beautiful mountains of" sem apanhar frases
# normais do professor ("let's look at the first one").
SHINGLE_WORDS = 4

# Uma palavra, para comparar falas palavra a palavra.
_WORD = re.compile(r"[\w']+", re.UNICODE)
# O corte entre frases: a pontuação final seguida de espaço.
_SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+")

# Campos do conteúdo do exercício que o modelo não pode repetir. As instruções
# ficam de fora de propósito: o bot manda o aluno lê-las e é natural que as
# resuma.
_TEXT_FIELDS = ("topic", "title", "text", "situation", "task", "passage", "transcript")
_QUESTION_FIELDS = ("stem", "text", "prompt", "sentence")


def _words(text: str) -> list[str]:
    """Palavras do texto em minúsculas, sem pontuação."""
    return [word.lower() for word in _WORD.findall(text or "")]


def _shingles(text: str, size: int = SHINGLE_WORDS) -> set[tuple[str, ...]]:
    """Grupos de `size` palavras seguidas de um texto."""
    words = _words(text)
    if len(words) < size:
        # Textos curtos (uma opção, uma palavra da caixa) contam por inteiro.
        return {tuple(words)} if words else set()
    return {tuple(words[index : index + size]) for index in range(len(words) - size + 1)}


def exercise_sources(content: dict | None) -> list[str]:
    """
    Os textos do exercício que o modelo não pode repetir: enunciados das
    perguntas, opções, palavras da caixa, exemplo, texto de leitura, tema.
    """
    if not isinstance(content, dict):
        return []
    sources: list[str] = []

    for field in _TEXT_FIELDS:
        value = content.get(field)
        if isinstance(value, str) and value.strip():
            sources.append(value)

    box = content.get("box") or content.get("words")
    if isinstance(box, list):
        sources += [str(item) for item in box if str(item).strip()]

    items: list = []
    for field in ("questions", "items", "sentences", "lines"):
        value = content.get(field)
        if isinstance(value, list):
            items += value
    example = content.get("example")
    if isinstance(example, dict):
        items.append(example)

    for item in items:
        if isinstance(item, str):
            sources.append(item)
            continue
        if not isinstance(item, dict):
            continue
        for field in _QUESTION_FIELDS:
            value = item.get(field)
            if isinstance(value, str) and value.strip():
                sources.append(value)
        options = item.get("options")
        if isinstance(options, dict):
            sources += [str(value) for value in options.values() if str(value).strip()]
        elif isinstance(options, list):
            sources += [str(value) for value in options if str(value).strip()]

    return [source for source in sources if source.strip()]


def strip_copied_sentences(reply: str, sources: list[str]) -> str:
    """
    A fala sem as frases que copiam o exercício.

    Uma frase sai quando tem quatro palavras seguidas iguais a alguma coisa do
    exercício. Sem fontes, devolve a fala como está.
    """
    text = (reply or "").strip()
    if not text or not sources:
        return text

    forbidden: set[tuple[str, ...]] = set()
    for source in sources:
        forbidden |= _shingles(source)
    if not forbidden:
        return text

    kept = [
        sentence
        for sentence in _SENTENCE_SPLIT.split(text)
        if sentence.strip() and not (_shingles(sentence) & forbidden)
    ]
    return " ".join(kept).strip()
