"""
api/services/progress_check/eligibility.py

A regra de quando o aluno pode começar o Progress Check de uma unidade, sem
BD nem Django (testada à parte em tests/services/test_progress_check_eligibility.py).
Quem lê o progresso e a chama é progress_check.py:progress_check_start.

O servidor decide, como na conclusão dos steps (services/lesson/script/
completion.py): o roadmap só mostra o botão quando o Progress Check está
disponível, mas um pedido feito à mão não pode fazê-lo fora de ordem. Sem esta
regra, passar o Progress Check de uma unidade já concluída avançava a unidade
actual e saltava uma.

Pode começar-se quando a unidade é a unidade actual da variante, ainda não está
concluída e tem todos os steps concluídos.
"""
from __future__ import annotations


def progress_check_block_reason(
    *,
    unit_code: str,
    unit_steps: list[str],
    current_unit_code: str | None,
    completed_units: list[str],
    completed_steps: list[str],
) -> str | None:
    """
    O código do erro que impede começar o Progress Check da unidade, ou None.

    Args:
        unit_steps: os steps que a unidade tem (completion.py:unit_steps).
        current_unit_code: a unidade actual da variante; None sem progresso.
        completed_steps: as chaves "<unidade>:<step>" do progresso.

    Returns:
        "progress_check_already_passed" (a unidade já está concluída),
        "progress_check_not_current_unit" (sem progresso, ou outra unidade),
        "progress_check_steps_missing" (falta concluir steps da unidade) ou None.
    """
    if unit_code in (completed_units or []):
        return "progress_check_already_passed"
    if not current_unit_code or current_unit_code != unit_code:
        return "progress_check_not_current_unit"
    done = set(completed_steps or [])
    if any(f"{unit_code}:{step}" not in done for step in unit_steps):
        return "progress_check_steps_missing"
    return None
