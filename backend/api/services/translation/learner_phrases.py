"""
api/services/translation/learner_phrases.py

As frases que o aluno escreve na língua dele vezes sem conta ("o que é para
fazer?", "não percebi", "como se diz X?") e a verificação da tradução
automática.

Porquê: a pista "Podes dizer: …" saía do tradutor automático, que traduz à
letra e dava frases erradas — "o que é para fazer?" virava *What is it to do?*
e "o que tenho de fazer" virava *What I have to do*. Uma pista com um erro de
gramática é pior do que pista nenhuma: o aluno copia-a e aprende o erro.

Como funciona:
  1. `canned_english` responde às frases mais comuns com inglês escrito à mão
     (inclui as que levam uma palavra do aluno: "o que significa X?");
  2. o que não estiver na lista vai ao modelo e, em último caso, ao Argos;
  3. `looks_like_usable_english` recusa o que vier obviamente mal.

A lista é curta de propósito: cobre o que os alunos escrevem no chat das
lições e do Practice. Acrescentar entradas é preferível a afrouxar a
verificação.
"""
from __future__ import annotations

import re
import unicodedata

# ─── NORMALIZAÇÃO ─────────────────────────────────────────────────────────────


def _normalise(text: str) -> str:
    """Minúsculas, sem acentos, sem pontuação e com um só espaço entre palavras."""
    lowered = (text or "").strip().lower()
    without_accents = "".join(
        char
        for char in unicodedata.normalize("NFD", lowered)
        if unicodedata.category(char) != "Mn"
    )
    cleaned = re.sub(r"[^\w\s']", " ", without_accents)
    return re.sub(r"\s+", " ", cleaned).strip()


# ─── FRASES FIXAS ─────────────────────────────────────────────────────────────
# Chave: a frase do aluno já normalizada. Valor: o inglês a sugerir.
# Várias formas da mesma pergunta apontam para a mesma frase.

_EXACT: dict[str, str] = {
    # Português — o que fazer
    "o que e para fazer": "What do I have to do?",
    "o que e que e para fazer": "What do I have to do?",
    "o que tenho de fazer": "What do I have to do?",
    "o que tenho que fazer": "What do I have to do?",
    "que tenho de fazer": "What do I have to do?",
    "o que e que tenho de fazer": "What do I have to do?",
    "o que faco aqui": "What do I have to do?",
    "o que devo fazer": "What should I do?",
    "nao sei o que e para fazer": "I don't know what to do.",
    "nao sei o que fazer": "I don't know what to do.",
    "nao sei o que escrever": "I don't know what to write.",
    "nao sei o que dizer": "I don't know what to say.",
    # Português — não percebo
    "nao sei": "I don't know.",
    "nao sei a resposta": "I don't know the answer.",
    "nao percebi": "I don't understand.",
    "nao percebo": "I don't understand.",
    "nao entendi": "I don't understand.",
    "nao entendo": "I don't understand.",
    "nao percebi a pergunta": "I don't understand the question.",
    "nao consigo": "I can't do it.",
    "e dificil": "This is difficult.",
    "o que e isto": "What is this?",
    "o que e isso": "What is that?",
    "o que e que e isto": "What is this?",
    # Português — pedidos
    "ajuda": "Can you help me, please?",
    "preciso de ajuda": "I need help, please.",
    "podes ajudar": "Can you help me, please?",
    "pode ajudar": "Can you help me, please?",
    "podes ajudar me": "Can you help me, please?",
    "podes repetir": "Can you repeat that, please?",
    "pode repetir": "Can you repeat that, please?",
    "outra vez": "Can you say that again, please?",
    "podes explicar": "Can you explain that, please?",
    "pode explicar": "Can you explain that, please?",
    "podes explicar melhor": "Can you explain that again, please?",
    "mais devagar": "Can you speak more slowly, please?",
    "qual e a resposta": "What's the answer?",
    "qual e a resposta certa": "What's the right answer?",
    "e assim": "Is this right?",
    "esta certo": "Is this right?",
    "esta bem": "Is this right?",
    # Português — social
    "obrigado": "Thank you.",
    "obrigada": "Thank you.",
    "ola": "Hello!",
    "bom dia": "Good morning!",
    "boa tarde": "Good afternoon!",
    "boa noite": "Good evening!",
    "ja percebi": "I understand now.",
    "estou pronto": "I'm ready.",
    "estou pronta": "I'm ready.",
    # Português — respostas curtas de "quando/onde" (os momentos abertos das
    # lições: um aluno de A1/A2 responde nestas duas ou três palavras)
    "no trabalho": "At work.",
    "nunca": "Never.",
    "na escola": "At school.",
    "em festas": "At parties.",
    "nas festas": "At parties.",
    "quando viajo": "When I travel.",
    "quando viajo para o estrangeiro": "When I travel abroad.",
    "todos os dias": "Every day.",
    "as vezes": "Sometimes.",
    "espera": "Just a moment, please.",
    "um momento": "Just a moment, please.",
    # Espanhol
    "que hay que hacer": "What do I have to do?",
    "que tengo que hacer": "What do I have to do?",
    "no se que hacer": "I don't know what to do.",
    "no se que escribir": "I don't know what to write.",
    "no se": "I don't know.",
    "no se la respuesta": "I don't know the answer.",
    "no entiendo": "I don't understand.",
    "no entendi": "I don't understand.",
    "no puedo": "I can't do it.",
    "que es esto": "What is this?",
    "que es eso": "What is that?",
    "ayuda": "Can you help me, please?",
    "necesito ayuda": "I need help, please.",
    "puedes ayudarme": "Can you help me, please?",
    "puedes repetir": "Can you repeat that, please?",
    "puedes explicar": "Can you explain that, please?",
    "mas despacio": "Can you speak more slowly, please?",
    "cual es la respuesta": "What's the answer?",
    "esta bien": "Is this right?",
    "gracias": "Thank you.",
    "hola": "Hello!",
    "estoy listo": "I'm ready.",
    "estoy lista": "I'm ready.",
    "en el trabajo": "At work.",
    "en la escuela": "At school.",
    "en fiestas": "At parties.",
    "en las fiestas": "At parties.",
    "cuando viajo": "When I travel.",
    "todos los dias": "Every day.",
    "a veces": "Sometimes.",
}

