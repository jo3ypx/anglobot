"""
api/models/practice/practice_completion.py — PracticeCompletion

Marca que um exercício do banco do Practice foi levado até ao fim: o aluno
respondeu, viu a correcção do código e o bot fechou o exercício com o feedback
(services/practice/practice_bank.py:practice_bank_lesson_turn, fase
"after_check").

Porque não um campo em LearningAttempt: a tentativa é escrita na 1.ª correcção
e é um registo imutável no tempo (services/user/learning_attempts.py). A
conclusão vem depois dela e pode nunca vir — quem corrige e fecha o chat a meio
não concluiu nada. São dois factos em momentos diferentes, e por isso duas
linhas.

É esta linha, e não a tentativa, que diz "feito". Lêem-na a grelha do skill e a
rotação do banco (selectors/practice/practice_bank.py) e as sugestões
(selectors/practice/suggestions.py): um exercício corrigido e abandonado conta
como por fazer, volta a ser oferecido pela rotação e não entra no "Sugerido
para ti".

Acumula, como os outros registos de aprendizagem: refazer um exercício já
concluído escreve outra linha, e é a mais recente que a rotação lê.
"""
from __future__ import annotations

from django.conf import settings
from django.db import models

from ..base import CreatedAtModel
from .practice_exercise import PracticeExercise


class PracticeCompletion(CreatedAtModel):
    """Um exercício do banco do Practice levado até ao fim por um aluno."""

    # Aluno que concluiu o exercício.
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="practice_completions",
    )
    # Exercício concluído. CASCADE: apagado o exercício, a conclusão dele não
    # diz nada a ninguém — ao contrário de LearningAttempt, que guarda o
    # desempenho e por isso sobrevive à unidade com unit_code em texto.
    exercise = models.ForeignKey(
        PracticeExercise,
        on_delete=models.CASCADE,
        related_name="completions",
    )

    class Meta:
        """Da mais recente para a mais antiga, com índice para a rotação."""

        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user", "exercise"], name="api_praccompl_user_ex_idx"),
        ]
        verbose_name = "Practice Completion"
        verbose_name_plural = "Practice Completions"

    def __str__(self):
        """Identificação da linha no admin: aluno e exercício."""
        return f"{self.user_id} — exercise {self.exercise_id}"
