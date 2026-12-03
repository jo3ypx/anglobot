"""api/views/chat/chat.py — Chat, Free Talk"""
from __future__ import annotations
from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.throttling import UserRateThrottle

from ...core.exceptions import ApplicationError
from ...selectors.chat.chat import user_interests_get
from ...services.moderation.strikes import chat_blocked_until
from ...serializers.chat.chat import ChatRequestSerializer, FreeTalkSuggestedRepliesSerializer
from ...services.chat.chat import (
    chat_respond,
    chat_transcribe_audio,
    free_talk_suggested_replies_generate,
    free_talk_topics_generate,
)
from ...services.user.user_progress import record_daily_activity


class ChatThrottle(UserRateThrottle):
    """
    Limite de pedidos da conversa (scope "chat": 30 por minuto). Os turnos das
    lições (POST /api/lesson/script/) têm contador à parte, no scope "lesson".
    """

    scope = "chat"


class ChatTranscribeThrottle(UserRateThrottle):
    """Limite de pedidos da transcrição de voz na conversa (scope "chat_transcribe": 20 por minuto)."""

    scope = "chat_transcribe"


class ChatView(APIView):
    """Resposta do bot a uma mensagem do aluno (POST /api/chat/)."""

    permission_classes = [IsAuthenticated]
    throttle_classes = [ChatThrottle]

    def post(self, request):
        """
        Valida o pedido, chama o serviço da conversa e devolve a resposta.

        Regista também o dia na sequência de dias do aluno; o tempo de estudo
        vem de outro caminho (POST /api/progress/study-ping/).
        """
        serializer = ChatRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        result = chat_respond(
            user_query=serializer.validated_data["message"],
            history=serializer.validated_data["history"],
            mode=serializer.validated_data["mode"],
            step_id=serializer.validated_data["step_id"],
            lesson_context=serializer.validated_data["lesson_context"],
            variant=serializer.validated_data["variant"],
            user=request.user,
        )
        # O serviço apanha as excepções do modelo e devolve
        # {"status": "error"} com um texto de substituição. Esse texto não é
        # uma fala do bot: sai como erro, e o browser mostra o aviso da
        # interface em vez de o pôr na conversa.
        if result.get("status") == "error":
            raise ApplicationError(
                "The language model did not answer.",
                extra={"status": 502},
                code="llm_unavailable",
            )

        # Responder regista o dia na sequência de dias (nunca levanta
        # excepção). O tempo de estudo é do relógio de estudo
        # (POST /api/progress/study-ping/).
        record_daily_activity(user=request.user)
        return Response(result, status=200)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def free_talk_suggested_replies(request):
    """Sugestões de resposta para o aluno no free talk (POST /api/chat/free-talk/suggested-replies/)."""
    serializer = FreeTalkSuggestedRepliesSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    suggestions = free_talk_suggested_replies_generate(
        history=serializer.validated_data["history"], topic=serializer.validated_data["topic"],
    )
    return Response({"suggestions": suggestions})


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def chat_block_status(request):
    """
    Se as conversas da conta estão bloqueadas (GET /api/chat/block-status/).

    É lido antes de se entrar numa conversa — um step do roadmap, um exercício
    do Practice, o free talk, um Progress Check ou um exame de nível —, para os
    cartões de entrada e o ChatEntryGate barrarem em vez de deixarem o aluno
    chegar ao ecrã e só lá descobrir que não pode escrever. O bloqueio é da
    conta e fecha as cinco; quem o aplica do lado do servidor é o
    assert_chat_not_blocked, chamado à entrada de cada uma.

    Returns:
        {"blocked": bool, "blocked_until": ISO 8601 | None}
    """
    until = chat_blocked_until(user=request.user)
    return Response({"blocked": until is not None, "blocked_until": until.isoformat() if until else None})


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def free_talk_topics(request):
    """Temas de conversa do free talk, gerados a partir dos interesses do aluno (GET)."""
    interests = user_interests_get(user=request.user)
    topics = free_talk_topics_generate(interests=interests)
    return Response({"topics": topics})


@api_view(["POST"])
@permission_classes([IsAuthenticated])
@throttle_classes([ChatTranscribeThrottle])
def transcribe_chat_audio(request):
    """
    Transcreve o áudio da caixa de mensagem (POST /api/chat/transcribe/,
    multipart/form-data).

    O ficheiro vem em request.FILES. Não aceita `session_id` nem
    `question_key`: a transcrição nunca fica ligada a uma sessão de avaliação,
    ao contrário da do exame.
    """
    transcript = chat_transcribe_audio(audio_file=request.FILES.get("audio"))
    return Response({"transcript": transcript})
