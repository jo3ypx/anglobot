"""
api/services/user/audio_recordings.py

Operações de escrita sobre AudioRecording.

**Todas** as gravações são encriptadas em repouso (core/audio_encryption.py) e
**nenhuma** é servida pelo URL do storage: ouvir uma passa sempre por
recording_play, que filtra por utilizador e decifra. Um ficheiro de voz em
claro numa pasta servida pelo nginx é a voz do aluno à distância de adivinhar
um nome de ficheiro, e o Whisper nunca precisou dele: transcreve a partir do
upload, num ficheiro temporário apagado a seguir.

reading_recording_save trata das gravações "reading": até
MAX_READING_RECORDINGS por unidade, **acrescentadas** e nunca substituídas
(o aluno grava, ouve-se e escolhe quais guarda).
speaking_recording_save trata das "speaking", com uma linha nova por fase e
por tentativa e um tecto por exercício, a mais antiga a sair quando ele é
ultrapassado.
"pronunciation" não tem função de criação. Os exames e os Progress Checks
nunca são gravados como AudioRecording (têm caminho próprio, também
encriptado).

A análise de pronúncia **não corre ao gravar** (recording_clarity): corre
quando o aluno carrega no botão, e o veredicto fica guardado em
feedback["clear"]. Assim nenhum pedido em que ele esteja à espera depende do
Whisper.

Os ficheiros de uma gravação substituída ou apagada só são removidos do
storage depois de a transacção ser confirmada (_delete_file_after_commit):
uma falha a apagar o ficheiro antigo (por exemplo, um ficheiro ainda aberto
no Windows) fica registada no log e nunca estraga a gravação nova.

Erros com código próprio: "audio_missing" (pedido sem áudio),
"recording_too_large" e "recording_limit_reached" (a leitura já tem as três
guardadas; é preciso apagar uma).
"""
from __future__ import annotations

import logging

from django.core.files.base import ContentFile
from django.db import IntegrityError, transaction

from ...core.exceptions import ApplicationError
from ...models import AudioRecording, CurriculumUnit
from ...core.audio_encryption import decrypt_audio, encrypt_audio

logger = logging.getLogger(__name__)

# Tecto do upload, o mesmo para a leitura e para a parte oral.
MAX_RECORDING_BYTES = 15 * 1024 * 1024  # 15 MB — generoso para alguns minutos de fala

# Leituras guardadas por unidade e variante. Três chegam para o aluno se
# comparar, e o tecto existe para a tabela não crescer sem fim. As tentativas
# não contam: só sobem as que ele escolhe guardar depois de se ouvir.
MAX_READING_RECORDINGS = 3

# Gravações da parte oral por exercício: duas conversas inteiras. Todas as
# partes orais da app têm no máximo quatro fases (conferido nos dezoito
# ficheiros do Practice e no da lição), portanto isto é a tentativa actual mais
# a anterior — a única comparação que serve para alguma coisa. A mais antiga sai
# sozinha quando entra a nona.
MAX_SPOKEN_RECORDINGS = 8


# Abaixo disto não há fala que chegue para um veredicto: uma gravação de um
# segundo é um clique ou um pigarro, e chamar o Whisper a isso é gastar tempo
# para responder "não sei" na mesma.
MIN_CLARITY_SECONDS = 2.0


