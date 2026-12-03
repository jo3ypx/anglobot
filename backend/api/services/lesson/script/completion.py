"""
api/services/lesson/script/completion.py

Escrita: a conclusão de um step do motor das lições, decidida pelo servidor.

Corre dentro da transacção que grava a LessonStepSession no momento em que o
motor chega ao fim do guião (state["done"] passa a verdadeiro), em service.py.
O browser não marca steps nem unidades: o PATCH /api/progress/update/ só aceita
a voz do bot. Uma unidade normal fica concluída com o Progress Check aprovado
(services/progress_check/progress_check.py); a unidade **só Introduction**, que
não tem Progress Check, fica concluída aqui.

O que faz, uma só vez por step (um step concluído não se altera):
- o step entra em UserProgress.completed_steps ("<unidade>:<step>", a unidade
  da sessão) e no completed_steps_log, com a data e o relatório estruturado do
  fim (engine.summary_report) — o modal do fim e o perfil escrevem-no na
  língua da interface, pelo mesmo componente
  (components/chat/lesson/StepReport.tsx);
- o current_step_id passa ao step seguinte da unidade, ou a "progress_check"
  depois do último; numa unidade em construção, depois do último step que
  existe, não avança (o roadmap tapa o resto). Só muda o current_step_id quando
  a unidade do step é a unidade actual do aluno;
- numa unidade só Introduction (selectors/curriculum/curriculum.py:
  unit_is_intro_only), que não tem Progress Check nem step a seguir, conclui a
  unidade pelo progress_update (services/user/user_progress.py) — o mesmo
  caminho do Progress Check, com o completed_units_log e o avanço de
  _advance_unit para a unidade seguinte ou para o exame do nível;
- grava as tentativas dos exercícios do step para as sugestões do Practice
  (services/user/learning_attempts.py:lesson_attempts_record).

Sem UserProgress da variante (um guião aberto fora do fluxo normal), não faz nada.
"""
from __future__ import annotations

from django.utils import timezone

from ....models import UserProgress
from ....selectors.curriculum.curriculum import LESSON_STEPS, unit_is_intro_only, unit_under_construction
from ...user.learning_attempts import lesson_attempts_record
from ...user.user_progress import progress_update
from . import engine


def unit_steps(unit) -> list[str]:
    """Os steps da unidade que existem (CurriculumUnit.data["steps"]), pela ordem das tabs."""
    present = set((unit.data or {}).get("steps") or [])
    return [step for step in LESSON_STEPS if step in present]


def next_step_id(*, steps: list[str], step: str, under_construction: bool, intro_only: bool = False) -> str | None:
    """
    O step a seguir a `step`; "progress_check" depois do último; None numa
    unidade em construção e numa unidade **só Introduction** (que não tem
    Progress Check: depois dela a posição é avançada por
    step_completion_record, que delega no progress_update).

    None também quando `step` não é um dos `steps` da unidade: não há por onde
    saber o que lhe vem a seguir, e dar o "progress_check" por omissão mandaria
    o aluno para o fim de uma unidade que não percorreu.
    """
    if step not in steps:
        return None
    if steps.index(step) < len(steps) - 1:
        return steps[steps.index(step) + 1]
    if intro_only:
        return None
    return None if under_construction else "progress_check"


def step_completion_record(*, user, unit, variant: str, step: str, script: dict, state: dict) -> None:
    """
    Marca o step concluído e grava as tentativas. Chamado dentro de uma
    transacção (service.py). O browser relê o progresso no fim; nada volta na
    resposta do motor.
    """
    progress = UserProgress.objects.select_for_update().filter(user=user, variant=variant).first()
    if progress is None:
        return

    steps = unit_steps(unit)
    under_construction = unit_under_construction(unit=unit, variant=variant)
    intro_only = unit_is_intro_only(unit)
    following = next_step_id(steps=steps, step=step, under_construction=under_construction,
                             intro_only=intro_only)

    step_key = f"{unit.code}:{step}"
    if step_key not in (progress.completed_steps or []):
        progress.completed_steps = [*(progress.completed_steps or []), step_key]
        progress.completed_steps_log = [
            *(progress.completed_steps_log or []),
            {
                "step_key": step_key,
                "completed_at": timezone.now().isoformat(),
                # Escrito quando o bloco de resumo foi emitido: lê-se do
                # estado para não custar uma segunda chamada ao modelo.
                "report": state.get("report") or engine.summary_report(script, state),
            },
        ]
        fields = ["completed_steps", "completed_steps_log", "updated_at"]
        if following and progress.current_unit_code == unit.code:
            progress.current_step_id = following
            fields.append("current_step_id")
        progress.save(update_fields=fields)
        # Numa unidade só de introdução não há Progress Check para a fechar: é
        # a introdução que a conclui. Pela mesma porta do Progress Check
        # (services/user/user_progress.py:progress_update) e não por uma
        # escrita local, porque a conclusão de uma unidade é o completed_units,
        # o completed_units_log e o avanço de _advance_unit — a unidade
        # seguinte do nível, ou o exame na última. É esse avanço que o
        # next_step_id não pode dar: numa unidade destas não há step a seguir.
        if intro_only:
            progress_update(user=user, variant=variant, completed_unit=unit.code)
        lesson_attempts_record(user=user, unit=unit, variant=variant, step=step, scores=state.get("scores") or {})
