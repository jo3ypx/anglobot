"""
api/services/account/captcha.py

Verificação do hCaptcha, exigida no registo, no login e no pedido de reposição
de password.
"""
from __future__ import annotations

import json
import logging
import urllib.parse
import urllib.request

from django.conf import settings

logger = logging.getLogger("anglobot.captcha")

def verify_hcaptcha(token: str) -> bool:
    """
    Confirma um token de hCaptcha contra a API do serviço.

    Args:
        token: o valor enviado pelo browser; vazio devolve False sem chamada.

    Returns:
        True se o hCaptcha aceitou o token.

        Se a chamada falhar (rede, timeout ou resposta inválida), o erro é
        registado e o valor devolvido é `settings.DEBUG`: em desenvolvimento o
        pedido passa, em produção é recusado.
    """
    if not token:
        return False

    data = urllib.parse.urlencode({
        "secret": settings.HCAPTCHA_SECRET,
        "response": token,
    }).encode()

    try:
        req = urllib.request.Request(
            "https://hcaptcha.com/siteverify",
            data=data,
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=5) as resp:
            result = json.loads(resp.read())
            return result.get("success", False)
    except Exception as exc:
        # A falha fica registada: sem isto, uma API em baixo ou uma
        # HCAPTCHA_SECRET mal configurada bloqueariam todos os registos sem
        # deixar rasto nos logs.
        logger.error("[hCaptcha] Verification request failed: %s", exc)
        return settings.DEBUG
