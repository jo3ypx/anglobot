"""
api/serializers/account/support.py

Corpo do envio de relatos de problema (views/account/support.py).
"""
from rest_framework import serializers


class ReportBugSerializer(serializers.Serializer):
    """
    Corpo de POST /api/support/report-bug/.

    O user agent não é aceite no corpo do pedido: a view lê-o de request.META.
    """

    # Descrição do problema; obrigatória e não pode ser vazia.
    description = serializers.CharField(required=True, allow_blank=False)
    # Página onde o problema ocorreu.
    page = serializers.CharField(required=False, allow_blank=True, default="")
