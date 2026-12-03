"""
api/serializers/translation/translation.py

Corpo do endpoint de tradução (views/translation/translation.py).
"""
from rest_framework import serializers


class TranslateTextSerializer(serializers.Serializer):
    """Corpo do pedido de tradução: o texto e a língua de destino."""

    # Texto a traduzir; obrigatório e não pode ser vazio.
    text = serializers.CharField(required=True, allow_blank=False)
    # Língua de destino da tradução.
    target_language = serializers.CharField(required=False, allow_blank=True, default="pt-PT")
