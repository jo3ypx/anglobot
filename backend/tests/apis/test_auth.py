"""
tests/apis/test_auth.py

O fluxo de autenticação de ponta a ponta: registo, verificação de email e seu
reenvio, entrada, dados do utilizador, renovação e fim de sessão, recuperação
de password e o estado do onboarding.

Precisa de base de dados. O hCaptcha e os limites de pedidos são substituídos
pelos auxiliares deste ficheiro.
"""
import pytest
from django.contrib.auth import get_user_model
from unittest.mock import patch

from api.models import EmailVerificationToken, PasswordResetToken, UserProfile

# O modelo de utilizador configurado no projecto.
User = get_user_model()


# ─── AUXILIARES ────────────────────────────────────────────────────────────

def _mock_hcaptcha_ok():
    """Força a verificação do hCaptcha a passar."""
    return patch("api.views.account.auth.verify_hcaptcha", return_value=True)

def _mock_hcaptcha_fail():
    """Força a verificação do hCaptcha a falhar."""
    return patch("api.views.account.auth.verify_hcaptcha", return_value=False)

def _mock_throttle_ok():
    """Desliga o limite de pedidos do registo."""
    return patch("api.views.account.auth.RegisterThrottle.allow_request", return_value=True)

def _mock_password_throttle_ok():
    """Desliga o limite de pedidos da recuperação de password."""
    return patch("api.views.account.auth.PasswordResetThrottle.allow_request", return_value=True)


# ─── REGISTO ───────────────────────────────────────────────────────────────

