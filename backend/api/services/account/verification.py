"""
api/services/account/verification.py

Verificação de email: email com o link (enviado no registo, por
registration.py: finish_registration, e no reenvio), confirmação do token e
reenvio.
"""
from __future__ import annotations

import logging

from django.conf import settings
from django.contrib.auth.models import User

from ...core.exceptions import ApplicationError
from ...models import EmailVerificationToken, UserProfile
from ...selectors.account.auth import user_get_by_email
from .email import account_email_html as _email_html
from .email import account_email_text as _email_text
from .email import send_email as _send_email
from .tokens import _blacklist_all_user_tokens

logger = logging.getLogger("anglobot.auth")

def _send_verification_email(user: User, token_obj: EmailVerificationToken) -> None:
    """Envia o email de verificação, em HTML e em texto simples."""
    verify_url = f"{settings.FRONTEND_URL}/email-verify/{token_obj.token}"
    title = "Verify your email"
    body = "One click and the account is ready. This link works for the next 24 hours."
    cta = "Verify email"
    footer = "Didn't sign up for AngloBot? You can ignore this email — nothing was created."
    _send_email(
        to=user.email,
        subject="Verify your AngloBot email",
        html=_email_html(
            title=title,
            body_html="One click and the account is ready. This link works for the next "
                      "<strong style=\"color:#fff;\">24 hours</strong>.",
            cta_label=cta,
            cta_url=verify_url,
            footer=footer,
        ),
        text=_email_text(title=title, body=body, cta_label=cta, cta_url=verify_url, footer=footer),
        logo=True,
    )

def email_verify(*, token: str) -> None:
    """
    Marca o email da conta como verificado a partir do token do link.

    Marca o token como usado e põe os refresh tokens da conta na lista negra.
    Não corta os access tokens: o aluno está a seguir o link e segue para o
    onboarding na mesma sessão.

    Raises:
        ApplicationError: 400 com o código "invalid_link", "link_used" ou
        "link_expired", conforme o caso.
    """
    token_obj = EmailVerificationToken.objects.select_related("user").filter(token=token).first()
    if not token_obj:
        raise ApplicationError("Invalid verification link.", extra={"status": 400}, code="invalid_link")

    if not token_obj.is_valid():
        if token_obj.used:
            raise ApplicationError(
                "This verification link was already used.", extra={"status": 400}, code="link_used",
            )
        raise ApplicationError(
            "This verification link has expired.", extra={"status": 400}, code="link_expired",
        )

    user = token_obj.user
    token_obj.used = True
    token_obj.save(update_fields=["used"])

    profile, _ = UserProfile.objects.get_or_create(user=user)
    profile.email_verified = True
    profile.save(update_fields=["email_verified"])

    logger.info("Email verified: user_id=%s email=%s", user.id, user.email)

    _blacklist_all_user_tokens(user)


# Códigos de resposta do reenvio. A interface escolhe por eles o texto que
# mostra, em vez de mostrar a mensagem em inglês que vem no corpo: são os dois
# ramos que o reenvio deixa observar.
RESEND_SENT_CODE = "verification_resend_sent"
RESEND_ALREADY_VERIFIED_CODE = "email_already_verified"

_RESEND_MESSAGES = {
    RESEND_SENT_CODE: "If that email exists, a new verification link has been sent.",
    RESEND_ALREADY_VERIFIED_CODE: "Email is already verified.",
}


def email_verify_resend(*, email: str) -> tuple[str, str]:
    """
    Devolve (código, mensagem) a mostrar.

    São três ramos e dois códigos: o endereço que não existe e o que existe por
    confirmar respondem o mesmo, de propósito (não confirmar se o email existe);
    o endereço já confirmado responde de forma distinta, que é a única resposta
    do pacote a revelar algo sobre uma conta, e é deliberada — sem ela, quem já
    confirmou ficava à espera de uma mensagem que nunca chega.
    """
    email = (email or "").lower().strip()
    if not email:
        raise ApplicationError("email is required.", extra={"status": 400})

    user = user_get_by_email(email=email)
    if not user:
        return RESEND_SENT_CODE, _RESEND_MESSAGES[RESEND_SENT_CODE]

    profile = getattr(user, "profile", None)
    if profile and profile.email_verified:
        return (
            RESEND_ALREADY_VERIFIED_CODE,
            _RESEND_MESSAGES[RESEND_ALREADY_VERIFIED_CODE],
        )

    token_obj = EmailVerificationToken.create_for_user(user)
    _send_verification_email(user, token_obj)
    return RESEND_SENT_CODE, _RESEND_MESSAGES[RESEND_SENT_CODE]
