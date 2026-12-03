"""
tests/services/test_free_talk_suggestions.py

As sugestões de resposta do free talk (services/chat/chat.py): a validação da
lista devolvida pelo modelo, a coerência entre o prompt de sistema do modo e a
instrução enviada (services/ai/config/llm_config.py), e a chamada ao modelo com
a sua repetição e a ausência de frases de recurso.

Corre sem base de dados: o modelo é substituído por uma função que devolve o
texto que cada teste indica.
"""
import json

from api.services.ai.config.llm_config import AI_CONFIG
from api.services.chat import chat

# Uma conversa curta: a última fala do bot é a pergunta a que as sugestões
# têm de responder.
HISTORY = [
    {"role": "assistant", "content": "What did you do at the weekend?"},
    {"role": "user", "content": "I went to the beach with my sister."},
    {"role": "assistant", "content": "Nice! Was the water warm enough to swim?"},
]
# Três sugestões válidas: distintas entre si, com comprimento aceitável e
# diferentes da fala do bot.
GOOD = ["It was freezing, actually.", "I only put my feet in the water.",
        "Do you like swimming in the sea?"]


class SuggestionValidationTests:
    """A validação da lista de sugestões devolvida pelo modelo."""
    def test_three_good_ones_pass(self):
        """
        Três sugestões distintas, com comprimento aceitável e diferentes da fala do bot, passam tal como vêm.
        """
        assert chat._valid_suggestions(GOOD, "Was the water warm enough to swim?") == GOOD

    def test_fewer_than_three_is_nothing(self):
        """Menos de três sugestões, uma lista vazia ou um valor que não é lista dão lista vazia."""
        assert chat._valid_suggestions(GOOD[:2], "") == []
        assert chat._valid_suggestions([], "") == []
        assert chat._valid_suggestions("not a list", "") == []

    def test_repeated_empty_short_and_long_ones_are_dropped(self):
        """
        Basta uma sugestão repetida, vazia, curta demais ou comprida demais para a lista inteira ser recusada.
        """
        assert chat._valid_suggestions([GOOD[0], GOOD[0], GOOD[1]], "") == []
        assert chat._valid_suggestions([GOOD[0], "", GOOD[1]], "") == []
        assert chat._valid_suggestions([GOOD[0], "Yes.", GOOD[1]], "") == []
        too_long = " ".join(["word"] * 25)
        assert chat._valid_suggestions([GOOD[0], too_long, GOOD[1]], "") == []

    def test_the_bots_own_words_are_not_a_reply_from_the_learner(self):
        """
        Uma sugestão igual à última fala do bot não é uma resposta do aluno: a lista é recusada.
        """
        echo = "Was the water warm enough to swim?"
        assert chat._valid_suggestions([GOOD[0], echo, GOOD[1]], echo) == []

    def test_the_last_bot_message_is_the_last_one(self):
        """
        A última fala do bot é a última mensagem com papel de assistente; sem nenhuma, é string vazia.
        """
        assert chat._last_bot_message(HISTORY) == "Nice! Was the water warm enough to swim?"
        assert chat._last_bot_message([{"role": "user", "content": "hello"}]) == ""
        assert chat._last_bot_message([]) == ""


class SuggestionPromptTests:
    """A configuração do modo das sugestões."""
    def test_the_two_contradictory_rules_are_gone(self):
        """
        O prompt de sistema manda responder à última fala do bot e proíbe inventar factos, em vez de pedir uma
        sugestão factual.
        """
        system = AI_CONFIG["free-talk-suggestions"]["system"]
        # O prompt de sistema e a instrução enviada na mesma chamada têm de
        # pedir a mesma coisa: responder à última fala do bot, sem inventar
        # factos.
        assert "one factual/informative" not in system
        assert "Do not write facts" in system
        assert "answering AngloBot's last message" in system.replace("\n", " ")

    def test_the_suggestions_are_not_looser_than_the_conversation(self):
        # A temperatura das sugestões não pode ser mais alta do que a da
        # conversa que elas ajudam a continuar.
        """A temperatura das sugestões não é mais alta do que a da conversa."""
        suggestions = AI_CONFIG["free-talk-suggestions"]["parameters"]["temperature"]
        assert suggestions <= AI_CONFIG["free-talk"]["parameters"]["temperature"]


