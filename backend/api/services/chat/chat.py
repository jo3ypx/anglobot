"""
api/services/chat/chat.py

Respostas do LLM no chat: o free talk (com as sugestões de resposta e os temas)
e as mensagens de abertura do exame de nível e do Progress Check, que o
browser pede com step_id "level_exam" / "progress_check_instructions"
(services/ai/engines/ollama_client.py:build_system_prompt escolhe o prompt).
A moderação da linguagem corre antes do modelo (services/moderation).

As lições não passam por aqui: correm no motor das lições
(services/lesson/script/, POST /api/lesson/script/).
"""
from __future__ import annotations

import json as _json
import logging
import os
import tempfile
from pathlib import Path
from typing import Any

from ...core.exceptions import ApplicationError
from ..ai.engines.ollama_client import AngloBotService
from ..moderation.hints import language_hint
from ..moderation.strikes import assert_chat_not_blocked, moderate_chat

logger = logging.getLogger("anglobot.chat")

# As sugestões de resposta não têm frases de recurso: sem sugestões
# utilizáveis, a lista vem vazia e o browser não desenha a tira. Os temas
# continuam a ter (FALLBACK_TOPICS): um tema genérico serve para começar uma
# conversa, uma resposta genérica a uma pergunta concreta não serve.

# Temas de recurso para começar uma conversa quando o modelo não responde.
FALLBACK_TOPICS = [
    "What is your favourite way to spend a weekend?",
    "If you could travel anywhere, where would you go and why?",
    "What is a skill you would like to learn this year?",
    "What kind of music do you enjoy listening to?",
]


def _call_llm(
    *,
    user_query: str,
    history: list[dict[str, Any]] | None = None,
    mode: str = "free-talk",
    step_id: str | None = None,
    lesson_context: dict[str, Any] | None = None,
    variant: str = "UK",
) -> dict[str, Any]:
    """
    Chama AngloBotService.get_rag_response. Uma excepção do LLM não sobe:
    devolve {"answer", "status": "error", "error"}.
    """
    history = history or []
    lesson_context = lesson_context or {}
    try:
        return AngloBotService.get_rag_response(
            user_query=user_query,
            history=history,
            mode=mode,
            step_id=step_id,
            lesson_context=lesson_context,
            variant=variant,
        )
    except Exception as exc:
        return {
            "answer": "I'm sorry, I couldn't generate a response right now.",
            "status": "error",
            "error": str(exc),
        }


def _strip_markdown_fences(raw: str) -> str:
    """Retira a vedação ``` (e o prefixo json) de uma resposta do LLM."""
    if raw.startswith("```"):
        parts = raw.split("```")
        raw = parts[1] if len(parts) > 1 else raw
        if raw.startswith("json"):
            raw = raw[4:]
    return raw.strip()


def chat_respond(
    *,
    user_query: str,
    history: list[dict[str, Any]],
    mode: str,
    step_id: str | None,
    lesson_context: dict[str, Any],
    variant: str = "UK",
    user=None,
) -> dict[str, Any]:
    """
    Resposta do bot a uma mensagem do chat (free talk ou abertura do exame e do
    Progress Check).
    """
    # Linguagem ofensiva e língua: decide o código antes do modelo
    # (services/moderation). No free talk, os avisos contam por conta e à 3.ª
    # ofensa o free talk fica bloqueado 1 hora; fora dele só há avisos.
    moderation = _moderate(user=user, user_query=user_query, history=history)
    if moderation is not None:
        return {"status": "moderation", "answer": "", "moderation": moderation}
    hint = language_hint(user_query) if history else None
    result = _respond(
        user_query=user_query, history=history, mode=mode, step_id=step_id,
        lesson_context=lesson_context, variant=variant,
    )
    if hint is not None:
        result["language_hint"] = hint
    return result


def _moderate(*, user, user_query: str, history) -> dict | None:
    """
    O resultado da moderação ({"kind", "count", "limit"}) quando a mensagem é
    ofensiva, ou None. Com a conta bloqueada levanta 403 chat_blocked, seja
    qual for o modo e também na abertura da conversa (sem histórico): o
    bloqueio fecha todas as conversas, não só aquela onde foi ganho.

    A contagem é a mesma em todos os modos: uma ofensa aqui conta tal como uma
    ofensa no free talk, e é a terceira que bloqueia.
    """
    assert_chat_not_blocked(user=user)
    if user is None or not history:
        # A abertura é pedida pela app, não escrita pelo aluno.
        return None
    outcome = moderate_chat(user=user, text=user_query)
    if outcome is None:
        return None
    if outcome.kind == "blocked":
        raise ApplicationError(
            "Chat is blocked", code="chat_blocked",
            extra={"status": 403, "blocked_until": outcome.blocked_until.isoformat()},
        )
    return outcome.as_dict()


def _respond(
    *,
    user_query: str,
    history: list[dict[str, Any]],
    mode: str,
    step_id: str | None,
    lesson_context: dict[str, Any],
    variant: str = "UK",
) -> dict[str, Any]:
    """A resposta do bot, depois da moderação."""
    return _call_llm(
        user_query=user_query, history=history, mode=mode,
        step_id=step_id, lesson_context=lesson_context, variant=variant,
    )


# Mensagens do histórico enviadas com o pedido das sugestões: é a última fala
# do bot que decide a sugestão seguinte, e um histórico longo afasta o modelo
# do que interessa.
SUGGESTIONS_HISTORY_TURNS = 6
SUGGESTION_MIN_WORDS = 3
SUGGESTION_MAX_WORDS = 20


