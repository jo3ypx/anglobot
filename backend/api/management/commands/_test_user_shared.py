"""
api/management/commands/_test_user_shared.py

Lógica partilhada por create_test_user_at_step e
create_test_user_from_placement: criar ou repor o User e o UserProfile com
os dados que o onboarding real recolhe, e calcular a lista de steps de uma
unidade tal como o roadmap a vê.

O prefixo "_" impede o Django de registar este módulo como comando.
"""
from __future__ import annotations

import random

from django.contrib.auth import get_user_model
from django.utils import timezone

from api.selectors.curriculum.curriculum import LESSON_STEPS

User = get_user_model()

# Os steps de uma unidade construída, pela ordem das lições.
DEFAULT_UNIT_STEPS = list(LESSON_STEPS)

# Prefixo das vozes do bot (services/tts/tts.py:VOICE_MODELS) por variante.
VOICE_PREFIX_BY_VARIANT = {"UK": "en-GB-", "US": "en-US-"}

# URL de avatar gerado usado quando o utilizador não tem avatar.
AVATAR_URL_TEMPLATE = "https://api.dicebear.com/9.x/notionists/svg?seed={username}"


def unit_steps(unit) -> list[str]:
    """
    Steps de lição de uma unidade, pela ordem do roadmap.

    CurriculumUnit.data["steps"] (escrito por load_lessons: só os guiões do
    motor das lições; vazio numa unidade sem nenhum). Não inclui
    "progress_check".
    """
    steps = (unit.data or {}).get("steps") if unit is not None else None
    return list(steps or [])


def completed_step_keys(unit, steps: list[str]) -> list[str]:
    """Chaves de UserProgress.completed_steps no formato "<unit_code>:<step>"."""
    return [f"{unit.code}:{step}" for step in steps]


def pick_bot_voice(variant: str) -> str:
    """
    Voz aleatória de VOICE_MODELS com o sotaque da variante.

    Se não houver nenhuma voz com o prefixo da variante, escolhe entre todas.
    """
    from api.services.tts.tts import VOICE_MODELS

    prefix = VOICE_PREFIX_BY_VARIANT.get(variant.upper(), "")
    candidates = [voice for voice in VOICE_MODELS if voice.startswith(prefix)] or list(VOICE_MODELS)
    return random.choice(candidates)


def setup_test_user_account(
    *, username: str, email: str, password: str, variant: str,
    native_language: str, no_reset_password: bool, display_name: str,
):
    """
    Cria ou actualiza o User e o UserProfile de um utilizador de teste com o
    onboarding concluído.

    Preenche o que os ecrãs de onboarding exigem: nome (first/last name a
    partir de display_name), termos aceites, avatar (URL gerado se não houver
    avatar), interesses (amostra de 2 a 4 Interest activos, só se o perfil
    ainda não tiver) e email verificado.

    Args:
        username:          username do utilizador.
        email:             email (sempre actualizado).
        password:          password a definir.
        variant:           variante activa do perfil ("UK"/"US").
        native_language:   valor de UserProfile.native_language.
        no_reset_password: se True e o utilizador já existir, mantém a password.
        display_name:      nome mostrado; a primeira palavra vai para first_name
                           e o resto para last_name.

    Returns:
        (user, profile, bot_voice, created, interests_warning):
          - bot_voice: voz escolhida por pick_bot_voice, ainda não gravada —
            cada comando decide se a aplica ao UserProgress.
          - created: True se o User foi criado agora.
          - interests_warning: mensagem quando há menos de 2 Interest activos
            e os interesses não puderam ser preenchidos; None caso contrário.
    """
    from api.models import Interest, UserProfile

    user, created = User.objects.get_or_create(username=username, defaults={"email": email})

    name_parts = display_name.split(None, 1)
    user.first_name = name_parts[0] if name_parts else "Test"
    user.last_name = name_parts[1] if len(name_parts) > 1 else ""
    if created or not no_reset_password:
        user.set_password(password)
    user.email = email
    user.save()

    profile, _ = UserProfile.objects.get_or_create(user=user)
    profile.display_name = display_name
    profile.native_language = native_language
    # Nas contas de teste a interface segue a língua materna, que é o caso
    # mais útil para conferir traduções; no onboarding real são escolhas
    # independentes.
    profile.ui_language = native_language
    profile.active_variant = variant
    profile.email_verified = True
    profile.onboarding_completed = True
    if not profile.terms_accepted:
        profile.terms_accepted = True
        profile.terms_accepted_at = timezone.now()
    if not profile.avatar and not profile.avatar_url:
        profile.avatar_url = AVATAR_URL_TEMPLATE.format(username=username)

    interests_warning = None
    if not profile.interests:
        active_slugs = list(Interest.objects.filter(active=True).values_list("slug", flat=True))
        if len(active_slugs) < 2:
            interests_warning = (
                "Menos de 2 Interest activos — corre 'python manage.py load_interests'. "
                "Interesses não preenchidos."
            )
        else:
            profile.interests = random.sample(active_slugs, min(len(active_slugs), random.randint(2, 4)))
    profile.save()

    return user, profile, pick_bot_voice(variant), created, interests_warning


def reset_user_activity(user) -> None:
    """
    Apaga toda a actividade do utilizador (chat, aprendizagem, gravações e
    sessões de exame/Progress Check), com a mesma lógica de flush_user_activity.
    """
    from .flush_user_activity import ALL_CATEGORIES, Command as FlushUserActivity

    FlushUserActivity()._execute([user.id], ALL_CATEGORIES, keep_recordings=False)
