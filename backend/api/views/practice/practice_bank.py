"""
api/views/practice/practice_bank.py — banco de exercícios do Practice

  GET  /api/practice/bank/next/?skill=&variant=&level=&exercise_id=  — próximo exercício desbloqueado
  GET  /api/practice/suggestions/?variant=&level=       — sugestões do "Suggested for you"
  POST /api/practice/bank/answer/                        — corrige (1.ª correcção ou nova tentativa)
  POST /api/practice/bank/lesson-turn/                   — fala do bot na aula do exercício
  POST /api/practice/writing/feedback/                   — feedback do writing (entrega ou reescrita)
  POST /api/practice/speaking/turn/                      — fala do bot numa fase da parte oral
  POST /api/practice/speaking/finish/                    — fecho da parte oral, com o resumo do código

Views finas: a escolha está em selectors/practice/practice_bank.py e a
correcção em services/practice/practice_bank.py.
"""
from __future__ import annotations

from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from ...selectors.practice.practice_bank import practice_bank_list, practice_bank_next
from ...selectors.practice.suggestions import practice_suggestions
from ...serializers.practice.practice_bank import (
    PracticeBankAnswerSerializer,
    PracticeBankLessonTurnSerializer,
    PracticeBankNextQuerySerializer,
    PracticeSpokenFinishSerializer,
    PracticeSpokenTurnSerializer,
    PracticeSuggestionsQuerySerializer,
    PracticeWritingFeedbackSerializer,
)
from ...services.practice.practice_bank import (
    practice_bank_answer_check,
    practice_bank_lesson_turn,
    practice_spoken_finish,
    practice_spoken_turn,
    practice_writing_feedback,
)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def get_practice_bank_next(request):
    """Próximo exercício do banco para o skill pedido; {"exercise": None} se não houver nenhum."""
    query = PracticeBankNextQuerySerializer(data=request.query_params)
    query.is_valid(raise_exception=True)
    data = query.validated_data
    exercise = practice_bank_next(
        user=request.user,
        variant=data["variant"],
        level=data["level"] or None,
        skill=data["skill"],
        exercise_id=data["exercise_id"],
    )
    return Response({"exercise": exercise})


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def get_practice_bank_list(request):
    """Os exercícios desbloqueados de um skill (a página do skill no Practice), sem conteúdo."""
    query = PracticeBankNextQuerySerializer(data=request.query_params)
    query.is_valid(raise_exception=True)
    data = query.validated_data
    return Response({
        "exercises": practice_bank_list(user=request.user, variant=data["variant"], skill=data["skill"]),
    })


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def get_practice_suggestions(request):
    """
    Sugestões de exercícios do banco, com o motivo; lista vazia se não houver.

    No máximo SUGGESTION_LIMIT sugestões: um lugar por skill, para nenhum ficar
    de fora por ordem de prioridade.
    """
    query = PracticeSuggestionsQuerySerializer(data=request.query_params)
    query.is_valid(raise_exception=True)
    data = query.validated_data
    return Response({
        "suggestions": practice_suggestions(
            user=request.user, variant=data["variant"], level=data["level"] or None,
        ),
    })


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def check_practice_bank_answer(request):
    """Corrige as respostas a um exercício do banco e devolve o resultado por pergunta."""
    serializer = PracticeBankAnswerSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data
    result = practice_bank_answer_check(
        user=request.user,
        exercise_id=data["exercise_id"],
        answers=data["answers"],
        variant=data["variant"],
        attempt=data["attempt"],
    )
    return Response(result)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def get_practice_writing_feedback(request):
    """Feedback formativo do texto do aluno num guided_writing (sem nota)."""
    serializer = PracticeWritingFeedbackSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data
    result = practice_writing_feedback(
        user=request.user,
        exercise_id=data["exercise_id"],
        answer=data["answer"],
        variant=data["variant"],
        stage=data["stage"],
        ui_language=data["ui_language"],
    )
    return Response(result)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def post_practice_spoken_turn(request):
    """Fala do bot na fase pedida da parte oral e qual é a fase seguinte."""
    serializer = PracticeSpokenTurnSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data
    return Response(practice_spoken_turn(
        user=request.user,
        exercise_id=data["exercise_id"],
        variant=data["variant"],
        phase=data["phase"],
        transcript=data["transcript"],
        history=data["history"],
    ))


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def post_practice_spoken_finish(request):
    """Resumo do fim da parte oral, contado pelo código, e registo da 1.ª tentativa."""
    serializer = PracticeSpokenFinishSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data
    return Response(practice_spoken_finish(
        user=request.user,
        exercise_id=data["exercise_id"],
        variant=data["variant"],
        transcripts=data["transcripts"],
        recording_ids=data["recording_ids"],
        attempt=data["attempt"],
        seconds=data["seconds"],
    ))


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def post_practice_bank_lesson_turn(request):
    """Fala do bot na aula de um exercício do banco; a correcção não passa por aqui."""
    serializer = PracticeBankLessonTurnSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data
    return Response(practice_bank_lesson_turn(
        user=request.user,
        exercise_id=data["exercise_id"],
        variant=data["variant"],
        stage=data["stage"],
        message=data["message"],
        history=data["history"],
        score=data["score"],
    ))
