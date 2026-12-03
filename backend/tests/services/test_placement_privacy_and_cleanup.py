"""
tests/services/test_placement_privacy_and_cleanup.py

O anonimato do registo de um teste de nivelamento concluído
(models/placement/placement.py:PlacementAttempt), o comando de retenção de
dados pessoais (management/commands/flush_personal_data.py) e o fim do teste
pelo relógio (services/placement/placement_session.py:placement_time_up).

Com base de dados real (Postgres, via pytest-django).
"""
import pytest

from api.models import PlacementAttempt

# ─── O REGISTO DO TESTE É ANÓNIMO ─────────────────────────────────────────────

@pytest.mark.django_db
class PlacementAttemptAnonymityTests:
    """O anonimato do registo de um teste de nivelamento."""
    def test_modelo_nao_tem_campo_user(self):
        """
        O modelo não tem campo de utilizador: o registo serve os KPIs
        agregados, e nenhum ecrã mostra a um aluno o seu histórico de
        nivelamento.
        """
        field_names = [f.name for f in PlacementAttempt._meta.get_fields()]
        assert "user" not in field_names

    def test_criar_um_registo_nao_precisa_de_utilizador(self):
        """Um registo cria-se só com o resultado, sem indicar de quem é."""
        attempt = PlacementAttempt.objects.create(
            final_level="B2", theta=0.5, sem=0.4,
            ci_low="B1", ci_high="B2",
            total_questions=20, correct_count=14,
        )
        assert attempt.pk is not None
        assert attempt.final_level == "B2"


# ─── RETENÇÃO DE DADOS PESSOAIS ───────────────────────────────────────────────

@pytest.mark.django_db
class FlushPersonalDataCommandTests:
    """O comando de retenção de dados pessoais."""
    def test_corre_sem_rebentar(self):
        """
        O comando corre de ponta a ponta sem levantar excepção, o que é o que
        uma tarefa diária precisa de garantir.
        """
        from django.core.management import call_command

        call_command("flush_personal_data")

    def test_apaga_password_reset_tokens_expirados_ou_usados(
        self, verified_user,
    ):
        """
        Apaga os tokens de reposição de password fora do prazo e os já usados; um token ainda válido fica.
        """
        from datetime import timedelta

        from django.core.management import call_command
        from django.utils import timezone

        from api.models import PasswordResetToken

        expired = PasswordResetToken.objects.create(
            user=verified_user, token="expired-token",
        )
        PasswordResetToken.objects.filter(pk=expired.pk).update(
            created_at=timezone.now() - timedelta(minutes=31),
        )

        used = PasswordResetToken.objects.create(
            user=verified_user, token="used-token", used=True,
        )

        still_valid = PasswordResetToken.objects.create(
            user=verified_user, token="valid-token",
        )

        call_command("flush_personal_data")

        remaining = set(
            PasswordResetToken.objects.values_list("token", flat=True),
        )
        assert expired.token not in remaining
        assert used.token not in remaining
        assert still_valid.token in remaining

    def test_dry_run_nao_apaga_nada(self, verified_user):
        """Com --dry-run, um token que seria apagado continua na base de dados."""
        from django.core.management import call_command

        from api.models import PasswordResetToken

        PasswordResetToken.objects.create(
            user=verified_user, token="used-token", used=True,
        )

        call_command("flush_personal_data", "--dry-run")

        assert PasswordResetToken.objects.filter(token="used-token").exists()

    def test_limpa_o_segredo_totp_de_uma_activacao_abandonada(self, verified_user):
        """
        O segredo de quem começou a activação e desistiu é limpo; o de uma
        conta com a verificação activa fica.

        O two_factor_setup_start grava o segredo ao mostrar o QR code, e
        desistir — saltar o passo, cancelar, ou fechar o separador — não chama
        o servidor. Sem esta limpeza, o segredo ficava para sempre numa conta
        que entra só com a password.
        """
        from django.contrib.auth.models import User
        from django.core.management import call_command

        from api.models import UserProfile

        abandonada = verified_user.profile
        abandonada.two_factor_enabled = False
        abandonada.totp_secret = "ABANDONADOABANDONADO"
        abandonada.save(update_fields=["two_factor_enabled", "totp_secret"])

        outra = User.objects.create_user(
            username="comdoispassos", email="comdoispassos@teste.pt", password="x",
        )
        protegida, _ = UserProfile.objects.get_or_create(user=outra)
        protegida.two_factor_enabled = True
        protegida.totp_secret = "PROTEGIDAPROTEGIDA00"
        protegida.save(update_fields=["two_factor_enabled", "totp_secret"])

        call_command("flush_personal_data")

        abandonada.refresh_from_db()
        protegida.refresh_from_db()
        assert abandonada.totp_secret == ""
        assert protegida.totp_secret == "PROTEGIDAPROTEGIDA00"

    def test_dry_run_nao_limpa_o_segredo_totp(self, verified_user):
        """Com --dry-run, o segredo de uma activação abandonada fica como está."""
        from django.core.management import call_command

        profile = verified_user.profile
        profile.two_factor_enabled = False
        profile.totp_secret = "ABANDONADOABANDONADO"
        profile.save(update_fields=["two_factor_enabled", "totp_secret"])

        call_command("flush_personal_data", "--dry-run")

        profile.refresh_from_db()
        assert profile.totp_secret == "ABANDONADOABANDONADO"


