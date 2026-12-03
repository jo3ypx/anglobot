"""
api/selectors/account/auth.py

Consultas de leitura da autenticação e do perfil: procura de contas, verificação
de username e montagem do perfil enviado ao frontend.
"""
from __future__ import annotations

from django.conf import settings
from django.contrib.auth.models import User

from ..user.progress import (
    completed_lessons_get, completed_steps_by_unit_get, effective_streak, progress_get, total_words_get,
)
from ...serializers.account.auth import UserProfileSerializer


def user_get_by_email(*, email: str) -> User | None:
    """Conta com este email, ignorando maiúsculas; None se não existir."""
    return User.objects.filter(email__iexact=email).first()


def user_get_by_id(*, user_id) -> User | None:
    """Conta com esta chave primária; None se não existir."""
    return User.objects.filter(pk=user_id).first()


def username_is_taken(*, username: str, exclude_user_id=None) -> bool:
    """
    True se o username já estiver ocupado, ignorando maiúsculas.

    Args:
        username: o username a verificar.
        exclude_user_id: conta a excluir da procura, para um utilizador poder
            manter o seu próprio username.
    """
    # qs: contas com este username, sem a conta excluída.
    qs = User.objects.filter(username__iexact=username)
    if exclude_user_id is not None:
        qs = qs.exclude(pk=exclude_user_id)
    return qs.exists()


def profile_response_build(*, profile, request=None) -> dict:
    """
    Monta o perfil devolvido pelos endpoints de conta.

    Junta os campos de UserProfileSerializer ao URL absoluto do avatar, à
    variante activa e aos dados do progresso dessa variante (nível, lições
    concluídas, sequência de dias e total de palavras). Sem progresso criado,
    devolve os valores por omissão dos mesmos campos.

    Args:
        profile: o UserProfile a serializar.
        request: o pedido actual, usado para construir o URL absoluto do avatar;
            sem ele, o URL é construído a partir de settings.FRONTEND_URL.
    """
    # data: campos do perfil, aos quais são acrescentados os campos calculados.
    data = UserProfileSerializer(profile).data

    if profile.avatar:
        url = profile.avatar.url
        data["avatar"] = (
            request.build_absolute_uri(url)
            if request is not None
            else f"{settings.FRONTEND_URL.rstrip('/')}{url}"
        )
    elif profile.avatar_url:
        data["avatar"] = profile.avatar_url
    else:
        data["avatar"] = None

    data["active_variant"] = profile.active_variant

    progress = progress_get(user=profile.user, variant=profile.active_variant)
    if progress:
        current_level = getattr(progress, "current_level", None)
        data["cefr_level"] = current_level.code if current_level else progress.current_roadmap_level
        # Unidades concluídas, com a data de conclusão.
        data["completed_lessons"] = completed_lessons_get(progress=progress)
        # As mesmas conclusões com os steps de cada unidade em detalhe.
        data["completed_units_detail"] = completed_steps_by_unit_get(progress=progress)
        # Sequência de dias actual, já ajustada ao fuso do aluno, e a mais longa
        # alguma vez atingida.
        data["day_streak"] = effective_streak(progress=progress, profile=profile)
        data["longest_streak"] = progress.longest_streak
        # Palavras das fichas de vocabulário das unidades cujo step de
        # vocabulário está concluído, sem repetidas e nesta variante. As
        # guardadas na palavra do dia não entram (total_words_get).
        data["total_words"] = total_words_get(progress=progress)
    else:
        data["cefr_level"] = "A1"
        data["completed_lessons"] = []
        data["completed_units_detail"] = []
        data["day_streak"] = 0
        data["longest_streak"] = 0
        data["total_words"] = 0

    return data
