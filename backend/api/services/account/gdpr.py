"""
api/services/account/gdpr.py

Direito ao apagamento (delete_user_account + limpeza de ficheiros
físicos) e direito de acesso/portabilidade (export_user_data) —
os dois lados da política de dados pessoais.

_list_exam_recording_paths serve as duas operações: o apagamento usa-a para
saber o que apagar do storage e a exportação para listar os caminhos.
"""
from __future__ import annotations

import logging

from django.contrib.auth.models import User

from ...core.exceptions import ApplicationError
from ...models import UserProfile
from .tokens import _blacklist_all_user_tokens

logger = logging.getLogger("anglobot.auth")


def delete_user_account(*, user: User, password: str = "") -> None:
    """
    Apaga a conta (direito ao apagamento), depois de confirmar a password,
    para uma sessão comprometida não conseguir apagar a conta sem voltar a
    confirmar a identidade.

    O CASCADE das FKs para User apaga as linhas, mas não os ficheiros em
    disco (FileField/ImageField não apagam o ficheiro com a linha). As
    gravações do Speaking (exam_recordings/{user.id}/...) nem têm linha
    própria: são geridas por default_storage
    (services/exam/exam.py: exam_transcribe_speaking_answer). Por isso os
    ficheiros são apagados primeiro, enquanto o User ainda existe para
    calcular os caminhos.
    """
    if not password or not user.check_password(password):
        raise ApplicationError(
            "Incorrect password.", extra={"status": 400, "field": "password"}, code="incorrect_password",
        )

    ficheiros_por_apagar = _delete_user_files(user)
    if ficheiros_por_apagar:
        # Uma linha só, com a lista inteira: é o que resta para encontrar os
        # ficheiros depois de a conta deixar de existir.
        logger.error(
            "Account deleted with %s file(s) still on disk for user_id=%s: %s",
            len(ficheiros_por_apagar), user.id, "; ".join(ficheiros_por_apagar),
        )

    _blacklist_all_user_tokens(user)

    # O CASCADE das FKs para User apaga todas as linhas do aluno (perfil,
    # progresso, sessões das lições, do exame e do Progress Check, palavras e
    # secções guardadas, estudo por dia, tentativas, gravações, moderação e
    # tokens).
    user.delete()


def _delete_user_files(user: User) -> list[str]:
    """Apaga os ficheiros físicos associados a este utilizador, ANTES de
    apagar as linhas da Base de Dados — ver nota completa em
    delete_user_account acima.

    Devolve os caminhos que não foi possível apagar. Um apagamento que falhe
    não trava os seguintes — parar a meio deixava a conta por apagar, que é
    pior —, mas o caminho tem de sobreviver à conta: os caminhos das gravações
    calculam-se a partir do `User`, e com a linha apagada deixa de haver por
    onde os encontrar.
    """
    from django.core.files.storage import default_storage

    from ...models import AudioRecording

    # Caminhos que ficaram em disco. SECURITY: são dados pessoais de uma conta
    # que o aluno mandou apagar, e é por isso que vão para o log em vez de se
    # perderem.
    falhados: list[str] = []

    # Avatar (ImageField) — só se for um ficheiro enviado, não uma URL
    # externa (avatar_url).
    profile = UserProfile.objects.filter(user=user).first()
    if profile and profile.avatar:
        try:
            profile.avatar.delete(save=False)
        except Exception:
            falhados.append(profile.avatar.name)
            logger.exception("Failed to delete avatar file for user_id=%s", user.id)

    # Gravações das lições (AudioRecording.audio_file: reading, speaking, pronunciation)
    for recording in AudioRecording.objects.filter(user=user):
        if recording.audio_file:
            try:
                recording.audio_file.delete(save=False)
            except Exception:
                falhados.append(recording.audio_file.name)
                logger.exception(
                    "Failed to delete AudioRecording file id=%s for user_id=%s",
                    recording.id, user.id,
                )

    # Gravações de Speaking do exame e do Progress Check, que não têm
    # modelo próprio. As mesmas funções de listagem servem o export.
    for path in _list_exam_recording_paths(user) + _list_progress_check_recording_paths(user):
        try:
            default_storage.delete(path)
        except Exception:
            falhados.append(path)
            logger.exception(
                "Failed to delete speaking recording %s for user_id=%s", path, user.id,
            )

    return falhados


