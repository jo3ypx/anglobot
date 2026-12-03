"""
api/services/ai/config/variant_helpers.py

Helpers para adaptar prompts do LLM à variante activa (UK/US): o nome da
variante e a instrução de ortografia. Usados pelo prompt do free talk
(free_talk_prompts.py).
"""
from __future__ import annotations


def variant_label(variant: str) -> str:
    """Nome da variante para o prompt: "British" para "UK", "American" para o resto."""
    return "British" if variant == "UK" else "American"


def variant_spelling_instruction(variant: str) -> str:
    """Instrução de ortografia a incluir no prompt, conforme a variante."""
    if variant == "UK":
        return "Use British English spelling throughout (colour, organise, centre, etc.)."
    return "Use American English spelling throughout (color, organize, center, etc.)."