def _clarity_of_bytes(raw_bytes: bytes, mime_type: str, duration: float = 0) -> tuple[bool | None, str]:
    """
    A fala foi percebida? (veredicto, motivo).

    O veredicto é True / False / None ("não sei"), e o motivo diz **porquê**
    quando é "não sei": "too_short" se a gravação é curta de mais para se tirar
    daí alguma coisa, "unavailable" se a análise não chegou a correr. Com um
    veredicto a sério o motivo é "".

    O motivo é o que a tabela mostra num "não sei". Sem ele, esse veredicto
    chega ao ecrã como um nulo indistinguível de "ainda não analisada" e a linha
    não tem nada para dizer.

    O mesmo porteiro da parte oral do Practice (pronunciation.audio_is_clear),
    que é um proxy de confiança do Whisper, não fonética: dá um veredicto,
    nunca uma nota, e **não distingue sotaque de erro**. Qualquer falha — sem
    Whisper, sem disco temporário, excepção a meio — dá None.

    Duas portas para o custo: uma gravação curta de mais nem chega ao Whisper,
    e das outras só se ouvem os primeiros CLARITY_SAMPLE_SECONDS. O veredicto é
    sobre se a fala se percebe, e isso decide-se nos primeiros segundos; sem o
    tecto, ler três minutos custava três vezes ler um para dar a mesma resposta.

    O analisador lê ficheiros, por isso os bytes em claro passam por um ficheiro
    temporário apagado a seguir — com sucesso ou com falha, no `finally`. O que
    fica no storage é sempre a versão encriptada.
    """
    import os
    import tempfile

    if duration and duration < MIN_CLARITY_SECONDS:
        return None, "too_short"

    suffix = ".mp4" if "mp4" in (mime_type or "") else ".webm"
    path = None
    try:
        from ..ai.engines.pronunciation import CLARITY_SAMPLE_SECONDS, audio_is_clear

        with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as handle:
            handle.write(raw_bytes)
            path = handle.name
        clear = audio_is_clear([path], max_seconds=CLARITY_SAMPLE_SECONDS)
        return clear, ("" if clear is not None else "unavailable")
    except Exception:  # noqa: BLE001 — a gravação nunca depende da análise
        logger.warning("Análise de inteligibilidade falhou", exc_info=True)
        return None, "unavailable"
    finally:
        if path:
            try:
                os.unlink(path)
            except OSError:
                logger.warning("Não foi possível apagar o ficheiro temporário %s", path)


def recording_clarity(*, user, recording_id) -> dict:
    """
    Analisa a pronúncia de uma gravação do aluno, a pedido dele.

    Vale para os dois tipos que o aluno grava, a leitura e a parte oral, e para
    qualquer gravação dele — incluindo as de um step já concluído, que é quando
    ele costuma querer ouvir-se.

    Corre aqui e não ao gravar: o Whisper leva segundos, e ninguém deve ficar à
    espera dele num pedido que não pediu. O veredicto fica guardado em
    feedback["clear"], por isso carregar outra vez é imediato. Um "não sei"
    anterior é analisado de novo — significa que a análise não chegou a correr,
    não que a fala não se percebeu.

    Returns:
        {"clear": True | False | None, "reason": str}. `reason` só vem
        preenchido quando `clear` é None, e diz porquê: "too_short" (gravação
        curta de mais) ou "unavailable" (a análise não correu). É o que
        distingue, no ecrã, um "não sei" de uma gravação por analisar.

    Raises:
        ApplicationError: gravação inexistente, sem ficheiro ou de outro aluno.
    """
    recording = AudioRecording.objects.filter(id=recording_id, user=user).first()
    if not recording or not recording.audio_file:
        raise ApplicationError("Recording not found", extra={"status": 404})

    known = (recording.feedback or {}).get("clear")
    if known is not None:
        return {"clear": bool(known), "reason": ""}

    with recording.audio_file.open("rb") as audio:
        stored = audio.read()
    # Todas as gravações são encriptadas, seja qual for o tipo.
    raw_bytes = decrypt_audio(stored)

    clear, reason = _clarity_of_bytes(raw_bytes, recording.mime_type, recording.duration)
    recording.feedback = {**(recording.feedback or {}), "clear": clear}
    recording.save(update_fields=["feedback"])
    return {"clear": clear, "reason": reason}


def _delete_file_quietly(storage, name: str) -> None:
    """Apaga `name` do storage; uma falha fica registada no log e não é propagada."""
    try:
        storage.delete(name)
    except OSError:
        logger.warning("Não foi possível apagar o ficheiro de gravação %s", name, exc_info=True)


def _delete_file_after_commit(storage, name: str | None) -> None:
    """Agenda a remoção de `name` para depois de a transacção actual ser confirmada."""
    if name:
        transaction.on_commit(lambda: _delete_file_quietly(storage, name))


def recording_delete(*, user, recording_id) -> None:
    """
    Apaga uma gravação do utilizador e, depois de confirmada a remoção da
    linha, o seu ficheiro. Gravação inexistente ou de outro utilizador → 404.
    """
    with transaction.atomic():
        recording = AudioRecording.objects.select_for_update().filter(id=recording_id, user=user).first()
        if not recording:
            raise ApplicationError("Recording not found", extra={"status": 404})
        file_name = recording.audio_file.name if recording.audio_file else None
        storage = recording.audio_file.storage
        recording.delete()
        _delete_file_after_commit(storage, file_name)


