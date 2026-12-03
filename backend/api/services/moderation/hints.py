"""
api/services/moderation/hints.py

Pista para voltar ao inglês: quando o aluno escreve em português ou espanhol
(language.py), a app mostra-lhe, na língua da interface, como dizer o mesmo em
inglês, com um botão que põe a frase na caixa de texto. O bot continua a
responder em inglês simples; a pista nunca castiga (sem contagem nem aviso).
"""
from __future__ import annotations

from .language import detect_language


def language_hint(text: str) -> dict | None:
    """{"language": "pt"|"es", "english": "..." ou ""} ou None para inglês."""
    language = detect_language(text)
    if language == "en":
        return None
    from ..translation.translation import translate_to_english

    return {"language": language, "english": translate_to_english(text, language)}