class SuggestionCallTests:
    """A chamada ao modelo que gera as sugestões."""
    def _fake_llm(self, answers, seen):
        """
        Substituto do modelo que devolve as respostas dadas, uma por chamada, e guarda em `seen` os argumentos
        de cada chamada.
        """
        def _call(**kwargs):
            """Devolve a resposta preparada para esta chamada e regista os argumentos recebidos."""
            seen.append(kwargs)
            return {"answer": answers[len(seen) - 1]}
        return _call

    def test_it_quotes_the_last_bot_message_and_trims_the_history(self, monkeypatch):
        """O pedido cita a última fala do bot e leva só os últimos turnos da conversa."""
        seen = []
        monkeypatch.setattr(chat, "_call_llm", self._fake_llm(['{"suggestions": %s}' % str(GOOD).replace("'", '"')], seen))
        assert chat.free_talk_suggested_replies_generate(history=HISTORY * 4) == GOOD
        call = seen[0]
        assert "Was the water warm enough to swim?" in call["user_query"]
        assert len(call["history"]) == chat.SUGGESTIONS_HISTORY_TURNS

    def test_a_quote_inside_the_bot_message_does_not_break_the_citation(self, monkeypatch):
        # A fala do bot é citada no pedido como uma string JSON, por isso uma
        # aspa ou uma mudança de linha dentro dela não parte a citação.
        """
        Aspas e mudanças de linha dentro da fala do bot vão escapadas numa string JSON: a citação fica numa
        linha só e pode ser lida de volta tal como estava.
        """
        seen = []
        monkeypatch.setattr(
            chat, "_call_llm",
            self._fake_llm(['{"suggestions": %s}' % str(GOOD).replace("'", '"')], seen),
        )
        history = [{"role": "assistant", "content": 'She said "yes" and then left.\nWhat about you?'}]
        chat.free_talk_suggested_replies_generate(history=history)
        query = seen[0]["user_query"]
        # A citação fica numa string JSON: as aspas de dentro vão escapadas e a
        # mudança de linha não parte a linha do pedido.
        assert '\\"yes\\"' in query
        assert query.count("\n") == 1
        line = next(ln for ln in query.splitlines() if ln.startswith("AngloBot's last message was:"))
        assert json.loads(line.split(": ", 1)[1]) == history[0]["content"]

    def test_a_bad_answer_is_tried_a_second_time(self, monkeypatch):
        """Uma resposta que não é JSON leva a uma segunda chamada ao modelo, e a boa é aceite."""
        seen = []
        good_json = '{"suggestions": %s}' % str(GOOD).replace("'", '"')
        monkeypatch.setattr(chat, "_call_llm", self._fake_llm(["not json at all", good_json], seen))
        assert chat.free_talk_suggested_replies_generate(history=HISTORY) == GOOD
        assert len(seen) == 2

    def test_two_failures_show_no_suggestions_at_all(self, monkeypatch):
        """Se as duas chamadas falharem, não se mostra sugestão nenhuma."""
        seen = []
        monkeypatch.setattr(chat, "_call_llm", self._fake_llm(["not json", '{"suggestions": ["a"]}'], seen))
        # Sem sugestões utilizáveis a lista vem vazia: não há frases genéricas
        # a preencher o lugar.
        assert chat.free_talk_suggested_replies_generate(history=HISTORY) == []
        assert len(seen) == 2

    def test_there_are_no_fallback_phrases_left(self):
        """Não existe lista de sugestões de recurso; a lista de temas de recurso existe."""
        assert not hasattr(chat, "FALLBACK_SUGGESTIONS")
        # Os temas têm lista de recurso: um tema genérico serve para começar
        # uma conversa, ao contrário de uma resposta genérica a uma pergunta
        # concreta.
        assert chat.FALLBACK_TOPICS
