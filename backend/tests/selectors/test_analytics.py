"""
tests/selectors/test_analytics.py

Os KPIs agregados do painel de analytics (selectors/analytics.py), com base de
dados real (Postgres, via pytest-django): as contagens de utilizadores e de
estudo, o funil e as desistências, a distribuição por nível, as taxas do exame,
os pontos onde os alunos ficam presos, o desempenho por componente, as
estatísticas do nivelamento, a cobertura de conteúdo, a actividade nas lições e
a moderação das conversas.
"""
from datetime import timedelta

import pytest
from django.utils import timezone

from api.models import (
    CurriculumLevel,
    CurriculumUnit,
    ExamSession,
    FreeTalkModeration,
    LessonStepContent,
    LessonStepSession,
    PlacementAttempt,
    ProgressCheckSession,
    UserProgress,
)

# ─── O SISTEMA NO SEU TODO ────────────────────────────────────────────────────

@pytest.mark.django_db
class Camada2SystemMetricsTests:
    """Os indicadores do sistema no seu todo."""
    def test_user_counts_get(self, onboarded_user, progress):
        """
        As contagens de alunos: o total, os activos (que ainda não têm tempo de estudo) e os novos.
        """
        from api.selectors.analytics import user_counts_get

        result = user_counts_get()
        assert result["total_users"] == 1
        assert result["active_users"] == 0  # ainda sem tempo de estudo registado
        assert result["new_users"] == 1  # o onboarding foi concluído agora

    def test_activos_contam_pelo_tempo_de_estudo(self, onboarded_user, progress):
        """Um aluno passa a contar como activo quando tem tempo de estudo registado."""
        from django.utils import timezone

        from api.models import StudyDay
        from api.selectors.analytics import user_counts_get

        StudyDay.objects.create(user=onboarded_user, variant="UK", date=timezone.localdate(), seconds=120)
        assert user_counts_get()["active_users"] == 1

    def test_a_equipa_e_o_onboarding_por_terminar_nao_contam(self, verified_user, progress, superuser):
        """
        Quem não terminou o onboarding e quem é da equipa não entram nas contagens nem no estudo por semana.
        """
        from django.utils import timezone

        from api.models import StudyDay
        from api.selectors.analytics import study_activity_get, user_counts_get

        # Um tem progresso mas não terminou o onboarding; o outro é da equipa.
        UserProgress.objects.create(user=superuser, variant="UK", current_roadmap_level="A1")
        for user in (verified_user, superuser):
            StudyDay.objects.create(user=user, variant="UK", date=timezone.localdate(), seconds=600)
        assert user_counts_get() == {"total_users": 0, "active_users": 0, "new_users": 0, "active_days_window": 30}
        assert study_activity_get()["weeks"][-1]["active"] == 0

    def test_funil_e_desistencias(self, verified_user, progress):
        """
        O funil conta cada passo do percurso, e a linha de desistências de um nível traz as iniciadas, as
        concluídas, as abandonadas e a taxa.
        """
        from api.selectors.analytics import assessment_abandonment_get, funnel_get

        ExamSession.objects.create(user=verified_user, level="B1", variant="UK", status="abandoned")
        ExamSession.objects.create(user=verified_user, level="B1", variant="UK", status="completed", passed=True,
                                   certified_level="B1")
        funnel = {row["key"]: row["count"] for row in funnel_get()["all_time"]}
        assert funnel["accounts"] == 1 and funnel["email_verified"] == 1 and funnel["first_exam"] == 1
        exam = assessment_abandonment_get()["exam"]
        assert exam == [{"label": "B1", "started": 2, "completed": 1, "abandoned": 1, "technical_failure": 0,
                         "abandon_rate": 50.0}]

    def test_level_distribution_get(self, verified_user, progress):
        """A distribuição por nível traz o número de alunos e a repartição pelas duas edições."""
        from api.selectors.analytics import level_distribution_get

        level = CurriculumLevel.objects.create(code="B1", title="Intermediate", cefr_order=3)
        progress.current_level = level
        progress.save()

        result = level_distribution_get()
        assert {"level": "B1", "count": 1, "uk": 1, "us": 0} in result

    def test_level_distribution_conta_alunos_e_nao_variantes(self, verified_user, progress):
        """
        Um aluno com progresso nas duas edições do mesmo nível conta uma só vez no total, e uma em cada edição.
        """
        from api.selectors.analytics import level_distribution_get

        level = CurriculumLevel.objects.create(code="B1", title="Intermediate", cefr_order=3)
        progress.current_level = level
        progress.save()
        UserProgress.objects.create(user=verified_user, variant="US", current_roadmap_level="B1", current_level=level)

        assert level_distribution_get() == [{"level": "B1", "count": 1, "uk": 1, "us": 1}]

    def test_exam_pass_rate_get_sem_dados(self):
        """Sem sessões de exame, não há taxa de aprovação."""
        from api.selectors.analytics import exam_pass_rate_get

        result = exam_pass_rate_get()
        assert result["overall_pass_rate"] is None

    def test_exam_pass_rate_get_distingue_aprovar_de_atingir_o_alvo(self, verified_user):
        """
        Aprovar algum nível e atingir o nível pedido são taxas diferentes: uma
        sessão que desceu de nível conta para a primeira e não para a segunda.
        """
        from api.selectors.analytics import exam_pass_rate_get

        ExamSession.objects.create(
            user=verified_user, level="C2", variant="UK", status="completed",
            certified_level="B2", passed=True,  # desceu um nível
        )
        ExamSession.objects.create(
            user=verified_user, level="B1", variant="UK", status="completed",
            certified_level="B1", passed=True,  # atingiu o nível pedido
        )

        result = exam_pass_rate_get()
        assert result["overall_attempts"] == 2
        assert result["overall_pass_rate"] == 100.0
        assert result["overall_reached_target_rate"] == 50.0

    def test_stuck_points_get_ignora_unidades_com_poucas_tentativas(
        self, verified_user, curriculum_unit,
    ):
        """
        Uma unidade com menos tentativas do que o mínimo não aparece nos pontos onde os alunos ficam presos.
        """
        from api.selectors.analytics import stuck_points_get

        ProgressCheckSession.objects.create(
            user=verified_user, unit=curriculum_unit, variant="UK",
            status="completed", passed=False,
        )
        # Uma só tentativa, abaixo do mínimo por omissão.
        result = stuck_points_get()
        assert result == []

    def test_stuck_points_get_com_tentativas_suficientes(
        self, verified_user, curriculum_unit,
    ):
        """Com tentativas suficientes, a unidade aparece com a sua taxa de aprovação."""
        from api.selectors.analytics import stuck_points_get

        for passed in (False, False, True):
            ProgressCheckSession.objects.create(
                user=verified_user, unit=curriculum_unit, variant="UK",
                status="completed", passed=passed,
            )

        result = stuck_points_get(min_attempts=3)
        assert len(result) == 1
        assert result[0]["unit_code"] == "a1-u1"
        assert result[0]["pass_rate"] == pytest.approx(33.3, abs=0.1)

    def test_component_performance_get(self, verified_user):
        """
        O desempenho por componente é agrupado por nível, e um componente nunca pontuado fica sem valor.
        """
        from api.selectors.analytics import component_performance_get

        ExamSession.objects.create(
            user=verified_user, level="B1", variant="UK", status="completed",
            reading_score=80.0, writing_score=60.0,
        )

        ExamSession.objects.create(
            user=verified_user, level="C1", variant="UK", status="completed", reading_score=40.0,
        )
        result = component_performance_get()
        # As notas de cada nível não se misturam com as de outro.
        assert [row["level"] for row in result] == ["B1", "C1"]
        assert result[0]["reading"] == 80.0 and result[0]["writing"] == 60.0
        assert result[0]["speaking"] is None  # este componente nunca foi pontuado
        assert result[1]["reading"] == 40.0


