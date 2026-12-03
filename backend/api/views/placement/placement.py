"""api/views/placement/placement.py — Placement test"""
from __future__ import annotations
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from ...services.placement.placement_session import (
    placement_abandon,
    placement_start,
    placement_submit_answer,
    placement_time_up,
)
from ...serializers.placement.placement import AbandonPlacementSerializer, SubmitPlacementAnswerSerializer


@api_view(["POST"])
@permission_classes([AllowAny])
def start_placement_view(request):
    """Começa o teste de nivelamento e devolve a primeira pergunta (POST /api/placement/start/)."""
    result = placement_start()
    return Response(result)


@api_view(["POST"])
@permission_classes([AllowAny])
def abandon_placement_view(request):
    """
    Regista o abandono de uma sessão de Placement em curso (troca de
    separador, saída de fullscreen, fecho da página — despoletado por
    useAssessmentGuard.ts no frontend). AllowAny, mesmo padrão das
    outras views deste ficheiro: o Placement é anónimo por desenho, sem
    utilizador associado a nenhuma sessão.
    """
    serializer = AbandonPlacementSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    placement_abandon(session_id=serializer.validated_data["session_id"])
    return Response({"status": "abandoned"})


@api_view(["POST"])
@permission_classes([AllowAny])
def time_up_placement_view(request):
    """
    Fecha um Placement cujo tempo acabou e grava o resultado agregado
    (services/placement/placement_session.py:placement_time_up). AllowAny,
    como o resto do ficheiro. Reaproveita o serializer do abandono: o corpo é
    o mesmo, só o session_id.
    """
    serializer = AbandonPlacementSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    return Response(placement_time_up(session_id=serializer.validated_data["session_id"]))


@api_view(["POST"])
@permission_classes([AllowAny])
def submit_placement_answer_view(request):
    """
    Avalia uma resposta e avança o CAT. O PlacementAttempt eventualmente
    criado no fim do teste (ver services/placement/placement_session.py)
    é deliberadamente anónimo — não passa request.user.
    """
    serializer = SubmitPlacementAnswerSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data

    result = placement_submit_answer(
        session_id=data["session_id"],
        question_id=data["question_id"],
        answer=data["answer"],
    )

    return Response(result)
