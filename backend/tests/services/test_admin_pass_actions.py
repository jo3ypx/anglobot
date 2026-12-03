"""
tests/services/test_admin_pass_actions.py

As acções do admin que marcam uma tentativa como aprovada
(ProgressCheckSessionAdmin.mark_passed e ExamSessionAdmin.mark_passed_full_score).

O que se verifica é a fronteira entre os dois registos: a tentativa vive na
sessão, o percurso vive no UserProgress, e estas acções escrevem a primeira e
não a segunda. O texto de confirmação delas dizia o contrário — prometia que o
aluno passava a unidade e subia de nível —, e é essa promessa que estes testes
impedem de voltar.

Quem avança o percurso é progress_update (a aprovação real do Progress Check,
a acção \"Mark current unit as completed\" e o comando unlock_steps) e
exam_complete (o exame, quando é feito).

Com base de dados real (Postgres, via pytest-django).
"""
import pytest

from api.models import (
    CurriculumLevel,
    CurriculumUnit,
    ExamSession,
    ProgressCheckSession,
    UserProgress,
)


@pytest.fixture
def roadmap(db):
    """Duas unidades do A1 e um A2 por cima, para haver para onde avançar."""
    a1 = CurriculumLevel.objects.create(code="A1", title="Beginner", cefr_order=1)
    CurriculumLevel.objects.create(code="A2", title="Elementary", cefr_order=2)
    first = CurriculumUnit.objects.create(level=a1, code="A1_U1", title="Greetings", order=1)
    CurriculumUnit.objects.create(level=a1, code="A1_U2", title="Family", order=2)
    return a1, first


@pytest.fixture
def percurso(verified_user, roadmap):
    """O aluno na primeira unidade do A1, sem nada concluído."""
    a1, first = roadmap
    return UserProgress.objects.create(
        user=verified_user, variant="UK", current_roadmap_level="A1",
        current_level=a1, current_unit=first, current_unit_code=first.code,
        current_step_id="progress_check",
    )


def _run(monkeypatch, admin_class, model, action_name, queryset):
    """Corre a acção do admin sobre `queryset`, saltando a página de confirmação."""
    from unittest.mock import Mock

    import api.admin as admin_module
    from django.contrib.admin.sites import AdminSite

    # A página de confirmação é desenhada no 1.º pedido e a acção devolve-a sem
    # fazer nada; None é o "já confirmado", que é o que aqui interessa correr.
    monkeypatch.setattr(admin_module, "confirmation_page", lambda *args, **kwargs: None)
    instance = admin_class(model, AdminSite())
    instance.message_user = Mock()
    getattr(instance, action_name)(Mock(), queryset)


@pytest.mark.django_db
class ProgressCheckMarkPassedTests:
    """A acção que dá o Progress Check por aprovado."""

    def test_reescreve_a_tentativa(self, monkeypatch, verified_user, roadmap, percurso):
        """A sessão fica a 100, aprovada e concluída."""
        from api.admin import ProgressCheckSessionAdmin

        _, unit = roadmap
        session = ProgressCheckSession.objects.create(
            user=verified_user, unit=unit, variant="UK",
            status="failed", score=54.9, passed=False,
        )

        _run(monkeypatch, ProgressCheckSessionAdmin, ProgressCheckSession, "mark_passed",
             ProgressCheckSession.objects.filter(pk=session.pk))

        session.refresh_from_db()
        assert session.score == 100.0
        assert session.passed is True
        assert session.status == "completed"

    def test_nao_avanca_o_percurso(self, monkeypatch, verified_user, roadmap, percurso):
        """
        A unidade continua por concluir e o aluno continua nela: o percurso é
        do progress_update, que esta acção não chama.
        """
        from api.admin import ProgressCheckSessionAdmin

        _, unit = roadmap
        session = ProgressCheckSession.objects.create(
            user=verified_user, unit=unit, variant="UK",
            status="failed", score=54.9, passed=False,
        )

        _run(monkeypatch, ProgressCheckSessionAdmin, ProgressCheckSession, "mark_passed",
             ProgressCheckSession.objects.filter(pk=session.pk))

        percurso.refresh_from_db()
        assert percurso.completed_units == []
        assert percurso.completed_steps == []
        assert percurso.current_unit_code == "A1_U1"


