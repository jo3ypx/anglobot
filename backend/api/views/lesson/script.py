"""
api/views/lesson/script.py

  POST /api/lesson/script/   — um turno de um step de lição com guião
                               (services/lesson/script/service.py)
"""
from __future__ import annotations

from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import UserRateThrottle

from ...serializers.lesson.lesson_script import LessonScriptTurnSerializer
from ...services.lesson.script.service import lesson_script_turn
from ...services.user.user_progress import record_daily_activity


class LessonScriptThrottle(UserRateThrottle):
    """
    Limite de pedidos do turno de lição (scope "lesson": 60 por minuto).

    Contador próprio, separado do "chat" do free talk: as acções `answer` e
    `message` chamam o modelo, mas `continue` e `grade` são rápidas e não devem
    gastar o limite da conversa livre.
    """

    scope = "lesson"


@api_view(["POST"])
@permission_classes([IsAuthenticated])
@throttle_classes([LessonScriptThrottle])
def post_lesson_script_turn(request):
    """Um turno do step (acções em services/lesson/script/service.py)."""
    serializer = LessonScriptTurnSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data
    response = lesson_script_turn(
        user=request.user,
        unit_code=data["unit_id"],
        step=data["step"],
        variant=data["variant"],
        action=data["action"],
        block_id=data["block_id"],
        text=data["text"],
        answers=data["answers"],
        attempt=data["attempt"],
        phase=data["phase"],
        transcript=data["transcript"],
        history=data["history"],
        transcripts=data["transcripts"],
        stage=data["stage"],
        ui_language=data["ui_language"],
    )
    # Responder regista o dia na sequência de dias (nunca levanta excepção). O
    # tempo de estudo é do relógio de estudo (POST /api/progress/study-ping/).
    record_daily_activity(user=request.user)
    return Response(response)
