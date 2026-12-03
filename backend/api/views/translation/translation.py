"""api/views/translation/translation.py — Translation"""
from __future__ import annotations

import logging

from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import UserRateThrottle

from ...core.exception_handlers import error_payload
from ...core.exceptions import ApplicationError

from ...serializers.translation.translation import TranslateTextSerializer

logger = logging.getLogger("anglobot.translation")


class TranslateThrottle(UserRateThrottle):
    """Limite de pedidos da tradução (scope "translate": 60 por minuto)."""

    scope = "translate"


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def translate_text(request):
    """
    POST /api/translate/

    Traduz texto do inglês para a língua nativa do utilizador. Requer
    autenticação, para o serviço de tradução não ser usado anonimamente.
    Uma falha do serviço de tradução responde 502; o browser mostra
    "translationUnavailable".
    """
    throttle = TranslateThrottle()
    if not throttle.allow_request(request, None):
        return Response(error_payload("Too many requests. Please slow down.", "throttled"), status=429)

    serializer = TranslateTextSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data

    try:
        from ...services.translation.translation import translate
        translated = translate(data["text"], data["target_language"])
        return Response({"translatedText": translated, "target_language": data["target_language"]})
    except Exception as exc:
        # Só chega aqui o que o translate() não apanhe: ele devolve o texto
        # original quando a tradução falha, e nesse caminho a resposta é 200
        # com o inglês, indistinguível de uma tradução a sério
        # (services/translation/translation.py).
        logger.error("[Translation] translate() failed: %s", exc)
        raise ApplicationError(
            "Translation service unavailable.",
            extra={"status": 502},
            code="translation_unavailable",
        ) from exc
