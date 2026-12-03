"""
api/selectors/analytics.py

KPIs agregados/de sistema — NÃO são para o utilizador comum ver (ver
views/analytics_dashboard.py, restrito a staff/admin). Três camadas, pedidas
explicitamente para serem o mais abrangentes possível:

  - Camada 2 — sistema no seu todo (utilizadores, distribuição de
    níveis, taxa de aprovação, onde as pessoas ficam presas, desempenho
    médio por componente do exame).
  - Camada 3 — validação técnica do motor IRT/CAT (SEM médio, nº médio
    de perguntas até convergir, distribuição de níveis finais do
    Placement Test) — só possível desde que PlacementAttempt passou a
    persistir isto (ver models/placement/placement.py).
  - Camada 4 — cobertura de conteúdo (unidades e steps com lições reais,
    steps no motor novo, exercícios do exame por nível/variante/módulo).
  - Lições com guião: steps começados e concluídos, acertos à 1.ª e o que os
    alunos mais falham, por step (LessonStepSession).
  - Moderação das conversas: avisos em vigor e bloqueios a decorrer. O âmbito é
    a conta inteira e não só o free talk.
  - Estudo (StudyDay): activos por semana, tempo por aluno activo e
    retenção por coorte; funil desde a conta criada; Practice (tentativas do
    banco); desistências do exame e do Progress Check.

As semanas vão de segunda a domingo, pela data local de cada aluno
(StudyDay.date). As regras de cálculo estão em funções puras em
selectors/analytics_rules.py, testadas sem BD.

Tudo aqui é leitura pura — agregação sobre dados já persistidos, sem
escrita nenhuma.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.db.models import Avg, Count, F, Min, Q
from django.utils import timezone

from ..models import (
    CurriculumLevel,
    CurriculumUnit,
    ExamSession,
    FreeTalkModeration,
    LearningAttempt,
    LessonStepContent,
    LessonStepSession,
    PlacementAttempt,
    PracticeExercise,
    ProgressCheckSession,
    StudyDay,
    UserProfile,
    UserProgress,
)
from ..models.exam.level_exam import ExamExercise
from ..models.lesson.lesson_content import LESSON_STEP_ORDER
from ..services.moderation.strikes import warnings_in_force
from .analytics_rules import (
    RETENTION_WEEKS,
    WEEKS_SHOWN,
    abandonment_row,
    cohort_retention,
    funnel_steps,
    week_start,
    weekly_activity,
)


# ─── CAMADA 2 — SISTEMA NO SEU TODO ─────────────────────────────────────────────

def learner_ids() -> set[int]:
    """
    Os alunos: contas fora da equipa (is_staff falso) com o onboarding
    terminado (UserProfile.onboarding_completed) — o mesmo critério do passo
    "Onboarding terminado" do funil. É a base dos Alunos, dos Activos, dos
    Novos, do estudo por semana e da retenção.
    """
    return set(
        UserProfile.objects.filter(onboarding_completed=True, user__is_staff=False).values_list("user_id", flat=True)
    )


def onboarding_dates(learners: set[int]) -> dict[int, date]:
    """
    O dia em que cada aluno terminou o onboarding. Não há marca própria: é o
    dia do primeiro UserProgress, criado no fim do onboarding (progress_init).
    """
    return {
        row["user_id"]: timezone.localtime(row["first"]).date()
        for row in UserProgress.objects.filter(user_id__in=learners).values("user_id").annotate(first=Min("created_at"))
        if row["first"]
    }


def user_counts_get(*, active_days: int = 30) -> dict:
    """
    Alunos (learner_ids), activos (tempo de estudo confirmado, StudyDay, nos
    últimos `active_days` dias) e novos (terminaram o onboarding nesses dias,
    onboarding_dates). As contas que não terminaram o onboarding estão no
    funil (funnel_get).
    """
    learners = learner_ids()
    cutoff = timezone.localdate() - timedelta(days=active_days)
    active = (
        StudyDay.objects.filter(user_id__in=learners, date__gte=cutoff, seconds__gt=0)
        .values("user_id").distinct().count()
    )
    new_users = sum(1 for day in onboarding_dates(learners).values() if day >= cutoff)
    return {"total_users": len(learners), "active_users": active, "new_users": new_users,
            "active_days_window": active_days}


def level_distribution_get() -> list[dict]:
    """
    Quantos alunos estão actualmente em cada nível CEFR
    (UserProgress.current_level), ordenado por cefr_order. `count` conta
    alunos diferentes (um aluno com progresso UK e US no mesmo nível conta
    uma vez); `uk` e `us` dizem em que variante estão.
    """
    rows = (
        UserProgress.objects
        .filter(current_level__isnull=False)
        .values("current_level__code", "current_level__cefr_order")
        .annotate(
            count=Count("user", distinct=True),
            uk=Count("user", filter=Q(variant="UK"), distinct=True),
            us=Count("user", filter=Q(variant="US"), distinct=True),
        )
        .order_by("current_level__cefr_order")
    )
    return [{"level": r["current_level__code"], "count": r["count"], "uk": r["uk"], "us": r["us"]}
            for r in rows]


def exam_pass_rate_get() -> dict:
    """
    Taxa de aprovação global e por nível PEDIDO (session.level) —
    "aprovação" aqui é "certificou pelo menos algum nível" (passed=True,
    inclui descidas de nível), distinto de "atingiu o
    nível pedido" (reached_target, mostrado à parte).
    """
    sessions = ExamSession.objects.filter(status="completed")
    total = sessions.count()
    if total == 0:
        return {"overall_pass_rate": None, "by_level": []}

    passed = sessions.filter(passed=True).count()
    reached_target = sessions.filter(passed=True, certified_level=F("level")).count()

    by_level = []
    for level_code in ("A1", "A2", "B1", "B2", "C1", "C2"):
        level_sessions = sessions.filter(level=level_code)
        level_total = level_sessions.count()
        if level_total == 0:
            continue
        level_passed = level_sessions.filter(passed=True).count()
        level_reached_target = level_sessions.filter(
            passed=True, certified_level=level_code,
        ).count()
        by_level.append({
            "level": level_code,
            "attempts": level_total,
            "pass_rate": round(level_passed / level_total * 100, 1),
            "reached_target_rate": round(level_reached_target / level_total * 100, 1),
        })

    return {
        "overall_attempts": total,
        "overall_pass_rate": round(passed / total * 100, 1),
        "overall_reached_target_rate": round(reached_target / total * 100, 1),
        "by_level": by_level,
    }


def stuck_points_get(*, min_attempts: int = 3) -> list[dict]:
    """
    Onde é que as pessoas ficam mais presas — unidades de currículo com
    a taxa de aprovação mais baixa no Progress Check, entre as que já
    têm pelo menos `min_attempts` tentativas (para não destacar uma
    unidade com 1 tentativa e 0% só por azar estatístico). Ordenado do
    pior para o melhor, top 10.
    """
    rows = (
        ProgressCheckSession.objects
        .filter(status="completed")
        .values("unit__code", "unit__title")
        .annotate(
            attempts=Count("id"),
            passed=Count("id", filter=Q(passed=True)),
        )
        .filter(attempts__gte=min_attempts)
    )

    result = []
    for r in rows:
        pass_rate = round(r["passed"] / r["attempts"] * 100, 1)
        result.append({
            "unit_code": r["unit__code"],
            "unit_title": r["unit__title"],
            "attempts": r["attempts"],
            "pass_rate": pass_rate,
        })

    result.sort(key=lambda x: x["pass_rate"])
    return result[:10]


def component_performance_get() -> list[dict]:
    """
    Média por componente do exame (Reading, Use of English, Writing,
    Listening, Speaking), **por nível**: cada média só usa as ExamSession
    concluídas desse nível em que o componente foi pontuado (None ignorado,
    como em ExamSession.percentage()). Um componente que o nível não tem fica
    None. Só os níveis com sessões concluídas.

    Returns:
        [{"level", "sessions", "reading", "use_of_english", "writing",
          "listening", "speaking"}]
    """
    rows = (
        ExamSession.objects.filter(status="completed")
        .values("level")
        .annotate(
            sessions=Count("id"),
            reading=Avg("reading_score"),
            use_of_english=Avg("use_of_english_score"),
            writing=Avg("writing_score"),
            listening=Avg("listening_score"),
            speaking=Avg("speaking_score"),
        )
    )
    order = {code: index for index, code in enumerate(("A1", "A2", "B1", "B2", "C1", "C2"))}
    result = []
    for row in sorted(rows, key=lambda r: order.get(r["level"], 99)):
        result.append({
            "level": row["level"], "sessions": row["sessions"],
            **{key: (round(row[key], 1) if row[key] is not None else None)
               for key in ("reading", "use_of_english", "writing", "listening", "speaking")},
        })
    return result


# ─── CAMADA 3 — VALIDAÇÃO TÉCNICA DO MOTOR IRT/CAT ──────────────────────────────

def placement_stats_get() -> dict:
    """
    Estatísticas do teste de nivelamento sobre PlacementAttempt: número de
    tentativas, médias do erro-padrão, da capacidade estimada e do número de
    perguntas, e a distribuição dos níveis atribuídos.

    Sem tentativas registadas, devolve zeros e None nas médias.
    """
    attempts = PlacementAttempt.objects.all()
    total = attempts.count()
    if total == 0:
        return {
            "total_attempts": 0,
            "avg_sem": None,
            "avg_theta": None,
            "avg_questions": None,
            "level_distribution": [],
        }

    aggregates = attempts.aggregate(
        avg_sem=Avg("sem"),
        avg_theta=Avg("theta"),
        avg_questions=Avg("total_questions"),
    )

    level_rows = (
        attempts.values("final_level")
        .annotate(count=Count("id"))
        .order_by("final_level")
    )

    return {
        "total_attempts": total,
        "avg_sem": round(aggregates["avg_sem"], 3) if aggregates["avg_sem"] is not None else None,
        "avg_theta": round(aggregates["avg_theta"], 3) if aggregates["avg_theta"] is not None else None,
        "avg_questions": round(aggregates["avg_questions"], 1) if aggregates["avg_questions"] is not None else None,
        "level_distribution": [
            {"level": r["final_level"], "count": r["count"]} for r in level_rows
        ],
    }


# ─── CAMADA 4 — COBERTURA DE CONTEÚDO ───────────────────────────────────────────

# Ordem dos steps de uma unidade (a das tabs da app): a ordem canónica do
# servidor, importada e não copiada
# (models/lesson/lesson_content.py:LESSON_STEP_ORDER).
STEP_ORDER = LESSON_STEP_ORDER


def curriculum_content_coverage_get() -> dict:
    """
    Unidades activas do currículo com lições reais, a partir do conteúdo
    carregado (LessonStepContent) e não de CurriculumUnit.data (que o
    load_lessons preenche sempre com a lista de steps — contava todas).
    `by_level`: por nível, as unidades, as que têm conteúdo, os steps
    carregados (contados na variante UK) e quantos já estão no motor novo
    (guião com "engine": 2).
    """
    units = CurriculumUnit.objects.filter(active=True)
    total = units.count()
    if total == 0:
        return {"total_units": 0, "units_with_content": 0, "coverage_pct": None, "by_level": []}

    contents = LessonStepContent.objects.filter(active=True, unit__active=True)
    with_content = units.filter(lesson_step_contents__active=True).distinct().count()

    by_level = []
    for level in CurriculumLevel.objects.filter(active=True).order_by("cefr_order"):
        level_units = units.filter(level=level)
        level_contents = contents.filter(unit__level=level, variant="UK")
        by_level.append({
            "level": level.code,
            "units": level_units.count(),
            "units_with_content": level_units.filter(lesson_step_contents__active=True).distinct().count(),
            "steps": level_contents.count(),
            "script_steps": level_contents.filter(content__engine=2).count(),
        })

    return {
        "total_units": total,
        "units_with_content": with_content,
        "coverage_pct": round(with_content / total * 100, 1),
        "by_level": by_level,
    }


def exam_content_coverage_get() -> list[dict]:
    """
    Quantos ExamExercise existem por nível/variante/módulo — para ver
    exactamente onde há (ou não há) conteúdo real do exame carregado,
    de forma consultável, não só por inspecção manual dos fixtures.
    """
    levels = [lvl.code for lvl in CurriculumLevel.objects.filter(active=True).order_by("cefr_order")]
    variants = ["UK", "US"]
    modules = ["listening", "reading_use_of_english", "writing", "speaking"]

    counts = {
        (row["level"], row["variant"], row["module"]): row["count"]
        for row in (
            ExamExercise.objects
            .values("level", "variant", "module")
            .annotate(count=Count("id"))
        )
    }

    result = []
    for level in levels:
        for variant in variants:
            for module in modules:
                result.append({
                    "level": level,
                    "variant": variant,
                    "module": module,
                    "exercise_count": counts.get((level, variant, module), 0),
                })
    return result


# ─── LIÇÕES COM GUIÃO ───────────────────────────────────────────────────────────

def lesson_activity_get(*, top_misses: int = 3) -> dict:
    """
    Actividade nas lições com guião (LessonStepSession): steps começados e
    concluídos, e por step (unidade + step, as duas variantes juntas) a taxa
    de conclusão, os acertos à 1.ª nos steps concluídos (state["scores"], o
    mesmo que o resumo do fim mostra ao aluno) e as respostas mais falhadas
    (state["misses"]) — para afinar o conteúdo.
    """
    sessions = LessonStepSession.objects.all()
    started = sessions.count()
    completed = sessions.filter(completed=True).count()
    summary = {
        "started": started,
        "completed": completed,
        "learners": sessions.values("user_id").distinct().count(),
        "completion_rate": round(completed / started * 100, 1) if started else None,
    }

    steps: dict[tuple, dict] = {}
    rows = sessions.values("unit__code", "unit__title", "step", "completed", "state__scores", "state__misses")
    for row in rows.iterator():
        key = (row["unit__code"], row["step"])
        entry = steps.setdefault(key, {
            "unit_code": row["unit__code"], "unit_title": row["unit__title"], "step": row["step"],
            "started": 0, "completed": 0, "correct": 0, "total": 0, "misses": Counter(),
        })
        entry["started"] += 1
        if not row["completed"]:
            continue
        entry["completed"] += 1
        for score in (row["state__scores"] or {}).values():
            entry["correct"] += int(score.get("correct", 0))
            entry["total"] += int(score.get("total", 0))
        for answers in (row["state__misses"] or {}).values():
            entry["misses"].update(answers)

    order = {step: index for index, step in enumerate(STEP_ORDER)}
    by_step = []
    for entry in sorted(steps.values(), key=lambda e: (e["unit_code"], order.get(e["step"], len(order)), e["step"])):
        by_step.append({
            "unit_code": entry["unit_code"],
            "unit_title": entry["unit_title"],
            "step": entry["step"],
            "started": entry["started"],
            "completed": entry["completed"],
            "completion_rate": round(entry["completed"] / entry["started"] * 100, 1),
            "first_try_rate": round(entry["correct"] / entry["total"] * 100, 1) if entry["total"] else None,
            # Sem o markdown do resumo ("Letter **g**: Italy" → "Letter g: Italy").
            "top_misses": [{"answer": answer.replace("*", ""), "count": count}
                           for answer, count in entry["misses"].most_common(top_misses)],
        })
    return {**summary, "by_step": by_step}


# ─── MODERAÇÃO DAS CONVERSAS ────────────────────────────────────────────────────

def moderation_stats_get() -> dict:
    """
    Alunos com avisos em vigor, alunos bloqueados neste instante e alunos com a
    marca da pergunta pelo significado de um palavrão.

    A moderação é da conta inteira e não só do free talk: os avisos somam-se em
    qualquer conversa (services/moderation/strikes.py).

    Os avisos em vigor contam-se em Python e não por consulta: a coluna guarda
    os momentos numa lista JSON e só é podada quando a conta volta a ofender,
    pelo que o comprimento da lista inclui avisos já expirados. A janela é a do
    strikes.py:warnings_in_force, para a regra viver num sítio só.
    """
    now = timezone.now()
    rows = FreeTalkModeration.objects.all()
    with_warnings = sum(
        1
        for stamps in rows.exclude(warnings=[]).values_list("warnings", flat=True)
        if warnings_in_force(stamps, now)
    )
    return {
        "users_with_warnings": with_warnings,
        "blocked_now": rows.filter(blocked_until__gt=now).count(),
        "meaning_asked": rows.filter(meaning_asked_at__isnull=False).count(),
    }


# ─── ESTUDO, FUNIL, PRACTICE E DESISTÊNCIAS ─────────────────────────────────────

def study_activity_get(*, today: date | None = None) -> dict:
    """Activos por semana, tempo por aluno activo e retenção por coorte (StudyDay), só dos alunos (learner_ids)."""
    today = today or timezone.localdate()
    learners = learner_ids()
    oldest = week_start(today) - timedelta(weeks=WEEKS_SHOWN + max(RETENTION_WEEKS))
    days = list(
        StudyDay.objects.filter(user_id__in=learners, date__gte=oldest, seconds__gt=0)
        .values_list("user_id", "date", "seconds")
    )
    studied: dict[int, set[date]] = defaultdict(set)
    for user_id, day, _seconds in days:
        studied[user_id].add(day)
    joined = onboarding_dates(learners)
    return {
        "weeks": weekly_activity(rows=days, today=today),
        "retention": cohort_retention(joined=joined, studied=studied, today=today),
    }


def funnel_get(*, days: int = 30) -> dict:
    """
    O funil de sempre e o das contas criadas nos últimos `days` dias: contas →
    email verificado → onboarding terminado → primeiro step concluído →
    primeira unidade concluída → primeiro exame de nível aprovado. Conta
    utilizadores diferentes; a equipa (is_staff) fica de fora.
    """
    users = get_user_model().objects.filter(is_staff=False)
    profiles = {p.user_id: p for p in UserProfile.objects.filter(user__in=users)}
    stepped: set[int] = set()
    united: set[int] = set()
    for user_id, steps, units in UserProgress.objects.filter(user__in=users).values_list(
        "user_id", "completed_steps", "completed_units",
    ):
        if steps:
            stepped.add(user_id)
        if units:
            united.add(user_id)
    passed = set(ExamSession.objects.filter(user__in=users, status="completed", passed=True)
                 .values_list("user_id", flat=True))
    since = timezone.now() - timedelta(days=days)

    def counts(ids: list[int]) -> dict[str, int]:
        """Contagem de cada passo do funil para um conjunto de utilizadores."""
        return {
            "accounts": len(ids),
            "email_verified": sum(1 for i in ids if getattr(profiles.get(i), "email_verified", False)),
            "onboarding": sum(1 for i in ids if getattr(profiles.get(i), "onboarding_completed", False)),
            "first_step": sum(1 for i in ids if i in stepped),
            "first_unit": sum(1 for i in ids if i in united),
            "first_exam": sum(1 for i in ids if i in passed),
        }

    all_ids = list(users.values_list("id", flat=True))
    recent_ids = list(users.filter(date_joined__gte=since).values_list("id", flat=True))
    return {"all_time": funnel_steps(counts(all_ids)), "recent": funnel_steps(counts(recent_ids)), "days": days}


def practice_activity_get(*, min_attempts: int = 3, top: int = 10) -> dict:
    """
    O Practice, pelas 1.ªs tentativas do banco (LearningAttempt "bank:<id>"):
    por skill, as tentativas, os alunos e os acertos à 1.ª; e os `top`
    exercícios com menos acertos à 1.ª entre os que têm pelo menos
    `min_attempts` tentativas.
    """
    rows = list(
        LearningAttempt.objects.filter(item_key__startswith="bank:")
        .values_list("user_id", "item_type", "item_key", "score", "max_score")
    )
    by_skill: dict[str, dict] = {}
    by_exercise: dict[int, list[int]] = defaultdict(lambda: [0, 0, 0])
    for user_id, skill, item_key, score, max_score in rows:
        entry = by_skill.setdefault(skill, {"skill": skill, "attempts": 0, "learners": set(), "score": 0, "max": 0})
        entry["attempts"] += 1
        entry["learners"].add(user_id)
        entry["score"] += score or 0
        entry["max"] += max_score or 0
        id_text = item_key[len("bank:"):]
        if id_text.isdigit() and max_score:
            totals = by_exercise[int(id_text)]
            totals[0] += score or 0
            totals[1] += max_score
            totals[2] += 1
    skills = [
        {"skill": e["skill"], "attempts": e["attempts"], "learners": len(e["learners"]),
         "first_try_rate": round(e["score"] / e["max"] * 100, 1) if e["max"] else None}
        for e in sorted(by_skill.values(), key=lambda e: e["skill"])
    ]
    worst_ids = sorted(
        (ex_id for ex_id, t in by_exercise.items() if t[2] >= min_attempts),
        key=lambda ex_id: by_exercise[ex_id][0] / by_exercise[ex_id][1],
    )[:top]
    exercises = {e.id: e for e in PracticeExercise.objects.filter(id__in=worst_ids).select_related("unit")}
    worst = []
    for ex_id in worst_ids:
        exercise = exercises.get(ex_id)
        if exercise is None:
            continue
        score, max_score, attempts = by_exercise[ex_id]
        worst.append({
            "unit_code": exercise.unit.code, "variant": exercise.variant, "skill": exercise.skill,
            "exercise_type": exercise.exercise_type, "topic": (exercise.content or {}).get("topic", ""),
            "attempts": attempts, "first_try_rate": round(score / max_score * 100, 1),
        })
    return {"skills": skills, "worst": worst, "min_attempts": min_attempts}


def assessment_abandonment_get() -> dict:
    """As desistências do exame (por nível) e do Progress Check (pelo nível da unidade)."""
    order = ("A1", "A2", "B1", "B2", "C1", "C2")

    def table(queryset, level_field: str) -> list[dict]:
        """Linhas de desistência por nível, para um conjunto de sessões."""
        # counts: por nível, o número de sessões em cada estado.
        counts: dict[str, dict[str, int]] = defaultdict(dict)
        for row in queryset.values(level_field, "status").annotate(n=Count("id")):
            counts[row[level_field]][row["status"]] = row["n"]
        return [abandonment_row(level, counts[level]) for level in order if level in counts]

    return {
        "exam": table(ExamSession.objects.all(), "level"),
        "progress_check": table(ProgressCheckSession.objects.all(), "unit__level__code"),
    }