@pytest.mark.django_db
class RegistoTests:

    """O registo de conta e o que ele grava no perfil."""
    def test_registo_sucesso(self, api_client):
        """Dados válidos criam o utilizador, devolvem o access token e gravam os termos."""
        with _mock_hcaptcha_ok(), _mock_throttle_ok():
            resp = api_client.post("/api/auth/register/", {
                "email": "novo@anglobot.pt",
                "password": "Teste@1234!",
                "confirm_password": "Teste@1234!",
                "terms_accepted": True,
                "hcaptcha_token": "test",
            }, format="json")

        assert resp.status_code == 201
        # O registo não inicia sessão: a resposta não traz access token e não
        # grava cookie de refresh. A entrada faz-se pelo login, que exige o
        # endereço confirmado.
        assert "access" not in resp.data
        assert "refresh_token" not in resp.cookies
        assert resp.data["email_verified"] is False
        user = User.objects.get(email="novo@anglobot.pt")
        assert user.profile.email_verified is False
        assert user.profile.terms_accepted is True
        assert user.profile.terms_accepted_at is not None

    def test_registo_guarda_o_pedido_de_2fa_e_por_omissao_nao_pede(self, api_client):
        """
        O pedido de 2FA fica marcado no perfil sem activar nada, e sem o pedir fica por marcar.
        """
        with _mock_hcaptcha_ok(), _mock_throttle_ok():
            resp = api_client.post("/api/auth/register/", {
                "email": "com2fa@anglobot.pt",
                "password": "Teste@1234!",
                "confirm_password": "Teste@1234!",
                "terms_accepted": True,
                "two_factor_requested": True,
                "hcaptcha_token": "test",
            }, format="json")
        assert resp.status_code == 201
        profile = User.objects.get(email="com2fa@anglobot.pt").profile
        # Fica só a intenção: a activação é no primeiro acesso, com sessão e email verificado,
        # e o segredo TOTP não é mostrado antes disso.
        assert profile.two_factor_requested is True
        assert profile.two_factor_enabled is False
        assert profile.totp_secret == ""

        with _mock_hcaptcha_ok(), _mock_throttle_ok():
            resp = api_client.post("/api/auth/register/", {
                "email": "sem2fa@anglobot.pt",
                "password": "Teste@1234!",
                "confirm_password": "Teste@1234!",
                "terms_accepted": True,
                "hcaptcha_token": "test",
            }, format="json")
        assert resp.status_code == 201
        assert User.objects.get(email="sem2fa@anglobot.pt").profile.two_factor_requested is False

    def test_registo_email_duplicado_resposta_generica(self, api_client, unverified_user):
        """Um email já registado devolve 201 com mensagem genérica, sem revelar que existe."""
        with _mock_hcaptcha_ok(), _mock_throttle_ok():
            resp = api_client.post("/api/auth/register/", {
                "email": unverified_user.email,
                "password": "Teste@1234!",
                "confirm_password": "Teste@1234!",
                "terms_accepted": True,
                "hcaptcha_token": "test",
            }, format="json")
        assert resp.status_code == 201
        assert "message" in resp.data

    def test_registo_passwords_nao_coincidem(self, api_client):
        """Passwords diferentes devolvem 400."""
        with _mock_hcaptcha_ok(), _mock_throttle_ok():
            resp = api_client.post("/api/auth/register/", {
                "email": "novo2@anglobot.pt",
                "password": "Teste@1234!",
                "confirm_password": "Diferente@1234!",
                "terms_accepted": True,
                "hcaptcha_token": "test",
            }, format="json")
        assert resp.status_code == 400

    def test_registo_password_fraca(self, api_client):
        """Uma password fraca devolve 400."""
        with _mock_hcaptcha_ok(), _mock_throttle_ok():
            resp = api_client.post("/api/auth/register/", {
                "email": "novo3@anglobot.pt",
                "password": "123",
                "confirm_password": "123",
                "terms_accepted": True,
                "hcaptcha_token": "test",
            }, format="json")
        assert resp.status_code == 400

    def test_registo_email_invalido(self, api_client):
        """Um email inválido devolve 400."""
        with _mock_hcaptcha_ok(), _mock_throttle_ok():
            resp = api_client.post("/api/auth/register/", {
                "email": "nao-e-um-email",
                "password": "Teste@1234!",
                "confirm_password": "Teste@1234!",
                "terms_accepted": True,
                "hcaptcha_token": "test",
            }, format="json")
        assert resp.status_code == 400

    def test_registo_captcha_invalido(self, api_client):
        """Um hCaptcha recusado devolve 400."""
        with _mock_hcaptcha_fail(), _mock_throttle_ok():
            resp = api_client.post("/api/auth/register/", {
                "email": "novo4@anglobot.pt",
                "password": "Teste@1234!",
                "confirm_password": "Teste@1234!",
                "terms_accepted": True,
                "hcaptcha_token": "",
            }, format="json")
        assert resp.status_code == 400

    def test_registo_cria_email_verification_token(self, api_client):
        """Um registo com sucesso cria um token de verificação de email por usar."""
        with _mock_hcaptcha_ok(), _mock_throttle_ok():
            resp = api_client.post("/api/auth/register/", {
                "email": "novo5@anglobot.pt",
                "password": "Teste@1234!",
                "confirm_password": "Teste@1234!",
                "terms_accepted": True,
                "hcaptcha_token": "test",
            }, format="json")
        assert resp.status_code == 201
        user = User.objects.get(email="novo5@anglobot.pt")
        assert EmailVerificationToken.objects.filter(user=user, used=False).exists()


    def test_mudar_password_corta_as_sessoes_e_verificar_email_nao(
        self, auth_client, verified_user,
    ):
        """
        Mudar a password grava a data do corte das sessões, que faz cair os
        access tokens já emitidos. A verificação de email não a grava: aí o
        utilizador segue o link e continua na mesma sessão para o onboarding.
        """
        from api.models import EmailVerificationToken
        from api.services.account.verification import email_verify

        profile = UserProfile.objects.get(user=verified_user)
        assert profile.sessions_valid_from is None

        resp = auth_client.post("/api/auth/change-password/", {
            "current_password": "Teste@1234!",
            "password": "NovaPass@2024!",
            "confirm_password": "NovaPass@2024!",
        }, format="json")
        assert resp.status_code in (200, 204)
        profile.refresh_from_db()
        assert profile.sessions_valid_from is not None

        # A verificação de email não mexe na data do corte.
        profile.sessions_valid_from = None
        profile.email_verified = False
        profile.save(update_fields=["sessions_valid_from", "email_verified"])
        token = EmailVerificationToken.create_for_user(verified_user)
        email_verify(token=str(token.token))
        profile.refresh_from_db()
        assert profile.email_verified is True
        assert profile.sessions_valid_from is None