def step_recordings_clear(*, user, unit_code: str, variant: str, step: str) -> int:
    """
    Apaga as gravações **provisórias** de um step de lição, com os ficheiros.

    Uma gravação é provisória enquanto o step não estiver concluído. Corre
    quando o aluno volta a um step que deixou a meio, que recomeça do início
    (nada de um step por concluir fica guardado). As de
    um step **concluído** não são tocadas: são definitivas, e como uma lição
    do roadmap não se repete, não há caminho que as apague sem ser o aluno.

    Apanha a leitura e a parte oral: as duas são feitas dentro do step e as
    duas ficariam penduradas num step que nunca fechou.

    `step` vazio não apaga nada — essas são do Practice.

    Returns:
        Quantas foram apagadas.
    """
    if not step:
        return 0
    recordings = list(AudioRecording.objects.filter(
        user=user, unit_code=unit_code, variant=variant, step=step,
    ))
    for recording in recordings:
        recording_delete(user=user, recording_id=recording.id)
    return len(recordings)


def reading_recording_save(
    *, user, unit_id: str | None, variant: str, raw_bytes: bytes,
    mime_type: str, duration: float = 0, step: str = "reading", keep: bool = False,
) -> AudioRecording:
    """
    Guarda mais uma leitura de (user, unidade, variante), encriptada (Fernet,
    core/audio_encryption.py): nunca escreve áudio em claro no disco.

    Com `keep` (o bloco de gravação de uma lição com guião)
    **acrescenta**: o aluno grava as vezes que quiser, ouve-se, e só o que ele
    escolher guardar chega aqui — até MAX_READING_RECORDINGS por unidade.
    Cheio, o pedido é recusado com "recording_limit_reached" e ele apaga uma na
    tabela para abrir lugar. O tecto é conferido no servidor porque dois
    separadores abertos passariam ao lado de um tecto só do browser.

    Sem `keep` **substitui**, que é o que o painel lateral do fluxo antigo
    sempre fez e o que ele continua a esperar: lá não há tabela, não há como
    apagar uma gravação à escolha, e um tecto só daria um erro que aquele ecrã
    não sabe explicar. Os níveis ainda por converter (A2–C2) ficam exactamente
    como estavam.

    A pronúncia **não é analisada aqui** — é em recording_clarity, quando ele
    carregar no botão.

    Ordem das operações, para uma falha nunca deixar o registo a apontar para
    um ficheiro inexistente: escreve-se o ficheiro e só depois a linha; se a
    linha falhar, o ficheiro é apagado. Dois pedidos simultâneos para o mesmo
    lugar dão 409 ao segundo, pelo unique_together de (user, unidade, variante,
    tipo, order).
    """
    if not unit_id:
        raise ApplicationError("unit_id is required", extra={"status": 400})
    if not raw_bytes:
        raise ApplicationError("audio file is required", extra={"status": 400}, code="audio_missing")
    if len(raw_bytes) > MAX_RECORDING_BYTES:
        raise ApplicationError("Recording is too large.", extra={"status": 400}, code="recording_too_large")

    unit = CurriculumUnit.objects.filter(code=unit_id, active=True).select_related("level").first()
    if not unit:
        raise ApplicationError("Unit not found", extra={"status": 404})

    saved = AudioRecording.objects.filter(
        user=user, unit_code=unit_id, variant=variant, recording_type="reading",
    )
    if not keep:
        return _reading_replace(
            user=user, unit=unit, unit_id=unit_id, variant=variant, raw_bytes=raw_bytes,
            mime_type=mime_type, duration=duration, step=step,
        )
    if saved.count() >= MAX_READING_RECORDINGS:
        raise ApplicationError(
            "No room for another recording.",
            extra={"status": 409}, code="recording_limit_reached",
        )
    # O `order` é a posição na base de dados e continua a crescer; a tabela do
    # browser é que numera as linhas de 1 a 3 pela data. Reaproveitar lugares
    # vagos obrigaria a mexer em linhas que não são desta gravação.
    last_order = saved.order_by("-order").values_list("order", flat=True).first() or 0

    encrypted = encrypt_audio(raw_bytes)
    ext = "mp4" if "mp4" in (mime_type or "") else "webm"
    # Instância só para gerar o nome no storage (upload_to e sufixo único);
    # nunca é gravada na base de dados.
    file_holder = AudioRecording(user=user, unit_code=unit_id, variant=variant, recording_type="reading")
    file_holder.audio_file.save(
        f"reading_{user.id}_{unit_id}_{variant}_{last_order + 1}.{ext}", ContentFile(encrypted), save=False,
    )
    storage = file_holder.audio_file.storage
    new_name = file_holder.audio_file.name

    try:
        with transaction.atomic():
            recording = AudioRecording.objects.create(
                user=user, unit=unit, unit_code=unit_id, variant=variant,
                level=unit.level.code if unit.level else "",
                recording_type="reading", order=last_order + 1, step=step,
                mime_type=mime_type or "audio/webm", duration=duration,
                audio_file=new_name,
            )
    except IntegrityError:
        _delete_file_quietly(storage, new_name)
        raise ApplicationError("Recording is already being saved.", extra={"status": 409})
    except Exception:
        _delete_file_quietly(storage, new_name)
        raise
    return recording


