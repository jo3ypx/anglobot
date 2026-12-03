"""
api/services/account/two_factor.py

2FA (TOTP) — activação, desactivação, e verificação no fluxo de login
em dois passos (password → código 2FA → tokens reais). Ver
services/account/totp.py para a matemática RFC 6238 em si (testada à parte).

Fluxo de login em dois passos (views/account/auth.py: CookieTokenObtainPairView):
  1. POST /api/token/ com email+password — se profile.two_factor_enabled,
     NÃO devolve tokens reais; devolve um "two_factor_token" assinado e
     de curta duração (5 min), identificando só QUEM já provou saber a
     password, sem ainda conceder acesso.
  2. POST /api/auth/2fa/login-verify/ com esse token + o código de 6
     dígitos (ou um código de recuperação) — só agora, se válido, são
     emitidos os tokens reais.

O token intermédio usa django.core.signing.TimestampSigner — módulo
interno do Django (não uma dependência nova), assinado com SECRET_KEY,
com expiração embutida (max_age). Nunca contém a password nem nada
sensível — só o ID do utilizador.

Limite de tentativas: além do throttle por IP de views/account/two_factor.py
(TwoFactorVerifyThrottle), profile.two_factor_failed_attempts conta os
códigos errados da mesma tentativa de login (mesmo two_factor_token). Ao
chegar a TWO_FACTOR_MAX_FAILED_ATTEMPTS, a tentativa fica invalidada, mesmo
com o token ainda válido, e é preciso voltar a confirmar a password (já
protegida pelo django-axes). O contador volta a zero com cada
two_factor_token novo.

Erros com código próprio: "two_factor_already_enabled",
"two_factor_not_enabled", "two_factor_setup_not_started", "invalid_code",
"incorrect_password", "no_password_set", "login_attempt_expired",
"too_many_attempts" e "invalid_login_attempt".
"""
from __future__ import annotations

import base64
import logging
from io import BytesIO

from django.contrib.auth.hashers import check_password, make_password
from django.core import signing

from ...core.exceptions import ApplicationError
from ...models import UserProfile
from .totp import (
    build_provisioning_uri,
    generate_backup_codes,
    generate_totp_secret,
    totp_verify,
)

# Logger de segurança ("anglobot.security", config/settings/logging.py): as
# falhas e os bloqueios do 2FA ficam registados para detectar ataques.
logger = logging.getLogger("anglobot.security")

TWO_FACTOR_LOGIN_TOKEN_MAX_AGE = 300  # 5 minutos
# Mesmo número que AXES_FAILURE_LIMIT (config/settings/axes.py) — por
# consistência, não há razão para os dois limites divergirem.
TWO_FACTOR_MAX_FAILED_ATTEMPTS = 5
_SIGNING_SALT = "api.services.two_factor.login"


# ─── SETUP / ENABLE / DISABLE ───────────────────────────────────────────────

def two_factor_setup_start(*, user) -> dict:
    """
    Gera um novo segredo TOTP e guarda-o (ainda NÃO activa 2FA — só
    fica activo depois de two_factor_enable confirmar que o
    utilizador configurou o app autenticador correctamente). Chamar
    isto de novo antes de confirmar substitui o segredo anterior —
    comportamento esperado (ex: o utilizador cancelou e quer tentar
    outra vez).

    Uma activação abandonada deixa o segredo gravado numa conta que entra só
    com a password: desistir fecha o ecrã e não chama o servidor. Quem o limpa
    é a tarefa de retenção
    (management/commands/flush_personal_data.py: _cleanup_orphan_totp_secrets),
    que corre uma vez por dia sobre as contas sem a verificação activa.
    """
    profile, _ = UserProfile.objects.get_or_create(user=user)
    if profile.two_factor_enabled:
        raise ApplicationError(
            "Two-factor authentication is already enabled.",
            extra={"status": 400},
            code="two_factor_already_enabled",
        )

    secret = generate_totp_secret()
    profile.totp_secret = secret
    profile.save(update_fields=["totp_secret"])

    uri = build_provisioning_uri(secret, account_name=user.email or user.username)
    return {
        "secret": secret,
        "otpauth_uri": uri,
        "qr_code": _generate_qr_code_data_uri(uri),
    }


