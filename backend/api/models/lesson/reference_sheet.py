"""
api/models/lesson/reference_sheet.py — ReferenceSheet

Ficha de conteúdo de uma unidade para uma skill (grammar, vocabulary,
speaking, writing): o que a unidade ensina, condensado para o aluno voltar lá
(quadros de gramática com as dicas e os erros típicos, palavras agrupadas,
expressões úteis, regras de escrita). Um registo por (unit, variant, skill).

É uma fonte única: os cartões de ensino das lições (blocos "card" do guião)
são secções destas fichas, e o painel de referência do cartão do Practice
mostra a ficha inteira. Importada por load_lessons a partir de
fixtures/dashboard/roadmap/lesson/<NÍVEL>/<var>/unit_<N>/_sheets/<skill>.json;
a forma de `content` está em services/lesson/script/sheets.py.
"""
from __future__ import annotations

from django.db import models

from ..base import BaseModel
from ..curriculum.curriculum import CurriculumUnit


class ReferenceSheet(BaseModel):
    """Ficha de conteúdo de uma unidade para uma skill."""

    # Skills que podem ter ficha.
    SKILL_CHOICES = [
        ("grammar", "Grammar"),
        ("vocabulary", "Vocabulary"),
        ("speaking", "Speaking"),
        ("writing", "Writing"),
        ("reading", "Reading"),
        ("listening", "Listening"),
    ]

    # Unidade a que a ficha pertence.
    unit = models.ForeignKey(
        CurriculumUnit,
        on_delete=models.CASCADE,
        related_name="reference_sheets",
    )
    # Variante de inglês da ficha.
    variant = models.CharField(max_length=10, default="UK", db_index=True)
    # Skill da ficha (SKILL_CHOICES).
    skill = models.CharField(max_length=20, choices=SKILL_CHOICES)
    # Secções da ficha; a forma está em services/lesson/script/sheets.py.
    content = models.JSONField(default=dict)
    # False esconde a ficha sem apagar a linha.
    active = models.BooleanField(default=True)

    class Meta:
        """Uma ficha por (unidade, variante, skill)."""

        unique_together = ("unit", "variant", "skill")
        ordering = ["unit", "variant", "skill"]
        verbose_name = "Reference Sheet"
        verbose_name_plural = "Reference Sheets"

    def __str__(self):
        """Identificação da linha no admin: unidade, variante e skill."""
        return f"{self.unit.code} {self.variant} — {self.skill}"
