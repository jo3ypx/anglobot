"""
api/serializers/progress_check/progress_check.py

Corpos dos endpoints do Progress Check (views/progress_check/progress_check.py).

Os campos são os mesmos de serializers/exam/assessment.py nos endpoints com a
mesma forma. `session_id` é sempre a chave primária inteira de uma
ProgressCheckSession (models/progress_check/session.py).
"""
from __future__ import annotations

from rest_framework import serializers


class StartProgressCheckSerializer(serializers.Serializer):
    """Corpo do início (ou retoma) de um Progress Check, por módulo."""

    # Unidade, variante e módulo pedidos; `session_id` retoma uma sessão em curso.
    unit_code = serializers.CharField(required=False, allow_blank=True, allow_null=True, default=None)
    variant = serializers.CharField(required=False, allow_blank=True, default="UK")
    module = serializers.CharField(required=False, allow_blank=True, default="listening")
    session_id = serializers.IntegerField(required=False, allow_null=True, default=None)
    # Ambiente do browser no arranque, para registo. Não é verificável no
    # servidor (ver api/models/exam/session.py:client_environment), por isso o
    # `max_length` é o do campo: sem ele, uma string maior passava a validação
    # e só rebentava ao gravar.
    environment = serializers.CharField(required=False, allow_blank=True, default="", max_length=20)
    fullscreen = serializers.BooleanField(required=False, allow_null=True, default=None)


class AbandonProgressCheckSerializer(serializers.Serializer):
    """Corpo do abandono de um Progress Check, com o motivo registado na sessão."""

    session_id = serializers.IntegerField(required=False, allow_null=True, default=None)
    reason = serializers.CharField(required=False, allow_blank=True, default="unknown")


class SaveProgressCheckAnswersSerializer(serializers.Serializer):
    """Corpo da gravação de respostas parciais e da posição actual na sessão."""

    session_id = serializers.IntegerField(required=False, allow_null=True, default=None)
    answers = serializers.DictField(required=False, default=dict)
    current_exercise = serializers.IntegerField(required=False, allow_null=True, default=None)
    current_module = serializers.CharField(required=False, allow_null=True, default=None)


class TranscribeProgressCheckSpeakingAnswerSerializer(serializers.Serializer):
    """
    Corpo da transcrição de uma resposta oral. O ficheiro de áudio vem em
    request.FILES e não por este serializer.
    """

    session_id = serializers.IntegerField(required=False, allow_null=True, default=None)
    # Pergunta a que a gravação responde.
    question_key = serializers.CharField(required=False, allow_blank=True, default="answer")


class ScoreProgressCheckModuleSerializer(serializers.Serializer):
    """Corpo da correcção de um módulo no servidor: as respostas por pergunta."""

    session_id = serializers.IntegerField(required=False, allow_null=True, default=None)
    module = serializers.CharField(required=False, allow_blank=True, default="listening")
    answers = serializers.DictField(required=False, default=dict)


class CompleteProgressCheckSerializer(serializers.Serializer):
    """Corpo da conclusão de um Progress Check: só a sessão a fechar."""

    session_id = serializers.IntegerField(required=False, allow_null=True, default=None)
