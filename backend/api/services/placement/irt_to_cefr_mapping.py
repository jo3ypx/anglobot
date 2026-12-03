"""
api/services/placement/irt_to_cefr_mapping.py

Mapeamento entre a escala de capacidade IRT (theta, θ) e os níveis do
CEFR — Common European Framework of Reference for Languages.

─── TEORIA: CEFR ────────────────────────────────────────────────────────────
O CEFR (Council of Europe, 2001; actualizado em 2020) é o quadro de
referência europeu para avaliação de competência linguística. Define
seis níveis ordenados: A1, A2, B1, B2, C1, C2, cada um descrito por
"Can-Do Descriptors" — afirmações sobre o que o utilizador consegue
fazer em contextos reais (ex: "Can understand the main points of
clear standard input on familiar matters", B1).

─── TEORIA: ESCALA THETA (θ) ────────────────────────────────────────────────
Na IRT (Item Response Theory), θ representa o traço latente — a capacidade
não observável directamente, estimada a partir das respostas. É comum
centrar esta escala em 0 (Hambleton & Swaminathan, 1985) — convenção
seguida aqui: B1 fica perto do centro (0.15).

─── DE ONDE VÊM OS NÚMEROS DESTA ESCALA (CEFR_DIFFICULTY/CEFR_BOUNDARIES) ────
Esta é uma escala interna deste sistema, não uma escala externa importada
ou licenciada. Não existe nenhum estudo de equating (comparar respostas
reais de utilizadores deste sistema contra um exame já calibrado) por
detrás destes números — foram definidos directamente como constantes,
não calculados a partir de dados.

A única propriedade que os seis valores de CEFR_DIFFICULTY realmente têm é:
intervalo ~1.0 entre níveis adjacentes, com uma compressão deliberada de
0.90 entre B2 e C1 (em vez de 1.0), que baixa o ponto médio desse par e com
ele a fronteira B2/C1, dando mais margem à promoção por evidência em
final_level_from_evidence. As fronteiras não são derivadas em código: são as
constantes de CEFR_BOUNDARIES, escritas à mão. Esta forma foi inspirada, de forma solta, na
ideia geral de que testes comerciais (ex.: Cambridge English Scale, que
reporta B2 como 160-179 nos seus certificados — isto sim é um facto público
verificável) tendem a facilitar a fronteira B2/C1. Não existe, no entanto,
nenhuma fórmula pública que converta pontos da escala Cambridge para uma
escala θ de IRT genérica, por isso não há forma de dizer que -1.90/-0.90/
0.15/1.15/2.05/3.05 foram "derivados" da Cambridge — a palavra correcta é
inspirados na forma, não calculados a partir dos dados deles.

Em suma: esta escala é auto-consistente e suficiente para o CAT funcionar
(o que importa é que os parâmetros dos itens estejam calibrados na mesma
escala das estimativas de θ, não que coincida com nenhuma escala externa) —
mas não deve ser apresentada como alinhada ou calibrada com o Cambridge
English Scale, porque essa ligação não é verificável.

─── REFERÊNCIAS ─────────────────────────────────────────────────────────────
- Council of Europe (2001/2020). Common European Framework of Reference
  for Languages: Learning, Teaching, Assessment (CEFR).
- Hambleton, R.K. & Swaminathan, H. (1985). Item Response Theory:
  Principles and Applications. Kluwer-Nijhoff.
- North, B. (2000). The Development of a Common Framework Scale of
  Language Proficiency. Peter Lang.
- Kolen, M.J. & Brennan, R.L. (2004). Test Equating, Scaling, and Linking.
"""

from __future__ import annotations

from typing import Literal


# ─── TIPO CEFR ────────────────────────────────────────────────────────────────
CEFRLevel = Literal["A1", "A2", "B1", "B2", "C1", "C2"]

# Ordem usada para comparações ordinais (ex: "está acima de B1?")
CEFR_LEVELS: tuple[CEFRLevel, ...] = ("A1", "A2", "B1", "B2", "C1", "C2")


# ─── DIFICULDADE CENTRAL POR NÍVEL ───────────────────────────────────────────
# O valor central de θ de cada nível CEFR: uma pergunta de B2 tem
# β ≈ 1.15, o que significa que um utilizador com θ = 1.15 tem ~50% de
# probabilidade de a acertar (descontando o guessing). Constantes deste
# sistema — ver docstring do módulo para de onde vêm (e de onde não vêm).
#
# Nenhuma linha do motor lê este mapa: o que decide a selecção de itens
# são as fronteiras abaixo, via ability_to_level. Serve de referência
# para os valores de CEFR_BOUNDARIES e para a banda de difficulty de
# cada placement_<nível>.json.
CEFR_DIFFICULTY: dict[CEFRLevel, float] = {
    "A1": -1.90,
    "A2": -0.90,
    "B1": 0.15,   # perto do centro da escala (convenção: B1 = "utilizador independente" básico)
    "B2": 1.15,
    "C1": 2.05,
    "C2": 3.05,
}


# ─── FRONTEIRAS DE CLASSIFICAÇÃO ─────────────────────────────────────────────
# Cutscores que separam os níveis na escala θ contínua. Um utilizador
# com θ entre -1.40 e -0.45 é classificado como A2.
#
# O ponto de partida de cada fronteira é o ponto médio entre os
# CEFR_DIFFICULTY do par de níveis adjacentes, mas só a primeira é esse ponto
# médio: as outras quatro têm um deslocamento manual, de 0.05 em três delas e
# de 0.075 em A2/B1. Nenhum é um arredondamento, e nenhum tem cálculo por
# detrás — são valores escolhidos à mão, como os próprios CEFR_DIFFICULTY.
#
# O efeito somado é alargar o B1 e o B2 por baixo e o C1 por cima, e baixar a
# fronteira B2/C1, que é o que dá folga à promoção por evidência em
# final_level_from_evidence (placement_engine.py).
CEFR_BOUNDARIES: tuple[float, ...] = (
    -1.40,   # A1 / A2  — ponto médio de (-1.90, -0.90), sem deslocamento
    -0.45,   # A2 / B1  — ponto médio -0.375, deslocado -0.075
    0.60,    # B1 / B2  — ponto médio 0.65, deslocado -0.05
    1.55,    # B2 / C1  — ponto médio 1.60, deslocado -0.05
    2.60,    # C1 / C2  — ponto médio 2.55, deslocado +0.05
)


def ability_to_level(theta: float) -> CEFRLevel:
    """
    Converte um valor θ contínuo para o nível CEFR correspondente.

    Percorre as fronteiras em ordem crescente e devolve o nível cujo
    intervalo contém θ. Se θ exceder todas as fronteiras, devolve C2.

    Exemplos:
        θ = -2.1  → A1  (abaixo de -1.40)
        θ =  0.0  → B1  (entre -0.45 e 0.60)
        θ =  1.6  → C1  (entre 1.55 e 2.60)
        θ =  3.2  → C2  (acima de 2.60)

    Chamada em dois contextos: (1) durante o teste, após cada resposta,
    para escolher o nível dos itens candidatos seguintes — o valor fica no
    servidor, porque o payload intermédio não leva nível nenhum
    (placement_engine.py: submit_placement_answer); (2) no final, em
    final_level_from_evidence, como base da classificação, antes de aplicar
    os ajustes de evidência múltipla.
    """
    for index, boundary in enumerate(CEFR_BOUNDARIES):
        if theta <= boundary:
            return CEFR_LEVELS[index]
    return "C2"
