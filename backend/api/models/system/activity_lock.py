"""
api/models/system/activity_lock.py

A actividade que uma conta tem aberta, para a mesma conta não correr duas ao
mesmo tempo em separadores ou dispositivos diferentes.

Uma lição, um Progress Check, um exame de nível, uma conversa livre e um
exercício do Practice escrevem todos no progresso da conta, e dois a correr em
paralelo sobrepõem-se: o segundo grava por cima do que o primeiro tinha
acabado de gravar. É o mesmo princípio da terminação de sessões noutros
dispositivos — uma conta, um sítio a escrever de cada vez.

A linha tem dono e validade. O dono (`holder`) é um identificador do separador
que a pediu, e só ele a renova ou a liberta; a validade é o último batimento.
Sem batimento durante `STALE_SECONDS` a linha deixa de contar e qualquer outro
separador a pode tomar — é o que impede o ferrolho de ficar preso quando um
separador é fechado ou um portátil adormece a meio de uma lição.

Uma conta tem no máximo uma linha (`OneToOneField`): é um ferrolho, não um
histórico. Quem o quer ver em uso é o
services/system/activity_lock.py.
"""
from __future__ import annotations

from django.conf import settings
from django.db import models


class ActivityLock(models.Model):
    """A actividade aberta de uma conta, com o dono e o último batimento."""

    # As actividades que não podem correr duas ao mesmo tempo na mesma conta.
    # O valor é o `purpose` do ChatInterface do frontend, sem tradução.
    ACTIVITY_CHOICES = [
        ("lesson", "Lesson step"),
        ("progress_check", "Progress Check"),
        ("level_exam", "Level exam"),
        ("free-talk", "Free talk"),
        ("practice-bank", "Practice exercises"),
        # O nivelamento não toma ferrolho: corre antes de a conta ter
        # percurso, e é a única actividade sem concorrente possível. O valor
        # fica declarado porque tirá-lo altera `choices` e pede uma migração
        # sem efeito na base de dados.
        ("placement", "Placement test"),
    ]

    # Tempo sem batimento a partir do qual a linha deixa de valer. O mesmo
    # valor do ferrolho do browser (frontend: lib/activityLock.ts), para as
    # duas metades expirarem juntas.
    STALE_SECONDS = 15

    # A conta dona da actividade; uma conta tem no máximo uma linha.
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="activity_lock",
    )
    # Qual a actividade aberta (ACTIVITY_CHOICES).
    activity = models.CharField(max_length=30, choices=ACTIVITY_CHOICES)
    # Identificador do separador que a abriu; só ele renova e liberta.
    holder = models.CharField(max_length=64)
    # Momento do último batimento, renovado enquanto a actividade está aberta.
    heartbeat_at = models.DateTimeField()

    # Data de abertura, preenchida na criação.
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        """Índice do batimento, que é por onde a expiração é procurada."""

        indexes = [
            models.Index(fields=["heartbeat_at"]),
        ]
        verbose_name = "Activity Lock"
        verbose_name_plural = "Activity Locks"

    def __str__(self):
        """Identificação da linha no admin: conta, actividade e batimento."""
        return f"{self.user_id} — {self.activity} @ {self.heartbeat_at:%Y-%m-%d %H:%M:%S}"
