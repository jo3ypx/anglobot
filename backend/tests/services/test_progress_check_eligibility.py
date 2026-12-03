"""
tests/services/test_progress_check_eligibility.py

A regra de quando se pode começar o Progress Check de uma unidade
(services/progress_check/eligibility.py), sem BD.
"""
from api.services.progress_check.eligibility import progress_check_block_reason

# Os steps da unidade e os mesmos steps já concluídos.
STEPS = ["lesson_intro", "vocabulary"]
DONE = ["A1-U1:lesson_intro", "A1-U1:vocabulary"]


def reason(**overrides):
    """
    Chama a regra com um aluno na unidade A1-U1 com todos os steps feitos, trocando só o que o teste indicar.
    """
    args = {
        "unit_code": "A1-U1", "unit_steps": STEPS, "current_unit_code": "A1-U1",
        "completed_units": [], "completed_steps": DONE,
    }
    args.update(overrides)
    return progress_check_block_reason(**args)


class ProgressCheckBlockReasonTests:
    """O motivo que impede o Progress Check de começar."""
    def test_unidade_actual_com_os_steps_todos_pode_comecar(self):
        """Na unidade actual e com os steps todos feitos, não há motivo de bloqueio."""
        assert reason() is None

    def test_unidade_ja_concluida(self):
        """Uma unidade já concluída dá "progress_check_already_passed"."""
        assert reason(completed_units=["A1-U1"]) == "progress_check_already_passed"

    def test_ja_concluida_pesa_mais_do_que_nao_ser_a_actual(self):
        """
        Quando a unidade está concluída e não é a actual, o motivo devolvido é o de já ter sido passada.
        """
        assert reason(completed_units=["A1-U1"], current_unit_code="A1-U2") == "progress_check_already_passed"

    def test_outra_unidade_ou_sem_progresso(self):
        """
        Uma unidade que não é a actual, ou um aluno sem unidade actual, dá "progress_check_not_current_unit".
        """
        assert reason(current_unit_code="A1-U2") == "progress_check_not_current_unit"
        assert reason(current_unit_code=None) == "progress_check_not_current_unit"

    def test_falta_um_step(self):
        """Com steps da unidade por fazer, o motivo é "progress_check_steps_missing"."""
        assert reason(completed_steps=["A1-U1:lesson_intro"]) == "progress_check_steps_missing"

    def test_steps_de_outra_unidade_nao_contam(self):
        """Steps concluídos noutra unidade não contam para os desta: continua a faltar tudo."""
        assert reason(completed_steps=["A1-U2:lesson_intro", "A1-U2:vocabulary"]) == "progress_check_steps_missing"
