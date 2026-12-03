"""
tests/services/test_progress_update.py

services/user/user_progress.py:progress_update — a voz do bot e a aprovação do
Progress Check. BD real (Postgres, via pytest-django).
"""
import pytest

from api.models import CurriculumUnit, UserProgress
from api.services.user.user_progress import progress_update


@pytest.fixture
def two_units(curriculum_unit):
    """As duas primeiras unidades do A1, para haver uma unidade seguinte para onde avançar."""
    second = CurriculumUnit.objects.create(level=curriculum_unit.level, code="a1-u2", title="Family", order=2)
    return curriculum_unit, second


@pytest.fixture
def at_unit_one(verified_user, two_units):
    """Progresso UK de um aluno parado no Progress Check da primeira unidade."""
    first, _second = two_units
    return UserProgress.objects.create(
        user=verified_user, variant="UK", current_roadmap_level="A1", current_level=first.level,
        current_unit=first, current_unit_code=first.code, current_step_id="progress_check",
    )


@pytest.mark.django_db
class ProgressUpdateTests:
    """A actualização do progresso: avanço pelo Progress Check e gravação da voz do bot."""
    def test_aprovar_o_pc_da_unidade_actual_avanca(self, verified_user, at_unit_one):
        """
        Aprovar o Progress Check da unidade actual marca a unidade como concluída e passa o aluno para a
        Introduction da unidade seguinte.
        """
        progress = progress_update(user=verified_user, variant="UK", completed_step="progress_check",
                                   completed_unit="a1-u1")
        assert progress.completed_units == ["a1-u1"]
        assert "a1-u1:progress_check" in progress.completed_steps
        stored = UserProgress.objects.get(pk=at_unit_one.pk)
        assert stored.current_unit_code == "a1-u2" and stored.current_step_id == "lesson_intro"

    def test_o_pc_de_outra_unidade_nao_avanca_a_actual(self, verified_user, at_unit_one):
        """
        O Progress Check de outra unidade fica registado nos steps concluídos, mas não move a unidade actual.
        """
        progress_update(user=verified_user, variant="UK", completed_step="progress_check", completed_unit="a1-u2")
        stored = UserProgress.objects.get(pk=at_unit_one.pk)
        assert stored.current_unit_code == "a1-u1"
        assert "a1-u2:progress_check" in stored.completed_steps

    def test_a_voz_nao_mexe_no_resto(self, verified_user, at_unit_one):
        """Gravar a voz do bot não altera a lista de steps concluídos."""
        UserProgress.objects.filter(pk=at_unit_one.pk).update(completed_steps=["a1-u1:lesson_intro"])
        progress_update(user=verified_user, variant="UK", bot_voice="en-GB-Neural")
        stored = UserProgress.objects.get(pk=at_unit_one.pk)
        assert stored.bot_voice == "en-GB-Neural"
        assert stored.completed_steps == ["a1-u1:lesson_intro"]
