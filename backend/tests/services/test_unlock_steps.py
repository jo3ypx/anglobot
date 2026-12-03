"""
tests/services/test_unlock_steps.py

O comando unlock_steps (api/management/commands/unlock_steps.py) e a marca de
step que ele escreve (services/user/user_progress.py:steps_mark_completed).

O que se verifica é que o percurso fica como ficaria se os steps tivessem sido
feitos: a chave em completed_steps, a data no log, o current_step_id no step
seguinte, e a unidade a avançar pela mesma função da aprovação do Progress
Check. E que o --undo devolve o aluno ao ponto de partida, que é o que deixa
repetir o ensaio.

O --pass-check acrescenta a tentativa aprovada no histórico: uma sessão nova e
marcada, nunca a reescrita de uma que alguém fez. O --pass-exam faz o mesmo
para o exame de nível, mas quem corrige e move o aluno é o exam_complete: o
comando só lhe entrega uma sessão com 100 em todos os componentes.

Com base de dados real (Postgres, via pytest-django). O comando só corre com
DEBUG=True, e os testes ligam-no pela fixture `settings`.
"""
import pytest
from django.core.management import call_command
from django.core.management.base import CommandError

from api.models import CurriculumLevel, CurriculumUnit, ExamSession, ProgressCheckSession, UserProgress
from api.selectors.curriculum.curriculum import LESSON_STEPS


@pytest.fixture
def _debug_on(settings):
    """O comando recusa-se a correr fora do desenvolvimento."""
    settings.DEBUG = True


@pytest.fixture
def roadmap(db):
    """Duas unidades do A1, as duas com os sete steps de lição."""
    level = CurriculumLevel.objects.create(code="A1", title="Beginner", cefr_order=1)
    data = {"steps": list(LESSON_STEPS)}
    first = CurriculumUnit.objects.create(
        level=level, code="A1_U1", title="Greetings", order=1, data=data,
    )
    second = CurriculumUnit.objects.create(
        level=level, code="A1_U2", title="Family", order=2, data=data,
    )
    return level, first, second


@pytest.fixture
def percurso(verified_user, roadmap):
    """O aluno na primeira unidade, no primeiro step e sem nada feito."""
    level, first, _ = roadmap
    return UserProgress.objects.create(
        user=verified_user, variant="UK", current_roadmap_level="A1",
        current_level=level, current_unit=first, current_unit_code=first.code,
        current_step_id="lesson_intro",
    )


