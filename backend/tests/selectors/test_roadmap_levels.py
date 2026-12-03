"""
tests/selectors/test_roadmap_levels.py

Janela de níveis do roadmap: o caminho começa no nível onde o teste de
nivelamento colocou o aluno e acaba no nível actual. Cobre o cálculo do limite
de baixo (sem BD), o que o arranque do progresso grava, os estados de bloqueio
das unidades e o valor por omissão do lock_status no serializer.

Os níveis abaixo do nível do placement não entram no roadmap: o aluno nunca fez
as unidades desses níveis.
"""
import pytest

from api.selectors.curriculum.curriculum import roadmap_floor_level, roadmap_get
from api.services.user.user_progress import progress_init


class RoadmapFloorLevelTests:
    """O nível mais baixo que o roadmap mostra."""
    def test_o_limite_de_baixo_e_o_nivel_do_placement(self):
        """Com nível de placement gravado, o limite de baixo é esse nível."""
        assert roadmap_floor_level(placement_level="B2", current_roadmap_level="C1") == "B2"

    def test_sem_placement_o_limite_e_o_nivel_actual(self):
        """Sem nível de placement, ou com ele vazio, o limite de baixo é o nível actual."""
        assert roadmap_floor_level(placement_level=None, current_roadmap_level="B1") == "B1"
        assert roadmap_floor_level(placement_level="", current_roadmap_level="B1") == "B1"

    def test_o_codigo_vem_em_maiusculas(self):
        """O código devolvido vem sempre em maiúsculas."""
        assert roadmap_floor_level(placement_level="b2", current_roadmap_level="c1") == "B2"


@pytest.fixture
def curriculum_three_levels(db):
    """A1, A2 e B1, com duas unidades cada."""
    from api.models import CurriculumLevel, CurriculumUnit

    levels = {}
    for order, code in enumerate(("A1", "A2", "B1"), start=1):
        level = CurriculumLevel.objects.create(code=code, title=code, cefr_order=order)
        for unit_order in (1, 2):
            CurriculumUnit.objects.create(
                level=level, code=f"{code}_U{unit_order}", title=f"{code} unit {unit_order}",
                order=unit_order, data={"steps": ["lesson_intro", "vocabulary"]},
            )
        levels[code] = level
    return levels


class ProgressInitTests:
    """O arranque do progresso de uma edição."""
    def test_nada_fica_concluido_no_arranque(self, verified_user, curriculum_three_levels):
        """
        O arranque não marca nada como concluído e põe o aluno na primeira unidade do nível do placement,
        guardando esse nível.
        """
        progress = progress_init(user=verified_user, variant="UK", current_roadmap_level="B1")
        assert progress.completed_units == []
        assert progress.completed_steps == []
        # o aluno fica na primeira unidade do nível do placement
        assert progress.current_unit_code == "B1_U1"
        assert progress.placement_level == "B1"
        assert progress.current_roadmap_level == "B1"

    def test_durante_o_onboarding_repetir_reescreve_e_guarda_o_placement(self, verified_user, curriculum_three_levels):
        """
        Durante o onboarding, repetir o arranque reescreve o progresso e mantém o nível do placement.
        """
        progress_init(user=verified_user, variant="UK", current_roadmap_level="B1")
        progress = progress_init(user=verified_user, variant="UK", current_roadmap_level="B1", bot_voice="amy")
        assert progress.placement_level == "B1" and progress.bot_voice == "amy"

    def test_depois_do_onboarding_uma_edicao_comecada_da_409(self, onboarded_user, curriculum_three_levels):
        """
        Com o onboarding concluído e a edição já começada, o arranque é recusado com o código
        "progress_already_exists" e o progresso não é tocado.
        """
        import pytest as _pytest

        from api.core.exceptions import ApplicationError

        progress = progress_init(user=onboarded_user, variant="UK", current_roadmap_level="B1")
        progress.completed_steps = ["B1_U1:lesson_intro"]
        progress.save()
        with _pytest.raises(ApplicationError) as raised:
            progress_init(user=onboarded_user, variant="UK", current_roadmap_level="A1")
        assert raised.value.code == "progress_already_exists"
        progress.refresh_from_db()
        assert progress.completed_steps == ["B1_U1:lesson_intro"]

    def test_a_edicao_nova_comeca_no_nivel_da_outra(self, onboarded_user, curriculum_three_levels):
        """
        A segunda edição arranca no nível onde o aluno está na primeira, guardando como placement o nível de
        origem dela.
        """
        uk = progress_init(user=onboarded_user, variant="UK", current_roadmap_level="A2")
        uk.current_roadmap_level = "B1"
        uk.save()
        us = progress_init(user=onboarded_user, variant="US", current_roadmap_level="A1")
        assert us.current_roadmap_level == "B1"
        assert us.placement_level == "A2"
        assert us.current_unit_code == "B1_U1"


