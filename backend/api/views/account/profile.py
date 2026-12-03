"""
api/views/account/profile.py

Views do perfil do utilizador autenticado:
  GET  /api/auth/me/
  PATCH /api/auth/me/
  GET  /api/auth/check-username/
  POST /api/auth/set-username/

A lógica vive em services/account/profile.py; aqui só se lê o pedido e se chama
o serviço.
"""
from __future__ import annotations

import logging

from django.conf import settings
from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import UserRateThrottle

from ...serializers.account.auth import CheckUsernameSerializer, UserProfileSerializer
from ...selectors.account.auth import profile_response_build, username_is_taken
from ...services.account.profile import profile_get_or_create, profile_update, set_username

# Dois registos separados: os envios de ficheiro e os eventos de segurança.
logger_upload = logging.getLogger("anglobot.upload")
logger_security = logging.getLogger("anglobot.security")


class CheckUsernameThrottle(UserRateThrottle):
    """
    Limite de pedidos da verificação de username (scope "check_username":
    30 por minuto, em config/settings/rest_framework.py).
    """
    scope = "check_username"


@api_view(["GET", "PATCH"])
@permission_classes([IsAuthenticated])
def me_view(request):
    """
    Lê (GET) e actualiza (PATCH) o perfil da conta autenticada
    (/api/auth/me/), incluindo o avatar enviado em request.FILES.
    """
    profile = profile_get_or_create(user=request.user)

    if request.method == "GET":
        return Response(profile_response_build(profile=profile, request=request))

    if request.content_type and "multipart" in request.content_type:
        # Validar tamanho do avatar antes de processar
        avatar_file = request.FILES.get("avatar")
        if avatar_file:
            max_mb = getattr(settings, "AVATAR_MAX_SIZE_MB", 2)
            max_bytes = max_mb * 1024 * 1024
            if avatar_file.size > max_bytes:
                logger_upload.warning(
                    "Avatar upload rejeitado: user_id=%s tamanho=%s bytes (max=%s MB)",
                    request.user.id, avatar_file.size, max_mb,
                )
                return Response(
                    {"avatar": [f"File too large. Maximum size is {max_mb} MB."]},
                    status=400,
                )
            # Validar tipo de ficheiro
            allowed_types = {"image/jpeg", "image/png", "image/webp", "image/gif"}
            if avatar_file.content_type not in allowed_types:
                logger_upload.warning(
                    "Avatar upload rejeitado: user_id=%s content_type=%s",
                    request.user.id, avatar_file.content_type,
                )
                return Response(
                    {"avatar": ["Invalid file type. Allowed: JPEG, PNG, WebP, GIF."]},
                    status=400,
                )
        serializer = UserProfileSerializer(
            profile, data=request.data, partial=True, context={"request": request}
        )
    else:
        serializer = UserProfileSerializer(profile, data=request.data, partial=True)

    serializer.is_valid(raise_exception=True)
    profile_update(profile=profile, validated_data=serializer.validated_data)

    return Response(profile_response_build(profile=profile, request=request))


@api_view(["GET"])
@permission_classes([IsAuthenticated])
@throttle_classes([CheckUsernameThrottle])
def check_username_view(request):
    """
    NOTA (excepção deliberada ao padrão raise_exception=True do resto
    do ficheiro): esta validação continua manual de propósito. A
    resposta {"available": false, "error": ...} é dado de negócio para
    validação em tempo real enquanto o utilizador escreve
    (hooks/onboarding/useAvatarNameForm.ts e
    hooks/dashboard/profile/settings/useUsernameSettings.ts no frontend) —
    nunca deve ser tratada como um
    erro HTTP genérico a propagar pelo exception handler central, só
    "este username em concreto não está disponível". Não confundir com
    um esquecimento.
    """
    serializer = CheckUsernameSerializer(data=request.query_params)
    if not serializer.is_valid():
        return Response(
            {"available": False, "error": serializer.errors["username"][0]},
            status=400,
        )
    username = serializer.validated_data["username"]
    taken = username_is_taken(username=username, exclude_user_id=request.user.pk)
    return Response({"available": not taken})


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def set_username_view(request):
    """Define o username da conta autenticada (POST /api/auth/set-username/)."""
    serializer = CheckUsernameSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    username = serializer.validated_data["username"]
    set_username(user=request.user, username=username)

    return Response({"username": username})