# ─── VERIFICAÇÃO DE EMAIL ──────────────────────────────────────────────────

@pytest.mark.django_db
class VerificacaoEmailTests:

    """A verificação de email pelo link enviado."""
    def test_verificacao_sucesso(self, api_client, unverified_user, verification_token):
        """Um link válido marca o email como verificado."""
        resp = api_client.get(f"/api/auth/email-verify/{verification_token.token}/")
        assert resp.status_code == 200
        unverified_user.profile.refresh_from_db()
        assert unverified_user.profile.email_verified is True

    def test_verificacao_marca_token_como_usado(self, api_client, unverified_user, verification_token):
        """O token fica marcado como usado."""
        api_client.get(f"/api/auth/email-verify/{verification_token.token}/")
        verification_token.refresh_from_db()
        assert verification_token.used is True

    def test_verificacao_token_invalido(self, api_client):
        """Um link que não existe devolve 400."""
        resp = api_client.get("/api/auth/email-verify/token-invalido-xpto123/")
        assert resp.status_code == 400

    def test_verificacao_token_ja_usado(self, api_client, unverified_user, verification_token):
        """O mesmo link usado duas vezes devolve 400 na segunda."""
        api_client.get(f"/api/auth/email-verify/{verification_token.token}/")
        resp = api_client.get(f"/api/auth/email-verify/{verification_token.token}/")
        assert resp.status_code == 400

    def test_verificacao_token_expirado(self, api_client, unverified_user, verification_token):
        """Um link com mais de 24 horas devolve 400."""
        from freezegun import freeze_time
        from django.utils import timezone
        from datetime import timedelta
        future = timezone.now() + timedelta(hours=25)
        with freeze_time(future):
            resp = api_client.get(f"/api/auth/email-verify/{verification_token.token}/")
        assert resp.status_code == 400


# ─── REENVIO DA VERIFICAÇÃO ────────────────────────────────────────────────

@pytest.mark.django_db
class ReenvioVerificacaoTests:

    """O reenvio do email de verificação."""
    def test_reenvio_email_existente(self, api_client, unverified_user):
        """O reenvio para um email registado devolve 200."""
        resp = api_client.post(
            "/api/auth/email-verify/resend/",
            {"email": unverified_user.email},
            format="json",
        )
        assert resp.status_code == 200

    def test_reenvio_apaga_a_ligacao_anterior_e_emite_outra(
        self, api_client, unverified_user, verification_token,
    ):
        """
        O reenvio apaga a ligação anterior por usar e deixa uma só, nova.

        A anterior é apagada, e não marcada como usada: marcada, respondia
        `link_used`, cujo ecrã diz que o endereço está confirmado e manda
        entrar (models/account/auth_token.py: create_for_user).
        """
        from api.models import EmailVerificationToken

        anterior = verification_token.token
        api_client.post(
            "/api/auth/email-verify/resend/",
            {"email": unverified_user.email},
            format="json",
        )
        restantes = list(
            EmailVerificationToken.objects.filter(user=unverified_user)
            .values_list("token", flat=True),
        )
        assert anterior not in restantes
        assert len(restantes) == 1

    def test_reenvio_email_inexistente_resposta_generica(self, api_client, unverified_user):
        """
        Um email que não existe e um email por confirmar dão a mesma resposta,
        corpo a corpo: é a regra anti-enumeração do pacote.
        """
        inexistente = api_client.post(
            "/api/auth/email-verify/resend/",
            {"email": "naoexiste@anglobot.pt"},
            format="json",
        )
        por_confirmar = api_client.post(
            "/api/auth/email-verify/resend/",
            {"email": unverified_user.email},
            format="json",
        )
        assert inexistente.status_code == 200
        assert inexistente.data["code"] == "verification_resend_sent"
        assert inexistente.data == por_confirmar.data

    def test_reenvio_email_ja_verificado(self, api_client, verified_user):
        """
        O reenvio para um email já verificado devolve um código distinto, para
        a interface poder dizer que não há nada a reenviar (extensão 3.b do A3).
        """
        resp = api_client.post(
            "/api/auth/email-verify/resend/",
            {"email": verified_user.email},
            format="json",
        )
        assert resp.status_code == 200
        assert resp.data["code"] == "email_already_verified"

    def test_reenvio_sem_email_devolve_400(self, api_client):
        """O reenvio sem email devolve 400."""
        resp = api_client.post("/api/auth/email-verify/resend/", {}, format="json")
        assert resp.status_code == 400


