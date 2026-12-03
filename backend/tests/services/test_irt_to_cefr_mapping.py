"""
tests/services/test_irt_to_cefr_mapping.py

A conversão entre a capacidade estimada pelo modelo psicométrico e um nível
CEFR (services/placement/irt_to_cefr_mapping.py), sem base de dados: o nível que
corresponde a uma capacidade, nas fronteiras e fora delas.
"""
from api.services.placement.irt_to_cefr_mapping import ability_to_level


class AbilityToLevelTests:
    """O nível CEFR de uma capacidade estimada."""

    # As fronteiras entre níveis: A1/A2 em -1.40, A2/B1 em -0.45, B1/B2 em 0.60,
    # B2/C1 em 1.55 e C1/C2 em 2.60. Um valor exactamente na fronteira fica no
    # nível de baixo.

    def test_muito_baixo_e_a1(self):
        """Uma capacidade muito baixa dá A1."""
        assert ability_to_level(-3.0) == "A1"

    def test_abaixo_da_fronteira_a1_a2(self):
        """Abaixo da fronteira A1/A2 o nível é A1."""
        assert ability_to_level(-1.50) == "A1"

    def test_exatamente_na_fronteira_a1_a2(self):
        """Exactamente na fronteira A1/A2 o nível continua a ser A1."""
        assert ability_to_level(-1.40) == "A1"

    def test_acima_da_fronteira_a1_a2(self):
        """Logo acima da fronteira A1/A2 o nível passa a A2."""
        assert ability_to_level(-1.39) == "A2"

    def test_meio_de_a2(self):
        """Uma capacidade a meio do intervalo do A2 dá A2."""
        assert ability_to_level(-0.90) == "A2"

    def test_exatamente_na_fronteira_a2_b1(self):
        """Exactamente na fronteira A2/B1 o nível continua a ser A2."""
        assert ability_to_level(-0.45) == "A2"

    def test_acima_da_fronteira_a2_b1(self):
        """Logo acima da fronteira A2/B1 o nível passa a B1."""
        assert ability_to_level(-0.44) == "B1"

    def test_meio_de_b1(self):
        """Uma capacidade a meio do intervalo do B1 dá B1."""
        assert ability_to_level(0.15) == "B1"

    def test_fronteira_b1_b2(self):
        """Na fronteira B1/B2 o nível é B1; logo acima passa a B2."""
        assert ability_to_level(0.60) == "B1"
        assert ability_to_level(0.61) == "B2"

    def test_meio_de_b2(self):
        """Uma capacidade a meio do intervalo do B2 dá B2."""
        assert ability_to_level(1.15) == "B2"

    def test_fronteira_b2_c1(self):
        """Na fronteira B2/C1 o nível é B2; logo acima passa a C1."""
        assert ability_to_level(1.55) == "B2"
        assert ability_to_level(1.56) == "C1"

    def test_meio_de_c1(self):
        """Uma capacidade a meio do intervalo do C1 dá C1."""
        assert ability_to_level(2.05) == "C1"

    def test_fronteira_c1_c2(self):
        """Na fronteira C1/C2 o nível é C1; logo acima passa a C2."""
        assert ability_to_level(2.60) == "C1"
        assert ability_to_level(2.61) == "C2"

    def test_muito_alto_e_c2(self):
        """Uma capacidade muito alta dá C2."""
        assert ability_to_level(5.0) == "C2"

    def test_zero_e_b1(self):
        """A capacidade zero cai no intervalo do B1."""
        assert ability_to_level(0.0) == "B1"

    def test_todos_os_niveis_sao_alcancaveis(self):
        """Há uma capacidade que dá cada um dos seis níveis: nenhum é inalcançável."""
        resultados = {ability_to_level(t) for t in [-2.0, -0.7, 0.2, 1.2, 2.1, 3.0]}
        assert resultados == {"A1", "A2", "B1", "B2", "C1", "C2"}
