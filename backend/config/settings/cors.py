"""config/settings/cors.py — django-cors-headers."""
from __future__ import annotations

from ..env import env_list

# As origens de onde o browser pode chamar a API. Por omissão, o servidor de
# desenvolvimento do frontend.
CORS_ALLOWED_ORIGINS = env_list(
    "CORS_ALLOWED_ORIGINS",
    "http://localhost:5173,http://127.0.0.1:5173",
)
# Nunca se abre a API a qualquer origem: a lista acima é a única porta.
CORS_ALLOW_ALL_ORIGINS = False
# O cookie do refresh token viaja nos pedidos, por isso as credenciais têm de
# ser permitidas.
CORS_ALLOW_CREDENTIALS = True
