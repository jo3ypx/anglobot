"""config/settings/hcaptcha.py — hCaptcha (verificação anti-bot em register/login/password-reset)."""
from __future__ import annotations

from ..env import env

# A chave secreta com que o servidor valida o desafio. Por omissão, a chave de
# teste do hCaptcha, que aceita sempre.
HCAPTCHA_SECRET = env(
    "HCAPTCHA_SECRET",
    "0x0000000000000000000000000000000000000000",
)
# A chave pública que o browser usa para desenhar o desafio, de teste pela
# mesma razão.
HCAPTCHA_SITEKEY = env("HCAPTCHA_SITEKEY", "10000000-ffff-ffff-ffff-000000000001")