# ─── TESTE DE NIVELAMENTO ─────────────────────────────────────────────────────

@pytest.mark.django_db
class Camada3PlacementStatsTests:
    """As estatísticas do teste de nivelamento."""
    def test_sem_tentativas(self):
        """Sem tentativas de nivelamento, não há total nem erro padrão médio."""
        from api.selectors.analytics import placement_stats_get

        result = placement_stats_get()
        assert result["total_attempts"] == 0
        assert result["avg_sem"] is None

    def test_com_tentativas(self):
        """
        Com tentativas registadas, saem o total, a distribuição por nível e o erro padrão médio.
        """
        from api.selectors.analytics import placement_stats_get

        PlacementAttempt.objects.create(
            final_level="B1", theta=0.2, sem=0.5,
            ci_low="A2", ci_high="B1", total_questions=18, correct_count=12,
        )
        PlacementAttempt.objects.create(
            final_level="B1", theta=0.4, sem=0.3,
            ci_low="B1", ci_high="B2", total_questions=22, correct_count=16,
        )

        result = placement_stats_get()
        assert result["total_attempts"] == 2
        assert result["avg_sem"] == pytest.approx(0.4, abs=0.01)
        assert {"level": "B1", "count": 2} in result["level_distribution"]


# ---------------------------------------------------------------------------
# 5. KPIs AGREGADOS — Camada 4 (cobertura de conteúdo)
# ---------------------------------------------------------------------------