def two_factor_enable(*, user, code: str) -> list[str]:
    """
    Confirma o setup — verifica que o código introduzido bate certo
    com o segredo gerado em two_factor_setup_start. Só agora
    two_factor_enabled passa a True. Gera e devolve os códigos de
    recuperação em CLARO — a única vez que isto acontece; guardados
    hasheados (mesmo hasher de passwords do Django).
    """
    profile = UserProfile.objects.filter(user=user).first()
    if not profile or not profile.totp_secret:
        raise ApplicationError(
            "Start two-factor setup first.", extra={"status": 400}, code="two_factor_setup_not_started",
        )
    if profile.two_factor_enabled:
        raise ApplicationError(
            "Two-factor authentication is already enabled.",
            extra={"status": 400},
            code="two_factor_already_enabled",
        )
    if not totp_verify(profile.totp_secret, code):
        raise ApplicationError(
            "Invalid code. Check your authenticator app and try again.",
            extra={"status": 400, "field": "code"},
            code="invalid_code",
        )

    plain_codes = generate_backup_codes()
    profile.two_factor_enabled = True
    # A intenção declarada no registo deixa de estar pendente (o passo de
    # activação no primeiro acesso não volta a aparecer).
    profile.two_factor_requested = False
    profile.totp_backup_codes = [make_password(c) for c in plain_codes]
    profile.save(
        update_fields=["two_factor_enabled", "two_factor_requested", "totp_backup_codes"],
    )

    return plain_codes


def two_factor_disable(*, user, password: str) -> None:
    """
    Exige a password actual — mesmo padrão de segurança de
    change_password_view/delete_account_view (uma sessão comprometida
    não devia conseguir desligar o 2FA sem voltar a confirmar a
    identidade).
    """
    if not user.has_usable_password():
        raise ApplicationError(
            "Your account doesn't have a password set.",
            extra={"status": 400},
            code="no_password_set",
        )
    if not user.check_password(password):
        raise ApplicationError(
            "Current password is incorrect.",
            extra={"status": 400, "field": "password"},
            code="incorrect_password",
        )

    profile = UserProfile.objects.filter(user=user).first()
    if not profile or not profile.two_factor_enabled:
        raise ApplicationError(
            "Two-factor authentication is not enabled.",
            extra={"status": 400},
            code="two_factor_not_enabled",
        )

    profile.two_factor_enabled = False
    profile.totp_secret = ""
    profile.totp_backup_codes = []
    profile.save(update_fields=["two_factor_enabled", "totp_secret", "totp_backup_codes"])


def two_factor_regenerate_backup_codes(*, user, password: str) -> list[str]:
    """
    Invalida todos os códigos de recuperação antigos e gera um lote
    novo — para quando o utilizador suspeita que os antigos podem
    ter sido vistos por outra pessoa, ou já usou a maioria. Exige
    password, como two_factor_disable.

    Sem a recusa prévia do two_factor_disable para contas sem password
    utilizável: aqui a comparação falha sem haver password com que comparar,
    e a resposta é a da password errada.
    """
    if not user.check_password(password):
        raise ApplicationError(
            "Current password is incorrect.",
            extra={"status": 400, "field": "password"},
            code="incorrect_password",
        )

    profile = UserProfile.objects.filter(user=user).first()
    if not profile or not profile.two_factor_enabled:
        raise ApplicationError(
            "Two-factor authentication is not enabled.",
            extra={"status": 400},
            code="two_factor_not_enabled",
        )

    plain_codes = generate_backup_codes()
    profile.totp_backup_codes = [make_password(c) for c in plain_codes]
    profile.save(update_fields=["totp_backup_codes"])
    return plain_codes


# ─── LOGIN EM DOIS PASSOS ────────────────────────────────────────────────────

def make_two_factor_login_token(user) -> str:
    """
    Emite o token intermédio do segundo passo do login.

    É assinado com data e prova apenas que a password já foi validada; não dá
    acesso a nada. Vale TWO_FACTOR_LOGIN_TOKEN_MAX_AGE segundos.

    Emitir um token novo repõe a zero o contador de códigos errados da conta.
    """
    # update() directo, para não ser preciso carregar o perfil só por isto.
    UserProfile.objects.filter(user=user).update(two_factor_failed_attempts=0)
    signer = signing.TimestampSigner(salt=_SIGNING_SALT)
    return signer.sign(str(user.pk))


