"""api/views/user/interests.py — Interests"""
from __future__ import annotations
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from ...selectors.user.interests import interests_active_list


@api_view(["GET"])
@permission_classes([AllowAny])
def get_interests(request):
    """
    Lista pública de interesses disponíveis.

    AllowAny — esta lista é estática e não contém dados de utilizadores.
    É necessária sem autenticação porque é chamada durante o onboarding,
    antes de o utilizador ter um token configurado.
    """
    return Response(interests_active_list())
