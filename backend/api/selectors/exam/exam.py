"""
api/selectors/exam/exam.py

Leitura pura para Progress Check e Exame de Nível.

MODULE_EXAM_FIELD e MODULE_DURATIONS são partilhadas com o frontend —
qualquer alteração aqui exige alteração espelhada em
frontend/src/lib/examDurations.ts (fonte única partilhada por
useExamFlow.ts e FinalExamCard.tsx).
"""
from __future__ import annotations

from datetime import timedelta

from django.utils import timezone

from ...models import ExamSession
from ...models.exam.level_exam import ExamExercise


# Nome do campo de ExamSession que liga cada módulo ao Exam gerado para a
# sessão. Usado para retomar o mesmo exame num pedido repetido.
MODULE_EXAM_FIELD: dict[str, str] = {
    "listening": "listening_exam",
    "reading_use_of_english": "reading_use_of_english_exam",
    "writing": "writing_exam",
    "speaking": "speaking_exam",
}

# Duração de cada módulo, em minutos, por nível. Esta tabela tem de ficar
# idêntica a MODULE_DURATIONS em frontend/src/lib/examDurations.ts: qualquer
# alteração feita aqui tem de ser feita lá também.
#
# Do B1 ao C2 os valores são os tempos publicados pela Cambridge para o exame
# correspondente (Preliminary, First, Advanced e Proficiency), minuto a minuto.
#
# Dois níveis fogem a isso:
#   A2 — o A2 Key tem Reading e Writing num papel único de 60 minutos; aqui são
#        dois módulos separados, 40 + 30, dez minutos acima do total oficial;
#   A1 — não há qualificação da Cambridge neste nível, e os quatro valores são
#        deste sistema. O Listening sai do áudio real: a duração de cada
#        gravação multiplicada pelas reproduções permitidas, mais o tempo de
#        resposta por pergunta.
MODULE_DURATIONS: dict[str, dict[str, int]] = {
    "listening":              {"A1": 30, "A2": 30, "B1": 30, "B2": 40, "C1": 40, "C2": 40},
    "reading_use_of_english": {"A1": 30, "A2": 40, "B1": 45, "B2": 75, "C1": 90, "C2": 90},
    "writing":                {"A1": 20, "A2": 30, "B1": 45, "B2": 80, "C1": 90, "C2": 90},
    # O Speaking tem três partes no B1-C2 — Interview, Long Turn e
    # Collaborative Task — e duas no A1/A2 — Interview e Picture Discussion
    # (SPEAKING_PARTS_BY_LEVEL em speaking_scoring.py, e
    # exam_speaking_long_turn_get/exam_speaking_dialogue_turn em
    # services/exam/exam.py). Os valores do B2, C1 e C2 são os tempos
    # publicados pela Cambridge, e os do A2 e B1 o topo dos intervalos
    # publicados (8-10 e 10-12). O tempo da Cambridge é por par de candidatos;
    # aqui o módulo tem um candidato só, por isso o mesmo número dá mais tempo
    # por candidato. A mesma nota está no frontend.
    "speaking":               {"A1": 10, "A2": 10, "B1": 12, "B2": 14, "C1": 15, "C2": 16},
}


def exam_session_get(*, user, session_id, status: str | None = None) -> ExamSession | None:
    """Lookup comum de ExamSession por id+user, com filtro opcional de status."""
    qs = ExamSession.objects.filter(id=session_id, user=user)
    if status:
        qs = qs.filter(status=status)
    return qs.first()


def exam_recent_session_get(*, user, level: str) -> ExamSession | None:
    """
    Sessão mais recente do utilizador para este nível, nos últimos 7 dias.

    Usada tanto pelo cooldown em exam_start como por
    exam_availability_check, e **sem** filtrar por status, de propósito. Uma
    sessão presa em "in_progress" (nunca chegou a ser marcada
    "abandoned" — aba fechada antes de o pedido de cancelamento, que vai com
    `keepalive` (hooks/chat/assessment/useAssessmentGuard.ts), chegar ao
    servidor; falha de rede a meio de um módulo; crash do browser) conta para
    o bloqueio de uma tentativa por semana, como qualquer outra sessão
    recente, independentemente do estado em que ficou.

    Sessões no estado "technical_failure" (marcadas pelo serviço quando a
    correcção automática não está disponível, ou pela acção de admin
    ExamSessionAdmin.mark_technical_failure) são a única excepção: não contam
    para o período de espera, o que permite uma nova tentativa sem esperar os
    sete dias, mantendo o registo da sessão.
    """
    # one_week_ago: início da janela do período de espera.
    one_week_ago = timezone.now() - timedelta(days=7)
    return (
        ExamSession.objects
        .filter(user=user, level=level, created_at__gte=one_week_ago)
        .exclude(status="technical_failure")
        .order_by("-created_at")
        .first()
    )


