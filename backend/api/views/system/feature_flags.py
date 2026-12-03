"""
api/views/system/feature_flags.py

Endpoint de leitura para o frontend saber que feature flags estão
ligados neste momento — ver api/selectors/system/feature_flags.py para
a lógica (incluindo a regra especial do exam_guard_disabled).

IsAuthenticated (não IsAdminUser) porque os consumidores no frontend
(botão da Word of the Day, guard do exame) já vivem atrás de login —
não há necessidade de ser público, mas também não precisa de ser
staff-only: o valor é só um booleano de leitura, quem decide o valor
continua a ser só o Django Admin.
"""
from __future__ import annotations

from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from ...selectors.system.feature_flags import get_feature_flags


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def feature_flags_view(request):
    """Estado efectivo dos feature flags, lido por get_feature_flags()."""
    return Response(get_feature_flags())
