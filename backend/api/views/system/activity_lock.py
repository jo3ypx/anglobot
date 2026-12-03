"""
api/views/system/activity_lock.py

As três rotas do ferrolho de actividade de uma conta: pedir, renovar e largar
(services/system/activity_lock.py).

IsAuthenticated nas três: o ferrolho é por conta, e a conta vem do token. O
teste de nivelamento corre antes de haver conta e por isso não passa por aqui —
dois separadores no nivelamento são travados pelo ferrolho do browser e pelo
conflito de onboarding (frontend: lib/onboardingLock.ts).
"""
from __future__ import annotations

from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from ...serializers.system.activity_lock import ClaimActivityLockSerializer, HolderOnlySerializer
from ...services.system.activity_lock import (
    activity_lock_claim,
    activity_lock_heartbeat,
    activity_lock_release,
)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def claim_activity_lock_view(request):
    """
    Pede o ferrolho da conta (POST /api/activity/claim/).

    Devolve 200 nos dois casos: `held` diz se ficou com ele, e quando não
    ficou vem a `activity` que está aberta, para o ecrã dizer qual é. Não é
    409 porque não é erro do pedido — é a resposta à pergunta.
    """
    serializer = ClaimActivityLockSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    return Response(activity_lock_claim(user=request.user, **serializer.validated_data))


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def heartbeat_activity_lock_view(request):
    """
    Renova o ferrolho deste separador (POST /api/activity/heartbeat/).

    `held` falso quer dizer que a linha já não é dele e que a actividade tem de
    fechar deste lado.
    """
    serializer = HolderOnlySerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    return Response(activity_lock_heartbeat(user=request.user, **serializer.validated_data))


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def release_activity_lock_view(request):
    """Larga o ferrolho deste separador (POST /api/activity/release/)."""
    serializer = HolderOnlySerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    activity_lock_release(user=request.user, **serializer.validated_data)
    return Response({"released": True})
