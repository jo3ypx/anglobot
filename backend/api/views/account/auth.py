"""
api/views/account/auth.py

Views de autenticação:
  POST /api/auth/register/
  GET  /api/auth/email-verify/<token>/
  POST /api/auth/email-verify/resend/
  POST /api/auth/password-reset/
  POST /api/auth/password-reset/confirm/
  POST /api/auth/change-password/
  POST /api/auth/delete-account/
  GET  /api/auth/export-data/
  POST /api/auth/refresh/
  POST /api/auth/logout/
  POST /api/token/               — CookieTokenObtainPairView (com 2FA
                                    activo devolve two_factor_required;
                                    o 2.º passo está em
                                    views/account/two_factor.py)

A lógica (JWT, cookies, hCaptcha, email, blacklist de tokens) está em
api/services/account/. As views só lêem o pedido e chamam o service;
ApplicationError e erros de validação seguem para o exception handler
central (core/exception_handlers.py). As respostas de erro dadas
directamente aqui (limite de pedidos, CAPTCHA) usam o mesmo formato, com
os códigos THROTTLED_CODE e CAPTCHA_FAILED_CODE.
"""
from __future__ import annotations

import logging

from django.core.exceptions import PermissionDenied as DjangoPermissionDenied
from django.http import FileResponse
from rest_framework import exceptions, status
from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle, UserRateThrottle
from rest_framework_simplejwt.views import TokenObtainPairView

from ...core.exception_handlers import error_payload
from ...core.exceptions import ApplicationError
from ...serializers.account.auth import (
    ChangePasswordSerializer,
    CookieTokenObtainPairSerializer,
    DeleteAccountSerializer,
    EmailVerifyResendSerializer,
    PasswordResetConfirmSerializer,
    PasswordResetRequestSerializer,
    RegisterSerializer,
)
from ...selectors.account.auth import user_get_by_email, user_get_by_id
from ...services.account.captcha import verify_hcaptcha
from ...services.account.gdpr import (
    delete_user_account,
    export_user_data,
    export_user_data_archive,
)
from ...services.account.password import (
    change_password,
    ensure_password_changeable,
    password_reset_confirm,
    password_reset_request,
)
from ...services.account.registration import (
    finish_registration,
    notify_already_registered,
    user_register,
)
from ...services.account.tokens import (
    clear_refresh_cookie,
    get_client_ip,
    logout as auth_logout,
    refresh_access_token,
    set_refresh_cookie,
)
from ...services.account.two_factor import make_two_factor_login_token
from ...services.account.verification import email_verify, email_verify_resend

logger = logging.getLogger("anglobot.auth")


# Códigos das respostas de erro dadas directamente por estas views.
THROTTLED_CODE = "throttled"
CAPTCHA_FAILED_CODE = "captcha_failed"
# Bloqueio do django-axes: cinco entradas falhadas seguidas, quinze minutos,
# por endereço de origem (config/settings/axes.py).
LOGIN_LOCKED_OUT_CODE = "login_locked_out"


# ─── THROTTLES ─────────────────────────────────────────────────────────────────

class RegisterThrottle(AnonRateThrottle):
    """Limite de pedidos do registo (scope "register": 5 por hora)."""

    scope = "register"


class PasswordResetThrottle(AnonRateThrottle):
    """Limite de pedidos da reposição de password (scope "password_reset": 5 por hora)."""

    scope = "password_reset"


class PasswordResetConfirmThrottle(AnonRateThrottle):
    """Limite da confirmação da reposição (scope "password_reset_confirm": 20 por hora)."""

    scope = "password_reset_confirm"


def _captcha_failed_response() -> Response:
    """Resposta 400 de hCaptcha inválido, no formato de erro da API."""
    return Response(
        error_payload("CAPTCHA verification failed. Please try again.", CAPTCHA_FAILED_CODE),
        status=status.HTTP_400_BAD_REQUEST,
    )


def _throttled_response() -> Response:
    """Resposta 429 de limite de pedidos excedido, no formato de erro da API."""
    return Response(
        error_payload("Too many requests. Please try again later.", THROTTLED_CODE),
        status=status.HTTP_429_TOO_MANY_REQUESTS,
    )


# ─── REGISTER ──────────────────────────────────────────────────────────────────

