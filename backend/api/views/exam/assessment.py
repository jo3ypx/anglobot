"""
api/views/exam/assessment.py

Views do exame de nível (e o histórico dos Progress Checks, mostrado no
perfil junto ao dos exames). A lógica (geração, pontuação, período de
espera, progressão de nível) está em services/exam/exam.py e
selectors/exam/exam.py; as views só lêem o pedido e chamam o service ou o
selector. ApplicationError segue para o exception handler central
(core/exception_handlers.py).
"""
from __future__ import annotations

from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from ...core.exception_handlers import error_payload

from ...selectors.exam.exam import (
    exam_availability_check,
    exam_history_get,
    exam_module_info_get,
    exam_state_get,
    progress_check_history_get,
)
from ...serializers.exam.assessment import (
    AbandonExamSerializer,
    CompleteExamSerializer,
    ExamSpeakingLongTurnSerializer,
    SaveAnswersSerializer,
    ScoreModuleSerializer,
    SpeakingDialogueTurnSerializer,
    StartExamSerializer,
    SubmitModuleScoreSerializer,
    SubmitSpeakingSerializer,
    TranscribeSpeakingAnswerSerializer,
)
from ...services.exam.exam import (
    exam_abandon,
    exam_complete,
    exam_save_answers,
    exam_score_module,
    exam_speaking_dialogue_turn,
    exam_speaking_long_turn_get,
    exam_speaking_transition_get,
    exam_start,
    exam_submit_module_score,
    exam_submit_speaking,
    exam_transcribe_speaking_answer,
)


# ─── LEVEL EXAM ───────────────────────────────────────────────────────────────

