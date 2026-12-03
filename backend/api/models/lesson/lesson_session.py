"""
api/models/lesson/lesson_session.py — LessonStepSession

Estado de um aluno num step de lição conduzido pelo código
(services/lesson/script/): em que bloco do guião está, o que já apareceu na
conversa, as pontuações dos exercícios e os factos que o aluno deu (o país,
a nacionalidade). Um registo por (user, unit, variant, step).

Guardar o estado no servidor é o que permite retomar o step depois de um
refresh (a conversa volta a aparecer tal como estava) e o que tira ao modelo
a decisão de avançar: `state` só muda por services/lesson/script/engine.py.
A forma de `state` está documentada em engine.new_state.
"""
from __future__ import annotations

from django.conf import settings
from django.db import models

from ..base import BaseModel
from ..curriculum.curriculum import CurriculumUnit


class LessonStepSession(BaseModel):
    """Estado de um aluno num step de lição: um registo por (aluno, unidade, variante, step)."""

    # Aluno a quem o estado pertence.
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="lesson_step_sessions",
    )
    # Unidade da lição.
    unit = models.ForeignKey(
        CurriculumUnit,
        on_delete=models.CASCADE,
        related_name="lesson_step_sessions",
    )
    # Variante de inglês da lição.
    variant = models.CharField(max_length=10, default="UK")
    # Step dentro da unidade.
    step = models.CharField(max_length=50)
    # Estado do guião: bloco actual, conversa já produzida, pontuações e factos
    # dados pelo aluno. A forma está descrita em
    # services/lesson/script/engine.py:new_state e só esse módulo a altera.
    state = models.JSONField(default=dict)
    # True quando o step chega ao fim do guião.
    completed = models.BooleanField(default=False)

    class Meta:
        """Um estado por (aluno, unidade, variante, step)."""

        unique_together = ("user", "unit", "variant", "step")
        verbose_name = "Lesson Step Session"
        verbose_name_plural = "Lesson Step Sessions"

    def __str__(self):
        """Identificação da linha no admin: aluno, unidade, variante e step."""
        return f"{self.user_id} — {self.unit.code} {self.variant} {self.step}"
