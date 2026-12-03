"""
api/services/account/profile.py

Escrita do perfil da conta autenticada: criação, actualização, variante activa
e username.
"""
from __future__ import annotations

from django.contrib.auth.models import User

from ...core.exceptions import ApplicationError
from ...models import UserProfile


def profile_get_or_create(*, user: User) -> UserProfile:
    """Perfil da conta, criando-o com os valores por omissão se ainda não existir."""
    profile, _ = UserProfile.objects.get_or_create(user=user)
    return profile


def profile_update(*, profile: UserProfile, validated_data: dict) -> UserProfile:
    """
    Grava os campos do perfil e os campos do User associado.

    Os campos `first_name`, `last_name` e `username` são declarados no
    serializer com `source="user.xxx"`; o DRF não escreve campos com source
    pontilhado, por isso são mapeados aqui à mão. Os caracteres do username e a
    sua disponibilidade são verificados em UserProfileSerializer.
    validate_username, que recusa o pedido com 400 antes de aqui se chegar.

    Args:
        profile: o perfil a actualizar.
        validated_data: os dados já validados pelo serializer.

    Returns:
        O perfil actualizado.
    """
    user_data = validated_data.pop("user", {})
    user = profile.user
    changed = []

    if "first_name" in user_data:
        user.first_name = user_data["first_name"]
        changed.append("first_name")
    if "last_name" in user_data:
        user.last_name = user_data["last_name"]
        changed.append("last_name")
    if "username" in user_data:
        user.username = user_data["username"]
        changed.append("username")
    if changed:
        user.save(update_fields=changed)

    for field, value in validated_data.items():
        setattr(profile, field, value)
    profile.save()

    return profile


def set_username(*, user: User, username: str) -> None:
    """
    Define o username da conta.

    Raises:
        ApplicationError: 400 no campo "username" se já estiver ocupado por
        outra conta.
    """
    from ...selectors.account.auth import username_is_taken

    if username_is_taken(username=username, exclude_user_id=user.pk):
        raise ApplicationError(
            "This username is already taken.", extra={"status": 400, "field": "username"},
        )

    user.username = username
    user.save(update_fields=["username"])