# Eventos do motor das lições que contêm alguma coisa do aluno, e o que de cada
# um lhe pertence (services/lesson/script/engine.py descreve a forma completa).
#
# Fora desta lista ficam os eventos que são **guião**: "bot" (as falas da
# lição), "card" (as fichas de vocabulário e de gramática) e "picture" (as
# imagens). Nos que ficam, os campos de conteúdo — "content", "reference",
# "suggestions", "audio" — também não entram: são o enunciado, não a resposta.
_LEARNER_EVENT_FIELDS: dict[str, tuple[str, ...]] = {
    # O que o aluno escreveu na conversa, incluindo as conversas laterais.
    "user": ("text", "aside"),
    # Respostas a um exercício, com a correcção: "result" é o acerto à primeira,
    # "answers" o que ele respondeu e "grade" como foi corrigido.
    "exercise": ("block_id", "exercise_type", "result", "answers", "grade"),
    # Parte oral: o resumo do que ele disse.
    "spoken": ("block_id", "exercise_type", "summary"),
    # Texto escrito por ele e o feedback que recebeu.
    "writing": ("block_id", "exercise_type", "text", "feedback"),
    # Pergunta aberta: se chegou a responder.
    "open": ("block_id", "answered"),
    # Houve uma gravação neste bloco; o áudio sai por audio_recordings_metadata.
    "recording": ("block_id",),
    # Avisos dados em resposta ao que ele escreveu (língua errada, pista).
    "hint": ("language", "english", "aside"),
    # Relatório do fim do step: as contas dele, sem o texto do guião.
    "summary": ("report",),
}


def _learner_events(events: list) -> list[dict]:
    """
    A parte do aluno na conversa de um step, sem o guião da lição.

    `state["events"]` guarda a lição inteira como ela é desenhada no ecrã — cada
    fala do bot, cada ficha de vocabulário, o enunciado de cada exercício, o
    texto do reading. Isso é o curso e não o aluno: um export que o leve inteiro
    entrega o currículo do AngloBot a quem carregar no botão.

    O direito de portabilidade é sobre os dados **dele** — o que escreveu, o que
    respondeu, o que foi corrigido. É o que fica: cada evento reduzido aos
    campos de _LEARNER_EVENT_FIELDS, e os eventos que são só guião deixados de
    fora. Sem nada que lhe pertença, o evento não entra.
    """
    result: list[dict] = []
    for event in events:
        if not isinstance(event, dict):
            continue
        fields = _LEARNER_EVENT_FIELDS.get(event.get("kind"))
        if fields is None:
            continue
        kept = {
            field: event[field]
            for field in fields
            if event.get(field) not in (None, "", False)
        }
        # Um exercício que ele nunca chegou a responder, ou um bloco de
        # gravação por onde passou sem gravar, não tem nada dele: fora. O
        # block_id sozinho não é dado pessoal nenhum.
        if not kept or set(kept) <= {"block_id", "exercise_type"}:
            continue
        result.append({"kind": event["kind"], **kept})
    return result


