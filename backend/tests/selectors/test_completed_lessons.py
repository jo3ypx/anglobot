"""
tests/selectors/test_completed_lessons.py

selectors/user/progress.py:completed_steps_by_unit_get — o que a secção
"Lições concluídas" do perfil recebe: as unidades da mais recente para a mais
antiga, os steps de cada uma pela ordem do roadmap, e o "progress_check" fora
da lista.

BD real (Postgres, via pytest-django).
"""
import pytest

from api.models import CurriculumLevel, CurriculumUnit, UserProgress
from api.selectors.user.progress import completed_steps_by_unit_get


@pytest.fixture
def two_levels(db):
    """Uma unidade no A1 e outra no B1, para haver dois níveis a ordenar."""
    a1 = CurriculumLevel.objects.create(code="A1", title="Beginner", cefr_order=1)
    b1 = CurriculumLevel.objects.create(code="B1", title="Intermediate", cefr_order=3)
    return (
        CurriculumUnit.objects.create(level=a1, code="A1_U1", title="Hello!", order=1),
        CurriculumUnit.objects.create(level=b1, code="B1_U1", title="Communicating", order=1),
    )


def _progress(user, *, steps, log, units_log=()):
    """Progresso UK com os steps, as datas e as unidades concluídas dados."""
    return UserProgress.objects.create(
        user=user, variant="UK", current_roadmap_level="A1",
        completed_steps=steps, completed_steps_log=log,
        completed_units=[entry["unit_code"] for entry in units_log],
        completed_units_log=list(units_log),
    )


