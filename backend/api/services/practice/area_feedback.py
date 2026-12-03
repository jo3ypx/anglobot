"""
api/services/practice/area_feedback.py

O juízo por área de um exercício do banco do Practice: o que o aluno dominou e
o que tem a trabalhar, em nomes de áreas de config/cefr_topics.py escolhidos
por services/ai/engines/lesson_area_feedback.py. O browser compõe as frases a
partir dos nomes, como já faz no fim de um step de lição.

O formato dos itens é o mesmo do step e do exame, e o construtor é partilhado
com o step (bank_grading.py:item_context): a lógica de tirar o enunciado da
linha que tem a lacuna e de trocar a letra pela opção já está lá, e uma
terceira cópia dela era uma a mais.

SECURITY: os itens levam enunciados e respostas certas e nunca entram numa
resposta HTTP — só no prompt. Daqui só saem nomes de áreas.
"""
from __future__ import annotations

from typing import Any

from ..ai.engines.lesson_area_feedback import evaluate_lesson_area_feedback
from .bank_grading import item_context


def practice_area_feedback(*, exercise, results: list[dict[str, Any]]) -> dict[str, list[str]] | None:
    """
    O juízo por área da 1.ª correcção de um exercício do banco.

    Args:
        exercise: o PracticeExercise corrigido (dá o tipo, o conteúdo e o nível).
        results:  os resultados por pergunta de bank_grading.grade_exercise.

    Returns:
        {"strong": [...], "to_work_on": [...]} quando há alguma coisa firme a
        dizer, ou None — que é o desfecho normal sem padrão nenhum, e também
        quando o nível falta ou o modelo falha. Nunca levanta excepção: o fim
        do exercício não pode depender disto.
    """
    level = exercise.unit.level.code if exercise.unit and exercise.unit.level else ""
    if not level:
        return None

    # Todas as perguntas vivem em `content["questions"]`, mesmo num exercício
    # com partes: aí cada pergunta traz o índice da sua parte em `part`, e as
    # `parts` só guardam o enunciado, o exemplo e o áudio. Contam todas, porque
    # o exercício ainda é um só.
    by_number = {question.get("number"): question for question in exercise.content.get("questions") or []}
    items = [
        item_context(exercise.exercise_type, exercise.content, by_number[result["number"]], result)
        for result in results
        if result.get("number") in by_number
    ]
    if not items:
        return None

    judged = evaluate_lesson_area_feedback(level=level, item_contexts=items)
    # As duas listas vazias é o desfecho normal quando não há padrão nenhum, e
    # não só quando o modelo falha: sem áreas, não há secção no modal.
    return judged if (judged["strong"] or judged["to_work_on"]) else None