def export_user_data(*, user: User) -> dict:
    """
    Os dados pessoais do utilizador num dicionário serializável em JSON
    (direito de acesso e portabilidade), incluindo o que ele próprio produziu
    (o que escreveu, o que respondeu, o feedback que recebeu), e não só
    metadados.

    **O conteúdo do curso não entra.** O que o aluno tem direito a levar é o
    que é dele; o guião das lições, as fichas e os enunciados dos exercícios
    são do AngloBot e estavam ali para ele aprender. A conversa de cada step
    sai por _learner_events, com a parte dele e sem a parte da lição.

    As gravações de áudio aparecem só pelos metadados; o áudio em si vai no
    ZIP, quando ele o pede.
    """
    from django.utils import timezone as _timezone

    from ...models import (
        AudioRecording,
        ExamSession,
        FreeTalkModeration,
        LearningAttempt,
        LessonStepSession,
        PracticeCompletion,
        ProgressCheckSession,
        SavedSection,
        StudyDay,
        UserProfile,
        UserProgress,
        VocabularyEntry,
    )

    profile = UserProfile.objects.filter(user=user).first()

    data: dict = {
        "exported_at": _timezone.now().isoformat(),
        "account": {
            "username": user.username,
            "email": user.email,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "date_joined": user.date_joined.isoformat(),
        },
    }

    if profile:
        data["account"].update({
            "display_name": profile.display_name,
            "avatar_url": profile.avatar.url if profile.avatar else (profile.avatar_url or None),
            "native_language": profile.native_language,
            # A língua da interface, que é independente da materna.
            "ui_language": profile.ui_language,
            # O fuso horário do browser, que decide o dia local (study_time.py).
            "timezone": profile.timezone,
            "interests": profile.interests,
            "active_variant": profile.active_variant,
            "email_verified": profile.email_verified,
            "onboarding_completed": profile.onboarding_completed,
            "terms_accepted": profile.terms_accepted,
            "terms_accepted_at": (
                profile.terms_accepted_at.isoformat() if profile.terms_accepted_at else None
            ),
        })

    data["progress"] = [
        {
            "variant": p.variant,
            "placement_level": p.placement_level,
            "current_roadmap_level": p.current_roadmap_level,
            "current_level": p.current_level.code if p.current_level else None,
            "current_unit": p.current_unit_code,
            "current_step_id": p.current_step_id,
            "completed_units": p.completed_units,
            "completed_units_log": p.completed_units_log,
            "completed_steps": p.completed_steps,
            "completed_steps_log": p.completed_steps_log,
            "current_streak": p.current_streak,
            "longest_streak": p.longest_streak,
            "last_activity_date": (
                p.last_activity_date.isoformat() if p.last_activity_date else None
            ),
            "total_study_seconds": p.total_study_seconds,
            "last_study_at": p.last_study_at.isoformat() if p.last_study_at else None,
            "bot_voice": p.bot_voice,
            "progress_checks": p.progress_checks,
            "level_tests": p.level_tests,
        }
        for p in UserProgress.objects.filter(user=user)
    ]

    data["exam_history"] = [
        {
            "level": s.level,
            "variant": s.variant,
            "status": s.status,
            "certified_level": s.certified_level,
            "passed": s.passed,
            "percentage": s.percentage(),
            "component_scores": s.component_scores(),
            "writing_feedback": s.writing_feedback,
            "speaking_feedback": s.speaking_feedback,
            "speaking_transcript": s.speaking_transcript,
            "created_at": s.created_at.isoformat(),
            "completed_at": s.completed_at.isoformat() if s.completed_at else None,
        }
        for s in ExamSession.objects.filter(user=user).order_by("-created_at")
    ]

    data["progress_check_history"] = [
        {
            "unit_code": pc.unit.code if pc.unit else None,
            "unit_title": pc.unit.title if pc.unit else None,
            "variant": pc.variant,
            "status": pc.status,
            "score": pc.score,
            "passed": pc.passed,
            "started_at": pc.started_at.isoformat(),
            "completed_at": pc.completed_at.isoformat() if pc.completed_at else None,
            # Demonstração aberta pela feature flag, fora da ordem do
            # percurso: a exportação diz o mesmo que o histórico do perfil.
            "demo": pc.demo,
        }
        for pc in ProgressCheckSession.objects.filter(user=user).order_by("-started_at")
    ]

    # As palavras que o aluno guardou, e mais nada delas. As definições, os
    # exemplos e as marcas vêm do dicionário Merriam-Webster: são conteúdo
    # licenciado de terceiros, não um dado pessoal dele, e redistribuí-los num
    # ficheiro que qualquer conta descarrega não é o que a licença permite nem
    # o que a portabilidade pede. O que é dele é a escolha — que palavra
    # guardou, em que nível, em que variante e quando.
    data["vocabulary"] = [
        {
            "word": v.word,
            "level": v.level,
            "variant": v.variant,
            "created_at": v.created_at.isoformat(),
        }
        for v in VocabularyEntry.objects.filter(user=user).order_by("-created_at")
    ]

    # O que o aluno fez em cada step das lições. Só a parte dele da conversa
    # (_learner_events): o guião da lição não é dado pessoal e não sai daqui.
    data["lesson_steps"] = [
        {
            "variant": s.variant,
            "unit_code": s.unit.code,
            "step": s.step,
            "completed": s.completed,
            "your_turns": _learner_events((s.state or {}).get("events") or []),
            "created_at": s.created_at.isoformat(),
            "updated_at": s.updated_at.isoformat(),
        }
        for s in LessonStepSession.objects.filter(user=user).select_related("unit").order_by("-updated_at")
    ]

    data["audio_recordings_metadata"] = [
        {
            "recording_type": r.recording_type,
            "unit_code": r.unit_code,
            "variant": r.variant,
            # De onde veio a gravação: o step da lição, ou vazio se foi do
            # Practice. Faz parte do registo tanto como a unidade.
            "step": r.step,
            "exercise_key": r.exercise_key,
            "order": r.order,
            "duration_seconds": r.duration,
            "transcript": r.transcript,
            "feedback": r.feedback,
            # Onde o áudio está dentro do ZIP, quando o export foi pedido com
            # as gravações; None quando não foi. O caminho no storage não sai
            # daqui: não diz nada ao aluno e descreve a arrumação do servidor.
            "file": _zip_member_name(r) if r.audio_file else None,
            "created_at": r.created_at.isoformat(),
        }
        for r in AudioRecording.objects.filter(user=user)
    ]

    # O tempo de estudo por dia local (o relógio de estudo).
    data["study_days"] = [
        {"variant": d.variant, "date": d.date.isoformat(), "seconds": d.seconds}
        for d in StudyDay.objects.filter(user=user).order_by("date")
    ]

    # As secções das fichas guardadas (a referência; o conteúdo é o da ficha).
    data["saved_sections"] = [
        {"unit_code": s.unit.code, "variant": s.variant, "skill": s.skill, "section_id": s.section_id,
         "saved_at": s.created_at.isoformat()}
        for s in SavedSection.objects.filter(user=user).select_related("unit").order_by("created_at")
    ]

    # As 1.ªs tentativas do Practice ("bank:<id>") e das lições
    # ("lesson:<step>:<bloco>"), que alimentam as sugestões.
    data["learning_attempts"] = [
        {"item_type": a.item_type, "item_key": a.item_key, "unit_code": a.unit_code, "level": a.level,
         "variant": a.variant, "correct": a.correct, "score": a.score, "max_score": a.max_score,
         "source": a.source, "created_at": a.created_at.isoformat()}
        for a in LearningAttempt.objects.filter(user=user).order_by("created_at")
    ]

    # Os exercícios do banco do Practice levados até ao fim
    # (models/practice/practice_completion.py). Facto separado da tentativa:
    # uma tentativa sem conclusão é um exercício corrigido e abandonado.
    data["practice_completions"] = [
        {"exercise_id": c.exercise_id, "skill": c.exercise.skill, "unit_code": c.exercise.unit.code,
         "variant": c.exercise.variant, "exercise_type": c.exercise.exercise_type,
         "completed_at": c.created_at.isoformat()}
        for c in PracticeCompletion.objects.filter(user=user)
        .select_related("exercise__unit").order_by("created_at")
    ]

    # Avisos e bloqueio do free talk (moderação, services/moderation/strikes.py).
    moderation = FreeTalkModeration.objects.filter(user=user).first()
    data["free_talk_moderation"] = None if moderation is None else {
        "warnings": moderation.warnings,
        "meaning_asked_at": moderation.meaning_asked_at.isoformat() if moderation.meaning_asked_at else None,
        "blocked_until": moderation.blocked_until.isoformat() if moderation.blocked_until else None,
    }

    # O áudio das avaliações não entra porque não existe: serve a nota de
    # pronúncia e é apagado quando ela está feita
    # (services/user/assessment_recordings.py). A nota em si vai no
    # exam_history e no progress_check_history. Dito em vez de omitido, para a
    # ausência não se ler como uma falta.
    data["speaking_assessment_recordings"] = (
        "As gravações de Speaking do exame de nível e do Progress Check não são "
        "guardadas: servem a avaliação da pronúncia, feita no momento, e são "
        "apagadas a seguir. A avaliação está em exam_history e em "
        "progress_check_history."
    )

    return data


