"""
api/core/word_limit.py

Limite de palavras anunciado no enunciado de um exercício e contagem das
palavras de uma resposta, segundo as regras do Cambridge.

Aplica-se sobretudo à Key Word Transformation: uma resposta fora do intervalo
anunciado vale zero, mesmo que a transformação esteja correcta.

O intervalo não é fixo — é lido do enunciado do próprio exercício
(announced_word_limits), e cada nível traz o do exame da Cambridge que lhe
corresponde: "between two and five words" no B2, "between three and six words"
no C1 e "between three and eight words" no C2.

Regras de contagem:
- formas contraídas contam como duas palavras ("I'd" = I + would, "don't" =
  do + not);
- o `'s` conta sempre como parte da palavra a que está preso ("Stevie's prompt
  action" = 3, "it's" = 1). Como não há forma segura de distinguir pela grafia
  o genitivo do verbo, o `'s` nunca acrescenta uma palavra;
- palavras com hífen contam como uma ("near-complete" = 1);
- os dois apóstrofos (`'` e `\u2019`) são aceites, tal como no contador do
  frontend (countExamWords, lib/practiceBank.ts).

Usado por services/exam/exam.py, services/progress_check/progress_check.py e
services/practice/bank_grading.py; vive no core porque nenhum deles importa os
outros.
"""
from __future__ import annotations

import re

# Enunciados no formato "between three and eight words" / "between 3 and 6
# words"; os grupos capturam os dois limites, por extenso ou em algarismos.
_BETWEEN_RE = re.compile(r"between\s+(\w+)\s+and\s+(\w+)\s+words", re.I)

# Números por extenso aceites em _number(), de "one" a "ten".
_NUMBER_WORD = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
}

# Terminações contraídas que fazem a palavra valer duas: n't, 'm, 're, 've,
# 'll e 'd, com apóstrofo recto ou tipográfico. O `'s` não entra.
_CONTRACTION_RE = re.compile(r"(?:n['\u2019]t|['\u2019](?:m|re|ve|ll|d))$", re.I)


def _number(word: str) -> int | None:
    """Converte "three" ou "3" em 3; devolve None para qualquer outro texto."""
    word = word.strip().lower()
    if word.isdigit():
        return int(word)
    return _NUMBER_WORD.get(word)


def announced_word_limits(instructions: str | None) -> tuple[int, int] | None:
    """
    (mínimo, máximo) do enunciado, ou None se o enunciado não anunciar limite.

    O enunciado vem com marcas de negrito do Markdown (**...**), que não
    atrapalham a expressão regular.
    """
    if not instructions:
        return None
    match = _BETWEEN_RE.search(instructions)
    if not match:
        return None
    # low, high: os dois números do enunciado; None se algum não for
    # reconhecido, caso em que não há limite utilizável.
    low, high = _number(match.group(1)), _number(match.group(2))
    if low is None or high is None or low > high:
        return None
    return low, high


def answer_word_count(answer: str | None) -> int:
    """Número de palavras da resposta, com as contraídas a contar por duas."""
    if not answer:
        return 0
    # total: soma das palavras, com as contraídas a valer duas.
    total = 0
    for token in str(answer).split():
        # word: o token sem aspas nem pontuação à volta; tokens que fiquem
        # vazios (pontuação isolada) não contam.
        word = token.strip("\"'“”‘’.,;:!?()[]…")
        if not word:
            continue
        total += 2 if _CONTRACTION_RE.search(token.rstrip("\"“”.,;:!?()[]…")) else 1
    return total


def breaks_limits(limits: tuple[int, int] | list[int] | None, answer: str | None) -> bool:
    """
    True quando a resposta fica fora de um intervalo já conhecido.

    O exame e o Progress Check obtêm o intervalo do enunciado com
    announced_word_limits(); o banco do Practice guarda-o no conteúdo do
    exercício, no campo `word_limits`.
    """
    if not limits or not answer or not str(answer).strip():
        return False
    # low, high: limites mínimo e máximo já conhecidos.
    low, high = limits[0], limits[1]
    return not (low <= answer_word_count(answer) <= high)


def breaks_word_limit(instructions: str | None, answer: str | None) -> bool:
    """
    True quando o enunciado anuncia um intervalo e a resposta fica fora dele.

    Sem limite anunciado, ou com a resposta vazia, devolve False — a decisão
    fica apenas para a chave de correcção.
    """
    return breaks_limits(announced_word_limits(instructions), answer)
