"""
tests/services/test_level_progression.py

A passagem de nível: quem a faz e quem não a faz.

A regra do percurso é que o Progress Check fecha **unidades** e o exame fecha o
**nível**. São dois serviços diferentes e a fronteira entre eles não tem onde
ser vista a não ser aqui:

  - services/user/user_progress.py:_advance_unit avança para a unidade
    seguinte do nível e, na última, pára no exame (current_step_id
    "level_exam") sem mudar de nível nem subir o current_roadmap_level;
  - services/exam/exam.py:exam_complete sobe o current_roadmap_level, e só
    quando o exame certifica o nível tentado;
  - services/lesson/script/completion.py:step_completion_record fecha a
    unidade **só Introduction**, que não tem Progress Check, e delega nesse
    mesmo _advance_unit o avanço da posição.

O current_roadmap_level é o tecto do que o roadmap mostra
(selectors/curriculum/curriculum.py:roadmap_get) e o cartão do exame é o do
último nível mostrado. Subi-lo antes do exame tirava o cartão do ecrã e o
exame do nível acabado nunca chegava a aparecer.

Com base de dados real (Postgres, via pytest-django).
"""
import pytest

from api.models import CurriculumLevel, CurriculumUnit, ExamSession, UserProgress
from api.services.exam.exam import exam_complete
from api.services.lesson.script.completion import step_completion_record
from api.services.user.user_progress import progress_update


@pytest.fixture
def dois_niveis(db):
    """A1 com duas unidades e A2 com uma, para haver nível seguinte."""
    a1 = CurriculumLevel.objects.create(code="A1", title="Beginner", cefr_order=1)
    a2 = CurriculumLevel.objects.create(code="A2", title="Elementary", cefr_order=2)
    u1 = CurriculumUnit.objects.create(level=a1, code="A1_U1", title="Greetings", order=1)
    u2 = CurriculumUnit.objects.create(level=a1, code="A1_U2", title="Family", order=2)
    CurriculumUnit.objects.create(level=a2, code="A2_U1", title="Travel", order=1)
    return a1, a2, u1, u2


def _percurso(user, *, nivel, unidade, feitas=()):
    """Percurso UK do aluno nessa unidade, no Progress Check dela."""
    return UserProgress.objects.create(
        user=user, variant="UK", placement_level="A1", current_roadmap_level=nivel.code,
        current_level=nivel, current_unit=unidade, current_unit_code=unidade.code,
        current_step_id="progress_check", completed_units=list(feitas),
    )


@pytest.mark.django_db
class ProgressCheckNaoMudaDeNivelTests:
    """O Progress Check fecha unidades e nunca abre o nível seguinte."""

    def test_unidade_do_meio_passa_a_seguinte(self, verified_user, dois_niveis):
        """Havendo unidade a seguir no nível, o aluno vai para a Introduction dela."""
        a1, _a2, u1, _u2 = dois_niveis
        percurso = _percurso(verified_user, nivel=a1, unidade=u1)

        progress_update(user=verified_user, variant="UK",
                        completed_step="progress_check", completed_unit="A1_U1")

        percurso.refresh_from_db()
        assert percurso.current_unit_code == "A1_U2"
        assert percurso.current_step_id == "lesson_intro"
        assert percurso.current_roadmap_level == "A1"

    def test_ultima_unidade_para_no_exame_do_nivel(self, verified_user, dois_niveis):
        """
        Sendo a última unidade, o aluno fica onde está, no exame. O nível não
        muda e o tecto do roadmap também não: é lá que o cartão do exame
        aparece, agora com as unidades todas feitas.
        """
        a1, _a2, _u1, u2 = dois_niveis
        percurso = _percurso(verified_user, nivel=a1, unidade=u2, feitas=["A1_U1"])

        progress_update(user=verified_user, variant="UK",
                        completed_step="progress_check", completed_unit="A1_U2")

        percurso.refresh_from_db()
        assert percurso.current_step_id == "level_exam"
        assert percurso.current_unit_code == "A1_U2"
        assert percurso.current_level.code == "A1"
        assert percurso.current_roadmap_level == "A1"
        assert percurso.completed_units == ["A1_U1", "A1_U2"]


@pytest.mark.django_db
class ExameAbreONivelSeguinteTests:
    """O exame é quem sobe o tecto do roadmap, e só certificando o nível tentado."""

    def _sessao(self, user, *, nota):
        """
        Uma sessão de exame do A1 com os quatro componentes a `nota`. O Use of
        English fica a NULL, como num exame A1 a sério: nesse nível não é um
        componente à parte (ExamSession.is_fully_scored).
        """
        return ExamSession.objects.create(
            user=user, level="A1", variant="UK", status="in_progress",
            reading_score=nota, writing_score=nota, listening_score=nota,
            speaking_score=nota,
        )

    def test_aprovado_no_nivel_tentado_abre_o_seguinte(self, verified_user, dois_niveis):
        """Com o nível tentado atingido, o roadmap passa a mostrar o A2."""
        a1, _a2, _u1, u2 = dois_niveis
        percurso = _percurso(verified_user, nivel=a1, unidade=u2, feitas=["A1_U1", "A1_U2"])
        sessão = self._sessao(verified_user, nota=100.0)

        resultado = exam_complete(user=verified_user, session_id=sessão.id)

        assert resultado["passed"] is True
        assert resultado["reached_target_level"] is True
        percurso.refresh_from_db()
        assert percurso.current_roadmap_level == "A2"
        assert percurso.current_level.code == "A2"
        assert percurso.current_unit_code == "A2_U1"
        assert percurso.current_step_id == "lesson_intro"
        # A chave estrangeira e o código têm de apontar para a mesma unidade: é
        # o código que o roadmap lê, e os dois separados dão um aluno em duas
        # unidades ao mesmo tempo.
        assert percurso.current_unit.code == percurso.current_unit_code

    def test_reprovado_nao_abre_nada(self, verified_user, dois_niveis):
        """Sem certificar nível nenhum, o aluno fica no A1, no exame."""
        a1, _a2, _u1, u2 = dois_niveis
        percurso = _percurso(verified_user, nivel=a1, unidade=u2, feitas=["A1_U1", "A1_U2"])
        UserProgress.objects.filter(pk=percurso.pk).update(current_step_id="level_exam")
        sessão = self._sessao(verified_user, nota=10.0)

        resultado = exam_complete(user=verified_user, session_id=sessão.id)

        assert resultado["passed"] is False
        percurso.refresh_from_db()
        assert percurso.current_roadmap_level == "A1"
        assert percurso.current_level.code == "A1"
        assert percurso.current_step_id == "level_exam"
        # A tentativa fica registada, mesmo sem avançar nada.
        assert "A1" in percurso.level_tests


