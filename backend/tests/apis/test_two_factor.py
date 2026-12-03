"""
tests/apis/test_two_factor.py

Testes end-to-end do fluxo de 2FA (TOTP): activação (setup → enable),
desactivação, códigos de recuperação, e o login em dois passos
(password → código 2FA → tokens reais). Ver
api/services/account/two_factor.py e api/services/account/totp.py
para a lógica de negócio testada aqui (a matemática RFC 6238 em si já
tem testes próprios em tests/services/test_totp.py).

Inclui as duas camadas de limitação de tentativas do 2.º passo do login:
o limite por IP (TwoFactorVerifyThrottle) e o contador por conta
(two_factor_failed_attempts), que não se contorna trocando de IP.
"""
from unittest.mock import patch

import pytest
from django.contrib.auth.hashers import make_password

from api.models import UserProfile
from api.services.account.totp import (
    generate_backup_codes,
    generate_totp_secret,
    totp_now,
)


# ─── AUXILIARES ────────────────────────────────────────────────────────────

def _mock_hcaptcha_ok():
    """Força a verificação do hCaptcha a passar."""
    return patch("api.views.account.auth.verify_hcaptcha", return_value=True)


def _mock_2fa_throttle_ok():
    """
    Desliga o limite por IP do segundo passo do login.

    Usado nos testes que exercitam as outras regras, para as duas camadas não se
    misturarem no mesmo teste e para o estado do limite, que vive numa cache
    partilhada entre pedidos, não passar de um teste para o seguinte. O limite
    por IP tem o seu próprio teste, em TwoFactorThrottleIpTests.
    """
    return patch(
        "api.views.account.two_factor.TwoFactorVerifyThrottle.allow_request",
        return_value=True,
    )


def _get_two_factor_token(api_client, user, password):
    """Faz o primeiro passo do login e devolve o token do segundo passo."""
    with _mock_hcaptcha_ok():
        resp = api_client.post("/api/token/", {
            "username": user.email,
            "password": password,
            "hcaptcha_token": "test",
        }, format="json")
    assert resp.status_code == 200
    assert resp.data["two_factor_required"] is True
    return resp.data["two_factor_token"]


# ─── FIXTURES ──────────────────────────────────────────────────────────────

@pytest.fixture
def user_with_2fa_enabled(verified_user):
    """
    Um utilizador com a 2FA activa, e o (utilizador, segredo, códigos em claro).

    O segredo serve para gerar códigos válidos e os códigos de recuperação vêm
    em claro ao lado dos hashes guardados no perfil. O estado é montado
    directamente, sem passar pelos pedidos de preparação e activação.
    """
    profile = verified_user.profile
    secret = generate_totp_secret()
    plain_backup_codes = generate_backup_codes()
    profile.totp_secret = secret
    profile.two_factor_enabled = True
    profile.totp_backup_codes = [make_password(c) for c in plain_backup_codes]
    profile.save(update_fields=["totp_secret", "two_factor_enabled", "totp_backup_codes"])
    return verified_user, secret, plain_backup_codes


# ─── PREPARAÇÃO: O SEGREDO E O QR CODE ─────────────────────────────────────

@pytest.mark.django_db
class TwoFactorSetupTests:

    """A preparação da 2FA: o segredo, o URI e o QR code."""
    def test_setup_devolve_segredo_uri_e_qr_code(self, auth_client):
        """A preparação devolve o segredo, um URI `otpauth://totp/` e o QR code em PNG embutido."""
        resp = auth_client.post("/api/auth/2fa/setup/")
        assert resp.status_code == 200
        assert "secret" in resp.data
        assert resp.data["otpauth_uri"].startswith("otpauth://totp/")
        assert resp.data["qr_code"].startswith("data:image/png;base64,")

    def test_setup_nao_autenticado_bloqueado(self, api_client):
        """Sem autenticação, a preparação devolve 401."""
        resp = api_client.post("/api/auth/2fa/setup/")
        assert resp.status_code == 401

    def test_setup_falha_se_2fa_ja_activo(self, auth_client, user_with_2fa_enabled):
        """Com a 2FA já activa, a preparação devolve 400."""
        resp = auth_client.post("/api/auth/2fa/setup/")
        assert resp.status_code == 400

    def test_setup_repetido_substitui_segredo_anterior(self, auth_client, verified_user):
        """Uma segunda preparação gera outro segredo e substitui o guardado."""
        first = auth_client.post("/api/auth/2fa/setup/").data["secret"]
        second = auth_client.post("/api/auth/2fa/setup/").data["secret"]
        assert first != second
        verified_user.profile.refresh_from_db()
        assert verified_user.profile.totp_secret == second


