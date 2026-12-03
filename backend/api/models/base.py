"""
api/models/base.py

Modelos abstractos com os campos de data comuns a vários modelos:

  - BaseModel: created_at e updated_at.
  - CreatedAtModel: só created_at, para modelos que não são alterados depois de
    criados (tokens, sessões de exame, entradas de vocabulário).

Modelos cujas datas têm significado próprio de domínio (ProgressCheckSession
usa started_at/completed_at, PlacementAttempt usa completed_at) não herdam
daqui.
"""
from __future__ import annotations

from django.db import models


class BaseModel(models.Model):
    """Base abstracta com data de criação e data da última alteração."""

    # Data de criação da linha, preenchida uma vez pelo Django.
    created_at = models.DateTimeField(auto_now_add=True)
    # Data da última gravação da linha, actualizada em cada save().
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        """Modelo abstracto: não cria tabela própria."""

        abstract = True


class CreatedAtModel(models.Model):
    """Base abstracta só com a data de criação."""

    # Data de criação da linha, preenchida uma vez pelo Django.
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        """Modelo abstracto: não cria tabela própria."""

        abstract = True