# ─── FRASES QUE MUDAM COM A VARIANTE ──────────────────────────────────────────
# O inglês britânico e o americano não dizem isto da mesma maneira, e uma pista
# na variante errada ensina o aluno a escrever fora do curso que está a fazer.
# Procuradas antes de _EXACT; o resto das frases é igual nas duas.

# As frases feitas cuja versão em inglês muda com a variante do curso.
_VARIANT: dict[str, dict[str, str]] = {
    "UK": {
        "de ferias": "On holiday.",
        "em ferias": "On holiday.",
        "nas ferias": "On holiday.",
        "num curso de linguas": "On a language course.",
        "na universidade": "At university.",
        "de vacaciones": "On holiday.",
        "en un curso de idiomas": "On a language course.",
        "en la universidad": "At university.",
    },
    "US": {
        "de ferias": "On vacation.",
        "em ferias": "On vacation.",
        "nas ferias": "On vacation.",
        "num curso de linguas": "In a language class.",
        "na universidade": "In college.",
        "de vacaciones": "On vacation.",
        "en un curso de idiomas": "In a language class.",
        "en la universidad": "In college.",
    },
}

# Perguntas que levam uma palavra do aluno: ("padrão", "inglês com {word}").
# O padrão é comparado com a frase já normalizada.
_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"^o que (?:e que )?(?:significa|quer dizer) (?P<word>.+)$"), "What does {word} mean?"),
    (re.compile(r"^que (?:significa|quer dizer) (?P<word>.+)$"), "What does {word} mean?"),
    (re.compile(r"^como se diz (?P<word>.+?)(?: em ingles)?$"), "How do you say {word} in English?"),
    (re.compile(r"^como se escreve (?P<word>.+?)(?: em ingles)?$"), "How do you spell {word}?"),
    (re.compile(r"^qual e a diferenca entre (?P<word>.+)$"), "What's the difference between {word}?"),
    (re.compile(r"^que significa (?P<word>.+)$"), "What does {word} mean?"),
    (re.compile(r"^como se pronuncia (?P<word>.+)$"), "How do you pronounce {word}?"),
    (re.compile(r"^que quiere decir (?P<word>.+)$"), "What does {word} mean?"),
    (re.compile(r"^como se dice (?P<word>.+?)(?: en ingles)?$"), "How do you say {word} in English?"),
]