# ─── ACTIVAÇÃO: CONFIRMAR O CÓDIGO DO APP AUTENTICADOR ─────────────────────

@pytest.mark.django_db
class TwoFactorEnableTests:

    """A activação da 2FA pelo código do app autenticador."""
    def test_enable_com_codigo_correcto_activa_e_devolve_backup_codes(
        self, auth_client, verified_user,
    ):
        """O código certo activa a 2FA e devolve dez códigos de recuperação."""
        secret = auth_client.post("/api/auth/2fa/setup/").data["secret"]
        code = totp_now(secret)

        resp = auth_client.post("/api/auth/2fa/enable/", {"code": code}, format="json")

        assert resp.status_code == 200
        assert len(resp.data["backup_codes"]) == 10
        verified_user.profile.refresh_from_db()
        assert verified_user.profile.two_factor_enabled is True

    def test_enable_backup_codes_guardados_hasheados_nao_em_claro(
        self, auth_client, verified_user,
    ):
        """Os códigos de recuperação ficam guardados com hash, não em claro."""
        secret = auth_client.post("/api/auth/2fa/setup/").data["secret"]
        code = totp_now(secret)
        resp = auth_client.post("/api/auth/2fa/enable/", {"code": code}, format="json")

        plain_codes = resp.data["backup_codes"]
        verified_user.profile.refresh_from_db()
        stored = verified_user.profile.totp_backup_codes
        assert plain_codes[0] not in stored

    def test_enable_sem_setup_previo_falha(self, auth_client):
        """Activar sem preparação devolve 400."""
        resp = auth_client.post("/api/auth/2fa/enable/", {"code": "123456"}, format="json")
        assert resp.status_code == 400

    def test_enable_codigo_errado_falha(self, auth_client):
        """Um código errado não activa a 2FA e devolve 400."""
        auth_client.post("/api/auth/2fa/setup/")
        resp = auth_client.post("/api/auth/2fa/enable/", {"code": "000000"}, format="json")
        assert resp.status_code == 400

    def test_enable_ja_activo_falha(self, auth_client, user_with_2fa_enabled):
        """Activar com a 2FA já activa devolve 400."""
        _, secret, _ = user_with_2fa_enabled
        code = totp_now(secret)
        resp = auth_client.post("/api/auth/2fa/enable/", {"code": code}, format="json")
        assert resp.status_code == 400

    def test_enable_nao_autenticado_bloqueado(self, api_client):
        """Sem autenticação, a activação devolve 401."""
        resp = api_client.post("/api/auth/2fa/enable/", {"code": "123456"}, format="json")
        assert resp.status_code == 401


# ─── DESACTIVAÇÃO ──────────────────────────────────────────────────────────

@pytest.mark.django_db
class TwoFactorDisableTests:

    """A desactivação da 2FA."""
    def test_disable_com_password_correcta(
        self, auth_client, user_with_2fa_enabled, user_data,
    ):
        """Com a password certa, a 2FA é desligada e o segredo e os códigos são apagados."""
        user, _, _ = user_with_2fa_enabled
        resp = auth_client.post(
            "/api/auth/2fa/disable/", {"password": user_data["password"]}, format="json",
        )
        assert resp.status_code == 200
        user.profile.refresh_from_db()
        assert user.profile.two_factor_enabled is False
        assert user.profile.totp_secret == ""
        assert user.profile.totp_backup_codes == []

    def test_disable_password_errada_falha(self, auth_client, user_with_2fa_enabled):
        """Com a password errada, a desactivação devolve 400."""
        resp = auth_client.post(
            "/api/auth/2fa/disable/", {"password": "PasswordErrada!99"}, format="json",
        )
        assert resp.status_code == 400

    def test_disable_quando_nao_esta_activo_falha(
        self, auth_client, verified_user, user_data,
    ):
        """Desactivar sem a 2FA activa devolve 400."""
        resp = auth_client.post(
            "/api/auth/2fa/disable/", {"password": user_data["password"]}, format="json",
        )
        assert resp.status_code == 400


# ─── REGENERAR OS CÓDIGOS DE RECUPERAÇÃO ───────────────────────────────────

