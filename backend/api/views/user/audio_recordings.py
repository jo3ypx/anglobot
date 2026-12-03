"""
api/views/user/audio_recordings.py

Endpoints das gravações de áudio das lições (AudioRecording): gravar, ouvir,
listar e apagar.

Ouvir passa sempre por play_recording: as gravações estão todas encriptadas em
repouso e nenhuma é servida pelo URL do storage.
"""
from __future__ import annotations
from django.http import HttpResponse
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from ...core.exceptions import ApplicationError
from ...selectors.user.audio_recordings import recordings_list
from ...serializers.user.audio_recordings import DeleteRecordingSerializer, SaveRecordingSerializer
from ...services.user.audio_recordings import (
    reading_recording_save,
    recording_clarity,
    recording_delete,
    recording_play,
    speaking_recording_save,
)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def save_recording(request):
    """
    POST /api/recordings/save/ (multipart/form-data)

    Grava uma gravação de uma lição. Tipos aceites: "reading"
    (reading_recording_save, uma por unidade) e "speaking"
    (speaking_recording_save, uma por tentativa). As duas são encriptadas em
    repouso. Outro tipo → 400.
    "pronunciation" não tem criação. O áudio dos exames e dos Progress
    Checks nunca passa por este endpoint.

    Body: audio (ficheiro), unit_id, variant (default "UK"),
    recording_type ("reading" ou "speaking", default "reading"),
    step (o step da lição; vazio = Practice), exercise_key (o exercício oral),
    keep (a leitura acrescenta em vez de substituir), duration (segundos).
    """
    audio_file = request.FILES.get("audio")
    raw_bytes = audio_file.read() if audio_file else b""
    mime_type = getattr(audio_file, "content_type", "") or ""

    serializer = SaveRecordingSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data

    recording_type = data["recording_type"]
    save_fn = {
        "reading": reading_recording_save,
        "speaking": speaking_recording_save,
    }.get(recording_type)
    if save_fn is None:
        raise ApplicationError(f"Unsupported recording_type: {recording_type}", extra={"status": 400})

    recording = save_fn(
        user=request.user,
        unit_id=data["unit_id"],
        variant=data["variant"],
        raw_bytes=raw_bytes,
        mime_type=mime_type,
        duration=data["duration"],
        step=data["step"] or ("reading" if recording_type == "reading" else ""),
        **({"exercise_key": data["exercise_key"]} if recording_type == "speaking"
           else {"keep": data["keep"]}),
    )

    return Response({
        "id": recording.id,
        "duration": recording.duration,
        "created_at": recording.created_at,
        # A pronúncia não é analisada ao gravar: o aluno pede-a no botão da
        # tabela (POST /api/recordings/<id>/clarity/). Aqui vai o que já se
        # saiba, que numa gravação acabada de fazer é sempre None.
        "clear": (recording.feedback or {}).get("clear"),
    })


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def play_recording(request, recording_id: int):
    """
    GET /api/recordings/<recording_id>/play/

    Devolve o áudio desencriptado de uma gravação do utilizador, seja ela de
    leitura ou da parte oral (recording_play filtra por utilizador). O ficheiro
    nunca é servido pelo URL do storage: está encriptado e esse URL não
    verifica de quem é a gravação. Gravação inexistente ou de outro utilizador
    → 404.

    /api/recordings/reading/<id>/play/ aponta para a mesma view: um frontend
    guardado em cache pede por esse caminho e tem de continuar a tocar as
    leituras.
    """
    raw_bytes, mime_type = recording_play(
        user=request.user, recording_id=recording_id,
    )
    response = HttpResponse(raw_bytes, content_type=mime_type)
    # Áudio privado e desencriptado, servido sempre no mesmo URL mesmo depois
    # de a gravação ser substituída: nunca fica em cache.
    response["Cache-Control"] = "no-store"
    return response


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def get_recordings(request):
    """
    GET /api/recordings/?unit_id=&variant=&step=

    Gravações do utilizador na variante (por omissão "UK"), da unidade
    indicada ou de todas (selectors/user/audio_recordings.py:recordings_list).

    `step` filtra pela origem: o nome de um step da lição só traz as desse
    step, e `step=` (vazio) só traz as do Practice. `exercise_key` limita a um
    exercício oral e `recording_type` a "reading" ou "speaking". Sem
    parâmetros, vêm todas as da unidade.

    Pela ordem em que foram feitas, da mais antiga para a mais nova: é como a
    tabela as numera.
    """
    unit_id = request.query_params.get("unit_id")
    variant = request.query_params.get("variant", "UK")
    step = request.query_params.get("step")
    exercise_key = request.query_params.get("exercise_key")
    recording_type = request.query_params.get("recording_type")
    return Response(recordings_list(
        user=request.user, unit_id=unit_id, variant=variant, step=step,
        exercise_key=exercise_key, recording_type=recording_type,
    ))


@api_view(["DELETE", "POST"])
@permission_classes([IsAuthenticated])
def delete_recording(request):
    """
    POST ou DELETE /api/recordings/delete/

    Apaga uma gravação do utilizador e o seu ficheiro (recording_delete).
    `recording_id` no corpo ou na query string; inexistente ou de outro
    utilizador → 404.
    """
    serializer = DeleteRecordingSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    recording_id = (
        serializer.validated_data["recording_id"] or request.query_params.get("recording_id")
    )
    recording_delete(user=request.user, recording_id=recording_id)
    return Response({"status": "deleted"})


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def analyse_recording(request, recording_id):
    """
    POST /api/recordings/<id>/clarity/

    Analisa a pronúncia de uma gravação do próprio aluno, quando ele carrega no
    botão (services/user/audio_recordings.py:recording_clarity). Fica aqui, e
    não no gravar, para o Whisper nunca correr num pedido em que ele esteja à
    espera sem o ter pedido.

    Devolve {"clear": true | false | null, "reason": str}: "percebi-te", "diz
    outra vez, mais devagar", ou "não sei" — e, nesse último caso, `reason` diz
    porquê ("too_short" ou "unavailable"), para a tabela poder dizer alguma
    coisa em vez de ficar na mesma. **Nunca uma nota** — os limiares não estão
    calibrados e a heurística não distingue sotaque de erro.
    """
    return Response(recording_clarity(user=request.user, recording_id=recording_id))
