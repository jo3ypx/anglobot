"""
api/selectors/user/vocabulary.py

Leitura sobre VocabularyEntry: a lista *Palavras guardadas* da Word of the Day.
"""
from __future__ import annotations

from ...models import VocabularyEntry


def vocabulary_list(*, user, variant: str = "UK") -> list[dict]:
    """Palavras guardadas do aluno na variante, da mais recente para a mais antiga."""
    entries = VocabularyEntry.objects.filter(user=user, variant=variant.upper()).order_by("-created_at", "-id")
    return [vocabulary_entry_dict(e) for e in entries]


def vocabulary_entry_dict(entry: VocabularyEntry) -> dict:
    """A forma de uma palavra guardada para o browser (a lista, o modal e a resposta do Guardar)."""
    return {
        "id": entry.id,
        "word": entry.word,
        "level": entry.level,
        "variant": entry.variant,
        "definitions": list(entry.definitions or []),
        "examples": list(entry.examples or []),
        "details": dict(entry.details or {}),
    }
