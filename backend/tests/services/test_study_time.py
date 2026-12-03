"""
tests/services/test_study_time.py

Regras puras do relógio de estudo (services/user/study_time.py), sem BD: o
fuso válido, o dia local e os segundos a somar de cada envio.
"""
from datetime import datetime, timezone as dt_timezone
from types import SimpleNamespace
from unittest import mock

from api.services.user.study_time import MAX_PING_SECONDS, credited_seconds, local_today, valid_timezone


class ValidTimezoneTests:
    """A validação do fuso horário enviado pelo browser."""
    def test_aceita_nome_iana(self):
        """Um nome de fuso IANA conhecido é aceite tal como veio."""
        assert valid_timezone("America/Sao_Paulo") == "America/Sao_Paulo"

    def test_recusa_nome_desconhecido_vazio_ou_comprido(self):
        """
        Um nome desconhecido, vazio ou comprido demais dá string vazia, e o dia passa a ser contado em UTC.
        """
        assert valid_timezone("Marte/Olympus") == ""
        assert valid_timezone("") == ""
        assert valid_timezone("x" * 65) == ""


class LocalTodayTests:
    """O dia local do aluno."""
    def test_meia_noite_utc_ainda_e_ontem_em_sao_paulo(self):
        """
        Logo depois da meia-noite UTC, o dia local de São Paulo ainda é o dia anterior; sem fuso, ou sem
        progresso, vale o dia em UTC.
        """
        now = datetime(2026, 9, 22, 1, 30, tzinfo=dt_timezone.utc)
        with mock.patch("api.services.user.study_time.timezone.now", return_value=now):
            assert str(local_today(SimpleNamespace(timezone="America/Sao_Paulo"))) == "2026-09-21"
            assert str(local_today(SimpleNamespace(timezone=""))) == "2026-09-22"
            assert str(local_today(None)) == "2026-09-22"


class CreditedSecondsTests:
    """Os segundos que cada envio do relógio soma ao estudo do dia."""
    def test_sem_envio_anterior_soma_o_confirmado(self):
        """Sem envio anterior com que comparar, somam-se os segundos anunciados pelo browser."""
        assert credited_seconds(seconds=30, elapsed=None) == 30

    def test_limitado_ao_tempo_real(self):
        """
        Nunca se soma mais do que o tempo decorrido desde o envio anterior, arredondado por defeito.
        """
        assert credited_seconds(seconds=30, elapsed=12.7) == 12

    def test_tecto_por_envio(self):
        """
        Há um tecto de segundos por envio, que vale mesmo quando o tempo decorrido também é enorme.
        """
        assert credited_seconds(seconds=10_000, elapsed=None) == MAX_PING_SECONDS
        assert credited_seconds(seconds=10_000, elapsed=10_000) == MAX_PING_SECONDS

    def test_negativos_dao_zero(self):
        """Segundos ou tempo decorrido negativos não somam nada."""
        assert credited_seconds(seconds=-5, elapsed=None) == 0
        assert credited_seconds(seconds=30, elapsed=-3) == 0
