"""
tests/services/test_irt_model.py

O modelo psicométrico de três parâmetros (services/placement/irt_model.py), sem
base de dados: a probabilidade de acerto de um item, a estimativa da capacidade
a partir das respostas, o erro padrão dessa estimativa, a informação que um
item dá e o corte de um valor a um intervalo.
"""
import math

import pytest

from api.services.placement.irt_model import (
    probability_3pl,
    estimate_ability,
    compute_sem,
    item_information_3pl,
    clamp,
    AssessmentResponse,
)


class ClampTests:
    """O corte de um valor a um intervalo."""
    def test_dentro_do_intervalo(self):
        """Um valor dentro do intervalo passa tal como está."""
        assert clamp(0.5, 0.0, 1.0) == 0.5

    def test_abaixo_do_minimo(self):
        """Um valor abaixo do mínimo sai no mínimo."""
        assert clamp(-10.0, -3.0, 3.0) == -3.0

    def test_acima_do_maximo(self):
        """Um valor acima do máximo sai no máximo."""
        assert clamp(10.0, -3.0, 3.0) == 3.0

    def test_exatamente_no_limite(self):
        """Um valor exactamente num dos limites sai nesse limite."""
        assert clamp(3.0, -3.0, 3.0) == 3.0
        assert clamp(-3.0, -3.0, 3.0) == -3.0


class Probability3plTests:
    """A probabilidade de um aluno acertar num item."""

    def test_theta_igual_a_beta_sem_guessing(self):
        # Quando theta == beta e c=0, p = 0.5
        """
        Com a capacidade igual à dificuldade e sem margem de adivinha, a probabilidade é de metade.
        """
        p = probability_3pl(0.0, 0.0, 1.0, 0.0)
        assert p == pytest.approx(0.5, abs=1e-6)

    def test_theta_muito_acima_de_beta(self):
        # Utilizador muito capaz vs item fácil → p próximo de 1
        """Um aluno muito acima da dificuldade do item acerta quase de certeza."""
        p = probability_3pl(3.0, -2.0, 1.0, 0.0)
        assert p > 0.99

    def test_theta_muito_abaixo_de_beta(self):
        # Utilizador fraco vs item difícil → p próximo de 0 (mas >= c)
        """Um aluno muito abaixo da dificuldade do item quase não acerta."""
        p = probability_3pl(-3.0, 2.0, 1.0, 0.0)
        assert p < 0.01

    def test_guessing_define_piso(self):
        # Com c=0.25, mesmo theta=-5 deve dar p >= 0.25
        """A margem de adivinha é o piso da probabilidade, por mais baixa que a capacidade seja."""
        p = probability_3pl(-5.0, 3.0, 1.0, 0.25)
        assert p >= 0.25

    def test_probabilidade_entre_0_e_1(self):
        """A probabilidade fica sempre entre zero e um, para qualquer capacidade."""
        for theta in [-3.0, -1.0, 0.0, 1.0, 3.0]:
            p = probability_3pl(theta, 0.0, 1.0, 0.25)
            assert 0.0 < p < 1.0

    def test_discriminacao_alta_curva_mais_inclinada(self):
        # Com a=2.0, a curva deve subir mais rapidamente
        """
        Uma discriminação mais alta faz a probabilidade subir mais depressa acima da dificuldade.
        """
        p_low_a = probability_3pl(0.5, 0.0, 0.5, 0.0)
        p_high_a = probability_3pl(0.5, 0.0, 2.0, 0.0)
        assert p_high_a > p_low_a