def _verify_two_factor_login_token(token: str) -> int:
    """
    Valida o token intermédio e devolve o id da conta.

    Raises:
        ApplicationError: 401 com o código "login_attempt_expired" se o token
        passou do prazo, ou "invalid_login_attempt" se a assinatura não bate
        certo.
    """
    signer = signing.TimestampSigner(salt=_SIGNING_SALT)
    try:
        user_id_str = signer.unsign(token, max_age=TWO_FACTOR_LOGIN_TOKEN_MAX_AGE)
        return int(user_id_str)
    except signing.SignatureExpired:
        raise ApplicationError(
            "This login attempt has expired. Please log in again.",
            extra={"status": 401},
            code="login_attempt_expired",
        )
    except (signing.BadSignature, ValueError, TypeError):
        raise ApplicationError("Invalid login attempt.", extra={"status": 401}, code="invalid_login_attempt")


def two_factor_verify_login(*, two_factor_token: str, code: str):
    """
    Segundo passo do login — verifica o token intermédio (prova que a
    password já foi validada) + o código 2FA (TOTP normal OU um
    código de recuperação, uso único). Devolve o User se tudo bater
    certo — a view constrói os tokens JWT reais a partir daqui, tal
    como o login normal já fazia.
    """
    from django.contrib.auth.models import User

    user_id = _verify_two_factor_login_token(two_factor_token)
    user = User.objects.filter(pk=user_id).first()
    if not user:
        raise ApplicationError("Invalid login attempt.", extra={"status": 401}, code="invalid_login_attempt")

    profile = UserProfile.objects.filter(user=user).first()
    if not profile or not profile.two_factor_enabled:
        # Estado inconsistente (2FA foi desligado a meio do fluxo) —
        # tratar como sucesso silencioso não seria seguro; força o
        # utilizador a tentar o login normal outra vez.
        raise ApplicationError("Invalid login attempt.", extra={"status": 401}, code="invalid_login_attempt")

    # Tentativa esgotada (contador por conta, ver o docstring do módulo),
    # mesmo com o token ainda válido.
    if profile.two_factor_failed_attempts >= TWO_FACTOR_MAX_FAILED_ATTEMPTS:
        logger.warning(
            "2FA login attempt blocked — too many failed codes: user_id=%s",
            user.pk,
        )
        raise ApplicationError(
            "Too many incorrect attempts. Please log in again.",
            extra={"status": 401},
            code="too_many_attempts",
        )

    code = (code or "").strip()

    if totp_verify(profile.totp_secret, code):
        if profile.two_factor_failed_attempts:
            logger.info(
                "2FA login succeeded after %d failed attempt(s): user_id=%s",
                profile.two_factor_failed_attempts, user.pk,
            )
            profile.two_factor_failed_attempts = 0
            profile.save(update_fields=["two_factor_failed_attempts"])
        return user

    # Não bateu como código TOTP — tentar como código de recuperação
    # (uso único: removido da lista assim que usado).
    for hashed in profile.totp_backup_codes:
        if check_password(code, hashed):
            profile.totp_backup_codes = [
                h for h in profile.totp_backup_codes if h != hashed
            ]
            profile.two_factor_failed_attempts = 0
            profile.save(update_fields=["totp_backup_codes", "two_factor_failed_attempts"])
            logger.warning(
                "2FA login via backup code (code consumed) — user_id=%s, %d remaining",
                user.pk, len(profile.totp_backup_codes),
            )
            return user

    # Código errado — conta mais uma tentativa falhada para ESTA
    # tentativa de login. F.update() em vez de profile.save() evita
    # uma race condition óbvia entre pedidos em paralelo (dois
    # workers a incrementar ao mesmo tempo a partir do mesmo valor em
    # memória perderiam um incremento) — soma atómica ao nível da BD.
    from django.db.models import F

    UserProfile.objects.filter(pk=profile.pk).update(
        two_factor_failed_attempts=F("two_factor_failed_attempts") + 1,
    )

    logger.info(
        "2FA login attempt: wrong code — user_id=%s attempt=%d/%d",
        user.pk, profile.two_factor_failed_attempts + 1, TWO_FACTOR_MAX_FAILED_ATTEMPTS,
    )

    raise ApplicationError(
        "Invalid code.", extra={"status": 400, "field": "code"}, code="invalid_code",
    )


# ─── QR CODE ─────────────────────────────────────────────────────────────────

def _generate_qr_code_data_uri(data: str) -> str:
    """
    PNG codificado como data URI — o frontend só precisa de um <img
    src="..." />, sem nenhuma biblioteca de QR do lado do cliente.

    Usa a biblioteca "qrcode" (requirements.txt), que depende de Pillow.
    """
    import qrcode

    img = qrcode.make(data)
    buffer = BytesIO()
    img.save(buffer, format="PNG")
    encoded = base64.b64encode(buffer.getvalue()).decode("ascii")
    return f"data:image/png;base64,{encoded}"
