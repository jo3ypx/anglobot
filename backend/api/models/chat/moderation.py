"""
api/models/chat/moderation.py — FreeTalkModeration

Avisos de linguagem ofensiva e o bloqueio de 1 hora, por conta
(services/moderation/strikes.py). O nome da classe é do tempo em que a
moderação só cobria o free talk; hoje o âmbito é a conta inteira. Os avisos
somam-se em qualquer conversa — um step do roadmap, uma aula de exercícios do
Practice ou o free talk —, a contagem é uma só, e à 3.ª ofensa nas últimas 24
horas o bloqueio fecha **cinco** actividades: essas três, mais o exame de nível
e o Progress Check (403, code "chat_blocked"). Fica no servidor para um refresh
ou uma conversa nova não o contornarem.
"""
from django.conf import settings
from django.db import models

from ..base import BaseModel


class FreeTalkModeration(BaseModel):
    """Estado de moderação das conversas de um aluno: avisos e bloqueio em vigor."""

    # Aluno a que o estado pertence; um registo por conta.
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="free_talk_moderation",
    )
    # Momentos (ISO 8601, UTC) dos avisos ainda válidos (últimas 24 horas),
    # ganhos em qualquer conversa da conta.
    warnings = models.JSONField(default=list, blank=True)
    # Quando o aluno perguntou o significado de um palavrão pela 1.ª vez (não
    # conta como aviso; a 2.ª vez nas 24 horas seguintes já conta).
    meaning_asked_at = models.DateTimeField(null=True, blank=True)
    # Até quando as conversas da conta estão bloqueadas — roadmap, Practice e
    # free talk; None sem bloqueio.
    blocked_until = models.DateTimeField(null=True, blank=True)

    class Meta:
        """Nomes apresentados no Django admin."""

        verbose_name = "Free Talk Moderation"
        verbose_name_plural = "Free Talk Moderation"

    def __str__(self) -> str:
        """Identificação da linha no admin: id do aluno e número de avisos válidos."""
        return f"FreeTalkModeration(user={self.user_id}, warnings={len(self.warnings or [])})"
