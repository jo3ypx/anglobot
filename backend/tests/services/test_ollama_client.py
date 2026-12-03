"""
tests/services/test_ollama_client.py

Testes de api/services/ai/engines/ollama_client.py e da forma como o chat e o
diálogo do Speaking do exame montam as mensagens, sem Ollama (cliente
simulado) e sem BD:
- ollama_chat usa o modelo e o num_ctx da app e só pede JSON quando indicado;
- ollama_text devolve o texto da resposta, não a resposta inteira;
- o uso de tokens fica no log, com aviso perto do limite do contexto;
- a mensagem actual do aluno chega ao modelo uma só vez;
- nenhum serviço chama ollama.chat directamente.
"""
import ast
import logging
import sys
import types
from contextlib import contextmanager
from pathlib import Path

from api.services.ai.engines import ollama_client
from api.services.ai.engines.ollama_client import AngloBotService, ollama_chat, ollama_text

# A raiz do pacote api/, percorrida à procura de chamadas directas ao ollama.
API_DIR = Path(__file__).resolve().parents[2] / "api"


@contextmanager
def fake_ollama(prompt_eval_count=120, eval_count=30, content="OK"):
    """Substitui o pacote ollama por um módulo falso que guarda os argumentos de cada chamada."""
    calls = []

    def chat(**kwargs):
        """
        Guarda os argumentos da chamada e devolve uma resposta com as contagens de tokens pedidas.
        """
        calls.append(kwargs)
        return {
            "message": {"role": "assistant", "content": content},
            "prompt_eval_count": prompt_eval_count,
            "eval_count": eval_count,
        }

    module = types.ModuleType("ollama")
    module.chat = chat
    previous = sys.modules.get("ollama")
    sys.modules["ollama"] = module
    try:
        yield calls
    finally:
        if previous is None:
            sys.modules.pop("ollama", None)
        else:
            sys.modules["ollama"] = previous


@contextmanager
def captured_log():
    """Guarda os registos do logger do cliente durante o bloco."""
    records = []

    class Collector(logging.Handler):
        """Handler que guarda cada registo emitido na lista `records`."""
        def emit(self, record):
            """Junta o registo à lista."""
            records.append(record)

    handler = Collector(level=logging.DEBUG)
    logger = logging.getLogger("anglobot.ollama_client")
    previous_level = logger.level
    logger.addHandler(handler)
    logger.setLevel(logging.DEBUG)
    try:
        yield records
    finally:
        logger.removeHandler(handler)
        logger.setLevel(previous_level)


class OllamaChatTests:
    """A chamada `ollama_chat`: argumentos enviados, pedido de JSON e registo do uso de tokens."""
    def test_usa_o_modelo_e_o_contexto_da_app(self):
        """
        A chamada leva o modelo, o `keep_alive` e o `num_ctx` da app, e as opções de temperatura
        dadas.
        """
        with fake_ollama() as calls:
            response = ollama_chat(call="test", messages=[{"role": "user", "content": "Hi"}], temperature=0.3, top_p=0.8)
        assert response["message"]["content"] == "OK"
        assert calls == [{
            "model": AngloBotService.DEFAULT_MODEL,
            "messages": [{"role": "user", "content": "Hi"}],
            "stream": False,
            "keep_alive": AngloBotService.KEEP_ALIVE,
            "options": {"temperature": 0.3, "top_p": 0.8, "num_ctx": AngloBotService.NUM_CTX},
        }]

    def test_so_pede_json_quando_indicado(self):
        """O formato JSON só vai na chamada quando é pedido."""
        with fake_ollama() as calls:
            ollama_chat(call="test", messages=[], temperature=0.1, top_p=0.9, response_format="json")
        assert calls[0]["format"] == "json"

    def test_regista_o_uso_de_tokens(self):
        """
        O registo traz o nome da chamada e as contagens de tokens de entrada e de saída, em nível
        INFO.
        """
        with fake_ollama(prompt_eval_count=500, eval_count=40), captured_log() as records:
            ollama_chat(call="chat:speaking", messages=[{"role": "user", "content": "Hello"}], temperature=0.5, top_p=0.9)
        messages = [record.getMessage() for record in records]
        assert any("call=chat:speaking" in m and "prompt_tokens=500" in m and "output_tokens=40" in m for m in messages)
        assert all(record.levelno == logging.INFO for record in records)

    def test_avisa_perto_do_limite_do_contexto(self):
        """Um prompt perto do limite do contexto acrescenta um registo de aviso ao de informação."""
        near_limit = AngloBotService.NUM_CTX - 1
        assert near_limit >= AngloBotService.NUM_CTX * ollama_client.NEAR_CONTEXT_LIMIT
        with fake_ollama(prompt_eval_count=near_limit), captured_log() as records:
            ollama_chat(call="chat:reading", messages=[], temperature=0.5, top_p=0.9)
        assert [record.levelno for record in records] == [logging.INFO, logging.WARNING]

    def test_resposta_sem_contagens_nao_falha(self):
        """Uma resposta sem contagens de tokens deixa só o registo de informação."""
        with fake_ollama(prompt_eval_count=None, eval_count=None), captured_log() as records:
            ollama_chat(call="test", messages=[], temperature=0.5, top_p=0.9)
        assert [record.levelno for record in records] == [logging.INFO]


