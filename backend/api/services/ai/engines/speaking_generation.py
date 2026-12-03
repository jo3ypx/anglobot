"""
api/services/ai/engines/speaking_generation.py

Textos gerados pelo LLM para o Speaking do exame:
  - frase de transição curta entre perguntas do Interview e do Long Turn. O
    modelo nunca recebe o que o candidato disse, por isso não pode reagir ao
    conteúdo da resposta;
  - escolha de 2 fotos e das 2 perguntas do Long Turn, só a partir do tópico e
    das etiquetas das fotos guardados no .txt (ex: "1A", "1B"). O modelo não vê
    as fotos e só pode escolher entre as etiquetas dadas.

As duas funções usam uma resposta determinística se o modelo falhar ou
responder fora das regras; nunca bloqueiam o exame.
"""
from __future__ import annotations

import logging
import random

from .ollama_client import extract_json, ollama_chat

logger = logging.getLogger("anglobot.speaking_generation")


# ─── FRASE DE TRANSIÇÃO (Interview + Long Turn) ────────────────────────────────

# O pedido ao modelo para gerar a frase que liga duas perguntas do exame oral.
TRANSITION_PROMPT = (
    "Generate ONE short, neutral transition phrase that an exam "
    "interlocutor would say between questions in a spoken English exam.\n\n"
    "STRICT RULES:\n"
    "- Maximum 6 words.\n"
    "- You have NOT been told what the candidate said — NEVER comment on, "
    "evaluate, or react to their answer, and never imply you heard it.\n"
    "- NEVER elaborate, explain, or add extra commentary.\n"
    "- Just a brief acknowledgment and a cue to move on — vary the exact "
    'wording naturally each time (different short ways of saying "Thank '
    'you, now..."), but keep the same restrained, neutral tone.\n'
    "- Return ONLY the phrase itself — no quotes, no explanation, no "
    "markdown."
)

# As frases usadas quando o modelo não responde.
TRANSITION_FALLBACK_PHRASES = [
    "Thank you. Now,",
    "Thank you. Next,",
    "Right, thank you. Now,",
    "Thank you. Moving on,",
]


def generate_transition_phrase() -> str:
    """
    Frase de transição curta entre perguntas do Interview e do Long Turn.

    O prompt não inclui a resposta do candidato, por isso o modelo não pode
    comentá-la. Se o modelo falhar, devolver uma frase vazia ou com mais de 8
    palavras, usa uma das TRANSITION_FALLBACK_PHRASES.
    """
    try:
        response = ollama_chat(
            call="speaking_transition",
            messages=[{"role": "user", "content": TRANSITION_PROMPT}],
            temperature=0.7,
            top_p=0.9,
        )
        phrase = response["message"]["content"].strip().strip('"')
        # Uma frase longa é sinal de que o modelo não seguiu as regras.
        if not phrase or len(phrase.split()) > 8:
            return random.choice(TRANSITION_FALLBACK_PHRASES)
        return phrase
    except Exception as exc:
        logger.error("[Speaking transition] LLM call failed: %s", exc)
        return random.choice(TRANSITION_FALLBACK_PHRASES)


# ─── LONG TURN — ESCOLHA DE FOTOS + PERGUNTAS EM TEMPO REAL ────────────────────

def generate_long_turn_prompt(*, topic: str, photo_letters: list[str]) -> dict:
    """
    Escolhe 2 das fotos e gera as 2 perguntas do Long Turn, só a partir do
    tópico e das etiquetas das fotos (o modelo não vê as fotos).

    Com menos de 2 fotos não chama o modelo. Etiquetas que não estejam em
    `photo_letters` são descartadas; se não ficarem exactamente 2 fotos e 2
    perguntas, ou se o modelo falhar, usa a resposta determinística: as
    primeiras 2 fotos e 2 perguntas fixas sobre o tópico.

    Returns:
        {"selected_photos": [etiqueta], "questions": [pergunta]}; nunca
        lança excepção.
    """
    fallback_photos = photo_letters[:2] if len(photo_letters) >= 2 else photo_letters
    fallback = {
        "selected_photos": fallback_photos,
        "questions": [
            "I'd like you to compare and contrast these two photographs, "
            f"and say what you think might be happening in relation to "
            f"{topic.lower()}.",
            "Which of the two do you find more interesting, and why?",
        ],
    }

    if len(photo_letters) < 2:
        return fallback

    letters_str = ", ".join(photo_letters)
    prompt = (
        f"You are generating the examiner's spoken prompt for the "
        f"Speaking Long Turn task in a Cambridge-style English exam. The "
        f'topic is "{topic}". There are {len(photo_letters)} photographs, '
        f"labelled: {letters_str}.\n\n"
        f"Choose exactly TWO of these labels for the candidate to "
        f"compare (you have not seen the photographs — any two is fine, "
        f"choose based only on the labels).\n\n"
        f"Then write exactly TWO short examiner questions, one sentence "
        f"each, in the classic Cambridge Long Turn style:\n"
        f"1. Asks the candidate to compare and contrast the two chosen "
        f"photographs in relation to the topic.\n"
        f"2. A brief related follow-up asking for the candidate's opinion "
        f"on one aspect of the topic.\n\n"
        f"You do NOT know what is actually shown in the photographs — do "
        f"NOT describe, assume, or invent any visual content. Only "
        f"reference the photos by their letters and the general topic.\n\n"
        f"Respond ONLY with valid JSON in this exact format, nothing "
        f"else:\n"
        f'{{"selected_photos": ["<letter>", "<letter>"], '
        f'"questions": ["<question 1>", "<question 2>"]}}\n\n'
        f"Rules:\n"
        f"- selected_photos MUST be exactly 2 of: {letters_str} — never "
        f"invent a label that isn't in this list.\n"
        f"- questions MUST be exactly 2 items, each ONE short sentence.\n"
        f"- Never describe or assume what is in the photos.\n"
        f"- Return ONLY the JSON object, no markdown, no explanation."
    )

    try:
        response = ollama_chat(
            call="speaking_long_turn",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.4,
            top_p=0.9,
        )
        raw = response["message"]["content"]
        parsed = extract_json(raw)

        selected = parsed.get("selected_photos") or []
        questions = parsed.get("questions") or []

        # Só etiquetas da lista dada: descarta as inventadas pelo modelo.
        selected = [s for s in selected if s in photo_letters]

        if len(selected) != 2 or len(questions) != 2:
            logger.warning(
                "[Long Turn] LLM response failed validation "
                "(selected=%s, questions=%s) — using deterministic fallback.",
                selected, questions,
            )
            return fallback

        return {
            "selected_photos": selected,
            "questions": [str(q).strip() for q in questions],
        }
    except Exception as exc:
        logger.error("[Long Turn] LLM call failed: %s", exc)
        return fallback
