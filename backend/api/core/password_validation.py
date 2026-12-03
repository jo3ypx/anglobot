"""
api/core/password_validation.py

Validador de password próprio, registado em AUTH_PASSWORD_VALIDATORS
(config/django/base.py) ao lado dos validadores do Django.

Recusa passwords que contenham palavras do contexto da aplicação. A lista das
palavras é dada em OPTIONS["words"], em config/django/base.py.
"""
from __future__ import annotations

import unicodedata

from django.core.exceptions import ValidationError


def _normalise(text: str) -> str:
    """Minúsculas e sem acentos, para a comparação ignorar maiúsculas e diacríticos."""
    decomposed = unicodedata.normalize("NFKD", text or "")
    return "".join(char for char in decomposed if not unicodedata.combining(char)).lower()


class ContextWordValidator:
    """Validador de password que recusa palavras do contexto da aplicação."""

    def __init__(self, words: list[str] | None = None) -> None:
        """
        Guarda as palavras já normalizadas.

        Args:
            words: as palavras a recusar; sem elas, o validador não recusa nada.
        """
        self.words = [_normalise(word) for word in (words or []) if word]

    def validate(self, password: str, user=None) -> None:
        """Levanta ValidationError com o código "password_context_word" se a password contiver uma das palavras."""
        candidate = _normalise(password)
        if any(word in candidate for word in self.words):
            raise ValidationError(
                "This password contains a word related to this application.",
                code="password_context_word",
            )

    def get_help_text(self) -> str:
        """Texto de ajuda da regra, usado pelo Django nos formulários de password."""
        return "Your password must not contain words related to this application."