def exam_exclude_numbers_build(
    *, user, level: str, variant: str, module: str,
) -> tuple[dict[int, list[int]], dict[int, int]]:
    """
    Constrói:
      - exclude: {part: [numbers já vistos]} — histórico completo, usado
        pelo ExamManager.generate() para preferir sempre algo nunca visto.
      - avoid_immediate_repeat: {part: number da tentativa MAIS RECENTE} —
        garante que nunca se repete exactamente a mesma opção duas
        tentativas seguidas, mesmo quando o pool tem de ser reposto por
        já estar todo visto.
    """
    field = MODULE_EXAM_FIELD.get(module)
    if not field:
        return {}, {}

    exclude: dict[int, list[int]] = {}
    avoid_immediate_repeat: dict[int, int] = {}
    past_sessions = (
        ExamSession.objects
        .filter(user=user, level=level, variant=variant)
        .exclude(**{f"{field}__isnull": True})
        .select_related(field)
        .order_by("-created_at")
    )
    for sess in past_sessions:
        exam = getattr(sess, field, None)
        if not exam:
            continue
        for ex in exam.exercises.all():
            exclude.setdefault(ex.part, []).append(ex.number)
            # Percorremos por ordem decrescente de created_at — a PRIMEIRA
            # vez que um part aparece é sempre a tentativa mais recente.
            # Não sobrescrever depois disso.
            avoid_immediate_repeat.setdefault(ex.part, ex.number)
    return exclude, avoid_immediate_repeat


def exam_levels_available(*, variant: str) -> set[str]:
    """
    Níveis com exame nesta variante: os que têm exercícios (ExamExercise)
    **activos** nos quatro módulos (ExamExercise.MODULE_CHOICES). Um nível sem
    exame não mostra o card do exame no roadmap (no lugar dele, "em
    construção") e o exame não começa (services/exam/exam.py:exam_start).

    O `active=True` é a mesma condição que o ExamManager.generate() aplica ao
    sortear a prova, e tem de ser a mesma: um nível cujos exercícios de um
    módulo estejam todos desactivados passava por aqui — o card abria e o URL
    abria — e o sorteio não encontrava nada, criando um Exam com zero
    exercícios. O módulo abria sem nada para responder e, pior, era pontuado:
    sem exercícios o `exam_score_module` grava 0 no componente, e o
    `is_fully_scored` dá a prova por completa com um zero que o candidato não
    teve como evitar.

    É o mesmo que o `units_with_progress_check`
    (selectors/curriculum/curriculum.py) já fazia do lado do Progress Check.
    """
    modules = {choice for choice, _label in ExamExercise.MODULE_CHOICES}
    by_level: dict[str, set[str]] = {}
    for level, module in (
        ExamExercise.objects
        .filter(variant=variant.upper(), active=True)
        .values_list("level", "module").distinct()
    ):
        by_level.setdefault(str(level).upper(), set()).add(module)
    return {level for level, found in by_level.items() if modules <= found}


def exam_availability_check(*, user, level: str) -> dict:
    """
    Verifica se o utilizador pode fazer o exame de nível (cooldown 7 dias).

    A feature flag "exam_cooldown_bypassed" dispensa o período de espera, e é
    lida aqui pela mesma razão por que services/exam/exam.py a lê no arranque:
    esta função é o que diz ao roadmap se o cartão está disponível, e sem ela o
    cartão ficava bloqueado com a flag ligada.
    """
    from ..system.feature_flags import get_feature_flags
    if get_feature_flags().get("exam_cooldown_bypassed", False):
        return {"available": True}

    recent = exam_recent_session_get(user=user, level=level)
    if recent:
        next_available = recent.created_at + timedelta(days=7)
        return {
            "available": False,
            "next_available": next_available.isoformat(),
            "last_attempt": recent.created_at.isoformat(),
            "last_status": recent.status,
        }
    return {"available": True}


def exam_state_get(*, user, session_id) -> dict | None:
    """Estado actual de uma sessão em curso — usado para retoma após refresh."""
    session = exam_session_get(user=user, session_id=session_id, status="in_progress")
    if not session:
        return None

    time_remaining = None
    if session.module_started_at:
        level_durations = MODULE_DURATIONS.get(session.current_module, {})
        duration_minutes = level_durations.get(session.level, 40)
        elapsed = (timezone.now() - session.module_started_at).total_seconds()
        time_remaining = max(0, duration_minutes * 60 - int(elapsed))

    return {
        "session_id": session.id,
        "level": session.level,
        "variant": session.variant,
        "current_module": session.current_module,
        "current_exercise": session.current_exercise,
        "partial_answers": session.partial_answers,
        "time_remaining": time_remaining,
        "status": session.status,
    }


