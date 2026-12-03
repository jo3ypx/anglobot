"""
api/models/system/feature_flag.py

Feature flags editáveis no Django Admin, para ligar e desligar comportamento
sem reiniciar o servidor. São lidos por
selectors/system/feature_flags.py:get_feature_flags.

Flags em uso:
  - "word_of_the_day_manual_refresh": mostra o botão de refresh manual da
    palavra do dia.
  - "exam_guard_disabled": desliga as protecções de integridade do exame, do
    teste de nivelamento e do Progress Check (ecrã inteiro, bloqueio de teclas,
    copiar e colar, detecção de troca de separador e de ecrã estendido —
    hooks/chat/assessment/useAssessmentGuard.ts). Vale para todos os alunos, não por conta.
    Só tem efeito se settings.EXAM_GUARD_TOGGLE_ALLOWED for True: ter "enabled"
    a True na base de dados não chega.
  - "progress_check_unlocked": abre o Progress Check em unidades que ainda não
    estariam disponíveis no percurso; as sessões assim abertas ficam marcadas
    com ProgressCheckSession.demo.

`enabled_until` dá um prazo automático ao flag, para não ficar ligado
indefinidamente.
"""
from __future__ import annotations

from django.db import models
from django.utils import timezone


class FeatureFlag(models.Model):
    """Flag com estado ligado/desligado e prazo opcional."""

    # Identificador do flag, usado no código.
    key = models.SlugField(
        max_length=100,
        unique=True,
        help_text="Identificador único, usado no código (ex: 'exam_guard_disabled').",
    )
    # Estado escolhido no admin; ver is_active() para o valor efectivo.
    enabled = models.BooleanField(default=False)
    # Data a partir da qual o flag volta a contar como desligado.
    enabled_until = models.DateTimeField(
        null=True,
        blank=True,
        help_text=(
            "Opcional. Se preenchido, o flag volta a contar como "
            "desligado automaticamente a partir desta data/hora, mesmo "
            "que 'enabled' continue True — protecção contra esquecer "
            "ligado depois de uma demo."
        ),
    )
    # Descrição do flag apresentada no admin.
    description = models.TextField(
        blank=True,
        help_text="Contexto para quem for mexer nisto no Admin — o que faz, e que risco tem.",
    )
    # Data da última alteração ao flag.
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        """Ordenação alfabética pelo identificador."""

        ordering = ["key"]

    def __str__(self) -> str:
        """Identificação da linha no admin: identificador e estado efectivo."""
        return f"{self.key} ({'ON' if self.is_active() else 'off'})"

    def is_active(self) -> bool:
        """True se o flag está ligado e o prazo (`enabled_until`) ainda não passou."""
        if not self.enabled:
            return False
        if self.enabled_until and timezone.now() >= self.enabled_until:
            return False
        return True
