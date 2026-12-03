"""
tests/core/test_option_rotation.py

A rotação das opções de um exercício (core/option_rotation.py), sem BD: a
mesma função que o exame de nível e o Progress Check usam para sortear a opção
de cada parte.
"""
import random

from api.core.option_rotation import options_left_in_cycle, pick_option


def run(*, numbers, attempts, seed=0):
    """
    Corre `attempts` sorteios seguidos e devolve a sequência de opções, na
    ordem em que saíram. O histórico é mantido como o código o passa: da mais
    recente para a mais antiga.
    """
    random.seed(seed)
    history: list[int] = []
    drawn: list[int] = []
    for _ in range(attempts):
        chosen = pick_option(numbers=numbers, history=history)
        drawn.append(chosen)
        history.insert(0, chosen)
    return drawn


def test_sem_historico_todas_as_opcoes_estao_por_sair():
    assert options_left_in_cycle(numbers=[1, 2, 3], history=[]) == [1, 2, 3]


def test_a_opcao_ja_vista_sai_do_ciclo():
    assert options_left_in_cycle(numbers=[1, 2, 3], history=[2]) == [1, 3]


def test_ciclo_fechado_recomeca_com_todas():
    # As três vistas: o ciclo fechou e o seguinte tem as três outra vez.
    assert options_left_in_cycle(numbers=[1, 2, 3], history=[3, 2, 1]) == [1, 2, 3]


def test_o_ciclo_anterior_nao_conta_para_o_actual():
    # Ciclo anterior completo (3, 2, 1) e, no actual, já saiu o 2.
    assert options_left_in_cycle(numbers=[1, 2, 3], history=[2, 3, 2, 1]) == [1, 3]


def test_opcao_que_ja_nao_existe_e_ignorada():
    # O 9 foi desactivado: não gasta lugar no ciclo.
    assert options_left_in_cycle(numbers=[1, 2], history=[9, 1]) == [2]


def test_parte_sem_opcoes():
    assert options_left_in_cycle(numbers=[], history=[1]) == []
    assert pick_option(numbers=[], history=[]) is None


def test_duas_opcoes_alternam_sempre():
    for seed in range(20):
        drawn = run(numbers=[1, 2], attempts=10, seed=seed)
        assert all(drawn[i] != drawn[i + 1] for i in range(len(drawn) - 1))
        # Alternância estrita: cada opção volta de duas em duas.
        assert all(drawn[i] == drawn[i - 2] for i in range(2, len(drawn)))


def test_tres_opcoes_saem_todas_em_cada_ciclo():
    for seed in range(20):
        drawn = run(numbers=[1, 2, 3], attempts=9, seed=seed)
        assert all(drawn[i] != drawn[i + 1] for i in range(len(drawn) - 1))
        for start in (0, 3, 6):
            assert set(drawn[start:start + 3]) == {1, 2, 3}


def test_quatro_opcoes_saem_todas_em_cada_ciclo():
    for seed in range(20):
        drawn = run(numbers=[1, 2, 3, 4], attempts=12, seed=seed)
        assert all(drawn[i] != drawn[i + 1] for i in range(len(drawn) - 1))
        for start in (0, 4, 8):
            assert set(drawn[start:start + 4]) == {1, 2, 3, 4}


def test_uma_opcao_so_repete_se_sempre():
    drawn = run(numbers=[7], attempts=4)
    assert drawn == [7, 7, 7, 7]