def _reading_replace(
    *, user, unit, unit_id: str, variant: str, raw_bytes: bytes,
    mime_type: str, duration: float, step: str,
) -> AudioRecording:
    """
    Substitui a gravação de leitura da unidade — o comportamento de sempre, que
    o painel do fluxo antigo usa (uma por unidade, com order=1).

    Ordem das operações, para uma falha nunca deixar o registo a apontar para
    um ficheiro inexistente: (1) escreve o ficheiro novo, com nome próprio;
    (2) actualiza ou cria a linha numa transacção, com a linha bloqueada;
    (3) depois de confirmada a transacção, apaga o ficheiro antigo.
    """
    encrypted = encrypt_audio(raw_bytes)
    ext = "mp4" if "mp4" in (mime_type or "") else "webm"
    file_holder = AudioRecording(user=user, unit_code=unit_id, variant=variant, recording_type="reading")
    file_holder.audio_file.save(f"reading_{user.id}_{unit_id}_{variant}.{ext}", ContentFile(encrypted), save=False)
    storage = file_holder.audio_file.storage
    new_name = file_holder.audio_file.name

    try:
        with transaction.atomic():
            recording = AudioRecording.objects.select_for_update().filter(
                user=user, unit_code=unit_id, variant=variant, recording_type="reading", order=1,
            ).first()
            if recording is None:
                recording = AudioRecording(
                    user=user, unit_code=unit_id, variant=variant, recording_type="reading", order=1,
                )
                old_name = None
            else:
                old_name = recording.audio_file.name if recording.audio_file else None
            recording.unit = unit
            recording.level = unit.level.code if unit.level else ""
            recording.mime_type = mime_type or "audio/webm"
            recording.duration = duration
            recording.step = step
            recording.audio_file = new_name
            # Gravação nova, veredicto por fazer: a análise é a pedido.
            recording.feedback = {}
            recording.save()
            if old_name != new_name:
                _delete_file_after_commit(storage, old_name)
    except IntegrityError:
        _delete_file_quietly(storage, new_name)
        raise ApplicationError("Recording is already being saved.", extra={"status": 409})
    except Exception:
        _delete_file_quietly(storage, new_name)
        raise
    return recording


def recording_play(*, user, recording_id) -> tuple[bytes, str]:
    """
    Áudio desencriptado e tipo de uma gravação do utilizador: (bytes,
    mime_type). Serve **todos** os tipos — leitura, parte oral e pronúncia.

    É o único caminho para ouvir uma gravação. O URL do storage não é usado por
    duas razões independentes: o ficheiro está encriptado, e um URL de storage
    não verifica de quem é a gravação. Os nomes são previsíveis
    (`speaking_<id do aluno>_<unidade>_<variante>_<n>`), por isso servi-lo pelo
    nginx põe a voz de qualquer aluno a uma adivinha de distância.

    O ficheiro é aberto e fechado aqui. Gravação inexistente, sem ficheiro ou
    de outro utilizador → 404.
    """
    recording = AudioRecording.objects.filter(id=recording_id, user=user).first()
    if not recording or not recording.audio_file:
        raise ApplicationError("Recording not found", extra={"status": 404})

    with recording.audio_file.open("rb") as audio:
        stored = audio.read()
    return decrypt_audio(stored), recording.mime_type or "audio/webm"


