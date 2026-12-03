"""
api/services/user/vocabulary.py

Escrita sobre VocabularyEntry: as palavras guardadas no *Guardar* da Word of
the Day, e o *Retirar* da lista *Palavras guardadas*.
"""
from __future__ import annotations

from ...core.exceptions import ApplicationError
from ...models import VocabularyEntry

# As marcas da palavra que ficam guardadas (as da página da Word of the Day).
DETAIL_KEYS = ("phonetic", "type", "plural", "is_phrasal_verb", "is_idiom")


def vocabulary_add(
    *,
    user,
    word: str | None,
    variant: str = "UK",
    level: str = "A1",
    definitions: list,
    examples: list,
    details: dict | None = None,
) -> VocabularyEntry:
    """
    Guarda a palavra (ou actualiza-a, se já estava guardada nessa variante).
    A palavra fica em minúsculas; de `details` só ficam as DETAIL_KEYS com
    valor. ApplicationError (400) se `word` vier vazia.
    """
    word = (word or "").strip()
    if not word:
        raise ApplicationError("word is required", extra={"status": 400})
    kept = {key: value for key, value in (details or {}).items() if key in DETAIL_KEYS and value not in (None, "", False)}
    entry, _ = VocabularyEntry.objects.update_or_create(
        user=user, word=word.lower(), variant=variant.upper(),
        defaults={
            "definitions": [str(item) for item in definitions if str(item).strip()],
            "examples": [str(item) for item in examples],
            "details": kept,
            "level": level,
        },
    )
    return entry


def vocabulary_remove(*, user, entry_id: int) -> None:
    """Retira uma palavra guardada do aluno. ApplicationError (404) se não existir ou não for dele."""
    deleted, _ = VocabularyEntry.objects.filter(user=user, id=entry_id).delete()
    if not deleted:
        raise ApplicationError("Vocabulary word not found", extra={"status": 404})
