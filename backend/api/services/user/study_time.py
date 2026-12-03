"""
api/services/user/study_time.py

O relógio de estudo: o tempo confirmado que o browser envia de 30 em 30
segundos (POST /api/progress/study-ping/, hooks/study/useStudyClock.ts).

O browser só conta tempo confirmado: o tempo entre duas interacções conta
quando a segunda chega, uma pausa de mais de 5 minutos não conta, o áudio e a
gravação contam sozinhos. O servidor não confia no número às cegas: soma no
máximo o tempo real desde o último envio aceite (UserProgress.last_study_at) e
nunca mais do que MAX_PING_SECONDS de uma vez. Isto também impede contar a
dobrar com dois separadores abertos — os dois partilham o mesmo last_study_at.

O dia é o dia local do aluno: o fuso do browser vem em cada envio e fica no
perfil (UserProfile.timezone). O tempo soma-se ao UserProgress da variante
activa e ao StudyDay desse dia.
"""
from __future__ import annotations

from datetime import date
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from django.db import transaction
from django.db.models import F
from django.utils import timezone

from ...models import StudyDay, UserProfile, UserProgress

# Um envio nunca soma mais do que isto. O browser envia de 30 em 30 segundos;
# um envio que falhou acumula para o seguinte, até este tecto.
MAX_PING_SECONDS = 5 * 60


def valid_timezone(name: str) -> str:
    """O nome IANA se o `zoneinfo` o conhecer (até 64 caracteres), senão ""."""
    name = (name or "").strip()
    if not name or len(name) > 64:
        return ""
    try:
        ZoneInfo(name)
    except (ZoneInfoNotFoundError, ValueError):
        return ""
    return name


def local_today(profile: UserProfile | None) -> date:
    """O dia de hoje no fuso guardado no perfil; UTC sem fuso válido."""
    name = valid_timezone(getattr(profile, "timezone", "") or "")
    now = timezone.now()
    if name:
        return now.astimezone(ZoneInfo(name)).date()
    return now.date()


def credited_seconds(*, seconds: int, elapsed: float | None) -> int:
    """
    Os segundos a somar de um envio: o que o browser confirmou, no máximo o
    tempo real desde o último envio aceite (sem envio anterior, sem esse
    limite) e nunca mais do que MAX_PING_SECONDS.
    """
    seconds = max(0, int(seconds))
    if elapsed is not None:
        seconds = min(seconds, max(0, int(elapsed)))
    return min(seconds, MAX_PING_SECONDS)


def study_ping(*, user, seconds: int, tz_name: str = "") -> dict:
    """
    Soma um envio do relógio de estudo.

    Returns:
        {"credited": segundos somados, "total_study_seconds": total da variante}
    """
    from .user_progress import record_daily_activity

    profile = UserProfile.objects.filter(user=user).first()
    tz_name = valid_timezone(tz_name)
    if profile and tz_name and profile.timezone != tz_name:
        profile.timezone = tz_name
        profile.save(update_fields=["timezone"])
    variant = profile.active_variant if profile else "UK"

    with transaction.atomic():
        progress = UserProgress.objects.select_for_update().filter(user=user, variant=variant).first()
        if progress is None:
            return {"credited": 0, "total_study_seconds": 0}
        now = timezone.now()
        elapsed = (now - progress.last_study_at).total_seconds() if progress.last_study_at else None
        credit = credited_seconds(seconds=seconds, elapsed=elapsed)
        if credit <= 0:
            return {"credited": 0, "total_study_seconds": progress.total_study_seconds}
        progress.total_study_seconds += credit
        progress.last_study_at = now
        progress.save(update_fields=["total_study_seconds", "last_study_at"])
        day, _ = StudyDay.objects.get_or_create(user=user, variant=variant, date=local_today(profile))
        StudyDay.objects.filter(pk=day.pk).update(seconds=F("seconds") + credit)

    record_daily_activity(user=user)
    return {"credited": credit, "total_study_seconds": progress.total_study_seconds}