@pytest.mark.django_db
class RegenerateBackupCodesTests:

    """A regeneração dos códigos de recuperação."""
    def test_regenerate_invalida_codigos_antigos(
        self, auth_client, user_with_2fa_enabled, user_data,
    ):
        """A regeneração devolve dez códigos novos e nenhum hash guardado bate com os antigos."""
        user, _, old_codes = user_with_2fa_enabled
        resp = auth_client.post(
            "/api/auth/2fa/regenerate-backup-codes/",
            {"password": user_data["password"]},
            format="json",
        )
        assert resp.status_code == 200
        new_codes = resp.data["backup_codes"]
        assert len(new_codes) == 10
        assert set(new_codes).isdisjoint(old_codes)

        user.profile.refresh_from_db()
        # Os hashes guardados já não batem certo com nenhum código antigo.
        from django.contrib.auth.hashers import check_password
        for old_code in old_codes:
            assert not any(
                check_password(old_code, h) for h in user.profile.totp_backup_codes
            )

    def test_regenerate_password_errada_falha(self, auth_client, user_with_2fa_enabled):
        """Com a password errada, a regeneração devolve 400."""
        resp = auth_client.post(
            "/api/auth/2fa/regenerate-backup-codes/",
            {"password": "PasswordErrada!99"},
            format="json",
        )
        assert resp.status_code == 400


# ─── LOGIN, PRIMEIRO PASSO: A PASSWORD ─────────────────────────────────────

@pytest.mark.django_db
class LoginComDoisFactoresTests:

    """O primeiro passo do login com e sem 2FA activa."""
    def test_login_com_2fa_activo_nao_devolve_tokens_reais(
        self, api_client, user_with_2fa_enabled, user_data,
    ):
        """
        Com a 2FA activa, o primeiro passo devolve o token do segundo passo e nenhum access token.
        """
        user, _, _ = user_with_2fa_enabled
        with _mock_hcaptcha_ok():
            resp = api_client.post("/api/token/", {
                "username": user.email,
                "password": user_data["password"],
                "hcaptcha_token": "test",
            }, format="json")
        assert resp.status_code == 200
        assert resp.data["two_factor_required"] is True
        assert "two_factor_token" in resp.data
        assert "access" not in resp.data

    def test_login_sem_2fa_continua_normal(self, api_client, verified_user, user_data):
        """Um utilizador sem 2FA recebe os tokens logo no primeiro passo."""
        with _mock_hcaptcha_ok():
            resp = api_client.post("/api/token/", {
                "username": verified_user.email,
                "password": user_data["password"],
                "hcaptcha_token": "test",
            }, format="json")
        assert resp.status_code == 200
        assert "access" in resp.data
        assert "two_factor_required" not in resp.data


# ─── LOGIN, SEGUNDO PASSO: O CÓDIGO ────────────────────────────────────────