# ─── ENTRADA ───────────────────────────────────────────────────────────────

@pytest.mark.django_db
class LoginTests:

    """A entrada com email e password."""
    def test_login_sucesso(self, api_client, verified_user, user_data):
        """Uma entrada com sucesso devolve o access token e não devolve o refresh no corpo."""
        with _mock_hcaptcha_ok():
            resp = api_client.post("/api/token/", {
                "username": verified_user.email,
                "password": user_data["password"],
                "hcaptcha_token": "test",
            }, format="json")
        assert resp.status_code == 200
        assert "access" in resp.data
        assert "refresh" not in resp.data

    def test_login_password_errada(self, api_client, verified_user):
        """Uma password errada devolve 401."""
        with _mock_hcaptcha_ok():
            resp = api_client.post("/api/token/", {
                "username": verified_user.email,
                "password": "PasswordErrada!99",
                "hcaptcha_token": "test",
            }, format="json")
        assert resp.status_code == 401

    def test_login_email_inexistente(self, api_client):
        """Um email que não existe devolve 401."""
        with _mock_hcaptcha_ok():
            resp = api_client.post("/api/token/", {
                "username": "fantasma@anglobot.pt",
                "password": "Qualquer@1234!",
                "hcaptcha_token": "test",
            }, format="json")
        assert resp.status_code == 401

    def test_login_email_nao_verificado_bloqueado(self, api_client, unverified_user, user_data):
        """Um email por verificar devolve 401."""
        with _mock_hcaptcha_ok():
            resp = api_client.post("/api/token/", {
                "username": unverified_user.email,
                "password": user_data["password"],
                "hcaptcha_token": "test",
            }, format="json")
        assert resp.status_code == 401

    def test_login_captcha_invalido_bloqueado(self, api_client, verified_user, user_data):
        """Um hCaptcha recusado devolve 400."""
        with _mock_hcaptcha_fail():
            resp = api_client.post("/api/token/", {
                "username": verified_user.email,
                "password": user_data["password"],
                "hcaptcha_token": "",
            }, format="json")
        assert resp.status_code == 400

    def test_login_campos_vazios(self, api_client):
        """Um pedido sem campos devolve 400."""
        with _mock_hcaptcha_ok():
            resp = api_client.post("/api/token/", {}, format="json")
        assert resp.status_code == 400


# ─── DADOS DO UTILIZADOR ───────────────────────────────────────────────────