# Uma palavra do aluno que caiba na frase: até quatro palavras, sem pontuação.
_WORD_MAX_WORDS = 4


def canned_english(text: str, variant: str = "UK") -> str:
    """
    Inglês escrito à mão para uma frase comum do aluno, ou "" se não houver.

    A comparação ignora maiúsculas, acentos e pontuação, por isso "Não percebi"
    e "nao percebi!" dão a mesma frase. `variant` escolhe entre as formas
    britânica e americana das frases que mudam (_VARIANT); uma variante
    desconhecida cai na britânica, que é o valor por omissão da app.
    """
    normalised = _normalise(text)
    if not normalised:
        return ""

    by_variant = _VARIANT.get(variant.upper() if isinstance(variant, str) else "", _VARIANT["UK"])
    if normalised in by_variant:
        return by_variant[normalised]

    exact = _EXACT.get(normalised)
    if exact:
        return exact

    for pattern, template in _PATTERNS:
        match = pattern.match(normalised)
        if not match:
            continue
        word = match.group("word").strip()
        if not word or len(word.split()) > _WORD_MAX_WORDS:
            continue
        return template.format(word=word)

    return ""


# ─── VERIFICAÇÃO DA TRADUÇÃO AUTOMÁTICA ───────────────────────────────────────

# Auxiliares que uma pergunta em inglês precisa de ter (What **do** I…?).
_AUXILIARIES = {
    "am", "are", "is", "was", "were", "be",
    "do", "does", "did",
    "can", "could", "may", "might", "must",
    "shall", "should", "will", "would",
    "have", "has", "had",
}

# As palavras que abrem uma pergunta em inglês.
_QUESTION_WORDS = {"what", "where", "when", "why", "who", "whose", "which", "how"}

# Sujeitos que não podem vir logo a seguir à palavra interrogativa numa
# pergunta ("What I have to do" é tradução à letra, não é inglês).
_SUBJECT_PRONOUNS = {"i", "you", "he", "she", "it", "we", "they"}

# Formas que o tradutor à letra produz e que são gramaticais só na aparência
# ("o que é para fazer?" → "What is it to do?").
_LITERAL_ERRORS = [
    re.compile(r"^wh\w+ (?:is|are|was|were) (?:it|this|that|there) to \w+", re.IGNORECASE),
    re.compile(r"^wh\w+ (?:is|are) (?:for|to) (?:do|make|write|say)\b", re.IGNORECASE),
]

# Marcas de que o tradutor deixou a frase por traduzir.
_NOT_ENGLISH = re.compile(
    r"[ãõçáéíóúâêôàñ¿¡]|\b(?:nao|que|para|como|voce|usted|muito|obrigad\w*|gracias|por favor)\b",
    re.IGNORECASE,
)


def looks_like_usable_english(candidate: str, *, source_is_question: bool) -> bool:
    """
    True se a tradução automática serve para ser mostrada ao aluno.

    Recusa o que vem obviamente mal: frases vazias, frases que ficaram na
    língua do aluno e perguntas sem auxiliar ("What I have to do", "What is it
    to do?"), que é o erro que o tradutor à letra produz. Na dúvida recusa: a
    pista aparece na mesma, só sem o exemplo.
    """
    text = (candidate or "").strip()
    if not text:
        return False
    if _NOT_ENGLISH.search(text):
        return False

    words = re.findall(r"[A-Za-z']+", text.lower())
    if not words:
        return False

    starts_with_question_word = words[0] in _QUESTION_WORDS
    if not (source_is_question or text.endswith("?") or starts_with_question_word):
        # Frase afirmativa: não há regra simples para a julgar, aceita-se.
        return True

    if any(pattern.match(text) for pattern in _LITERAL_ERRORS):
        return False

    # Pergunta de sim/não: começa pelo auxiliar ("Can you repeat that?").
    if words[0] in _AUXILIARIES:
        return True

    if starts_with_question_word:
        # O sujeito logo a seguir à palavra interrogativa é o erro típico da
        # tradução à letra: "What I have to do", "What it means".
        if len(words) > 1 and words[1] in _SUBJECT_PRONOUNS:
            return False
        # "What **do** I…", "Where **is** the…", "How many people **are**…"
        return any(word in _AUXILIARIES for word in words[1:4])

    # Pergunta sem palavra interrogativa nem auxiliar no início: "I have to do?"
    return False
