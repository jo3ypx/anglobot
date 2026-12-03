"""
api/serializers/exam/assessment.py

Corpos dos endpoints do exame de nível (views/exam/assessment.py).

`session_id` é sempre a chave primária inteira de uma ExamSession
(models/exam/session.py), por isso é IntegerField em todos os serializers deste
ficheiro. Quase todos os campos são opcionais, com valores por omissão; os
serviços é que decidem o que fazer quando faltam.
"""
from __future__ import annotations

from rest_framework import serializers


class StartExamSerializer(serializers.Serializer):
    """Corpo do início (ou retoma) de um exame, por módulo."""

    # Variante, nível e módulo pedidos; `session_id` retoma uma sessão em curso.
    variant = serializers.CharField(required=False, allow_blank=True, default="UK")
    level = serializers.CharField(required=False, allow_blank=True, default="A1")
    module = serializers.CharField(required=False, allow_blank=True, default="listening")
    session_id = serializers.IntegerField(required=False, allow_null=True, default=None)
    # Ambiente do browser no arranque, para registo. Não é verificável no
    # servidor (ver api/models/exam/session.py:client_environment), por isso o
    # `max_length` é o do campo: sem ele, uma string maior passava a validação
    # e só rebentava ao gravar.
    environment = serializers.CharField(required=False, allow_blank=True, default="", max_length=20)
    fullscreen = serializers.BooleanField(required=False, allow_null=True, default=None)


class ScoreModuleSerializer(serializers.Serializer):
    """Corpo da correcção de um módulo no servidor: as respostas por pergunta."""

    session_id = serializers.IntegerField(required=False, allow_null=True, default=None)
    module = serializers.CharField(required=False, allow_blank=True, default="listening")
    answers = serializers.DictField(required=False, default=dict)


class SubmitModuleScoreSerializer(serializers.Serializer):
    """
    Corpo de submit_module_score e de submit_writing, que delega no mesmo
    endpoint.
    """

    session_id = serializers.IntegerField(required=False, allow_null=True, default=None)
    module = serializers.CharField(required=False, allow_null=True, default=None)
    score = serializers.FloatField(required=False, allow_null=True, default=None)


class SubmitSpeakingSerializer(serializers.Serializer):
    """Corpo da entrega do módulo de Speaking: transcrição e respostas."""

    session_id = serializers.IntegerField(required=False, allow_null=True, default=None)
    transcript = serializers.CharField(required=False, allow_blank=True, default="")
    answers = serializers.DictField(required=False, allow_null=True, default=dict)


class TranscribeSpeakingAnswerSerializer(serializers.Serializer):
    """
    Corpo da transcrição de uma resposta oral. O ficheiro de áudio vem em
    request.FILES e não por este serializer.
    """

    session_id = serializers.IntegerField(required=False, allow_null=True, default=None)
    # Pergunta a que a gravação responde.
    question_key = serializers.CharField(required=False, allow_blank=True, default="answer")


class SpeakingDialogueTurnSerializer(serializers.Serializer):
    """Corpo de um turno do diálogo de Speaking: o que o aluno disse, o cartão e o histórico."""

    transcript = serializers.CharField(required=False, allow_blank=True, default="")
    card_title = serializers.CharField(required=False, allow_blank=True, default="")
    card_bullets = serializers.ListField(required=False, allow_null=True, default=list)
    history = serializers.ListField(required=False, allow_null=True, default=list)


class ExamSpeakingLongTurnSerializer(serializers.Serializer):
    """
    Corpo do long turn de Speaking. `session_id` é obrigatório: sem sessão o
    pedido é recusado com 400 pelo próprio serializer.
    """

    session_id = serializers.IntegerField(required=True)


class SaveAnswersSerializer(serializers.Serializer):
    """Corpo da gravação de respostas parciais e da posição actual na sessão."""

    session_id = serializers.IntegerField(required=False, allow_null=True, default=None)
    answers = serializers.DictField(required=False, default=dict)
    current_exercise = serializers.IntegerField(required=False, allow_null=True, default=None)
    current_module = serializers.CharField(required=False, allow_null=True, default=None)


class AbandonExamSerializer(serializers.Serializer):
    """Corpo do abandono de um exame, com o motivo registado na sessão."""

    session_id = serializers.IntegerField(required=False, allow_null=True, default=None)
    reason = serializers.CharField(required=False, allow_blank=True, default="unknown")


class CompleteExamSerializer(serializers.Serializer):
    """Corpo da conclusão de um exame: só a sessão a fechar."""

    session_id = serializers.IntegerField(required=False, allow_null=True, default=None)