# Extensões por tipo MIME das gravações, para o ficheiro dentro do ZIP abrir
# com um duplo clique em vez de ficar sem tipo.
_EXTENSION_BY_MIME = {
    "audio/webm": "webm",
    "audio/mp4": "mp4",
    "audio/mpeg": "mp3",
    "audio/ogg": "ogg",
    "audio/wav": "wav",
}


def _zip_member_name(recording) -> str:
    """
    Caminho de uma gravação dentro do ZIP do export.

    Agrupado por tipo e nomeado pelo que o aluno reconhece — a unidade, a
    variante, o step e a ordem —, não pelo nome no storage.
    """
    extension = _EXTENSION_BY_MIME.get(recording.mime_type or "", "webm")
    parts = [recording.unit_code or "sem-unidade", recording.variant or "UK"]
    if recording.step:
        parts.append(recording.step)
    parts.append(str(recording.order))
    return f"recordings/{recording.recording_type}/{'_'.join(parts)}.{extension}"


def export_user_data_archive(*, user: User, destination: str) -> int:
    """
    Escreve em `destination` o ZIP do export: `data.json` e, dentro de
    `recordings/`, o áudio das gravações do aluno já decifrado.

    O ZIP existe porque áudio não cabe num JSON: em base64 cresce um terço e
    obriga a ter o export inteiro em memória dos dois lados. Aqui cada gravação
    é lida, decifrada e escrita uma de cada vez, e o resultado fica em disco,
    pronto a ser servido sem voltar a passar por memória.

    A encriptação em repouso protege o disco de quem chegue ao disco, não o
    dono dos próprios dados: o export corre autenticado como ele, decifra com a
    mesma função que o endpoint de ouvir usa (core/audio_encryption.py) e
    entrega o áudio legível.

    Uma gravação que não possa ser lida ou decifrada é saltada, com o erro
    registado, e o nome dela fica na lista `recordings_missing` do `data.json`:
    o aluno recebe o resto em vez de nada, e fica a saber o que faltou.

    Returns:
        Quantas gravações entraram no ZIP.
    """
    import json
    import zipfile

    from ...core.audio_encryption import decrypt_audio
    from ...models import AudioRecording

    data = export_user_data(user=user)
    written = 0
    missing: list[str] = []

    with zipfile.ZipFile(destination, "w", zipfile.ZIP_DEFLATED) as archive:
        for recording in AudioRecording.objects.filter(user=user):
            if not recording.audio_file:
                continue
            member = _zip_member_name(recording)
            try:
                with recording.audio_file.open("rb") as handle:
                    archive.writestr(member, decrypt_audio(handle.read()))
            except Exception:  # noqa: BLE001 — uma gravação ilegível não leva o export atrás
                logger.exception(
                    "Export: gravação %s do user_id=%s ilegível", recording.id, user.id,
                )
                missing.append(member)
                continue
            written += 1

        if missing:
            data["recordings_missing"] = missing
        archive.writestr(
            "data.json", json.dumps(data, indent=2, ensure_ascii=False, default=str),
        )

    return written


def _list_recording_paths(root: str, user: User) -> list[str]:
    """
    Caminhos de todas as gravações de um utilizador numa raiz de storage
    organizada como "<root>/<user_id>/<session_id>/<ficheiro>".

    Só devolve caminhos, nunca o conteúdo. Uma pasta inexistente dá [].
    """
    from django.core.files.storage import default_storage

    folder = f"{root}/{user.id}/"
    paths: list[str] = []
    try:
        dirs, _files = default_storage.listdir(folder)
        for session_dir in dirs:
            session_path = f"{folder}{session_dir}/"
            _, session_files = default_storage.listdir(session_path)
            paths.extend(f"{session_path}{filename}" for filename in session_files)
    except (FileNotFoundError, NotADirectoryError, OSError):
        pass
    return paths


def _list_exam_recording_paths(user: User) -> list[str]:
    """Gravações de Speaking do exame de nível (exam_recordings/)."""
    return _list_recording_paths("exam_recordings", user)


def _list_progress_check_recording_paths(user: User) -> list[str]:
    """Gravações de Speaking do Progress Check (progress_check_recordings/)."""
    return _list_recording_paths("progress_check_recordings", user)