class RoadmapWindowTests:
    """A janela de níveis que o roadmap mostra."""
    def test_os_niveis_abaixo_do_placement_nao_aparecem(self, verified_user, curriculum_three_levels):
        """Um aluno colocado no B1 só vê o B1: os níveis abaixo não entram."""
        progress_init(user=verified_user, variant="UK", current_roadmap_level="B1")
        result = roadmap_get(user=verified_user, variant="UK", current_roadmap_level="B1")
        assert [level.code for level in result["levels"]] == ["B1"]

    def test_os_niveis_percorridos_desde_o_placement_ficam_a_vista(
        self, verified_user, curriculum_three_levels,
    ):
        """
        Um aluno colocado no A2 que já subiu ao B1 vê os dois níveis; o A1, que nunca fez, continua de fora.
        """
        progress = progress_init(user=verified_user, variant="UK", current_roadmap_level="A2")
        # o aluno subiu de A2 para B1: o A2 é dele e continua visível, o A1 não
        progress.current_roadmap_level = "B1"
        progress.save()
        result = roadmap_get(user=verified_user, variant="UK", current_roadmap_level="B1")
        assert [level.code for level in result["levels"]] == ["A2", "B1"]

    def test_os_niveis_com_exame_aprovado_vem_marcados(self, verified_user, curriculum_three_levels):
        """
        O roadmap diz quais os níveis com o exame aprovado, e só esses.

        É o que certifica um nível: o visto do separador e o cartão do exame
        concluído saem daqui (serializers/curriculum/roadmap.py: exam_passed),
        e não de as unidades estarem todas feitas — um aluno pode acabar as
        unidades e não fazer o exame.
        """
        progress = progress_init(user=verified_user, variant="UK", current_roadmap_level="A2")
        progress.current_roadmap_level = "B1"
        # Uma reprovação não certifica, e um nível sem tentativa nenhuma também não.
        progress.level_tests = {
            "A2": {"passed": True, "percentage": 71.0},
            "B1": {"passed": False, "percentage": 40.0},
        }
        progress.save()
        result = roadmap_get(user=verified_user, variant="UK", current_roadmap_level="B1")
        assert result["passed_exam_levels"] == {"A2"}

    def test_o_visto_e_do_nivel_certificado_e_nao_do_tentado(
        self, verified_user, curriculum_three_levels,
    ):
        """
        Certificado um nível abaixo do tentado, o visto fica no certificado.

        A prova que fica pela janela de baixo certifica o nível anterior
        (models/exam/session.py: determine_certified_level), e a entrada é
        gravada sob o nível tentado. Ler a chave punha o visto no separador de
        um nível que o aluno não certificou.
        """
        progress = progress_init(user=verified_user, variant="UK", current_roadmap_level="A2")
        progress.current_roadmap_level = "B1"
        progress.level_tests = {
            "B1": {
                "passed": True,
                "percentage": 52.0,
                "certified_level": "A2",
                "reached_target_level": False,
            },
        }
        progress.save()
        result = roadmap_get(user=verified_user, variant="UK", current_roadmap_level="B1")
        assert result["passed_exam_levels"] == {"A2"}

    def test_uma_entrada_sem_o_campo_conta_pelo_nivel_tentado(
        self, verified_user, curriculum_three_levels,
    ):
        """
        Sem `certified_level`, a chave serve de recurso.

        É a forma das entradas gravadas antes de o campo existir: sem o
        recurso, um exame aprovado deixava de contar.
        """
        progress = progress_init(user=verified_user, variant="UK", current_roadmap_level="A2")
        progress.current_roadmap_level = "B1"
        progress.level_tests = {"A2": {"passed": True, "percentage": 80.0}}
        progress.save()
        result = roadmap_get(user=verified_user, variant="UK", current_roadmap_level="B1")
        assert result["passed_exam_levels"] == {"A2"}

    def test_sem_progresso_nenhum_exame_esta_aprovado(self, verified_user, curriculum_three_levels):
        """Sem progresso gravado, nenhum nível vem como certificado."""
        result = roadmap_get(user=verified_user, variant="UK", current_roadmap_level="A1")
        assert result["passed_exam_levels"] == set()

    def test_so_a_primeira_unidade_do_nivel_esta_aberta(self, verified_user, curriculum_three_levels):
        """
        No arranque, a primeira unidade do nível fica como actual e a seguinte fechada; as unidades dos níveis
        de baixo nem aparecem.
        """
        progress_init(user=verified_user, variant="UK", current_roadmap_level="B1")
        result = roadmap_get(user=verified_user, variant="UK", current_roadmap_level="B1")
        assert result["lock_statuses"]["B1_U1"] == "current"
        assert result["lock_statuses"]["B1_U2"] == "locked"
        assert "A1_U1" not in [
            unit.code for level in result["levels"] for unit in level.units.all()
        ]


class LockStatusDefaultTests:
    """O estado de bloqueio por omissão no serializer da unidade."""
    def test_unidade_sem_estado_no_contexto_fica_fechada(self, curriculum_unit):
        """
        Sem estado no contexto do serializer, a unidade sai fechada; com estado, sai o que o contexto disser.
        """
        from api.serializers.curriculum.roadmap import CurriculumUnitSerializer

        assert CurriculumUnitSerializer(curriculum_unit, context={}).data["lock_status"] == "locked"
        assert CurriculumUnitSerializer(
            curriculum_unit, context={"lock_statuses": {curriculum_unit.code: "current"}},
        ).data["lock_status"] == "current"
