"""
tests/services/test_lesson_area_feedback.py

O motor que nomeia as áreas de um step de lição e de um exercício do banco
(api/services/ai/engines/lesson_area_feedback.py): o que ele aceita da resposta
do modelo e o que deita fora.

Sem BD e sem Ollama: a chamada ao modelo é substituída, e o que se verifica é o
que sai daqui para cada resposta possível.
"""
import json

import pytest

from api.services.ai.engines import lesson_area_feedback as module

ITEMS = [
    {"exercise_type": "gap_multiple_choice", "stem": "She [[1]] to work.",
     "correct_answer": "goes", "user_answer": "go", "is_correct": False, "passage": ""},
]
VAZIO = {"strong": [], "to_work_on": []}


def _responder(monkeypatch, content):
    """Faz o modelo responder com `content`, tal e qual."""
    monkeypatch.setattr(
        module, "ollama_chat",
        lambda **kwargs: {"message": {"content": content}},
    )


def _rebentar(monkeypatch, exc):
    """Faz a chamada ao modelo levantar `exc`."""
    def _boom(**kwargs):
        raise exc

    monkeypatch.setattr(module, "ollama_chat", _boom)


class LessonAreaFeedbackTests:
    """O que o motor devolve para cada resposta do modelo."""

    def test_devolve_as_areas_que_estao_nas_listas_do_nivel(self, monkeypatch):
        """Os nomes reconhecidos passam, com a grafia oficial da lista."""
        _responder(monkeypatch, json.dumps({
            "strong": ["SECOND CONDITIONAL"], "to_work_on": ["present perfect continuous"],
        }))

        judged = module.evaluate_lesson_area_feedback(level="B1", item_contexts=ITEMS)

        assert judged == {
            "strong": ["second conditional"], "to_work_on": ["present perfect continuous"],
        }

    def test_nomes_fora_das_listas_saem(self, monkeypatch):
        """Uma categoria que o modelo inventou não chega ao aluno."""
        _responder(monkeypatch, json.dumps({
            "strong": ["Jedi mind tricks"], "to_work_on": ["second conditional"],
        }))

        judged = module.evaluate_lesson_area_feedback(level="B1", item_contexts=ITEMS)

        assert judged == {"strong": [], "to_work_on": ["second conditional"]}

    def test_a_mesma_area_dos_dois_lados_sai_das_duas(self, monkeypatch):
        """A contradição diz que o modelo não decidiu: a área não aparece."""
        _responder(monkeypatch, json.dumps({
            "strong": ["second conditional"], "to_work_on": ["second conditional"],
        }))

        assert module.evaluate_lesson_area_feedback(level="B1", item_contexts=ITEMS) == VAZIO

    def test_corta_em_max_areas_de_cada_lado(self, monkeypatch):
        """Mais do que MAX_AREAS nomes num lado: ficam os primeiros."""
        _responder(monkeypatch, json.dumps({
            "strong": [
                "second conditional", "present perfect continuous",
                "past perfect (basic)",
            ],
            "to_work_on": [],
        }))

        judged = module.evaluate_lesson_area_feedback(level="B1", item_contexts=ITEMS)

        assert len(judged["strong"]) == module.MAX_AREAS

    @pytest.mark.parametrize("content", [
        '["second conditional"]',
        "42",
        '"second conditional"',
        "null",
    ])
    def test_json_valido_que_nao_e_objecto_da_vazio(self, monkeypatch, content):
        """
        O modelo responder com uma lista (ou um número, ou null) é JSON válido
        mas não tem as duas chaves: dá o mesmo que JSON partido, e não uma
        excepção — o fim do step e a correcção do exercício não podem depender
        da forma da resposta.
        """
        _responder(monkeypatch, content)

        assert module.evaluate_lesson_area_feedback(level="B1", item_contexts=ITEMS) == VAZIO

    def test_json_partido_da_vazio(self, monkeypatch):
        """Texto que não é JSON nenhum dá as duas listas vazias."""
        _responder(monkeypatch, "Well done! You handled conditionals nicely.")

        assert module.evaluate_lesson_area_feedback(level="B1", item_contexts=ITEMS) == VAZIO

    def test_falha_do_modelo_da_vazio(self, monkeypatch):
        """Sem Ollama, o motor cala-se em vez de levantar excepção."""
        _rebentar(monkeypatch, RuntimeError("ollama down"))

        assert module.evaluate_lesson_area_feedback(level="B1", item_contexts=ITEMS) == VAZIO

    def test_sem_itens_nao_pergunta_ao_modelo(self, monkeypatch):
        """Sem itens corrigidos não há nada para julgar."""
        _rebentar(monkeypatch, AssertionError("não devia ter sido chamado"))

        assert module.evaluate_lesson_area_feedback(level="B1", item_contexts=[]) == VAZIO

    def test_nivel_desconhecido_nao_pergunta_ao_modelo(self, monkeypatch):
        """Sem listas para o nível não há lista fechada por onde escolher."""
        _rebentar(monkeypatch, AssertionError("não devia ter sido chamado"))

        assert module.evaluate_lesson_area_feedback(level="Z9", item_contexts=ITEMS) == VAZIO
