"""
tests/services/test_practice_area_feedback.py

O juízo por área de um exercício do banco do Practice
(api/services/practice/area_feedback.py): que itens são montados a partir das
perguntas e dos resultados da correcção, e quando é que não há juízo nenhum.

Sem BD e sem modelo: o motor das áreas é substituído, e o que se verifica é o
que lhe chega e o que sai daqui.
"""
from types import SimpleNamespace

from api.services.practice import area_feedback as module

JUDGED = {"strong": ["Present simple"], "to_work_on": ["Adverbs of frequency"]}


def _exercise(content, *, level="B1"):
    """Um exercício do banco com o conteúdo dado, no nível pedido."""
    return SimpleNamespace(
        id=9, exercise_type="gap_multiple_choice", content=content,
        unit=SimpleNamespace(code="B1_U1", level=SimpleNamespace(code=level) if level else None),
    )


def _install(monkeypatch, judged=None):
    """Substitui o motor das áreas e devolve a lista das chamadas que levou."""
    calls: list[dict] = []

    def _fake(*, level, item_contexts):
        calls.append({"level": level, "item_contexts": item_contexts})
        return judged if judged is not None else dict(JUDGED)

    monkeypatch.setattr(module, "evaluate_lesson_area_feedback", _fake)
    return calls


class PracticeAreaFeedbackTests:
    """O que o motor recebe e o que o Practice devolve."""

    def test_monta_um_item_por_pergunta_corrigida(self, monkeypatch):
        """Cada resultado vira um item com o enunciado, a resposta certa e a do aluno."""
        calls = _install(monkeypatch)
        exercise = _exercise({
            "topic": "Present simple",
            "questions": [
                {"number": 1, "stem": "She [[1]] to work.", "answer": "B", "options": {"A": "go", "B": "goes"}},
                {"number": 2, "stem": "They [[2]] late.", "answer": "A", "options": {"A": "are", "B": "is"}},
            ],
        })
        results = [
            {"number": 1, "correct": False, "given": "A"},
            {"number": 2, "correct": True, "given": "A"},
        ]

        judged = module.practice_area_feedback(exercise=exercise, results=results)

        assert judged == JUDGED
        assert calls[0]["level"] == "B1"
        items = calls[0]["item_contexts"]
        assert len(items) == 2
        assert items[0]["stem"] == "She [[1]] to work."
        assert items[0]["is_correct"] is False
        assert items[0]["user_answer"] == "A"
        assert items[1]["is_correct"] is True

    def test_conta_as_perguntas_de_todas_as_partes(self, monkeypatch):
        """
        Num exercício com partes as perguntas continuam todas em `questions`,
        cada uma com o índice da sua parte: contam todas, porque o exercício
        ainda é um só.
        """
        calls = _install(monkeypatch)
        exercise = _exercise({
            "topic": "An article",
            "parts": [{"instructions": "Choose the best answer"}, {"instructions": "Match the headings"}],
            "questions": [
                {"number": 1, "part": 0, "stem": "What does the writer say?", "answer": "A",
                 "options": {"A": "One", "B": "Two"}},
                {"number": 2, "part": 1, "stem": "Paragraph 2", "answer": "B",
                 "options": {"A": "One", "B": "Two"}},
            ],
        })
        results = [{"number": 1, "correct": True, "given": "A"}, {"number": 2, "correct": False, "given": "A"}]

        module.practice_area_feedback(exercise=exercise, results=results)

        assert [item["stem"] for item in calls[0]["item_contexts"]] == [
            "What does the writer say?", "Paragraph 2",
        ]

    def test_resultados_sem_pergunta_sao_ignorados(self, monkeypatch):
        """Um resultado cujo número não existe no conteúdo não entra no prompt."""
        calls = _install(monkeypatch)
        exercise = _exercise({"questions": [{"number": 1, "stem": "She [[1]] to work.", "answer": "B"}]})

        module.practice_area_feedback(
            exercise=exercise,
            results=[{"number": 1, "correct": True, "given": "B"}, {"number": 7, "correct": False, "given": "A"}],
        )

        assert len(calls[0]["item_contexts"]) == 1

    def test_sem_nivel_nao_pergunta_ao_modelo(self, monkeypatch):
        """Sem nível não há listas de áreas por onde escolher: nem se pergunta."""
        calls = _install(monkeypatch)
        exercise = _exercise({"questions": [{"number": 1, "stem": "x", "answer": "A"}]}, level=None)

        assert module.practice_area_feedback(
            exercise=exercise, results=[{"number": 1, "correct": True, "given": "A"}],
        ) is None
        assert calls == []

    def test_sem_itens_nao_pergunta_ao_modelo(self, monkeypatch):
        """Um exercício sem perguntas corrigidas não dá juízo nenhum."""
        calls = _install(monkeypatch)

        assert module.practice_area_feedback(exercise=_exercise({"questions": []}), results=[]) is None
        assert calls == []

    def test_duas_listas_vazias_dao_none(self, monkeypatch):
        """
        Sem padrão nenhum, o motor devolve as duas listas vazias e o modal fica
        sem secção de áreas — não é erro, é o desfecho normal.
        """
        _install(monkeypatch, judged={"strong": [], "to_work_on": []})
        exercise = _exercise({"questions": [{"number": 1, "stem": "x", "answer": "A"}]})

        assert module.practice_area_feedback(
            exercise=exercise, results=[{"number": 1, "correct": True, "given": "A"}],
        ) is None
