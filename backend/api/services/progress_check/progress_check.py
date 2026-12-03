"""
api/services/progress_check/progress_check.py

Operações de escrita sobre ProgressCheckSession: início, pontuação de cada
módulo, abandono e conclusão do Progress Check de uma unidade, e transcrição
das respostas do Speaking. Segue a estrutura de services/exam/exam.py sem
importar nada dele; as avaliações por LLM (evaluate_guided_email,
evaluate_speaking_holistic, evaluate_pronunciation) vêm dos engines partilhados
em services/ai/engines/, que recebem o nível.

A ponderação dos módulos e o limiar de aprovação estão em
selectors/progress_check/progress_check.py (progress_check_module_weights,
PROGRESS_CHECK_PASS_THRESHOLD).

Erros com código próprio: "progress_check_cooldown" (período de espera, estado
429, com extra.next_available); "unit_under_construction" e, ao começar, os de
eligibility.py:progress_check_block_reason (409).
"""
from __future__ import annotations

import logging
import os
import re
import tempfile
from copy import deepcopy
from datetime import timedelta
from pathlib import Path
from typing import Any

from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.db import transaction
from django.utils import timezone

from ...core.exceptions import ApplicationError, ScoringUnavailable
from ...core.word_limit import breaks_word_limit
from ...models import CurriculumUnit, ProgressCheckSession, UserProgress
from ...models.progress_check.progress_check_exam import ProgressCheckExam
from ...selectors.curriculum.curriculum import unit_under_construction
from ...selectors.progress_check.progress_check import (
    MODULE_PROGRESS_CHECK_EXAM_FIELD,
    PROGRESS_CHECK_COOLDOWN_DAYS,
    PROGRESS_CHECK_PASS_THRESHOLD,
    progress_check_exclude_numbers_build,
    progress_check_module_durations,
    progress_check_module_weights,
    progress_check_recent_session_get,
    progress_check_session_get,
)
from ..ai.engines.pattern_feedback import evaluate_module_pattern_feedback
from ..lesson.script.completion import unit_steps
from ..moderation.strikes import assert_chat_not_blocked
from ..user.assessment_recordings import (
    PROGRESS_CHECK_RECORDINGS_ROOT as _PROGRESS_CHECK_RECORDINGS_ROOT,
    progress_check_recordings_purge,
)
from ..user.user_progress import progress_update
from .eligibility import progress_check_block_reason

logger = logging.getLogger("anglobot.progress_check")


# Chaves que guardam respostas certas em qualquer ProgressCheckExercise.content.
# Removidas a qualquer profundidade antes de o conteúdo ser enviado ao
# frontend, para que um exercise_type novo nunca exponha o gabarito por
# omissão.
PROGRESS_CHECK_ANSWER_KEYS = frozenset({
    "answer", "accepted", "part_1_accepted", "part_2_accepted",
    "part_a_answers", "part_b_answers",
})


# Janela em que um novo início reaproveita a sessão acabada de criar, em vez de
# aplicar o período de espera (ver _progress_check_session_to_resume).
START_RETRY_WINDOW = timedelta(minutes=2)

# Campos de nota de ProgressCheckSession; com algum preenchido, a sessão já tem
# trabalho do aluno e não é reaproveitada.
_PROGRESS_CHECK_SCORE_FIELDS = (
    "listening_score", "reading_use_of_english_score", "writing_score", "speaking_score",
)


def _remove_answer_keys(value):
    """
    Remove, em dicionários a qualquer profundidade (incluindo dentro de
    listas), todas as chaves de PROGRESS_CHECK_ANSWER_KEYS. Altera `value`
    no próprio sítio e devolve-o.
    """
    if isinstance(value, dict):
        for key in PROGRESS_CHECK_ANSWER_KEYS & value.keys():
            del value[key]
        for child in value.values():
            _remove_answer_keys(child)
    elif isinstance(value, list):
        for child in value:
            _remove_answer_keys(child)
    return value


def _strip_progress_check_exercise_answers(content: dict, exercise_type: str) -> dict:
    """
    Cópia de ProgressCheckExercise.content sem as respostas certas, para
    enviar ao frontend em progress_check_start.

    Remove todas as chaves de PROGRESS_CHECK_ANSWER_KEYS em qualquer nível
    do conteúdo, para todos os exercise_type. A pontuação lê sempre o
    conteúdo directamente da BD e nunca passa por aqui.

    Args:
        content:       ProgressCheckExercise.content.
        exercise_type: tipo do exercício (não altera o resultado; mantido
                       na assinatura por ser o contrato usado pelo chamador).

    Returns:
        Cópia profunda sem chaves de resposta. `content` nunca é alterado.
    """
    return _remove_answer_keys(deepcopy(content or {}))


def _progress_check_session_to_resume(*, user, unit, variant: str) -> ProgressCheckSession | None:
    """
    Sessão que um novo início (sem session_id) deve reaproveitar: em curso,
    criada há menos de START_RETRY_WINDOW para a mesma unidade e variante, sem
    respostas gravadas nem notas.

    É o caso de um início que teve sucesso mas cuja resposta não chegou ao
    frontend (timeout, rede): a repetição do pedido recebe a mesma sessão e o
    mesmo exame, em vez do período de espera. Não dá vantagem ao aluno: os
    exercícios são os mesmos e o tempo do módulo conta desde o início original.
    """
    session = (
        ProgressCheckSession.objects.filter(
            user=user, unit=unit, variant=variant, status="in_progress",
            started_at__gte=timezone.now() - START_RETRY_WINDOW,
        )
        .order_by("-started_at")
        .first()
    )
    if not session or session.partial_answers:
        return None
    if any(getattr(session, field) is not None for field in _PROGRESS_CHECK_SCORE_FIELDS):
        return None
    return session


