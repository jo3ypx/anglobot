"""
tests/services/test_feature_flags.py

O trinco mestre e a lista de flags protegidas: o valor efectivo de cada flag
(selectors/system/feature_flags.py:get_feature_flags) e a lista única de que o
admin depende.
"""
import pytest

from api.selectors.system.feature_flags import (
    GUARDED_BY_MASTER_SWITCH,
    KNOWN_FLAGS,
    get_feature_flags,
)


@pytest.mark.django_db
class MasterSwitchTests:
    """As flags protegidas só valem com EXAM_GUARD_TOGGLE_ALLOWED no ambiente."""

    def test_as_protegidas_sao_as_de_integridade(self):
        """
        A lista deriva das chaves: desligar protecções, dispensar a app instalada
        e abrir uma avaliação fora de ordem. As do período de espera ficam de fora
        — não desligam nenhuma protecção.
        """
        assert "exam_guard_disabled" in GUARDED_BY_MASTER_SWITCH
        assert "progress_check_guard_disabled" in GUARDED_BY_MASTER_SWITCH
        assert "placement_guard_disabled" in GUARDED_BY_MASTER_SWITCH
        assert "mobile_placement_unlocked" in GUARDED_BY_MASTER_SWITCH
        assert "level_exam_unlocked" in GUARDED_BY_MASTER_SWITCH
        assert "exam_cooldown_bypassed" not in GUARDED_BY_MASTER_SWITCH
        assert "progress_check_cooldown_bypassed" not in GUARDED_BY_MASTER_SWITCH
        assert "word_of_the_day_manual_refresh" not in GUARDED_BY_MASTER_SWITCH

    def test_o_admin_usa_a_mesma_lista(self):
        """O admin importa a lista do selector, em vez de manter a sua."""
        from api.admin import FeatureFlagAdmin

        assert FeatureFlagAdmin._MASTER_SWITCH_KEYS == GUARDED_BY_MASTER_SWITCH

    def test_sem_o_trinco_as_protegidas_vem_desligadas(self, settings):
        """Mesmo ligadas na base de dados, as protegidas vêm False sem o trinco."""
        from api.models import FeatureFlag

        settings.EXAM_GUARD_TOGGLE_ALLOWED = False
        for key in KNOWN_FLAGS:
            FeatureFlag.objects.update_or_create(key=key, defaults={"enabled": True})

        flags = get_feature_flags()
        assert all(flags[key] is False for key in GUARDED_BY_MASTER_SWITCH)
        # As que não estão protegidas passam na mesma.
        assert flags["exam_cooldown_bypassed"] is True
        assert flags["progress_check_cooldown_bypassed"] is True

    def test_com_o_trinco_as_protegidas_passam(self, settings):
        """Com o trinco no ambiente, a linha da base de dados manda."""
        from api.models import FeatureFlag

        settings.EXAM_GUARD_TOGGLE_ALLOWED = True
        for key in KNOWN_FLAGS:
            FeatureFlag.objects.update_or_create(key=key, defaults={"enabled": True})

        flags = get_feature_flags()
        assert all(flags[key] is True for key in GUARDED_BY_MASTER_SWITCH)

    def test_o_prazo_desliga_a_flag(self, settings):
        """Uma flag com enabled_until passado conta como desligada."""
        from datetime import timedelta

        from django.utils import timezone

        from api.models import FeatureFlag

        settings.EXAM_GUARD_TOGGLE_ALLOWED = True
        FeatureFlag.objects.update_or_create(
            key="exam_guard_disabled",
            defaults={"enabled": True, "enabled_until": timezone.now() - timedelta(minutes=1)},
        )
        assert get_feature_flags()["exam_guard_disabled"] is False
