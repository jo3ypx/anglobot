"""
api/serializers/account/two_factor.py

Corpos dos endpoints da verificação em dois passos
(views/account/two_factor.py).
"""
from rest_framework import serializers


class TwoFactorEnableSerializer(serializers.Serializer):
    """Corpo de POST /api/auth/2fa/enable/."""

    # Código de 6 dígitos da aplicação de autenticação.
    code = serializers.CharField(required=False, allow_blank=True, default="")


class TwoFactorPasswordConfirmSerializer(serializers.Serializer):
    """
    Corpo dos endpoints que só pedem a password actual para confirmar a acção:
    POST /api/auth/2fa/disable/ e POST /api/auth/2fa/regenerate-backup-codes/.
    """

    # Password actual da conta, verificada exactamente como chega.
    password = serializers.CharField(
        required=False, allow_blank=True, default="", trim_whitespace=False,
    )


class TwoFactorLoginVerifySerializer(serializers.Serializer):
    """
    Corpo do segundo passo do login (POST /api/auth/2fa/login-verify/).

    O endpoint é AllowAny: esta é a única validação de forma antes de
    services/account/two_factor.py:two_factor_verify_login verificar o token
    assinado.
    """

    # Token assinado emitido no primeiro passo do login.
    two_factor_token = serializers.CharField(required=False, allow_blank=True, default="")
    # Código TOTP ou código de recuperação.
    code = serializers.CharField(required=False, allow_blank=True, default="")