def _progress_check_session_still_running(*, user, unit, variant: str) -> ProgressCheckSession | None:
    """
    Sessão em curso desta unidade e variante cujo módulo ainda não esgotou o
    tempo, ou seja, que está plausivelmente aberta noutro sítio.

    Distingue quem já fez o Progress Check no período de espera de quem o tem
    aberto noutro separador, noutro browser ou noutro dispositivo. O segundo
    não gastou tentativa nenhuma.

    Uma sessão presa tem o tempo do módulo esgotado e **não** entra aqui, por
    isso continua a contar para o período de espera.
    """
    session = (
        ProgressCheckSession.objects.filter(
            user=user, unit=unit, variant=variant, status="in_progress",
        )
        .order_by("-started_at")
        .first()
    )
    if not session or not session.module_started_at:
        return None

    duracao = progress_check_module_durations(unit.level.code).get(session.current_module, 15)
    if _module_time_remaining(
        started_at=session.module_started_at, duration_minutes=duracao,
    ) <= 0:
        return None
    return session


def _progress_check_session_create(*, user, unit, variant: str, module: str,
                                   demo: bool = False, environment: str = "",
                                   fullscreen: bool | None = None) -> ProgressCheckSession:
    """
    Cria a sessão de uma tentativa nova, depois de verificar duas coisas: que
    não há já um Progress Check a decorrer desta unidade e variante, e o
    período de espera (PROGRESS_CHECK_COOLDOWN_DAYS; dispensado pela feature
    flag "progress_check_cooldown_bypassed", selectors/system/feature_flags.py,
    para demonstrações).

    A verificação da sessão a decorrer vem primeiro e **não abandona nada**:
    um Progress Check aberto noutro sítio é devolvido como
    "progress_check_in_progress" e continua onde estava. As sessões em curso
    que ficam abandonadas mais abaixo são só as que já esgotaram o tempo do
    módulo.

    `demo`: a tentativa só está a acontecer porque a flag
    "progress_check_unlocked" abriu esta unidade fora de ordem.

    A `progress_check_cooldown_bypassed` **não** marca demonstração, e a
    assimetria é de propósito: ao contrário da
    "progress_check_unlocked", ela não está em `GUARDED_BY_MASTER_SWITCH`, ou
    seja pode estar mesmo ligada em produção, e a sua descrição classifica-a
    como conveniência e não integridade ("não desliga nenhuma proteção
    anti-fraude"). Marcar estas tentativas como demonstração parava o percurso
    de alunos a sério, em silêncio. A flag muda **quando** se pode repetir, não
    **se** aquela unidade contava.
    """
    from ...selectors.system.feature_flags import get_feature_flags
    cooldown_bypassed = get_feature_flags().get("progress_check_cooldown_bypassed", False)

    a_decorrer = _progress_check_session_still_running(user=user, unit=unit, variant=variant)
    if a_decorrer:
        raise ApplicationError(
            "You already have this progress check open. Finish it where you "
            "started it, or leave it and try again when the module time runs out.",
            extra={"status": 409},
            code="progress_check_in_progress",
        )

    recent = (
        progress_check_recent_session_get(user=user, unit=unit, variant=variant)
        if not cooldown_bypassed else None
    )
    if recent:
        next_available = recent.started_at + timedelta(days=PROGRESS_CHECK_COOLDOWN_DAYS)
        raise ApplicationError(
            f"You can attempt this progress check again after {next_available.strftime('%d %b %Y at %H:%M')}.",
            extra={"status": 429, "next_available": next_available.isoformat()},
            code="progress_check_cooldown",
        )

    # Sessões presas em "in_progress" (aba fechada, crash do browser) passam a
    # abandonadas, e as gravações que tenham deixado saem com elas.
    stale = list(
        ProgressCheckSession.objects
        .filter(user=user, unit=unit, variant=variant, status="in_progress")
        .values_list("id", flat=True)
    )
    if stale:
        ProgressCheckSession.objects.filter(id__in=stale).update(status="abandoned")
        for stale_id in stale:
            progress_check_recordings_purge(user_id=user.id, session_id=stale_id)

    return ProgressCheckSession.objects.create(
        user=user, unit=unit, variant=variant, status="in_progress",
        current_module=module, module_started_at=timezone.now(), demo=demo,
        client_environment=environment or "", client_fullscreen=fullscreen,
    )


