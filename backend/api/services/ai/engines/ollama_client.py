"""
api/services/ai/engines/ollama_client.py

Único ponto da app que fala com o Ollama (modelo local Llama).

- ollama_chat: chamada de baixo nível usada por todos os serviços que pedem
  texto ou JSON ao modelo. Usa sempre o mesmo modelo e o mesmo tamanho de
  contexto (AngloBotService.DEFAULT_MODEL, AngloBotService.NUM_CTX) e regista
  no log quantos tokens cada chamada usou. Devolve a resposta inteira do
  cliente, não o texto.
- ollama_text: a mesma chamada, já com o texto lido de
  response["message"]["content"].
- extract_json: lê o JSON de uma dessas respostas. Fica aqui, e não no motor
  que primeiro precisou dela, porque os sete motores que pedem JSON ao modelo
  a usam.
- AngloBotService.get_rag_response: resposta de conversa (free talk,
  instruções do exame e do Progress Check, diálogo do speaking do exame), com
  o prompt de sistema escolhido por build_system_prompt.
- AngloBotService.get_structured_judgment: pedido de JSON para avaliar uma
  resposta do aluno; o modelo nunca escreve texto que o aluno lê.
"""
from __future__ import annotations

import json
import logging
import re
from typing import Any

from ..config.llm_config import resolve_ai_config
from ..config.free_talk_prompts import build_free_talk_system_prompt
from ..config.assessment_prompts import (
    build_level_exam_instructions_system_prompt,
    build_progress_check_instructions_system_prompt,
    build_speaking_dialogue_system_prompt,
)

logger = logging.getLogger("anglobot.ollama_client")

# Fracção de NUM_CTX a partir da qual o uso de tokens de uma chamada é
# registado como aviso: o Ollama corta o início de um prompt que não cabe no
# contexto, e o modelo perde as instruções ou o princípio da conversa.
NEAR_CONTEXT_LIMIT = 0.9


def extract_json(raw: str) -> dict:
    """
    Lê o JSON da resposta do modelo, sem as cercas de markdown que ele às vezes
    acrescenta.

    JSON válido que não seja um objecto (uma lista, um número, null) levanta
    ValueError, como o JSON partido: quem chama espera um dicionário e faz-lhe
    logo um `.get`, e um desses valores dava um AttributeError fora do `try`
    que apanha as falhas do modelo.
    """
    raw = raw.strip()
    raw = re.sub(r"^```(?:json)?\s*", "", raw)
    raw = re.sub(r"\s*```$", "", raw)
    parsed = json.loads(raw)
    if not isinstance(parsed, dict):
        raise ValueError(f"resposta do modelo não é um objecto JSON: {type(parsed).__name__}")
    return parsed


def _response_value(response: Any, key: str) -> Any:
    """Valor de `key` na resposta do Ollama (objecto do cliente ou dict), ou None se não existir."""
    try:
        return response[key]
    except (KeyError, TypeError):
        return None


def _log_usage(call: str, messages: list[dict[str, str]], response: Any) -> None:
    """
    Regista o uso de tokens de uma chamada.

    prompt_tokens (prompt_eval_count) é o número de tokens do prompt que o
    Ollama processou nessa chamada; pode ser menor do que o prompt inteiro
    quando o início já estava em cache. prompt_chars é o tamanho do prompt
    enviado, para comparar. Um prompt cortado por exceder o contexto aparece
    também no log do servidor do Ollama.
    """
    num_ctx = AngloBotService.NUM_CTX
    prompt_chars = sum(len(str(message.get("content", ""))) for message in messages)
    prompt_tokens = _response_value(response, "prompt_eval_count")
    output_tokens = _response_value(response, "eval_count")
    logger.info(
        "[LLM usage] call=%s messages=%d prompt_chars=%d prompt_tokens=%s output_tokens=%s num_ctx=%d",
        call, len(messages), prompt_chars, prompt_tokens, output_tokens, num_ctx,
    )
    if isinstance(prompt_tokens, int) and prompt_tokens >= num_ctx * NEAR_CONTEXT_LIMIT:
        logger.warning(
            "[LLM usage] call=%s prompt_tokens=%d is close to num_ctx=%d; the start of the prompt may have been truncated",
            call, prompt_tokens, num_ctx,
        )


