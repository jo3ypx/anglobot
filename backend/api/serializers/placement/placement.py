"""
api/serializers/placement/placement.py

PlacementQuestionSerializer não tem nenhum consumidor: não é usado por
nenhuma view (o payload real enviado ao frontend é montado por
services/placement/placement_engine.py:serialise_question, não por este
serializer) nem pelo admin (PlacementQuestionAdmin, em admin.py, é um
ModelAdmin do Django, que não usa serializers DRF). Mantido apenas como
representação de referência do modelo.

session_id (nos dois serializers de acção abaixo) é sempre uma string —
o UUID da sessão guardada em cache (ver
services/placement/placement_session.py:_session_get/_session_set) —
ao contrário de exam.py/progress_check.py, onde session_id é o PK
inteiro de uma sessão persistida em BD. question_id é o PK inteiro de
PlacementQuestion (ver selectors/placement/placement.py:placement_question_get).
"""
from __future__ import annotations

from rest_framework import serializers

from ...models import PlacementQuestion


class PlacementQuestionSerializer(serializers.ModelSerializer):
    """
    Representação de uma PlacementQuestion, com os parâmetros IRT incluídos.

    Não tem consumidor: o payload enviado ao frontend é montado por
    services/placement/placement_engine.py:serialise_question.
    """

    # Aliases dos campos do modelo com os nomes usados no frontend.
    question = serializers.CharField(source="prompt", read_only=True)
    cefr_level = serializers.CharField(source="level", read_only=True)
    question_format = serializers.CharField(source="question_type", read_only=True)
    # Opções sempre como dicionário letra → texto.
    options = serializers.SerializerMethodField()

    class Meta:
        """Campos expostos; todos apenas de leitura."""

        model = PlacementQuestion
        fields = [
            "id",
            "question",
            "question_format",
            "question_type",
            "cefr_level",
            "level",
            "skill",
            "difficulty",
            "discrimination",
            "guessing",
            "topic",
            "content_group",
            "options",
        ]
        read_only_fields = fields

    def get_options(self, obj: PlacementQuestion) -> dict:
        """Opções da pergunta como dicionário letra → texto."""
        return obj.options_as_dict()


class AbandonPlacementSerializer(serializers.Serializer):
    """Corpo do abandono do teste de nivelamento."""

    # UUID da sessão guardada em cache.
    session_id = serializers.CharField(required=False, allow_blank=True, default="")


class SubmitPlacementAnswerSerializer(serializers.Serializer):
    """Corpo da resposta a uma pergunta do teste de nivelamento."""

    # UUID da sessão guardada em cache.
    session_id = serializers.CharField(required=False, allow_blank=True, default="")
    # Chave primária da PlacementQuestion respondida.
    question_id = serializers.IntegerField(required=False, allow_null=True, default=None)
    # Resposta dada pelo aluno.
    answer = serializers.CharField(required=False, allow_blank=True, default="")