# ─── FIM DO TESTE PELO RELÓGIO ────────────────────────────────────────────────

@pytest.mark.django_db
class PlacementTimeUpTests:
    """
    O fim do teste pelo relógio.

    Quando o cronómetro chega a zero, o browser chama
    /api/placement/time-up/, e o teste é classificado e registado pelo mesmo
    caminho de um teste que acaba sozinho.
    """

    @staticmethod
    def _session_with_answers():
        """Uma sessão em curso, com respostas suficientes para classificar."""
        from api.services.placement.placement_engine import PlacementState
        from api.services.placement.placement_session import _session_set

        state = PlacementState()
        state.theta = 0.4
        for index in range(6):
            state.responses.append({
                "question_id": index + 1, "difficulty": 0.0, "discrimination": 1.0,
                "guessing": 0.25, "correct": index % 2 == 0,
            })
            state.recent_log.append({"level": "B1", "skill": "grammar", "correct": index % 2 == 0})
        _session_set(state.session_id, state)
        return state

    def test_grava_a_tentativa_e_devolve_o_nivel(self):
        """
        O fim pelo relógio classifica o teste, devolve o nível e o número de perguntas respondidas, e grava um
        registo com esse mesmo nível.
        """
        from api.services.placement.placement_session import placement_time_up

        state = self._session_with_answers()
        before = PlacementAttempt.objects.count()
        result = placement_time_up(session_id=state.session_id)
        assert result["recorded"] is True and result["completed"] is True
        assert result["estimated_level"]
        assert result["total_questions"] == 6
        assert PlacementAttempt.objects.count() == before + 1
        attempt = PlacementAttempt.objects.order_by("-id").first()
        # O nível registado é o mesmo que é devolvido ao candidato.
        assert attempt.final_level == result["estimated_level"]
        assert attempt.total_questions == 6

    def test_a_sessao_e_fechada_e_a_segunda_chamada_nao_grava_nada(self):
        """
        A sessão é fechada; uma segunda chamada devolve o teste como concluído sem gravar outro registo.
        """
        from api.services.placement.placement_session import _session_get, placement_time_up

        state = self._session_with_answers()
        placement_time_up(session_id=state.session_id)
        assert _session_get(state.session_id) is None
        before = PlacementAttempt.objects.count()
        second = placement_time_up(session_id=state.session_id)
        assert second == {"completed": True, "recorded": False}
        assert PlacementAttempt.objects.count() == before

    def test_sessao_desconhecida_ou_vazia_nao_grava_nada(self):
        """
        Um identificador vazio, um identificador que não existe e uma sessão sem respostas nenhumas não geram
        registo.
        """
        from api.services.placement.placement_engine import PlacementState
        from api.services.placement.placement_session import _session_set, placement_time_up

        before = PlacementAttempt.objects.count()
        assert placement_time_up(session_id="")["recorded"] is False
        assert placement_time_up(session_id="nao-existe")["recorded"] is False
        # Uma sessão aberta e sem nenhuma resposta não dá tentativa nenhuma:
        # não há respostas com que classificar.
        empty = PlacementState()
        _session_set(empty.session_id, empty)
        assert placement_time_up(session_id=empty.session_id)["recorded"] is False
        assert PlacementAttempt.objects.count() == before

    def test_a_tentativa_continua_anonima(self):
        """O registo gravado pelo fim do relógio também não tem utilizador associado."""
        from api.services.placement.placement_session import placement_time_up

        state = self._session_with_answers()
        placement_time_up(session_id=state.session_id)
        attempt = PlacementAttempt.objects.order_by("-id").first()
        assert not hasattr(attempt, "user")
