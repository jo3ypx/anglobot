"""
api/services/moderation/language.py

Em que língua o aluno escreveu: inglês, português ou espanhol (as línguas da
app). Determinístico e conservador — decide o código, não o modelo.

Só diz \"pt\" ou \"es\" quando as palavras típicas dessa língua ganham
claramente às do inglês: com três palavras ou mais, ou com duas e sinais
fortes (\"Não percebi\": \"não\" e \"percebi\" são portugueses e o \"ã\" também). Tudo o resto
conta como inglês: mensagens curtas (\"ok\", \"Harumi\"), nomes próprios,
inglês com erros (\"Harumi is fork\"), uma palavra estrangeira numa frase
inglesa. Um falso alarme (dizer a quem escreveu em inglês que escreva em
inglês) é pior do que deixar passar.

Uso:
    detect_language("Podes explicar melhor?")  # "pt"
    detect_language("Can you explain it?")     # "en"
"""
from __future__ import annotations

import re
import unicodedata

# A partir deste número de palavras basta a outra língua ganhar claramente ao
# inglês; abaixo dele exige-se um sinal mais forte (`needed`, em
# detect_language). Com menos de duas palavras a resposta é sempre "en".
MIN_WORDS = 3

# Palavras frequentes e típicas de cada língua (sem acentos). As que existem em
# mais de uma das três ("de", "que", "como", "para") valem meio ponto para cada
# uma delas; as do AMBIGUOUS_WITH_EN são a excepção e contam só para o inglês.
EN_WORDS = {
    "the", "a", "an", "is", "are", "am", "was", "were", "be", "been", "i", "you", "he", "she", "it", "we",
    "they", "me", "him", "her", "us", "them", "my", "your", "his", "our", "their", "to", "of", "and",
    "in", "on", "at", "for", "with", "from", "by", "about", "what", "how", "where", "when", "why",
    "who", "which", "can", "could", "do", "does", "did", "not", "dont", "doesnt", "cant", "this", "that",
    "these", "those", "have", "has", "had", "will", "would", "please", "thanks", "thank", "yes", "hello",
    "hi", "im", "youre", "its", "there", "here", "some", "any", "very", "like", "know", "want", "think",
    "explain", "better", "again", "more", "much", "many", "good", "bad", "name", "from", "friend", "but",
    "or", "if", "so", "just", "because", "really", "okay", "ok", "understand", "mean", "word", "say",
}
PT_WORDS = {
    "nao", "sim", "eu", "tu", "voce", "vc", "ele", "ela", "nos", "eles", "elas", "meu", "minha", "teu",
    "tua", "seu", "sua", "isto", "isso", "aquilo", "este", "esta", "esse", "essa", "estou", "esta",
    "estas", "sou", "es", "somos", "sao", "tenho", "tens", "tem", "temos", "fazer", "faz", "podes",
    "pode", "posso", "podemos", "explicar", "explica", "melhor", "pior", "obrigado", "obrigada", "ola",
    "bom", "boa", "dia", "tarde", "noite", "como", "onde", "quando", "porque", "porque", "quem", "qual",
    "quais", "tambem", "ja", "ainda", "mas", "muito", "muita", "pouco", "mais", "menos", "agora",
    "depois", "antes", "aqui", "ali", "la", "entao", "percebi", "percebo", "entendi", "entendo", "sei",
    "quero", "queres", "gosto", "gostas", "palavra", "frase", "ingles", "portugues", "ajuda", "ajudar",
    "exercicio", "resposta", "certo", "errado", "outra", "outro", "vez", "coisa", "nada", "tudo",
    "fala", "falar", "escrever", "diz", "dizer", "significa", "quer", "com", "sem", "para", "pra",
    "pelo", "pela", "num", "numa", "do", "da", "dos", "das", "ao", "aos", "um", "uma", "uns", "umas",
    "os", "as", "e", "ou", "o", "tou", "ta", "fiz", "foi", "vai", "vou", "estava", "sabes",
    "que", "de", "em", "nome", "chamo", "percebeste", "desculpa", "nacionalidade", "pais", "cidade",
}
ES_WORDS = {
    "no", "si", "yo", "tu", "usted", "el", "ella", "nosotros", "ellos", "ellas", "mi", "mis", "su", "sus",
    "esto", "eso", "este", "esta", "ese", "esa", "estoy", "estas", "soy", "eres", "es", "somos", "son",
    "tengo", "tienes", "tiene", "hacer", "hace", "puedes", "puede", "puedo", "explicar", "explica",
    "mejor", "peor", "gracias", "hola", "buenos", "buenas", "dias", "tardes", "noches", "como", "donde",
    "cuando", "porque", "quien", "cual", "cuales", "tambien", "ya", "todavia", "pero", "muy", "mucho",
    "mucha", "poco", "mas", "menos", "ahora", "despues", "antes", "aqui", "alli", "entonces", "entiendo",
    "entendi", "se", "quiero", "quieres", "gusta", "palabra", "frase", "ingles", "espanol", "ayuda",
    "ayudar", "ejercicio", "respuesta", "correcto", "otra", "otro", "vez", "cosa", "nada", "todo",
    "hablar", "escribir", "dice", "decir", "significa", "quiere", "con", "sin", "para", "del", "al",
    "los", "las", "la", "un", "una", "unos", "unas", "y", "o", "lo", "le", "les", "hay", "fue", "voy",
    "estaba", "sabes", "pues", "vale", "oye", "que", "de", "en", "nombre", "llamo", "perdon",
    "nacionalidad", "pais", "ciudad",
}
# Palavras que também são inglês ou nomes comuns numa frase inglesa: nunca
# contam a favor de outra língua ("a", "no", "me", "do", "son", "as", "come").
AMBIGUOUS_WITH_EN = {"a", "no", "me", "do", "son", "as", "e", "o", "la", "com", "es", "sin", "come", "has"}

# Caracteres que só existem numa das duas línguas. Valem um ponto para ela, que
# se soma ao das palavras; sozinhos não chegam para a decisão.
PT_ONLY_CHARS = re.compile(r"[ãõçâêô]")
ES_ONLY_CHARS = re.compile(r"[ñ¿¡]")


def _fold(text: str) -> str:
    """Texto em minúsculas e sem acentos, para a comparação com as listas de palavras."""
    text = text.replace("ñ", "\x00")
    folded = "".join(ch for ch in unicodedata.normalize("NFKD", text) if not unicodedata.combining(ch))
    return folded.replace("\x00", "ñ")


def detect_language(text: str) -> str:
    """\"pt\", \"es\" ou \"en\" (por omissão e em caso de dúvida)."""
    lowered = (text or "").lower().replace("\u2019", "'").replace("'", "")
    raw_words = re.findall(r"[^\W\d_]+", lowered)
    words = [_fold(word) for word in raw_words]
    if len(words) < 2:
        return "en"

    scores = {"en": 0.0, "pt": 0.0, "es": 0.0}
    for word in words:
        languages = [
            lang for lang, vocabulary in (("en", EN_WORDS), ("pt", PT_WORDS), ("es", ES_WORDS))
            if word in vocabulary and not (lang != "en" and word in AMBIGUOUS_WITH_EN)
        ]
        for lang in languages:
            scores[lang] += 1.0 / len(languages)
    if PT_ONLY_CHARS.search(lowered) or "é" in raw_words:
        scores["pt"] += 1.0
    if ES_ONLY_CHARS.search(lowered):
        scores["es"] += 1.0

    best = max(("pt", "es"), key=lambda lang: scores[lang])
    other = scores[best]
    english = scores["en"]
    # Duas palavras só chegam com sinais fortes ("Não percebi"); a partir de
    # três, basta que a outra língua ganhe claramente.
    needed = 2.5 if len(words) < MIN_WORDS else 1.5
    if other >= needed and other > 2 * english and other >= 0.4 * len(words):
        return best
    return "en"