@pytest.mark.django_db
class CompletedLessonsSelectorTests:
    """O que o selector das lições concluídas devolve ao perfil."""

    def test_o_progress_check_nao_entra_na_lista_das_licoes(self, verified_user, two_levels):
        """
        A chave "<unidade>:progress_check" fica no progresso e não aparece na
        lista.

        Não é uma lição: tem a sua própria secção no perfil, e o nome dele não
        tem tradução nenhuma na lista dos steps. A chave continua em
        completed_steps porque é de lá que o roadmap lê o estado do Progress
        Check da unidade.
        """
        progress = _progress(
            verified_user,
            steps=["A1_U1:lesson_intro", "A1_U1:vocabulary", "A1_U1:progress_check"],
            log=[
                {"step_key": "A1_U1:lesson_intro", "completed_at": "2026-09-17T09:30:00+00:00"},
                {"step_key": "A1_U1:vocabulary", "completed_at": "2026-09-18T10:00:00+00:00"},
                {"step_key": "A1_U1:progress_check", "completed_at": "2026-09-19T11:00:00+00:00"},
            ],
            units_log=[{"unit_code": "A1_U1", "completed_at": "2026-09-19T11:00:00+00:00"}],
        )

        linhas = completed_steps_by_unit_get(progress=progress)

        assert [u["unit_code"] for u in linhas] == ["A1_U1"]
        assert linhas[0]["steps"] == ["lesson_intro", "vocabulary"]
        assert [s["step_id"] for s in linhas[0]["steps_detail"]] == ["lesson_intro", "vocabulary"]
        # A chave não foi apagada do progresso: o roadmap lê-a.
        assert "A1_U1:progress_check" in progress.completed_steps
        # E o visto da unidade continua a vir do registo das unidades, e não
        # da presença do step na lista.
        assert linhas[0]["unit_completed"] is True

    def test_uma_unidade_so_com_o_progress_check_nao_aparece(self, verified_user, two_levels):
        """
        Sem nenhuma lição feita, a unidade não entra: a lista é de lições.

        Acontece com uma unidade **só Introduction**, cuja conclusão passa pelo
        progress_update sem o step da lição ter corrido.
        """
        progress = _progress(
            verified_user,
            steps=["B1_U1:progress_check"],
            log=[{"step_key": "B1_U1:progress_check", "completed_at": "2026-10-03T08:00:00+00:00"}],
        )

        assert completed_steps_by_unit_get(progress=progress) == []

    def test_as_unidades_vem_da_mais_recente_para_a_mais_antiga(self, verified_user, two_levels):
        """
        O B1, feito depois, vem antes do A1 — e não por ordem de nível.

        É a regra das listas do perfil. Antes disto a ordem era (nível, order)
        crescente, e a unidade mais recente ficava no fim da lista.
        """
        progress = _progress(
            verified_user,
            steps=["A1_U1:lesson_intro", "B1_U1:lesson_intro"],
            log=[
                {"step_key": "A1_U1:lesson_intro", "completed_at": "2026-09-17T09:30:00+00:00"},
                {"step_key": "B1_U1:lesson_intro", "completed_at": "2026-10-03T08:00:00+00:00"},
            ],
        )

        assert [u["unit_code"] for u in completed_steps_by_unit_get(progress=progress)] == [
            "B1_U1", "A1_U1",
        ]

    def test_a_data_mais_recente_da_unidade_nao_e_a_do_primeiro_step(self, verified_user, two_levels):
        """
        A unidade ordena-se pelo seu step mais recente, esteja ele onde estiver.

        Os steps vêm pela ordem do roadmap, por isso o mais recente não é o
        primeiro da lista: aqui a Introdução do A1 é mais antiga do que a do
        B1, mas o Vocabulário do A1 é mais recente do que as duas.
        """
        progress = _progress(
            verified_user,
            steps=["A1_U1:lesson_intro", "A1_U1:vocabulary", "B1_U1:lesson_intro"],
            log=[
                {"step_key": "A1_U1:lesson_intro", "completed_at": "2026-09-17T09:30:00+00:00"},
                {"step_key": "A1_U1:vocabulary", "completed_at": "2026-10-05T10:00:00+00:00"},
                {"step_key": "B1_U1:lesson_intro", "completed_at": "2026-10-03T08:00:00+00:00"},
            ],
        )

        assert [u["unit_code"] for u in completed_steps_by_unit_get(progress=progress)] == [
            "A1_U1", "B1_U1",
        ]

    def test_os_steps_ficam_pela_ordem_do_roadmap(self, verified_user, two_levels):
        """
        A Introdução vem antes do Vocabulário, que é mais recente do que ela.

        É a excepção à regra da data: uma unidade lê-se na ordem em que se
        estuda. As datas estão escolhidas para que as duas ordens **discordem**
        — por data o Vocabulário vinha primeiro —, senão o teste passava com as
        duas e não provava nada.
        """
        progress = _progress(
            verified_user,
            steps=["A1_U1:vocabulary", "A1_U1:lesson_intro"],
            log=[
                {"step_key": "A1_U1:lesson_intro", "completed_at": "2026-09-17T09:30:00+00:00"},
                {"step_key": "A1_U1:vocabulary", "completed_at": "2026-10-05T10:00:00+00:00"},
            ],
        )

        linhas = completed_steps_by_unit_get(progress=progress)
        assert linhas[0]["steps"] == ["lesson_intro", "vocabulary"]
        assert [s["step_id"] for s in linhas[0]["steps_detail"]] == ["lesson_intro", "vocabulary"]

    def test_uma_unidade_sem_datas_fica_no_fim(self, verified_user, two_levels):
        """
        Sem data registada não há por onde a ordenar, e vai para o fim.

        Acontece com os steps marcados pelo `unlock_steps`, que escreve a data,
        e com progressos antigos, que não a tinham. O desempate entre essas é o
        de sempre: nível e depois order.
        """
        progress = _progress(
            verified_user,
            steps=["A1_U1:lesson_intro", "B1_U1:lesson_intro"],
            log=[{"step_key": "B1_U1:lesson_intro", "completed_at": "2026-10-03T08:00:00+00:00"}],
        )

        assert [u["unit_code"] for u in completed_steps_by_unit_get(progress=progress)] == [
            "B1_U1", "A1_U1",
        ]
