"""api/selectors/chat/chat.py — leitura pura para o chat/free-talk."""
from __future__ import annotations

from ...models import UserProfile


def user_interests_get(*, user) -> list[str]:
    """Slugs dos interesses do aluno; lista vazia se não tiver perfil."""
    profile = UserProfile.objects.filter(user=user).first()
    if not profile:
        return []
    return profile.interests or []
