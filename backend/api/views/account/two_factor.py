"""
api/views/account/two_factor.py

Views de 2FA (TOTP) e terminar sessão em todos os dispositivos:
  POST /api/auth/2fa/setup/
  POST /api/auth/2fa/enable/
  POST /api/auth/2fa/disable/
  POST /api/auth/2fa/login-verify/     — AllowAny, é o 2º passo do login
  POST /api/auth/2fa/regenerate-backup-codes/
  POST /api/auth/logout-all-devices/

A lógica de negócio vive em api/services/account/two_factor.py e
api/services/account/totp.py. O segredo TOTP é guardado encriptado
(UserProfile.totp_secret é um EncryptedCharField, com a chave em
core/secret_encryption.py) e os códigos de recuperação são guardados
em hash, com o hasher de passwords do Django.
ApplicationError propaga para o exception handler central, sem
try/except manual.

"""
from __future__ import annotations

from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle

from ...serializers.account.two_factor import (
    TwoFactorEnableSerializer,
    TwoFactorLoginVerifySerializer,
    TwoFactorPasswordConfirmSerializer,
)
from ...services.account.tokens import (
    clear_refresh_cookie, logout_all_devices, set_refresh_cookie,
)
from ...services.account.two_factor import (
    two_factor_disable,
    two_factor_enable,
    two_factor_regenerate_backup_codes,
    two_factor_setup_start,
    two_factor_verify_login,
)


class TwoFactorVerifyThrottle(AnonRateThrottle):
    """
    Limite de pedidos da verificação do código no login (scope
    "two_factor_verify": 5 por minuto).

    Mais apertado do que o limite anónimo genérico, porque um código de seis
    dígitos tem só um milhão de combinações. O contador por conta
    (UserProfile.two_factor_failed_attempts) é a protecção complementar, que o
    atacante não contorna trocando de IP.
    """

    scope = "two_factor_verify"



@api_view(["POST"])
@permission_classes([IsAuthenticated])
def two_factor_setup_view(request):
    """Passo 1 da activação: gera o segredo + QR code. Ainda não activa
    2FA — só depois de two_factor_enable_view confirmar o código."""
    return Response(two_factor_setup_start(user=request.user))


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def two_factor_enable_view(request):
    """
    Passo 2 da activação: confirma o código gerado pelo app
    autenticador. Devolve os códigos de recuperação — só desta vez,
    em claro (guardados hasheados a partir daqui).
    """
    serializer = TwoFactorEnableSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    backup_codes = two_factor_enable(
        user=request.user, code=serializer.validated_data["code"],
    )
    return Response({"backup_codes": backup_codes})


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def two_factor_disable_view(request):
    """Desactiva a 2FA da conta autenticada, confirmando a password (POST /api/auth/2fa/disable/)."""
    serializer = TwoFactorPasswordConfirmSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    two_factor_disable(user=request.user, password=serializer.validated_data["password"])
    return Response({"status": "disabled"})


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def two_factor_regenerate_backup_codes_view(request):
    """
    Gera códigos de recuperação novos, confirmando a password
    (POST /api/auth/2fa/regenerate-backup-codes/). Os anteriores deixam de
    servir.
    """
    serializer = TwoFactorPasswordConfirmSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    backup_codes = two_factor_regenerate_backup_codes(
        user=request.user, password=serializer.validated_data["password"],
    )
    return Response({"backup_codes": backup_codes})


@api_view(["POST"])
@permission_classes([AllowAny])
def two_factor_login_verify_view(request):
    """
    2º passo do login — chamado depois de POST /api/token/ devolver
    {"two_factor_required": true, ...}. AllowAny porque o utilizador
    ainda não tem tokens válidos nesta altura; a autorização real vem
    do two_factor_token assinado (ver services/account/two_factor.py), não
    de IsAuthenticated.
    """
    from rest_framework import status
    from rest_framework_simplejwt.tokens import RefreshToken

    throttle = TwoFactorVerifyThrottle()
    if not throttle.allow_request(request, None):
        return Response(
            {"detail": "Too many attempts. Please try again later."},
            status=status.HTTP_429_TOO_MANY_REQUESTS,
        )

    serializer = TwoFactorLoginVerifySerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    user = two_factor_verify_login(
        two_factor_token=serializer.validated_data["two_factor_token"],
        code=serializer.validated_data["code"],
    )

    # Mesmo formato de tokens que o login normal (CookieTokenObtainPairView)
    # — refresh no cookie httpOnly, access no corpo da resposta.
    refresh = RefreshToken.for_user(user)
    response = Response({
        "access": str(refresh.access_token),
        "user_id": user.id,
    })
    set_refresh_cookie(response, str(refresh))
    return response


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def logout_all_devices_view(request):
    """
    Termina a sessão em todos os dispositivos (POST /api/auth/logout-all-devices/).

    Põe todos os refresh tokens da conta na lista negra e actualiza
    UserProfile.sessions_valid_from, o que faz a autenticação recusar também os
    access tokens já emitidos (core/authentication.py). Apaga ainda o cookie da
    sessão actual: quem dispara a acção também fica com sessão terminada.
    """
    logout_all_devices(user=request.user)
    response = Response({"status": "logged_out_everywhere"})
    clear_refresh_cookie(response)
    return response