def _last_bot_message(history: list[dict[str, Any]]) -> str:
    """A última fala do AngloBot no histórico ("" se não houver nenhuma)."""
    for entry in reversed(history or []):
        if entry.get("role") == "assistant" and str(entry.get("content") or "").strip():
            return str(entry["content"]).strip()
    return ""


def _valid_suggestions(raw: Any, last_bot: str) -> list[str]:
    """
    As três sugestões, ou [] se o que o modelo devolveu não serve.

    O que se recusa: menos de três, vazias, curtas ou longas de
    mais, repetidas entre si, e a que devolve a própria fala do bot como
    resposta do aluno. Sem isto, qualquer coisa que o modelo escrevesse chegava
    ao aluno.
    """
    if not isinstance(raw, list) or len(raw) < 3:
        return []
    chosen: list[str] = []
    seen: set[str] = set()
    bot = " ".join(last_bot.lower().split())
    for item in raw:
        text = " ".join(str(item or "").split())
        words = len(text.split())
        key = text.lower()
        if not text or not (SUGGESTION_MIN_WORDS <= words <= SUGGESTION_MAX_WORDS):
            continue
        if key in seen or key == bot:
            continue
        seen.add(key)
        chosen.append(text)
    return chosen[:3] if len(chosen) >= 3 else []


def free_talk_suggested_replies_generate(*, history: list[dict[str, Any]], topic: str = "") -> list[str]:
    """
    Três sugestões de resposta para o aluno no free talk, ou **lista vazia**.

    Cada sugestão é uma resposta curta à última mensagem do AngloBot, escrita
    como o aluno a diria. Com `topic` (free talk aberto a partir de conteúdo
    guardado), as sugestões ficam nesse tema.

    Como é montado o pedido:
    - a especificação das sugestões vive toda no prompt de sistema
      (ai/config/llm_config.py), e não aqui;
    - a última fala do bot vai **citada** no pedido, para o modelo não ter de a
      ir procurar atrás da própria instrução, que é a última mensagem que vê;
    - o histórico vai cortado às últimas SUGGESTIONS_HISTORY_TURNS mensagens;
    - o que volta é validado (_valid_suggestions), com uma segunda tentativa se
      a primeira não servir;
    - falhando as duas, a lista vem **vazia**. Não há frases de recurso: uma
      sugestão que serve para qualquer conversa não serve para nenhuma.
    """
    last_bot = _last_bot_message(history)
    topic_line = f"The conversation is about: {topic}\n" if topic else ""
    # A fala do bot vai citada como string JSON, e não interpolada
    # entre aspas à mão, e uma aspa dentro dela fechava a citação a meio. O
    # texto vem do modelo mas quem o provoca é o aluno, por isso é uma porta
    # para o pedido; o _json.dumps escapa as aspas e as mudanças de linha.
    quoted = f"AngloBot's last message was: {_json.dumps(last_bot)}\n" if last_bot else ""
    trimmed = list(history or [])[-SUGGESTIONS_HISTORY_TURNS:]

    for attempt in (1, 2):
        result = _call_llm(
            user_query=(
                topic_line
                + quoted
                + "Write the 3 replies now, as the JSON object described above."
            ),
            history=trimmed,
            mode="free-talk-suggestions",
        )
        raw = _strip_markdown_fences(result.get("answer", "").strip())
        try:
            suggestions = _valid_suggestions(_json.loads(raw).get("suggestions"), last_bot)
        except Exception:
            suggestions = []
        if suggestions:
            return suggestions
        logger.info("free talk suggestions: tentativa %d sem sugestões utilizáveis", attempt)
    logger.info("free talk suggestions: sem sugestões (o aluno não vê a tira)")
    return []


def free_talk_topics_generate(*, interests: list[str]) -> list[str]:
    """Quatro temas de conversa a partir dos interesses do aluno; FALLBACK_TOPICS se o LLM falhar."""
    interests_str = ", ".join(interests) if interests else "general topics"
    result = _call_llm(
        user_query=(
            f"The user's interests are: {interests_str}. "
            "Generate 4 engaging conversation topic suggestions. "
            'Return only valid JSON: {"topics": ["topic 1", "topic 2", "topic 3", "topic 4"]}'
        ),
        history=[],
        mode="free-talk-topics",
    )
    raw = _strip_markdown_fences(result.get("answer", "").strip())
    try:
        data = _json.loads(raw)
        topics = data.get("topics", [])
        if isinstance(topics, list) and len(topics) >= 4:
            return [str(t) for t in topics[:4]]
    except Exception:
        pass
    return FALLBACK_TOPICS


def chat_transcribe_audio(*, audio_file) -> str:
    """
    Transcreve (Whisper, inglês) uma gravação enviada pela caixa do chat ou
    por uma parte oral do Practice e devolve o texto, que o frontend põe na caixa de mensagem.

    O áudio vai para um ficheiro temporário, apagado a seguir com sucesso ou
    falha; nada é guardado. ApplicationError: 400 sem ficheiro, 500 se a
    transcrição falhar.
    """
    if not audio_file:
        raise ApplicationError("No audio file provided", extra={"status": 400})

    suffix = Path(audio_file.name).suffix or ".webm"
    tmp_path = None
    try:
        with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
            for chunk in audio_file.chunks():
                tmp.write(chunk)
            tmp_path = tmp.name

        # Import dentro da função: sem openai-whisper instalado, só a
        # transcrição falha.
        from ..ai.engines.speech_to_text import transcribe_audio_file
        return transcribe_audio_file(tmp_path, language="en")
    except ApplicationError:
        raise
    except Exception as exc:
        raise ApplicationError(f"Transcription failed: {exc}", extra={"status": 500}) from exc
    finally:
        if tmp_path:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass
