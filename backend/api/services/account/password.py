"""
api/services/account/password.py

Reset de password (não autenticado, por link enviado por email) e mudança
de password (autenticado): email do link e as duas operações.
"""
from __future__ import annotations

import logging

from django.conf import settings
from django.contrib.auth.models import User

from ...core.exceptions import ApplicationError
from ...models import PasswordResetToken
from ...selectors.account.auth import user_get_by_email
from .email import account_email_html as _email_html
from .email import account_email_text as _email_text
from .email import send_email as _send_email
from .tokens import end_all_sessions

logger = logging.getLogger("anglobot.auth")

def _send_password_reset_email(user: User, token_obj: PasswordResetToken) -> None:
    """Envia o email com o link de reposição, em HTML e em texto simples."""
    reset_url = f"{settings.FRONTEND_URL}/password-reset/{token_obj.token}"
    title = "Reset your password"
    body = "Pick a new password with the link below. It works for the next 30 minutes."
    cta = "Reset password"
    footer = "Didn't ask for this? You can ignore this email — the password stays as it is."
    _send_email(
        to=user.email,
        subject="Reset your AngloBot password",
        html=_email_html(
            title=title,
            body_html="Pick a new password with the button below. It works for the next "
                      "<strong style=\"color:#fff;\">30 minutes</strong>.",
            cta_label=cta,
            cta_url=reset_url,
            footer=footer,
        ),
        text=_email_text(title=title, body=body, cta_label=cta, cta_url=reset_url, footer=footer),
        logo=True,
    )

def password_reset_request(*, email: str) -> None:
    """
    Cria um token de reposição e envia o email, se a conta existir.

    Um email sem conta não produz nada e não levanta erro: a view devolve sempre
    a mesma mensagem, para a resposta não revelar se o email está registado.
    """
    email = email.lower()
    user = user_get_by_email(email=email)
    if user:
        token_obj = PasswordResetToken.create_for_user(user)
        _send_password_reset_email(user, token_obj)
    # Sem "else" — mensagem devolvida pela view é sempre a mesma genérica,
    # independentemente de o email existir ou não (anti-enumeração).


def password_reset_confirm(*, token: str, new_password: str) -> None:
    """
    Define a password nova a partir do token do email.

    Marca o token como usado e corta todas as sessões da conta.

    Raises:
        ApplicationError: 400 com o código "invalid_link", "link_used" ou
        "link_expired", conforme o caso.
    """
    token_obj = PasswordResetToken.objects.select_related("user").filter(token=token).first()
    if not token_obj:
        raise ApplicationError("Invalid reset link.", extra={"status": 400}, code="invalid_link")

    if not token_obj.is_valid():
        if token_obj.used:
            raise ApplicationError(
                "This reset link was already used.", extra={"status": 400}, code="link_used",
            )
        raise ApplicationError(
            "This reset link has expired.", extra={"status": 400}, code="link_expired",
        )

    user = token_obj.user
    user.set_password(new_password)
    user.save()
    token_obj.used = True
    token_obj.save(update_fields=["used"])

    # Corte imediato: quem repõe a password espera que as sessões abertas nos
    # outros dispositivos caiam já, e não até 30 minutos depois (tokens.py).
    end_all_sessions(user=user)


# ─── CHANGE PASSWORD (autenticado) ─────────────────────────────────────────────

def ensure_password_changeable(*, user: User) -> None:
    """
    Recusa a mudança de password numa conta sem password utilizável (contas
    antigas com set_unusable_password()). É chamada pela view antes da
    validação do serializer, para esta mensagem ter prioridade sobre os
    erros dos campos.
    """
    if not user.has_usable_password():
        raise ApplicationError(
            "This account has no password set and cannot change one this way.",
            extra={"status": 400},
            code="no_password_set",
        )


def change_password(*, user: User, current_password: str, new_password: str) -> None:
    """
    Muda a password de uma conta autenticada, confirmando a actual.

    Corta todas as sessões depois de gravar, como na reposição por link.

    Raises:
        ApplicationError: 400 com o código "incorrect_password" se a password
        actual não corresponder.
    """
    if not user.check_password(current_password):
        raise ApplicationError(
            "Current password is incorrect.",
            extra={"status": 400, "field": "current_password"},
            code="incorrect_password",
        )

    user.set_password(new_password)
    user.save()

    # Como na reposição por link: o corte é imediato (tokens.py).
    end_all_sessions(user=user)

    logger.info("Password changed via settings: user_id=%s", user.id)
