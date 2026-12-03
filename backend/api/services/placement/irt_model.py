"""
api/services/placement/irt_model.py

Implementação do modelo IRT 3PL (Three-Parameter Logistic) com
estimação MAP (Maximum A Posteriori) via Fisher scoring — uma variante
do método de Newton-Raphson que usa a Fisher Information esperada como
aproximação à curvatura da log-verossimilhança, em vez da segunda
derivada observada exacta. No 1PL e no 2PL as duas coincidem; no 3PL
não, porque o termo do guessing deixa a derivada segunda observada a
depender da resposta dada. Os dois métodos partilham o gradiente, e por
isso procuram o mesmo ponto de paragem (gradiente nulo) — mudam o
caminho, não o alvo. A literatura de IRT costuma referir-se a este
algoritmo apenas como "Newton-Raphson".

─── TEORIA: ITEM RESPONSE THEORY (IRT) ─────────────────────────────────────
A IRT é um conjunto de modelos psicométricos que relaciona a capacidade
de um indivíduo (traço latente, θ) com a probabilidade de dar uma
resposta correcta a um item. Ao contrário da Classical Test Theory
(CTT), que trabalha com pontuações brutas, a IRT modela cada item
individualmente e produz estimativas de capacidade independentes do
conjunto específico de itens usado.

Vantagens da IRT sobre CTT relevantes para este sistema:
  - Invariância dos parâmetros: θ de um utilizador não depende dos
    itens específicos que respondeu (desde que sejam calibrados).
  - Estimativa com erro: cada θ tem um SEM associado (compute_sem).
  - Base teórica para CAT (Computerized Adaptive Testing).

Referências fundamentais:
  - Lord, F.M. (1980). Applications of Item Response Theory to Practical
    Testing Problems. Erlbaum.
  - Hambleton, R.K. & Swaminathan, H. (1985). Item Response Theory:
    Principles and Applications. Kluwer-Nijhoff.
  - Baker, F.B. & Kim, S.-H. (2004). Item Response Theory: Parameter
    Estimation Techniques (2nd ed.). Marcel Dekker/CRC.
  - Samejima, F. (1973). A comment on Birnbaum's three-parameter
    logistic model in the latent trait theory. Psychometrika, 38(2),
    221-233.
  - Yen, W.M., Burket, G.R. & Sykes, R.C. (1991). Nonunique solutions
    to the likelihood equation for the three-parameter logistic model.
    Psychometrika, 56(1), 39-54.
  - Embretson, S.E. & Reise, S.P. (2000). Item Response Theory for
    Psychologists. Erlbaum.

─── MODELO 3PL ──────────────────────────────────────────────────────────────
O modelo 3PL (Birnbaum, 1968) define a probabilidade de acertar o item i
para um utilizador com capacidade θ como:

    P_i(θ) = c_i + (1 - c_i) × L(a_i × (θ - b_i))

onde L(x) = 1 / (1 + e^(-x)) é a função logística (sigmoide),
e os três parâmetros do item são:

    b_i (beta)  — dificuldade: o valor de θ onde P ≈ 0.5 + c/2
                  (ponto de inflexão da ICC após ajuste para guessing)
    a_i (alpha) — discriminação: controla o declive da ICC
                  (quão bem o item separa utilizadores acima/abaixo de b_i)
    c_i         — pseudo-chance / guessing: probabilidade mínima de acertar
                  (assíntota inferior da ICC; tipicamente 0.25 para 4 opções)

A curva resultante chama-se ICC — Item Characteristic Curve (ou IRF —
Item Response Function). É uma curva em S que vai de c_i (mínimo) a 1.0.

Referência: Birnbaum, A. (1968). Some latent trait models and their use
in inferring an examinee's ability. In Lord & Novick (eds.), Statistical
Theories of Mental Test Scores. Addison-Wesley.

─── ESTIMAÇÃO MAP ───────────────────────────────────────────────────────────
Maximum A Posteriori (MAP) combina a verossimilhança das respostas
observadas com um prior sobre θ:

    θ_MAP = argmax [ log L(θ | respostas) + log π(θ) ]

onde π(θ) é o prior gaussiano N(0, 1/prior_weight).

Comparação com MLE puro:
  - MLE (Maximum Likelihood Estimation) maximiza apenas L(θ | respostas).
    Com poucas respostas ou padrões extremos (todos certos / todos errados),
    o MLE diverge para ±∞.
  - MAP adiciona o prior que ancora θ perto de 0 quando há pouca evidência,
    tornando a estimativa estável mesmo com 1-2 respostas.
  - À medida que o número de respostas aumenta, o prior tem cada vez menos
    influência e MAP converge para MLE.

O prior_weight decresce com o número de respostas:
    prior_weight = max(0.25, 1.15 - n_respostas × 0.05)
Assim, com 18 respostas (máximo), prior_weight ≈ 0.25 — quase irrelevante.
Este valor concreto (1.15, decaimento de 0.05 por resposta, piso 0.25)
é uma constante de calibração deste sistema, não um valor derivado de
um estudo publicado.

─── FISHER SCORING (CHAMADO AQUI DE "NEWTON-RAPHSON") ───────────────────────
Para encontrar o máximo da log-posterior, calcula-se iterativamente:

    θ_novo = θ_antigo + Δ
    Δ = gradient / (information + prior_weight)

onde:
  - gradient = primeira derivada da log-verossimilhança + derivada do prior
  - information = Fisher Information acumulada (curvatura esperada,
    não a segunda derivada observada exacta — daí "Fisher scoring")
  - prior_weight = regularização do prior gaussiano

Convergência: tipicamente em poucas iterações, com um limite de
segurança de 80. O clamp em Δ ≤ 0.7 garante estabilidade numérica
(step size limitado).

Referência: Baker & Kim (2004), Cap. 4.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import exp, isfinite, sqrt
from typing import Iterable


# ─── ESTRUTURA DE DADOS ───────────────────────────────────────────────────────

@dataclass(frozen=True)
class AssessmentResponse:
    """
    Resposta de um utilizador a um item, com os parâmetros IRT do item.
    Imutável (frozen) para evitar modificação acidental durante a
    estimação.

    Campos:
        beta    — dificuldade do item (β, parâmetro b no modelo 3PL)
        correct — 1 se acertou, 0 se errou (variável de resposta dicotómica)
        a       — discriminação do item (α, parâmetro a); default 1.0
        c       — guessing (pseudo-chance, parâmetro c); default 0.0
    """
    beta: float
    correct: int
    a: float = 1.0
    c: float = 0.0


# ─── UTILITÁRIOS NUMÉRICOS ───────────────────────────────────────────────────

def clamp(value: float, minimum: float, maximum: float) -> float:
    """Limita um valor ao intervalo [minimum, maximum]."""
    return max(minimum, min(maximum, value))


def sanitise_params(
    theta: float,
    beta: float,
    a: float = 1.0,
    c: float = 0.0,
) -> tuple[float, float, float, float]:
    """
    Limita os parâmetros IRT a intervalos seguros antes de qualquer
    cálculo, para prevenir overflow numérico e manter os parâmetros
    dentro de intervalos psicometricamente plausíveis:

      θ, β ∈ [-5, 5]   — a escala IRT raramente excede ±4 em populações reais
      α ∈ [0.3, 2.0]   — α < 0.3 indica item pouco discriminativo;
                          α > 2.0 é raro na prática e causa instabilidade
                          numérica na estimação
      c ∈ [0.0, 0.35]  — c > 0.35 indica um item de escolha múltipla com
                          poucas opções plausíveis, candidato a revisão
    """
    safe_theta = clamp(float(theta), -5.0, 5.0)
    safe_beta = clamp(float(beta), -5.0, 5.0)
    safe_a = clamp(float(a), 0.3, 2.0)
    safe_c = clamp(float(c), 0.0, 0.35)
    return safe_theta, safe_beta, safe_a, safe_c


# ─── FUNÇÃO LOGÍSTICA ─────────────────────────────────────────────────────────

def logistic(theta: float, beta: float, a: float) -> float:
    """
    Função logística de dois parâmetros (sem guessing):

        L(θ; β, α) = 1 / (1 + exp(-α(θ - β)))

    Forma base do modelo 2PL (Birnbaum, 1968). No modelo 3PL é usada
    como componente interna — a assíntota inferior é ajustada
    separadamente pelo parâmetro c em probability_3pl().

    O clamp em z ∈ [-30, 30] previne overflow em exp() para valores
    extremos de θ ou β, sem afectar o resultado (L → 0 ou 1 nesses casos).
    """
    z = clamp(a * (theta - beta), -30.0, 30.0)
    return 1.0 / (1.0 + exp(-z))


# ─── MODELO 3PL: PROBABILIDADE ───────────────────────────────────────────────

def probability_3pl(
    theta: float,
    beta: float,
    a: float = 1.0,
    c: float = 0.0,
) -> float:
    """
    Calcula P_i(θ) — a probabilidade de acertar o item i para um
    utilizador com capacidade θ, segundo o modelo 3PL:

        P_i(θ) = c_i + (1 - c_i) × L(α_i × (θ - β_i))

    Interpretação geométrica (ICC — Item Characteristic Curve):
      - Assíntota inferior: c  (probabilidade mínima, por guessing)
      - Assíntota superior: 1  (probabilidade máxima)
      - Ponto de inflexão:  β  (dificuldade — onde a curva é mais steep)
      - Declive na inflexão: α × (1-c) / 4  (controlado pela discriminação)

    O resultado é clampado em [1e-6, 1-1e-6] para evitar log(0) na
    log-verossimilhança durante a estimação MAP.

    Referência: Birnbaum, A. (1968), em Lord & Novick (1968),
    Statistical Theories of Mental Test Scores. Addison-Wesley. Cap. 17
    ("Some Latent Trait Models and Their Use in Inferring an
    Examinee's Ability").
    """
    theta, beta, a, c = sanitise_params(theta, beta, a, c)
    l_value = logistic(theta, beta, a)
    probability = c + (1.0 - c) * l_value
    return clamp(probability, 1e-6, 1.0 - 1e-6)



# ─── DERIVADA DA ICC (P'(θ)) ─────────────────────────────────────────────────

def p_prime_3pl(
    theta: float,
    beta: float,
    a: float = 1.0,
    c: float = 0.0,
) -> float:
    """
    Calcula a derivada de P_i(θ) em ordem a θ:

        P'_i(θ) = (1 - c_i) × α_i × L(θ) × (1 - L(θ))

    onde L(θ) é a função logística sem guessing (regra da cadeia
    aplicada à definição de P_i(θ), já que L'(z) = L(z)(1-L(z))).

    Usada em dois contextos: (1) no gradiente da log-verossimilhança
    durante a estimação MAP (estimate_ability); (2) no cálculo da
    Fisher Information de cada item (item_information_3pl).
    """
    theta, beta, a, c = sanitise_params(theta, beta, a, c)
    l_value = logistic(theta, beta, a)
    return (1.0 - c) * a * l_value * (1.0 - l_value)


# ─── FISHER INFORMATION DE UM ITEM ───────────────────────────────────────────

def item_information_3pl(
    theta: float,
    beta: float,
    a: float = 1.0,
    c: float = 0.0,
) -> float:
    """
    Calcula I_i(θ) — a Fisher Information do item i para o valor θ:

        I_i(θ) = [P'_i(θ)]² / [P_i(θ) × (1 - P_i(θ))]

    Mede o quanto o item i reduz a incerteza sobre θ. Propriedades
    relevantes para a selecção adaptativa de itens:
      - Tem um único pico, e é mínima para θ muito afastado dele
        (pergunta trivial ou impossível para aquele utilizador).
      - **O pico não está em θ = β quando c > 0.** Lord (1980) dá-lhe a
        posição exacta:  θ* = β + (1/α)·ln[(1 + √(1 + 8c)) / 2].
        Com c = 0 o pico está em β; com c = 0.25 e α entre 1.1 e 1.4,
        que é o regime deste banco, está 0.22 a 0.28 acima de β — o item
        mais informativo é mais difícil do que a capacidade do
        utilizador. Isto afecta o item targeting: ver o comentário do
        passo 4 em placement_engine.py:choose_best_candidate, que usa
        |β − θ| como aproximação e por isso escolhe um pouco abaixo do
        óptimo.
      - Itens com α alto têm maior informação de pico.
      - O guessing c reduz a informação disponível.

    A informação total do teste é Σ I_i(θ), e SEM(θ) = 1/√(Σ I_i(θ))
    (ver compute_sem).

    Referência: Lord, F.M. (1980). Applications of Item Response
    Theory to Practical Testing Problems. Erlbaum. Cap. 6.
    """
    probability = probability_3pl(theta, beta, a, c)
    q_value = 1.0 - probability
    derivative = p_prime_3pl(theta, beta, a, c)

    if probability <= 0.0 or q_value <= 0.0:
        return 0.0

    return (derivative * derivative) / (probability * q_value)


# ─── VALIDAÇÃO E NORMALIZAÇÃO ─────────────────────────────────────────────────

def validate_assessment_response(response: AssessmentResponse | dict) -> bool:
    """
    Verifica se uma resposta tem parâmetros IRT plausíveis antes de a
    incluir na estimação. Respostas inválidas são silenciosamente
    excluídas — um item com parâmetros corrompidos seria pior do que
    não o usar.
    """
    try:
        beta = response.beta if isinstance(response, AssessmentResponse) else response["beta"]
        correct = response.correct if isinstance(response, AssessmentResponse) else response["correct"]
        a = response.a if isinstance(response, AssessmentResponse) else response.get("a", 1.0)
        c = response.c if isinstance(response, AssessmentResponse) else response.get("c", 0.0)

        return (
            isinstance(correct, int)
            and correct in (0, 1)        # variável dicotómica: só 0 ou 1
            and isfinite(float(beta))    # β não pode ser NaN ou ±inf
            and isfinite(float(a))       # α não pode ser NaN ou ±inf
            and isfinite(float(c))       # c não pode ser NaN ou ±inf
            and float(a) > 0.0           # discriminação tem de ser positiva
            and 0.0 <= float(c) <= 0.5   # guessing entre 0 e 50%
        )
    except (KeyError, TypeError, ValueError):
        return False


def _normalise_response(response: AssessmentResponse | dict) -> AssessmentResponse:
    """
    Converte um dict de resposta para AssessmentResponse. Os defaults
    (a=1.0, c=0.0) correspondem ao modelo Rasch (1PL) — o caso mais
    simples e conservador quando um item não tem parâmetros próprios.
    """
    if isinstance(response, AssessmentResponse):
        return response
    return AssessmentResponse(
        beta=float(response["beta"]),
        correct=int(response["correct"]),
        a=float(response.get("a", 1.0)),
        c=float(response.get("c", 0.0)),
    )


# ─── ESTIMAÇÃO DE CAPACIDADE (MAP + FISHER SCORING) ──────────────────────────

def estimate_ability(responses: Iterable[AssessmentResponse | dict]) -> float:
    """
    Estima θ dado um conjunto de respostas usando MAP (Maximum A
    Posteriori) com prior gaussiano fraco, via Fisher scoring.

    ── FASE 1: ESTIMATIVA INICIAL ──────────────────────────────────────────
    Uma boa estimativa inicial acelera a convergência, e no 3PL não é só
    isso: ao contrário do 1PL e do 2PL, cuja verosimilhança é unimodal
    por demonstração, a do 3PL pode ter mais do que um máximo (Samejima,
    1973; Yen, Burket & Sykes, 1991). O prior gaussiano atenua o
    problema mas não o elimina por teorema, e o Fisher scoring converge
    para o máximo da bacia onde começa — daí partir da média ponderada
    das dificuldades e não de um valor fixo.

    Usa-se a média ponderada das dificuldades:
        θ_0 = Σ β_i × (1 se correcto, -1 se errado) / n

    Clampado em [-2.5, 2.5] para não iniciar demasiado longe do óptimo.

    ── FASE 2: PRIOR BAYESIANO ──────────────────────────────────────────────
    O prior gaussiano N(0, 1/prior_weight) representa a crença a priori
    de que a maioria dos utilizadores está perto de θ=0 (B1).

    prior_weight = max(0.25, 1.15 - n × 0.05)

    Com n=1:  prior_weight ≈ 1.10 (prior forte — pouca evidência)
    Com n=12: prior_weight ≈ 0.55 (prior moderado)
    Com n=18: prior_weight = 0.25 (prior fraco — máximo de evidência)

    Este decaimento reflecte o princípio Bayesiano geral de que mais
    dados reduz a influência do prior; os valores concretos são
    constantes de calibração deste sistema, sem correspondência num
    estudo publicado.

    ── FASE 3: FISHER SCORING ───────────────────────────────────────────────
    Para cada iteração, actualiza θ usando:

        Δ = [Σ (u_i - P_i(θ)) × P'_i(θ) / (P_i × Q_i)  -  θ × prior_weight]
            ─────────────────────────────────────────────────────────────────
            [Σ I_i(θ)  +  prior_weight]

    Numerador = gradiente da log-posterior (derivada primeira)
    Denominador = Fisher Information total (curvatura esperada) + prior

    O numerador tem dois termos:
      - Σ (u_i - P_i) × P'_i / (P_i × Q_i): contribuição de cada item
        (positivo se acertou e P_i < u_i=1; negativo se errou e P_i > u_i=0)
      - -θ × prior_weight: regularização do prior (puxa θ para 0)

    Paragem: |Δ| < 0.001 ou 80 iterações (limite de segurança — na
    prática converge bem antes disso). Step clamp: |Δ| ≤ 0.7 para
    evitar overshooting.

    Referência: Baker & Kim (2004), Cap. 4.
    """
    valid_responses = [
        _normalise_response(r)
        for r in responses
        if validate_assessment_response(r)
    ]

    if not valid_responses:
        return 0.0  # sem respostas → θ = 0 (B1, estimativa neutra)

    # ── Fase 1: Estimativa inicial ───────────────────────────────────────
    theta = sum(
        r.beta * (1 if r.correct else -1)
        for r in valid_responses
    ) / max(len(valid_responses), 1)
    theta = clamp(theta, -2.5, 2.5)

    # ── Fase 2: Prior — decai com o número de respostas ──────────────────
    prior_weight = max(0.25, 1.15 - len(valid_responses) * 0.05)

    # ── Fase 3: Fisher scoring ────────────────────────────────────────────
    for _ in range(80):
        gradient = 0.0
        information = 0.0

        for r in valid_responses:
            p_value = probability_3pl(theta, r.beta, r.a, r.c)
            q_value = 1.0 - p_value
            derivative = p_prime_3pl(theta, r.beta, r.a, r.c)

            if p_value <= 0.0 or q_value <= 0.0:
                continue

            # Contribuição deste item ao gradiente da log-verossimilhança:
            # Σ (u_i - P_i) × P'_i / (P_i × Q_i)
            gradient += ((r.correct - p_value) * derivative) / (p_value * q_value)

            # Contribuição à Fisher Information acumulada
            information += item_information_3pl(theta, r.beta, r.a, r.c)

        # Termos do prior gaussiano:
        #   derivada de log π(θ) = -θ × prior_weight
        #   curvatura esperada = -prior_weight
        gradient -= theta * prior_weight
        information += prior_weight

        if information <= 1e-10:
            break  # denominador quase-zero — parar para evitar divisão por zero

        delta = clamp(gradient / information, -0.7, 0.7)
        theta = clamp(theta + delta, -3.0, 3.0)

        if abs(delta) < 0.001:
            break  # convergência atingida

    return theta


# ─── ERRO PADRÃO DE MEDIDA ────────────────────────────────────────────────────

def compute_sem(
    responses: Iterable[AssessmentResponse | dict],
    theta: float,
) -> float:
    """
    Calcula o SEM — Standard Error of Measurement — para θ dado o
    conjunto de respostas observadas:

        SEM(θ) = 1 / √[Σ I_i(θ) + prior_information]

    Inverso da raiz quadrada da Fisher Information total. Quantifica a
    precisão da estimativa de θ: um SEM de 0.75 significa que o
    intervalo de confiança de 68% para θ é [θ-0.75, θ+0.75].

    Interpretação no contexto do CAT (usada em placement_engine.py):
      - SEM alto (> 1.0): estimativa imprecisa → continuar o teste
      - SEM médio (0.75-1.0): estimativa aceitável → pode terminar
      - SEM baixo (< 0.75): estimativa precisa → terminar (stopping rule)

    prior_information usa o mesmo prior_weight de estimate_ability,
    para consistência: o SEM reflecte a incerteza total incluindo o
    prior (é, tecnicamente, o SEM da estimativa posterior, não da MLE).

    Referência: Hambleton & Swaminathan (1985), Cap. 6.
    """
    valid_responses = [
        _normalise_response(r)
        for r in responses
        if validate_assessment_response(r)
    ]

    if not valid_responses:
        return float("inf")  # sem respostas → incerteza infinita

    prior_information = max(0.25, 1.15 - len(valid_responses) * 0.05)

    information = prior_information + sum(
        item_information_3pl(theta, r.beta, r.a, r.c)
        for r in valid_responses
    )

    if information <= 0.0:
        return float("inf")

    return 1.0 / sqrt(information)
