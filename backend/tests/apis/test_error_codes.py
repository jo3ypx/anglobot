"""
tests/apis/test_error_codes.py

Códigos das respostas de erro da API (api/core/exception_handlers.py): o
formato {message, code, extra}, os códigos das ApplicationError de conta,
2FA e período de espera das avaliações, os das respostas dadas directamente
pelas views (CAPTCHA, parâmetros em falta) e os códigos de validação por
campo (extra.field_codes). O frontend escolhe o texto a
mostrar a partir destes códigos (frontend/src/lib/apiErrors.ts).
"""
from datetime import timedelta
from unittest.mock import patch

import pytest
from django.contrib.auth.models import User
from django.utils import timezone
from freezegun import freeze_time

from api.services.account.totp import generate_totp_secret


def _mock_hcaptcha(ok: bool):
    """Substitui a verificação do hCaptcha nas views de conta pelo resultado dado."""
    return patch("api.views.account.auth.verify_hcaptcha", return_value=ok)


def _mock_register_throttle_ok():
    """Desliga o limite de pedidos do registo."""
    return patch("api.views.account.auth.RegisterThrottle.allow_request", return_value=True)


def _assert_error(resp, status: int, code: str) -> None:
    """Confirma o estado HTTP, o formato {message, code, extra} e o código da resposta."""
    assert resp.status_code == status
    assert set(resp.data) == {"message", "code", "extra"}
    assert resp.data["code"] == code


def _register(api_client, **overrides):
    """Regista uma conta com os dados por omissão e as alterações dadas, sem limite de pedidos."""
    payload = {
        "email": "codigos@anglobot.pt",
        "password": "Teste@1234!",
        "confirm_password": "Teste@1234!",
        "hcaptcha_token": "test",
        "terms_accepted": True,
    }
    payload.update(overrides)
    with _mock_register_throttle_ok():
        return api_client.post("/api/auth/register/", payload, format="json")


@pytest.mark.django_db
class ValidationCodeTests:

    """Os códigos de validação por campo devolvidos em `extra.field_codes`."""
    def test_passwords_diferentes_devolvem_password_mismatch(self, api_client):
        """Passwords diferentes dão `password_mismatch` no campo de confirmação."""
        with _mock_hcaptcha(True):
            resp = _register(api_client, confirm_password="Diferente@1234!")
        _assert_error(resp, 400, "validation_error")
        assert resp.data["extra"]["field_codes"]["confirm_password"] == ["password_mismatch"]

    def test_password_comum_devolve_password_too_common(self, api_client):
        """Uma password comum dá `password_too_common`."""
        with _mock_hcaptcha(True):
            resp = _register(api_client, password="password123", confirm_password="password123")
        _assert_error(resp, 400, "validation_error")
        assert "password_too_common" in resp.data["extra"]["field_codes"]["password"]

    def test_password_so_numeros_devolve_password_entirely_numeric(self, api_client):
        """Uma password só de dígitos dá `password_entirely_numeric`."""
        with _mock_hcaptcha(True):
            resp = _register(api_client, password="84736291058", confirm_password="84736291058")
        _assert_error(resp, 400, "validation_error")
        assert "password_entirely_numeric" in resp.data["extra"]["field_codes"]["password"]

    def test_password_com_palavra_do_contexto_devolve_password_context_word(self, api_client):
        """Uma password com uma palavra do contexto dá `password_context_word`."""
        with _mock_hcaptcha(True):
            resp = _register(api_client, password="english2024x", confirm_password="english2024x")
        _assert_error(resp, 400, "validation_error")
        assert resp.data["extra"]["field_codes"]["password"] == ["password_context_word"]

    def test_password_longa_devolve_max_length(self, api_client):
        """Uma password com mais de 128 caracteres dá `max_length`."""
        longa = "x" * 129
        with _mock_hcaptcha(True):
            resp = _register(api_client, password=longa, confirm_password=longa)
        _assert_error(resp, 400, "validation_error")
        assert resp.data["extra"]["field_codes"]["password"] == ["max_length"]

    def test_password_mantem_os_espacos(self, api_client):
        """A password é guardada exactamente como chega, com os espaços das pontas."""
        com_espacos = "  chuva janela  "
        with _mock_hcaptcha(True):
            resp = _register(
                api_client, email="espacos@teste.pt",
                password=com_espacos, confirm_password=com_espacos,
            )
        assert resp.status_code == 201
        user = User.objects.get(email="espacos@teste.pt")
        assert user.check_password(com_espacos)
        assert not user.check_password(com_espacos.strip())

    def test_termos_por_aceitar_devolvem_terms_not_accepted(self, api_client):
        """Registar sem aceitar os termos dá `terms_not_accepted`."""
        with _mock_hcaptcha(True):
            resp = _register(api_client, terms_accepted=False)
        _assert_error(resp, 400, "validation_error")
        assert resp.data["extra"]["field_codes"]["terms_accepted"] == ["terms_not_accepted"]


