"""api/selectors/placement/placement.py — leitura pura de PlacementQuestion."""
from __future__ import annotations

from ...models import PlacementQuestion


def placement_questions_active_list() -> list[PlacementQuestion]:
    """Todas as perguntas activas do banco do teste de nivelamento."""
    return list(PlacementQuestion.objects.filter(active=True))


def placement_question_get(*, question_id) -> PlacementQuestion | None:
    """Pergunta activa com esta chave primária; None se não existir."""
    return PlacementQuestion.objects.filter(id=question_id, active=True).first()