@pytest.mark.django_db
class Camada4ContentCoverageTests:
    """A cobertura do conteúdo carregado."""
    def test_curriculum_content_coverage_get(self):
        """
        A cobertura conta as unidades que têm conteúdo carregado, não as que têm a lista de steps escrita, e
        separada por nível distingue os steps com guião dos restantes.
        """
        from api.selectors.analytics import curriculum_content_coverage_get

        level = CurriculumLevel.objects.create(code="A1", title="Beginner", cefr_order=1)
        with_lessons = CurriculumUnit.objects.create(
            level=level, code="a1-u1", title="With content", order=1, data={"steps": ["lesson_intro"]},
        )
        CurriculumUnit.objects.create(
            level=level, code="a1-u2", title="Only the step list", order=2, data={"steps": ["lesson_intro"]},
        )
        LessonStepContent.objects.create(unit=with_lessons, variant="UK", step="lesson_intro",
                                         content={"engine": 2, "blocks": []})
        LessonStepContent.objects.create(unit=with_lessons, variant="UK", step="vocabulary", content={"words": []})
        LessonStepContent.objects.create(unit=with_lessons, variant="US", step="lesson_intro",
                                         content={"engine": 2, "blocks": []})

        result = curriculum_content_coverage_get()
        assert result["total_units"] == 2
        assert result["units_with_content"] == 1
        assert result["coverage_pct"] == 50.0
        assert result["by_level"] == [
            {"level": "A1", "units": 2, "units_with_content": 1, "steps": 2, "script_steps": 1},
        ]

    def test_exam_content_coverage_get_mostra_combinacoes_vazias(self):
        """
        A cobertura do exame mostra todas as combinações de nível, edição e módulo, mesmo as que não têm
        exercício nenhum.
        """
        from api.selectors.analytics import exam_content_coverage_get

        CurriculumLevel.objects.create(code="A1", title="Beginner", cefr_order=1)

        result = exam_content_coverage_get()
        # Sem nenhum exercício criado, todas as combinações saem a zero.
        assert len(result) > 0
        assert all(row["exercise_count"] == 0 for row in result)


# ─── LIÇÕES E MODERAÇÃO ───────────────────────────────────────────────────────

@pytest.mark.django_db
class LessonsAndModerationTests:
    """A actividade nas lições e a moderação do free talk."""
    def test_lesson_activity_get(self, verified_user):
        """
        A actividade nas lições traz as sessões iniciadas e concluídas, os alunos distintos, a taxa de
        conclusão e, por step, a taxa de acerto à primeira e os erros mais frequentes, com a formatação
        retirada.
        """
        from api.selectors.analytics import lesson_activity_get

        level = CurriculumLevel.objects.create(code="A1", title="Beginner", cefr_order=1)
        unit = CurriculumUnit.objects.create(level=level, code="A1_U1", title="Hello!", order=1)
        LessonStepSession.objects.create(
            user=verified_user, unit=unit, variant="UK", step="vocabulary", completed=True,
            state={"scores": {"map": {"correct": 3, "total": 4}}, "misses": {"map": ["Letter **g**: Italy"]}},
        )
        LessonStepSession.objects.create(user=verified_user, unit=unit, variant="US", step="vocabulary", state={})

        result = lesson_activity_get()
        assert (result["started"], result["completed"], result["learners"]) == (2, 1, 1)
        assert result["completion_rate"] == 50.0
        assert result["by_step"] == [{
            "unit_code": "A1_U1", "unit_title": "Hello!", "step": "vocabulary", "started": 2, "completed": 1,
            "completion_rate": 50.0, "first_try_rate": 75.0,
            "top_misses": [{"answer": "Letter g: Italy", "count": 1}],
        }]

    def test_lesson_activity_get_sem_dados(self):
        """Sem sessões de lição, tudo fica a zero e sem taxa de conclusão."""
        from api.selectors.analytics import lesson_activity_get

        assert lesson_activity_get() == {
            "started": 0, "completed": 0, "learners": 0, "completion_rate": None, "by_step": []}

    def test_moderation_stats_get(self, verified_user):
        """
        As estatísticas de moderação contam os alunos com avisos válidos, os bloqueados neste momento e os que
        perguntaram o significado de um palavrão.
        """
        from api.selectors.analytics import moderation_stats_get

        FreeTalkModeration.objects.create(
            user=verified_user, warnings=[timezone.now().isoformat()],
            blocked_until=timezone.now() + timedelta(hours=1),
        )
        assert moderation_stats_get() == {"users_with_warnings": 1, "blocked_now": 1, "meaning_asked": 0}

    def test_moderation_stats_get_nao_conta_avisos_expirados(self, verified_user):
        """
        Um aviso com mais de 24 horas não está em vigor e não entra na contagem,
        apesar de a coluna o manter: a lista só é podada quando a conta volta a
        ofender, pelo que o comprimento dela não serve de contagem.
        """
        from api.selectors.analytics import moderation_stats_get

        FreeTalkModeration.objects.create(
            user=verified_user,
            warnings=[(timezone.now() - timedelta(hours=25)).isoformat()],
        )
        assert moderation_stats_get()["users_with_warnings"] == 0

    def test_moderation_stats_get_conta_a_conta_uma_vez_com_um_aviso_valido(self, verified_user):
        """
        Com um aviso expirado e outro dentro das 24 horas, a conta entra uma vez:
        a contagem é de alunos e não de avisos.
        """
        from api.selectors.analytics import moderation_stats_get

        now = timezone.now()
        FreeTalkModeration.objects.create(
            user=verified_user,
            warnings=[
                (now - timedelta(hours=30)).isoformat(),
                (now - timedelta(hours=2)).isoformat(),
            ],
        )
        assert moderation_stats_get()["users_with_warnings"] == 1