@transaction.atomic
def progress_check_start(
    *, user, unit_code: str, variant: str = "UK", module: str = "listening",
    session_id=None, environment: str = "", fullscreen: bool | None = None,
) -> dict[str, Any]:
    """
    Inicia o Progress Check (sem session_id) ou continua a sessão existente, e
    devolve os exercícios do módulo.

    Como exam_start, gera um ProgressCheckExam aleatório por módulo
    (ProgressCheckExamManager.generate) e liga-o à ProgressCheckSession pela FK
    do módulo. Na criação da sessão aplica o período de espera entre tentativas
    da mesma unidade e variante (PROGRESS_CHECK_COOLDOWN_DAYS).

    `variant` é normalizado para maiúsculas, a forma gravada em
    ProgressCheckExercise.variant.

    Uma unidade em construção (selectors/curriculum/curriculum.py:
    unit_under_construction) dá 409 unit_under_construction. Uma sessão nova
    só começa na unidade actual da variante, por concluir e com os steps todos
    concluídos (eligibility.py); senão 409 com o código da regra.

    Corre numa transacção, como exam_start: uma falha na geração ou na
    montagem dos exercícios desfaz a sessão criada, para a repetição automática
    do pedido não cair no período de espera. Um início repetido pouco depois de
    outro com sucesso (resposta perdida) reaproveita a sessão e o exame já
    gerados (_progress_check_session_to_resume); com o exame do módulo já
    ligado, é esse o devolvido.

    Returns:
        {"session": ProgressCheckSession, "lesson_context": dict,
         "time_remaining": segundos que faltam no módulo}.
    """
    # O bloqueio da moderação é da conta e fecha as cinco actividades, como no
    # exame de nível, no Practice e nas lições. Lido à entrada, e não na escrita
    # de cada resposta.
    assert_chat_not_blocked(user=user)

    variant = variant.upper()
    unit = CurriculumUnit.objects.filter(code=unit_code, active=True).first()
    if not unit:
        raise ApplicationError("Curriculum unit not found", extra={"status": 404})
    # Com a flag "progress_check_unlocked" (que só produz efeito com
    # EXAM_GUARD_TOGGLE_ALLOWED ligado no servidor), o Progress Check de
    # qualquer unidade abre, para demonstrações — e, em troca, passar nele não
    # conclui a unidade nem avança o percurso.
    from ...selectors.system.feature_flags import get_feature_flags
    unlocked = get_feature_flags().get("progress_check_unlocked", False)
    under_construction = unit_under_construction(unit=unit, variant=variant)
    if not unlocked and under_construction:
        # O roadmap tapa-o com o blur "em construção"; aqui fecha-se o URL.
        raise ApplicationError(
            "This unit is still under construction", code="unit_under_construction", extra={"status": 409},
        )

    if session_id:
        # Sessão existente: avança para o módulo pedido, sem criar sessão nem
        # voltar a verificar o período de espera.
        session = progress_check_session_get(
            user=user, session_id=session_id, status="in_progress",
        )
        if not session:
            raise ApplicationError(
                "Progress check session not found or already closed",
                extra={"status": 404},
            )
    else:
        # O servidor decide se o Progress Check pode começar (eligibility.py):
        # o roadmap só o oferece nessa altura, mas um pedido feito à mão não o
        # pode fazer fora de ordem.
        progress = UserProgress.objects.filter(user=user, variant=variant).first()
        reason = progress_check_block_reason(
            unit_code=unit.code,
            unit_steps=unit_steps(unit),
            current_unit_code=progress.current_unit_code if progress else None,
            completed_units=progress.completed_units if progress else [],
            completed_steps=progress.completed_steps if progress else [],
        )
        if reason and not unlocked:
            raise ApplicationError(
                "This progress check is not available", code=reason, extra={"status": 409},
            )
        # A razão é calculada sempre, mesmo com a flag ligada, só para saber
        # se esta tentativa **só** existe por causa dela. Com a flag ligada
        # numa unidade que estava mesmo disponível não há razão nenhuma, e a
        # tentativa não é uma demonstração.
        demo = unlocked and bool(reason or under_construction)
        session = _progress_check_session_to_resume(user=user, unit=unit, variant=variant)
        if session is None:
            session = _progress_check_session_create(
                user=user, unit=unit, variant=variant, module=module, demo=demo,
                environment=environment, fullscreen=fullscreen,
            )

    # Módulo novo: regista-o e o momento em que começou (base do tempo que
    # falta). Um pedido repetido para o mesmo módulo mantém o início original.
    if session.current_module != module or session.module_started_at is None:
        session.current_module = module
        session.module_started_at = timezone.now()
        session.save(update_fields=["current_module", "module_started_at"])

    # Exame do módulo: o já ligado à sessão (pedido repetido) ou um novo,
    # aleatório, ligado à sessão.
    exam_field = MODULE_PROGRESS_CHECK_EXAM_FIELD.get(module)
    exam = getattr(session, exam_field, None) if exam_field else None
    if exam is None:
        exclude_numbers, avoid_immediate_repeat = (
            progress_check_exclude_numbers_build(
                user=user, unit=unit, variant=variant, module=module,
            )
            if exam_field else ({}, {})
        )
        exam = ProgressCheckExam.objects.generate(
            unit=unit, module=module, variant=variant,
            exclude_numbers=exclude_numbers,
            avoid_immediate_repeat=avoid_immediate_repeat,
        )
        if exam_field:
            setattr(session, exam_field, exam)
            session.save(update_fields=[exam_field])

    exercises = exam.exercises.order_by("part", "number")

    lesson_context = {
        "module": module,
        "unit_code": unit.code,
        "variant": variant,
        "session_id": session.id,
        "exercises": [
            {
                "exercise_number": ex.part,
                "exercise_type": ex.exercise_type,
                "instructions": ex.instructions,
                "content": _strip_progress_check_exercise_answers(
                    ex.content, ex.exercise_type,
                ),
            }
            for ex in exercises
        ],
    }

    time_remaining = _module_time_remaining(
        started_at=session.module_started_at,
        duration_minutes=progress_check_module_durations(unit.level.code).get(module, 15),
    )

    return {"session": session, "lesson_context": lesson_context, "time_remaining": time_remaining}


def _module_time_remaining(*, started_at, duration_minutes: int) -> int:
    """Segundos que faltam num módulo com `duration_minutes`, iniciado em `started_at` (nunca negativo)."""
    elapsed = (timezone.now() - started_at).total_seconds() if started_at else 0
    return max(0, duration_minutes * 60 - int(elapsed))


def progress_check_abandon(*, user, session_id, reason: str = "unknown") -> None:
    """Regista o abandono da sessão (como exam_abandon)."""
    session = progress_check_session_get(
        user=user, session_id=session_id, status="in_progress",
    )
    if not session:
        raise ApplicationError("Progress check session not found", extra={"status": 404})

    session.status = "abandoned"
    session.abandoned_reason = reason
    session.save(update_fields=["status", "abandoned_reason"])
    # Uma tentativa abandonada a meio do Speaking deixa gravações que já nunca
    # vão ser avaliadas: saem aqui, senão ficavam em disco para sempre.
    progress_check_recordings_purge(user_id=user.id, session_id=session.id)


# Grava as respostas parciais e a posição actual, como exam_save_answers:
# durante o Progress Check e ao fechar a página (POST com keepalive). Os dados
# só são gravados, não servem para retomar a sessão.
def progress_check_save_answers(
    *, user, session_id, answers: dict | None = None,
    current_exercise=None, current_module: str | None = None,
) -> dict:
    """Grava as respostas parciais e a posição actual da sessão."""
    answers = answers or {}
    session = progress_check_session_get(user=user, session_id=session_id, status="in_progress")
    if not session:
        raise ApplicationError("Session not found", extra={"status": 404})

    existing = session.partial_answers or {}
    existing.update(answers)

    update_fields = ["partial_answers"]
    session.partial_answers = existing

    if current_exercise is not None:
        session.current_exercise = current_exercise
        update_fields.append("current_exercise")

    if current_module:
        if session.current_module != current_module:
            session.current_module = current_module
            session.module_started_at = timezone.now()
            update_fields.extend(["current_module", "module_started_at"])

    session.save(update_fields=update_fields)
    return {"saved": True, "total_answers": len(existing)}