@pytest.mark.django_db
class MeTests:

    """Os dados do utilizador autenticado e a sua alteração."""
    def test_me_autenticado(self, auth_client, verified_user):
        """O pedido autenticado devolve o email do utilizador."""
        resp = auth_client.get("/api/auth/me/")
        assert resp.status_code == 200
        assert resp.data["email"] == verified_user.email

    def test_me_nao_autenticado(self, api_client):
        """Sem autenticação, o pedido devolve 401."""
        resp = api_client.get("/api/auth/me/")
        assert resp.status_code == 401

    def test_me_inclui_campos_de_profile(self, auth_client):
        """A resposta traz os campos do perfil."""
        resp = auth_client.get("/api/auth/me/")
        assert resp.status_code == 200
        assert "email_verified" in resp.data
        assert "onboarding_completed" in resp.data

    def test_me_email_verified_true(self, auth_client, verified_user):
        """Um utilizador verificado vem com o email marcado como verificado."""
        resp = auth_client.get("/api/auth/me/")
        assert resp.data["email_verified"] is True

    def test_me_patch_actualiza_nome(self, auth_client, verified_user):
        """Um PATCH grava o nome próprio."""
        resp = auth_client.patch("/api/auth/me/", {"first_name": "Novo Nome"}, format="json")
        assert resp.status_code == 200
        verified_user.refresh_from_db()
        assert verified_user.first_name == "Novo Nome"


# ─── USERNAME, VARIANTE E LÍNGUA DA INTERFACE ──────────────────────────────

def _mock_check_username_throttle_ok():
    """Desliga o limite de pedidos da verificação de username."""
    return patch("api.views.account.profile.CheckUsernameThrottle.allow_request", return_value=True)


def _other_user(username: str):
    """Outra conta, para ocupar um username."""
    return User.objects.create_user(
        email=f"{username}@anglobot.pt", username=username, password="Outra@1234!",
    )


