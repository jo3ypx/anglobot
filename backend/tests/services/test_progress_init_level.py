"""
tests/services/test_progress_init_level.py

O nível com que a conta arranca vem do corpo do `POST /api/progress/init/`: é
o resultado do teste de nivelamento, declarado pelo browser. Estes testes
prendem a recusa de um nível que não é do currículo, e os dois caminhos em que
o nível pedido não é usado — a variante nova, que herda o nível da outra, e o
pedido sem nível nenhum, que cai no A1 por omissão.
"""
import pytest

from api.core.exceptions import ApplicationError
from api.models import CurriculumLevel, CurriculumUnit, UserProgress
from api.services.user.user_progress import progress_init


@pytest.fixture
def a1_and_b1(db):
    """O A1 e o B1 do currículo, cada um com a sua primeira unidade."""
    a1 = CurriculumLevel.objects.create(code="A1", title="Beginner", cefr_order=1)
    b1 = CurriculumLevel.objects.create(code="B1", title="Intermediate", cefr_order=3)
    CurriculumUnit.objects.create(level=a1, code="a1-u1", title="Greetings", order=1)
    CurriculumUnit.objects.create(level=b1, code="b1-u1", title="Routines", order=1)
    return a1, b1


class ProgressInitLevelTests:
    """O nível pedido é conferido contra os níveis activos do currículo."""

    def test_nivel_do_curriculo_e_aceite(self, verified_user, a1_and_b1):
        """Um nível que existe e está activo é escrito nos dois campos."""
        progress = progress_init(user=verified_user, variant="UK", current_roadmap_level="B1")

        assert progress.current_roadmap_level == "B1"
        assert progress.placement_level == "B1"

    def test_nivel_que_nao_e_do_curriculo_e_recusado(self, verified_user, a1_and_b1):
        """Um nível inventado recusa com 400 `invalid_level`, e nada é criado."""
        with pytest.raises(ApplicationError) as excinfo:
            progress_init(user=verified_user, variant="UK", current_roadmap_level="Z9")

        assert excinfo.value.code == "invalid_level"
        assert excinfo.value.extra["status"] == 400
        assert not UserProgress.objects.filter(user=verified_user).exists()

    def test_nivel_desactivado_e_recusado(self, verified_user, a1_and_b1):
        """Um nível que existe mas está desactivado conta como inexistente."""
        _a1, b1 = a1_and_b1
        b1.active = False
        b1.save(update_fields=["active"])

        with pytest.raises(ApplicationError) as excinfo:
            progress_init(user=verified_user, variant="UK", current_roadmap_level="B1")

        assert excinfo.value.code == "invalid_level"

    def test_sem_nivel_pedido_vale_o_a1(self, verified_user, a1_and_b1):
        """O valor por omissão do serializer é um nível do currículo."""
        progress = progress_init(user=verified_user, variant="UK")

        assert progress.current_roadmap_level == "A1"

    def test_variante_nova_herda_o_nivel_e_nao_confere_o_pedido(self, verified_user, a1_and_b1):
        """
        Com outra variante já criada, o nível pedido é ignorado — é o da outra
        que vale —, e por isso um valor inventado não chega a ser conferido.
        """
        progress_init(user=verified_user, variant="UK", current_roadmap_level="B1")

        other = progress_init(user=verified_user, variant="US", current_roadmap_level="Z9")

        assert other.current_roadmap_level == "B1"
        assert other.placement_level == "B1"
