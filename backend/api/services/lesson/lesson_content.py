"""
api/services/lesson/lesson_content.py — lesson_context_get

O conteúdo de um step (LessonStepContent) com os metadados da unidade por
cima, para GET /api/roadmap/unit/<unit>/step/<step>/
(views/curriculum/roadmap.py:get_lesson_step_content).
"""
from __future__ import annotations

from typing import Any

from ...models import CurriculumUnit
from ...models.lesson.lesson_content import LessonStepContent


# Metadados da unidade que entram no contexto de um step.
UNIT_METADATA_KEYS = {"unit", "unitTitle", "topic", "cefr", "variant"}


def lesson_context_get(*, unit_code: str, step: str, variant: str = "UK") -> dict[str, Any]:
    """
    {**conteúdo_do_step, **metadados_da_unidade} (os metadados têm prioridade
    sobre um campo do step com o mesmo nome); {} se a unidade não existir ou
    não estiver activa. `variant` é normalizado para maiúsculas, como o
    load_lessons grava.
    """
    variant = variant.upper()
    unit = CurriculumUnit.objects.filter(code=unit_code, active=True).first()
    if not unit:
        return {}

    unit_metadata = {
        "unit": unit.code,
        "unitTitle": unit.title,
        "topic": unit.topic,
        "cefr": unit.level.code,
        "variant": variant,
    }

    step_content_obj = LessonStepContent.objects.filter(
        unit=unit, variant=variant, step=step, active=True,
    ).first()
    step_content = dict(step_content_obj.content) if step_content_obj else {}

    return {**step_content, **unit_metadata}