@api_view(["POST"])
@permission_classes([AllowAny])
def register_view(request):
    """
    Cria uma conta (POST /api/auth/register/).

    Verifica o limite de pedidos e o hCaptcha antes de tocar nas credenciais.
    Um email já registado recebe a mesma resposta 201 genérica de um registo
    novo, mas é notificado de que já tem conta — a resposta nunca revela se o
    email existe.

    **O registo não inicia sessão.** Não devolve tokens nem grava o cookie de
    refresh: a conta fica criada com o endereço por confirmar. A entrada
    faz-se pelo login (CookieTokenObtainPairView), que exige o endereço
    confirmado.
    """
    throttle = RegisterThrottle()
    if not throttle.allow_request(request, None):
        return _throttled_response()

    if not verify_hcaptcha(request.data.get("hcaptcha_token", "")):
        return _captcha_failed_response()

    serializer = RegisterSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    email = serializer.validated_data["email"]
    if user_get_by_email(email=email):
        notify_already_registered(email=email)
        return Response(
            {"message": "If that email is not registered, you will receive a confirmation shortly."},
            status=status.HTTP_201_CREATED,
        )

    user = user_register(
        email=email,
        password=serializer.validated_data["password"],
        terms_accepted=serializer.validated_data["terms_accepted"],
        two_factor_requested=serializer.validated_data["two_factor_requested"],
    )
    finish_registration(user=user, client_ip=get_client_ip(request))

    return Response(
        {
            "message": "Check your inbox to verify your email address.",
            "email_verified": False,
        },
        status=status.HTTP_201_CREATED,
    )


# ─── EMAIL VERIFICATION ────────────────────────────────────────────────────────

@api_view(["GET"])
@permission_classes([AllowAny])
def email_verify_view(request, token: str):
    """Marca o email como verificado a partir do token do link (GET /api/auth/email-verify/<token>/)."""
    email_verify(token=token)
    return Response({"message": "Email verified successfully."})


@api_view(["POST"])
@permission_classes([AllowAny])
def email_verify_resend_view(request):
    """
    Reenvia o email de verificação (POST /api/auth/email-verify/resend/).

    A resposta é a mesma para um endereço que não existe e para um endereço por
    confirmar, para não revelar se o email está registado. O endereço já
    confirmado responde de forma distinta — ver email_verify_resend.

    O `code` acompanha a `message` para a interface poder escolher o texto na
    língua activa em vez de mostrar a mensagem em inglês.
    """
    serializer = EmailVerifyResendSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    code, message = email_verify_resend(email=serializer.validated_data["email"])
    return Response({"message": message, "code": code})


# ─── PASSWORD RESET (utilizador NÃO autenticado — "esqueci-me da password") ────

@api_view(["POST"])
@permission_classes([AllowAny])
def password_reset_request_view(request):
    """
    Pede a reposição de password (POST /api/auth/password-reset/).

    Verifica o limite de pedidos e o hCaptcha, e devolve sempre a mesma
    mensagem, exista ou não conta com esse email.
    """
    throttle = PasswordResetThrottle()
    if not throttle.allow_request(request, None):
        return _throttled_response()

    if not verify_hcaptcha(request.data.get("hcaptcha_token", "")):
        return _captcha_failed_response()

    serializer = PasswordResetRequestSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    password_reset_request(email=serializer.validated_data["email"])

    return Response({"message": "If an account with that email exists, a reset link has been sent."})


@api_view(["POST"])
@permission_classes([AllowAny])
def password_reset_confirm_view(request):
    """
    Define a password nova a partir do token do email (POST /api/auth/password-reset/confirm/).

    Sem hCaptcha, ao contrário do pedido: quem chega aqui traz o token, e um
    desafio não acrescenta barreira nenhuma a 48 bytes aleatórios de uso único.
    O que protege o endpoint do martelar é o limite de pedidos.
    """
    throttle = PasswordResetConfirmThrottle()
    if not throttle.allow_request(request, None):
        return _throttled_response()

    serializer = PasswordResetConfirmSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    password_reset_confirm(
        token=serializer.validated_data["token"],
        new_password=serializer.validated_data["password"],
    )

    return Response({"message": "Password updated successfully. You can now log in."})


# ─── CHANGE PASSWORD (utilizador autenticado — ecrã de Definições) ─────────────

@api_view(["POST"])
@permission_classes([IsAuthenticated])
def change_password_view(request):
    """
    POST /api/auth/change-password/

    Muda a password de um utilizador já autenticado, a partir do
    ecrã de Definições do perfil. Exige a password actual — distinto
    do fluxo de "esqueci-me da password" (password_reset_confirm_view),
    que usa um token de email para utilizadores não autenticados.

    Por segurança, invalida todos os refresh tokens (todos os
    dispositivos) e apaga o cookie desta sessão: o utilizador tem de voltar
    a entrar com a password nova.

    A password actual errada chega como ApplicationError com
    code="incorrect_password" e extra={"field": "current_password"}.
    """
    ensure_password_changeable(user=request.user)

    serializer = ChangePasswordSerializer(data=request.data, context={"request": request})
    serializer.is_valid(raise_exception=True)

    change_password(
        user=request.user,
        current_password=serializer.validated_data["current_password"],
        new_password=serializer.validated_data["password"],
    )

    response = Response({"message": "Password updated successfully. Please log in again."})
    clear_refresh_cookie(response)
    return response


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def delete_account_view(request):
    """
    POST /api/auth/delete-account/

    Apaga a conta do utilizador (direito ao apagamento). Exige a password
    actual (services/account/gdpr.py: delete_user_account), para uma sessão
    comprometida não conseguir apagar a conta sem confirmar a identidade.

    Body (JSON): {"password": "..."}

    Apaga também os ficheiros em disco (avatar, gravações) antes das linhas
    da base de dados.
    """
    serializer = DeleteAccountSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    delete_user_account(
        user=request.user,
        password=serializer.validated_data["password"],
    )

    response = Response({"message": "Account deleted."})
    clear_refresh_cookie(response)
    return response