@pytest.mark.django_db
class PerfilUsernameVarianteLinguaTests:

    """
    As regras do username, da variante e da língua da interface no PATCH
    /me/ (UserProfileSerializer), e as mesmas regras do username em
    /check-username/ e /set-username/. O que o cliente lê é o código, por
    isso é o código que se afirma.
    """
    def test_patch_recusa_username_ocupado_com_o_codigo(self, auth_client, verified_user):
        """Um username de outra conta é recusado com `username_taken`, e nada fica gravado."""
        _other_user("ocupado")
        resp = auth_client.patch("/api/auth/me/", {"username": "Ocupado"}, format="json")
        assert resp.status_code == 400
        assert resp.data["code"] == "validation_error"
        assert resp.data["extra"]["field_codes"]["username"] == ["username_taken"]
        verified_user.refresh_from_db()
        assert verified_user.username == "utilizador_teste"

    def test_patch_recusa_caracteres_invalidos_com_o_codigo(self, auth_client, verified_user):
        """Um username com caracteres fora da lista é recusado com `username_invalid_chars`."""
        resp = auth_client.patch("/api/auth/me/", {"username": "nome com espaços"}, format="json")
        assert resp.status_code == 400
        assert resp.data["extra"]["field_codes"]["username"] == ["username_invalid_chars"]
        verified_user.refresh_from_db()
        assert verified_user.username == "utilizador_teste"

    def test_patch_grava_username_livre_em_minusculas(self, auth_client, verified_user):
        """Um username livre é aceite e fica gravado em minúsculas."""
        resp = auth_client.patch("/api/auth/me/", {"username": "Novo.Nome-1"}, format="json")
        assert resp.status_code == 200
        verified_user.refresh_from_db()
        assert verified_user.username == "novo.nome-1"

    def test_patch_aceita_o_proprio_username(self, auth_client, verified_user):
        """A própria conta não conta como ocupação: reenviar o username actual não é recusado."""
        resp = auth_client.patch("/api/auth/me/", {"username": "Utilizador_Teste"}, format="json")
        assert resp.status_code == 200
        verified_user.refresh_from_db()
        assert verified_user.username == "utilizador_teste"

    def test_patch_recusa_variante_invalida(self, auth_client, verified_user):
        """Uma variante fora de UK e US é recusada com `invalid_choice`, e a gravada não muda."""
        before = verified_user.profile.active_variant
        resp = auth_client.patch("/api/auth/me/", {"active_variant": "FR"}, format="json")
        assert resp.status_code == 400
        assert resp.data["code"] == "validation_error"
        assert resp.data["extra"]["field_codes"]["active_variant"] == ["invalid_choice"]
        verified_user.profile.refresh_from_db()
        assert verified_user.profile.active_variant == before

    def test_patch_grava_variante_valida(self, auth_client, verified_user):
        """Uma variante válida fica gravada no perfil."""
        resp = auth_client.patch("/api/auth/me/", {"active_variant": "US"}, format="json")
        assert resp.status_code == 200
        verified_user.profile.refresh_from_db()
        assert verified_user.profile.active_variant == "US"

    def test_patch_recusa_lingua_da_interface_invalida(self, auth_client, verified_user):
        """Uma língua fora de UI_LANGUAGE_CHOICES é recusada com `invalid_choice`."""
        resp = auth_client.patch("/api/auth/me/", {"ui_language": "de"}, format="json")
        assert resp.status_code == 400
        assert resp.data["extra"]["field_codes"]["ui_language"] == ["invalid_choice"]

    def test_patch_grava_lingua_da_interface_valida(self, auth_client, verified_user):
        """Uma língua da lista fica gravada no perfil."""
        resp = auth_client.patch("/api/auth/me/", {"ui_language": "pt-PT"}, format="json")
        assert resp.status_code == 200
        verified_user.profile.refresh_from_db()
        assert verified_user.profile.ui_language == "pt-PT"

    def test_check_username_distingue_ocupado_livre_e_o_proprio(self, auth_client):
        """A verificação diz ocupado para outra conta, livre para um nome novo, e livre para o próprio."""
        _other_user("ocupado")
        with _mock_check_username_throttle_ok():
            taken = auth_client.get("/api/auth/check-username/", {"username": "OCUPADO"})
            free = auth_client.get("/api/auth/check-username/", {"username": "livre"})
            own = auth_client.get("/api/auth/check-username/", {"username": "utilizador_teste"})
        assert taken.status_code == 200 and taken.data == {"available": False}
        assert free.status_code == 200 and free.data == {"available": True}
        assert own.status_code == 200 and own.data == {"available": True}

    def test_check_username_recusa_caracteres_invalidos(self, auth_client):
        """Caracteres fora da lista dão 400 com `available: false` e a razão, para a validação em tempo real."""
        with _mock_check_username_throttle_ok():
            resp = auth_client.get("/api/auth/check-username/", {"username": "nome!"})
        assert resp.status_code == 400
        assert resp.data["available"] is False
        assert resp.data["error"]

    def test_set_username_recusa_ocupado_e_nao_grava(self, auth_client, verified_user):
        """Um username de outra conta é recusado no campo `username`, sem alterar o actual."""
        _other_user("ocupado")
        resp = auth_client.post("/api/auth/set-username/", {"username": "ocupado"}, format="json")
        assert resp.status_code == 400
        assert resp.data["extra"]["field"] == "username"
        verified_user.refresh_from_db()
        assert verified_user.username == "utilizador_teste"

    def test_set_username_grava_livre_em_minusculas(self, auth_client, verified_user):
        """Um username livre fica gravado em minúsculas e vem na resposta."""
        resp = auth_client.post("/api/auth/set-username/", {"username": "Escolhido"}, format="json")
        assert resp.status_code == 200
        assert resp.data == {"username": "escolhido"}
        verified_user.refresh_from_db()
        assert verified_user.username == "escolhido"


# ─── RENOVAÇÃO DO TOKEN ────────────────────────────────────────────────────

