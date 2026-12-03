"""
api/serializers/user/vocabulary.py

O corpo do *Guardar* da Word of the Day (POST /api/vocabulary/add/).
"""
from rest_framework import serializers


class AddVocabularyWordSerializer(serializers.Serializer):
    """Corpo do guardar de uma palavra: a palavra e tudo o que a página mostrou dela."""

    # Palavra a guardar, com a variante e o nível em que foi mostrada.
    word = serializers.CharField(max_length=255)
    variant = serializers.ChoiceField(choices=["UK", "US"], required=False, default="UK")
    level = serializers.CharField(max_length=10, required=False, default="A1")
    definitions = serializers.ListField(
        child=serializers.CharField(allow_blank=True, max_length=2000), required=False, default=list, max_length=20,
    )
    examples = serializers.ListField(
        child=serializers.CharField(allow_blank=True, max_length=2000), required=False, default=list, max_length=20,
    )
    # As marcas da palavra (fonética, tipo, plural, phrasal verb, idiom); o
    # serviço só guarda as conhecidas (services/user/vocabulary.py:DETAIL_KEYS).
    details = serializers.DictField(required=False, default=dict)
