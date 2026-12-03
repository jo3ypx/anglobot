"""api/selectors/user/interests.py — leitura pura de Interest."""
from __future__ import annotations

from ...models import Interest


def interests_active_list() -> list[dict]:
    """Interesses activos, por ordem de apresentação, com slug, texto e ícone."""
    return list(
        Interest.objects.filter(active=True)
        .order_by("order", "slug")
        .values("slug", "label", "icon")
    )