def ollama_chat(
    *,
    call: str,
    messages: list[dict[str, str]],
    temperature: float,
    top_p: float,
    response_format: str | None = None,
) -> Any:
    """
    Chama ollama.chat com o modelo e o tamanho de contexto da app, sem
    streaming, e regista o uso de tokens.

    Todas as chamadas usam o mesmo num_ctx: o Ollama volta a carregar o modelo
    quando esse valor muda entre pedidos. keep_alive mantém o modelo carregado
    entre chamadas espaçadas (AngloBotService.KEEP_ALIVE).

    Args:
        call:            nome curto da chamada, para o log (ex: "chat", "writing_scoring").
        messages:        mensagens no formato do Ollama ({"role", "content"}).
        temperature:     temperatura de amostragem.
        top_p:           top_p de amostragem.
        response_format: "json" para pedir JSON; None para texto.

    Returns:
        A resposta do cliente ollama (response["message"]["content"] tem o texto).

    Raises:
        Qualquer excepção do cliente ollama, incluindo ImportError se o
        pacote não estiver instalado. Quem chama decide o que fazer.
    """
    import ollama  # import lazy: o pacote só é preciso quando se chama o modelo

    kwargs: dict[str, Any] = {
        "model": AngloBotService.DEFAULT_MODEL,
        "messages": messages,
        "stream": False,
        "keep_alive": AngloBotService.KEEP_ALIVE,
        "options": {
            "temperature": float(temperature),
            "top_p": float(top_p),
            "num_ctx": AngloBotService.NUM_CTX,
        },
    }
    if response_format is not None:
        kwargs["format"] = response_format

    response = ollama.chat(**kwargs)
    _log_usage(call, messages, response)
    return response


def ollama_text(
    *,
    call: str,
    messages: list[dict[str, str]],
    temperature: float,
    top_p: float,
    response_format: str | None = None,
) -> str:
    """
    Texto da resposta do modelo, já lido de response["message"]["content"] e
    sem espaços nas pontas.

    ollama_chat devolve a resposta inteira do cliente (com os contadores de
    tokens), não o texto: quem quer só o texto chama esta função, para não
    haver duas formas de o extrair espalhadas pelos serviços.

    Args:
        Os mesmos de ollama_chat.

    Returns:
        O texto da resposta; "" quando a resposta não traz texto.

    Raises:
        Qualquer excepção de ollama_chat. Quem chama decide o que fazer.
    """
    response = ollama_chat(
        call=call,
        messages=messages,
        temperature=temperature,
        top_p=top_p,
        response_format=response_format,
    )
    message = _response_value(response, "message")
    content = _response_value(message, "content") if message is not None else None
    return str(content or "").strip()