class EstimateAbilityTests:
    """A capacidade estimada a partir das respostas dadas."""

    def test_sem_respostas_devolve_zero(self):
        """Sem respostas, a capacidade estimada é zero."""
        assert estimate_ability([]) == pytest.approx(0.0)

    def test_todas_corretas_da_theta_positivo(self):
        """Acertar tudo em itens de dificuldade positiva dá uma capacidade positiva."""
        responses = [
            AssessmentResponse(beta=0.5, correct=1),
            AssessmentResponse(beta=1.0, correct=1),
            AssessmentResponse(beta=1.5, correct=1),
            AssessmentResponse(beta=0.8, correct=1),
            AssessmentResponse(beta=1.2, correct=1),
        ]
        theta = estimate_ability(responses)
        assert theta > 0.0

    def test_todas_erradas_da_theta_negativo(self):
        """Errar tudo dá uma capacidade negativa."""
        responses = [
            AssessmentResponse(beta=0.5, correct=0),
            AssessmentResponse(beta=1.0, correct=0),
            AssessmentResponse(beta=0.8, correct=0),
            AssessmentResponse(beta=0.3, correct=0),
            AssessmentResponse(beta=0.6, correct=0),
        ]
        theta = estimate_ability(responses)
        assert theta < 0.0

    def test_respostas_mistas_em_itens_faceis_da_theta_medio(self):
        """Acertar nos itens fáceis e errar nos difíceis dá uma capacidade intermédia."""
        responses = [
            AssessmentResponse(beta=-1.0, correct=1),
            AssessmentResponse(beta=-0.5, correct=1),
            AssessmentResponse(beta=0.0, correct=1),
            AssessmentResponse(beta=0.5, correct=0),
            AssessmentResponse(beta=1.0, correct=0),
        ]
        theta = estimate_ability(responses)
        assert -1.5 < theta < 1.5

    def test_theta_e_finito(self):
        """A estimativa é sempre um número finito."""
        responses = [AssessmentResponse(beta=float(i) * 0.1, correct=i % 2) for i in range(10)]
        theta = estimate_ability(responses)
        assert math.isfinite(theta)

    def test_respostas_invalidas_ignoradas(self):
        """Respostas com campos de tipo errado são ignoradas em vez de levantarem excepção."""
        responses = [
            {"beta": 0.5, "correct": 1},
            {"beta": "invalido", "correct": 1},  # inválido
            {"beta": 0.5, "correct": 99},         # inválido
        ]
        # Não deve lançar exceção
        theta = estimate_ability(responses)
        assert math.isfinite(theta)

    def test_utilizador_b2_tem_theta_positivo(self):
        """Perfil B2: acerta A1/A2/B1/B2, erra C1/C2."""
        responses = [
            AssessmentResponse(beta=-1.9, correct=1),  # A1
            AssessmentResponse(beta=-0.9, correct=1),  # A2
            AssessmentResponse(beta=0.15, correct=1),  # B1
            AssessmentResponse(beta=1.15, correct=1),  # B2
            AssessmentResponse(beta=2.05, correct=0),  # C1
            AssessmentResponse(beta=3.05, correct=0),  # C2
        ]
        theta = estimate_ability(responses)
        assert theta > 0.5  # deve ficar na zona B1/B2


class ComputeSemTests:
    """O erro padrão da capacidade estimada."""
    def test_sem_respostas_e_infinito(self):
        """Sem respostas, o erro padrão é infinito."""
        sem = compute_sem([], 0.0)
        assert sem == float("inf")

    def test_mais_respostas_menor_sem(self):
        """Mais itens respondidos → menor erro padrão."""
        r5 = [AssessmentResponse(beta=float(i) * 0.2, correct=1) for i in range(5)]
        r10 = r5 + [AssessmentResponse(beta=float(i) * 0.2, correct=1) for i in range(5, 10)]
        sem5 = compute_sem(r5, 1.0)
        sem10 = compute_sem(r10, 1.0)
        assert sem10 < sem5

    def test_sem_e_positivo(self):
        """O erro padrão é sempre positivo."""
        responses = [AssessmentResponse(beta=0.0, correct=1) for _ in range(5)]
        sem = compute_sem(responses, 0.0)
        assert sem > 0.0


class ItemInformationTests:
    """A informação que um item dá sobre a capacidade do aluno."""
    def test_informacao_maxima_quando_theta_igual_a_beta(self):
        """Item dá mais informação quando theta ≈ beta."""
        info_at_beta = item_information_3pl(0.0, 0.0, 1.0, 0.0)
        info_far = item_information_3pl(3.0, 0.0, 1.0, 0.0)
        assert info_at_beta > info_far

    def test_informacao_nao_negativa(self):
        """A informação nunca é negativa, para qualquer capacidade."""
        for theta in [-2.0, 0.0, 2.0]:
            info = item_information_3pl(theta, 0.0, 1.0, 0.25)
            assert info >= 0.0