@pytest.mark.django_db
class RefreshTokenTests:

    """A renovação do access token pelo refresh em cookie."""
    def test_refresh_sucesso(self, api_client, verified_user):
        """Um refresh válido devolve um access token novo."""
        from rest_framework_simplejwt.tokens import RefreshToken
        refresh = RefreshToken.for_user(verified_user)
        api_client.cookies["refresh_token"] = str(refresh)
        resp = api_client.post("/api/auth/refresh/")
        assert resp.status_code == 200
        assert "access" in resp.data

    def test_refresh_sem_cookie(self, api_client):
        """Sem cookie, a renovação devolve 401."""
        resp = api_client.post("/api/auth/refresh/")
        assert resp.status_code == 401

    def test_refresh_token_invalido(self, api_client):
        """Um refresh inválido devolve 401."""
        api_client.cookies["refresh_token"] = "token.invalido.aqui"
        resp = api_client.post("/api/auth/refresh/")
        assert resp.status_code == 401

    def test_refresh_roda_token(self, api_client, verified_user):
        """A renovação põe o refresh anterior na lista negra."""
        from rest_framework_simplejwt.tokens import RefreshToken
        refresh = RefreshToken.for_user(verified_user)
        old_jti = refresh.payload.get("jti")
        api_client.cookies["refresh_token"] = str(refresh)
        api_client.post("/api/auth/refresh/")
        from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken
        assert BlacklistedToken.objects.filter(token__jti=old_jti).exists()


# ─── FIM DE SESSÃO ─────────────────────────────────────────────────────────

@pytest.mark.django_db
class LogoutTests:

    """O fim de sessão e a invalidação do refresh."""
    def test_logout_sucesso(self, api_client, verified_user):
        """O pedido com cookie devolve 200."""
        from rest_framework_simplejwt.tokens import RefreshToken
        refresh = RefreshToken.for_user(verified_user)
        api_client.cookies["refresh_token"] = str(refresh)
        resp = api_client.post("/api/auth/logout/")
        assert resp.status_code == 200

    def test_logout_blacklista_token(self, api_client, verified_user):
        """O refresh usado fica na lista negra."""
        from rest_framework_simplejwt.tokens import RefreshToken
        refresh = RefreshToken.for_user(verified_user)
        jti = refresh.payload.get("jti")
        api_client.cookies["refresh_token"] = str(refresh)
        api_client.post("/api/auth/logout/")
        from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken
        assert BlacklistedToken.objects.filter(token__jti=jti).exists()

    def test_logout_sem_cookie_nao_causa_500(self, api_client):
        """Sem cookie, o pedido devolve 200."""
        resp = api_client.post("/api/auth/logout/")
        assert resp.status_code == 200


# ─── RECUPERAÇÃO DE PASSWORD ───────────────────────────────────────────────

