"""
tests/services/test_lesson_attempts.py

As tentativas de um step de lição concluído (services/user/learning_attempts.py:
lesson_attempts_record) — BD real (Postgres, via pytest-django). O motor chama
esta função uma vez, na transacção que marca o step concluído
(services/lesson/script/service.py).
"""
import pytest

from api.models import LearningAttempt
from api.services.user.learning_attempts import lesson_attempts_record


@pytest.mark.django_db
class LessonAttemptsRecordTests:
    """O registo das tentativas de um step de lição concluído."""
    def test_uma_tentativa_por_exercicio_com_os_acertos_da_primeira(self, verified_user, curriculum_unit):
        """
        Grava uma LearningAttempt por exercício, com a chave "lesson:<step>:<exercício>", o tipo de item tirado
        do step, os acertos e o total da primeira tentativa, a origem "verified", e correct=True só quando
        acertou tudo.
        """
        scores = {"ex_be": {"correct": 3, "total": 5}, "ex_have": {"correct": 4, "total": 4}}
        count = lesson_attempts_record(
            user=verified_user, unit=curriculum_unit, variant="UK", step="grammar_in_context", scores=scores,
        )
        assert count == 2
        rows = {row.item_key: row for row in LearningAttempt.objects.filter(user=verified_user)}
        assert set(rows) == {"lesson:grammar_in_context:ex_be", "lesson:grammar_in_context:ex_have"}
        be = rows["lesson:grammar_in_context:ex_be"]
        assert (be.item_type, be.score, be.max_score, be.correct, be.source) == ("grammar", 3, 5, False, "verified")
        assert be.unit_code == "a1-u1" and be.level == "A1" and be.variant == "UK"
        assert rows["lesson:grammar_in_context:ex_have"].correct is True

    def test_a_introduction_nao_grava(self, verified_user, curriculum_unit):
        """A Introduction não tem exercícios contáveis: não grava nenhuma tentativa."""
        count = lesson_attempts_record(
            user=verified_user, unit=curriculum_unit, variant="UK", step="lesson_intro",
            scores={"see": {"correct": 1, "total": 2}},
        )
        assert count == 0
        assert not LearningAttempt.objects.exists()

    def test_ignora_pontuacoes_sem_total(self, verified_user, curriculum_unit):
        """Pontuações com total zero ou que não são um objecto são ignoradas."""
        count = lesson_attempts_record(
            user=verified_user, unit=curriculum_unit, variant="UK", step="vocabulary",
            scores={"a": {"correct": 0, "total": 0}, "b": "x"},
        )
        assert count == 0