class AngloBotService:
    """Pedidos de conversa e de avaliação estruturada ao modelo local."""

    # A etiqueta leva a quantização escrita, e não o `llama3.1:8b` curto. As
    # duas apontam hoje ao mesmo modelo — a biblioteca do Ollama mostra o
    # mesmo digest para `8b`, `latest` e `8b-instruct-q4_K_M` —, mas uma
    # etiqueta curta pode ser reapontada do lado de lá, e isso trocaria o
    # modelo por baixo da aplicação sem nada mudar aqui. Escrita assim, a
    # corrida de hoje e a de dentro de um ano usam o mesmo ficheiro.
    #
    # Trocar esta constante obriga a ter a etiqueta descarregada:
    #     ollama pull llama3.1:8b-instruct-q4_K_M
    DEFAULT_MODEL = "llama3.1:8b-instruct-q4_K_M"

    # Tamanho do contexto (tokens) de todas as chamadas: prompt de sistema,
    # histórico, mensagem e resposta têm de caber aqui. Sem este valor, o
    # Ollama usa o seu valor por omissão, que é menor. Um contexto maior ocupa
    # mais memória no servidor do Ollama.
    NUM_CTX = 8192

    # Quanto tempo o Ollama mantém o modelo na memória da GPU depois da última
    # chamada (o valor por omissão do Ollama é 5 minutos). Numa lição o aluno
    # pode ficar mais tempo num exercício sem chamar o modelo; recarregá-lo
    # demora vários segundos. Com uma GPU de 8 GB, o modelo com 8192 de
    # contexto (~6 GB) cabe inteiro; outro modelo carregado ao mesmo tempo não.
    KEEP_ALIVE = "30m"

    @staticmethod
    def build_system_prompt(
        *,
        mode: str | None = None,
        step_id: str | None = None,
        lesson_context: dict[str, Any] | None = None,
        variant: str = "UK",
    ) -> tuple[str, float, float]:
        """
        Escolhe o prompt de sistema e os parâmetros de amostragem a partir do
        modo, do step e do contexto.

        Ordem: instruções do Progress Check e do exame (chegam com step_id e
        lesson_context); o diálogo do speaking do exame; o free talk, com a
        persona da variante (build_free_talk_system_prompt); por fim o prompt
        fixo do modo em AI_CONFIG.

        Returns:
            (prompt, temperature, top_p).
        """
        lesson_context = lesson_context or {}

        if step_id == "progress_check_instructions" and lesson_context:
            return build_progress_check_instructions_system_prompt()

        if step_id == "level_exam" and lesson_context:
            return build_level_exam_instructions_system_prompt()

        if mode == "speaking_dialogue":
            return build_speaking_dialogue_system_prompt()

        if mode == "free-talk":
            return build_free_talk_system_prompt(
                variant, topic_hint=(lesson_context or {}).get("topic_hint"),
            )

        resolved = resolve_ai_config(mode or "general")
        return resolved.system, resolved.temperature, resolved.top_p

    @classmethod
    def get_rag_response(
        cls,
        user_query: str,
        history: list[dict[str, str]] | None = None,
        *,
        mode: str | None = None,
        step_id: str | None = None,
        lesson_context: dict[str, Any] | None = None,
        temperature: float | None = None,
        top_p: float | None = None,
        variant: str = "UK",
    ) -> dict[str, Any]:
        """
        Resposta do modelo a `user_query`, depois do prompt de sistema e do
        histórico.

        O frontend do chat envia o histórico já com a mensagem actual do aluno
        no fim. Quando a última entrada de `history` é essa mesma mensagem do
        aluno, não é repetida: o modelo recebe cada mensagem uma só vez.

        Returns:
            {"answer", "sources": [], "status": "success"} ou, em falha,
            {"answer", "error", "status": "error"}. A falha fica no log.
        """
        history = list(history or [])
        if history and history[-1].get("role") == "user" and history[-1].get("content") == user_query:
            history = history[:-1]

        try:
            resolved_prompt, default_temperature, default_top_p = cls.build_system_prompt(
                mode=mode,
                step_id=step_id,
                lesson_context=lesson_context,
                variant=variant,
            )

            messages = [
                {"role": "system", "content": resolved_prompt},
                *history,
                {"role": "user", "content": user_query},
            ]

            response = ollama_chat(
                call=f"chat:{step_id or mode or 'general'}",
                messages=messages,
                temperature=temperature if temperature is not None else default_temperature,
                top_p=top_p if top_p is not None else default_top_p,
            )

            return {
                "answer": response["message"]["content"],
                "sources": [],
                "status": "success",
            }
        except Exception as exc:
            logger.error("[AngloBotService] LLM call failed: %s", exc)
            return {
                "answer": "Erro técnico.",
                "error": str(exc),
                "status": "error",
            }

    @classmethod
    def get_structured_judgment(cls, prompt: str) -> dict[str, Any] | None:
        """
        Pede ao modelo um objecto JSON (format="json") para avaliar uma
        resposta do aluno. O modelo só devolve JSON; nunca escreve texto que o
        aluno lê. Usado por sentence_rewrite_scoring.py.

        Returns:
            O objecto JSON, ou None em qualquer falha (Ollama em baixo, JSON
            inválido, resposta que não é um objecto). O chamador decide como
            tratar None.
        """
        try:
            response = ollama_chat(
                call="structured_judgment",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.1,
                top_p=0.9,
                response_format="json",
            )
            raw = response["message"]["content"]
            data = json.loads(raw)
            if not isinstance(data, dict):
                return None
            return data
        except Exception as exc:
            logger.error("[AngloBotService] structured judgment call failed: %s", exc)
            return None
