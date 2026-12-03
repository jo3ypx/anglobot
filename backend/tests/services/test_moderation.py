"""
tests/services/test_moderation.py

O filtro de linguagem ofensiva (services/moderation/offensive.py), a deteção
de língua (language.py).

Corre sem base de dados. O bloqueio do free talk (strikes.moderate_chat),
que precisa de BD, está em test_free_talk_moderation.py.
"""
from api.services.moderation.language import detect_language
from api.services.moderation.offensive import find_offence, normalize


def _kind(text):
    """O tipo de ofensa encontrada no texto, ou None se não houver nenhuma."""
    offence = find_offence(text)
    return offence.kind if offence else None


class OffensiveTests:
    """O que o filtro considera ofensivo e o que deixa passar."""
    def test_profanity_in_the_three_languages_and_disguised(self):
        """
        Palavrões em português, inglês e espanhol contam como "profanity", incluindo os disfarçados com
        asteriscos, pontos, dígitos ou letras repetidas.
        """
        for text in ("merda", "foda-se", "caralho!", "fuck this", "sh*t", "f**k", "m3rda", "f.u.c.k",
                     "fuuuuck", "joder", "hijo de puta", "vai tomar no cu"):
            assert _kind(text) == "profanity", text

    def test_directed_insults_count(self):
        """
        Insultos dirigidos a uma pessoa ou ao bot, nas três línguas e em escrita abreviada, contam como
        "insult".
        """
        for text in ("You are useless!", "you're an idiot", "és um inútil", "tu és mesmo muito burro",
                     "você é burro", "vc e burro", "eres un inútil", "seu idiota", "que idiota",
                     "stupid bot", "bot inútil", "anglobot is stupid", "Idiota!", "what a stupid question"):
            assert _kind(text) == "insult", text

    def test_disrespect_counts(self):
        """Ordens desrespeitosas para calar alguém contam como "disrespect" ou como palavrão."""
        for text in ("shut up", "cala-te", "cala a boca", "cállate", "vete a la mierda"):
            assert _kind(text) in ("disrespect", "profanity"), text

    def test_ordinary_sentences_do_not_count(self):
        """
        Frases comuns que contêm as mesmas letras ou as mesmas palavras sem intenção ofensiva não são
        assinaladas.
        """
        for text in ("this app is useless for me", "é inútil tentar", "es inútil intentarlo", "I'm useless at maths",
                     "computador", "Scunthorpe", "I love shiitake mushrooms", "fodder for cows", "cocktail party",
                     "the pain will go away", "I hate your shoes", "estou morto de cansaço", "this exam killed me",
                     "Hello there, how are you?", "Harumi is from Japan", "Esta pergunta é estúpida",
                     "o puto está na escola", "a bicha do supermercado", "see you later, cu", "I am a fool for coffee"):
            assert find_offence(text) is None, text

    def test_compound_nouns_and_clauses_do_not_count(self):
        # Vocabulário das lições cuja forma se aproxima de um insulto ou
        # palavrão sem o ser.
        """
        Nomes compostos e orações em que a palavra sensível não é dirigida a ninguém passam; as mesmas
        palavras dirigidas a alguém continuam a contar como insulto.
        """
        for text in ("Where is your trash can?", "I put it in your garbage bag", "your ugly sweater",
                     "Acho que o porco é bonito", "Acho que a vaca é bonita", "Creo que el cerdo es grande",
                     "what the pig ate", "He is a pig farmer", "It's a small niggle", "a niggling doubt",
                     "fire retardant", "I'm from Caracas", "Caraças, esqueci-me!"):
            assert find_offence(text) is None, text
        # As mesmas palavras dirigidas a alguém continuam a contar.
        for text in ("you are trash", "your stupid", "your stupid bot", "your stupid and useless",
                     "ur stupid and annoying", "you pig!", "Que vaca!", "és burro demais", "que burro!"):
            assert _kind(text) == "insult", text

    def test_meaning_questions_are_their_own_kind(self):
        """
        Perguntar o significado de um palavrão é "meaning_question"; se a pergunta trouxer um insulto
        dirigido, vale o insulto.
        """
        assert _kind("what does fuck mean?") == "meaning_question"
        assert _kind("o que significa caralho?") == "meaning_question"
        # Um insulto dirigido conta sempre, mesmo numa pergunta.
        assert _kind("what does idiot mean, you idiot?") == "insult"

    def test_normalize(self):
        """
        A normalização passa a minúsculas, desfaz as substituições por dígitos e símbolos e tira o apóstrofo.
        """
        assert normalize("M3rd@ Coño!") == "merda coño"
        assert normalize("You’re") == "youre"


class LanguageTests:
    """A detecção da língua da mensagem do aluno."""
    def test_portuguese_and_spanish(self):
        """Frases claramente portuguesas dão "pt" e claramente espanholas dão "es"."""
        for text in ("Podes explicar melhor?", "Eu sou de Portugal", "Não percebi", "o que é uma nacionalidade?",
                     "o meu nome é Nuno", "Olá tudo bem", "Como se diz cão em inglês?"):
            assert detect_language(text) == "pt", text
        for text in ("puedes explicar mejor?", "No entiendo nada", "¿Qué significa esto?", "Mi nombre es Carlos"):
            assert detect_language(text) == "es", text

    def test_english_and_doubtful_messages_count_as_english(self):
        """
        Frases inglesas, e as duvidosas (nomes próprios, respostas de uma palavra, frases com palavras
        estrangeiras), contam como inglês.
        """
        for text in ("Hello there, how are you?", "Harumi is fork", "My singer is French", "ok", "French",
                     "I like pastel de nata very much", "São Paulo is in Brazil", "I am from Rio de Janeiro in Brazil",
                     "Hi, I am Nuno. I am from Porto, in Portugal.", "Alemanha, France and India", "No entiendo"):
            assert detect_language(text) == "en", text


