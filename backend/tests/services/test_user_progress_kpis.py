"""
tests/services/test_user_progress_kpis.py

Testes das métricas do perfil: a sequência de dias (record_daily_activity), o
relógio de estudo (services/user/study_time.py) e a sequência mostrada
(effective_streak) -- BD real (Postgres, via pytest-django). As regras puras
do relógio têm testes sem BD em test_study_time.py.
"""
from datetime import timedelta

import pytest
from django.utils import timezone

from api.models import StudyDay, UserProfile
from api.selectors.user.progress import effective_streak
from api.services.user.study_time import MAX_PING_SECONDS, study_ping
from api.services.user.user_progress import record_daily_activity

# ---------------------------------------------------------------------------
# 1. STREAK — record_daily_activity
# ---------------------------------------------------------------------------

@pytest.mark.django_db
class RecordDailyActivityTests:
    """O registo da actividade diária e a sequência de dias."""
    def test_primeira_actividade_comeca_streak_em_1(self, verified_user, progress):
        """A primeira actividade põe a sequência actual e o recorde a 1 e grava a data de hoje."""
        record_daily_activity(user=verified_user)
        progress.refresh_from_db()
        assert progress.current_streak == 1
        assert progress.longest_streak == 1
        assert progress.last_activity_date == timezone.now().date()

    def test_chamada_repetida_no_mesmo_dia_e_idempotente(self, verified_user, progress):
        """Várias chamadas no mesmo dia contam como um só dia."""
        record_daily_activity(user=verified_user)
        record_daily_activity(user=verified_user)
        record_daily_activity(user=verified_user)
        progress.refresh_from_db()
        assert progress.current_streak == 1

    def test_dia_consecutivo_incrementa_o_streak(self, verified_user, progress):
        """
        Actividade no dia seguinte ao último soma um à sequência e, sendo a maior até agora, ao recorde.
        """
        yesterday = timezone.now().date() - timedelta(days=1)
        progress.last_activity_date = yesterday
        progress.current_streak = 3
        progress.longest_streak = 3
        progress.save()

        record_daily_activity(user=verified_user)
        progress.refresh_from_db()
        assert progress.current_streak == 4
        assert progress.longest_streak == 4

    def test_hiato_reinicia_o_streak_mas_preserva_o_recorde(self, verified_user, progress):
        """
        Um hiato põe a sequência actual a 1, mas o recorde mantém o valor mais
        alto já alcançado.
        """
        long_ago = timezone.now().date() - timedelta(days=10)
        progress.last_activity_date = long_ago
        progress.current_streak = 15
        progress.longest_streak = 15
        progress.save()

        record_daily_activity(user=verified_user)
        progress.refresh_from_db()
        assert progress.current_streak == 1
        assert progress.longest_streak == 15  # recorde preservado

    def test_sem_userprogress_nao_rebenta(self, verified_user):
        """Um utilizador sem UserProgress não provoca excepção."""
        record_daily_activity(user=verified_user)  # sem fixture "progress"


# ---------------------------------------------------------------------------
# 2. RELÓGIO DE ESTUDO — study_ping
# ---------------------------------------------------------------------------

@pytest.mark.django_db
class StudyPingTests:
    """O relógio de estudo gravado na base de dados."""
    def test_primeiro_envio_soma_o_que_o_browser_confirmou(self, verified_user, progress):
        """
        O primeiro envio soma os segundos anunciados pelo browser e grava a hora do último estudo.
        """
        result = study_ping(user=verified_user, seconds=30)
        progress.refresh_from_db()
        assert result["credited"] == 30
        assert progress.total_study_seconds == 30
        assert progress.last_study_at is not None

    def test_nunca_soma_mais_do_que_o_tempo_real_desde_o_ultimo(self, verified_user, progress):
        """Um envio nunca soma mais do que o tempo decorrido desde o envio anterior."""
        progress.last_study_at = timezone.now() - timedelta(seconds=10)
        progress.save()
        result = study_ping(user=verified_user, seconds=30)
        assert result["credited"] <= 11

    def test_dois_separadores_nao_contam_a_dobrar(self, verified_user, progress):
        """Dois envios seguidos de 30 s: o segundo só soma o tempo desde o primeiro."""
        study_ping(user=verified_user, seconds=30)
        second = study_ping(user=verified_user, seconds=30)
        assert second["credited"] <= 1

    def test_tecto_por_envio(self, verified_user, progress):
        """
        Mesmo com muito tempo decorrido e muitos segundos anunciados, um envio soma no máximo o tecto por envio.
        """
        progress.last_study_at = timezone.now() - timedelta(hours=2)
        progress.save()
        result = study_ping(user=verified_user, seconds=3600)
        assert result["credited"] == MAX_PING_SECONDS

    def test_zero_segundos_nao_regista_o_dia(self, verified_user, progress):
        """Um envio de zero segundos não marca o dia como estudado nem cria o registo do dia."""
        study_ping(user=verified_user, seconds=0)
        progress.refresh_from_db()
        assert progress.last_activity_date is None
        assert not StudyDay.objects.filter(user=verified_user).exists()

    def test_soma_no_dia_local_e_regista_a_sequencia(self, verified_user, progress):
        """
        O fuso enviado fica gravado no perfil, os segundos somam no dia local e na edição activa, e o dia
        conta para a sequência.
        """
        study_ping(user=verified_user, seconds=40, tz_name="Europe/Lisbon")
        profile = UserProfile.objects.get(user=verified_user)
        assert profile.timezone == "Europe/Lisbon"
        day = StudyDay.objects.get(user=verified_user, variant=progress.variant)
        assert day.seconds == 40
        progress.refresh_from_db()
        assert progress.current_streak == 1

    def test_fuso_invalido_e_ignorado(self, verified_user, progress):
        """Um fuso desconhecido não é gravado no perfil."""
        study_ping(user=verified_user, seconds=20, tz_name="Marte/Olympus")
        assert UserProfile.objects.get(user=verified_user).timezone == ""


# ---------------------------------------------------------------------------
# 3. SEQUÊNCIA MOSTRADA — effective_streak
# ---------------------------------------------------------------------------

@pytest.mark.django_db
class EffectiveStreakTests:
    """A sequência de dias mostrada ao aluno."""
    def test_ontem_mantem_a_sequencia(self, verified_user, progress):
        """Com a última actividade ontem, a sequência gravada continua a ser mostrada."""
        progress.current_streak = 5
        progress.last_activity_date = timezone.now().date() - timedelta(days=1)
        assert effective_streak(progress=progress) == 5

    def test_anteontem_mostra_zero(self, verified_user, progress):
        """Com a última actividade há dois dias ou mais, mostra-se zero."""
        progress.current_streak = 5
        progress.last_activity_date = timezone.now().date() - timedelta(days=2)
        assert effective_streak(progress=progress) == 0

    def test_sem_actividade_mostra_zero(self, verified_user, progress):
        """Sem nenhuma actividade registada, mostra-se zero."""
        progress.current_streak = 0
        progress.last_activity_date = None
        assert effective_streak(progress=progress) == 0
