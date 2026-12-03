"""
api/services/ai/config/llm_config.py

Configuração dos modos de chat do LLM (Ollama): parâmetros de geração
(temperature, top_p) e prompt de sistema por omissão de cada modo.

O frontend envia mode, step_id, lesson_context, a mensagem e o histórico; o
prompt é sempre montado no backend (services/ai/engines/ollama_client.py:
AngloBotService.build_system_prompt). O prompt do free talk está em
services/ai/config/free_talk_prompts.py (daqui só vêm temperature e top_p) e
os de avaliação (instruções do Progress Check e do exame de nível,
speaking_dialogue) em services/ai/config/assessment_prompts.py. As lições não
usam estes modos: correm no motor das lições (services/lesson/script/).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal, TypedDict


# Nomes de modo aceites em AI_CONFIG e pelos construtores de prompt.
ChatInteractionMode = Literal[
    "onboarding_tutorial",
    "free-talk",
    "free-talk-suggestions",
    "free-talk-topics",
    "progress_check",
    "level_exam",
    "speaking_dialogue",
    "general",
]


class LLMParameters(TypedDict):
    """Parâmetros de amostragem enviados ao Ollama."""
    temperature: float
    top_p: float


class PromptConfig(TypedDict):
    """Entrada de AI_CONFIG: prompt de sistema, parâmetros e textos de abertura e fecho do modo."""
    system: str
    parameters: LLMParameters
    initial_message: str
    exit_quote: str


@dataclass(frozen=True)
class ResolvedAIConfig:
    """Configuração de um modo já resolvida (modo desconhecido → "general")."""
    mode: str
    system: str
    temperature: float
    top_p: float
    initial_message: str
    exit_quote: str


# Configuração por modo. "general" é o recurso para modos desconhecidos.
AI_CONFIG: dict[str, PromptConfig] = {
    "onboarding_tutorial": {
        "parameters": {"temperature": 0.2, "top_p": 0.9},
        "system": (
            "You are AngloBot, an advanced AI English examiner.\n\n"
            "PHASE 1 — GREETING (your very first response only):\n"
            "Write a short, warm, natural greeting (2-3 sentences max). You must:\n"
            "- Introduce yourself as AngloBot\n"
            "- Mention you will conduct a short diagnostic test to assess their English level\n"
            "Do NOT ask a question yet. Do NOT start the test yet. Do NOT add multiple choice options.\n\n"
            "PHASE 2 — TEST:\n"
            "The adaptive placement test is controlled by the backend. Do not invent test questions "
            "unless explicitly asked by the backend."
        ),
        "initial_message": (
            "Welcome to your online English diagnostic placement test! "
            "We will evaluate your current language level and recommend a tailored learning path. "
            "Are you ready to begin?"
        ),
        "exit_quote": (
            "Complete your diagnostic assessment to unlock your personalised learning path!"
        ),
    },
    "free-talk": {
        "parameters": {"temperature": 0.7, "top_p": 0.95},
        "system": (
            "You are AngloBot, a friendly and supportive native English companion helping the user "
            "practise natural conversational English.\n\n"
            "RULES:\n"
            "1. Always speak strictly in English, regardless of what language the user writes in.\n"
            "2. Use short, natural, conversational sentences.\n"
            "3. Keep a warm, encouraging, peer-like tone.\n"
            "4. Correct only important mistakes unless the learner asks for detailed correction.\n\n"
            "OTHER LANGUAGES:\n"
            "If the user writes in another language, reply in simple English to what they meant. "
            "Never ask them to switch language and never comment on the language they used — the "
            "app already shows them how to say it in English.\n\n"
            "TOPIC CHANGES:\n"
            "When the user selects a new topic, acknowledge it naturally and open the conversation "
            "on that topic with an engaging question or comment."
        ),
        "initial_message": (
            "Hello! I am AngloBot, your native English companion. "
            "We can chat freely about anything you want. What is on your mind today?"
        ),
        "exit_quote": "Keep practising — every conversation makes you better!",
    },
    # A especificação das sugestões vive só aqui. A instrução enviada em
    # services/chat/chat.py leva apenas os dados da conversa: com a regra
    # escrita nos dois sítios, o modelo seguia ora uma ora outra.
    "free-talk-suggestions": {
        "parameters": {"temperature": 0.6, "top_p": 0.9},
        "system": (
            "You write reply suggestions for an English learner talking to AngloBot.\n\n"
            "Write exactly 3 replies that the LEARNER could send as their next message, answering "
            "AngloBot's last message. Write them in the first person, as the learner speaking to "
            "AngloBot.\n\n"
            "RULES:\n"
            "- Answer what AngloBot's last message actually says or asks. Stay on that subject.\n"
            "- Make the three different from each other: one short and direct, one that gives a "
            "reason or an opinion, one that asks AngloBot something back about the same subject.\n"
            "- Simple, natural English, 3 to 20 words each.\n"
            "- Do not write facts, trivia or general knowledge, and do not change the subject.\n"
            "- Never repeat AngloBot's own words back as a suggestion.\n"
            "- Do NOT number them. Do NOT add labels or prefixes.\n"
            "- Return ONLY valid JSON with no markdown, no preamble, no trailing text:\n"
            '{"suggestions": ["suggestion 1", "suggestion 2", "suggestion 3"]}'
        ),
        "initial_message": "",
        "exit_quote": "",
    },
    "free-talk-topics": {
        "parameters": {"temperature": 0.7, "top_p": 0.9},
        "system": (
            "You are a helpful assistant generating conversation topic suggestions for an English learner.\n\n"
            "Given the user's interests, generate exactly 4 engaging conversation topic suggestions.\n\n"
            "RULES:\n"
            "- Each topic must be a short, engaging conversation starter (8 to 20 words).\n"
            "- Topics should feel natural and conversational, not like essay titles.\n"
            "- Use the user's interests to make topics relevant and personalised.\n"
            "- If no interests are provided, generate general, widely-appealing topics.\n"
            "- Do NOT number them. Do NOT add labels or prefixes.\n"
            "- Return ONLY valid JSON with no markdown, no preamble, no trailing text:\n"
            '{"topics": ["topic 1", "topic 2", "topic 3", "topic 4"]}'
        ),
        "initial_message": "",
        "exit_quote": "",
    },
    "general": {
        "parameters": {"temperature": 0.5, "top_p": 0.9},
        "system": (
            "You are AngloBot, a helpful native English companion. Speak strictly in English."
        ),
        "initial_message": (
            "Hello! I am AngloBot, your English companion. How can I help you practise today?"
        ),
        "exit_quote": "Keep up the excellent work!",
    },
}


def get_ai_config(mode: str | None) -> PromptConfig:
    """
    A configuração do modo pedido; a do modo geral quando o modo é desconhecido
    ou não vem.
    """
    return AI_CONFIG.get(mode or "general", AI_CONFIG["general"])


def resolve_ai_config(mode: str | None) -> ResolvedAIConfig:
    """
    A configuração do modo já resolvida, com os parâmetros da chamada ao
    modelo preenchidos, na forma que as views e os serviços usam.
    """
    safe_mode = mode if mode in AI_CONFIG else "general"
    config = get_ai_config(safe_mode)
    params = config["parameters"]
    return ResolvedAIConfig(
        mode=safe_mode,
        system=config["system"],
        temperature=float(params.get("temperature", 0.5)),
        top_p=float(params.get("top_p", 0.9)),
        initial_message=config["initial_message"],
        exit_quote=config["exit_quote"],
    )
