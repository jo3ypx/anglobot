"""
tests/models/test_assessment_session.py

A escala Cambridge unificada e a descida de nível, em
`api/models/exam/session.py`.

As funções são as do exame — escala Cambridge e certificação de nível — e por
isso vivem em `models/exam/session.py`, e não no módulo do Progress Check.

Corre sem base de dados: é lógica pura.
"""
from api.models.exam.session import (
    LEVEL_ORDER,
    LEVEL_SCALE_WINDOWS,
    determine_certified_level,
    to_cambridge_scale,
)


class ToCambridgeScaleTests:
    """A conversão de uma percentagem do exame para a escala Cambridge."""
    def test_0_por_cento_fica_abaixo_da_janela_do_nivel(self):
        """0% deve mapear para SCALE_FLOOR_OFFSET pontos abaixo do início
        da janela do nível tentado — nunca dentro da janela em si."""
        lo, _hi = LEVEL_SCALE_WINDOWS["C2"]
        scale = to_cambridge_scale("C2", 0)
        assert scale < lo

    def test_100_por_cento_atinge_o_topo_da_janela(self):
        """100% dá exactamente o topo da janela do nível tentado."""
        _lo, hi = LEVEL_SCALE_WINDOWS["C2"]
        assert to_cambridge_scale("C2", 100) == hi

    def test_escala_e_crescente_com_a_percentagem(self):
        """Em qualquer nível, a escala nunca desce quando a percentagem sobe."""
        for level in LEVEL_ORDER:
            scores = [to_cambridge_scale(level, pct) for pct in (0, 25, 50, 75, 100)]
            assert scores == sorted(scores)

    def test_mesma_percentagem_da_pontuacao_mais_alta_em_niveis_mais_altos(self):
        """A escala está ancorada na janela do nível — 50% num C2 deve
        dar um valor mais alto na escala do que 50% num A1, porque as
        janelas dos níveis mais altos começam mais acima."""
        assert to_cambridge_scale("C2", 50) > to_cambridge_scale("A1", 50)


class DetermineCertifiedLevelTests:
    """O nível certificado a partir do nível tentado e da percentagem obtida."""
    def test_percentagem_alta_certifica_o_nivel_pedido(self):
        """Uma percentagem alta certifica o próprio nível tentado e marca-o como atingido."""
        level, reached = determine_certified_level("C2", 90)
        assert level == "C2"
        assert reached is True

    def test_percentagem_media_desce_um_nivel(self):
        """Entre ~44% e ~67%, certifica o nível ANTERIOR ao pedido —
        nunca o próprio nível pedido, nem None."""
        level, reached = determine_certified_level("C2", 55)
        assert level == "C1"
        assert reached is False

    def test_percentagem_baixa_nao_certifica_nada(self):
        """Uma percentagem baixa não certifica nível nenhum."""
        level, reached = determine_certified_level("C2", 10)
        assert level is None
        assert reached is False

    def test_a1_nao_desce_de_nivel_nenhum(self):
        """A1 é o nível mais baixo — abaixo do seu próprio limiar, tem
        de ser sempre (None, False), nunca "desce" para um nível
        inexistente."""
        level, reached = determine_certified_level("A1", 50)
        assert level is None
        assert reached is False

    def test_nunca_desce_mais_do_que_um_nivel(self):
        """Mesmo com uma percentagem muito baixa (mas ainda dentro da
        janela do nível tentado), só desce UM nível — nunca em cascata
        para vários níveis abaixo do pedido."""
        for level in LEVEL_ORDER[1:]:
            idx = LEVEL_ORDER.index(level)
            certified, reached = determine_certified_level(level, 45)
            if certified is not None:
                assert certified == LEVEL_ORDER[idx - 1]
                assert reached is False

    def test_limiares_sao_uniformes_em_qualquer_nivel(self):
        """Resultado emergente do design: ~66.7% para atingir o nível
        pedido, ~44.4% para o nível anterior, em QUALQUER nível — não
        uma tabela de limiares arbitrária e diferente por nível."""
        for level in LEVEL_ORDER:
            _, reached_at_67 = determine_certified_level(level, 67)
            assert reached_at_67 is True

            _, reached_at_44 = determine_certified_level(level, 44)
            assert reached_at_44 is False  # não atinge o PEDIDO a esta percentagem