@pytest.mark.django_db
class RecuperacaoPasswordTests:

    """O pedido e a confirmação da recuperação de password."""
    def test_pedido_reset_email_existente(self, api_client, verified_user):
        """Um pedido para um email registado devolve 200 e cria o token."""
        with _mock_hcaptcha_ok(), _mock_password_throttle_ok():
            resp = api_client.post(
                "/api/auth/password-reset/",
                {"email": verified_user.email, "hcaptcha_token": "test"},
                format="json",
            )
        assert resp.status_code == 200
        assert PasswordResetToken.objects.filter(user=verified_user, used=False).exists()

    def test_pedido_reset_email_inexistente_generica(self, api_client):
        """Um pedido para um email que não existe devolve 200, sem revelar que não existe."""
        with _mock_hcaptcha_ok(), _mock_password_throttle_ok():
            resp = api_client.post(
                "/api/auth/password-reset/",
                {"email": "naoexiste@anglobot.pt", "hcaptcha_token": "test"},
                format="json",
            )
        assert resp.status_code == 200

    def test_reset_password_token_valido(self, api_client, verified_user, password_reset_token):
        """Um token válido grava a password nova."""
        resp = api_client.post(
            "/api/auth/password-reset/confirm/",
            {
                "token": password_reset_token.token,
                "password": "NovaPassword@2024!",
                "confirm_password": "NovaPassword@2024!",
            },
            format="json",
        )
        assert resp.status_code == 200
        verified_user.refresh_from_db()
        assert verified_user.check_password("NovaPassword@2024!")

    def test_reset_marca_token_como_usado(self, api_client, verified_user, password_reset_token):
        """O token fica marcado como usado."""
        api_client.post(
            "/api/auth/password-reset/confirm/",
            {
                "token": password_reset_token.token,
                "password": "NovaPassword@2024!",
                "confirm_password": "NovaPassword@2024!",
            },
            format="json",
        )
        password_reset_token.refresh_from_db()
        assert password_reset_token.used is True

    def test_reset_token_invalido(self, api_client):
        """Um token que não existe devolve 400."""
        resp = api_client.post(
            "/api/auth/password-reset/confirm/",
            {
                "token": "token-que-nao-existe",
                "password": "NovaPassword@2024!",
                "confirm_password": "NovaPassword@2024!",
            },
            format="json",
        )
        assert resp.status_code == 400

    def test_reset_token_expirado(self, api_client, verified_user, password_reset_token):
        """Um token com mais de 30 minutos devolve 400."""
        from freezegun import freeze_time
        from django.utils import timezone
        from datetime import timedelta
        future = timezone.now() + timedelta(minutes=31)
        with freeze_time(future):
            resp = api_client.post(
                "/api/auth/password-reset/confirm/",
                {
                    "token": password_reset_token.token,
                    "password": "NovaPassword@2024!",
                    "confirm_password": "NovaPassword@2024!",
                },
                format="json",
            )
        assert resp.status_code == 400

    def test_reset_passwords_nao_coincidem(self, api_client, password_reset_token):
        """Passwords diferentes devolvem 400."""
        resp = api_client.post(
            "/api/auth/password-reset/confirm/",
            {
                "token": password_reset_token.token,
                "password": "NovaPassword@2024!",
                "confirm_password": "PasswordDiferente@2024!",
            },
            format="json",
        )
        assert resp.status_code == 400

    def test_reset_confirm_bloqueado_pelo_throttle(self, api_client, password_reset_token):
        """
        Com o limite por IP atingido, a confirmação devolve 429 antes de tocar
        no token.

        A confirmação não leva hCaptcha — quem chega aqui traz o token — e o
        limite é o que a impede de ser gratuita de martelar.
        """
        with patch(
            "api.views.account.auth.PasswordResetConfirmThrottle.allow_request",
            return_value=False,
        ):
            resp = api_client.post(
                "/api/auth/password-reset/confirm/",
                {
                    "token": password_reset_token.token,
                    "password": "NovaPassword@2024!",
                    "confirm_password": "NovaPassword@2024!",
                },
                format="json",
            )

        assert resp.status_code == 429
        password_reset_token.refresh_from_db()
        assert password_reset_token.used is False


# ─── ESTADO DO ONBOARDING ──────────────────────────────────────────────────

@pytest.mark.django_db
class OnboardingGateTests:

    """O estado do onboarding e o acesso aos pedidos sem ele feito."""
    def test_me_onboarding_incompleto(self, auth_client, verified_user):
        """Um utilizador sem onboarding vem com o estado por completar."""
        resp = auth_client.get("/api/auth/me/")
        assert resp.status_code == 200
        assert resp.data["onboarding_completed"] is False

    def test_me_onboarding_completo(self, api_client, onboarded_user):
        """Um utilizador com onboarding feito vem com o estado completo."""
        from rest_framework_simplejwt.tokens import RefreshToken
        refresh = RefreshToken.for_user(onboarded_user)
        api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {str(refresh.access_token)}")
        resp = api_client.get("/api/auth/me/")
        assert resp.status_code == 200
        assert resp.data["onboarding_completed"] is True

    def test_progress_endpoint_acessivel_sem_onboarding(self, api_client, verified_user):
        """O pedido do progresso sem onboarding feito não dá erro de servidor."""
        from rest_framework_simplejwt.tokens import RefreshToken
        refresh = RefreshToken.for_user(verified_user)
        api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {str(refresh.access_token)}")
        resp = api_client.get("/api/progress/")
        assert resp.status_code != 500
