"""
tests/services/test_open_answer_judgement.py

O juízo de uma resposta aberta (services/ai/engines/open_answer_judgement.py).

O que estes testes fixam é a desconfiança no modelo, não o modelo: um Llama de
8B inventa erros em frases correctas, e o preço de um falso positivo é o bot a
corrigir quem escreveu bem. Por isso cada teste aqui é um caso em que o modelo
diz que há erro e o código decide que não sai.

O modelo é substituído em `_ask`, que é o único ponto do módulo que fala com o
Ollama.
"""
import pytest

from api.services.ai.engines import open_answer_judgement as module
from api.services.ai.engines.open_answer_judgement import _rewrite_is_trustworthy, judge_open_answer

QUESTION = "Which way of communicating do you use most, and why?"


def _install(monkeypatch, *replies):
    """
    Substitui `_ask` por respostas fixas, pela ordem em que o módulo pergunta:
    primeiro o juízo, depois a segunda opinião. Devolve a lista das perguntas
    feitas, para se contar quantas foram.
    """
    asked = []
    answers = list(replies)

    def fake_ask(prompt):
        asked.append(prompt)
        return answers.pop(0) if answers else None

    monkeypatch.setattr(module, "_ask", fake_ask)
    return asked


class RewriteIsTrustworthyTests:
    """A reescrita tem de ser a frase do aluno corrigida, não uma frase nova."""

    def test_aceita_uma_correccao_pequena(self):
        assert _rewrite_is_trustworthy("I use messages because is faster", "I use messages because it is faster")

    def test_recusa_uma_frase_nova(self):
        """Poucas palavras em comum: o modelo reescreveu em vez de corrigir."""
        assert not _rewrite_is_trustworthy(
            "I use messages because is faster", "Text messaging suits my daily routine best",
        )

    def test_recusa_conteudo_inventado(self):
        """A reescrita traz mais palavras novas do que uma correcção de forma precisa."""
        assert not _rewrite_is_trustworthy(
            "I use messages", "I use messages every single day at work and at home",
        )

    def test_recusa_uma_reescrita_igual_a_original(self):
        assert not _rewrite_is_trustworthy("I use messages", "I use messages.")

    def test_recusa_texto_vazio(self):
        assert not _rewrite_is_trustworthy("", "I use messages")
        assert not _rewrite_is_trustworthy("I use messages", "")


class JudgeOpenAnswerTests:
    """As três decisões, e os travões a cada uma."""

    def test_devolve_o_juizo_completo(self, monkeypatch):
        asked = _install(
            monkeypatch,
            {"answered": "yes", "gives_reason": True, "error_type": "agreement",
             "fixed": "I use messages because it is faster"},
            {"acceptable": False},
        )
        result = judge_open_answer(
            question=QUESTION, answer="I use messages because is faster", wants_reason=True,
        )
        assert result == {
            "answered": "yes",
            "gave_reason": True,
            "error_type": "agreement",
            "fixed": "I use messages because it is faster",
        }
        assert len(asked) == 2

    def test_a_segunda_opiniao_derruba_o_erro(self, monkeypatch):
        """O modelo aponta um erro e, com a pergunta ao contrário, aceita a frase."""
        _install(
            monkeypatch,
            {"answered": "yes", "gives_reason": True, "error_type": "word_choice",
             "fixed": "I use text messages because it is faster"},
            {"acceptable": True},
        )
        result = judge_open_answer(
            question=QUESTION, answer="I use messages because it is faster", wants_reason=True,
        )
        assert result["error_type"] is None
        assert result["fixed"] is None
        # O resto do juízo fica: só a correcção é que caiu.
        assert result["answered"] == "yes"

    def test_uma_reescrita_de_fora_nao_chega_a_segunda_opiniao(self, monkeypatch):
        """Reescrita que não reaproveita as palavras do aluno: cai sem se perguntar mais nada."""
        asked = _install(
            monkeypatch,
            {"answered": "yes", "gives_reason": True, "error_type": "word_order",
             "fixed": "Text messaging suits my daily routine best"},
        )
        result = judge_open_answer(
            question=QUESTION, answer="I use messages because is faster", wants_reason=True,
        )
        assert result["error_type"] is None
        assert len(asked) == 1

    def test_tipo_de_erro_fora_da_lista_cai(self, monkeypatch):
        _install(
            monkeypatch,
            {"answered": "yes", "gives_reason": True, "error_type": "vibe",
             "fixed": "I use messages because it is faster"},
        )
        result = judge_open_answer(question=QUESTION, answer="I use messages because is faster")
        assert result["error_type"] is None

    def test_answered_fora_dos_valores_fica_por_saber(self, monkeypatch):
        _install(monkeypatch, {"answered": "maybe", "gives_reason": True, "error_type": None, "fixed": None})
        result = judge_open_answer(question=QUESTION, answer="I use messages")
        assert result["answered"] is None

    def test_a_razao_so_se_pergunta_onde_o_momento_a_pede(self, monkeypatch):
        _install(monkeypatch, {"answered": "yes", "gives_reason": False, "error_type": None, "fixed": None})
        result = judge_open_answer(question=QUESTION, answer="I use messages", wants_reason=False)
        assert result["gave_reason"] is None

    def test_modelo_falhado_nao_diz_nada(self, monkeypatch):
        _install(monkeypatch)
        result = judge_open_answer(question=QUESTION, answer="I use messages", wants_reason=True)
        assert result == {"answered": None, "gave_reason": None, "error_type": None, "fixed": None}

    @pytest.mark.parametrize("question,answer", [("", "I use messages"), (QUESTION, "   ")])
    def test_sem_pergunta_ou_sem_resposta_nao_se_pergunta_ao_modelo(self, monkeypatch, question, answer):
        asked = _install(monkeypatch, {"answered": "yes"})
        result = judge_open_answer(question=question, answer=answer)
        assert result["answered"] is None
        assert asked == []
