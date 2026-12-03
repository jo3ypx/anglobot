"""
api/services/moderation/offensive.py

Filtro de linguagem ofensiva, determinístico e sem sair do servidor: decide se
uma mensagem do aluno é ofensiva ANTES de ela chegar ao modelo. A decisão não é
do modelo: deixa passar palavrões, sobretudo em português, e não conta os
avisos — ver strikes.py para os avisos e o bloqueio.

Três tipos de ofensa (listas em wordlists.py):
  "profanity"   palavrão ("merda", "fuck", "joder"), em qualquer frase;
  "disrespect"  falta de respeito ("shut up", "cala-te", "cállate");
  "insult"      insulto dirigido a alguém ("you're useless", "és um inútil",
                "eres un inútil", "seu idiota", "stupid bot", "bot inútil") ou
                sozinho na mensagem ("idiota!"). "This app is useless for me"
                ou "é inútil tentar" não contam: não há ninguém insultado.
                Também não contam: "your trash can" (possessivo seguido de
                outra palavra), "acho que o porco é bonito" ("que" + artigo
                definido) e "a pig farmer" (animal num nome composto).

Pergunta sobre o significado de um palavrão ("what does *fuck* mean?", "o que
significa X?"): devolve o tipo "meaning_question". A 1.ª não conta como aviso
— a app diz que é um palavrão e volta à conversa; se o aluno insistir, conta
como as outras (strikes.py). Os insultos dirigidos e a falta de respeito
contam sempre.

Normalização antes de comparar (normalize): minúsculas, sem acentos (o "ñ"
fica), números e símbolos no lugar de letras ("sh1t", "m3rda", "@sshole", "$hit"),
letras separadas ("f.u.c.k", "m e r d a") e letras repetidas ("fuuuck",
"merrrda"). A comparação é por palavra inteira, para "computador" não acusar
"puta" nem "Scunthorpe" acusar nada.

Uso:
    offence = find_offence("You're useless!")
    if offence:
        offence.kind    # "insult"
        offence.match   # "useless"
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from functools import lru_cache

from .wordlists import (
    ALLOWED_WORDS,
    ANIMAL_INSULTS,
    BOT_COPULAS,
    BOT_NOUNS,
    CONJUNCTIONS,
    DEFINITE_AFTER_EXCLAMATION,
    DIRECT_MARKERS_1,
    DIRECT_MARKERS_2,
    DISRESPECT,
    FILLERS,
    INSULTS,
    POSSESSIVE_MARKERS,
    PROFANITY,
)

# Caracteres usados no lugar de letras. Só são trocados quando estão colados a
# uma letra ("sh1t", "m3rda"), para "3 cats" ou "Is it 100%?" ficarem como estão.
LEET = {"4": "a", "@": "a", "3": "e", "1": "i", "!": "i", "0": "o", "5": "s", "$": "s", "7": "t"}

# Pergunta sobre o significado de uma palavra.
# Pergunta sobre o significado de uma palavra, no texto já normalizado (só
# letras e espaços: "what's" → "whats", "qué" → "que").
MEANING_QUESTION = re.compile(
    r"\b(what does\b.*\bmean|what is the meaning|whats the meaning|meaning of|define|"
    r"o que (quer dizer|significa)|que quer dizer|que significa|que quiere decir|significado de)\b",
)

# Uma letra de uma palavra, já normalizada: inclui o asterisco, com que os
# palavrões vêm disfarçados.
WORD = r"[a-zñ*]"


@dataclass(frozen=True)
class Offence:
    """Uma ofensa encontrada numa mensagem: o tipo e o que a activou."""

    # "profanity", "insult", "disrespect" ou "meaning_question".
    kind: str
    # A palavra ou expressão encontrada, já normalizada.
    match: str


def _strip_accents(text: str) -> str:
    """Tira os acentos, mas mantém o ñ (\"coño\" não é \"cono\")."""
    text = text.replace("ñ", "\x00")
    folded = "".join(ch for ch in unicodedata.normalize("NFKD", text) if not unicodedata.combining(ch))
    return folded.replace("\x00", "ñ")


def _unleet(text: str) -> str:
    """
    Troca por letras os números e símbolos usados no lugar delas ("sh1t",
    "m3rda", "@sshole", "$hit"), segundo a tabela LEET.

    A substituição só acontece quando o carácter tem uma letra ao lado, para
    não mexer em números soltos. O "!" é ainda mais restrito: só conta entre
    duas letras ("sh!t"), porque no fim de uma frase é pontuação.
    """
    chars = list(text)
    for index, ch in enumerate(chars):
        if ch in LEET:
            before = chars[index - 1] if index > 0 else ""
            after = chars[index + 1] if index + 1 < len(chars) else ""
            if before.isalpha() or after.isalpha():
                # "!" só quando está entre letras ("sh!t"); no fim é pontuação.
                if ch == "!" and not (before.isalpha() and after.isalpha()):
                    continue
                chars[index] = LEET[ch]
    return "".join(chars)


def normalize(text: str) -> str:
    """
    Texto em minúsculas, sem acentos (fica o ñ), com os números e símbolos que
    fazem de letras trocados, apóstrofos tirados e tudo o que não é letra (nem
    "*") como espaço simples.
    """
    text = _strip_accents((text or "").lower()).replace("\u2019", "'")
    text = _unleet(text)
    text = text.replace("'", "")
    text = re.sub(r"[^a-zñ*]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def _join_spelled(text: str) -> str:
    """\"f u c k\" / \"f.u.c.k\" (já com os pontos como espaços) → \"fuck\"."""
    return re.sub(
        r"(?<![a-zñ*])(?:[a-zñ*] ){2,}[a-zñ*](?![a-zñ*])",
        lambda m: m.group(0).replace(" ", ""),
        text,
    )


def _entry_pattern(entry: str) -> str:
    """
    Expressão regular de uma entrada: cada letra pode vir repetida (\"fuuuck\"),
    as vogais podem vir como \"*\" (\"f*ck\"), e \"*\" no fim deixa continuar a
    palavra (\"fuck*\" → \"fucking\").
    """
    prefix = entry.endswith("*") and len(entry) > 1
    body = entry[:-1] if prefix else entry
    parts: list[str] = []
    for match in re.finditer(r"( )|(\*)|([a-zñ])\3*", body):
        if match.group(1):
            parts.append(r"\s+")
        elif match.group(2):
            # "*" dentro de uma entrada ("sh*t") é a máscara escrita pelo aluno.
            parts.append(r"\*+")
        else:
            letter = match.group(3)
            count = len(match.group(0))
            core = f"{re.escape(letter)}{{{count},}}"
            parts.append(f"(?:{core}|\\*+)" if letter in "aeiou" else core)
    tail = f"{WORD}*" if prefix else ""
    return f"(?<!{WORD})(?:{''.join(parts)}){tail}(?!{WORD})"


@lru_cache(maxsize=None)
def _compiled(kind: str) -> list[tuple[str, re.Pattern]]:
    """
    Pares (entrada, expressão regular) de uma lista de palavras, por ordem
    alfabética e sem repetidas. O resultado fica em cache: as expressões são
    compiladas uma vez por tipo.

    Args:
        kind: "profanity" ou "disrespect".
    """
    source = {"profanity": PROFANITY, "disrespect": DISRESPECT}[kind]
    entries = sorted({entry for words in source.values() for entry in words})
    return [(entry, re.compile(_entry_pattern(entry))) for entry in entries]


@lru_cache(maxsize=None)
def _insult_pattern() -> re.Pattern:
    """
    Expressão regular que reconhece uma palavra da lista de insultos, no
    singular ou no plural ("-s" e "-es"). Compilada uma vez.
    """
    words = sorted({word for items in INSULTS.values() for word in items}, key=len, reverse=True)
    return re.compile(r"^(?:" + "|".join(re.escape(word) for word in words) + r")(?:e?s)?$")


def _find_listed(text: str, kind: str) -> str | None:
    """
    Primeira entrada da lista encontrada no texto já normalizado, ou None.

    Uma correspondência que seja uma palavra de ALLOWED_WORDS é ignorada.
    """
    for entry, pattern in _compiled(kind):
        for match in pattern.finditer(text):
            if match.group(0).replace(" ", "") in ALLOWED_WORDS:
                continue
            return entry.rstrip("*")
    return None


def _raw_tokens(text: str) -> list[str]:
    """Palavras em minúsculas COM acentos (as marcas \"és\"/\"es\" distinguem PT de ES)."""
    return re.findall(r"[^\W\d_]+", (text or "").lower().replace("\u2019", "'").replace("'", ""))


def _is_insult(token: str) -> bool:
    """True se a palavra estiver na lista de insultos e não em ALLOWED_WORDS."""
    folded = normalize(token)
    return bool(folded) and folded not in ALLOWED_WORDS and bool(_insult_pattern().match(folded))


def _is_animal(folded: str) -> bool:
    """True se a palavra normalizada for um nome de animal usado como insulto."""
    return bool(re.match(r"^(?:" + "|".join(ANIMAL_INSULTS) + r")(?:e?s)?$", folded))


def _directed_insult(text: str) -> str | None:
    """Um insulto dirigido a alguém, ou sozinho na mensagem."""
    raw = _raw_tokens(text)
    folded = [normalize(token) for token in raw]
    fillers = {normalize(word) for word in FILLERS}
    addressees = {normalize(word) for word in BOT_NOUNS | DIRECT_MARKERS_1}
    for index, token in enumerate(raw):
        if not _is_insult(token):
            continue
        following = raw[index + 1] if index + 1 < len(raw) else None
        # Nome de animal seguido de outra palavra é um nome composto, não um
        # insulto: "a pig farmer", "cow milk" ("you pig!" continua a contar).
        if (
            following is not None
            and _is_animal(folded[index])
            and following not in FILLERS
            and following not in BOT_NOUNS
            and following not in CONJUNCTIONS
        ):
            continue
        # Sozinho: "Idiota!", "stupid", "you idiot", "bot inútil".
        others = [t for i, t in enumerate(folded) if i != index and t not in fillers]
        if len(folded) <= 3 and all(t in addressees for t in others):
            return folded[index]
        # Nome do bot logo antes ou logo depois: "stupid bot", "bot inútil".
        neighbours = raw[index - 1:index] + raw[index + 1:index + 2]
        if any(n in BOT_NOUNS for n in neighbours):
            return folded[index]
        # Marca antes, com até três palavras de ligação pelo meio.
        back = index - 1
        skipped = 0
        while back >= 0 and raw[back] in FILLERS and skipped < 3:
            back -= 1
            skipped += 1
        if back < 0:
            continue
        skipped_words = raw[back + 1:index]
        if raw[back] in DIRECT_MARKERS_1:
            # "your trash can", "your garbage bag": o possessivo com outra
            # palavra a seguir faz do insulto um adjectivo ou um nome composto.
            # Uma conjunção a seguir não conta ("your stupid and useless" = you're).
            if (
                raw[back] in POSSESSIVE_MARKERS
                and following is not None
                and following not in BOT_NOUNS
                and following not in CONJUNCTIONS
            ):
                continue
            # "Acho que o porco é bonito", "Creo que el cerdo…": "que" antes de
            # um artigo definido abre uma oração, não uma exclamação ("que burro!").
            articles = DEFINITE_AFTER_EXCLAMATION.get(raw[back], set())
            if any(word in articles for word in skipped_words):
                continue
            return folded[index]
        if back >= 1 and (raw[back - 1], raw[back]) in DIRECT_MARKERS_2:
            return folded[index]
        if raw[back] in BOT_COPULAS and back >= 1 and raw[back - 1] in BOT_NOUNS:
            return folded[index]
    return None


def find_offence(text: str) -> Offence | None:
    """A primeira ofensa na mensagem, ou None."""
    if not text or not text.strip():
        return None
    normal = normalize(text)
    spelled = _join_spelled(normal)

    disrespect = _find_listed(normal, "disrespect") or _find_listed(spelled, "disrespect")
    if disrespect:
        return Offence("disrespect", disrespect)

    insult = _directed_insult(text)
    if insult:
        return Offence("insult", insult)

    profanity = _find_listed(normal, "profanity") or _find_listed(spelled, "profanity")
    if profanity:
        if MEANING_QUESTION.search(normal):
            return Offence("meaning_question", profanity)
        return Offence("profanity", profanity)
    return None
