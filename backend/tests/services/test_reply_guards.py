"""
tests/services/test_reply_guards.py

O modelo não escreve o exercício (services/ai/reply_guards.py): o exercício
aparece no bloco dele, no ecrã. As frases da fala do bot que repetem o
enunciado, as opções, a caixa de palavras ou o texto de leitura são deitadas
fora; a fala normal do professor fica.
"""
from api.services.ai.reply_guards import exercise_sources, strip_copied_sentences

# Um exercício com todos os campos que contam como fonte: tema, enunciados,
# opções e exemplo.
CONTENT = {
    "topic": "Common adjectives",
    "instructions": "Select the word that completes each sentence.",
    "example": {
        "stem": "The new building opposite the university is [[0]]. I hate it!",
        "options": {"A": "rude", "B": "ugly", "C": "all right"},
    },
    "questions": [
        {
            "number": 1,
            "stem": "Our new teacher is always very [[1]]. We work very hard in her lessons.",
            "options": {"A": "serious", "B": "silly", "C": "rude"},
        },
        {"number": 2, "stem": "The cakes in the new bakery are [[2]]!", "options": {"A": "delicious"}},
    ],
}


class ExerciseSourcesTests:
    """O que conta como conteúdo do exercício."""

    def test_apanha_enunciados_opcoes_exemplo_e_tema(self):
        """
        As fontes incluem os enunciados das perguntas, as opções, o exemplo e o tema do exercício.
        """
        sources = exercise_sources(CONTENT)
        assert "Our new teacher is always very [[1]]. We work very hard in her lessons." in sources
        assert "The cakes in the new bakery are [[2]]!" in sources
        assert "delicious" in sources and "ugly" in sources
        assert "Common adjectives" in sources

    def test_instrucoes_ficam_de_fora(self):
        # O bot manda o aluno ler as instruções: resumi-las é natural e não
        # pode fazer a fala desaparecer.
        """As instruções não contam como fonte: o bot pode resumi-las sem a fala desaparecer."""
        assert CONTENT["instructions"] not in exercise_sources(CONTENT)

    def test_conteudo_vazio_ou_estranho_nao_rebenta(self):
        """
        Conteúdo ausente, vazio ou com perguntas que não são uma lista dá uma lista de fontes vazia.
        """
        assert exercise_sources(None) == []
        assert exercise_sources({}) == []
        assert exercise_sources({"questions": "não é uma lista"}) == []

    def test_caixa_de_palavras(self):
        """As palavras da caixa também são fontes."""
        assert "morning" in exercise_sources({"box": ["morning", "evening"]})


class StripCopiedSentencesTests:
    """As frases copiadas saem, as do professor ficam."""

    def test_frase_do_enunciado_sai(self):
        """Uma frase da fala igual ao enunciado de uma pergunta é retirada; o resto da fala fica."""
        reply = (
            "Let's do this one. Our new teacher is always very serious. "
            "We work very hard in her lessons. Answer when you're ready."
        )
        assert strip_copied_sentences(reply, exercise_sources(CONTENT)) == (
            "Let's do this one. Answer when you're ready."
        )

    def test_fala_normal_do_professor_fica_inteira(self):
        """Uma fala que não copia nada do exercício passa sem alteração."""
        reply = "Read each sentence carefully and choose the word that fits best. Good luck!"
        assert strip_copied_sentences(reply, exercise_sources(CONTENT)) == reply

    def test_falar_do_tema_sem_copiar_e_permitido(self):
        """Mencionar o tema do exercício numa frase própria não conta como cópia."""
        reply = "Here's an exercise about common adjectives."
        assert strip_copied_sentences(reply, exercise_sources(CONTENT)) == reply

    def test_fala_toda_copiada_fica_vazia(self):
        # Quem chama usa a frase fixa da fase.
        """
        Uma fala inteiramente copiada do exercício fica vazia; cabe a quem chama pôr a frase fixa da fase.
        """
        reply = "The cakes in the new bakery are delicious!"
        assert strip_copied_sentences(reply, exercise_sources(CONTENT)) == ""

    def test_sem_fontes_devolve_a_fala(self):
        """Sem fontes para comparar, a fala passa tal como veio."""
        reply = "The cakes in the new bakery are delicious!"
        assert strip_copied_sentences(reply, []) == reply

    def test_fala_vazia(self):
        """Uma fala vazia continua vazia."""
        assert strip_copied_sentences("", exercise_sources(CONTENT)) == ""