def speaking_recording_save(
    *, user, unit_id: str | None, variant: str, raw_bytes: bytes,
    mime_type: str, duration: float = 0, step: str = "", exercise_key: str = "",
) -> AudioRecording:
    """
    Grava uma tentativa da parte oral, **encriptada** (Fernet,
    core/audio_encryption.py), como as de leitura: nunca escreve voz em claro
    no disco. Ouvi-la passa por recording_play, que filtra por utilizador e
    decifra; audio_file.url não é servido a ninguém. Cada gravação é uma linha
    nova, com order a incrementar, para guardar o histórico de tentativas.

    A transcrição não é afectada: o Whisper corre sobre o upload do pedido
    (services/chat/chat.py: chat_transcribe_audio), num ficheiro temporário
    apagado a seguir, e nunca sobre o ficheiro guardado.

    `step` diz de que step da lição veio; vazio quando veio do Practice. É o
    que mantém as duas origens separadas: o modal de um step mostra só as
    gravações desse step, e uma lista do Practice nunca traz as das lições.

    `exercise_key` diz de que exercício oral veio, e é por ele que o tecto é
    contado: passadas MAX_SPOKEN_RECORDINGS, a mais antiga **desse exercício**
    sai com o ficheiro. Sem esta chave o tecto seria por unidade, e fazer a
    segunda conversa de uma unidade despejava as gravações da primeira — o
    aluno voltava lá e encontrava a tabela vazia.

    Ordem das operações, a mesma de reading_recording_save e pela mesma razão:
    escreve-se o ficheiro e só depois a linha; se a linha falhar, o ficheiro é
    apagado. Ao contrário, uma falha a gravar o áudio deixava uma linha a
    apontar para nada, que a tabela mostra e que não toca.
    """
    if not unit_id:
        raise ApplicationError("unit_id is required", extra={"status": 400})
    if not raw_bytes:
        raise ApplicationError("audio file is required", extra={"status": 400}, code="audio_missing")
    if len(raw_bytes) > MAX_RECORDING_BYTES:
        raise ApplicationError("Recording is too large.", extra={"status": 400}, code="recording_too_large")

    unit = CurriculumUnit.objects.filter(code=unit_id, active=True).select_related("level").first()
    if not unit:
        raise ApplicationError("Unit not found", extra={"status": 404})

    last_order = AudioRecording.objects.filter(
        user=user, unit_code=unit_id, variant=variant, recording_type="speaking",
    ).order_by("-order").values_list("order", flat=True).first() or 0
    order = last_order + 1

    ext = "mp4" if "mp4" in (mime_type or "") else "webm"
    # Instância só para gerar o nome no storage (upload_to e sufixo único);
    # nunca é gravada na base de dados.
    file_holder = AudioRecording(user=user, unit_code=unit_id, variant=variant, recording_type="speaking")
    file_holder.audio_file.save(
        f"speaking_{user.id}_{unit_id}_{variant}_{order}.{ext}",
        ContentFile(encrypt_audio(raw_bytes)), save=False,
    )
    storage = file_holder.audio_file.storage
    new_name = file_holder.audio_file.name

    try:
        recording = AudioRecording.objects.create(
            user=user, unit=unit, unit_code=unit_id, variant=variant,
            level=unit.level.code if unit.level else "",
            recording_type="speaking", order=order, step=step,
            exercise_key=exercise_key,
            mime_type=mime_type or "audio/webm", duration=duration,
            audio_file=new_name,
        )
    except Exception:
        _delete_file_quietly(storage, new_name)
        raise
    _evict_old_spoken(user=user, unit_code=unit_id, variant=variant, step=step, exercise_key=exercise_key)
    return recording


def _evict_old_spoken(*, user, unit_code: str, variant: str, step: str, exercise_key: str) -> int:
    """
    Deixa só as MAX_SPOKEN_RECORDINGS mais recentes deste exercício; as outras
    saem com os ficheiros.

    Sem `exercise_key` não despeja nada: uma gravação sem essa chave não diz de
    que exercício é, e apagar à sorte tira ao aluno uma gravação que ele pode
    querer.

    Returns:
        Quantas foram apagadas.
    """
    if not exercise_key:
        return 0
    extra = list(
        AudioRecording.objects.filter(
            user=user, unit_code=unit_code, variant=variant,
            recording_type="speaking", step=step, exercise_key=exercise_key,
        ).order_by("-created_at", "-order")[MAX_SPOKEN_RECORDINGS:]
    )
    for recording in extra:
        recording_delete(user=user, recording_id=recording.id)
    return len(extra)