@pytest.mark.django_db
class AuthCodeTests:

    """Os códigos das respostas de registo, entrada, verificação de email e password."""
    def test_registo_com_captcha_recusado(self, api_client):
        """Um CAPTCHA recusado no registo dá 400 `captcha_failed`."""
        with _mock_hcaptcha(False):
            resp = _register(api_client)
        _assert_error(resp, 400, "captcha_failed")

    def test_login_com_captcha_recusado(self, api_client, verified_user, user_data):
        """Um CAPTCHA recusado na entrada dá 400 `captcha_failed`."""
        with _mock_hcaptcha(False):
            resp = api_client.post("/api/token/", {
                "username": verified_user.email,
                "password": user_data["password"],
                "hcaptcha_token": "",
            }, format="json")
        _assert_error(resp, 400, "captcha_failed")

    def test_login_email_por_verificar_igual_a_credenciais_erradas(self, api_client, unverified_user, user_data):
        """
        Entrar com o email por verificar dá 401 `no_active_account`, igual a credenciais erradas.
        """
        with _mock_hcaptcha(True):
            resp = api_client.post("/api/token/", {
                "username": unverified_user.email,
                "password": user_data["password"],
                "hcaptcha_token": "test",
            }, format="json")
        _assert_error(resp, 401, "no_active_account")

    def test_verificacao_link_inexistente(self, api_client):
        """Um link de verificação que não existe dá 400 `invalid_link`."""
        resp = api_client.get("/api/auth/email-verify/token-invalido-xpto123/")
        _assert_error(resp, 400, "invalid_link")

    def test_verificacao_link_ja_usado(self, api_client, unverified_user, verification_token):
        """Um link de verificação usado duas vezes dá 400 `link_used` na segunda."""
        api_client.get(f"/api/auth/email-verify/{verification_token.token}/")
        resp = api_client.get(f"/api/auth/email-verify/{verification_token.token}/")
        _assert_error(resp, 400, "link_used")

    def test_verificacao_link_expirado(self, api_client, unverified_user, verification_token):
        """Um link de verificação com mais de 24 horas dá 400 `link_expired`."""
        with freeze_time(timezone.now() + timedelta(hours=25)):
            resp = api_client.get(f"/api/auth/email-verify/{verification_token.token}/")
        _assert_error(resp, 400, "link_expired")

    def test_verificacao_link_substituido_responde_como_inexistente(
        self, api_client, unverified_user, verification_token,
    ):
        """
        Pedida uma ligação nova, a anterior dá 400 `invalid_link`.

        A ligação substituída é apagada, e não marcada como usada
        (models/account/auth_token.py: create_for_user). Marcada, respondia
        `link_used`, cujo ecrã diz que o endereço está confirmado e manda
        entrar — a quem o tem por confirmar e vai ser recusado na entrada.
        """
        from api.models import EmailVerificationToken

        antiga = verification_token.token
        EmailVerificationToken.create_for_user(unverified_user)

        resp = api_client.get(f"/api/auth/email-verify/{antiga}/")
        _assert_error(resp, 400, "invalid_link")
        assert not EmailVerificationToken.objects.filter(token=antiga).exists()
        unverified_user.profile.refresh_from_db()
        assert unverified_user.profile.email_verified is False

    def test_verificacao_link_expirado_continua_expirado_depois_de_outro_pedido(
        self, api_client, unverified_user, verification_token,
    ):
        """
        Uma ligação já expirada não passa a responder `link_used` por se pedir
        outra: é apagada, e a resposta é a de ligação inexistente.
        """
        from api.models import EmailVerificationToken

        antiga = verification_token.token
        with freeze_time(timezone.now() + timedelta(hours=25)):
            EmailVerificationToken.create_for_user(unverified_user)
            resp = api_client.get(f"/api/auth/email-verify/{antiga}/")
        _assert_error(resp, 400, "invalid_link")

    def test_verificacao_link_gasto_nao_e_apagado_por_um_pedido_novo(
        self, api_client, unverified_user, verification_token,
    ):
        """
        Uma ligação já seguida continua a responder `link_used` depois de ser
        pedida outra: o `used` guarda que alguém a seguiu, e só as ligações por
        usar é que o pedido novo apaga.
        """
        from api.models import EmailVerificationToken

        gasta = verification_token.token
        api_client.get(f"/api/auth/email-verify/{gasta}/")
        EmailVerificationToken.create_for_user(unverified_user)

        resp = api_client.get(f"/api/auth/email-verify/{gasta}/")
        _assert_error(resp, 400, "link_used")

    def test_reposicao_link_substituido_responde_como_inexistente(
        self, api_client, verified_user, password_reset_token,
    ):
        """Pedida uma reposição nova, a ligação anterior dá 400 `invalid_link`."""
        from api.models import PasswordResetToken

        antiga = password_reset_token.token
        PasswordResetToken.create_for_user(verified_user)

        resp = api_client.post("/api/auth/password-reset/confirm/", {
            "token": antiga,
            "password": "NovaPassword@2024!",
            "confirm_password": "NovaPassword@2024!",
        }, format="json")
        _assert_error(resp, 400, "invalid_link")
        assert not verified_user.check_password("NovaPassword@2024!")

    def test_reset_link_expirado(self, api_client, verified_user, password_reset_token):
        """Um link de reposição de password com mais de 30 minutos dá 400 `link_expired`."""
        with freeze_time(timezone.now() + timedelta(minutes=31)):
            resp = api_client.post("/api/auth/password-reset/confirm/", {
                "token": password_reset_token.token,
                "password": "NovaPassword@2024!",
                "confirm_password": "NovaPassword@2024!",
            }, format="json")
        _assert_error(resp, 400, "link_expired")

    def test_mudar_password_com_password_actual_errada(self, auth_client):
        """
        Mudar a password com a actual errada dá 400 `incorrect_password` no campo `current_password`.
        """
        resp = auth_client.post("/api/auth/change-password/", {
            "current_password": "Errada@1234!",
            "password": "NovaPassword@2024!",
            "confirm_password": "NovaPassword@2024!",
        }, format="json")
        _assert_error(resp, 400, "incorrect_password")
        assert resp.data["extra"]["field"] == "current_password"

    def test_apagar_conta_com_password_errada(self, auth_client):
        """Apagar a conta com a password errada dá 400 `incorrect_password`."""
        resp = auth_client.post("/api/auth/delete-account/", {"password": "Errada@1234!"}, format="json")
        _assert_error(resp, 400, "incorrect_password")