@pytest.mark.django_db
class UnlockStepsTests:
    """O que o comando escreve no percurso."""

    def test_marca_os_steps_e_poe_o_aluno_no_seguinte(self, _debug_on, verified_user, percurso):
        """Os steps pedidos ficam concluídos e o aluno fica no step a seguir ao último."""
        call_command("unlock_steps", "--user", verified_user.username,
                     "--steps", "lesson_intro", "vocabulary")

        percurso.refresh_from_db()
        assert percurso.completed_steps == ["A1_U1:lesson_intro", "A1_U1:vocabulary"]
        assert percurso.current_step_id == "grammar_in_context"
        assert [entry["step_key"] for entry in percurso.completed_steps_log] == percurso.completed_steps
        assert all(entry["completed_at"] for entry in percurso.completed_steps_log)

    def test_marcar_um_step_de_tras_nao_recua_o_aluno(self, _debug_on, verified_user, percurso):
        """
        O current_step_id segue o step mais avançado que a unidade tem
        concluído, e não o último da lista pedida.
        """
        call_command("unlock_steps", "--user", verified_user.username, "--steps", "reading")
        call_command("unlock_steps", "--user", verified_user.username, "--steps", "vocabulary")

        percurso.refresh_from_db()
        assert percurso.current_step_id == "listening"

    def test_repetir_nao_duplica(self, _debug_on, verified_user, percurso):
        """Correr duas vezes com os mesmos steps deixa uma linha de cada."""
        for _ in range(2):
            call_command("unlock_steps", "--user", verified_user.username, "--steps", "vocabulary")

        percurso.refresh_from_db()
        assert percurso.completed_steps == ["A1_U1:vocabulary"]
        assert len(percurso.completed_steps_log) == 1

    def test_all_steps_marca_os_que_a_unidade_tem(self, _debug_on, verified_user, percurso):
        """--all-steps não inventa steps: marca os de CurriculumUnit.data."""
        call_command("unlock_steps", "--user", verified_user.username, "--all-steps")

        percurso.refresh_from_db()
        assert percurso.completed_steps == [f"A1_U1:{step}" for step in LESSON_STEPS]

    def test_step_que_a_unidade_nao_tem_e_recusado(self, _debug_on, verified_user, percurso):
        """Um step inexistente dá erro em vez de uma chave que ninguém lê."""
        with pytest.raises(CommandError):
            call_command("unlock_steps", "--user", verified_user.username, "--steps", "pronunciation")

        percurso.refresh_from_db()
        assert percurso.completed_steps == []

    def test_progress_check_nao_se_marca_como_step(self, _debug_on, verified_user, percurso):
        """O 'progress_check' pertence ao --complete-unit, que fecha a unidade com ele."""
        with pytest.raises(CommandError):
            call_command("unlock_steps", "--user", verified_user.username, "--steps", "progress_check")

    def test_complete_unit_fecha_a_unidade_e_avanca(self, _debug_on, verified_user, percurso):
        """A unidade fica concluída e o aluno passa à seguinte, na Introduction."""
        call_command("unlock_steps", "--user", verified_user.username, "--complete-unit")

        percurso.refresh_from_db()
        assert percurso.completed_units == ["A1_U1"]
        assert "A1_U1:progress_check" in percurso.completed_steps
        assert percurso.current_unit_code == "A1_U2"
        assert percurso.current_step_id == "lesson_intro"

    def test_undo_devolve_o_aluno_a_unidade_no_progress_check(self, _debug_on, verified_user, percurso):
        """Desfeita a conclusão, o aluno volta à unidade, pronto a repetir o Progress Check."""
        call_command("unlock_steps", "--user", verified_user.username, "--complete-unit")
        call_command("unlock_steps", "--user", verified_user.username,
                     "--unit", "A1_U1", "--complete-unit", "--undo")

        percurso.refresh_from_db()
        assert percurso.completed_units == []
        assert percurso.completed_steps == []
        assert percurso.completed_units_log == []
        assert percurso.current_unit_code == "A1_U1"
        assert percurso.current_step_id == "progress_check"

    def test_undo_de_steps_tira_a_marca_e_o_log(self, _debug_on, verified_user, percurso):
        """Um step desmarcado sai das duas listas."""
        call_command("unlock_steps", "--user", verified_user.username,
                     "--steps", "vocabulary", "reading")
        call_command("unlock_steps", "--user", verified_user.username,
                     "--steps", "reading", "--undo")

        percurso.refresh_from_db()
        assert percurso.completed_steps == ["A1_U1:vocabulary"]
        assert [entry["step_key"] for entry in percurso.completed_steps_log] == ["A1_U1:vocabulary"]

    def test_dry_run_nao_grava(self, _debug_on, verified_user, percurso):
        """--dry-run diz o que faria e deixa o percurso como estava."""
        call_command("unlock_steps", "--user", verified_user.username,
                     "--all-steps", "--complete-unit", "--dry-run")

        percurso.refresh_from_db()
        assert percurso.completed_steps == []
        assert percurso.completed_units == []
        assert percurso.current_step_id == "lesson_intro"

    def test_sem_nada_a_fazer_e_recusado(self, _debug_on, verified_user, percurso):
        """Sem --steps, --all-steps nem --complete-unit não há comando nenhum."""
        with pytest.raises(CommandError):
            call_command("unlock_steps", "--user", verified_user.username)

    def test_fora_do_desenvolvimento_nao_corre(self, settings, verified_user, percurso):
        """Com DEBUG=False o comando recusa-se, como os outros de teste."""
        settings.DEBUG = False
        with pytest.raises(CommandError):
            call_command("unlock_steps", "--user", verified_user.username, "--all-steps")

    def test_pass_check_escreve_a_tentativa_e_fecha_a_unidade(self, _debug_on, verified_user, percurso):
        """A tentativa aprovada entra no histórico e o aluno avança de unidade."""
        call_command("unlock_steps", "--user", verified_user.username, "--pass-check")

        sessão = ProgressCheckSession.objects.get(user=verified_user, unit__code="A1_U1")
        assert sessão.passed is True
        assert sessão.status == "completed"
        assert sessão.score == 100.0
        assert sessão.completed_at is not None
        assert sessão.demo is False
        # A marca é o que o --undo procura e o que distingue esta tentativa no admin.
        assert sessão.feedback == {"unlocked_by_command": True}

        percurso.refresh_from_db()
        assert percurso.completed_units == ["A1_U1"]
        assert percurso.current_unit_code == "A1_U2"

    def test_pass_check_nao_reescreve_a_tentativa_que_ja_existia(self, _debug_on, verified_user, roadmap, percurso):
        """
        A tentativa chumbada fica como estava: cada tentativa é uma sessão, e
        passar à segunda não apaga a primeira.
        """
        _, unit, _ = roadmap
        chumbada = ProgressCheckSession.objects.create(
            user=verified_user, unit=unit, variant="UK",
            status="failed", score=54.9, passed=False,
        )

        call_command("unlock_steps", "--user", verified_user.username, "--pass-check")

        chumbada.refresh_from_db()
        assert chumbada.score == 54.9
        assert chumbada.passed is False
        assert ProgressCheckSession.objects.filter(user=verified_user).count() == 2

    def test_undo_apaga_so_a_tentativa_deste_comando(self, _debug_on, verified_user, roadmap, percurso):
        """O --undo tira o que o comando escreveu e não toca no resto do histórico."""
        _, unit, _ = roadmap
        chumbada = ProgressCheckSession.objects.create(
            user=verified_user, unit=unit, variant="UK",
            status="failed", score=54.9, passed=False,
        )

        call_command("unlock_steps", "--user", verified_user.username, "--pass-check")
        call_command("unlock_steps", "--user", verified_user.username,
                     "--unit", "A1_U1", "--pass-check", "--undo")

        assert list(ProgressCheckSession.objects.values_list("pk", flat=True)) == [chumbada.pk]
        percurso.refresh_from_db()
        assert percurso.completed_units == []
        assert percurso.current_unit_code == "A1_U1"
        assert percurso.current_step_id == "progress_check"

    def test_conta_sem_percurso_na_variante_e_recusada(self, _debug_on, verified_user, percurso):
        """Pedir a variante errada dá erro em vez de criar percurso nenhum."""
        with pytest.raises(CommandError):
            call_command("unlock_steps", "--user", verified_user.username,
                         "--variant", "US", "--all-steps")