# ─── GRAVAÇÃO DE ÁUDIO (Speaking) ────────────────────────────────────────────

# Pasta própria das gravações do Progress Check, separada de "exam_recordings":
# os ids de ExamSession e de ProgressCheckSession são independentes e podiam
# coincidir na mesma pasta. evaluate_pronunciation
# (services/ai/engines/pronunciation.py) recebe a pasta em recordings_root.
#
# O nome vem de services/user/assessment_recordings.py, que é quem apaga estas
# gravações: duas cópias do mesmo literal davam, mais cedo ou mais tarde, uma
# pasta a ser escrita com um nome e limpa com outro.
PROGRESS_CHECK_RECORDINGS_ROOT = _PROGRESS_CHECK_RECORDINGS_ROOT


def progress_check_transcribe_speaking_answer(
    *, user, audio_file, session_id=None, question_key: str = "answer",
) -> str:
    """
    Transcrição de uma resposta falada do Progress Check, como
    exam_transcribe_speaking_answer: MediaRecorder no browser, Whisper no
    servidor, texto devolvido e áudio guardado para a avaliação da pronúncia e
    apagado assim que ela está feita.
    Usa a ProgressCheckSession e a pasta PROGRESS_CHECK_RECORDINGS_ROOT; o
    frontend chama-a pelo endpoint próprio
    /api/progress-check/speaking/transcribe/.
    """
    if not audio_file:
        raise ApplicationError("No audio file provided", extra={"status": 400})

    suffix = Path(audio_file.name).suffix or ".webm"
    tmp_path = None
    try:
        with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
            for chunk in audio_file.chunks():
                tmp.write(chunk)
            tmp_path = tmp.name

        from ..ai.engines.speech_to_text import transcribe_audio_file
        transcript = transcribe_audio_file(tmp_path, language="en")
    except Exception as exc:
        raise ApplicationError(f"Transcription failed: {exc}", extra={"status": 500}) from exc
    finally:
        if tmp_path:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass

    # Áudio guardado encriptado (core/audio_encryption.py), decifrado quando a
    # pronúncia é avaliada (services/ai/engines/pronunciation.py) e apagado
    # logo a seguir (services/user/assessment_recordings.py): existe para dar
    # uma nota, não para ficar.
    if session_id:
        session = progress_check_session_get(user=user, session_id=session_id)
        if session:
            audio_file.seek(0)
            from ...core.audio_encryption import encrypt_audio
            encrypted = encrypt_audio(audio_file.read())
            safe_key = "".join(c for c in str(question_key) if c.isalnum() or c in "-_") or "answer"
            default_storage.save(
                f"{PROGRESS_CHECK_RECORDINGS_ROOT}/{user.id}/{session_id}/{safe_key}{suffix}",
                ContentFile(encrypted),
            )

    return transcript


# ─── PONTUAÇÃO POR MÓDULO ───────────────────────────────────────────────────

