"""
api/selectors/practice/topics.py

O tema da conversa livre que o cartão "Suggested for you" do Practice abre
quando não tem sugestões (Suggestions.tsx: gramática, depois listening, depois
reading). Cada tema sai do próximo exercício desse skill no banco do Practice
(selectors/practice/practice_bank.py:practice_bank_next_exercise), das unidades
que o aluno já desbloqueou; None quando não há nenhum.

"""
from __future__ import annotations

import re

from .practice_bank import practice_bank_next_exercise

# Itálico e negrito do livro no TOPIC das fixtures (*Title*, **word**).
_EMPHASIS = re.compile(r"\*+([^*]+)\*+")


def _plain(text: str) -> str:
    """Texto sem as marcas de itálico e negrito do Markdown, e sem espaços à volta."""
    return _EMPHASIS.sub(r"\1", str(text or "")).strip()


def grammar_topic_next(*, user, variant: str = "UK", level: str | None = None) -> dict | None:
    """{"unit_code", "level", "grammar_point"}: o TOPIC do próximo exercício de gramática."""
    exercise = practice_bank_next_exercise(user=user, variant=variant, level=level, skill="grammar")
    if exercise is None:
        return None
    topic = _plain((exercise.content or {}).get("topic"))
    return {
        "unit_code": exercise.unit.code,
        "level": exercise.unit.level.code,
        "grammar_point": topic or f"grammar practice ({exercise.unit.code})",
    }


def listening_topic_next(*, user, variant: str = "UK", level: str | None = None) -> dict | None:
    """{"unit_code", "level", "unit_title", "transcript"}: a transcrição do próximo listening."""
    exercise = practice_bank_next_exercise(user=user, variant=variant, level=level, skill="listening")
    if exercise is None:
        return None
    lines = (exercise.content or {}).get("transcript") or []
    transcript = " ".join(
        str(line.get("text") or "").strip() for line in lines if isinstance(line, dict) and line.get("text")
    )
    return {
        "unit_code": exercise.unit.code,
        "level": exercise.unit.level.code,
        "unit_title": _plain((exercise.content or {}).get("topic")) or exercise.unit.title,
        "transcript": transcript,
    }


def _source_text(source) -> str:
    """O texto da fonte de um reading: um texto, ou vários (\"articles\") juntos."""
    if not isinstance(source, dict):
        return ""
    if source.get("type") == "articles":
        return "\n\n".join(
            str(item.get("text") or "").strip() for item in source.get("texts") or [] if isinstance(item, dict)
        ).strip()
    return str(source.get("text") or "").strip()


def reading_topic_next(*, user, variant: str = "UK", level: str | None = None) -> dict | None:
    """{"unit_code", "level", "unit_title", "full_text"}: o texto do próximo reading."""
    exercise = practice_bank_next_exercise(user=user, variant=variant, level=level, skill="reading")
    if exercise is None:
        return None
    content = exercise.content or {}
    return {
        "unit_code": exercise.unit.code,
        "level": exercise.unit.level.code,
        "unit_title": _plain(content.get("topic")) or exercise.unit.title,
        "full_text": _source_text(content.get("source")),
    }
