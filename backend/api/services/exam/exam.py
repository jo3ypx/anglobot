"""
api/services/exam/exam.py

Operações de escrita sobre ExamSession: ciclo de vida do exame de nível
(início, pontuação de cada módulo, abandono, conclusão), transcrição das
respostas do Speaking e respostas dinâmicas do bot no Speaking.

Os imports do Whisper e do LLM são feitos dentro das funções que os usam: um
pacote opcional em falta (ex.: openai-whisper) só afecta o endpoint que precisa
dele.

A percentagem do exame é uma média **ponderada** dos componentes da Cambridge
(Reading, Use of English, Writing, Listening, Speaking;
ExamSession.component_scores), cada um numa escala 0-100 calculada em
exam_score_module e exam_submit_speaking. Os pesos mudam com o nível e estão
em ExamSession.percentage(): no A1 e no A2, Reading e Writing contam como um
só componente a 50%, Listening 25% e Speaking 25%; no B1, quatro componentes a
25% cada; do B2 para cima, cinco a 20% cada.

Erros com código próprio: "exam_cooldown" (período de espera, estado 429, com
extra.next_available).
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
from ...models import (
    CurriculumLevel,
    CurriculumUnit,
    ExamSession,
    UserProgress,
)
from ...models.exam.level_exam import Exam, ExamExercise
from ...models.exam.session import determine_certified_level, to_cambridge_scale
from ...selectors.curriculum.curriculum import level_units_all_completed
from ..moderation.strikes import assert_chat_not_blocked
from ...selectors.exam.exam import (
    MODULE_DURATIONS,
    MODULE_EXAM_FIELD,
    exam_exclude_numbers_build,
    exam_levels_available,
    exam_recent_session_get,
    exam_session_get,
)
from ..ai.engines.writing_scoring import (
    evaluate_writing_essay,
    evaluate_essay_notes_opinions,
    evaluate_essay_notes,
    evaluate_email_with_notes,
    evaluate_writing_task_choice,
    evaluate_guided_email,
    evaluate_picture_story,
    max_writing_score,
    _writing_criteria,
    total_score as writing_total_score,
)
from ..ai.engines.pattern_feedback import evaluate_module_pattern_feedback
from ..user.assessment_recordings import exam_recordings_purge

logger = logging.getLogger("anglobot.exam")


# ─── LEVEL EXAM — START ───────────────────────────────────────────────────────

# Janela em que um novo início reaproveita a sessão acabada de criar, em vez de
# aplicar o período de espera (ver _exam_session_to_resume).
START_RETRY_WINDOW = timedelta(minutes=2)

# Campos de nota de ExamSession; com algum preenchido, a sessão já tem trabalho
# do candidato e não é reaproveitada.
_EXAM_SCORE_FIELDS = (
    "reading_score", "use_of_english_score", "writing_score", "listening_score", "speaking_score",
)

# Chaves que guardam respostas certas em qualquer ExamExercise.content.
# Removidas a qualquer profundidade antes de o conteúdo ser enviado ao
# frontend, para que um exercise_type novo nunca exponha o gabarito por
# omissão.
EXAM_ANSWER_KEYS = frozenset({"answer", "accepted", "part_1_accepted", "part_2_accepted"})


def _remove_keys_recursively(value, keys: frozenset[str]):
    """
    Remove, em dicionários a qualquer profundidade (incluindo dentro de
    listas), todas as chaves de `keys`. Altera `value` no próprio sítio e
    devolve-o.
    """
    if isinstance(value, dict):
        for key in keys & value.keys():
            del value[key]
        for child in value.values():
            _remove_keys_recursively(child, keys)
    elif isinstance(value, list):
        for child in value:
            _remove_keys_recursively(child, keys)
    return value


def _strip_exercise_answers(content: dict, exercise_type: str) -> dict:
    """
    Cópia de ExamExercise.content sem as respostas certas, para enviar ao
    frontend em exam_start.

    O conteúdo gravado pelo load_exam_exercises inclui o gabarito junto de
    cada pergunta. Esta função remove todas as chaves de EXAM_ANSWER_KEYS
    em qualquer nível do conteúdo, para todos os exercise_type, mantendo
    perguntas, opções, imagens e áudio. A pontuação lê sempre o conteúdo
    directamente da BD e nunca passa por aqui.

    Args:
        content:       ExamExercise.content.
        exercise_type: tipo do exercício (não altera o resultado; mantido
                       na assinatura por ser o contrato usado pelo chamador).

    Returns:
        Cópia profunda sem chaves de resposta. `content` nunca é alterado.
    """
    return _remove_keys_recursively(deepcopy(content or {}), EXAM_ANSWER_KEYS)


def _exam_session_to_resume(*, user, level: str, variant: str) -> ExamSession | None:
    """
    Sessão que um novo início (sem session_id) deve reaproveitar: em curso,
    criada há menos de START_RETRY_WINDOW para o mesmo nível e variante, sem
    respostas gravadas nem notas.

    É o caso de um início que teve sucesso mas cuja resposta não chegou ao
    frontend (timeout, rede): a repetição do pedido recebe a mesma sessão e o
    mesmo exame, em vez do período de espera. Não dá vantagem ao candidato: os
    exercícios são os mesmos e o tempo do módulo conta desde o início original.
    """
    session = (
        ExamSession.objects.filter(
            user=user, level=level, variant=variant, status="in_progress",
            created_at__gte=timezone.now() - START_RETRY_WINDOW,
        )
        .order_by("-created_at")
        .first()
    )
    if not session or session.partial_answers:
        return None
    if any(getattr(session, field) is not None for field in _EXAM_SCORE_FIELDS):
        return None
    return session


def _module_time_remaining(*, started_at, duration_minutes: int) -> int:
    """Segundos que faltam num módulo com `duration_minutes`, iniciado em `started_at` (nunca negativo)."""
    elapsed = (timezone.now() - started_at).total_seconds() if started_at else 0
    return max(0, duration_minutes * 60 - int(elapsed))


def _exam_session_still_running(*, user, level: str, variant: str) -> ExamSession | None:
    """
    Sessão em curso deste nível e variante cujo módulo ainda não esgotou o
    tempo, ou seja, que está plausivelmente aberta noutro sítio.

    Serve para distinguir dois casos que hoje dão a mesma resposta: o candidato
    que já fez o exame esta semana, e o candidato que o tem aberto noutro
    separador, noutro browser ou noutro dispositivo. O segundo não gastou
    tentativa nenhuma, e dizer-lhe que espere uma semana é falso.

    Uma sessão presa — o separador fechou, o browser estaladelou, a rede caiu —
    tem o tempo do módulo esgotado e **não** entra aqui, por isso continua a
    contar para o período de espera, como o exam_recent_session_get exige.
    """
    session = (
        ExamSession.objects.filter(
            user=user, level=level, variant=variant, status="in_progress",
        )
        .order_by("-created_at")
        .first()
    )
    if not session or not session.module_started_at:
        return None

    duracao = MODULE_DURATIONS.get(session.current_module, {}).get(level, 40)
    if _module_time_remaining(
        started_at=session.module_started_at, duration_minutes=duracao,
    ) <= 0:
        return None
    return session


def _exam_session_create(*, user, variant: str, level: str, module: str, curriculum_level,
                         environment: str = "", fullscreen: bool | None = None,
                         demonstration: bool = False) -> ExamSession:
    """
    Cria a sessão de uma tentativa nova, depois de verificar duas coisas: que
    não há já um exame a decorrer deste nível e variante, e o período de espera
    de uma tentativa por semana (dispensado pela feature flag
    "exam_cooldown_bypassed", selectors/system/feature_flags.py, para
    demonstrações).

    A verificação da sessão a decorrer vem primeiro e **não abandona nada**:
    um exame aberto noutro separador ou noutro dispositivo é devolvido como
    "exam_in_progress", e continua onde estava. As sessões em curso que ficam
    abandonadas mais abaixo são só as que já esgotaram o tempo do módulo.

    `demonstration` marca a sessão: é a tentativa que só existe por a flag
    "level_exam_unlocked" ter dispensado a regra das unidades concluídas.
    """
    from ...selectors.system.feature_flags import get_feature_flags
    cooldown_bypassed = get_feature_flags().get("exam_cooldown_bypassed", False)

    a_decorrer = _exam_session_still_running(user=user, level=level, variant=variant)
    if a_decorrer:
        raise ApplicationError(
            "You already have this exam open. Finish it where you started it, "
            "or leave it and try again when the module time runs out.",
            extra={"status": 409},
            code="exam_in_progress",
        )

    recent = exam_recent_session_get(user=user, level=level) if not cooldown_bypassed else None
    if recent:
        next_available = recent.created_at + timedelta(days=7)
        raise ApplicationError(
            f"You can attempt this exam again after {next_available.strftime('%d %b %Y at %H:%M')}.",
            extra={"status": 429, "next_available": next_available.isoformat()},
            code="exam_cooldown",
        )

    # Sessões presas em "in_progress" (aba fechada, crash do browser) passam a
    # abandonadas, e as gravações que tenham deixado saem com elas: ninguém as
    # vai avaliar e não há caminho que lhes volte a tocar.
    stale = list(
        ExamSession.objects
        .filter(user=user, variant=variant, level=level, status="in_progress")
        .values_list("id", flat=True)
    )
    if stale:
        ExamSession.objects.filter(id__in=stale).update(status="abandoned")
        for stale_id in stale:
            exam_recordings_purge(user_id=user.id, session_id=stale_id)

    return ExamSession.objects.create(
        user=user, variant=variant, level=level,
        curriculum_level=curriculum_level, status="in_progress",
        current_module=module,
        module_started_at=timezone.now(),
        client_environment=environment or "",
        client_fullscreen=fullscreen,
        demo=demonstration,
    )


@transaction.atomic
def exam_start(
    *, user, variant: str = "UK", level: str = "A1", module: str = "listening",
    session_id=None, environment: str = "", fullscreen: bool | None = None,
) -> dict[str, Any]:
    """
    Inicia o exame (sem session_id) ou continua a sessão existente, e devolve
    os exercícios do módulo.

    Para cada módulo gera um Exam aleatório (ExamManager.generate: um exercício
    por part, excluindo os números já vistos nas tentativas anteriores deste
    nível, variante e módulo) e liga-o à ExamSession pela FK do módulo
    (reading_use_of_english_exam, listening_exam, writing_exam, speaking_exam).
    Com o exame do módulo já ligado (um pedido repetido), devolve esse.
    exam_score_module pontua os exercícios dessa mesma ligação, por isso o que
    é mostrado é sempre o que é pontuado.

    Na criação da sessão aplica o período de espera de uma tentativa por semana
    (dispensado pela feature flag "exam_cooldown_bypassed").

    Exige também que as unidades do nível estejam todas concluídas, a mesma
    regra que o roadmap desenha; a feature flag "level_exam_unlocked" dispensa-a.
    Sem as unidades feitas, 409 level_units_incomplete.

    Corre numa transacção: se a geração do exame ou a montagem dos exercícios
    falhar, a sessão criada é desfeita. Sem isso, a sessão ficava gravada, a
    repetição automática do pedido (fetchWithRetry no frontend) encontrava-a e
    o candidato ficava em período de espera sem ter feito o exame.

    Um início repetido pouco depois de outro com sucesso (resposta perdida)
    reaproveita a sessão e o exame já gerados (_exam_session_to_resume).

    Um nível sem exame nesta variante (selectors/exam/exam.py:
    exam_levels_available) dá 404 level_exam_not_found.

    Returns:
        {"session": ExamSession, "lesson_context": dict,
         "time_remaining": segundos que faltam no módulo}.
    """
    # O bloqueio da moderação é da conta, não da conversa onde foi ganho: fecha
    # as cinco actividades, e o exame é uma delas. É lido aqui, à entrada, e não
    # na escrita de cada resposta — é a mesma decisão do ChatEntryGate, que não
    # monta o ecrã, e do assert_chat_not_blocked do Practice e das lições.
    assert_chat_not_blocked(user=user)

    level = level.upper()
    curriculum_level = CurriculumLevel.objects.filter(code=level).first()
    if level not in exam_levels_available(variant=variant):
        # O roadmap mostra "em construção" no lugar do card; aqui fecha-se o URL.
        raise ApplicationError(
            "There is no level exam for this level yet", code="level_exam_not_found", extra={"status": 404},
        )

    # Ordem do percurso: o exame de nível só abre com as unidades do nível
    # todas concluídas, que é a regra que o roadmap desenha
    # (selectors/curriculum/curriculum.py:level_units_all_completed). O roadmap
    # tapa o card; aqui fecha-se o URL, como o progress_check_start faz com a
    # unidade em construção.
    #
    # A feature flag "level_exam_unlocked" dispensa-a, para demonstrações, como
    # a "progress_check_unlocked" dispensa a do Progress Check.
    from ...selectors.system.feature_flags import get_feature_flags
    level_complete = level_units_all_completed(user=user, level_code=level, variant=variant)
    if not get_feature_flags().get("level_exam_unlocked", False):
        if not level_complete:
            raise ApplicationError(
                "Finish every unit of this level before taking the level exam",
                code="level_units_incomplete", extra={"status": 409},
            )
    # Só é demonstração a tentativa que a flag deixou passar: com o nível
    # completo, a flag ligada não muda nada e o exame é um exame a sério.
    demonstration = not level_complete

    if session_id:
        # Sessão existente: avança para o módulo pedido, sem criar sessão nem
        # voltar a verificar o período de espera.
        session = exam_session_get(user=user, session_id=session_id, status="in_progress")
        if not session:
            raise ApplicationError("Exam session not found or already closed", extra={"status": 404})
    else:
        session = _exam_session_to_resume(user=user, level=level, variant=variant)
        if session is None:
            session = _exam_session_create(
                user=user, variant=variant, level=level, module=module,
                curriculum_level=curriculum_level,
                environment=environment, fullscreen=fullscreen,
                demonstration=demonstration,
            )

    # Módulo novo: regista-o e o momento em que começou (base do tempo que
    # falta). Um pedido repetido para o mesmo módulo mantém o início original.
    if session.current_module != module or session.module_started_at is None:
        session.current_module = module
        session.module_started_at = timezone.now()
        session.save(update_fields=["current_module", "module_started_at"])

    # Exam do módulo: o já ligado à sessão (pedido repetido) ou um novo, aleatório
    # (um exercício por part, sem os números já vistos e sem repetir a tentativa
    # imediatamente anterior), ligado à sessão.
    exam_field = MODULE_EXAM_FIELD.get(module)
    exam = getattr(session, exam_field, None) if exam_field else None
    if exam is None:
        exclude_numbers, avoid_immediate_repeat = (
            exam_exclude_numbers_build(user=user, level=level, variant=variant, module=module)
            if exam_field else ({}, {})
        )
        exam = Exam.objects.generate(
            level=level, module=module, variant=variant,
            exclude_numbers=exclude_numbers,
            avoid_immediate_repeat=avoid_immediate_repeat,
        )
        if exam_field:
            setattr(session, exam_field, exam)
            session.save(update_fields=[exam_field])

    exercises = exam.exercises.order_by("part", "number")

    lesson_context = {
        "module": module,
        "level": level,
        "variant": variant,
        "session_id": session.id,
        "exercises": [
            {
                "exercise_number": ex.part,
                "exercise_type": ex.exercise_type,
                "instructions": ex.instructions,
                "content": _strip_exercise_answers(ex.content, ex.exercise_type),
            }
            for ex in exercises
        ],
    }

    time_remaining = _module_time_remaining(
        started_at=session.module_started_at,
        duration_minutes=MODULE_DURATIONS.get(module, {}).get(level, 40),
    )

    return {"session": session, "lesson_context": lesson_context, "time_remaining": time_remaining}


# ─── LEVEL EXAM — SCORING ─────────────────────────────────────────────────────

# Tipos de exercício de cada componente do módulo Reading & Use of English, que
# a Cambridge pontua em separado. _score_exercises calcula a repartição
# (category_totals) e exam_score_module grava-a em reading_score e
# use_of_english_score.
#
# Um tipo em nenhum dos conjuntos conta para a nota do módulo, mas não para a
# repartição por componente.
READING_EXERCISE_TYPES = {
    "multiple_choice_cloze", "multiple_choice_reading",
    "reading_short_texts", "reading_multiple_matching",
    "reading_multiple_matching_options", "reading_gapped_text_options",
}
USE_OF_ENGLISH_EXERCISE_TYPES = {
    "open_cloze", "word_formation", "key_word_transformation",
}

# Níveis sem componente Use of English separado, em que o módulo Reading & Use
# of English dá uma nota só (reading_score) e use_of_english_score fica a NULL.
# Nestes níveis, os tipos de USE_OF_ENGLISH_EXERCISE_TYPES contam para a
# leitura (_reading_category_for).
#
# Esta lista tem de ser igual à dos níveis de quatro componentes em
# ExamSession.is_fully_scored() e ExamSession.percentage()
# (models/exam/session.py): é a mesma regra escrita nos dois sítios, porque o
# modelo não pode importar dos serviços.
READING_NO_SEPARATE_USE_OF_ENGLISH_LEVELS = {"A1", "A2", "B1"}


def _reading_category_for(exercise_type: str, level: str) -> str | None:
    """Devolve "reading", "use_of_english", ou None (não pertence a
    nenhuma — ex: exercícios de outros módulos)."""
    if exercise_type in READING_EXERCISE_TYPES:
        return "reading"
    if exercise_type in USE_OF_ENGLISH_EXERCISE_TYPES:
        if level in READING_NO_SEPARATE_USE_OF_ENGLISH_LEVELS:
            return "reading"
        return "use_of_english"
    return None


def _safe_answer_str(raw) -> str:
    """
    Resposta como texto, sem espaços à volta; "" quando falta ou não é texto.

    answers vem do corpo do pedido sem validação de tipos: um valor None,
    numérico ou lista faria rebentar .lower()/.upper(). Todas as comparações de
    _score_exercises passam por aqui.
    """
    return raw if isinstance(raw, str) else ""


def _score_exercises(
    exercises, answers: dict, level: str = "C2",
) -> tuple[int, int, list[dict], dict[str, tuple[int, int]]]:
    """
    Avalia as respostas contra os exercícios ligados à sessão
    (exam_score_module), um bloco por exercise_type.

    Devolve também category_totals, {"reading": (correct, total),
    "use_of_english": (correct, total)}, calculado pela diferença antes e
    depois de cada exercício. Fora do Reading & Use of English, as duas
    categorias ficam em (0, 0). A categoria de open_cloze depende do nível
    (_reading_category_for).
    """
    correct = 0
    total = 0
    results: list[dict] = []
    category_totals: dict[str, list[int]] = {
        "reading": [0, 0], "use_of_english": [0, 0],
    }

    for ex in exercises:
        cnt = ex.content or {}
        # Snapshot para calcular a contribuição deste exercício em
        # concreto para a categoria (reading / use_of_english) a que
        # pertence — ver READING_EXERCISE_TYPES/USE_OF_ENGLISH_EXERCISE_TYPES.
        correct_before, total_before = correct, total

        # Chave de cada resposta: "{part}-{número}". Os números das perguntas
        # recomeçam em 1 em cada exercício e answers junta todos os exercícios
        # do módulo, por isso a chave leva ex.part (o "exercise_number" enviado
        # ao frontend em exam_start). Os exercícios do frontend usam a mesma
        # chave (components/chat/assessment/exam/exercises/).
        exercise_prefix = str(ex.part)

        # ── Listening ──────────────────────────────────────────────────────────
        if ex.exercise_type == "multiple_choice_extracts":
            for extract in cnt.get("extracts", []):
                for q in extract.get("questions", []):
                    q_num = f"{exercise_prefix}-{q['number']}"
                    ca = q.get("answer", "")
                    ua_raw = answers.get(q_num, "")
                    ua = _safe_answer_str(ua_raw)
                    ok = bool(ua) and ua.upper() == ca.upper()
                    total += 1
                    if ok:
                        correct += 1
                    # SECURITY (CWE-200): não devolver correct_answer —
                    # este endpoint é chamado por módulo, ainda a meio do
                    # exame, e o payload é visível no Network tab.
                    # Devolver a resposta certa antes do exame terminar
                    # deixa ver as respostas de módulos já entregues
                    # enquanto os seguintes decorrem.
                    results.append({"question": q_num, "user_answer": ua_raw, "is_correct": ok})

        elif ex.exercise_type == "picture_multiple_choice":
            # Cada item é uma pergunta A/B/C respondida com a letra escolhida
            # (A1, A2, B1).
            for item in cnt.get("items", []):
                q_num = f"{exercise_prefix}-{item['number']}"
                ca = item.get("answer", "")
                ua_raw = answers.get(q_num, "")
                ua = _safe_answer_str(ua_raw)
                ok = bool(ua) and ua.upper() == ca.upper()
                total += 1
                if ok:
                    correct += 1
                results.append({"question": q_num, "user_answer": ua_raw, "is_correct": ok})

        elif ex.exercise_type == "sentence_completion":
            for s in cnt.get("sentences", []):
                q_num = f"{exercise_prefix}-{s['number']}"
                ua = _safe_answer_str(answers.get(q_num, "")).lower().strip()
                # Compara com "accepted", as variantes da resposta expandidas
                # por load_exam_exercises.py (_expand_answer_variants: partes
                # opcionais entre parênteses e alternativas com "/"), como no
                # Open Cloze. Sem "accepted", usa a resposta única.
                accepted = s.get("accepted") or [s.get("answer", "").lower().strip()]
                ok = bool(ua) and any(ua == a for a in accepted if a)
                total += 1
                if ok:
                    correct += 1
                results.append({"question": q_num, "user_answer": answers.get(q_num, ""), "is_correct": ok})

        elif ex.exercise_type == "note_completion":
            # Só os segmentos "gap" de cada nota são perguntas; os "given" já
            # vêm preenchidos.
            for note in cnt.get("notes", []):
                for seg in note.get("segments", []):
                    if seg.get("type") != "gap":
                        continue
                    q_num = f"{exercise_prefix}-{seg['number']}"
                    accepted = seg.get("accepted") or [seg.get("answer", "")]
                    ua = _safe_answer_str(answers.get(q_num, "")).lower().strip()
                    ok = bool(ua) and any(ua == a.lower().strip() for a in accepted if a)
                    total += 1
                    if ok:
                        correct += 1
                    results.append({
                        "question": q_num, "user_answer": answers.get(q_num, ""),
                        "is_correct": ok,
                    })

        elif ex.exercise_type == "multiple_choice_long":
            for q in cnt.get("questions", []):
                q_num = f"{exercise_prefix}-{q['number']}"
                ca = q.get("answer", "")
                ua_raw = answers.get(q_num, "")
                ua = _safe_answer_str(ua_raw)
                ok = bool(ua) and ua.upper() == ca.upper()
                total += 1
                if ok:
                    correct += 1
                results.append({"question": q_num, "user_answer": ua_raw, "is_correct": ok})

        # Listening do B1: multiple_choice_context_items (Exercise 2) e
        # listening_gap_fill (Exercise 3).
        elif ex.exercise_type == "multiple_choice_context_items":
            for item in cnt.get("items", []):
                q_num = f"{exercise_prefix}-{item['number']}"
                ca = item.get("answer", "")
                ua_raw = answers.get(q_num, "")
                ua = _safe_answer_str(ua_raw)
                ok = bool(ua) and ua.upper() == ca.upper()
                total += 1
                if ok:
                    correct += 1
                results.append({"question": q_num, "user_answer": ua_raw, "is_correct": ok})

        elif ex.exercise_type == "listening_gap_fill":
            for item in cnt.get("items", []):
                q_num = f"{exercise_prefix}-{item['number']}"
                ua = _safe_answer_str(answers.get(q_num, "")).lower().strip()
                accepted = item.get("accepted") or [item.get("answer", "")]
                ok = bool(ua) and any(ua == a.lower().strip() for a in accepted if a)
                total += 1
                if ok:
                    correct += 1
                results.append({
                    "question": q_num, "user_answer": answers.get(q_num, ""),
                    "is_correct": ok,
                })

        # multiple_matching_simple, multiple_select e grammar_multiple_choice.
        # guided_personal_writing e picture_discussion_description não são
        # pontuados aqui: são Writing e Speaking, avaliados pelo LLM
        # (exam_score_module e exam_submit_speaking).

        elif ex.exercise_type == "multiple_matching_simple":
            # Mesma forma de multiple_choice_long (resposta = 1 letra),
            # só muda a origem semântica (pessoa em vez de opção A/B/C).
            for q in cnt.get("questions", []):
                q_num = f"{exercise_prefix}-{q['number']}"
                ca = q.get("answer", "")
                ua_raw = answers.get(q_num, "")
                ua = _safe_answer_str(ua_raw)
                ok = bool(ua) and ua.upper() == ca.upper()
                total += 1
                if ok:
                    correct += 1
                results.append({"question": q_num, "user_answer": ua_raw, "is_correct": ok})

        elif ex.exercise_type == "grammar_multiple_choice":
            # Mesma forma de multiple_choice_long — frases soltas em vez
            # de texto corrido, mas a comparação é idêntica.
            for q in cnt.get("questions", []):
                q_num = f"{exercise_prefix}-{q['number']}"
                ca = q.get("answer", "")
                ua_raw = answers.get(q_num, "")
                ua = _safe_answer_str(ua_raw)
                ok = bool(ua) and ua.upper() == ca.upper()
                total += 1
                if ok:
                    correct += 1
                results.append({"question": q_num, "user_answer": ua_raw, "is_correct": ok})

        elif ex.exercise_type == "multiple_select":
            # Cada pergunta tem várias respostas certas (q["answer"] é uma
            # lista, ex.: ["A","C","D","I","N"]). O frontend
            # (exercises/listening/MultipleSelect.tsx) envia a selecção
            # separada por vírgulas. A comparação é por conjunto, sem ordem, e
            # tudo ou nada.
            for q in cnt.get("questions", []):
                q_num = f"{exercise_prefix}-{q['number']}"
                ca_set = {str(a).upper().strip() for a in (q.get("answer") or [])}
                ua_raw = answers.get(q_num, "")
                ua_set = {
                    x.upper().strip()
                    for x in _safe_answer_str(ua_raw).split(",")
                    if x.strip()
                }
                ok = bool(ua_set) and ua_set == ca_set
                total += 1
                if ok:
                    correct += 1
                results.append({"question": q_num, "user_answer": ua_raw, "is_correct": ok})

        elif ex.exercise_type == "multiple_matching":
            for task in cnt.get("tasks", []):
                for _speaker, spk_data in task.get("speakers", {}).items():
                    q_num = f"{exercise_prefix}-{spk_data['question_number']}"
                    ca = spk_data.get("answer", "")
                    ua_raw = answers.get(q_num, "")
                    ua = _safe_answer_str(ua_raw)
                    ok = bool(ua) and ua.upper() == ca.upper()
                    total += 1
                    if ok:
                        correct += 1
                    results.append({"question": q_num, "user_answer": ua_raw, "is_correct": ok})

        elif ex.exercise_type == "multiple_choice_short_extracts":
            # A1/A2 — 5 excertos independentes, 1 pergunta cada (ver
            # _parse_multiple_choice_short_extracts) — mesma comparação
            # dos outros tipos de escolha múltipla em texto.
            for item in cnt.get("items", []):
                q_num = f"{exercise_prefix}-{item['number']}"
                ca = item.get("answer", "")
                ua_raw = answers.get(q_num, "")
                ua = _safe_answer_str(ua_raw)
                ok = bool(ua) and ua.upper() == ca.upper()
                total += 1
                if ok:
                    correct += 1
                results.append({"question": q_num, "user_answer": ua_raw, "is_correct": ok})

        elif ex.exercise_type == "simple_matching":
            # A1/A2 — matching de tarefa única (ver _parse_simple_matching):
            # cada item numerado corresponde a uma letra (das opções).
            for item in cnt.get("items", []):
                q_num = f"{exercise_prefix}-{item['number']}"
                ca = item.get("answer", "")
                ua_raw = answers.get(q_num, "")
                ua = _safe_answer_str(ua_raw)
                ok = bool(ua) and ua.upper() == ca.upper()
                total += 1
                if ok:
                    correct += 1
                results.append({"question": q_num, "user_answer": ua_raw, "is_correct": ok})

        # ── Reading & Use of English ───────────────────────────────────────────
        elif ex.exercise_type == "reading_short_texts":
            # A1/A2 — 6 textos curtos independentes, 1 pergunta cada
            # (ver _parse_reading_short_texts) — mesma comparação dos
            # outros tipos de escolha múltipla.
            for item in cnt.get("items", []):
                q_num = f"{exercise_prefix}-{item['number']}"
                ca = item.get("answer", "")
                ua_raw = answers.get(q_num, "")
                ua = _safe_answer_str(ua_raw)
                ok = bool(ua) and ua.upper() == ca.upper()
                total += 1
                if ok:
                    correct += 1
                results.append({"question": q_num, "user_answer": ua_raw, "is_correct": ok})

        elif ex.exercise_type == "reading_multiple_matching":
            # A1/A2 — cada pergunta é respondida com a letra de UMA das
            # 3 pessoas (ver _parse_reading_multiple_matching).
            for q in cnt.get("questions", []):
                q_num = f"{exercise_prefix}-{q['number']}"
                ca = q.get("answer", "")
                ua_raw = answers.get(q_num, "")
                ua = _safe_answer_str(ua_raw)
                ok = bool(ua) and ua.upper() == ca.upper()
                total += 1
                if ok:
                    correct += 1
                results.append({"question": q_num, "user_answer": ua_raw, "is_correct": ok})

        elif ex.exercise_type == "multiple_choice_cloze":
            for q in cnt.get("questions", []):
                q_num = f"{exercise_prefix}-{q['number']}"
                ca = q.get("answer", "")
                ua_raw = answers.get(q_num, "")
                ua = _safe_answer_str(ua_raw)
                ok = bool(ua) and ua.upper() == ca.upper()
                total += 1
                if ok:
                    correct += 1
                results.append({"question": q_num, "user_answer": ua_raw, "is_correct": ok})

        elif ex.exercise_type == "open_cloze":
            for gap in cnt.get("gaps", []):
                q_num = f"{exercise_prefix}-{gap['number']}"
                accepted = gap.get("accepted", [gap.get("answer", "")])
                ua = _safe_answer_str(answers.get(q_num, "")).lower().strip()
                ok = bool(ua) and any(ua == a.lower().strip() for a in accepted if a)
                total += 1
                if ok:
                    correct += 1
                results.append({"question": q_num, "user_answer": answers.get(q_num, ""), "is_correct": ok})

        elif ex.exercise_type == "word_formation":
            # Compara com "accepted" (_expand_answer_variants):
            # "favourable/favorable" aceita as duas grafias e "mountaineer(s)"
            # aceita singular e plural (_parse_word_formation).
            for gap in cnt.get("gaps", []):
                q_num = f"{exercise_prefix}-{gap['number']}"
                accepted = gap.get("accepted") or [gap.get("answer", "").lower().strip()]
                ua = _safe_answer_str(answers.get(q_num, "")).lower().strip()
                ok = bool(ua) and any(ua == a.lower().strip() for a in accepted if a)
                total += 1
                if ok:
                    correct += 1
                results.append({"question": q_num, "user_answer": answers.get(q_num, ""), "is_correct": ok})

        elif ex.exercise_type == "key_word_transformation":
            # Compara com ACCEPTED, PART_1_ACCEPTED e PART_2_ACCEPTED
            # (_parse_key_word_transformation). Cada pergunta vale 2 pontos:
            # - resposta indivisível (só "accepted"): 2 pontos se alguma frase
            #   aceite aparecer na resposta, 0 caso contrário;
            # - resposta em 2 partes: 1 ponto pela parte 1 e mais 1 pela parte
            #   2, só se esta aparecer depois da parte 1.
            for q in cnt.get("questions", []):
                q_num = f"{exercise_prefix}-{q['number']}"
                ua_norm = re.sub(r"\s+", " ", _safe_answer_str(answers.get(q_num, "")).lower().strip())

                single_accepted = q.get("accepted") or []
                part1_accepted = q.get("part_1_accepted") or []
                part2_accepted = q.get("part_2_accepted") or []

                points = 0
                if single_accepted:
                    matched = bool(ua_norm) and any(
                        a.lower().strip() in ua_norm for a in single_accepted if a
                    )
                    points = 2 if matched else 0
                elif ua_norm:
                    part1_pos = None
                    for a in part1_accepted:
                        a_norm = a.lower().strip()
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
                            a_norm = a.lower().strip()
                            if not a_norm:
                                continue
                            idx = ua_norm.find(a_norm)
                            if idx != -1 and idx > part1_pos:
                                points += 1
                                break

                # [36] Critério do Cambridge: a resposta fora do intervalo de
                # palavras do enunciado vale zero, por mais certa que esteja a
                # transformação (core/word_limit.py conta as contraídas por
                # duas). O aluno escreve só a lacuna (InlineGapInput).
                if points and breaks_word_limit(ex.instructions, ua_norm):
                    points = 0

                total += 2
                correct += points
                results.append({
                    "question": q_num,
                    "user_answer": answers.get(q_num, ""),
                    "is_correct": points == 2,
                    "points": points,
                })

        elif ex.exercise_type == "multiple_choice_reading":
            for q in cnt.get("questions", []):
                q_num = f"{exercise_prefix}-{q['number']}"
                ca = q.get("answer", "")
                ua_raw = answers.get(q_num, "")
                ua = _safe_answer_str(ua_raw)
                ok = bool(ua) and ua.upper() == ca.upper()
                total += 1
                if ok:
                    correct += 1
                results.append({"question": q_num, "user_answer": ua_raw, "is_correct": ok})

        # Reading do B1: reading_multiple_matching_options (Exercise 2) e
        # reading_gapped_text_options (Exercise 4); a resposta é uma letra
        # (A-H).
        elif ex.exercise_type == "reading_multiple_matching_options":
            for item in cnt.get("items", []):
                q_num = f"{exercise_prefix}-{item['number']}"
                ca = item.get("answer", "")
                ua_raw = answers.get(q_num, "")
                ua = _safe_answer_str(ua_raw)
                ok = bool(ua) and ua.upper() == ca.upper()
                total += 1
                if ok:
                    correct += 1
                results.append({"question": q_num, "user_answer": ua_raw, "is_correct": ok})

        elif ex.exercise_type == "reading_gapped_text_options":
            for gap in cnt.get("gaps", []):
                q_num = f"{exercise_prefix}-{gap['number']}"
                ca = gap.get("answer", "")
                ua_raw = answers.get(q_num, "")
                ua = _safe_answer_str(ua_raw)
                ok = bool(ua) and ua.upper() == ca.upper()
                total += 1
                if ok:
                    correct += 1
                results.append({"question": q_num, "user_answer": ua_raw, "is_correct": ok})

        # Atribui a contribuição deste exercício (diferença desde o início da
        # iteração) à categoria Reading ou Use of English, conforme o nível
        # (_reading_category_for). Exercícios de outros módulos não pertencem a
        # nenhuma.
        category = _reading_category_for(ex.exercise_type, level)
        if category is not None:
            category_totals[category][0] += correct - correct_before
            category_totals[category][1] += total - total_before

    return (
        correct,
        total,
        results,
        {k: (v[0], v[1]) for k, v in category_totals.items()},
    )


def _build_module_answer_context(exercises, results: list[dict]) -> list[dict]:
    """
    Contexto de leitura de cada item já pontuado: enunciado e resposta certa, a
    partir do conteúdo original, para o feedback por padrão temático
    (services/ai/engines/pattern_feedback.py; listening_feedback,
    reading_feedback e use_of_english_feedback em models/exam/session.py). Não
    altera correct, total nem results.

    SECURITY: o resultado nunca vai numa resposta HTTP. Só entra em
    evaluate_module_pattern_feedback, que grava na sessão um texto sem
    enunciados nem respostas.

    Os nomes dos campos foram confirmados nas fixtures para
    multiple_choice_long, picture_multiple_choice, note_completion,
    multiple_choice_short_extracts, simple_matching, reading_short_texts,
    reading_multiple_matching, multiple_choice_reading, multiple_choice_cloze e
    open_cloze. Os restantes tipos tentam vários nomes de campo; na falta, o
    item fica sem contexto, sem excepção.
    """
    by_q_num = {r["question"]: r for r in results}
    context_by_q_num: dict[str, dict] = {}

    def _record(q_num, stem, correct_answer, passage=""):
        """
        Guarda o contexto de uma pergunta, se ela estiver nos resultados e
        ainda não tiver sido registada.
        """
        if q_num not in by_q_num or q_num in context_by_q_num:
            return
        context_by_q_num[q_num] = {
            "exercise_type": etype,
            "stem": stem or "",
            "correct_answer": (
                correct_answer if isinstance(correct_answer, str)
                else ", ".join(correct_answer) if isinstance(correct_answer, list)
                else str(correct_answer or "")
            ),
            "user_answer": by_q_num[q_num].get("user_answer", ""),
            "is_correct": by_q_num[q_num].get("is_correct", False),
            "passage": passage,
        }

    for ex in exercises:
        cnt = ex.content or {}
        exercise_prefix = str(ex.part)
        etype = ex.exercise_type

        if etype == "multiple_choice_extracts":
            for extract in cnt.get("extracts", []):
                for q in extract.get("questions", []):
                    _record(f"{exercise_prefix}-{q.get('number')}", q.get("stem") or q.get("context"), q.get("answer"))
        elif etype == "picture_multiple_choice":
            for item in cnt.get("items", []):
                _record(f"{exercise_prefix}-{item.get('number')}", item.get("stem"), item.get("answer"))
        elif etype == "sentence_completion":
            for s in cnt.get("sentences", []):
                stem = s.get("sentence") or s.get("text") or s.get("stem")
                answer = s.get("answer") or next(iter(s.get("accepted") or []), "")
                _record(f"{exercise_prefix}-{s.get('number')}", stem, answer)
        elif etype == "note_completion":
            for note in cnt.get("notes", []):
                label = note.get("label", "")
                for seg in note.get("segments", []):
                    if seg.get("type") != "gap":
                        continue
                    answer = seg.get("answer") or next(iter(seg.get("accepted") or []), "")
                    _record(f"{exercise_prefix}-{seg.get('number')}", f"Note field: {label}", answer)
        elif etype in ("multiple_choice_long", "multiple_matching_simple", "grammar_multiple_choice",
                       "reading_multiple_matching", "multiple_choice_reading"):
            for q in cnt.get("questions", []):
                _record(f"{exercise_prefix}-{q.get('number')}", q.get("stem"), q.get("answer"))
        elif etype == "multiple_choice_context_items":
            for item in cnt.get("items", []):
                stem = item.get("stem") or item.get("context")
                _record(f"{exercise_prefix}-{item.get('number')}", stem, item.get("answer"))
        elif etype == "listening_gap_fill":
            for item in cnt.get("items", []):
                stem = item.get("sentence") or item.get("text") or item.get("stem")
                answer = item.get("answer") or next(iter(item.get("accepted") or []), "")
                _record(f"{exercise_prefix}-{item.get('number')}", stem, answer)
        elif etype == "multiple_select":
            for q in cnt.get("questions", []):
                _record(f"{exercise_prefix}-{q.get('number')}", q.get("stem"), q.get("answer") or [])
        elif etype == "multiple_matching":
            for task in cnt.get("tasks", []):
                for speaker, spk_data in task.get("speakers", {}).items():
                    stem = spk_data.get("text") or spk_data.get("stem") or f"Speaker: {speaker}"
                    _record(f"{exercise_prefix}-{spk_data.get('question_number')}", stem, spk_data.get("answer"))
        elif etype == "multiple_choice_short_extracts":
            for item in cnt.get("items", []):
                stem = f"{item.get('context', '')} {item.get('stem', '')}".strip()
                _record(f"{exercise_prefix}-{item.get('number')}", stem, item.get("answer"))
        elif etype in ("simple_matching", "reading_multiple_matching_options"):
            for item in cnt.get("items", []):
                stem = item.get("text") or item.get("stem")
                _record(f"{exercise_prefix}-{item.get('number')}", stem, item.get("answer"))
        elif etype == "reading_short_texts":
            for item in cnt.get("items", []):
                _record(
                    f"{exercise_prefix}-{item.get('number')}", item.get("stem"), item.get("answer"),
                    passage=(item.get("source_text") or "")[:200],
                )
        elif etype == "multiple_choice_cloze":
            passage = cnt.get("text", "")
            for q in cnt.get("questions", []):
                _record(f"{exercise_prefix}-{q.get('number')}", f"Gap {q.get('number')} in passage below", q.get("answer"), passage=passage)
        elif etype in ("open_cloze", "word_formation", "reading_gapped_text_options"):
            passage = cnt.get("text", "")
            for gap in cnt.get("gaps", []):
                answer = gap.get("answer") or next(iter(gap.get("accepted") or []), "")
                _record(f"{exercise_prefix}-{gap.get('number')}", f"Gap {gap.get('number')} in passage below", answer, passage=passage)
        elif etype == "key_word_transformation":
            for q in cnt.get("questions", []):
                stem = f"{q.get('sentence1', '')} -> ({q.get('keyword', '')}) -> {q.get('sentence2', '')}"
                answer = ", ".join(q.get("accepted") or q.get("part_1_accepted") or [])
                _record(f"{exercise_prefix}-{q.get('number')}", stem, answer)

    # Preserva a ordem de "results" (já ordenado por exercício/número).
    return [context_by_q_num[r["question"]] for r in results if r["question"] in context_by_q_num]


def _assessment_technical_failure(session, exc: ScoringUnavailable) -> ApplicationError:
    """
    Marca a tentativa como falha técnica e devolve o erro a levantar.

    É o único estado que o `exam_recent_session_get` (selectors/exam/exam.py)
    exclui do período de espera, por isso a tentativa fica registada e pode ser
    repetida já. A sessão não fecha com nota: um componente que não foi
    corrigido não é um componente a zero, e `is_fully_scored`
    (models/exam/session.py) decide por `is not None`.

    Gémeo do de services/progress_check/progress_check.py. Os dois serviços das
    avaliações não partilham código, e a política é a mesma nos dois: mudar um
    é mudar o outro.
    """
    logger.error(
        "[Exam] Scoring unavailable on session %s (%s): marked as technical "
        "failure.", session.id, exc,
    )
    session.status = "technical_failure"
    session.save(update_fields=["status"])
    return ApplicationError(
        "Automatic marking is unavailable right now, so this attempt has no "
        "result. It was recorded as a technical failure, does not count "
        "towards the waiting period, and you can start the exam again.",
        extra={"status": 503},
        code="scoring_unavailable",
    )


def exam_score_module(*, user, session_id, module: str = "listening", answers: dict | None = None) -> dict:
    """
    Avalia as respostas de um módulo e grava a nota na ExamSession. A nota não
    é mostrada ao candidato; entra no resultado de exam_complete.

    - Listening e Reading & Use of English: comparação com as respostas certas
      (_score_exercises).
    - Writing: avaliação pelo LLM (services/ai/engines/writing_scoring.py), com
      os critérios Cambridge do nível por exercício.
    - Speaking: recusado. É avaliado só por exam_submit_speaking; aceitar aqui
      "speaking" deixaria o cliente escrever a própria nota (SECURITY CWE-602).
    """
    answers = answers or {}
    session = exam_session_get(user=user, session_id=session_id)
    if not session:
        raise ApplicationError("Exam session not found", extra={"status": 404})

    # ── Speaking — recusado (avaliado por exam_submit_speaking) ────────────
    if module == "speaking":
        raise ApplicationError(
            "Speaking is scored via /api/exam/speaking/ "
            "(exam_submit_speaking) — this endpoint no longer accepts a "
            "client-submitted score for it.",
            extra={"status": 400},
        )

    # ── Writing — avaliação real via LLM ──────────────────────────────────────
    if module == "writing":
        linked_exam = session.writing_exam
        exercises = (
            linked_exam.exercises.order_by("part", "number")
            if linked_exam
            else ExamExercise.objects.filter(
                level=session.level, variant=session.variant,
                module="writing", active=True,
            ).order_by("part", "number")
        )

        feedback: dict[str, Any] = {}
        earned = 0
        possible = 0
        # Critérios por nível: 3 critérios (15 pontos por parte) no A1 e A2, 4
        # critérios (20 pontos) do B1 ao C2 (max_writing_score).
        exercise_max = max_writing_score(session.level)

        try:
            for ex in exercises:
                cnt = ex.content or {}
                exercise_prefix = str(ex.part)

                if ex.exercise_type == "essay":
                    candidate_answer = answers.get(f"{exercise_prefix}-essay", "")
                    evaluation = evaluate_writing_essay(
                        level=session.level,
                        candidate_answer=candidate_answer,
                        input_texts=cnt.get("input_texts", []),
                        word_count=cnt.get("word_count", ""),
                    )
                    feedback[exercise_prefix] = {
                        "exercise_type": "essay",
                        "criteria": evaluation,
                        "score": writing_total_score(evaluation, session.level),
                    }
                    earned += writing_total_score(evaluation, session.level)
                    possible += exercise_max

                elif ex.exercise_type == "essay_notes_opinions":
                    # C1, Writing Exercise 1 (essay_notes_opinions).
                    candidate_answer = answers.get(f"{exercise_prefix}-essay", "")
                    evaluation = evaluate_essay_notes_opinions(
                        level=session.level,
                        candidate_answer=candidate_answer,
                        rubric=cnt.get("rubric", ""),
                        notes_title=cnt.get("notes_title", ""),
                        notes=cnt.get("notes", []),
                        opinions_title=cnt.get("opinions_title", ""),
                        opinions=cnt.get("opinions", []),
                        task=cnt.get("task", ""),
                        word_count=cnt.get("word_count", ""),
                    )
                    feedback[exercise_prefix] = {
                        "exercise_type": "essay_notes_opinions",
                        "criteria": evaluation,
                        "score": writing_total_score(evaluation, session.level),
                    }
                    earned += writing_total_score(evaluation, session.level)
                    possible += exercise_max

                elif ex.exercise_type == "essay_notes":
                    # B2, Writing Exercise 1 (essay_notes: rubrica, título e notas,
                    # sem opiniões). evaluate_essay_notes descreve a tarefa deste
                    # formato.
                    candidate_answer = answers.get(f"{exercise_prefix}-essay", "")
                    evaluation = evaluate_essay_notes(
                        level=session.level,
                        candidate_answer=candidate_answer,
                        rubric=cnt.get("rubric", ""),
                        essay_title=cnt.get("essay_title", ""),
                        notes_title=cnt.get("notes_title", ""),
                        notes_intro=cnt.get("notes_intro", ""),
                        notes=cnt.get("notes", []),
                        task=cnt.get("task", ""),
                        word_count=cnt.get("word_count", ""),
                    )
                    feedback[exercise_prefix] = {
                        "exercise_type": "essay_notes",
                        "criteria": evaluation,
                        "score": writing_total_score(evaluation, session.level),
                    }
                    earned += writing_total_score(evaluation, session.level)
                    possible += exercise_max

                elif ex.exercise_type == "email_with_notes":
                    # B1, Writing Exercise 1 (email_with_notes: email com anotações
                    # [[NOTE: ...]]; _parse_email_with_notes em
                    # load_exam_exercises.py).
                    candidate_answer = answers.get(f"{exercise_prefix}-answer", "")
                    email = cnt.get("email") or {}
                    evaluation = evaluate_email_with_notes(
                        level=session.level,
                        candidate_answer=candidate_answer,
                        rubric=cnt.get("rubric", ""),
                        email_from=email.get("from", ""),
                        email_to=email.get("to", ""),
                        email_subject=email.get("subject", ""),
                        email_text=email.get("text", ""),
                        word_count=cnt.get("word_count", ""),
                    )
                    feedback[exercise_prefix] = {
                        "exercise_type": "email_with_notes",
                        "criteria": evaluation,
                        "score": writing_total_score(evaluation, session.level),
                    }
                    earned += writing_total_score(evaluation, session.level)
                    possible += exercise_max

                elif ex.exercise_type == "writing_task_choice":
                    chosen_key = answers.get(f"{exercise_prefix}-choice_option", "")
                    options = cnt.get("options", [])
                    option = next(
                        (o for o in options if o.get("key") == chosen_key), None,
                    )
                    if not chosen_key or option is None:
                        # Sem opção escolhida: 0 em todos os critérios do nível,
                        # sem chamar o LLM.
                        evaluation = {
                            c: {
                                "score": 0,
                                "justification": "No option was selected — nothing to assess.",
                            }
                            for c in _writing_criteria(session.level)
                        }
                    else:
                        candidate_answer = answers.get(
                            f"{exercise_prefix}-{chosen_key}-choice_response", "",
                        )
                        evaluation = evaluate_writing_task_choice(
                            level=session.level,
                            candidate_answer=candidate_answer,
                            option=option,
                            word_count=cnt.get("word_count", ""),
                        )
                    feedback[exercise_prefix] = {
                        "exercise_type": "writing_task_choice",
                        "option_key": chosen_key or None,
                        "option_type": option.get("type") if option else None,
                        "criteria": evaluation,
                        "score": writing_total_score(evaluation, session.level),
                    }
                    earned += writing_total_score(evaluation, session.level)
                    possible += exercise_max

                elif ex.exercise_type == "guided_email":
                    candidate_answer = answers.get(f"{exercise_prefix}-answer", "")
                    evaluation = evaluate_guided_email(
                        level=session.level,
                        candidate_answer=candidate_answer,
                        task=cnt.get("task", ""),
                        context=cnt.get("context", ""),
                        notes=cnt.get("notes"),
                        source=cnt.get("source"),
                        word_count=cnt.get("word_count", ""),
                    )
                    feedback[exercise_prefix] = {
                        "exercise_type": "guided_email",
                        "criteria": evaluation,
                        "score": writing_total_score(evaluation, session.level),
                    }
                    earned += writing_total_score(evaluation, session.level)
                    possible += exercise_max

                elif ex.exercise_type == "guided_personal_writing":
                    # guided_personal_writing tem o mesmo conteúdo que guided_email
                    # (context/task/notes/word_count, source null) e usa a mesma
                    # avaliação.
                    candidate_answer = answers.get(f"{exercise_prefix}-answer", "")
                    evaluation = evaluate_guided_email(
                        level=session.level,
                        candidate_answer=candidate_answer,
                        task=cnt.get("task", ""),
                        context=cnt.get("context", ""),
                        notes=cnt.get("notes"),
                        source=cnt.get("source"),
                        word_count=cnt.get("word_count", ""),
                    )
                    feedback[exercise_prefix] = {
                        "exercise_type": "guided_personal_writing",
                        "criteria": evaluation,
                        "score": writing_total_score(evaluation, session.level),
                    }
                    earned += writing_total_score(evaluation, session.level)
                    possible += exercise_max

                elif ex.exercise_type == "picture_story":
                    candidate_answer = answers.get(f"{exercise_prefix}-answer", "")
                    evaluation = evaluate_picture_story(
                        level=session.level,
                        candidate_answer=candidate_answer,
                        word_count=cnt.get("word_count", ""),
                    )
                    feedback[exercise_prefix] = {
                        "exercise_type": "picture_story",
                        "criteria": evaluation,
                        "score": writing_total_score(evaluation, session.level),
                    }
                    earned += writing_total_score(evaluation, session.level)
                    possible += exercise_max
        except ScoringUnavailable as exc:
            raise _assessment_technical_failure(session, exc) from exc

        score = round((earned / possible * 100), 1) if possible > 0 else 0.0
        session.writing_score = score
        session.writing_feedback = feedback
        session.save(update_fields=["writing_score", "writing_feedback"])

        return {
            "session_id": session.id,
            "module": module,
            "correct": earned,
            "total": possible,
            "score": score,
            "results": [],
            "feedback": feedback,
        }

    # Exercícios do Exam gerado em exam_start para este módulo, para pontuar
    # exactamente o que foi mostrado. Sessões sem a FK preenchida usam todos os
    # exercícios activos do nível, variante e módulo.
    exam_field = MODULE_EXAM_FIELD.get(module)
    linked_exam = getattr(session, exam_field, None) if exam_field else None
    if linked_exam:
        exercises = linked_exam.exercises.order_by("part", "number")
    else:
        exercises = (
            ExamExercise.objects
            .filter(level=session.level, variant=session.variant, module=module, active=True)
            .order_by("part", "number")
        )

    correct, total, results, category_totals = _score_exercises(
        exercises, answers, level=session.level,
    )
    score = round((correct / total * 100), 1) if total > 0 else 0.0

    # Grava as notas de Reading e de Use of English a partir de
    # category_totals. score, correct e total devolvidos são os do módulo
    # combinado; o resultado final usa session.percentage()
    # (ExamSession.component_scores).
    if module == "listening":
        session.listening_score = score
        session.save(update_fields=["listening_score"])
    elif module == "reading_use_of_english":
        reading_correct, reading_total = category_totals["reading"]
        use_of_english_correct, use_of_english_total = category_totals["use_of_english"]
        session.reading_score = (
            round((reading_correct / reading_total * 100), 1)
            if reading_total > 0 else 0.0
        )
        # Sem Use of English separado (A1, A2 e B1 —
        # READING_NO_SEPARATE_USE_OF_ENGLISH_LEVELS), use_of_english_score fica
        # None (não aplicável) em vez de 0.0.
        if session.level in READING_NO_SEPARATE_USE_OF_ENGLISH_LEVELS:
            session.use_of_english_score = None
        else:
            session.use_of_english_score = (
                round((use_of_english_correct / use_of_english_total * 100), 1)
                if use_of_english_total > 0 else 0.0
            )
        session.save(update_fields=["reading_score", "use_of_english_score"])

    # Feedback por padrão temático, nunca por pergunta:
    # _build_module_answer_context (só leitura) e
    # evaluate_module_pattern_feedback
    # (services/ai/engines/pattern_feedback.py) escrevem listening_feedback,
    # reading_feedback e use_of_english_feedback. Reading e Use of English são
    # avaliados em separado (_reading_category_for).
    if module == "listening":
        item_contexts = _build_module_answer_context(exercises, results)
        session.listening_feedback = evaluate_module_pattern_feedback(
            level=session.level, module="listening", item_contexts=item_contexts,
        )
        session.save(update_fields=["listening_feedback"])
    elif module == "reading_use_of_english":
        item_contexts = _build_module_answer_context(exercises, results)
        reading_items = [
            ctx for ctx in item_contexts
            if _reading_category_for(ctx["exercise_type"], session.level) == "reading"
        ]
        session.reading_feedback = evaluate_module_pattern_feedback(
            level=session.level, module="reading", item_contexts=reading_items,
        )
        update_fields = ["reading_feedback"]
        if session.level not in READING_NO_SEPARATE_USE_OF_ENGLISH_LEVELS:
            use_of_english_items = [
                ctx for ctx in item_contexts
                if _reading_category_for(ctx["exercise_type"], session.level) == "use_of_english"
            ]
            session.use_of_english_feedback = evaluate_module_pattern_feedback(
                level=session.level, module="use_of_english", item_contexts=use_of_english_items,
            )
            update_fields.append("use_of_english_feedback")
        session.save(update_fields=update_fields)

    response = {
        "session_id": session.id,
        "module": module,
        "correct": correct,
        "total": total,
        "score": score,
        "results": results,
    }

    if module == "reading_use_of_english":
        response["category_breakdown"] = {
            "reading": {
                "correct": category_totals["reading"][0],
                "total": category_totals["reading"][1],
                "score": session.reading_score,
            },
            "use_of_english": {
                "correct": category_totals["use_of_english"][0],
                "total": category_totals["use_of_english"][1],
                "score": session.use_of_english_score,
            },
        }

    return response


def exam_submit_module_score(*, user, session_id, module: str | None, score) -> None:
    """
    Endpoint antigo de nota enviada pelo cliente (POST /api/exam/module/). Não
    aceita nenhum módulo e devolve sempre 400: todos são pontuados no servidor
    (exam_score_module e exam_submit_speaking), e aceitar uma nota do cliente
    permitiria sobrescrever a nota real (SECURITY CWE-602). Mantém-se para não
    partir integrações que ainda chamem o URL.
    """
    session = exam_session_get(user=user, session_id=session_id)
    if not session:
        raise ApplicationError("Exam session not found", extra={"status": 404})

    valid_modules: dict[str, str] = {}
    if module not in valid_modules:
        raise ApplicationError(
            "This endpoint no longer accepts a client-submitted score for "
            "any module — listening/reading_use_of_english/writing/"
            "speaking are all scored automatically via score_module or "
            "the speaking submission endpoint.",
            extra={"status": 400},
        )


def exam_submit_speaking(
    *, user, session_id, transcript: str = "", answers: dict | None = None,
) -> dict:
    """
    Avaliação do Speaking, holística sobre todas as partes do nível (3 do B1 ao
    C2, 2 no A1 e A2; SPEAKING_PARTS_BY_LEVEL), com os critérios Cambridge:
    - os critérios de texto, sobre a transcrição completa
      (services/ai/engines/speaking_scoring.py);
    - Pronunciation, sobre o áudio gravado
      (services/ai/engines/pronunciation.py, com o Whisper como medida
      heurística de inteligibilidade).

    A nota é calculada só no servidor; o cliente envia a transcrição e as
    respostas, nunca a nota (SECURITY CWE-602).
    """
    session = exam_session_get(user=user, session_id=session_id)
    if not session:
        raise ApplicationError("Exam session not found", extra={"status": 404})

    from ..ai.engines.speaking_scoring import (
        build_full_transcript,
        evaluate_speaking_holistic,
        max_speaking_score,
        total_score as speaking_text_total_score,
    )
    from ..ai.engines.pronunciation import evaluate_pronunciation

    answers = answers or {}
    labelled_transcript = (
        build_full_transcript(answers, level=session.level) if answers else transcript
    )

    try:
        text_evaluation = evaluate_speaking_holistic(
            level=session.level, full_transcript=labelled_transcript,
        )
        try:
            pronunciation_evaluation = evaluate_pronunciation(
                user_id=user.id, session_id=session.id, level=session.level,
            )
        finally:
            # O áudio serviu a única coisa que tinha para servir e sai do disco
            # já, mesmo que a avaliação acima tenha rebentado: guardá-lo depois
            # disto seria manter voz do aluno em disco sem nada que a
            # justifique. No `finally` e não a seguir, para uma falha na
            # análise não deixar os ficheiros para trás.
            exam_recordings_purge(user_id=user.id, session_id=session.id)
    except ScoringUnavailable as exc:
        raise _assessment_technical_failure(session, exc) from exc

    criteria = dict(text_evaluation)
    criteria["pronunciation"] = pronunciation_evaluation

    earned = (
        speaking_text_total_score(text_evaluation, session.level)
        + pronunciation_evaluation.get("score", 0)
    )
    # Nota máxima por nível: 20 no A1 e A2, 25 no B1 e B2, 30 no C1 e C2
    # (max_speaking_score).
    possible = max_speaking_score(session.level)
    score = round((earned / possible * 100), 1) if possible > 0 else 0.0

    # A mesma forma que o Writing grava — a entrada com os critérios sob
    # "criteria" —, para o painel do perfil ler os dois módulos da mesma
    # maneira. A chave de topo nomeia o que foi avaliado e não um número de
    # exercício: a avaliação é holística, sobre a transcrição do módulo inteiro,
    # e não exercício a exercício.
    feedback = {
        "speaking": {
            "exercise_type": "speaking_holistic",
            "criteria": criteria,
            "score": earned,
        }
    }

    session.speaking_transcript = transcript
    session.speaking_score = score
    session.speaking_feedback = feedback
    session.mic_available = True
    session.save()

    return {
        "session_id": session.id,
        "score": score,
        "correct": earned,
        "total": possible,
        "feedback": feedback,
    }


def exam_transcribe_speaking_answer(
    *, user, audio_file, session_id=None, question_key: str = "answer",
) -> str:
    """
    Transcreve no servidor (Whisper local,
    services/ai/engines/speech_to_text.py) um ficheiro de áudio gravado no
    browser com MediaRecorder, que funciona em todos os browsers modernos.
    Guarda também o áudio, encriptado, associado à sessão, para a avaliação da
    pronúncia — e só para isso: é apagado assim que a nota é calculada.
    """
    if not audio_file:
        raise ApplicationError("No audio file provided", extra={"status": 400})

    # O Whisper (via ffmpeg) precisa de um caminho de ficheiro, por isso o
    # áudio é gravado num ficheiro temporário.
    suffix = Path(audio_file.name).suffix or ".webm"
    tmp_path = None
    try:
        with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
            for chunk in audio_file.chunks():
                tmp.write(chunk)
            tmp_path = tmp.name

        # Import dentro da função: sem o Whisper instalado, só este endpoint
        # falha.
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

    # Guarda o áudio associado à sessão, encriptado (core/audio_encryption.py),
    # só para a nota de pronúncia: evaluate_pronunciation, em
    # exam_submit_speaking, decifra-o, dá a nota e manda-o apagar a seguir
    # (services/user/assessment_recordings.py). É um passo intermédio de uma
    # avaliação, não uma gravação do aluno: ele nunca o volta a ouvir e não
    # fica em disco depois do exame.
    if session_id:
        session = exam_session_get(user=user, session_id=session_id)
        if session:
            # audio_file.chunks() já leu o ficheiro para o temporário; seek(0)
            # volta ao início antes do read().
            audio_file.seek(0)
            from ...core.audio_encryption import encrypt_audio
            encrypted = encrypt_audio(audio_file.read())
            safe_key = "".join(c for c in str(question_key) if c.isalnum() or c in "-_") or "answer"
            default_storage.save(
                f"exam_recordings/{user.id}/{session_id}/{safe_key}{suffix}",
                ContentFile(encrypted),
            )

    return transcript


def exam_speaking_dialogue_turn(
    *, transcript: str, card_title: str = "", card_bullets: list | None = None, history: list | None = None,
) -> str:
    """
    Fala do bot no Speaking colaborativo (collaborative_task e
    illustrated_collaborative_task). Devolve o texto curto (1-2 frases) a
    mostrar no chat.

    Com `transcript`, é a reacção ao que o candidato disse sobre o cartão, com
    uma pergunta de seguimento.

    Sem `transcript`, é a **abertura da tarefa**: no guião da Cambridge é o
    interlocutor que a abre, e o candidato que fala primeiro está a adivinhar o
    que tem de fazer com o relógio da parte já a correr.
    """
    # Import dentro da função.
    from ..ai.engines.ollama_client import AngloBotService

    transcript = str(transcript or "").strip()
    card_bullets = card_bullets or []
    history = history or []

    bullets_text = ", ".join(str(b) for b in card_bullets) if card_bullets else ""
    card_text = (
        f'Discussion card: "{card_title}"'
        + (f" (aspects to consider: {bullets_text})" if bullets_text else "")
    )
    if transcript:
        user_query = (
            card_text
            + f'\n\nThe candidate just said: "{transcript}"\n\n'
            "React naturally as a conversation partner and ask ONE short "
            "follow-up question."
        )
    else:
        # A abertura não pode dar a resposta nem percorrer os aspectos do
        # cartão: é o candidato que os tem de trazer, e é sobre isso que ele é
        # avaliado.
        user_query = (
            card_text
            + "\n\nOpen this discussion as the candidate's partner: say in one "
            "sentence what the two of you have to decide together, and ask ONE "
            "short question to start. Do not answer it yourself and do not list "
            "the aspects on the card."
        )

    # Só os campos role e content do histórico enviado pelo cliente entram na
    # mensagem ao LLM.
    safe_history = [
        {"role": t.get("role"), "content": str(t.get("content", ""))}
        for t in history
        if isinstance(t, dict) and t.get("role") in ("user", "assistant")
    ]
    # O frontend envia o histórico já com esta resposta do candidato no fim; a
    # resposta vai ao modelo uma só vez, dentro de user_query.
    if safe_history and safe_history[-1]["role"] == "user" and safe_history[-1]["content"].strip() == transcript:
        safe_history = safe_history[:-1]

    result = AngloBotService.get_rag_response(
        user_query, safe_history, mode="speaking_dialogue",
    )

    if result.get("status") != "success":
        raise ApplicationError(
            result.get("answer", "Failed to generate response"), extra={"status": 500},
        )

    return result["answer"]


def exam_speaking_transition_get() -> dict:
    """
    Frase de transição curta entre perguntas do Interview e do Long Turn,
    pedida pelo frontend antes de mostrar a pergunta seguinte. Não depende da
    sessão.
    """
    from ..ai.engines.speaking_generation import generate_transition_phrase

    return {"phrase": generate_transition_phrase()}


def exam_speaking_long_turn_get(*, user, session_id) -> dict:
    """
    Escolhe 2 das N fotografias do Long Turn e gera as 2 perguntas, só a partir
    do tópico e das etiquetas das fotografias guardadas no exercício.

    O resultado é gerado uma vez por sessão e guardado em
    session.partial_answers["_long_turn_generated"] (o "_" evita colisões com
    as chaves de resposta "{part}-{número}"). Os pedidos seguintes, por exemplo
    depois de um refresh, devolvem as mesmas fotografias e perguntas.
    """
    from ..ai.engines.speaking_generation import generate_long_turn_prompt

    session = exam_session_get(user=user, session_id=session_id, status="in_progress")
    if not session:
        raise ApplicationError("Exam session not found", extra={"status": 400})

    cache_key = "_long_turn_generated"
    cached = (session.partial_answers or {}).get(cache_key)
    if cached:
        return cached

    linked_exam = session.speaking_exam
    exercise = (
        linked_exam.exercises.filter(exercise_type="long_turn").first()
        if linked_exam
        else None
    )
    if not exercise:
        raise ApplicationError("Long Turn exercise not found for this session", extra={"status": 400})

    cnt = exercise.content or {}
    topic = cnt.get("topic", "")
    photos = cnt.get("photos", [])
    # Etiquetas pela posição no array (A, B, C...), o mesmo critério do
    # frontend (exercises/speaking/LongTurn.tsx), nunca pelo nome do ficheiro.
    letters = [chr(65 + i) for i in range(len(photos))]

    result = generate_long_turn_prompt(topic=topic, photo_letters=letters)

    # photo_index (posição em "photos") vai ao lado da letra, para o frontend
    # não recalcular a correspondência.
    letter_to_index = {letter: idx for idx, letter in enumerate(letters)}
    result["selected_photo_indexes"] = [
        letter_to_index[letter] for letter in result["selected_photos"]
    ]

    existing = session.partial_answers or {}
    existing[cache_key] = result
    session.partial_answers = existing
    session.save(update_fields=["partial_answers"])

    return result


def exam_save_answers(
    *, user, session_id, answers: dict | None = None,
    current_exercise=None, current_module: str | None = None,
) -> dict:
    """
    Grava as respostas parciais e a posição actual da sessão (durante o exame e
    ao fechar a página).
    """
    answers = answers or {}
    session = exam_session_get(user=user, session_id=session_id, status="in_progress")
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


def exam_abandon(*, user, session_id, reason: str = "unknown") -> None:
    """
    Regista o abandono da sessão: mudança de separador, saída do fullscreen ou
    saída confirmada.
    """
    session = exam_session_get(user=user, session_id=session_id, status="in_progress")
    if not session:
        raise ApplicationError("Exam session not found", extra={"status": 404})

    session.status = "abandoned"
    session.abandoned_reason = reason
    session.save(update_fields=["status", "abandoned_reason"])
    # Uma tentativa abandonada a meio do Speaking deixa gravações que já nunca
    # vão ser avaliadas: saem aqui, senão ficavam em disco para sempre.
    exam_recordings_purge(user_id=user.id, session_id=session.id)


def exam_complete(*, user, session_id) -> dict:
    """
    Conclui o exame e calcula o resultado:
    - percentage(): média ponderada dos componentes, com os pesos do nível
      (ExamSession.component_scores e ExamSession.percentage);
    - cambridge_scale_score: a percentagem na escala Cambridge adaptada,
      ancorada no nível tentado (to_cambridge_scale);
    - nível certificado: determine_certified_level certifica o nível tentado
      ou, abaixo do limiar, um nível anterior;
    - progressão do currículo: só avança quando o candidato atinge o nível
      tentado (reached_target); um nível mais baixo fica só registado.

    Recusa concluir antes de os componentes exigidos pelo nível estarem
    pontuados: quatro no A1, A2 e B1, cinco do B2 para cima
    (ExamSession.is_fully_scored).
    """
    session = exam_session_get(user=user, session_id=session_id)
    if not session:
        raise ApplicationError("Exam session not found", extra={"status": 404})

    # Sem os componentes do nível pontuados (um módulo saltado ou um pedido
    # fora de ordem), recusa em vez de calcular uma percentagem parcial.
    if not session.is_fully_scored():
        raise ApplicationError(
            "Cannot complete exam before every component of the level has been scored",
            extra={"status": 400},
        )

    percentage = session.percentage()
    certified_level, reached_target = determine_certified_level(session.level, percentage)
    passed = certified_level is not None
    # A escala é sempre ancorada no nível tentado (session.level): a posição da
    # nota na janela desse exame decide se certifica o nível tentado ou o
    # anterior (models/exam/session.py).
    cambridge_scale_score = to_cambridge_scale(session.level, percentage)

    session.status = "completed"
    session.completed_at = timezone.now()
    session.passed = passed
    session.certified_level = certified_level
    session.unlocks_next_level = passed and reached_target
    session.save()

    # Rede de segurança: em condições normais as gravações já saíram quando o
    # Speaking foi avaliado. Isto apanha a tentativa em que isso não chegou a
    # acontecer (módulo pontuado por outro caminho, falha a meio) e é
    # idempotente, por isso não custa nada no caso normal.
    exam_recordings_purge(user_id=user.id, session_id=session.id)

    next_level_code = None

    level_test_entry = {
        "passed": passed,
        "percentage": percentage,
        "cambridge_scale_score": cambridge_scale_score,
        "certified_level": certified_level,
        "reached_target_level": reached_target,
        "completed_at": session.completed_at.isoformat(),
    }

    # Numa demonstração a tentativa fica registada mas o percurso não se mexe,
    # como no Progress Check (services/progress_check/progress_check.py): um
    # exame aberto fora de ordem pela flag "level_exam_unlocked" certificaria
    # um nível cujas unidades o aluno não fez, e subiria o tecto do roadmap por
    # cima delas. Quem decide é `session.demo`, posto quando a sessão foi
    # aberta, e não o estado actual da flag: desligá-la a meio não muda o fim
    # desta tentativa, e uma sessão aberta com a flag ligada num nível que já
    # estava completo conta como exame normal.
    if session.demo:
        # O `level_tests` é o registo de certificação por nível, e é dele que
        # saem o período de espera e o estado do cartão do exame: uma
        # demonstração não escreve lá, senão apagava por cima a entrada de uma
        # tentativa a sério do mesmo nível. A tentativa fica na ExamSession,
        # com a marca, e é por aí que aparece no histórico do perfil.
        pass
    elif passed and reached_target:
        # Atingiu o nível tentado: o currículo avança para o nível seguinte.
        current_level = CurriculumLevel.objects.filter(code=session.level).first()
        if current_level:
            next_level = CurriculumLevel.objects.filter(
                cefr_order__gt=current_level.cefr_order, active=True,
            ).order_by("cefr_order").first()

            if next_level:
                next_level_code = next_level.code
                progress = UserProgress.objects.filter(user=user, variant=session.variant).first()
                if progress:
                    first_unit = CurriculumUnit.objects.filter(
                        level=next_level, active=True,
                    ).order_by("order").first()

                    progress.current_level = next_level
                    # O tecto do roadmap sobe aqui e só aqui: é o exame que
                    # abre o nível seguinte. roadmap_get mostra os níveis até
                    # este (selectors/curriculum/curriculum.py), por isso sem
                    # esta linha o aluno ficava com o current_level no nível
                    # novo e o roadmap ainda a mostrar o antigo.
                    progress.current_roadmap_level = next_level.code
                    progress.level_tests = {
                        **progress.level_tests,
                        session.level: level_test_entry,
                    }
                    update_fields = ["current_level", "current_roadmap_level", "level_tests"]

                    if first_unit:
                        progress.current_unit = first_unit
                        # O código vai a par da chave estrangeira: é o
                        # current_unit_code que o roadmap e a elegibilidade do
                        # Progress Check lêem (models/user/user.py). Escrever
                        # só o current_unit deixava os dois a apontar para
                        # unidades diferentes.
                        progress.current_unit_code = first_unit.code
                        # Primeiro step de uma unidade nova.
                        progress.current_step_id = "lesson_intro"
                        update_fields.extend(["current_unit", "current_unit_code", "current_step_id"])

                    progress.save(update_fields=update_fields)
            else:
                # Nível máximo — C2 completo
                progress = UserProgress.objects.filter(user=user, variant=session.variant).first()
                if progress:
                    progress.level_tests = {
                        **progress.level_tests,
                        session.level: {**level_test_entry, "max_level": True},
                    }
                    progress.save(update_fields=["level_tests"])
    else:
        # Não certificou (passed=False) ou certificou um nível abaixo do
        # tentado (passed=True, reached_target=False): o currículo não avança,
        # mas o certificado fica registado.
        progress = UserProgress.objects.filter(user=user, variant=session.variant).first()
        if progress:
            progress.level_tests = {
                **progress.level_tests,
                session.level: level_test_entry,
            }
            progress.save(update_fields=["level_tests"])

    return {
        "passed": passed,
        "percentage": percentage,
        "cambridge_scale_score": cambridge_scale_score,
        "certified_level": certified_level,
        "reached_target_level": reached_target,
        "unlocks_next_level": passed and reached_target and next_level_code is not None,
        "next_level": next_level_code,
        # O resultado não traz o feedback (esse aparece só no perfil, via
        # exam_history_get); feedback_available só diz se existe.
        "feedback_available": any([
            session.listening_feedback, session.reading_feedback,
            session.use_of_english_feedback, session.writing_feedback,
            session.speaking_feedback,
        ]),
    }