def _score_objective_exercises(exercises, answers: dict) -> tuple[float, float, list[dict]]:
    """
    Pontua os exercícios de resposta exacta (load_progress_check_exercises.py):
    multiple_choice_long, checklist_and_word_choice, paragraph_matching,
    multiple_choice_reading, grammar_multiple_choice, letter_completion,
    sentence_mechanics, key_word_transformation e sentence_completion. A
    escrita livre, as frases reescritas (sentence_rewrite) e o Speaking são
    avaliados pelo LLM em progress_check_score_module.
    """
    correct = 0.0
    total = 0.0
    results: list[dict] = []

    for ex in exercises:
        cnt = ex.content or {}
        exercise_prefix = str(ex.part)

        if ex.exercise_type in (
            "multiple_choice_long", "multiple_choice_reading", "grammar_multiple_choice",
        ):
            for q in cnt.get("questions", []):
                q_num = f"{exercise_prefix}-{q['number']}"
                ca = str(q.get("answer", ""))
                ua = str(answers.get(q_num, ""))
                ok = bool(ua) and ua.upper() == ca.upper()
                total += 1
                if ok:
                    correct += 1
                results.append({"question": q_num, "user_answer": ua, "is_correct": ok})

        elif ex.exercise_type == "multiple_choice_short_extracts":
            # Conteúdo em "items" (cada um com number e answer), com a mesma
            # comparação A/B/C (C1).
            for item in cnt.get("items", []):
                q_num = f"{exercise_prefix}-{item['number']}"
                ca = str(item.get("answer", ""))
                ua = str(answers.get(q_num, ""))
                ok = bool(ua) and ua.upper() == ca.upper()
                total += 1
                if ok:
                    correct += 1
                results.append({"question": q_num, "user_answer": ua, "is_correct": ok})

        elif ex.exercise_type == "sentence_completion":
            # sentence_completion (C2, Listening Part 2): variantes aceites
            # escritas à mão no ficheiro de conteúdo (bloco ACCEPTED), em
            # _parse_progress_check_sentence_completion.
            for s in cnt.get("sentences", []):
                q_num = f"{exercise_prefix}-{s['number']}"
                accepted = s.get("accepted") or []
                ua = str(answers.get(q_num, "")).strip().lower()
                ok = bool(ua) and any(ua == a.lower().strip() for a in accepted if a)
                total += 1
                if ok:
                    correct += 1
                results.append({"question": q_num, "user_answer": answers.get(q_num, ""), "is_correct": ok})

        elif ex.exercise_type == "letter_completion":
            for q in cnt.get("questions", []):
                q_num = f"{exercise_prefix}-{q['number']}"
                ca = str(q.get("answer", "")).strip().lower()
                ua = str(answers.get(q_num, "")).strip().lower()
                ok = bool(ua) and ua == ca
                total += 1
                if ok:
                    correct += 1
                results.append({"question": q_num, "user_answer": ua, "is_correct": ok})

        elif ex.exercise_type == "sentence_mechanics":
            for q in cnt.get("questions", []):
                q_num = f"{exercise_prefix}-{q['number']}"
                # "accepted" junta a resposta de referência e as alternativas do
                # ficheiro; conteúdo importado sem essa chave usa só "answer".
                accepted = [
                    str(a).strip() for a in (q.get("accepted") or [q.get("answer", "")]) if str(a).strip()
                ]
                ua = str(answers.get(q_num, "")).strip()
                # Comparação exacta, com maiúsculas e pontuação: é isso que o
                # exercício testa.
                ok = bool(ua) and ua in accepted
                total += 1
                if ok:
                    correct += 1
                results.append({"question": q_num, "user_answer": ua, "is_correct": ok})

        elif ex.exercise_type == "paragraph_matching":
            for label in cnt.get("labels", []):
                q_num = f"{exercise_prefix}-{label['letter']}"
                ca = str(label.get("answer", ""))
                ua = str(answers.get(q_num, ""))
                ok = bool(ua) and ua == ca
                total += 1
                if ok:
                    correct += 1
                results.append({"question": q_num, "user_answer": ua, "is_correct": ok})

        elif ex.exercise_type == "checklist_and_word_choice":
            # Part A: lista de verificação; a resposta é um conjunto de letras
            # (tudo ou nada, como o multiple_select do exame).
            part_a_key = f"{exercise_prefix}-A"
            ca_set = {str(a).upper().strip() for a in (cnt.get("part_a_answers") or [])}
            ua_raw = str(answers.get(part_a_key, ""))
            ua_set = {x.upper().strip() for x in ua_raw.split(",") if x.strip()}
            ok = bool(ua_set) and ua_set == ca_set
            total += 1
            if ok:
                correct += 1
            results.append({"question": part_a_key, "user_answer": ua_raw, "is_correct": ok})

            # Part B: uma pergunta de cada vez; a resposta é uma letra.
            for q in cnt.get("part_b_questions", []):
                q_num = f"{exercise_prefix}-{q['number']}"
                ca = str(q.get("answer", ""))
                ua = str(answers.get(q_num, ""))
                ok = bool(ua) and ua.upper() == ca.upper()
                total += 1
                if ok:
                    correct += 1
                results.append({"question": q_num, "user_answer": ua, "is_correct": ok})

        elif ex.exercise_type == "key_word_transformation":
            # Como no exame (services/exam/exam.py), compara com ACCEPTED,
            # PART_1_ACCEPTED e PART_2_ACCEPTED
            # (_parse_key_word_transformation). Cada pergunta vale 2 pontos:
            # - resposta indivisível (só "accepted"): 2 pontos se alguma frase
            #   aceite aparecer na resposta, 0 caso contrário;
            # - resposta em 2 partes: 1 ponto pela parte 1 e mais 1 pela parte
            #   2, só se esta aparecer depois da parte 1.
            for q in cnt.get("questions", []):
                q_num = f"{exercise_prefix}-{q['number']}"
                ua_raw = str(answers.get(q_num, ""))
                ua_norm = re.sub(r"\s+", " ", ua_raw.strip().lower())

                single_accepted = q.get("accepted") or []
                part1_accepted = q.get("part_1_accepted") or []
                part2_accepted = q.get("part_2_accepted") or []

                points = 0
                if single_accepted:
                    matched = bool(ua_norm) and any(
                        str(a).lower().strip() in ua_norm for a in single_accepted if a
                    )
                    points = 2 if matched else 0
                elif ua_norm:
                    part1_pos = None
                    for a in part1_accepted:
                        a_norm = str(a).lower().strip()
                        if not a_norm:
                            continue
                        idx = ua_norm.find(a_norm)
                        if idx != -1 and (part1_pos is None or idx < part1_pos):
                            part1_pos = idx
                    if part1_pos is not None:
                        points += 1

                    # A parte 2 só conta com a parte 1 encontrada e depois
                    # dela.
                    if part1_pos is not None:
                        for a in part2_accepted:
                            a_norm = str(a).lower().strip()
                            if not a_norm:
                                continue
                            idx = ua_norm.find(a_norm)
                            if idx != -1 and idx > part1_pos:
                                points += 1
                                break

                # [36] Como no exame: fora do intervalo de palavras anunciado
                # vale zero (core/word_limit.py).
                if points and breaks_word_limit(ex.instructions, ua_norm):
                    points = 0

                total += 2
                correct += points
                results.append({
                    "question": q_num,
                    "user_answer": ua_raw,
                    "is_correct": points == 2,
                    "points": points,
                })

    return correct, total, results


def _build_progress_check_answer_context(exercises, results: list[dict]) -> list[dict]:
    """
    Contexto de leitura de cada item já pontuado (enunciado e resposta certa),
    para o feedback por padrão temático, como _build_module_answer_context do
    exame. Nunca vai numa resposta HTTP. É uma função própria porque alguns
    tipos têm campos diferentes (letter_completion e paragraph_matching só
    existem no Progress Check).
    """
    by_q_num = {r["question"]: r for r in results}
    context_by_q_num: dict[str, dict] = {}

    def _record(q_num, stem, correct_answer):
        """
        Guarda o contexto de uma pergunta, se ela estiver nos resultados e
        ainda não tiver sido registada.
        """
        if q_num not in by_q_num or q_num in context_by_q_num:
            return
        context_by_q_num[q_num] = {
            "exercise_type": etype,
            "stem": stem or "",
            "correct_answer": str(correct_answer or ""),
            "user_answer": by_q_num[q_num].get("user_answer", ""),
            "is_correct": by_q_num[q_num].get("is_correct", False),
            "passage": "",
        }

    for ex in exercises:
        cnt = ex.content or {}
        exercise_prefix = str(ex.part)
        etype = ex.exercise_type

        if etype in ("multiple_choice_long", "multiple_choice_reading", "grammar_multiple_choice"):
            for q in cnt.get("questions", []):
                _record(f"{exercise_prefix}-{q.get('number')}", q.get("stem"), q.get("answer"))
        elif etype == "multiple_choice_short_extracts":
            for item in cnt.get("items", []):
                stem = f"{item.get('context', '')} {item.get('stem', '')}".strip()
                _record(f"{exercise_prefix}-{item.get('number')}", stem, item.get("answer"))
        elif etype == "sentence_completion":
            for s in cnt.get("sentences", []):
                stem = s.get("sentence") or s.get("text") or s.get("stem")
                answer = next(iter(s.get("accepted") or []), "")
                _record(f"{exercise_prefix}-{s.get('number')}", stem, answer)
        elif etype == "letter_completion":
            for q in cnt.get("questions", []):
                _record(f"{exercise_prefix}-{q.get('number')}", q.get("stem"), q.get("answer"))
        elif etype == "paragraph_matching":
            for label in cnt.get("labels", []):
                stem = label.get("text") or label.get("stem") or f"Paragraph {label.get('letter')}"
                _record(f"{exercise_prefix}-{label.get('letter')}", stem, label.get("answer"))
        elif etype == "checklist_and_word_choice":
            for q in cnt.get("part_b_questions", []):
                _record(f"{exercise_prefix}-{q.get('number')}", q.get("stem"), q.get("answer"))
        elif etype == "key_word_transformation":
            for q in cnt.get("questions", []):
                stem = f"{q.get('sentence1', '')} -> ({q.get('keyword', '')}) -> {q.get('sentence2', '')}"
                answer = ", ".join(q.get("accepted") or q.get("part_1_accepted") or [])
                _record(f"{exercise_prefix}-{q.get('number')}", stem, answer)

    return [context_by_q_num[r["question"]] for r in results if r["question"] in context_by_q_num]


