"""
tests/services/test_step_completion.py

Regras puras da conclusão de um step pelo servidor
(services/lesson/script/completion.py), sem BD: os steps da unidade pela ordem
das tabs e o step seguinte.
"""
from types import SimpleNamespace

from api.services.lesson.script.completion import next_step_id, unit_steps


class UnitStepsTests:
    """A lista de steps de uma unidade."""
    def test_pela_ordem_das_tabs_e_so_os_que_existem(self):
        """
        Devolve os steps pela ordem das tabs do roadmap, e descarta os nomes que não são steps conhecidos.
        """
        unit = SimpleNamespace(data={"steps": ["reading", "lesson_intro", "vocabulary", "bogus"]})
        assert unit_steps(unit) == ["lesson_intro", "vocabulary", "reading"]

    def test_sem_dados(self):
        """Uma unidade sem dados não tem steps."""
        assert unit_steps(SimpleNamespace(data=None)) == []


class NextStepIdTests:
    """O step que vem a seguir ao que acabou de ser concluído."""
    STEPS = ["lesson_intro", "vocabulary", "grammar_in_context"]

    def test_o_seguinte_da_unidade(self):
        """A meio da unidade, o seguinte é o step a seguir na lista."""
        assert next_step_id(steps=self.STEPS, step="vocabulary", under_construction=False) == "grammar_in_context"

    def test_depois_do_ultimo_vem_o_progress_check(self):
        """Depois do último step da unidade vem o Progress Check."""
        assert next_step_id(steps=self.STEPS, step="grammar_in_context", under_construction=False) == "progress_check"

    def test_numa_unidade_em_construcao_nao_avanca_depois_do_ultimo(self):
        """
        Numa unidade em construção não há Progress Check a seguir ao último step, mas dentro da unidade o
        avanço normal mantém-se.
        """
        assert next_step_id(steps=self.STEPS, step="grammar_in_context", under_construction=True) is None
        assert next_step_id(steps=self.STEPS, step="lesson_intro", under_construction=True) == "vocabulary"
