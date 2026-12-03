"""
api/views/practice/saved_sections.py

  GET    /api/practice/saved-sections/?variant=[&skill=]  — as secções guardadas
  POST   /api/practice/saved-sections/  {"variant", "unit_code", "skill", "section"}
  DELETE /api/practice/saved-sections/<id>/

Serviço em services/practice/saved_sections.py; throttle "saved_sections".
"""
from __future__ import annotations

from rest_framework import serializers, status
from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import UserRateThrottle

from ...models import ReferenceSheet
from ...services.practice.saved_sections import saved_section_add, saved_section_remove, saved_sections_list

# Os skills aceites no pedido, tirados das opções do próprio modelo.
SKILLS = [choice for choice, _ in ReferenceSheet.SKILL_CHOICES]


class SavedSectionsThrottle(UserRateThrottle):
    """Limite de pedidos das secções guardadas (scope "saved_sections": 60 por minuto)."""

    scope = "saved_sections"


class SavedSectionsQuerySerializer(serializers.Serializer):
    """Parâmetros da listagem: variante e, opcionalmente, a ficha a filtrar."""

    variant = serializers.ChoiceField(choices=["UK", "US"], required=False, default="UK")
    skill = serializers.ChoiceField(choices=SKILLS, required=False, allow_blank=True, default="")


class SavedSectionAddSerializer(serializers.Serializer):
    """Corpo do guardar: a unidade, a ficha e a secção a guardar."""

    variant = serializers.ChoiceField(choices=["UK", "US"], required=False, default="UK")
    unit_code = serializers.CharField(max_length=50)
    skill = serializers.ChoiceField(choices=SKILLS)
    section = serializers.CharField(max_length=100)


@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
@throttle_classes([SavedSectionsThrottle])
def saved_sections(request):
    """
    Lista (GET) e guarda (POST) secções de fichas
    (/api/practice/saved-sections/).

    Guardar uma secção já guardada devolve 200 em vez de 201.
    """
    if request.method == "GET":
        query = SavedSectionsQuerySerializer(data=request.query_params)
        query.is_valid(raise_exception=True)
        data = query.validated_data
        return Response({"sections": saved_sections_list(
            user=request.user, variant=data["variant"], skill=data["skill"] or None,
        )})
    body = SavedSectionAddSerializer(data=request.data)
    body.is_valid(raise_exception=True)
    data = body.validated_data
    item, created = saved_section_add(
        user=request.user, variant=data["variant"], unit_code=data["unit_code"],
        skill=data["skill"], section=data["section"],
    )
    return Response(item, status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)


@api_view(["DELETE"])
@permission_classes([IsAuthenticated])
@throttle_classes([SavedSectionsThrottle])
def saved_section_delete(request, saved_id: int):
    """Retira uma secção guardada (DELETE /api/practice/saved-sections/<id>/)."""
    saved_section_remove(user=request.user, saved_id=saved_id)
    return Response(status=status.HTTP_204_NO_CONTENT)