def _build_speaking_transcript(exercises, answers: dict) -> str:
    """
    Junta as respostas faladas das partes A e B numa transcrição rotulada, para
    evaluate_speaking_holistic (services/ai/engines/speaking_scoring.py).

    O Progress Check tem sempre 2 partes, com rótulos fixos por tipo:
    "Interview"/"Picture Discussion" (interview_and_picture_discussion),
    "Discussion"/"Advice" (discussion_and_advice) e as partes do
    photo_discussion_task. SPEAKING_PARTS_BY_LEVEL é só do exame. As duas
    partes estão dentro de um único exercício, com chaves "{part}-A-{n}" e
    "{part}-B-{n}", por isso não se usa a transcrição do exame, organizada por
    exercícios.
    """
    blocks: list[str] = []
    for ex in exercises:
        if ex.exercise_type == "interview_and_picture_discussion":
            part_a_label, part_b_label = "Interview", "Picture Discussion"
        elif ex.exercise_type == "discussion_and_advice":
            part_a_label, part_b_label = "Discussion", "Advice"
        elif ex.exercise_type == "photo_discussion_task":
            # photo_discussion_task (C2): Part A especula sobre 2 fotografias;
            # Part B avalia as 4 e sugere alternativas
            # (_parse_photo_discussion_task).
            part_a_label, part_b_label = "Speculating", "Evaluating & Suggesting Alternatives"
        else:
            continue
        prefix = str(ex.part)

        part_a_lines = [
            v for k, v in sorted(answers.items())
            if k.startswith(f"{prefix}-A-") and (v or "").strip()
        ]
        if part_a_lines:
            blocks.append(f"PART 1 — {part_a_label}:\n" + "\n".join(part_a_lines))

        part_b_lines = [
            v for k, v in sorted(answers.items())
            if k.startswith(f"{prefix}-B-") and (v or "").strip()
        ]
        if part_b_lines:
            blocks.append(f"PART 2 — {part_b_label}:\n" + "\n".join(part_b_lines))

    return "\n\n".join(blocks)


def _assessment_technical_failure(session, exc: ScoringUnavailable) -> ApplicationError:
    """
    Marca a tentativa como falha técnica e devolve o erro a levantar.

    É o único estado que o `progress_check_recent_session_get`
    (selectors/progress_check/progress_check.py) exclui do período de espera,
    por isso a tentativa fica registada e a unidade pode ser tentada já. A
    sessão não fecha com nota: um componente que não foi corrigido não é um
    componente a zero.

    Gémeo do de services/exam/exam.py. Os dois serviços das avaliações não
    partilham código, e a política é a mesma nos dois; mudar um é mudar o
    outro.
    """
    logger.error(
        "[Progress check] Scoring unavailable on session %s (%s): marked as "
        "technical failure.", session.id, exc,
    )
    session.status = "technical_failure"
    session.save(update_fields=["status"])
    return ApplicationError(
        "Automatic marking is unavailable right now, so this attempt has no "
        "result. It was recorded as a technical failure, does not count "
        "towards the waiting period, and you can start the progress check "
        "again.",
        extra={"status": 503},
        code="scoring_unavailable",
    )