@pytest.fixture
def com_a2(roadmap):
    """Um A2 por cima do A1, para o exame ter nível seguinte para onde abrir."""
    a2 = CurriculumLevel.objects.create(code="A2", title="Elementary", cefr_order=2)
    return CurriculumUnit.objects.create(level=a2, code="A2_U1", title="Travel", order=1)


@pytest.mark.django_db
class UnlockStepsExameTests:
    """O --pass-exam: dar o exame de nível por feito e passado."""

    @pytest.fixture
    def no_fim_do_a1(self, percurso, roadmap):
        """O aluno com as duas unidades do A1 feitas, à espera do exame."""
        _, _, segunda = roadmap
        UserProgress.objects.filter(pk=percurso.pk).update(
            completed_units=["A1_U1", "A1_U2"], current_unit=segunda,
            current_unit_code=segunda.code, current_step_id="level_exam",
        )
        percurso.refresh_from_db()
        return percurso

    def test_abre_o_nivel_seguinte(self, _debug_on, verified_user, com_a2, no_fim_do_a1):
        """A sessão é corrigida pelo exam_complete e o aluno passa ao A2."""
        call_command("unlock_steps", "--user", verified_user.username, "--pass-exam")

        sessão = ExamSession.objects.get(user=verified_user, level="A1")
        assert sessão.status == "completed"
        assert sessão.passed is True
        assert sessão.certified_level == "A1"

        no_fim_do_a1.refresh_from_db()
        assert no_fim_do_a1.current_roadmap_level == "A2"
        assert no_fim_do_a1.current_unit_code == "A2_U1"
        assert no_fim_do_a1.current_step_id == "lesson_intro"
        assert "A1" in no_fim_do_a1.level_tests

    def test_undo_devolve_o_aluno_ao_exame_do_nivel(self, _debug_on, verified_user, com_a2, no_fim_do_a1):
        """Desfeito, o aluno volta ao fim do A1 e a nota sai de level_tests."""
        call_command("unlock_steps", "--user", verified_user.username, "--pass-exam")
        call_command("unlock_steps", "--user", verified_user.username,
                     "--level", "A1", "--pass-exam", "--undo")

        assert not ExamSession.objects.filter(user=verified_user).exists()
        no_fim_do_a1.refresh_from_db()
        assert no_fim_do_a1.current_roadmap_level == "A1"
        assert no_fim_do_a1.current_unit_code == "A1_U2"
        assert no_fim_do_a1.current_step_id == "level_exam"
        assert no_fim_do_a1.level_tests == {}

    def test_undo_devolve_a_posicao_guardada_e_nao_o_fim_do_nivel(
        self, _debug_on, verified_user, com_a2, percurso,
    ):
        """
        Correr o --pass-exam a meio do nível e desfazer devolve o aluno à
        unidade e ao step onde estava, e não à última unidade: o contrário
        deixava-o apontado para uma unidade que não é a dele, e o roadmap
        mostrava a dele como bloqueada.
        """
        # O aluno está na primeira unidade do A1, no Progress Check dela.
        assert percurso.current_unit_code == "A1_U1"
        assert percurso.current_step_id == "lesson_intro"
        UserProgress.objects.filter(pk=percurso.pk).update(current_step_id="progress_check")

        call_command("unlock_steps", "--user", verified_user.username, "--pass-exam")
        call_command("unlock_steps", "--user", verified_user.username,
                     "--level", "A1", "--pass-exam", "--undo")

        percurso.refresh_from_db()
        assert percurso.current_unit_code == "A1_U1"
        assert percurso.current_step_id == "progress_check"
        assert percurso.current_roadmap_level == "A1"
        assert percurso.level_tests == {}

    def test_nivel_inexistente_e_recusado(self, _debug_on, verified_user, no_fim_do_a1):
        """Um código de nível que não existe dá erro em vez de uma sessão órfã."""
        with pytest.raises(CommandError):
            call_command("unlock_steps", "--user", verified_user.username,
                         "--level", "Z9", "--pass-exam")
        assert not ExamSession.objects.exists()

    def test_dry_run_nao_grava(self, _debug_on, verified_user, com_a2, no_fim_do_a1):
        """--dry-run não escreve sessão nenhuma nem move o aluno."""
        call_command("unlock_steps", "--user", verified_user.username, "--pass-exam", "--dry-run")

        assert not ExamSession.objects.exists()
        no_fim_do_a1.refresh_from_db()
        assert no_fim_do_a1.current_roadmap_level == "A1"
