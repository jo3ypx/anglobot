"""
api/serializers/user/audio_recordings.py

Corpos dos endpoints das gravações de áudio do aluno
(views/user/audio_recordings.py).
"""
from rest_framework import serializers


class SaveRecordingSerializer(serializers.Serializer):
    """
    Corpo da gravação de áudio. O ficheiro vem em request.FILES e não por este
    serializer; um valor não numérico em `duration` faz o pedido falhar com 400.
    """

    # Unidade, variante e tipo da gravação.
    unit_id = serializers.CharField(required=False, allow_blank=True, allow_null=True, default=None)
    variant = serializers.CharField(required=False, allow_blank=True, default="UK")
    recording_type = serializers.CharField(required=False, allow_blank=True, default="reading")
    # Step da lição que produziu a gravação; vazio quando veio do Practice, o
    # que mantém as duas origens separadas nas listas.
    step = serializers.CharField(required=False, allow_blank=True, default="")
    # Exercício oral de origem ("bank:<id>" no Practice, "<step>:<unidade>"
    # numa lição): é por ele que o tecto de gravações da parte oral é contado.
    exercise_key = serializers.CharField(required=False, allow_blank=True, default="")
    # keep=True acrescenta a leitura às gravações guardadas; com False, a
    # gravação substitui a leitura já existente para a unidade.
    keep = serializers.BooleanField(required=False, default=False)
    # Duração em segundos, medida no browser.
    duration = serializers.FloatField(required=False, default=0)


class DeleteRecordingSerializer(serializers.Serializer):
    """
    Corpo da eliminação de uma gravação.

    `recording_id` é opcional porque a view também o aceita nos parâmetros da
    query (num DELETE sem corpo) e trata a ausência dos dois como erro.
    """

    # Gravação a apagar.
    recording_id = serializers.IntegerField(required=False, allow_null=True, default=None)
