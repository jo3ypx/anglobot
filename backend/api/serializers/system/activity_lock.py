"""
api/serializers/system/activity_lock.py

Corpos dos pedidos do ferrolho de actividade
(services/system/activity_lock.py).

`holder` é o identificador do separador que pede, criado no browser
(frontend: lib/activityLock.ts) e guardado no sessionStorage, que é isolado por
separador. A conta não vem no corpo: é a do token.
"""
from __future__ import annotations

from rest_framework import serializers

from ...models import ActivityLock


class ClaimActivityLockSerializer(serializers.Serializer):
    """Corpo do pedido do ferrolho: que actividade e que separador."""

    # A actividade a abrir; as escolhas são as do modelo.
    activity = serializers.ChoiceField(choices=[c[0] for c in ActivityLock.ACTIVITY_CHOICES])
    # Identificador do separador que pede.
    holder = serializers.CharField(max_length=64)


class HolderOnlySerializer(serializers.Serializer):
    """Corpo do batimento e da libertação: só o separador."""

    # Identificador do separador que renova ou larga.
    holder = serializers.CharField(max_length=64)