@pytest.mark.django_db
class ExamMarkPassedTests:
    """A acção que dá o exame de nível por aprovado com 100%."""

    def test_reescreve_a_tentativa(self, monkeypatch, verified_user, roadmap, percurso):
        """As notas do nível ficam a 100 e a sessão certifica o nível tentado."""
        from api.admin import ExamSessionAdmin

        session = ExamSession.objects.create(
            user=verified_user, level="A1", variant="UK", status="in_progress",
        )

        _run(monkeypatch, ExamSessionAdmin, ExamSession, "mark_passed_full_score",
             ExamSession.objects.filter(pk=session.pk))

        session.refresh_from_db()
        assert session.passed is True
        assert session.certified_level == "A1"
        assert session.unlocks_next_level is True
        assert session.listening_score == 100.0

    def test_nao_sobe_o_aluno_de_nivel(self, monkeypatch, verified_user, roadmap, percurso):
        """
        O `unlocks_next_level` é o registo da decisão, não a decisão: quem
        escreve o current_level é o exam_complete, quando o exame é feito.
        """
        from api.admin import ExamSessionAdmin

        session = ExamSession.objects.create(
            user=verified_user, level="A1", variant="UK", status="in_progress",
        )

        _run(monkeypatch, ExamSessionAdmin, ExamSession, "mark_passed_full_score",
             ExamSession.objects.filter(pk=session.pk))

        percurso.refresh_from_db()
        assert percurso.current_level.code == "A1"
        assert percurso.current_roadmap_level == "A1"
        assert percurso.current_unit_code == "A1_U1"


@pytest.mark.django_db
class ExamAdminComponentsByLevelTests:
    """
    As acções de nota em bloco escrevem os componentes que o nível tem.

    No A1, no A2 e no B1 o Use of English não é componente à parte: os seus
    tipos contam para a leitura e o `use_of_english_score` fica a NULL numa
    prova real (`READING_NO_SEPARATE_USE_OF_ENGLISH_LEVELS`). Uma sessão
    marcada à mão com cinco notas tinha uma forma que nenhuma sessão real tem,
    e era o `component_scores()` — que alimenta o resultado mostrado e a
    listagem do admin — que a mostrava.
    """

    def _marca(self, monkeypatch, level, accao):
        from api.admin import ExamSessionAdmin

        session = ExamSession.objects.create(
            user=self.user, level=level, variant="UK", status="in_progress",
        )
        _run(monkeypatch, ExamSessionAdmin, ExamSession, accao,
             ExamSession.objects.filter(pk=session.pk))
        session.refresh_from_db()
        return session

    @pytest.fixture(autouse=True)
    def _user(self, verified_user):
        self.user = verified_user

    @pytest.mark.parametrize("level", ["A1", "A2", "B1"])
    def test_aprovar_deixa_o_use_of_english_vazio_nos_niveis_sem_ele(self, monkeypatch, level):
        """Quatro notas a 100 e o Use of English a NULL, não a 100."""
        session = self._marca(monkeypatch, level, "mark_passed_full_score")
        assert session.use_of_english_score is None
        assert session.reading_score == 100.0
        assert session.writing_score == 100.0
        assert session.listening_score == 100.0
        assert session.speaking_score == 100.0

    @pytest.mark.parametrize("level", ["A1", "A2", "B1"])
    def test_reprovar_deixa_o_use_of_english_vazio_nos_niveis_sem_ele(self, monkeypatch, level):
        """A zero vale o mesmo: NULL é «não existe», e 0.0 é «errou tudo»."""
        session = self._marca(monkeypatch, level, "mark_failed_zero_score")
        assert session.use_of_english_score is None
        assert session.reading_score == 0.0

    @pytest.mark.parametrize("level", ["B2", "C1", "C2"])
    def test_do_b2_para_cima_o_use_of_english_e_escrito(self, monkeypatch, level):
        """Nestes níveis é componente à parte, e leva a nota como os outros."""
        assert self._marca(monkeypatch, level, "mark_passed_full_score").use_of_english_score == 100.0
        assert self._marca(monkeypatch, level, "mark_failed_zero_score").use_of_english_score == 0.0

    @pytest.mark.parametrize("level", ["A1", "B2"])
    def test_a_sessao_marcada_fica_pontuada_por_inteiro(self, monkeypatch, level):
        """
        O que as duas acções escrevem chega para o `is_fully_scored()` do
        nível: quatro componentes no A1, cinco no B2.
        """
        assert self._marca(monkeypatch, level, "mark_passed_full_score").is_fully_scored() is True
        assert self._marca(monkeypatch, level, "mark_failed_zero_score").is_fully_scored() is True
