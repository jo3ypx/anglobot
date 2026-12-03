"""
api/selectors/lesson/step_content.py

O conteúdo de um step concluído, para o modal do step no roadmap
(GET /api/lesson/step-content/).

Três zonas:

  "sections"  **Material de estudo**: o que o step ensinou
              (services/lesson/script/derived.py:step_content_sections) —
              cartões, regras, tabelas, o texto do reading e as transcrições
              do listening, pela ordem da lição. Sem imagens de contexto.
  "writing"   **O que escreveste**: o texto entregue no `guided_writing` e o
              feedback, lidos da sessão do step do aluno.
  gravações   **As tuas gravações** não vêm daqui. O modal pede-as ao
              /api/recordings/ com o `step` (a tabela é a mesma que a lição
              abre, RecordingsModal) — só as deste step, nada do Practice.

Só para steps que o aluno já concluiu (como o \"Rever lição\"): um step por
fazer dá 404, para o conteúdo não aparecer antes da lição.
"""
from __future__ import annotations

from ...core.exceptions import ApplicationError
from ...models import LessonStepContent, LessonStepSession, UserProgress
from ...services.lesson.script.derived import step_content_sections
from ...services.lesson.script.script_format import is_script


def step_content_get(*, user, unit_code: str, step: str, variant: str) -> dict:
    """
    Conteúdo de um step para o modal de material de estudo.

    Raises:
        ApplicationError: 404 se o aluno ainda não concluiu o step, ou se não
        houver guião para esta unidade, variante e step.
    """
    variant = (variant or "UK").upper()
    progress = UserProgress.objects.filter(user=user, variant=variant).first()
    completed = set(progress.completed_steps or []) if progress else set()
    if f"{unit_code}:{step}" not in completed:
        raise ApplicationError("Step not completed", extra={"status": 404})
    row = (
        LessonStepContent.objects.select_related("unit")
        .filter(unit__code=unit_code, variant=variant, step=step, active=True)
        .first()
    )
    if row is None or not is_script(row.content):
        raise ApplicationError("Step not found", extra={"status": 404})
    return {
        "sections": step_content_sections(row.content),
        "writing": _writing_of(user=user, unit_code=unit_code, step=step, variant=variant),
    }


def _writing_of(*, user, unit_code: str, step: str, variant: str) -> dict | None:
    """
    O texto que o aluno entregou neste step e o feedback, do evento de escrita
    da sessão dele; None quando o step não tem escrita ou ela não chegou a ser
    entregue. O texto vem do evento e não de `facts["writing"]`, porque é no
    evento que ele está ao lado do feedback que lhe corresponde (uma reescrita
    substitui os dois).
    """
    session = (
        LessonStepSession.objects.filter(
            user=user, unit__code=unit_code, variant=variant, step=step,
        ).first()
    )
    if session is None:
        return None
    for event in reversed((session.state or {}).get("events") or []):
        if event.get("kind") == "writing" and event.get("text"):
            return {"text": event["text"], "feedback": event.get("feedback")}
    return None
