"""
api/services/system/activity_lock.py

Pedir, renovar e largar o ferrolho de actividade de uma conta
(models/system/activity_lock.py).

O ferrolho existe para a mesma conta não ter duas actividades a escrever
progresso ao mesmo tempo, em separadores ou em dispositivos diferentes. Quem
chega primeiro fica com ele; o segundo é recusado e fica a saber que
actividade está aberta, para o ecrã lhe poder dizer.

**Não há tomada de posse.** Um segundo separador não pode expulsar o primeiro:
seria dar-lhe a possibilidade de matar uma tentativa de exame a meio, que é
precisamente o que isto evita. O caminho de saída é largar o ferrolho onde ele
foi pedido, ou esperar que o batimento pare (`STALE_SECONDS`).

A linha expirada é tomada em vez de apagada e recriada: o ferrolho é um por
conta (`OneToOneField`), e tomar a que lá está dispensa a corrida entre apagar
e criar.
"""
from __future__ import annotations

from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from ...models import ActivityLock


def _is_stale(lock: ActivityLock, now) -> bool:
    """A linha deixou de valer por falta de batimento?"""
    return now - lock.heartbeat_at > timedelta(seconds=ActivityLock.STALE_SECONDS)


@transaction.atomic
def activity_lock_claim(*, user, activity: str, holder: str) -> dict:
    """
    Pede o ferrolho para esta conta.

    Devolve `{"held": True}` quando fica com ele — por não haver linha, por a
    que havia ser deste mesmo separador, ou por ela ter expirado. Devolve
    `{"held": False, "activity": <a que está aberta>}` quando outra actividade
    desta conta está viva noutro sítio.

    Args:
        user: a conta.
        activity: a actividade a abrir (ActivityLock.ACTIVITY_CHOICES).
        holder: o identificador do separador que pede.
    """
    now = timezone.now()
    # select_for_update serializa dois pedidos simultâneos da mesma conta: sem
    # ele, dois separadores que carregam ao mesmo tempo liam os dois "livre".
    lock = ActivityLock.objects.select_for_update().filter(user=user).first()

    if lock is None:
        ActivityLock.objects.create(
            user=user, activity=activity, holder=holder, heartbeat_at=now,
        )
        return {"held": True}

    if lock.holder == holder or _is_stale(lock, now):
        lock.activity = activity
        lock.holder = holder
        lock.heartbeat_at = now
        lock.save(update_fields=["activity", "holder", "heartbeat_at"])
        return {"held": True}

    return {"held": False, "activity": lock.activity}


def activity_lock_heartbeat(*, user, holder: str) -> dict:
    """
    Renova o ferrolho deste separador.

    Devolve `{"held": False}` quando a linha já não é dele — expirou e outro
    separador tomou-a. O ecrã que receber isso perdeu o ferrolho e tem de sair
    da actividade, em vez de continuar a escrever por cima de quem lá está
    agora.
    """
    now = timezone.now()
    renovadas = (
        ActivityLock.objects
        .filter(user=user, holder=holder)
        .update(heartbeat_at=now)
    )
    return {"held": bool(renovadas)}


def activity_lock_release(*, user, holder: str) -> None:
    """
    Larga o ferrolho, se for deste separador.

    Largar um que já não é dele não é erro: a linha pode ter expirado e sido
    tomada por outro, e apagá-la aí era tirar o ferrolho a quem o tem.
    """
    ActivityLock.objects.filter(user=user, holder=holder).delete()