def _unlink_quietly(path: str) -> None:
    """
    Apaga `path`; uma falha fica no log e não é propagada.

    Um ficheiro que já não existe não é falha: `close()` de uma resposta pode
    correr mais do que uma vez, e a segunda não tem nada para apagar.
    """
    import os

    try:
        os.unlink(path)
    except FileNotFoundError:
        pass
    except OSError:
        logger.warning("Não foi possível apagar o ficheiro temporário %s", path, exc_info=True)


class _TempFileResponse(FileResponse):
    """
    FileResponse que apaga o ficheiro que serviu quando a resposta fecha.

    O ficheiro tem de continuar a existir enquanto está a ser lido, e o Windows
    recusa apagar um ficheiro com um descritor aberto. `close()` corre depois de
    a resposta sair, com ou sem erro a meio do envio, e é aí que o temporário
    desaparece.
    """

    def __init__(self, *args, temp_path: str, **kwargs):
        self._temp_path = temp_path
        super().__init__(*args, **kwargs)

    def close(self):
        """Fecha a resposta e apaga o ficheiro temporário."""
        super().close()
        _unlink_quietly(self._temp_path)


class ExportDataThrottle(UserRateThrottle):
    """
    Limite do export dos dados pessoais.

    Com `recordings=1` o pedido decifra e comprime todas as gravações do aluno,
    por isso é caro em CPU e em disco; sem um limite próprio cai no limite
    genérico de 300/minuto, que é um ataque de negação de serviço barato. Três
    por hora chegam para o direito de acesso.
    """

    scope = "export_data"


@api_view(["GET"])
@permission_classes([IsAuthenticated])
@throttle_classes([ExportDataThrottle])
def export_data_view(request):
    """
    GET /api/auth/export-data/?recordings=1

    Dados pessoais do utilizador (direito de acesso e portabilidade): conta,
    progresso, histórico de exames e Progress Checks, vocabulário, o que
    escreveu em cada lição e os metadados das gravações
    (services/account/gdpr.py: export_user_data).

    Sem `recordings`, um ficheiro JSON. Com `recordings=1`, um ZIP com o mesmo
    JSON em `data.json` e o áudio das gravações do aluno, já decifrado, em
    `recordings/` (export_user_data_archive). São dois pedidos diferentes de
    propósito: o áudio pode ser centenas de MB, e quem só quer ver o que a app
    sabe de si não tem de esperar por ele.

    O ZIP é escrito num ficheiro temporário e servido com _TempFileResponse,
    que o lê aos pedaços e o apaga ao fechar: o export inteiro nunca passa por
    memória e não fica nada na pasta temporária.
    """
    import json
    import os
    import tempfile

    from django.http import HttpResponse

    username = request.user.username

    if request.query_params.get("recordings") not in ("1", "true", "yes"):
        payload = json.dumps(
            export_user_data(user=request.user), indent=2, ensure_ascii=False, default=str,
        )
        response = HttpResponse(payload, content_type="application/json")
        response["Content-Disposition"] = (
            f'attachment; filename="anglobot_data_export_{username}.json"'
        )
        return response

    handle, path = tempfile.mkstemp(suffix=".zip", prefix="anglobot-export-")
    os.close(handle)
    try:
        export_user_data_archive(user=request.user, destination=path)
    except Exception:
        _unlink_quietly(path)
        raise

    response = _TempFileResponse(
        open(path, "rb"),  # noqa: SIM115 — fechado pela própria resposta
        temp_path=path,
        content_type="application/zip",
    )
    response["Content-Disposition"] = (
        f'attachment; filename="anglobot_data_export_{username}.zip"'
    )
    return response


# ─── TOKEN REFRESH ─────────────────────────────────────────────────────────────

