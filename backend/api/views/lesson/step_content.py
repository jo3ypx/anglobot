"""
api/views/lesson/step_content.py

  GET /api/lesson/step-content/?unit_id=A1_U1&step=grammar_in_context&variant=UK
      — o conteúdo de um step concluído, para o modal do roadmap
        (selectors/lesson/step_content.py).
"""
from __future__ import annotations

from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from ...core.exceptions import ApplicationError
from ...selectors.lesson.step_content import step_content_get


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def get_step_content(request):
    """
    Conteúdo de um step já concluído, para o modal de material de estudo
    (GET /api/lesson/step-content/). Um step por concluir dá 404.
    """
    unit_code = (request.query_params.get("unit_id") or "").strip()
    step = (request.query_params.get("step") or "").strip()
    variant = (request.query_params.get("variant") or "UK").strip().upper()
    if not unit_code or not step or variant not in ("UK", "US"):
        raise ApplicationError("unit_id, step and variant (UK/US) are required", extra={"status": 400})
    return Response(step_content_get(user=request.user, unit_code=unit_code, step=step, variant=variant))
