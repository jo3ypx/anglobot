"""
api/core/authentication.py

Classe de autenticação usada pela API: a do SimpleJWT, mais a verificação de
que o access token foi emitido depois do último corte de sessões da conta
(UserProfile.sessions_valid_from).

"Terminar sessão em todos os dispositivos" põe os refresh tokens na lista
negra, mas um access token não é revogável e continuaria válido até expirar
(ACCESS_TOKEN_LIFETIME, 30 minutos). A verificação feita aqui recusa esses
tokens com 401 no pedido seguinte.

Custo: uma leitura de `sessions_valid_from` por pedido autenticado. Contas com
esse campo a NULL não chegam a fazer comparação.

Registada em REST_FRAMEWORK["DEFAULT_AUTHENTICATION_CLASSES"]
(config/settings/rest_framework.py).
"""
from __future__ import annotations

from datetime import datetime, timezone

from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import AuthenticationFailed

from ..models import UserProfile


class SessionCutoffJWTAuthentication(JWTAuthentication):
    """JWTAuthentication que recusa tokens emitidos antes do corte de sessões."""

    def get_user(self, validated_token):
        """
        Utilizador do token, depois de comparar `iat` com o corte de sessões.

        Args:
            validated_token: token já validado pelo SimpleJWT.

        Returns:
            O utilizador do token.

        Raises:
            AuthenticationFailed: com o código "session_ended", se o token tiver
            sido emitido antes de UserProfile.sessions_valid_from.
        """
        user = super().get_user(validated_token)

        # Tokens sem `iat` (não emitidos por esta app) passam sem verificação.
        issued_at = validated_token.get("iat")
        if issued_at is None:
            return user

        # cutoff: instante do último corte de sessões da conta, ou None se a
        # conta nunca cortou sessões (ou não tem perfil).
        cutoff = (
            UserProfile.objects.filter(user=user)
            .values_list("sessions_valid_from", flat=True)
            .first()
        )
        if cutoff is None:
            return user

        # issued: instante de emissão do token, em UTC.
        issued = datetime.fromtimestamp(int(issued_at), tz=timezone.utc)
        # `<` e não `<=`, com o corte truncado ao segundo: um token emitido no
        # mesmo segundo do corte é aceite (é o do pedido que provocou o corte
        # ou o do login imediatamente a seguir).
        if issued < cutoff.replace(microsecond=0):
            raise AuthenticationFailed(
                "This session was ended. Please log in again.",
                code="session_ended",
            )
        return user