@api_view(["POST"])
@permission_classes([AllowAny])
def cookie_token_refresh_view(request):
    """
    Emite um novo access token a partir do cookie de refresh.

    Com o token ausente, inválido ou expirado, a ApplicationError leva
    extra={"status": 401} e o cookie fica onde está: dois separadores a renovar
    ao mesmo tempo cruzam-se, e apagar o cookie na resposta do que perde a
    corrida apagava o token que o outro acabou de gravar
    (services/account/tokens.py: refresh_access_token).
    """
    tokens = refresh_access_token(refresh_token=request.COOKIES.get("refresh_token"))

    response = Response({"access": tokens["access"], "user_id": tokens["user_id"]})
    set_refresh_cookie(response, tokens["refresh"])
    return response


# ─── LOGOUT ────────────────────────────────────────────────────────────────────

@api_view(["POST"])
@permission_classes([AllowAny])
def logout_view(request):
    """
    Termina a sessão (POST /api/auth/logout/).

    Põe o refresh token do cookie na lista negra e apaga o cookie. É AllowAny:
    um access token já expirado não deve impedir o logout.
    """
    auth_logout(refresh_token=request.COOKIES.get("refresh_token"))

    response = Response({"detail": "Logged out."})
    clear_refresh_cookie(response)
    return response


# ─── CUSTOM LOGIN ──────────────────────────────────────────────────────────────


class CookieTokenObtainPairView(TokenObtainPairView):
    """
    Login com username ou email (substitui o TokenObtainPairView do
    SimpleJWT): verifica o hCaptcha, exige email verificado, trata o 2FA e
    grava o refresh token num cookie httpOnly.
    """

    serializer_class = CookieTokenObtainPairSerializer

    def post(self, request, *args, **kwargs):
        """
        Valida as credenciais e devolve os tokens, ou o passo seguinte do login.

        Depois de o SimpleJWT aceitar as credenciais: um email por verificar dá
        a mesma resposta das credenciais erradas (código "no_active_account"),
        e uma conta com 2FA activa recebe `two_factor_required` e um token
        intermédio de 5 minutos, em vez dos tokens de sessão.

        Qualquer erro inesperado nesta verificação faz o login falhar: os
        tokens nunca passam por omissão.
        """
        if not verify_hcaptcha(request.data.get("hcaptcha_token", "")):
            return _captcha_failed_response()

        try:
            response = super().post(request, *args, **kwargs)
        except DjangoPermissionDenied as exc:
            # O AxesStandaloneBackend recusa autenticar quem está bloqueado,
            # levantando PermissionDenied. Sem este ramo a recusa chega ao
            # cliente como um 403 sem código próprio e o ecrã mostra a frase
            # das credenciais erradas — a password certa aparece recusada sem
            # explicação.
            #
            # Dizê-lo não revela nada: o bloqueio é por endereço de origem e
            # não por conta, e a resposta é a mesma quer a conta exista quer
            # não. A anti-enumeração do no_active_account fica intacta.
            logger.warning(
                "[Auth] Login blocked by axes lockout from %s",
                get_client_ip(request),
            )
            raise ApplicationError(
                "Too many failed sign-in attempts. Try again later.",
                extra={"status": 403},
                code=LOGIN_LOCKED_OUT_CODE,
            ) from exc

        if response.status_code == 200:
            try:
                from rest_framework_simplejwt.tokens import AccessToken
                token_obj = AccessToken(response.data["access"])
                user_id = token_obj.payload.get("user_id")
                if user_id:
                    user = user_get_by_id(user_id=user_id)
                    if user:
                        profile = getattr(user, "profile", None)
                        # Email por verificar: a mesma resposta das
                        # credenciais erradas (código "no_active_account"
                        # do SimpleJWT), para não revelar que a conta existe.
                        if profile is not None and not profile.email_verified:
                            raise exceptions.AuthenticationFailed(
                                "No active account found with the given credentials",
                                code="no_active_account",
                            )
                        # A password está certa, mas com 2FA activo os
                        # tokens só são emitidos no 2.º passo
                        # (POST /api/auth/2fa/login-verify/). Aqui devolve-se
                        # um token intermédio assinado (5 minutos,
                        # services/account/two_factor.py) que só identifica
                        # quem validou a password.
                        if profile is not None and profile.two_factor_enabled:
                            return Response({
                                "two_factor_required": True,
                                "two_factor_token": make_two_factor_login_token(user),
                            })
                        response.data["user_id"] = user_id
            except exceptions.AuthenticationFailed:
                raise
            except Exception as exc:
                # Falha fechada: um erro inesperado na verificação do
                # email ou do 2FA nunca deixa passar os tokens.
                logger.error(
                    "[Auth] Unexpected error during post-login 2FA/email check: %s",
                    exc,
                )
                raise exceptions.AuthenticationFailed(
                    "Something went wrong during login. Please try again."
                ) from exc

            refresh_token = response.data.pop("refresh", None)
            if refresh_token:
                set_refresh_cookie(response, refresh_token)

        return response
