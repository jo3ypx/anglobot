"""
api/serializers/chat/chat.py

Corpos dos endpoints de conversa (views/chat/chat.py): a mensagem enviada ao
bot e o pedido de sugestões de resposta no free talk.
"""
from __future__ import annotations

from rest_framework import serializers


class ChatRequestSerializer(serializers.Serializer):
    """Corpo de POST /api/chat/: a mensagem do aluno e o contexto da conversa."""

    # Mensagem escrita pelo aluno; obrigatória e não pode ser vazia.
    message = serializers.CharField(required=True, allow_blank=False)
    # Turnos anteriores da conversa, cada um um dicionário.
    history = serializers.ListField(
        child=serializers.DictField(),
        required=False,
        default=list,
    )
    # Contexto da conversa ("free-talk", lição, ...).
    mode = serializers.CharField(
        required=False, allow_blank=True, allow_null=True, default="free-talk",
    )
    # Step da lição, quando a conversa pertence a uma lição.
    step_id = serializers.CharField(
        required=False, allow_blank=True, allow_null=True, default=None,
    )
    # Dados da lição em curso passados ao prompt.
    lesson_context = serializers.DictField(required=False, default=dict)
    # Variante de inglês, que define a persona do bot.
    variant = serializers.CharField(
        required=False, allow_blank=True, allow_null=True, default="UK",
    )


class FreeTalkSuggestedRepliesSerializer(serializers.Serializer):
    """Corpo do pedido de sugestões de resposta no free talk."""

    # Turnos anteriores da conversa.
    history = serializers.ListField(
        child=serializers.DictField(), required=False, default=list,
    )
    # Tema da conversa quando o free talk vem de conteúdo guardado (palavra do
    # dia, My Vocabulary, …): as sugestões ficam nesse tema.
    topic = serializers.CharField(required=False, default="", allow_blank=True, max_length=2000)
