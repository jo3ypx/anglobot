"""api/views/account/support.py — Report a problem"""
from __future__ import annotations

from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import UserRateThrottle

from ...serializers.account.support import ReportBugSerializer
from ...services.account.support import bug_report_submit


class BugReportThrottle(UserRateThrottle):
    """Limite de pedidos do relato de problemas (scope "bug_report": 5 por hora)."""

    scope = "bug_report"


@api_view(["POST"])
@permission_classes([IsAuthenticated])
@throttle_classes([BugReportThrottle])
def report_bug(request):
    """
    POST /api/support/report-bug/

    Body: {"description": str} — obrigatório, escrito pelo utilizador.
    "page"/"user_agent" vêm do próprio pedido (navigator.userAgent +
    rota actual via useLocation() no frontend), nunca pedidos ao
    utilizador — ver Sidebar.tsx.
    """
    serializer = ReportBugSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    bug_report_submit(
        user=request.user,
        description=serializer.validated_data["description"],
        page=serializer.validated_data["page"],
        user_agent=request.META.get("HTTP_USER_AGENT", ""),
    )

    return Response({"status": "sent"})
