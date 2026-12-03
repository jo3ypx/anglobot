"""
api/models/curriculum/curriculum.py

Estrutura do currículo: CurriculumLevel (nível CEFR) e CurriculumUnit (unidade
dentro de um nível). São a espinha do roadmap e a chave a que se ligam as
lições, as fichas de referência, os exercícios do Practice e os do Progress
Check.
"""
from django.db import models

from ..base import BaseModel


class CurriculumLevel(BaseModel):
    """Nível do currículo (A1 a C2), com a ordem CEFR usada em todo o roadmap."""

    # Código do nível ("A1", "B2", ...); único.
    code = models.CharField(max_length=10, unique=True)
    # Título apresentado ao aluno.
    title = models.CharField(max_length=150)
    # Descrição livre do nível.
    description = models.TextField(blank=True)
    # Posição na escala CEFR (1 = A1); define a ordenação por omissão.
    cefr_order = models.PositiveIntegerField(default=1)
    # Dados livres do nível, importados das fixtures.
    data = models.JSONField(default=dict, blank=True)
    # False esconde o nível do roadmap sem apagar a linha.
    active = models.BooleanField(default=True)

    class Meta:
        """Ordenação por escala CEFR e nomes apresentados no admin."""

        ordering = ["cefr_order", "code"]
        verbose_name = "Curriculum Level"
        verbose_name_plural = "Curriculum Levels"

    def __str__(self):
        """Identificação da linha no admin: código e título."""
        return f"{self.code} — {self.title}"


class CurriculumUnit(BaseModel):
    """Unidade de um nível, com a ordem em que aparece no roadmap desse nível."""

    # Nível a que a unidade pertence; apagar o nível apaga as unidades.
    level = models.ForeignKey(
        CurriculumLevel,
        on_delete=models.CASCADE,
        related_name="units",
    )
    # Código da unidade ("A1_U1"); único em toda a tabela.
    code = models.CharField(max_length=50, unique=True)
    # Título apresentado ao aluno.
    title = models.CharField(max_length=255)
    # Tema da unidade, usado nas sugestões e nas pesquisas por tópico.
    topic = models.CharField(max_length=255, blank=True)
    # Posição da unidade dentro do nível; única por nível (unique_together).
    order = models.PositiveIntegerField(default=1)
    # Dados livres da unidade, importados das fixtures.
    data = models.JSONField(default=dict, blank=True)
    # False esconde a unidade do roadmap sem apagar a linha.
    active = models.BooleanField(default=True)

    class Meta:
        """Ordenação pelo nível e pela posição, unicidade de (nível, posição) e índices de consulta."""

        ordering = ["level__cefr_order", "order"]
        unique_together = ("level", "order")
        indexes = [
            models.Index(fields=["level", "order"]),
            models.Index(fields=["code"]),
            models.Index(fields=["topic"]),
        ]
        verbose_name = "Curriculum Unit"
        verbose_name_plural = "Curriculum Units"

    def __str__(self):
        """Identificação da linha no admin: código e título."""
        return f"{self.code} — {self.title}"
