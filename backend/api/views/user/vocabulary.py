"""
api/views/user/vocabulary.py — a Word of the Day e as palavras guardadas

  GET    /api/dictionary/random-word/   a palavra do dia
  POST   /api/vocabulary/add/           Guardar
  GET    /api/vocabulary/bank/          Palavras guardadas
  DELETE /api/vocabulary/<id>/          Retirar
"""
from __future__ import annotations

import logging

from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from ...core.exceptions import ApplicationError
from ...selectors.user.vocabulary import vocabulary_entry_dict, vocabulary_list
from ...serializers.user.vocabulary import AddVocabularyWordSerializer
from ...services.user.vocabulary import vocabulary_add, vocabulary_remove

logger = logging.getLogger("anglobot.vocabulary")


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def add_vocabulary_word(request):
    """POST /api/vocabulary/add/ — o *Guardar* da Word of the Day. Devolve a palavra guardada."""
    serializer = AddVocabularyWordSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data
    entry = vocabulary_add(
        user=request.user,
        word=data["word"],
        variant=data["variant"],
        level=data["level"],
        definitions=data["definitions"],
        examples=data["examples"],
        details=data["details"],
    )
    return Response(vocabulary_entry_dict(entry))


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def get_vocabulary_bank(request):
    """GET /api/vocabulary/bank/?variant= — as *Palavras guardadas*, da mais recente para a mais antiga."""
    variant = request.query_params.get("variant", "UK")
    return Response(vocabulary_list(user=request.user, variant=variant))


@api_view(["DELETE"])
@permission_classes([IsAuthenticated])
def remove_vocabulary_word(request, entry_id: int):
    """DELETE /api/vocabulary/<id>/ — o *Retirar*; 404 se a palavra não for do aluno."""
    vocabulary_remove(user=request.user, entry_id=entry_id)
    return Response(status=204)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def get_dynamic_vocabulary_word(request):
    """
    Palavra do dia do nível e da variante pedidos.

    A palavra é a mesma para todos os alunos do mesmo nível e variante no mesmo
    dia. `?refresh=true` só tem efeito com o flag
    "word_of_the_day_manual_refresh" ligado. Se a palavra não puder ser obtida,
    devolve uma palavra de reserva e regista o erro.
    """
    level = request.query_params.get("level", "A1").upper()
    variant = request.query_params.get("variant", "UK").upper()
    wants_refresh = request.query_params.get("refresh") == "true"

    try:
        from ...selectors.system.feature_flags import get_feature_flags
        from ...services.curriculum.dictionary import (
            get_word_of_the_day,
            regenerate_word_of_the_day,
        )

        # ?refresh=true só tem efeito com o flag
        # "word_of_the_day_manual_refresh" ligado; sem ele o parâmetro é
        # ignorado e devolve-se a palavra já guardada para o dia.
        from ...models import UserProfile
        from ...services.user.study_time import local_today

        # O dia é o dia local do aluno: a palavra muda à meia-noite dele.
        today = local_today(UserProfile.objects.filter(user=request.user).first())
        flags = get_feature_flags()
        if wants_refresh and flags.get("word_of_the_day_manual_refresh"):
            result = regenerate_word_of_the_day(variant=variant, level=level, today=today)
        else:
            result = get_word_of_the_day(variant=variant, level=level, today=today)

        return Response(result)
    except Exception as exc:
        # Sem palavra do dia não há resposta com 200: uma palavra de
        # substituição é indistinguível de uma a sério na página.
        logger.error(
            "[Vocabulary] get_word_of_the_day failed (level=%s, variant=%s): %s",
            level, variant, exc,
        )
        raise ApplicationError(
            "The word of the day is unavailable.",
            extra={"status": 502},
            code="word_of_the_day_unavailable",
        ) from exc
