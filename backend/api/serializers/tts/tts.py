"""
api/serializers/tts/tts.py

Corpo do endpoint de síntese de fala (views/tts/tts.py).
"""
from rest_framework import serializers


class SynthesizeSpeechSerializer(serializers.Serializer):
    """Corpo do pedido de síntese de fala: o texto e a voz a usar."""

    # Texto a sintetizar.
    text = serializers.CharField(required=False, allow_blank=True, default="")
    # Identificador da voz pedida.
    voice_id = serializers.CharField(required=False, allow_blank=True, default="en-US-female-1")
