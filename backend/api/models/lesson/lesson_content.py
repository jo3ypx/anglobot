"""
api/models/lesson/lesson_content.py — LessonStepContent

Conteúdo curado de um step de lição: um registo por (unit, variant, step),
importado por load_lessons a partir de
fixtures/dashboard/roadmap/lesson/<NÍVEL>/<variante>/unit_<N>/<step>.json.

Não tem partes nem opções sorteadas (ao contrário de ProgressCheckExercise e
ExamExercise): uma lição mostra sempre o mesmo conteúdo.

`step` é texto livre, sem choices, porque níveis diferentes podem ter steps
diferentes. `content` guarda o JSON do ficheiro tal como está, com os caminhos
de media prefixados. Só são aceites guiões com "engine": 2
(services/lesson/script/); o load_lessons recusa os restantes.
"""
from __future__ import annotations

from django.db import models

from ..base import BaseModel
from ..curriculum.curriculum import CurriculumUnit

# A ordem pedagógica dos steps de uma unidade, e a única cópia dela no
# servidor. Vive ao lado do modelo do step porque é o que o `step` deste
# modelo ordena, e porque os modelos não importam de ninguém: quem precisa da
# ordem importa-a daqui sem risco de import circular.
#
# Era cinco cópias, uma por ficheiro que a usa, cada uma a nomear as outras
# quatro num comentário. Os quatro do servidor passaram a importar esta:
# LESSON_STEPS em selectors/curriculum/curriculum.py, CANONICAL_STEP_ORDER em
# selectors/user/progress.py e em management/commands/load_lessons.py, e
# STEP_ORDER em selectors/analytics.py — os nomes ficaram, porque cada um diz
# o que a ordem faz no seu sítio.
#
# **A quinta fica fora, e tem de ficar:** o LESSON_STEPS de
# frontend/src/hooks/chat/lesson/lessonSteps.ts corre no browser e não tem
# como importar do servidor. É uma cópia declarada, prendida pelo seu próprio
# teste (frontend/src/tests/lessonSteps.test.ts), e mudar a ordem é mudar os
# dois sítios.
#
# Um step fora desta lista não é erro: o `step` é texto livre e níveis
# diferentes podem ter steps diferentes. Quem ordena põe os desconhecidos no
# fim (management/commands/load_lessons.py:_order_steps).
LESSON_STEP_ORDER = (
    "lesson_intro", "vocabulary", "grammar_in_context",
    "reading", "listening", "speaking", "writing",
)


class LessonStepContent(BaseModel):
    """Guião de um step de lição numa unidade e variante."""

    # Unidade a que o step pertence.
    unit = models.ForeignKey(
        CurriculumUnit,
        on_delete=models.CASCADE,
        related_name="lesson_step_contents",
    )
    # Variante de inglês do guião.
    variant = models.CharField(
        max_length=10,
        default="UK",
        db_index=True,
        help_text="English variant (UK / US).",
    )
    # Nome do step dentro da unidade.
    step = models.CharField(
        max_length=50,
        db_index=True,
        help_text=(
            "Nome do step (ex: 'lesson_intro', 'vocabulary', "
            "'grammar_in_context', 'reading', 'listening', 'speaking', "
            "'writing'). Texto livre: níveis diferentes podem ter steps "
            "diferentes."
        ),
    )
    # Guião do step, lido por services/lesson/script/.
    content = models.JSONField(
        default=dict,
        help_text=(
            "Guião do step (<step>.json, \"engine\": 2), com os caminhos "
            "de media prefixados. Lido por services/lesson/script/."
        ),
    )
    # False esconde o step sem apagar a linha.
    active = models.BooleanField(default=True, db_index=True)

    class Meta:
        """Um guião por (unidade, variante, step), com índices de consulta."""

        unique_together = ("unit", "variant", "step")
        ordering = ["unit", "variant", "step"]
        indexes = [
            models.Index(fields=["unit", "variant"]),
            models.Index(fields=["unit", "variant", "step"]),
        ]
        verbose_name = "Lesson Step Content"
        verbose_name_plural = "Lesson Step Contents"

    def __str__(self):
        """Identificação da linha no admin: unidade, variante e step."""
        return f"{self.unit.code} {self.variant} — {self.step}"
