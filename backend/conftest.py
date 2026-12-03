"""
conftest.py

As fixtures partilhadas por toda a suite de testes. Está na raiz de backend/,
por isso o pytest carrega-as em qualquer ficheiro de tests/ sem as importar.

Três grupos: os clientes de API (anónimo e autenticado), os utilizadores nos
vários estados do onboarding com os tokens que lhes pertencem, e o currículo
mínimo (um nível, uma unidade e o progresso de uma edição) de que os testes de
services e de selectors precisam.
"""
import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from api.models import EmailVerificationToken, PasswordResetToken, UserProfile

User = get_user_model()


# ─── CLIENTES DE API ──────────────────────────────────────────────────────────

@pytest.fixture
def api_client():
    """Cliente da API sem autenticação."""
    return APIClient()


@pytest.fixture
def auth_client(verified_user):
    """Cliente da API autenticado como `verified_user`, por token JWT de acesso."""
    client = APIClient()
    refresh = RefreshToken.for_user(verified_user)
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {str(refresh.access_token)}")
    return client


# ─── UTILIZADORES ─────────────────────────────────────────────────────────────

@pytest.fixture
def user_data():
    """Os dados de registo usados para criar o utilizador de teste."""
    return {
        "email": "teste@anglobot.pt",
        "username": "utilizador_teste",
        "password": "Teste@1234!",
        "first_name": "António",
        "last_name": "Silva",
    }


@pytest.fixture
def unverified_user(db, user_data):
    """Utilizador criado com perfil, sem email verificado e sem onboarding feito."""
    user = User.objects.create_user(
        email=user_data["email"],
        username=user_data["username"],
        password=user_data["password"],
        first_name=user_data["first_name"],
        last_name=user_data["last_name"],
    )
    UserProfile.objects.create(user=user, email_verified=False, onboarding_completed=False)
    return user


@pytest.fixture
def verified_user(unverified_user):
    """O mesmo utilizador com o email verificado e o onboarding ainda por fazer."""
    profile = unverified_user.profile
    profile.email_verified = True
    profile.save(update_fields=["email_verified"])
    return unverified_user


@pytest.fixture
def onboarded_user(verified_user):
    """O mesmo utilizador com o email verificado e o onboarding concluído."""
    profile = verified_user.profile
    profile.onboarding_completed = True
    profile.save(update_fields=["onboarding_completed"])
    return verified_user


@pytest.fixture
def verification_token(unverified_user):
    """Token de verificação de email por usar, do utilizador não verificado."""
    return EmailVerificationToken.create_for_user(unverified_user)


@pytest.fixture
def password_reset_token(verified_user):
    """Token de reposição de password por usar, do utilizador verificado."""
    return PasswordResetToken.create_for_user(verified_user)


@pytest.fixture
def superuser(db):
    """Superutilizador com perfil verificado e onboarding concluído."""
    user = User.objects.create_superuser(
        email="admin@anglobot.pt",
        username="admin",
        password="Admin@9999!",
    )
    UserProfile.objects.create(user=user, email_verified=True, onboarding_completed=True)
    return user


# ─── CURRÍCULO E PROGRESSO ────────────────────────────────────────────────────

@pytest.fixture
def curriculum_unit(db):
    """A primeira unidade do A1 ("a1-u1"), com o nível criado por baixo dela."""
    from api.models import CurriculumLevel, CurriculumUnit

    level = CurriculumLevel.objects.create(code="A1", title="Beginner", cefr_order=1)
    return CurriculumUnit.objects.create(level=level, code="a1-u1", title="Greetings", order=1)


@pytest.fixture
def progress(verified_user):
    """Progresso UK do utilizador verificado, no A1 e sem nada feito."""
    from api.models import UserProgress

    return UserProgress.objects.create(
        user=verified_user, variant="UK", current_roadmap_level="A1",
    )
