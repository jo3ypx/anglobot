"""
api/serializers/user/progress.py

Corpos dos endpoints do progresso do aluno (views/user/progress.py):
inicialização, actualização, marcação de recursos vistos e relógio de estudo.
"""
from rest_framework import serializers


class InitUserProgressSerializer(serializers.Serializer):
    """Corpo da criação do progresso de uma variante, no fim do onboarding."""

    # Variante, nível inicial do roadmap e voz escolhida para o bot.
    variant = serializers.CharField(required=False, allow_blank=True, default="UK")
    current_roadmap_level = serializers.CharField(required=False, allow_blank=True, default="A1")
    bot_voice = serializers.CharField(required=False, allow_blank=True, default="")


class UpdateUserProgressSerializer(serializers.Serializer):
    """
    Corpo da actualização do progresso: apenas a voz do bot.

    Os steps e as unidades não são marcados por aqui — o servidor conclui o step
    no fim do guião (services/lesson/script/completion.py) e a unidade quando o
    Progress Check é aprovado. Campos não declarados aqui são ignorados.
    """

    # Variante a actualizar e voz do bot.
    variant = serializers.CharField(required=False, allow_blank=True, default="UK")
    bot_voice = serializers.CharField(required=False, allow_blank=True, allow_null=True, default=None)


class MarkResourceSeenSerializer(serializers.Serializer):
    """Corpo da marcação de um recurso de step como já visto pelo aluno."""

    # Variante, unidade e recurso visto.
    variant = serializers.CharField(required=False, allow_blank=True, default="UK")
    unit_code = serializers.CharField(required=True, allow_blank=False)
    resource_key = serializers.CharField(required=True, allow_blank=False)


class StudyPingSerializer(serializers.Serializer):
    """Corpo de um envio do relógio de estudo: segundos confirmados e fuso do browser."""

    # Segundos a somar, no máximo uma hora por envio.
    seconds = serializers.IntegerField(min_value=0, max_value=3600)
    timezone = serializers.CharField(required=False, allow_blank=True, default="", max_length=64)
