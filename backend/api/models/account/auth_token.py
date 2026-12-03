"""
api/models/account/auth_token.py

Tokens de uso único enviados por email: PasswordResetToken (reposição de
password, válido 30 minutos) e EmailVerificationToken (verificação de email,
válido 24 horas).

Os dois têm a mesma estrutura e a mesma forma de utilização: create_for_user()
apaga os tokens por usar da conta e cria um novo; is_valid() verifica o estado
e o prazo.

O token anterior é apagado, e não marcado como usado, para o `used` querer
dizer uma coisa só: consumido por quem seguiu a ligação. Marcá-lo fazia a
ligação substituída responder como ligação já usada, e o ecrã dessa resposta
diz que o endereço está confirmado e manda entrar — a quem ainda o tem por
confirmar e vai ser recusado na entrada. Apagado, responde como ligação
inexistente, cujo ecrã oferece pedir uma ligação nova.
"""
import secrets as _secrets
from datetime import timedelta

from django.conf import settings
from django.db import models
from django.utils import timezone

from ..base import CreatedAtModel


class PasswordResetToken(CreatedAtModel):
    """Token de reposição de password, de uso único e válido 30 minutos."""

    # Conta a que o token pertence; apagar a conta apaga os tokens.
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="password_reset_tokens",
    )
    # Valor aleatório enviado no link do email; único em toda a tabela.
    token = models.CharField(max_length=64, unique=True, db_index=True)
    # True depois de quem recebeu a ligação a ter seguido.
    used = models.BooleanField(default=False)

    class Meta:
        """Nomes apresentados no Django admin."""

        verbose_name = "Password Reset Token"
        verbose_name_plural = "Password Reset Tokens"

    def __str__(self):
        """Identificação da linha no admin: utilizador e tipo de token."""
        return f"{self.user.username} — reset token"

    @classmethod
    def create_for_user(cls, user):
        """
        Cria um token novo para o utilizador, apagando os anteriores por usar.

        Args:
            user: a conta que pediu a reposição.

        Returns:
            O PasswordResetToken criado, com 48 bytes aleatórios em base64
            urlsafe.
        """
        cls.objects.filter(user=user, used=False).delete()
        return cls.objects.create(user=user, token=_secrets.token_urlsafe(48))

    def is_valid(self):
        """True se o token ainda não foi usado e tem menos de 30 minutos."""
        return not self.used and timezone.now() < self.created_at + timedelta(minutes=30)


class EmailVerificationToken(CreatedAtModel):
    """Token de verificação de email, de uso único e válido 24 horas."""

    # Conta a que o token pertence; apagar a conta apaga os tokens.
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="email_verification_tokens",
    )
    # Valor aleatório enviado no link do email; único em toda a tabela.
    token = models.CharField(max_length=64, unique=True, db_index=True)
    # True depois de quem recebeu a ligação a ter seguido.
    used = models.BooleanField(default=False)

    class Meta:
        """Nomes apresentados no Django admin."""

        verbose_name = "Email Verification Token"
        verbose_name_plural = "Email Verification Tokens"

    def __str__(self):
        """Identificação da linha no admin: utilizador e tipo de token."""
        return f"{self.user.username} — email verify token"

    @classmethod
    def create_for_user(cls, user):
        """
        Cria um token novo para o utilizador, apagando os anteriores por usar.

        Args:
            user: a conta a verificar.

        Returns:
            O EmailVerificationToken criado, com 48 bytes aleatórios em base64
            urlsafe.
        """
        cls.objects.filter(user=user, used=False).delete()
        return cls.objects.create(user=user, token=_secrets.token_urlsafe(48))

    def is_valid(self):
        """True se o token ainda não foi usado e tem menos de 24 horas."""
        return not self.used and timezone.now() < self.created_at + timedelta(hours=24)
