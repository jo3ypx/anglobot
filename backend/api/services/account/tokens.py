"""
api/services/account/tokens.py

Tokens de sessão: emissão do par access/refresh, cookie do refresh, lista negra
e corte de todas as sessões de uma conta.
"""
from __future__ import annotations

from django.conf import settings
from django.contrib.auth.models import User
from rest_framework_simplejwt.tokens import RefreshToken

from ...core.exceptions import ApplicationError

def get_client_ip(request) -> str:
    """
    Endereço IP do cliente.

    Usa o primeiro endereço de `X-Forwarded-For` quando o cabeçalho existe (há
    proxy à frente), senão `REMOTE_ADDR`; "unknown" se nenhum estiver presente.
    """
    x_forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
    if x_forwarded_for:
        return x_forwarded_for.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR", "unknown")


def jwt_pair(user: User) -> dict:
    """
    Emite um par de tokens para a conta.

    Returns:
        {"access", "refresh", "user_id", "email"}.
    """
    refresh = RefreshToken.for_user(user)
    return {
        "access": str(refresh.access_token),
        "refresh": str(refresh),
        "user_id": user.id,
        "email": user.email,
    }


def set_refresh_cookie(response, refresh_token: str) -> None:
    """
    Grava o refresh token no cookie `refresh_token`.

    O cookie é `httpOnly` (o JavaScript nunca lhe acede), `secure` fora de
    desenvolvimento, restrito ao path `/api/auth/` e válido 7 dias.
    """
    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        httponly=True,
        secure=not settings.DEBUG,
        samesite=getattr(settings, "COOKIE_SAMESITE", "Lax"),
        max_age=7 * 24 * 60 * 60,
        path="/api/auth/",
    )


def clear_refresh_cookie(response) -> None:
    """Apaga o cookie do refresh token, no mesmo path em que foi gravado."""
    response.delete_cookie("refresh_token", path="/api/auth/")


def _blacklist_all_user_tokens(user: User) -> None:
    """
    Põe na lista negra todos os refresh tokens já emitidos para esta conta.

    Não faz nada se a app `token_blacklist` não estiver instalada ou
    configurada.
    """
    try:
        from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken
        for t in OutstandingToken.objects.filter(user=user):
            BlacklistedToken.objects.get_or_create(token=t)
    except Exception:
        pass


def logout_all_devices(*, user: User) -> None:
    """
    "Terminar sessão em todos os dispositivos", disparado pelo próprio aluno.

    Delega em end_all_sessions: põe os refresh tokens na lista negra e marca a
    data do corte no perfil, o que faz a autenticação recusar também os access
    tokens já emitidos (core/authentication.py).
    """
    end_all_sessions(user=user)


def end_all_sessions(*, user: User) -> None:
    """
    Corta todas as sessões da conta: refresh tokens na blacklist e data do
    corte no perfil, que faz a autenticação recusar os access tokens já
    emitidos (core/authentication.py).

    Usado por "terminar sessão em todos os dispositivos" e pelas duas mudanças
    de password (reposição por link e mudança nas definições). A lista negra
    sozinha só trava a renovação: sem a data, um access token já emitido
    continua a servir até expirar, até 30 minutos depois.

    **Não** é usado na verificação de email, que também invalida os refresh
    tokens: aí o utilizador está a seguir o link e continua na mesma sessão
    para o onboarding (EmailVerifyModal, "continuar autenticado"); cortar o
    access token atirava-o para o login no acto de verificar o email.
    """
    from django.utils import timezone

    from ...models import UserProfile

    _blacklist_all_user_tokens(user)
    UserProfile.objects.filter(user=user).update(sessions_valid_from=timezone.now())



def refresh_access_token(*, refresh_token: str | None) -> dict:
    """
    Troca o refresh token do cookie por um par novo.

    O token antigo vai para a lista negra antes de o novo ser emitido, por isso
    um refresh token nunca serve duas vezes.

    **Uma falha não apaga o cookie.** O SimpleJWT devolve o mesmo erro para um
    token inválido, para um expirado e para um que já foi rodado, e o terceiro
    caso é uma corrida normal: com dois separadores abertos sobre a mesma conta,
    os dois pedidos de renovação podem cruzar-se, e o que chega em segundo lugar
    traz o token que o primeiro acabou de rodar. Apagar o cookie nessa resposta
    apagava o token novo que o primeiro pedido tinha acabado de gravar, e as
    duas sessões caíam. Deixando o cookie onde está, a tentativa seguinte
    encontra o token novo e a renovação passa.

    Não apagar o cookie não abre nada: o token antigo está na lista negra deste
    lado desde o primeiro instante, o cookie é `httpOnly` e caduca sozinho ao
    fim de uma semana.

    Args:
        refresh_token: o valor lido do cookie; None quando o cookie não existe.

    Returns:
        Um par novo, no formato de jwt_pair.

    Raises:
        ApplicationError: 401 sem cookie, e 401 quando o token não serve.
    """
    if not refresh_token:
        raise ApplicationError("No refresh token cookie found.", extra={"status": 401})

    try:
        old_token = RefreshToken(refresh_token)
        old_token.blacklist()
        user = User.objects.get(pk=old_token.payload.get("user_id"))
        return jwt_pair(user)
    except Exception as exc:
        raise ApplicationError(
            "Invalid or expired refresh token.", extra={"status": 401},
        ) from exc


def logout(*, refresh_token: str | None) -> None:
    """
    Põe o refresh token na lista negra, se houver.

    Um token já inválido não é erro: o objectivo é a sessão ficar terminada.
    """
    if refresh_token:
        try:
            RefreshToken(refresh_token).blacklist()
        except Exception:
            pass
