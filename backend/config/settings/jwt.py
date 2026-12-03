"""config/settings/jwt.py — SimpleJWT e cookie de refresh."""
from __future__ import annotations

from datetime import timedelta

from ..env import env

# Os tokens de autenticação: o de acesso dura meia hora e o de renovação uma
# semana; cada renovação emite um token novo e põe o anterior na lista negra.
SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=30),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=7),
    "ROTATE_REFRESH_TOKENS": True,
    "BLACKLIST_AFTER_ROTATION": True,
    "AUTH_HEADER_TYPES": ("Bearer",),
    "AUTH_TOKEN_CLASSES": ("rest_framework_simplejwt.tokens.AccessToken",),
}

# Usado por api/services/account/tokens.py:set_refresh_cookie ao definir o
# cookie HttpOnly do refresh token.
COOKIE_SAMESITE = env("COOKIE_SAMESITE", "Lax")