class OllamaTextTests:
    """A chamada `ollama_text`: o que devolve e o que passa ao cliente."""
    def test_devolve_o_texto_da_resposta_e_nao_a_resposta_inteira(self):
        """
        Devolve o conteúdo da mensagem sem espaços à volta, e a chamada leva o `num_ctx` da app.
        """
        with fake_ollama(content="  Right, I see.  ") as calls:
            text = ollama_text(call="test", messages=[{"role": "user", "content": "Hi"}], temperature=0.6, top_p=0.9)
        assert text == "Right, I see."
        assert calls[0]["options"]["num_ctx"] == AngloBotService.NUM_CTX

    def test_passa_o_pedido_de_json(self):
        """O pedido de formato JSON chega ao cliente e o texto devolvido é o da resposta."""
        with fake_ollama(content='{"ok": true}') as calls:
            text = ollama_text(call="test", messages=[], temperature=0.0, top_p=1.0, response_format="json")
        assert text == '{"ok": true}'
        assert calls[0]["format"] == "json"

    def test_resposta_sem_texto_devolve_vazio(self):
        """Uma resposta sem conteúdo devolve a cadeia vazia."""
        with fake_ollama(content=None):
            assert ollama_text(call="test", messages=[], temperature=0.5, top_p=0.9) == ""


class RagResponseHistoryTests:
    """
    A montagem das mensagens em `get_rag_response`, a partir do histórico e da mensagem actual.
    """
    def _messages_sent(self, monkeypatch, *, user_query, history):
        """
        As mensagens enviadas ao modelo numa chamada a `get_rag_response` com o prompt de sistema
        substituído.
        """
        monkeypatch.setattr(
            AngloBotService, "build_system_prompt",
            staticmethod(lambda **kwargs: ("SYSTEM", 0.5, 0.9)),
        )
        with fake_ollama() as calls:
            result = AngloBotService.get_rag_response(user_query, history, mode="free-talk")
        assert result["status"] == "success"
        return calls[0]["messages"]

    def test_mensagem_actual_no_fim_do_historico_vai_uma_so_vez(self, monkeypatch):
        """Quando a mensagem actual já é a última do histórico, não é repetida."""
        history = [
            {"role": "assistant", "content": "Hi! How are you?"},
            {"role": "user", "content": "I'm fine, thanks."},
        ]
        messages = self._messages_sent(monkeypatch, user_query="I'm fine, thanks.", history=history)
        assert messages == [
            {"role": "system", "content": "SYSTEM"},
            {"role": "assistant", "content": "Hi! How are you?"},
            {"role": "user", "content": "I'm fine, thanks."},
        ]

    def test_historico_sem_a_mensagem_actual_fica_igual(self, monkeypatch):
        """Quando o histórico não acaba na mensagem actual, ela é acrescentada no fim."""
        history = [
            {"role": "user", "content": "Yes"},
            {"role": "assistant", "content": "Great. Do you like music?"},
        ]
        messages = self._messages_sent(monkeypatch, user_query="Yes", history=history)
        assert messages[1:] == [*history, {"role": "user", "content": "Yes"}]

    def test_ultima_mensagem_do_aluno_diferente_fica(self, monkeypatch):
        """
        Uma última mensagem do aluno diferente da actual fica no histórico e a actual vai a seguir.
        """
        history = [{"role": "user", "content": "Hello"}]
        messages = self._messages_sent(monkeypatch, user_query="Are you there?", history=history)
        assert messages[1:] == [{"role": "user", "content": "Hello"}, {"role": "user", "content": "Are you there?"}]

    def test_nao_altera_a_lista_recebida(self, monkeypatch):
        """A lista de histórico recebida não é alterada."""
        history = [{"role": "user", "content": "Hi"}]
        self._messages_sent(monkeypatch, user_query="Hi", history=history)
        assert history == [{"role": "user", "content": "Hi"}]


class ExamSpeakingDialogueHistoryTests:
    """O histórico enviado pelo diálogo do Speaking do exame."""
    def test_resposta_do_candidato_nao_se_repete_no_historico(self, monkeypatch):
        """A transcrição do candidato vai na mensagem actual e sai do histórico enviado."""
        from api.services.exam import exam

        sent = {}

        def fake_rag_response(user_query, history, **kwargs):
            """Guarda a mensagem actual e o histórico recebidos e devolve uma resposta fixa."""
            sent["user_query"] = user_query
            sent["history"] = history
            return {"answer": "Interesting. Why?", "status": "success"}

        monkeypatch.setattr(AngloBotService, "get_rag_response", staticmethod(fake_rag_response))
        reply = exam.exam_speaking_dialogue_turn(
            transcript="I think the bike is the best option.",
            card_title="Transport",
            history=[
                {"role": "assistant", "content": "What do you think?"},
                {"role": "user", "content": "I think the bike is the best option. "},
            ],
        )
        assert reply == "Interesting. Why?"
        assert sent["history"] == [{"role": "assistant", "content": "What do you think?"}]
        assert "I think the bike is the best option." in sent["user_query"]


class SingleEntryPointTests:
    """O cliente como único ponto de entrada para o Ollama."""
    def test_so_o_cliente_chama_ollama_chat(self):
        """Nenhum ficheiro de `api/` fora do cliente chama `ollama.chat`."""
        callers = []
        for path in API_DIR.rglob("*.py"):
            if "__pycache__" in path.parts or path.name == "ollama_client.py":
                continue
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if (
                    isinstance(node, ast.Call)
                    and isinstance(node.func, ast.Attribute)
                    and node.func.attr == "chat"
                    and isinstance(node.func.value, ast.Name)
                    and node.func.value.id == "ollama"
                ):
                    callers.append(f"{path.relative_to(API_DIR)}:{node.lineno}")
        assert callers == []