@pytest.mark.django_db
class TwoFactorLoginVerifyTests:

    """O segundo passo do login: código do autenticador, código de recuperação e token."""
    def test_verify_codigo_totp_correcto_devolve_tokens(
        self, api_client, user_with_2fa_enabled, user_data,
    ):
        """O código certo devolve os tokens e o identificador do utilizador."""
        user, secret, _ = user_with_2fa_enabled
        token = _get_two_factor_token(api_client, user, user_data["password"])

        with _mock_2fa_throttle_ok():
            resp = api_client.post("/api/auth/2fa/login-verify/", {
                "two_factor_token": token,
                "code": totp_now(secret),
            }, format="json")

        assert resp.status_code == 200
        assert "access" in resp.data
        assert resp.data["user_id"] == user.id

    def test_verify_codigo_errado_devolve_400(
        self, api_client, user_with_2fa_enabled, user_data,
    ):
        """Um código errado devolve 400."""
        user, _secret, _ = user_with_2fa_enabled
        token = _get_two_factor_token(api_client, user, user_data["password"])

        with _mock_2fa_throttle_ok():
            resp = api_client.post("/api/auth/2fa/login-verify/", {
                "two_factor_token": token,
                "code": "000000",
            }, format="json")

        assert resp.status_code == 400

    def test_verify_codigo_recuperacao_correcto_funciona_e_e_consumido(
        self, api_client, user_with_2fa_enabled, user_data,
    ):
        """Um código de recuperação entra uma vez e deixa de servir na tentativa seguinte."""
        user, _secret, backup_codes = user_with_2fa_enabled
        primeiro_codigo = backup_codes[0]

        token = _get_two_factor_token(api_client, user, user_data["password"])
        with _mock_2fa_throttle_ok():
            resp = api_client.post("/api/auth/2fa/login-verify/", {
                "two_factor_token": token,
                "code": primeiro_codigo,
            }, format="json")
        assert resp.status_code == 200

        # Uso único: o mesmo código já não serve numa tentativa nova.
        token2 = _get_two_factor_token(api_client, user, user_data["password"])
        with _mock_2fa_throttle_ok():
            resp2 = api_client.post("/api/auth/2fa/login-verify/", {
                "two_factor_token": token2,
                "code": primeiro_codigo,
            }, format="json")
        assert resp2.status_code == 400

    def test_verify_token_de_login_expirado_devolve_401(
        self, api_client, user_with_2fa_enabled, user_data,
    ):
        """
        Um token do segundo passo com mais de cinco minutos devolve 401, mesmo com o código certo.
        """
        from datetime import timedelta

        from django.utils import timezone
        from freezegun import freeze_time

        user, secret, _ = user_with_2fa_enabled
        token = _get_two_factor_token(api_client, user, user_data["password"])

        future = timezone.now() + timedelta(minutes=6)
        with freeze_time(future), _mock_2fa_throttle_ok():
            resp = api_client.post("/api/auth/2fa/login-verify/", {
                "two_factor_token": token,
                "code": totp_now(secret, for_time=future.timestamp()),
            }, format="json")

        assert resp.status_code == 401

    def test_verify_token_invalido_devolve_401(self, api_client):
        """Um token que não é válido devolve 401."""
        with _mock_2fa_throttle_ok():
            resp = api_client.post("/api/auth/2fa/login-verify/", {
                "two_factor_token": "isto-nao-e-um-token-valido",
                "code": "123456",
            }, format="json")
        assert resp.status_code == 401

    def test_verify_2fa_desligado_a_meio_do_fluxo_devolve_401(
        self, api_client, user_with_2fa_enabled, user_data,
    ):
        """A 2FA desligada entre o primeiro e o segundo passo dá 401, não sucesso."""
        user, secret, _ = user_with_2fa_enabled
        token = _get_two_factor_token(api_client, user, user_data["password"])

        user.profile.two_factor_enabled = False
        user.profile.save(update_fields=["two_factor_enabled"])

        with _mock_2fa_throttle_ok():
            resp = api_client.post("/api/auth/2fa/login-verify/", {
                "two_factor_token": token,
                "code": totp_now(secret),
            }, format="json")
        assert resp.status_code == 401


# ─── LIMITE DE TENTATIVAS POR CONTA ────────────────────────────────────────

@pytest.mark.django_db
class TwoFactorContadorPorContaTests:

    """O contador de tentativas falhadas por conta, no segundo passo do login."""
    def test_bloqueia_apos_5_codigos_errados_mesma_tentativa(
        self, api_client, user_with_2fa_enabled, user_data,
    ):
        """
        Cinco códigos errados bloqueiam a conta, e o sexto pedido devolve 401 mesmo com o código
        certo.
        """
        user, secret, _ = user_with_2fa_enabled
        token = _get_two_factor_token(api_client, user, user_data["password"])

        with _mock_2fa_throttle_ok():
            for _ in range(5):
                resp = api_client.post("/api/auth/2fa/login-verify/", {
                    "two_factor_token": token,
                    "code": "000000",
                }, format="json")
                assert resp.status_code == 400

            # A sexta tentativa está bloqueada pela conta: mesmo o código certo deixa de ser
            # aceite, e é preciso voltar a fazer login com a password.
            resp = api_client.post("/api/auth/2fa/login-verify/", {
                "two_factor_token": token,
                "code": totp_now(secret),
            }, format="json")

        assert resp.status_code == 401
        assert "access" not in resp.data

    def test_contador_e_reposto_a_zero_com_token_de_login_novo(
        self, api_client, user_with_2fa_enabled, user_data,
    ):
        """Um login novo repõe o contador a zero e o código certo volta a ser aceite."""
        user, secret, _ = user_with_2fa_enabled
        token = _get_two_factor_token(api_client, user, user_data["password"])

        with _mock_2fa_throttle_ok():
            for _ in range(5):
                api_client.post("/api/auth/2fa/login-verify/", {
                    "two_factor_token": token,
                    "code": "000000",
                }, format="json")

            # Um login novo dá um token novo, que repõe o contador a zero, e o código certo
            # volta a ser aceite.
            token2 = _get_two_factor_token(api_client, user, user_data["password"])
            resp = api_client.post("/api/auth/2fa/login-verify/", {
                "two_factor_token": token2,
                "code": totp_now(secret),
            }, format="json")

        assert resp.status_code == 200
        assert "access" in resp.data

    def test_sucesso_repoe_contador_a_zero_na_bd(
        self, api_client, user_with_2fa_enabled, user_data,
    ):
        """Uma entrada com sucesso põe o contador de falhas a zero no perfil."""
        user, secret, _ = user_with_2fa_enabled
        token = _get_two_factor_token(api_client, user, user_data["password"])

        with _mock_2fa_throttle_ok():
            api_client.post("/api/auth/2fa/login-verify/", {
                "two_factor_token": token,
                "code": "000000",
            }, format="json")
            api_client.post("/api/auth/2fa/login-verify/", {
                "two_factor_token": token,
                "code": totp_now(secret),
            }, format="json")

        user.profile.refresh_from_db()
        assert user.profile.two_factor_failed_attempts == 0


