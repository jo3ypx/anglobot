"""
tests/services/test_assessment_technical_failure.py

Uma avaria da correcção automática não dá nota: marca a tentativa.

É a política que fecha o buraco entre `ScoringUnavailable`
(core/exceptions.py, levantada pelos motores de services/ai/engines/) e a
sessão da avaliação. Nem zero, que penaliza o aluno por uma avaria do
servidor, nem nota neutra, que lhe dá pontos que não ganhou: a tentativa fica
sem resultado e com direito a repetir.

O que estes testes prendem:

  - a sessão fica em "technical_failure" e nenhum componente recebe nota,
    porque `ExamSession.is_fully_scored` decide por `is not None` e um zero de
    avaria passaria por componente pontuado e fecharia a prova;
  - o erro que sobe traz o código `scoring_unavailable`, que é o que o
    frontend traduz (frontend/src/lib/apiErrors.ts);
  - "technical_failure" é o único estado que os dois selectores do período de
    espera excluem, e é isso que torna a política aceitável.

A última classe fecha o caminho de ponta a ponta: do motor em baixo até à
sessão marcada, pelas três funções de pontuação. Chegar a elas exige um exame
ligado à sessão, e é isso que a fixture `exame_de_writing` monta.

Corre com base de dados: as sessões são linhas.
"""
import pytest

from api.core.exceptions import ApplicationError, ScoringUnavailable
from api.models import ExamSession, ProgressCheckSession
from api.models.exam.level_exam import Exam, ExamExercise
from api.models.progress_check.progress_check_exam import (
    ProgressCheckExam,
    ProgressCheckExercise,
)
from api.selectors.exam.exam import exam_recent_session_get
from api.selectors.progress_check.progress_check import (
    progress_check_recent_session_get,
)
from api.services.exam.exam import _assessment_technical_failure as exame_falha
from api.services.exam.exam import exam_score_module, exam_submit_speaking
from api.services.progress_check.progress_check import (
    _assessment_technical_failure as pc_falha,
)
from api.services.progress_check.progress_check import progress_check_score_module


class ExameTests:
    """A política no serviço do exame de nível."""

    @pytest.fixture
    def sessao(self, verified_user, db):
        """Uma sessão de exame do A1 a decorrer, sem nota nenhuma."""
        return ExamSession.objects.create(
            user=verified_user, level="A1", variant="UK",
            status="in_progress", current_module="writing",
        )

    def test_marca_a_sessao_e_nao_lhe_poe_nota(self, sessao):
        """A sessão passa a falha técnica e continua sem componente pontuado."""
        exame_falha(sessao, ScoringUnavailable("motor em baixo"))

        sessao.refresh_from_db()
        assert sessao.status == "technical_failure"
        assert sessao.writing_score is None
        assert sessao.speaking_score is None

    def test_o_erro_traz_o_codigo_que_o_frontend_le(self, sessao):
        """
        O código é `scoring_unavailable`, e o estado HTTP é 503.

        Sem o código, o aluno via a mensagem genérica do contexto e não sabia
        que a tentativa não contou.
        """
        erro = exame_falha(sessao, ScoringUnavailable("motor em baixo"))

        assert isinstance(erro, ApplicationError)
        assert erro.code == "scoring_unavailable"
        assert erro.extra["status"] == 503

    def test_a_falha_tecnica_nao_gasta_o_periodo_de_espera(
        self, verified_user, sessao,
    ):
        """
        Uma tentativa marcada assim não conta para os sete dias.

        É o que torna a política aceitável: o aluno não leva nota, mas também
        não espera uma semana por uma avaria que não é dele.
        """
        exame_falha(sessao, ScoringUnavailable("motor em baixo"))

        assert exam_recent_session_get(user=verified_user, level="A1") is None


class ProgressCheckTests:
    """A mesma política, no outro serviço das avaliações."""

    @pytest.fixture
    def sessao(self, verified_user, curriculum_unit, db):
        """Uma sessão de Progress Check a decorrer."""
        return ProgressCheckSession.objects.create(
            user=verified_user, unit=curriculum_unit, variant="UK",
            status="in_progress", current_module="speaking",
        )

    def test_marca_a_sessao_e_nao_lhe_poe_nota(self, sessao):
        """A sessão passa a falha técnica e nenhum módulo recebe nota."""
        pc_falha(sessao, ScoringUnavailable("motor em baixo"))

        sessao.refresh_from_db()
        assert sessao.status == "technical_failure"
        assert sessao.speaking_score is None
        assert sessao.passed is False

    def test_o_erro_traz_o_codigo_que_o_frontend_le(self, sessao):
        """O mesmo código e o mesmo estado HTTP do exame."""
        erro = pc_falha(sessao, ScoringUnavailable("motor em baixo"))

        assert erro.code == "scoring_unavailable"
        assert erro.extra["status"] == 503

    def test_a_falha_tecnica_nao_gasta_o_periodo_de_espera(
        self, verified_user, curriculum_unit, sessao,
    ):
        """A mesma dispensa da espera, no selector do Progress Check."""
        pc_falha(sessao, ScoringUnavailable("motor em baixo"))

        assert progress_check_recent_session_get(
            user=verified_user, unit=curriculum_unit, variant="UK",
        ) is None