@pytest.mark.django_db
class TwoFactorCodeTests:

    """Os códigos da autenticação em dois passos."""
    def test_enable_sem_setup(self, auth_client):
        """Activar sem ter feito a preparação dá 400 `two_factor_setup_not_started`."""
        resp = auth_client.post("/api/auth/2fa/enable/", {"code": "123456"}, format="json")
        _assert_error(resp, 400, "two_factor_setup_not_started")

    def test_enable_com_codigo_errado(self, auth_client):
        """Activar com um código errado dá 400 `invalid_code`."""
        auth_client.post("/api/auth/2fa/setup/")
        resp = auth_client.post("/api/auth/2fa/enable/", {"code": "000000"}, format="json")
        _assert_error(resp, 400, "invalid_code")

    def test_setup_com_2fa_ja_activo(self, auth_client, verified_user):
        """Preparar com a autenticação já activa dá 400 `two_factor_already_enabled`."""
        profile = verified_user.profile
        profile.totp_secret = generate_totp_secret()
        profile.two_factor_enabled = True
        profile.save(update_fields=["totp_secret", "two_factor_enabled"])
        resp = auth_client.post("/api/auth/2fa/setup/")
        _assert_error(resp, 400, "two_factor_already_enabled")

    def test_disable_sem_2fa_activo(self, auth_client, user_data):
        """Desactivar sem a ter activa dá 400 `two_factor_not_enabled`."""
        resp = auth_client.post("/api/auth/2fa/disable/", {"password": user_data["password"]}, format="json")
        _assert_error(resp, 400, "two_factor_not_enabled")


@pytest.mark.django_db
class AssessmentCodeTests:

    """Os códigos do período de espera do exame e dos parâmetros em falta."""
    def test_exame_em_periodo_de_espera(self, auth_client, verified_user, monkeypatch):
        """
        Começar o exame dentro do período de espera dá 429 `exam_cooldown` com `next_available`.
        """
        from api.models import ExamSession

        # A base de dados de teste não tem exercícios do exame, e um nível sem exame devolve
        # 404 level_exam_not_found: o nível é dado como tendo exame para o pedido chegar à
        # verificação do período de espera.
        monkeypatch.setattr("api.services.exam.exam.exam_levels_available", lambda **kwargs: {"A1"})
        # O exame só abre com as unidades do nível concluídas, e a base de dados de teste não
        # tem unidades: sem isto o pedido parava antes do período de espera.
        monkeypatch.setattr(
            "api.services.exam.exam.level_units_all_completed", lambda **kwargs: True,
        )

        ExamSession.objects.create(user=verified_user, variant="UK", level="A1", status="abandoned")
        resp = auth_client.post(
            "/api/exam/start/", {"level": "A1", "variant": "UK", "module": "listening"}, format="json",
        )
        _assert_error(resp, 429, "exam_cooldown")
        assert "next_available" in resp.data["extra"]

    def test_disponibilidade_do_exame_sem_nivel(self, auth_client):
        """Pedir a disponibilidade do exame sem nível dá 400 `level_required`."""
        resp = auth_client.get("/api/exam/availability/")
        _assert_error(resp, 400, "level_required")

    def test_disponibilidade_do_progress_check_sem_unidade(self, auth_client):
        """Pedir a disponibilidade do Progress Check sem unidade dá 400 `unit_code_required`."""
        resp = auth_client.get("/api/progress-check/availability/")
        _assert_error(resp, 400, "unit_code_required")