# ─── LIMITE DE TENTATIVAS POR IP ───────────────────────────────────────────

@pytest.mark.django_db
class TwoFactorThrottleIpTests:

    """O limite de tentativas por IP, no segundo passo do login."""
    def test_verify_bloqueado_pelo_throttle_de_ip(
        self, api_client, user_with_2fa_enabled, user_data,
    ):
        """Com o limite por IP atingido, o pedido devolve 429 mesmo com o código certo."""
        user, secret, _ = user_with_2fa_enabled
        token = _get_two_factor_token(api_client, user, user_data["password"])

        with patch(
            "api.views.account.two_factor.TwoFactorVerifyThrottle.allow_request",
            return_value=False,
        ):
            resp = api_client.post("/api/auth/2fa/login-verify/", {
                "two_factor_token": token,
                "code": totp_now(secret),
            }, format="json")

        assert resp.status_code == 429


# ─── TERMINAR SESSÃO EM TODOS OS DISPOSITIVOS ──────────────────────────────

@pytest.mark.django_db
class LogoutAllDevicesTests:

    """Terminar a sessão em todos os dispositivos e o corte dos tokens já emitidos."""
    def test_logout_all_devices_sucesso(self, auth_client, verified_user):
        """O pedido devolve 200."""
        from rest_framework_simplejwt.tokens import RefreshToken
        refresh = RefreshToken.for_user(verified_user)
        auth_client.cookies["refresh_token"] = str(refresh)

        resp = auth_client.post("/api/auth/logout-all-devices/")
        assert resp.status_code == 200

    def test_logout_all_devices_blacklista_tokens(self, auth_client, verified_user):
        """O refresh token usado fica na lista negra."""
        from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken
        from rest_framework_simplejwt.tokens import RefreshToken
        refresh = RefreshToken.for_user(verified_user)
        jti = refresh.payload.get("jti")
        auth_client.cookies["refresh_token"] = str(refresh)

        auth_client.post("/api/auth/logout-all-devices/")
        assert BlacklistedToken.objects.filter(token__jti=jti).exists()

    def test_logout_all_devices_corta_os_access_tokens_ja_emitidos(
        self, auth_client, verified_user,
    ):
        """
        O corte é imediato: um access token emitido antes de terminar as sessões
        deixa de servir no pedido seguinte, sem esperar que expire.
        """
        from datetime import timedelta

        from django.utils import timezone

        # O token em uso foi emitido antes do corte.
        assert auth_client.get("/api/auth/me/").status_code == 200

        auth_client.post("/api/auth/logout-all-devices/")
        # A data do corte fica no perfil.
        profile = UserProfile.objects.get(user=verified_user)
        assert profile.sessions_valid_from is not None

        # Um segundo à frente, para o token do pedido anterior ficar claramente antes do corte:
        # os tokens do mesmo segundo são aceites de propósito.
        profile.sessions_valid_from = timezone.now() + timedelta(seconds=1)
        profile.save(update_fields=["sessions_valid_from"])
        assert auth_client.get("/api/auth/me/").status_code == 401

    def test_login_depois_do_corte_volta_a_funcionar(self, auth_client, verified_user):
        """Um access token emitido depois do corte continua a ser aceite."""
        from rest_framework_simplejwt.tokens import RefreshToken

        auth_client.post("/api/auth/logout-all-devices/")

        # Um token emitido depois do corte é aceite.
        fresh = str(RefreshToken.for_user(verified_user).access_token)
        auth_client.credentials(HTTP_AUTHORIZATION=f"Bearer {fresh}")
        assert auth_client.get("/api/auth/me/").status_code == 200

    def test_logout_all_devices_nao_autenticado_bloqueado(self, api_client):
        """Sem autenticação, o pedido devolve 401."""
        resp = api_client.post("/api/auth/logout-all-devices/")
        assert resp.status_code == 401
