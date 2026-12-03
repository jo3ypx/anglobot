"""
api/services/lesson/script/above_level.py

Expressões acima do nível da lição, para o bot congratular o aluno que as usa
.

Porque existe: um momento aberto pede uma estrutura (\"say why, with
*because*\") e o aluno responde com uma melhor — *even though*, *seeing as*,
*which is why*. Sem esta tabela isso conta como não ter respondido, e o aluno
recebe uma nova tentativa a mandá-lo usar *because*, que naquela frase seria
pior inglês. Com ela, recebe um elogio pelo que escreveu.

Como é seguro: a tabela é a única fonte, a comparação é determinística (palavra
inteira, como no `contains`) e **a fala cita a expressão que o aluno escreveu**.
O bot nunca pode inventar o quê; o único erro possível seria a etiqueta \"acima
do nível\", e por isso um marcador só dispara quando o nível dele está **acima**
do nível da lição.

O que **não** está na tabela, de propósito: *as*, *so* e *though* sozinhos. São
conectores legítimos, mas as mesmas três letras aparecem em *as a teacher*,
*the same as*, *I'm so happy* e *I thought so* — e congratular um aluno por uma
expressão que ele não usou é precisamente induzi-lo em erro. Ficam as formas
sem ambiguidade (*so that*, *even though*, *which is why*). Pela mesma razão
saiu *since*, que tanto é razão como tempo (*since 2010*), e
saíram *due to* e *apart from*: o primeiro é conector em *due to the rain* e
horário em *the train is due to leave*, o segundo é conector em *apart from
being cheap* e lugar em *we stood apart from the others*. Mais vale elogiar de
menos do que elogiar ao lado.

Um marcador que o próprio momento pede **não** dispara (`skip`): o
B1 Unit 1 tem *so that* na lista `any` de um momento, e dizer que o *so that*
dele é um passo à frente do que a lição pede seria afirmar o contrário do
guião. Quem manda é o momento.

A fala também não diz para que serve a expressão ("a step up from *because*"):
diria a função errada num *since* temporal ou num *which is why* usado noutro
sentido. Diz só que está acima do que a lição pede, que é o que se sabe com
certeza.
"""
from __future__ import annotations

import re
from collections.abc import Iterable

# Ordem crescente; o índice serve para comparar níveis.
LEVELS = ("A1", "A2", "B1", "B2", "C1", "C2")

# Marcador -> nível em que a expressão se ensina. Só dispara num step de nível
# abaixo deste.
MARKERS: dict[str, str] = {
    # B1
    "that's why": "B1",
    "the reason is": "B1",
    "which means": "B1",
    # B2
    "even though": "B2",
    "although": "B2",
    "in order to": "B2",
    "so that": "B2",
    "which is why": "B2",
    "as long as": "B2",
    "whereas": "B2",
    "i'd rather": "B2",
    # C1
    "despite": "C1",
    "in spite of": "C1",
    "given that": "C1",
    "seeing as": "C1",
    "owing to": "C1",
    "the reason being": "C1",
    "hence": "C1",
    "whereby": "C1",
    "no matter how": "C1",
    "not least because": "C1",
    # C2
    "insofar as": "C2",
    "inasmuch as": "C2",
    "albeit": "C2",
    "notwithstanding": "C2",
    "lest": "C2",
    "by virtue of": "C2",
}

# Como a expressão se escreve quando a fala a cita. A tabela está em minúsculas
# porque é assim que se compara; citar assim escreveria *i'd rather*, com o
# pronome inglês em minúscula — numa aplicação de inglês, o bot a dar o mau
# exemplo. Só entram aqui os marcadores cuja grafia correcta não é a da chave.
CITED: dict[str, str] = {
    "i'd rather": "I'd rather",
}


def _normalize(expression: str) -> str:
    """Minúsculas e apóstrofo tipográfico trocado por ', como no `contains`."""
    return str(expression or "").lower().replace(chr(0x2019), chr(39)).strip()


def _rank(level: str) -> int:
    """Posição do nível em LEVELS; -1 para um nível desconhecido ou vazio."""
    try:
        return LEVELS.index((level or "").upper())
    except ValueError:
        return -1


def find_above_level(text: str, level: str, skip: Iterable[str] = ()) -> str | None:
    """
    A primeira expressão de `text` que se ensina **acima** de `level`, ou None.

    A comparação é a mesma do `contains` (palavra inteira, minúsculas, apóstrofo
    tipográfico trocado por '), para que *as his* nunca conte como *as he* e
    *although* nunca conte dentro de outra palavra.

    `skip` são as expressões que o próprio momento pede (o `any` do check): uma
    delas nunca é "acima do nível", por mais alto que a tabela a ponha. Sem
    isto, o *so that* que o B1 Unit 1 tem na lista de alvos era elogiado como um
    passo à frente do que a lição pede — o contrário do que o guião diz.

    A expressão volta como está na chave da tabela (minúsculas); `praise_line`
    trata de a citar com a grafia certa.
    """
    lesson_rank = _rank(level)
    if lesson_rank < 0:
        return None
    wanted = {_normalize(item) for item in skip}
    lowered = f" {(text or '').lower().replace(chr(0x2019), chr(39))} "
    best: tuple[int, str] | None = None
    for marker, marker_level in MARKERS.items():
        rank = _rank(marker_level)
        if rank <= lesson_rank or marker in wanted:
            continue
        # O hífen conta como letra aqui, ao contrário do `contains`: um elogio
        # por "although" dentro de "although-ish" seria um elogio por uma
        # expressão que o aluno não usou. No `contains` a mesma restrição
        # mudaria a correcção de exercícios já verificados, por isso fica só
        # deste lado.
        if re.search(rf"(?<![a-z'-]){re.escape(marker)}(?![a-z-])", lowered):
            # O mais alto ganha: entre *although* e *seeing as* na mesma
            # resposta, o elogio é para o que está mais acima.
            if best is None or rank > best[0]:
                best = (rank, marker)
    return best[1] if best else None


def praise_line(marker: str) -> str:
    """A fala do elogio, com a expressão do aluno citada com a grafia certa (CITED)."""
    cited = CITED.get(_normalize(marker), marker)
    return (f"Nice one — *{cited}* is a step up from what this lesson asks for. "
            "That's really good English.")
