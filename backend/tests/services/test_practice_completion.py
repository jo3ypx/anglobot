"""
tests/services/test_practice_completion.py

O momento em que um exercício do banco do Practice fica concluído, em
api/services/practice/practice_bank.py:practice_bank_lesson_turn. Sem BD: os
modelos e o motor da fala são substituídos por objectos de teste.

A regra fixada aqui é uma só: a conclusão é escrita na fase "after_check" — o
fim do exercício, quando o bot o fecha com o feedback — e em mais nenhuma. Quem
responde, vê a correcção e sai antes disso deixa a tentativa que a correcção
grava e nenhuma conclusão, por isso o exercício continua por fazer na grelha,
na rotação e nas sugestões.
"""
from types import SimpleNamespace

import pytest

from api.core.exceptions import ApplicationError
from api.services.practice import practice_bank as bank_service

# Conteúdo mínimo: o que entra no prompt não é o que estes testes verificam.
CONTENT = {"topic": "Common adjectives", "questions": [{"number": 1, "answer": "B"}]}


def _bank_exercise():
    """Um exercício de vocabulário do B1, na edição britânica."""
    return SimpleNamespace(
        id=9, variant="UK", skill="vocabulary", exercise_type="gap_multiple_choice",
        content=CONTENT, unit=SimpleNamespace(code="B1_U1", level=SimpleNamespace(code="B1")),
    )


class _FakeExerciseQuery:
    """Consulta falsa de PracticeExercise: só encontra o exercício dado."""

    def __init__(self, exercise):
        """Guarda o exercício que esta consulta conhece."""
        self.exercise = exercise

    def select_related(self, *args):
        """Devolve a própria consulta."""
        return self

    def filter(self, **kwargs):
        """Um resultado quando o identificador e a edição batem, e vazio caso contrário."""
        match = (
            self.exercise is not None
            and kwargs.get("id") == self.exercise.id
            and kwargs.get("variant") == self.exercise.variant
        )
        return SimpleNamespace(first=lambda: self.exercise if match else None)


def _install(monkeypatch, *, exercise=None, unlocked=("B1_U1",), reply="Well done."):
    """
    Substitui o modelo do exercício, o desbloqueio, o motor da fala e a escrita
    da conclusão. Devolve a lista das conclusões escritas.
    """
    written: list[dict] = []
    exercise = exercise if exercise is not None else _bank_exercise()

    # A aula é uma conversa: o serviço confirma que a conta não está bloqueada.
    # Aqui não há base de dados, e o que se testa é a conclusão.
    monkeypatch.setattr(bank_service, "assert_chat_not_blocked", lambda **kwargs: None)
    monkeypatch.setattr(bank_service, "moderate_chat", lambda **kwargs: None)
    monkeypatch.setattr(bank_service, "PracticeExercise", SimpleNamespace(objects=_FakeExerciseQuery(exercise)))
    monkeypatch.setattr(bank_service, "unlocked_unit_codes", lambda **kwargs: list(unlocked))
    monkeypatch.setattr(
        bank_service, "lesson_turn",
        lambda **kwargs: {"stage": kwargs["stage"], "reply": reply, "model_failed": False},
    )
    monkeypatch.setattr(
        bank_service, "PracticeCompletion",
        SimpleNamespace(objects=SimpleNamespace(
            create=lambda **kwargs: written.append(kwargs),
        )),
    )
    return written


class PracticeCompletionTests:
    """Quando a conclusão é escrita e quando não é."""

    def test_a_fase_do_feedback_escreve_a_conclusao(self, monkeypatch):
        """No "after_check" fica uma conclusão, com o aluno e o exercício."""
        exercise = _bank_exercise()
        written = _install(monkeypatch, exercise=exercise)

        result = bank_service.practice_bank_lesson_turn(
            user="u", exercise_id=9, variant="UK", stage="after_check",
            score={"correct": 5, "total": 7},
        )

        assert result["exercise_id"] == 9
        assert written == [{"user": "u", "exercise": exercise}]

    def test_as_outras_fases_nao_escrevem_nada(self, monkeypatch):
        """Abrir o exercício ou falar com o bot a meio não o conclui."""
        for stage in ("open", "message"):
            written = _install(monkeypatch)
            bank_service.practice_bank_lesson_turn(
                user="u", exercise_id=9, variant="UK", stage=stage, message="what does ugly mean?",
            )
            assert written == []

    def test_o_modelo_falhado_nao_impede_a_conclusao(self, monkeypatch):
        """
        Com o modelo em baixo a fala é a frase fixa de recurso e o exercício
        fecha na mesma: a conclusão do aluno não depende do Ollama responder.
        """
        written = _install(monkeypatch)
        monkeypatch.setattr(
            bank_service, "lesson_turn",
            lambda **kwargs: {"stage": kwargs["stage"], "reply": "That's the end of this exercise.",
                              "model_failed": True},
        )

        bank_service.practice_bank_lesson_turn(user="u", exercise_id=9, variant="UK", stage="after_check")

        assert len(written) == 1

    def test_fase_desconhecida_nao_escreve_conclusao(self, monkeypatch):
        """Uma fase que não existe dá erro e não conclui nada."""
        written = _install(monkeypatch)

        def _raise(**kwargs):
            raise ValueError("unknown lesson stage 'grading'")

        monkeypatch.setattr(bank_service, "lesson_turn", _raise)

        with pytest.raises(ApplicationError) as error:
            bank_service.practice_bank_lesson_turn(user="u", exercise_id=9, variant="UK", stage="grading")

        assert error.value.code == "practice_stage_not_found"
        assert written == []

    def test_exercicio_bloqueado_nao_escreve_conclusao(self, monkeypatch):
        """Um exercício de uma unidade ainda bloqueada dá 404 e não conclui nada."""
        written = _install(monkeypatch, unlocked=("B2_U1",))

        with pytest.raises(ApplicationError) as error:
            bank_service.practice_bank_lesson_turn(user="u", exercise_id=9, variant="UK", stage="after_check")

        assert error.value.extra["status"] == 404
        assert written == []