def progress_check_score_module(
    *, user, session_id, module: str, answers: dict | None = None,
) -> dict:
    """
    Avalia as respostas de um módulo do Progress Check e grava a nota e o
    feedback na sessão:
    - listening e reading_use_of_english: exercícios de resposta exacta, com
      feedback por padrão temático;
    - writing: sentence_mechanics (resposta exacta), frases reescritas
      (sentence_rewrite, um ponto por frase decidido pelo LLM) e escrita livre
      avaliada pelo LLM, juntos numa só percentagem;
    - speaking: avaliação holística e de pronúncia pelo LLM.
    """
    session = progress_check_session_get(user=user, session_id=session_id)
    if not session:
        raise ApplicationError("Progress check session not found", extra={"status": 404})

    exam_field = MODULE_PROGRESS_CHECK_EXAM_FIELD.get(module)
    if not exam_field:
        raise ApplicationError(f"Unknown module: {module}", extra={"status": 400})

    linked_exam = getattr(session, exam_field, None)
    if not linked_exam:
        raise ApplicationError(
            f"No {module} exam linked to this session — call progress_check_start first",
            extra={"status": 400},
        )

    answers = answers or {}
    exercises = list(linked_exam.exercises.order_by("part", "number"))

    # Nível da unidade, usado nas rubricas e nas notas máximas de Writing e de
    # Speaking (select_related evita uma query por pedido).
    level = session.unit.level.code if session.unit and session.unit.level else "A1"

    correct, total, results = _score_objective_exercises(exercises, answers)
    feedback: dict[str, Any] = {"objective": results}

    # Além de "objective" (certo ou errado por pergunta), os módulos de
    # resposta exacta recebem "pattern_feedback", um texto qualitativo por
    # padrão temático. Writing e Speaking têm feedback por critério
    # (evaluate_guided_email, evaluate_speaking_holistic).
    if module in ("listening", "reading_use_of_english"):
        item_contexts = _build_progress_check_answer_context(exercises, results)
        feedback["pattern_feedback"] = evaluate_module_pattern_feedback(
            level=level, module=module, item_contexts=item_contexts,
        )

    try:
        if module == "writing":
            from ..ai.engines.sentence_rewrite_scoring import evaluate_sentence_rewrites
            from ..ai.engines.writing_scoring import evaluate_guided_email, max_writing_score
            from ..ai.engines.writing_scoring import total_score as writing_total_score

            exercise_max = max_writing_score(level)
            for ex in exercises:
                if ex.exercise_type == "sentence_rewrite":
                    questions = (ex.content or {}).get("questions", [])
                    verdicts = evaluate_sentence_rewrites(
                        level=level,
                        instructions=ex.instructions,
                        items=[
                            {
                                "number": q["number"],
                                "original": q.get("original", ""),
                                "model_answer": q.get("answer", ""),
                                "student_answer": str(answers.get(f"{ex.part}-{q['number']}", "")).strip(),
                            }
                            for q in questions
                        ],
                    )
                    # Cada frase vale um ponto, como nos exercícios de resposta
                    # exacta, e o resultado entra em feedback["objective"].
                    for q in questions:
                        q_num = f"{ex.part}-{q['number']}"
                        ok = verdicts.get(int(q["number"]), False)
                        results.append({
                            "question": q_num,
                            "user_answer": str(answers.get(q_num, "")).strip(),
                            "is_correct": ok,
                        })
                        correct += 1 if ok else 0
                        total += 1
                    continue
                # guided_personal_writing (com notas, A1 e A2), personal_writing
                # (sem notas, C1 e C2) e message_reply (resposta a uma mensagem
                # recebida, B1; `source` preenchido) têm o mesmo conteúdo
                # (task/context/notes/source/word_count) e a mesma avaliação.
                if ex.exercise_type not in ("guided_personal_writing", "personal_writing", "message_reply"):
                    continue
                cnt = ex.content or {}
                exercise_prefix = str(ex.part)
                candidate_answer = answers.get(f"{exercise_prefix}-answer", "")
                # O limite de palavras do conteúdo (word_count) vai para o
                # avaliador.
                evaluation = evaluate_guided_email(
                    level=level,
                    candidate_answer=candidate_answer,
                    task=cnt.get("task", ""),
                    context=cnt.get("context", ""),
                    notes=cnt.get("notes"),
                    source=cnt.get("source"),
                    word_count=cnt.get("word_count", ""),
                )
                writing_score = writing_total_score(evaluation, level)
                # Feedback por número de exercício (exercise_prefix), com o
                # exercise_type dentro: um módulo pode ter dois exercícios do mesmo
                # tipo (C2, personal_writing nos exercícios 1 e 2).
                feedback[exercise_prefix] = {
                    "exercise_type": ex.exercise_type,
                    "criteria": evaluation,
                    "score": writing_score,
                }
                # A nota da escrita entra na mesma soma correct/total dos
                # exercícios de resposta exacta, proporcionalmente, para o módulo
                # writing ter uma só percentagem.
                correct += (writing_score / exercise_max) if exercise_max else 0
                total += 1

        elif module == "speaking":
            from ..ai.engines.speaking_scoring import (
                evaluate_speaking_holistic, max_speaking_score,
            )
            from ..ai.engines.speaking_scoring import total_score as speaking_text_total_score
            from ..ai.engines.pronunciation import evaluate_pronunciation

            full_transcript = _build_speaking_transcript(exercises, answers)
            text_evaluation = evaluate_speaking_holistic(level=level, full_transcript=full_transcript)
            try:
                pronunciation_evaluation = evaluate_pronunciation(
                    user_id=user.id, session_id=session.id, level=level,
                    recordings_root=PROGRESS_CHECK_RECORDINGS_ROOT,
                )
            finally:
                # O áudio serviu a única coisa que tinha para servir e sai do disco
                # já, mesmo que a análise acima tenha rebentado. No `finally` e não
                # a seguir, para uma falha não deixar os ficheiros para trás.
                progress_check_recordings_purge(user_id=user.id, session_id=session.id)
            speaking_earned = (
                speaking_text_total_score(text_evaluation, level)
                + pronunciation_evaluation.get("score", 0)
            )
            speaking_max = max_speaking_score(level)
            # A mesma forma que o Writing grava — os critérios sob "criteria" —,
            # para o painel do perfil ler os dois módulos da mesma maneira. A
            # chave de topo nomeia o exercício avaliado, que no Progress Check é
            # um só.
            feedback["interview_and_picture_discussion"] = {
                "exercise_type": "interview_and_picture_discussion",
                "criteria": {
                    **text_evaluation,
                    "pronunciation": pronunciation_evaluation,
                },
                "score": speaking_earned,
            }
            correct += (speaking_earned / speaking_max) if speaking_max else 0
            total += 1
    except ScoringUnavailable as exc:
        raise _assessment_technical_failure(session, exc) from exc

    # Sem nada para corrigir, o módulo fica a None e não a 0: um módulo que a
    # avaliação não corre não é um módulo em que o aluno errou tudo, e
    # progress_check_complete reparte os pesos pelos que correram.
    score = round((correct / total * 100), 1) if total > 0 else None

    score_field = f"{module}_score" if module != "reading_use_of_english" else "reading_use_of_english_score"
    feedback_field = f"{module}_feedback" if module != "reading_use_of_english" else "reading_use_of_english_feedback"
    setattr(session, score_field, score)
    setattr(session, feedback_field, feedback)
    session.save(update_fields=[score_field, feedback_field])

    return {"session_id": session.id, "module": module, "score": score, "feedback": feedback}


# ─── CONCLUSÃO ───────────────────────────────────────────────────────────────

