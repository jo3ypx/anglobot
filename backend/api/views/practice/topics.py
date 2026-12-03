"""
api/views/practice/topics.py — o tema da conversa livre do "Suggested for you"

  GET /api/practice/grammar/next/     {"entry": {"unit_code", "level", "grammar_point"} | None}
  GET /api/practice/listening/next/   {"entry": {"unit_code", "level", "unit_title", "transcript"} | None}
  GET /api/practice/reading/next/     {"entry": {"unit_code", "level", "unit_title", "full_text"} | None}

Cada um lê o próximo exercício desse skill no banco do Practice
(selectors/practice/topics.py). "Nada para praticar" é 200 com entry None.
"""
from __future__ import annotations

from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from ...selectors.practice.topics import grammar_topic_next, listening_topic_next, reading_topic_next


def _entry(request, selector):
    """
    Aplica um selector de tópico aos parâmetros do pedido (variante e nível) e
    devolve-o na resposta; `None` quando não há tópico disponível.
    """
    variant = request.query_params.get("variant", "UK")
    level = request.query_params.get("level") or None
    return Response({"entry": selector(user=request.user, variant=variant, level=level)})


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def get_practice_grammar_next(request):
    """Tópico de gramática seguinte do Practice."""
    return _entry(request, grammar_topic_next)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def get_practice_listening_next(request):
    """Tópico de compreensão oral seguinte do Practice."""
    return _entry(request, listening_topic_next)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def get_practice_reading_next(request):
    """Tópico de leitura seguinte do Practice."""
    return _entry(request, reading_topic_next)
