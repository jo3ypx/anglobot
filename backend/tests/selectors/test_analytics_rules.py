"""
tests/selectors/test_analytics_rules.py

Regras de cálculo do painel Analytics (selectors/analytics_rules.py), sem BD:
a semana, os activos e o tempo por semana, a retenção por coorte, o funil e as
desistências.
"""
from datetime import date, timedelta

from api.selectors.analytics_rules import (
    abandonment_row,
    cohort_retention,
    funnel_steps,
    week_start,
    weekly_activity,
)

TODAY = date(2026, 9, 22)  # uma terça-feira
MONDAY = date(2026, 9, 21)


class WeekStartTests:
    """O início da semana a que uma data pertence."""
    def test_a_semana_comeca_a_segunda(self):
        """
        Qualquer dia da semana, incluindo a própria segunda e o domingo, devolve a segunda-feira dessa semana.
        """
        assert week_start(TODAY) == MONDAY
        assert week_start(MONDAY) == MONDAY
        assert week_start(date(2026, 9, 27)) == MONDAY  # domingo


class WeeklyActivityTests:
    """Os activos e o tempo de estudo por semana."""
    def test_activos_mediana_e_media_por_semana(self):
        """
        Cada semana traz os alunos activos e a mediana e a média dos minutos; os dias do mesmo aluno somam-se,
        quem estudou menos de um minuto não conta como activo, e os dias caem na semana a que pertencem.
        """
        rows = [
            (1, MONDAY, 600), (1, TODAY, 600),      # 20 min
            (2, TODAY, 1800),                        # 30 min
            (3, TODAY, 30),                          # menos de 1 minuto: não conta
            (4, MONDAY - timedelta(days=3), 1200),   # semana anterior
        ]
        weeks = weekly_activity(rows=rows, today=TODAY, weeks=2)
        assert [w["week"] for w in weeks] == ["2026-09-14", "2026-09-21"]
        assert weeks[1] == {"week": "2026-09-21", "active": 2, "median_minutes": 25.0, "mean_minutes": 25.0}
        assert weeks[0]["active"] == 1 and weeks[0]["median_minutes"] == 20.0

    def test_semana_vazia(self):
        """Uma semana sem actividade nenhuma tem zero activos e nem mediana nem média."""
        assert weekly_activity(rows=[], today=TODAY, weeks=1) == [
            {"week": "2026-09-21", "active": 0, "median_minutes": None, "mean_minutes": None},
        ]


class CohortRetentionTests:
    """A retenção por coorte de inscrição."""
    def test_percentagem_que_volta_e_semanas_por_acabar(self):
        """
        Cada coorte traz quantos alunos a compõem e a percentagem que voltou a estudar em cada semana
        seguinte; uma semana que ainda não acabou não tem percentagem.
        """
        cohort_week = MONDAY - timedelta(weeks=3)  # 31 de agosto
        joined = {1: cohort_week, 2: cohort_week + timedelta(days=2)}
        studied = {1: {cohort_week + timedelta(weeks=1)}, 2: {cohort_week + timedelta(weeks=2, days=1)}}
        rows = cohort_retention(joined=joined, studied=studied, today=TODAY, cohorts=4)
        row = next(r for r in rows if r["week"] == cohort_week.isoformat())
        assert row["learners"] == 2
        assert row["week_1"] == 50.0 and row["week_2"] == 50.0
        assert row["week_4"] is None  # a semana 4 ainda não acabou

    def test_coorte_sem_alunos(self):
        """Uma coorte sem alunos tem zero e nenhuma percentagem."""
        rows = cohort_retention(joined={}, studied={}, today=TODAY, cohorts=1)
        assert rows == [{"week": "2026-09-21", "learners": 0, "week_1": None, "week_2": None, "week_4": None}]


class FunnelStepsTests:
    """O funil do onboarding."""
    def test_percentagem_sobre_as_contas_criadas(self):
        """Cada passo do funil é uma percentagem das contas criadas, que valem 100%."""
        steps = funnel_steps({"accounts": 10, "email_verified": 8, "onboarding": 5, "first_step": 4,
                              "first_unit": 1, "first_exam": 0})
        assert [s["percent"] for s in steps] == [100.0, 80.0, 50.0, 40.0, 10.0, 0.0]

    def test_sem_contas(self):
        """Sem contas criadas, nenhum passo tem percentagem."""
        assert all(s["percent"] is None for s in funnel_steps({}))


class AbandonmentRowTests:
    """A linha de desistências de um nível."""
    def test_taxa_sem_as_em_curso_nem_as_de_falha_tecnica(self):
        """
        As iniciadas contam tudo, mas a taxa de desistência só divide as abandonadas pelas concluídas mais as
        abandonadas: as em curso e as de falha técnica ficam de fora.
        """
        row = abandonment_row("B1", {"completed": 6, "abandoned": 2, "in_progress": 1, "technical_failure": 1})
        assert row == {"label": "B1", "started": 10, "completed": 6, "abandoned": 2, "technical_failure": 1,
                       "abandon_rate": 25.0}

    def test_so_em_curso_nao_tem_taxa(self):
        """Um nível só com sessões em curso não tem taxa de desistência."""
        assert abandonment_row("A1", {"in_progress": 2})["abandon_rate"] is None
