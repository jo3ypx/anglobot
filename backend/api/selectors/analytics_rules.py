"""
api/selectors/analytics_rules.py

As regras de cálculo do painel Analytics, em funções puras (sem BD nem
Django), para se poderem testar à parte (tests/selectors/test_analytics_rules.py).
Quem lê a BD e as chama é selectors/analytics.py.

As semanas vão de segunda a domingo, pela data local de cada aluno.
"""
from __future__ import annotations

from collections import defaultdict
from datetime import date, timedelta
from statistics import mean, median


# Um aluno é activo numa semana com pelo menos este tempo confirmado.
ACTIVE_WEEK_SECONDS = 60
WEEKS_SHOWN = 8
RETENTION_WEEKS = (1, 2, 4)


def week_start(day: date) -> date:
    """A segunda-feira da semana de `day`."""
    return day - timedelta(days=day.weekday())


def weekly_activity(*, rows: list[tuple[int, date, int]], today: date, weeks: int = WEEKS_SHOWN) -> list[dict]:
    """
    Por semana (as `weeks` últimas, a mais antiga primeiro): os alunos activos
    (pelo menos ACTIVE_WEEK_SECONDS) e a mediana e a média dos minutos de cada
    aluno activo.

    Args:
        rows: (user_id, dia local, segundos), um por StudyDay.
    """
    first = week_start(today) - timedelta(weeks=weeks - 1)
    per_week: dict[date, dict[int, int]] = defaultdict(lambda: defaultdict(int))
    for user_id, day, seconds in rows:
        start = week_start(day)
        if start >= first:
            per_week[start][user_id] += seconds
    result = []
    for index in range(weeks):
        start = first + timedelta(weeks=index)
        minutes = [total / 60 for total in per_week[start].values() if total >= ACTIVE_WEEK_SECONDS]
        result.append({
            "week": start.isoformat(),
            "active": len(minutes),
            "median_minutes": round(median(minutes), 1) if minutes else None,
            "mean_minutes": round(mean(minutes), 1) if minutes else None,
        })
    return result


def cohort_retention(
    *, joined: dict[int, date], studied: dict[int, set[date]], today: date,
    cohorts: int = WEEKS_SHOWN, offsets: tuple[int, ...] = RETENTION_WEEKS,
) -> list[dict]:
    """
    Por coorte semanal (os alunos que terminaram o onboarding nessa semana; as
    `cohorts` últimas, a mais recente primeiro): quantos são e a percentagem
    que estudou na semana 1, 2 e 4 depois. Uma semana que ainda não acabou fica
    None.

    Args:
        joined: user_id → dia em que terminou o onboarding.
        studied: user_id → dias locais com tempo confirmado.
    """
    this_week = week_start(today)
    by_cohort: dict[date, list[int]] = defaultdict(list)
    for user_id, day in joined.items():
        by_cohort[week_start(day)].append(user_id)
    result = []
    for index in range(cohorts):
        start = this_week - timedelta(weeks=index)
        members = by_cohort.get(start, [])
        row = {"week": start.isoformat(), "learners": len(members)}
        for offset in offsets:
            target = start + timedelta(weeks=offset)
            if target + timedelta(days=6) >= today or not members:
                row[f"week_{offset}"] = None
                continue
            came_back = sum(
                1 for user_id in members
                if any(week_start(day) == target for day in studied.get(user_id, ()))
            )
            row[f"week_{offset}"] = round(came_back / len(members) * 100, 1)
        result.append(row)
    return result


# Os passos do funil do onboarding, pela ordem por que o aluno os percorre,
# com o rótulo que o painel mostra.
FUNNEL_STEPS = (
    ("accounts", "Accounts created"),
    ("email_verified", "Email verified"),
    ("onboarding", "Onboarding finished"),
    ("first_step", "First step completed"),
    ("first_unit", "First unit completed"),
    ("first_exam", "First level exam passed"),
)


def funnel_steps(counts: dict[str, int]) -> list[dict]:
    """Os passos do funil, cada um com o número e a percentagem sobre as contas criadas."""
    base = counts.get("accounts", 0)
    return [
        {"key": key, "label": label, "count": counts.get(key, 0),
         "percent": round(counts.get(key, 0) / base * 100, 1) if base else None}
        for key, label in FUNNEL_STEPS
    ]


def abandonment_row(label: str, statuses: dict[str, int]) -> dict:
    """
    Uma linha de desistências: começadas, concluídas, abandonadas, com falha
    técnica e a taxa de abandono — abandonadas sobre as começadas, sem as em
    curso nem as de falha técnica.
    """
    started = sum(statuses.values())
    abandoned = statuses.get("abandoned", 0)
    technical = statuses.get("technical_failure", 0)
    base = started - statuses.get("in_progress", 0) - technical
    return {
        "label": label, "started": started, "completed": statuses.get("completed", 0),
        "abandoned": abandoned, "technical_failure": technical,
        "abandon_rate": round(abandoned / base * 100, 1) if base > 0 else None,
    }
