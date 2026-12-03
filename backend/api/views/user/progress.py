"""api/views/user/progress.py — o progresso do aluno, as métricas do perfil e o relógio de estudo."""
from __future__ import annotations
from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import UserRateThrottle
from ...selectors.user.progress import (
    active_variant_get,
    average_accuracy_get,
    milestones_get,
    progress_get,
    time_to_level_up_get,
)
from ...serializers.user.progress import (
    InitUserProgressSerializer,
    MarkResourceSeenSerializer,
    StudyPingSerializer,
    UpdateUserProgressSerializer,
)
from ...services.user.study_time import study_ping
from ...services.user.user_progress import progress_init, progress_update, resource_mark_seen


class StudyPingThrottle(UserRateThrottle):
    """
    Limite de pedidos do relógio de estudo (scope "study_ping": 4 por minuto).
    O browser envia de 30 em 30 segundos.
    """

    scope = "study_ping"


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def get_user_progress(request):
    """
    Progresso do aluno na variante pedida (GET /api/progress/).

    Sem `variant` no pedido, usa a variante activa da conta (a mesma regra do
    roadmap, em views/curriculum/roadmap.py): quem só quer o progresso de quem
    está autenticado não tem de ir buscar o perfil primeiro e esperar por ele.
    A barra lateral continua a pedir as duas variantes pelo nome, porque
    precisa mesmo das duas.

    Sem progresso criado, devolve `{"exists": False}`.
    """
    variant = request.query_params.get("variant") or active_variant_get(user=request.user)
    progress = progress_get(user=request.user, variant=variant)
    if not progress:
        return Response({"exists": False})
    return Response({
        "exists": True,
        "variant": progress.variant,
        "placement_level": progress.placement_level,
        "current_roadmap_level": progress.current_roadmap_level,
        "current_unit_id": progress.current_unit_code,
        "current_step_id": progress.current_step_id,
        "completed_units": progress.completed_units,
        "completed_steps": progress.completed_steps,
        "bot_voice": progress.bot_voice,
        # Recursos de step já abertos: o frontend acende o ponto de
        # notificação num botão quando o step está concluído e a combinação
        # "unit_code:resource_key" ainda não está nesta lista.
        "viewed_step_resources": progress.viewed_step_resources,
    })


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def init_user_progress(request):
    """
    Cria o progresso da variante no fim do onboarding
    (POST /api/progress/init/), com o nível dado pelo teste de nivelamento.
    """
    serializer = InitUserProgressSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data

    progress = progress_init(
        user=request.user,
        variant=data["variant"],
        current_roadmap_level=data["current_roadmap_level"],
        bot_voice=data["bot_voice"],
    )

    return Response({
        "variant": progress.variant,
        "placement_level": progress.placement_level,
        "current_roadmap_level": progress.current_roadmap_level,
        "current_unit_id": progress.current_unit_code,
        "current_step_id": progress.current_step_id,
    })


@api_view(["PATCH"])
@permission_classes([IsAuthenticated])
def update_user_progress(request):
    """
    Actualiza a voz do bot da variante (PATCH /api/progress/update/).

    Os steps e as unidades não se marcam por aqui: é o servidor que os conclui.
    """
    serializer = UpdateUserProgressSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data

    # Só a voz: os steps e as unidades são concluídos pelo servidor.
    progress = progress_update(user=request.user, variant=(data["variant"] or "UK").upper(), bot_voice=data["bot_voice"])

    return Response({
        "current_unit_id": progress.current_unit_code,
        "current_step_id": progress.current_step_id,
        "completed_units": progress.completed_units,
        "completed_steps": progress.completed_steps,
    })


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def mark_resource_seen(request):
    """
    POST /api/progress/resource-seen/

    Ponto de notificação do botão "Conteúdo da lição" de um step no
    roadmap: chamado pelo frontend ao abrir esse modal (resource_key
    "content:<step>") — apaga o ponto para essa combinação
    unit_code+resource_key, de forma persistente (ver
    services/user/user_progress.py:resource_mark_seen).
    """
    serializer = MarkResourceSeenSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data

    resource_mark_seen(
        user=request.user,
        variant=data["variant"],
        unit_code=data["unit_code"],
        resource_key=data["resource_key"],
    )

    return Response({"status": "ok"})


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def profile_metrics(request):
    """
    GET /api/profile/metrics/

    KPIs sem gamificação, a pedido explícito: tempo total de estudo,
    taxa de acerto média, tempo até subir de nível, e marcos (factuais —
    texto + data, nunca pontos/recompensas/desbloqueios). day_streak e
    longest_streak já vêm em /api/auth/me/ (selectors/account/auth.py:
    profile_response_build) — não repetidos aqui para não haver duas fontes
    da mesma informação.
    """
    variant = request.query_params.get("variant", "UK")
    progress = progress_get(user=request.user, variant=variant)

    return Response({
        "total_study_seconds": progress.total_study_seconds if progress else 0,
        "average_accuracy": average_accuracy_get(user=request.user, variant=variant),
        "time_to_level_up": time_to_level_up_get(user=request.user, variant=variant),
        "milestones": milestones_get(user=request.user, variant=variant),
    })


@api_view(["POST"])
@permission_classes([IsAuthenticated])
@throttle_classes([StudyPingThrottle])
def post_study_ping(request):
    """
    POST /api/progress/study-ping/ {"seconds", "timezone"}

    O tempo de estudo confirmado desde o envio anterior, contado pelo relógio
    de estudo do browser (services/user/study_time.py).
    """
    serializer = StudyPingSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data
    return Response(study_ping(user=request.user, seconds=data["seconds"], tz_name=data["timezone"]))