def exam_module_info_get(*, level: str, variant: str, module: str) -> dict:
    """
    Duração e número de partes de um módulo, para a mensagem de regras que é
    mostrada antes de o exame começar.

    Não cria ExamSession nem consulta o período de espera: lê a duração de
    MODULE_DURATIONS e conta quantos valores distintos de "part" existem em
    ExamExercise para este nível, variante e módulo.

    Nº de partes aqui é uma contagem estável (todos os ExamExercise activos
    do módulo, agrupados por "part") — é o mesmo valor que
    len(set(ex.part for ex in exercises)) daria depois de gerado o Exam
    real via exam_start, porque ExamManager.generate() escolhe sempre
    exactamente 1 exercício por "part" existente (ver models/exam/level_exam.py:
    ExamManager.generate). Não depende de nenhuma selecção aleatória.
    """
    duration_minutes = MODULE_DURATIONS.get(module, {}).get(level, 40)
    num_parts = (
        ExamExercise.objects.filter(
            level=level, variant=variant, module=module, active=True,
        )
        .values_list("part", flat=True)
        .distinct()
        .count()
    )
    return {
        "level": level,
        "variant": variant,
        "module": module,
        "duration_minutes": duration_minutes,
        "num_parts": num_parts,
    }


def exam_history_get(*, user) -> list[dict]:
    """
    Histórico de exames de nível concluídos do aluno, do mais recente para o
    mais antigo.

    Cada entrada traz o nível tentado e o certificado, a percentagem, a
    pontuação na escala, as notas por componente e o feedback de cada módulo,
    lidos da própria ExamSession.

    `demo` diz que a tentativa só existe por a flag "level_exam_unlocked" ter
    dispensado a regra das unidades concluídas: ficou registada, mas não
    certificou nível nenhum nem mexeu no percurso.
    """
    from ...models import ExamSession
    from ...models.exam.session import to_cambridge_scale

    sessions = (
        ExamSession.objects
        .filter(user=user, status="completed")
        .order_by("-completed_at")
    )

    result = []
    for session in sessions:
        percentage = session.percentage()
        # A pontuação na escala é sempre ancorada no nível tentado
        # (session.level), nunca no certificado.
        result.append({
            "session_id": session.id,
            "level": session.level,
            "variant": session.variant,
            "certified_level": session.certified_level,
            "passed": session.passed,
            "demo": session.demo,
            "percentage": percentage,
            "cambridge_scale_score": to_cambridge_scale(session.level, percentage),
            "component_scores": session.component_scores(),
            "completed_at": session.completed_at.isoformat() if session.completed_at else None,
            # Feedback por módulo, em padrões temáticos de erro
            # (services/ai/engines/pattern_feedback.py); não inclui a correcção
            # pergunta a pergunta.
            "feedback": {
                "listening": session.listening_feedback,
                "reading": session.reading_feedback,
                "use_of_english": session.use_of_english_feedback,
                "writing": session.writing_feedback,
                "speaking": session.speaking_feedback,
            },
        })
    return result


def progress_check_history_get(*, user) -> list[dict]:
    """
    Histórico de Progress Checks concluídos do aluno, do mais recente para o
    mais antigo, com o título da unidade além do código.
    """
    from ...models import ProgressCheckSession

    sessions = (
        ProgressCheckSession.objects
        .filter(user=user, status="completed")
        .select_related("unit")
        .order_by("-completed_at")
    )

    return [
        {
            "session_id": session.id,
            "unit_code": session.unit.code,
            "unit_title": session.unit.title,
            "variant": session.variant,
            "score": session.score,
            "passed": session.passed,
            "completed_at": session.completed_at.isoformat() if session.completed_at else None,
            # True se a tentativa foi aberta fora de ordem pela feature flag
            # "progress_check_unlocked": não conta para o percurso e o
            # histórico identifica-a como demonstração.
            "demo": session.demo,
            # Só o texto qualitativo por padrão ("pattern_feedback"); a lista
            # de certo/errado por pergunta ("objective") fica de fora deste
            # resumo.
            "feedback": {
                "listening": (session.listening_feedback or {}).get("pattern_feedback", {}),
                "reading_use_of_english": (session.reading_use_of_english_feedback or {}).get("pattern_feedback", {}),
                "writing": session.writing_feedback,
                "speaking": session.speaking_feedback,
            },
        }
        for session in sessions
    ]