@api_view(["POST"])
@permission_classes([IsAuthenticated])
def start_exam(request):
    """
    POST /api/exam/start/

    Cria a sessão (ou continua a existente) e devolve os exercícios do
    módulo e os segundos que faltam no módulo (time_remaining). Durante o
    período de espera (uma tentativa por semana), exam_start levanta
    ApplicationError com code="exam_cooldown", estado 429 e
    extra.next_available.
    """
    serializer = StartExamSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data

    result = exam_start(
        user=request.user,
        variant=data["variant"],
        level=data["level"],
        module=data["module"],
        session_id=data["session_id"],
        environment=data["environment"],
        fullscreen=data["fullscreen"],
    )

    session = result["session"]
    return Response({
        "session_id": session.id,
        "level": session.level,
        "status": session.status,
        "lesson_context": result["lesson_context"],
        "time_remaining": result["time_remaining"],
    })


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def score_module(request):
    """
    Corrige um módulo no servidor (POST /api/exam/score-module/).

    Devolve a nota do módulo e o resultado de cada pergunta, sem as respostas
    certas. No Reading & Use of English devolve também a repartição por
    componente.
    """
    serializer = ScoreModuleSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data

    result = exam_score_module(
        user=request.user,
        session_id=data["session_id"],
        module=data["module"],
        answers=data["answers"],
    )

    return Response(result)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def submit_module_score(request):
    """
    Endpoint antigo de nota enviada pelo cliente (POST /api/exam/module/).

    Não aceita nenhum módulo: o serviço responde sempre 400, porque todos os
    módulos são pontuados no servidor.
    """
    serializer = SubmitModuleScoreSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data

    exam_submit_module_score(
        user=request.user,
        session_id=data["session_id"],
        module=data["module"],
        score=data["score"],
    )

    return Response({"status": "ok"})


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def submit_writing(request):
    """Delega em submit_module_score: o Writing também é pontuado no servidor."""
    return submit_module_score(request)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def submit_speaking(request):
    """
    Body (JSON):
        session_id: id da ExamSession
        transcript: texto simples de todas as respostas (guardado tal
                    qual em session.speaking_transcript)
        answers: dict {questionKey: transcript}, usado para organizar a
                 transcrição por parte do exame para a avaliação holística.
                 A pontuação é calculada no backend (exam_submit_speaking).
    """
    serializer = SubmitSpeakingSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data

    result = exam_submit_speaking(
        user=request.user,
        session_id=data["session_id"],
        transcript=data["transcript"],
        answers=data["answers"] or {},
    )

    return Response(result)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def transcribe_speaking_answer(request):
    """
    Body (multipart/form-data):
        audio: ficheiro de áudio (qualquer formato que o ffmpeg descodifique)
        session_id: id da ExamSession (opcional — só para guardar o
                    ficheiro associado à sessão)
        question_key: identificador da pergunta (opcional, só para nome
                      do ficheiro guardado)
    """
    serializer = TranscribeSpeakingAnswerSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data

    transcript = exam_transcribe_speaking_answer(
        user=request.user,
        audio_file=request.FILES.get("audio"),
        session_id=data["session_id"],
        question_key=data["question_key"],
    )

    return Response({"transcript": transcript})


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def speaking_dialogue_turn(request):
    """
    Body (JSON):
        session_id: id da ExamSession (opcional, não usado directamente aqui)
        card_title: título do cartão em discussão
        card_bullets: lista de aspectos do cartão (opcional)
        transcript: o que o candidato acabou de dizer (transcrito); vazio pede
            a fala de abertura da tarefa, que o interlocutor diz antes de o
            candidato falar
        history: turnos anteriores [{"role": "user"|"assistant", "content": "..."}]

    Devolve: {"reply": "..."} — a fala curta do bot (1-2 frases).
    """
    serializer = SpeakingDialogueTurnSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data

    reply = exam_speaking_dialogue_turn(
        transcript=data["transcript"],
        card_title=data["card_title"],
        card_bullets=data["card_bullets"] or [],
        history=data["history"] or [],
    )

    return Response({"reply": reply})


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def exam_speaking_transition(request):
    """
    POST /api/exam/speaking/transition/

    Frase de transição curta entre perguntas do Interview e do Long Turn,
    pedida pelo frontend antes de mostrar a pergunta seguinte. Sem body: a
    frase não depende da sessão.

    Devolve: {"phrase": "Thank you. Now,"}
    """
    return Response({"phrase": exam_speaking_transition_get()["phrase"]})


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def exam_speaking_long_turn(request):
    """
    POST /api/exam/speaking/long-turn/

    Body (JSON):
        session_id: id da ExamSession

    Escolhe 2 das N fotografias do Long Turn e gera as 2 perguntas
    (exam_speaking_long_turn_get). A escolha é feita uma vez por sessão; os
    pedidos seguintes devolvem o resultado guardado.

    Devolve: {"selected_photos": ["A","C"], "selected_photo_indexes": [0,2],
    "questions": ["...", "..."]}
    """
    serializer = ExamSpeakingLongTurnSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    result = exam_speaking_long_turn_get(
        user=request.user, session_id=serializer.validated_data["session_id"],
    )

    return Response(result)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def exam_availability(request):
    """Query params: level (ex: C2)"""
    level = request.query_params.get("level", "").upper()
    if not level:
        return Response(error_payload("level required", "level_required"), status=400)

    return Response(exam_availability_check(user=request.user, level=level))


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def exam_module_info(request):
    """
    GET /api/exam/module-info/?level=C2&module=listening&variant=UK

    Duração e número de partes do módulo, para as mensagens de regras antes
    de existir sessão (a sessão só é criada por /api/exam/start/, no
    "I'm ready"). Não cria ExamSession nem consulta o período de espera.
    """
    level = request.query_params.get("level", "").upper()
    if not level:
        return Response(error_payload("level required", "level_required"), status=400)

    module = request.query_params.get("module", "listening")
    variant = request.query_params.get("variant", "UK")

    return Response(
        exam_module_info_get(level=level, variant=variant, module=module)
    )


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def exam_state(request):
    """Estado de uma sessão de exame activa. Query params: session_id"""
    result = exam_state_get(user=request.user, session_id=request.query_params.get("session_id"))
    if not result:
        return Response(error_payload("No active session", "no_active_session"), status=404)
    return Response(result)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def exam_history(request):
    """
    GET /api/exam/history/

    Histórico dos exames de nível concluídos pelo utilizador (secção
    "Exames de Nível" do perfil), com os resultados de cada um.
    """
    return Response(exam_history_get(user=request.user))


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def progress_check_history(request):
    """
    GET /api/progress-check/history/

    Histórico dos Progress Checks concluídos pelo utilizador (secção
    "Progress Checks" do perfil).
    """
    return Response(progress_check_history_get(user=request.user))


@api_view(["PATCH", "POST"])
@permission_classes([IsAuthenticated])
def save_answers(request):
    """
    PATCH/POST /api/exam/answers/

    Grava as respostas e a posição actual da sessão. O frontend usa PATCH
    durante o exame e POST com keepalive ao fechar a página
    (hooks/chat/assessment/useAnswersPersistence.ts).
    """
    serializer = SaveAnswersSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data

    result = exam_save_answers(
        user=request.user,
        session_id=data["session_id"],
        answers=data["answers"],
        current_exercise=data["current_exercise"],
        current_module=data["current_module"],
    )

    return Response(result)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def abandon_exam(request):
    """
    Chamado pelo frontend quando: visibilitychange (tab switch),
    fullscreenchange (saiu do fullscreen), back button confirmado.
    """
    serializer = AbandonExamSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data

    exam_abandon(user=request.user, session_id=data["session_id"], reason=data["reason"])

    return Response({"status": "abandoned", "reason": data["reason"]})


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def complete_exam(request):
    """
    Fecha a sessão e calcula o resultado final (POST /api/exam/complete/):
    percentagem ponderada, pontuação na escala, nível certificado e se
    desbloqueia o nível seguinte.
    """
    serializer = CompleteExamSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    result = exam_complete(user=request.user, session_id=serializer.validated_data["session_id"])

    return Response(result)