class DePontaAPontaTests:
    """
    Do motor em baixo até à sessão marcada, pelas funções que a app chama.

    É o que prende a ligação entre o `ScoringUnavailable` dos motores e o
    `try/except` dos dois serviços. Sem esta classe, tirar o `try/except` não
    fazia falhar nada.
    """

    @pytest.fixture
    def sessao_exame(self, verified_user, db):
        """Sessão de exame do A1 a decorrer, no módulo de Writing."""
        return ExamSession.objects.create(
            user=verified_user, level="A1", variant="UK",
            status="in_progress", current_module="writing",
        )

    @pytest.fixture
    def exame_de_writing(self, sessao_exame):
        """
        Um exame de Writing com um exercício de ensaio, ligado à sessão.

        É o mínimo que o `exam_score_module` exige para chegar ao motor: sem o
        exame ligado usaria os exercícios activos do nível, e sem exercício
        nenhum o ciclo não corre e o motor nunca é chamado.
        """
        exercicio = ExamExercise.objects.create(
            level="A1", variant="UK", module="writing",
            part=1, number=1, exercise_type="essay",
            instructions="Write an essay.", content={},
        )
        exame = Exam.objects.create(level="A1", variant="UK", module="writing")
        exame.exercises.add(exercicio)
        sessao_exame.writing_exam = exame
        sessao_exame.save(update_fields=["writing_exam"])
        return exame

    def test_writing_do_motor_ate_a_sessao_marcada(
        self, verified_user, sessao_exame, exame_de_writing, monkeypatch,
    ):
        """
        O motor do Writing em baixo marca a tentativa e não grava nota.

        É o defeito que esta política fecha: os zeros entravam como nota, o
        `is_fully_scored` dava a prova por pontuada e o exame fechava com eles.
        """
        monkeypatch.setattr(
            "api.services.ai.engines.writing_scoring.ollama_chat",
            lambda **kwargs: (_ for _ in ()).throw(RuntimeError("ollama em baixo")),
        )

        with pytest.raises(ApplicationError) as erro:
            exam_score_module(
                user=verified_user, session_id=sessao_exame.id,
                module="writing", answers={"1-essay": "texto do aluno"},
            )

        assert erro.value.code == "scoring_unavailable"
        sessao_exame.refresh_from_db()
        assert sessao_exame.status == "technical_failure"
        assert sessao_exame.writing_score is None

    def test_speaking_do_motor_ate_a_sessao_marcada(
        self, verified_user, sessao_exame, monkeypatch,
    ):
        """
        O mesmo pelo Speaking, que é pontuado por outra função.

        Não precisa de exame ligado: o `exam_submit_speaking` pontua a partir
        da transcrição que o cliente envia.
        """
        monkeypatch.setattr(
            "api.services.ai.engines.speaking_scoring.ollama_chat",
            lambda **kwargs: (_ for _ in ()).throw(RuntimeError("ollama em baixo")),
        )

        with pytest.raises(ApplicationError) as erro:
            exam_submit_speaking(
                user=verified_user, session_id=sessao_exame.id,
                transcript="what the learner said",
            )

        assert erro.value.code == "scoring_unavailable"
        sessao_exame.refresh_from_db()
        assert sessao_exame.status == "technical_failure"
        assert sessao_exame.speaking_score is None

    def test_progress_check_do_motor_ate_a_sessao_marcada(
        self, verified_user, curriculum_unit, monkeypatch,
    ):
        """
        O mesmo no Progress Check, que é o outro serviço e o outro gémeo.

        A transcrição tem de sair não vazia, senão o motor não é chamado: sem
        respostas faladas a nota é 0 por o aluno não ter falado, e isso é uma
        nota e não uma avaria.
        """
        exercicio = ProgressCheckExercise.objects.create(
            unit=curriculum_unit, variant="UK", module="speaking",
            part=1, number=1, exercise_type="interview_and_picture_discussion",
            instructions="Answer the questions.", content={},
        )
        exame = ProgressCheckExam.objects.create(
            unit=curriculum_unit, variant="UK", module="speaking",
        )
        exame.exercises.add(exercicio)
        sessao = ProgressCheckSession.objects.create(
            user=verified_user, unit=curriculum_unit, variant="UK",
            status="in_progress", current_module="speaking",
            speaking_exam=exame,
        )
        monkeypatch.setattr(
            "api.services.ai.engines.speaking_scoring.ollama_chat",
            lambda **kwargs: (_ for _ in ()).throw(RuntimeError("ollama em baixo")),
        )

        with pytest.raises(ApplicationError) as erro:
            progress_check_score_module(
                user=verified_user, session_id=sessao.id, module="speaking",
                answers={"1-A-1": "what the learner said"},
            )

        assert erro.value.code == "scoring_unavailable"
        sessao.refresh_from_db()
        assert sessao.status == "technical_failure"
        assert sessao.speaking_score is None
