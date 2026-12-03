"""
api/services/account/registration.py

Registo de conta: criação do User e do UserProfile, conclusão do registo (token
de verificação e email com a ligação) e o email enviado a quem tenta
registar-se com um email que já tem conta.

O registo não emite tokens de sessão: quem se regista confirma o endereço e
entra pelo login.
"""
from __future__ import annotations

import logging

from django.conf import settings
from django.contrib.auth.models import User
from django.db import transaction

from ...models import EmailVerificationToken, UserProfile
from .email import account_email_html as _email_html
from .email import account_email_text as _email_text
from .email import send_email as _send_email
from .verification import _send_verification_email

logger = logging.getLogger("anglobot.auth")

def _send_already_registered_email(email: str) -> None:
    """Envia o email de "já tem conta", em HTML e em texto simples."""
    login_url = f"{settings.FRONTEND_URL}/login"
    title = "You already have an account"
    body = ("Someone tried to sign up with this address. If that was you, log in instead — "
            "the progress is where you left it.")
    cta = "Log in"
    footer = "If it wasn't you, you can ignore this email — the account hasn't changed."
    _send_email(
        to=email,
        subject="AngloBot — you already have an account",
        html=_email_html(
            title=title, body_html=body, cta_label=cta, cta_url=login_url, footer=footer,
        ),
        text=_email_text(title=title, body=body, cta_label=cta, cta_url=login_url, footer=footer),
        logo=True,
    )

def notify_already_registered(*, email: str) -> None:
    """
    Avisa por email quem tentou registar-se com um email que já tem conta.

    A view devolve a mesma resposta 201 de um registo novo, para não revelar
    que a conta existe.
    """
    _send_already_registered_email(email)


def user_register(
    *, email: str, password: str, terms_accepted: bool, two_factor_requested: bool = False,
) -> User:
    """
    Cria a conta e o perfil, com a password em hash e a data de aceitação dos
    termos.

    Idempotente por email: se já existir uma conta com este email, devolve-a
    em vez de criar uma duplicada. Quem trata esse caso é a register_view, que
    o dá por "já registado" e envia sempre a mesma resposta genérica, para não
    revelar se o email já existe.
    """
    from django.utils import timezone

    existing = User.objects.filter(email__iexact=email).first()
    if existing:
        return existing

    # As duas escritas numa transacção: sem ela, uma falha na segunda deixava
    # um User sem UserProfile, e o `existing` acima devolve-o nas tentativas
    # seguintes sem criar o perfil que falta.
    with transaction.atomic():
        user = User.objects.create_user(
            username=email, email=email, password=password, is_active=True,
        )
        UserProfile.objects.create(
            user=user,
            terms_accepted=terms_accepted,
            terms_accepted_at=timezone.now() if terms_accepted else None,
            two_factor_requested=two_factor_requested,
        )
    return user


def finish_registration(*, user: User, client_ip: str) -> None:
    """
    Chamado depois de user_register já ter criado o User+UserProfile.
    Cria o token de verificação e envia o email.

    Não emite tokens de sessão: o registo não autentica ninguém (ver
    views/account/auth.py: register_view).
    """
    logger.info("New account registered: user_id=%s email=%s ip=%s", user.id, user.email, client_ip)

    token_obj = EmailVerificationToken.create_for_user(user)
    _send_verification_email(user, token_obj)
