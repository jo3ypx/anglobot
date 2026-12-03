"""api/views/tts/tts.py — Text-to-Speech (Piper)"""
from __future__ import annotations
from django.http import HttpResponse
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import UserRateThrottle

from ...core.exception_handlers import error_payload

from ...serializers.tts.tts import SynthesizeSpeechSerializer
from ...services.tts.tts import speech_synthesize


class TTSThrottle(UserRateThrottle):
    """Limite por utilizador (scope "tts" em DEFAULT_THROTTLE_RATES)."""

    scope = "tts"


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def synthesize_speech(request):
    """
    POST /api/tts/

    Sintetiza `text` com a voz `voice_id` (Piper) e devolve o áudio WAV.
    Requer autenticação.
    """
    throttle = TTSThrottle()
    if not throttle.allow_request(request, None):
        return Response(error_payload("Too many requests. Please slow down.", "throttled"), status=429)

    serializer = SynthesizeSpeechSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data

    audio = speech_synthesize(
        text=data["text"],
        voice_id=data["voice_id"],
    )

    return HttpResponse(audio, content_type="audio/wav")
