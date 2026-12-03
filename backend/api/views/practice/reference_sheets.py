"""
api/views/practice/reference_sheets.py

  GET /api/practice/reference-sheets/?skill=&variant=&unit_id=  — fichas de
      conteúdo desbloqueadas de uma skill (selectors/practice/reference_sheets.py).
      `unit_id` é opcional e limita a uma unidade: é o que o botão de material
      de estudo dentro de um exercício usa, para abrir só a ficha da unidade
      desse exercício em vez de todas.
"""
from __future__ import annotations

from rest_framework import serializers
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from ...models import ReferenceSheet
from ...selectors.practice.reference_sheets import reference_sheets_for


class ReferenceSheetsQuerySerializer(serializers.Serializer):
    """Parâmetros do pedido das fichas: skill, variante e, opcionalmente, a unidade e a secção."""

    skill = serializers.ChoiceField(choices=[choice for choice, _ in ReferenceSheet.SKILL_CHOICES])
    variant = serializers.ChoiceField(choices=["UK", "US"], required=False, default="UK")
    unit_id = serializers.CharField(required=False, allow_blank=True, default="")
    section_id = serializers.CharField(required=False, allow_blank=True, default="")


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def get_reference_sheets(request):
    """Fichas da skill nas unidades que o aluno já desbloqueou."""
    serializer = ReferenceSheetsQuerySerializer(data=request.query_params)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data
    return Response({"sheets": reference_sheets_for(
        user=request.user, skill=data["skill"], variant=data["variant"],
        unit_id=data["unit_id"] or None,
        section_id=data["section_id"] or None,
    )})
