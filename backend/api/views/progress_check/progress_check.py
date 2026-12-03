"""
api/views/progress_check/progress_check.py

Views do Progress Check de uma unidade. Seguem as do exame
(views/exam/assessment.py), mas chamam services/progress_check/progress_check.py
e selectors/progress_check/progress_check.py. O histórico dos Progress
Checks está em views/exam/assessment.py (progress_check_history).
"""
from __future__ import annotations

from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from ...core.exception_handlers import error_payload

from ...selectors.curriculum.curriculum import unit_get_detail
from ...selectors.progress_check.progress_check import (
    progress_check_availability_check,
    progress_check_module_info_get,
)
from ...serializers.progress_check.progress_check import (
    AbandonProgressCheckSerializer,
    CompleteProgressCheckSerializer,
    SaveProgressCheckAnswersSerializer,
    ScoreProgressCheckModuleSerializer,
    StartProgressCheckSerializer,
    TranscribeProgressCheckSpeakingAnswerSerializer,
)
from ...services.progress_check.progress_check import (
    progress_check_abandon,
    progress_check_complete,
    progress_check_save_answers,
    progress_check_score_module,
    progress_check_start,
    progress_check_transcribe_speaking_answer,
)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def progress_check_module_info(request):
    """
    GET /api/progress-check/module-info/?unit_code=B1-U1&module=listening&variant=UK

    Duração e número de exercícios do módulo, para as mensagens de regras
    antes de existir sessão (como exam_module_info). A sessão só é criada
    por POST /api/progress-check/start/, no "I'm ready"
    (useProgressCheckFlow.ts). Não cria ProgressCheckSession nem consulta o
    período de espera.
    """
    unit_code = request.query_params.get("unit_code", "")
    if not unit_code:
        return Response(error_payload("unit_code required", "unit_code_required"), status=400)

    module = request.query_params.get("module", "listening")
    variant = request.query_params.get("variant", "UK")

    return Response(
        progress_check_module_info_get(unit_code=unit_code, variant=variant, module=module)
    )


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def start_progress_check(request):
    """
    POST /api/progress-check/start/

    Cria a sessão (ou continua a existente) e devolve os exercícios do
    módulo e os segundos que faltam no módulo (time_remaining). Durante o
    período de espera (PROGRESS_CHECK_COOLDOWN_DAYS),
    progress_check_start levanta ApplicationError com
    code="progress_check_cooldown", estado 429 e extra.next_available.
    """
    serializer = StartProgressCheckSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data

    result = progress_check_start(
        user=request.user,
        unit_code=data["unit_code"],
        variant=data["variant"],
        module=data["module"],
        session_id=data["session_id"],
        environment=data["environment"],
        fullscreen=data["fullscreen"],
    )

    session = result["session"]
    return Response({
        "session_id": session.id,
        "unit_code": session.unit.code,
        "status": session.status,
        "lesson_context": result["lesson_context"],
        "time_remaining": result["time_remaining"],
    })


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def abandon_progress_check(request):
    """
    Regista o abandono, nas mesmas condições de abandon_exam
    (views/exam/assessment.py): mudança de separador, saída do fullscreen ou
    saída confirmada.
    """
    serializer = AbandonProgressCheckSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data

    progress_check_abandon(
        user=request.user, session_id=data["session_id"], reason=data["reason"],
    )
    return Response({"status": "abandoned", "reason": data["reason"]})


# Aceita PATCH e POST, como save_answers (views/exam/assessment.py): o
# frontend usa POST com keepalive ao fechar a página.
@api_view(["PATCH", "POST"])
@permission_classes([IsAuthenticated])
def save_progress_check_answers(request):
    """
    Grava as respostas parciais e a posição actual na sessão
    (POST /api/progress-check/save-answers/).
    """
    serializer = SaveProgressCheckAnswersSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data

    result = progress_check_save_answers(
        user=request.user,
        session_id=data["session_id"],
        answers=data["answers"],
        current_exercise=data["current_exercise"],
        current_module=data["current_module"],
    )

    return Response(result)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def progress_check_availability(request):
    """
    Diz se o aluno pode começar o Progress Check desta unidade
    (GET /api/progress-check/availability/), com o período de espera em curso
    quando o houver.
    """
    unit_code = request.query_params.get("unit_code", "")
    if not unit_code:
        return Response(error_payload("unit_code required", "unit_code_required"), status=400)

    unit = unit_get_detail(unit_code)
    if not unit:
        return Response(error_payload("unit not found", "unit_not_found"), status=404)

    variant = request.query_params.get("variant", "UK").upper()
    return Response(
        progress_check_availability_check(user=request.user, unit=unit, variant=variant)
    )


# ─── GRAVAÇÃO DE ÁUDIO (Speaking) ────────────────────────────────────────────

@api_view(["POST"])
@permission_classes([IsAuthenticated])
def transcribe_progress_check_speaking_answer(request):
    """
    Transcrição de uma resposta falada do Progress Check, com o mesmo body
    e a mesma resposta ({"transcript": str}) de transcribe_speaking_answer
    (views/exam/assessment.py), mas associada à ProgressCheckSession.

    Body (multipart/form-data):
        audio: ficheiro de áudio (qualquer formato que o ffmpeg descodifique)
        session_id: id da ProgressCheckSession (opcional — só para
                    guardar o ficheiro associado à sessão)
        question_key: identificador da pergunta (opcional, só para nome
                      do ficheiro guardado)
    """
    serializer = TranscribeProgressCheckSpeakingAnswerSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data

    transcript = progress_check_transcribe_speaking_answer(
        user=request.user,
        audio_file=request.FILES.get("audio"),
        session_id=data["session_id"],
        question_key=data["question_key"],
    )
    return Response({"transcript": transcript})


# ─── SCORE_MODULE / COMPLETE ────────────────────────────────────────────────

@api_view(["POST"])
@permission_classes([IsAuthenticated])
def score_progress_check_module(request):
    """
    Avalia as respostas de um módulo e guarda a nota, como score_module
    (views/exam/assessment.py). O frontend chama-o ao terminar cada módulo
    (advanceModule em useProgressCheckFlow.ts).
    """
    serializer = ScoreProgressCheckModuleSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data

    result = progress_check_score_module(
        user=request.user,
        session_id=data["session_id"],
        module=data["module"],
        answers=data["answers"],
    )
    return Response(result)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def complete_progress_check(request):
    """
    Fecha a sessão com a média ponderada dos 4 módulos
    (services/progress_check/progress_check.py: progress_check_complete).
    Exige os 4 módulos avaliados; sem isso devolve 400 em vez de calcular
    uma percentagem parcial, como exam_complete.
    """
    serializer = CompleteProgressCheckSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    result = progress_check_complete(
        user=request.user, session_id=serializer.validated_data["session_id"],
    )
    return Response(result)