def _estado_de_step_concluido() -> dict:
    """
    O estado de uma sessão com o step no fim, como o motor o deixa.

    `report` vem preenchido porque é o que o `step_completion_record` grava no
    completed_steps_log; a chave vazia levava-o a recalcular o relatório pelo
    `engine.summary_report`, que lê `state["scores"]`.
    """
    return {
        "report": {"first_try": None, "feedback": None, "objective": "", "objective_i18n": {}},
        "scores": {},
    }


@pytest.mark.django_db
class UnidadeSoIntroducaoTests:
    """
    A unidade só com a Introduction não tem Progress Check, por isso quem a
    fecha é a conclusão do step (services/lesson/script/completion.py). Fecha
    pela mesma porta do Progress Check: o completed_units, o
    completed_units_log e o avanço de _advance_unit.
    """

    def _so_introducao(self, unidade):
        """A unidade marcada como só Introduction, como o _unit.json a marca."""
        unidade.data = {"intro_only": True, "steps": ["lesson_intro"]}
        unidade.save(update_fields=["data"])
        return unidade

    def _na_introducao(self, user, *, nivel, unidade, feitas=()):
        """Percurso UK do aluno na Introduction dessa unidade."""
        percurso = _percurso(user, nivel=nivel, unidade=unidade, feitas=feitas)
        UserProgress.objects.filter(pk=percurso.pk).update(current_step_id="lesson_intro")
        return percurso

    def test_a_ultima_unidade_do_nivel_fecha_e_para_no_exame(self, verified_user, dois_niveis):
        """
        Concluída a Introduction da última unidade do nível, a unidade fica
        concluída — com a entrada no log — e o aluno fica no exame do nível,
        sem o tecto do roadmap subir.
        """
        a1, _a2, _u1, u2 = dois_niveis
        self._so_introducao(u2)
        percurso = self._na_introducao(verified_user, nivel=a1, unidade=u2, feitas=["A1_U1"])

        step_completion_record(
            user=verified_user, unit=u2, variant="UK", step="lesson_intro",
            script={}, state=_estado_de_step_concluido(),
        )

        percurso.refresh_from_db()
        assert percurso.completed_steps == ["A1_U2:lesson_intro"]
        assert percurso.completed_units == ["A1_U1", "A1_U2"]
        # O log acompanha o completed_units: é dele que sai o histórico do
        # perfil e a exportação de dados pessoais.
        assert [linha["unit_code"] for linha in percurso.completed_units_log] == ["A1_U2"]
        assert percurso.current_step_id == "level_exam"
        assert percurso.current_unit_code == "A1_U2"
        assert percurso.current_roadmap_level == "A1"
        assert percurso.current_level.code == "A1"

    def test_uma_unidade_so_introducao_do_meio_passa_a_seguinte(self, verified_user, dois_niveis):
        """
        Não sendo a última do nível, a mesma conclusão leva o aluno à
        Introduction da unidade seguinte, e não ao exame.
        """
        a1, _a2, u1, _u2 = dois_niveis
        self._so_introducao(u1)
        percurso = self._na_introducao(verified_user, nivel=a1, unidade=u1)

        step_completion_record(
            user=verified_user, unit=u1, variant="UK", step="lesson_intro",
            script={}, state=_estado_de_step_concluido(),
        )

        percurso.refresh_from_db()
        assert percurso.completed_units == ["A1_U1"]
        assert percurso.current_unit_code == "A1_U2"
        assert percurso.current_unit.code == "A1_U2"
        assert percurso.current_step_id == "lesson_intro"

    def test_uma_unidade_que_nao_e_a_actual_fecha_sem_mexer_na_posicao(self, verified_user, dois_niveis):
        """
        Uma unidade só Introduction aberta fora da unidade actual fica
        concluída, mas não mexe na posição do aluno: quem põe essa barreira é o
        progress_update.
        """
        a1, _a2, u1, u2 = dois_niveis
        self._so_introducao(u1)
        percurso = self._na_introducao(verified_user, nivel=a1, unidade=u2)

        step_completion_record(
            user=verified_user, unit=u1, variant="UK", step="lesson_intro",
            script={}, state=_estado_de_step_concluido(),
        )

        percurso.refresh_from_db()
        assert percurso.completed_units == ["A1_U1"]
        assert percurso.current_unit_code == "A1_U2"
        assert percurso.current_step_id == "lesson_intro"