def _tem_feedback_desenhavel(gravado: dict | None) -> bool:
    """
    True se o que está gravado no campo de feedback de um módulo tem alguma
    coisa que o painel do perfil desenhe.

    O painel (components/dashboard/FeedbackPanel.tsx) deixa de fora a chave
    "objective", que é o certo-ou-errado por pergunta. E essa chave está
    **sempre** lá: o `progress_check_score_module` começa o dicionário em
    `{"objective": results}` para todos os módulos, pelo que um campo
    preenchido não prova que haja critérios para mostrar. Sem esta distinção,
    o cartão de resultado prometia feedback que o perfil mostrava como
    indisponível.

    No exame de nível não há "objective" — os campos de feedback levam só o
    que o painel desenha —, e é por isso que lá a conta é o campo inteiro
    (services/exam/exam.py:exam_complete).
    """
    return any(chave != "objective" for chave in (gravado or {}))


def progress_check_weighted_score(
    module_scores: dict[str, float | None], module_weights: dict[str, float],
) -> float:
    """
    A nota global: média dos módulos com nota, ponderada pelos pesos do nível.

    Um módulo a None não entra, e os pesos são repartidos pelos que entram —
    um módulo sem nada para corrigir contaria como zero e puxaria a nota
    global para baixo sem o aluno ter respondido a nada. Com todos os módulos
    pontuados, os pesos somam 1 e o resultado é a média ponderada de sempre.

    Sem nenhum módulo com nota, devolve 0.0: não há por onde fazer média.
    """
    counted = {module: score for module, score in module_scores.items() if score is not None}
    total_weight = sum(module_weights[module] for module in counted)
    if not counted or total_weight <= 0:
        return 0.0
    return sum(counted[module] * module_weights[module] for module in counted) / total_weight


def progress_check_complete(*, user, session_id) -> dict:
    """
    Conclui o Progress Check: média ponderada dos 4 módulos com os pesos do
    nível (progress_check_module_weights), comparada com
    PROGRESS_CHECK_PASS_THRESHOLD. "passed" é um booleano; ao contrário de
    exam_complete, não há nível certificado, escala Cambridge nem descida de
    nível.

    Recusa concluir sem os 4 módulos pontuados.
    """
    session = progress_check_session_get(user=user, session_id=session_id)
    if not session:
        raise ApplicationError("Progress check session not found", extra={"status": 404})

    # Pesos dos módulos do nível da unidade (progress_check_module_weights).
    level = session.unit.level.code if session.unit and session.unit.level else "A1"
    module_weights = progress_check_module_weights(level)

    module_scores = {
        "listening": session.listening_score,
        "reading_use_of_english": session.reading_use_of_english_score,
        "writing": session.writing_score,
        "speaking": session.speaking_score,
    }
    # Um módulo fica a None enquanto não for pontuado e também quando não tem
    # nada para corrigir. A diferença entre os dois está no exame ligado à
    # sessão por progress_check_start: existindo e sem exercícios, não havia o
    # que pontuar e o módulo não falta.
    def nothing_to_score(module: str) -> bool:
        """True quando o exame ligado a este módulo existe e não tem exercícios."""
        linked = getattr(session, MODULE_PROGRESS_CHECK_EXAM_FIELD[module], None)
        return linked is not None and not linked.exercises.exists()

    missing = [m for m, s in module_scores.items() if s is None and not nothing_to_score(m)]
    if missing:
        raise ApplicationError(
            f"Cannot complete progress check before all modules are scored "
            f"(missing: {', '.join(missing)})",
            extra={"status": 400},
        )

    weighted_score = progress_check_weighted_score(module_scores, module_weights)
    passed = weighted_score >= PROGRESS_CHECK_PASS_THRESHOLD

    session.score = round(weighted_score, 1)
    session.passed = passed
    session.status = "completed"
    session.completed_at = timezone.now()
    session.save(update_fields=["score", "passed", "status", "completed_at"])

    # Rede de segurança, idempotente: em condições normais as gravações já
    # saíram quando o Speaking foi avaliado.
    progress_check_recordings_purge(user_id=user.id, session_id=session.id)

    # Aprovado: marca o Progress Check como concluído
    # (completed_step="progress_check") e conclui a unidade (completed_unit), o
    # que avança para a unidade seguinte do nível (services/user/user_progress.py:
    # _advance_unit). Sendo a última unidade, o aluno fica no exame do nível: o
    # Progress Check nunca muda de nível, isso é do exame. Reprovado: o roadmap
    # não muda, e o período de espera aplicado em progress_check_start impede
    # nova tentativa durante PROGRESS_CHECK_COOLDOWN_DAYS.
    # Numa demonstração a tentativa fica registada mas o percurso não se mexe:
    # gravar o progresso de um Progress Check aberto fora de ordem avançaria a
    # unidade e saltaria outra.
    #
    # Quem decide é `session.demo`, o campo posto quando a sessão foi aberta, e
    # não o estado actual da flag. Assim, desligar a flag a meio de uma
    # demonstração não faz o percurso mexer-se no fim dela, e uma sessão aberta
    # com a flag ligada numa unidade que estava mesmo disponível conta como
    # tentativa normal e avança o percurso.
    demonstration = session.demo
    if passed and not demonstration:
        progress_update(
            user=user,
            variant=session.variant,
            completed_step="progress_check",
            completed_unit=session.unit.code,
        )

    return {
        "session_id": session.id,
        "score": session.score,
        "passed": passed,
        "module_scores": module_scores,
        "threshold": PROGRESS_CHECK_PASS_THRESHOLD,
        # O resultado não traz o feedback (esse aparece só no perfil, via
        # progress_check_history_get); feedback_available só diz se existe —
        # e "existe" é o que o painel do perfil desenha, não o que está
        # gravado (ver _tem_feedback_desenhavel).
        "feedback_available": any([
            (session.listening_feedback or {}).get("pattern_feedback"),
            (session.reading_use_of_english_feedback or {}).get("pattern_feedback"),
            _tem_feedback_desenhavel(session.writing_feedback),
            _tem_feedback_desenhavel(session.speaking_feedback),
        ]),
    }
