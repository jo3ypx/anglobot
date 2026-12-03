"""
api/services/placement/placement_engine.py

Motor de cálculo do CAT (Computerized Adaptive Testing) para placement
de inglês. Distinto de placement_session.py, que gere a sessão HTTP
(cache, PlacementAttempt) e delega o cálculo a este ficheiro.

─── TEORIA: CAT — COMPUTERIZED ADAPTIVE TESTING ─────────────────────────────
O CAT é uma metodologia de avaliação onde os itens são seleccionados
dinamicamente em função da estimativa corrente de θ do avaliando,
em vez de seguir uma ordem pré-definida igual para todos.

Ciclo do CAT implementado neste ficheiro:
  1. Estimar θ com base nas respostas acumuladas (irt_model.py: estimate_ability)
  2. Seleccionar o item mais informativo para θ actual (choose_next_question)
  3. Apresentar o item ao avaliando
  4. Receber e avaliar a resposta (score_answer)
  5. Re-estimar θ (irt_model.py: estimate_ability)
  6. Calcular SEM (irt_model.py: compute_sem)
  7. Verificar regra de paragem (should_terminate)
     → Se não terminar, voltar a 2

Vantagem do CAT sobre testes lineares (Lord, 1980): precisão equivalente
com significativamente menos itens, porque cada utilizador só responde
a itens próximos do seu nível real, em vez de percorrer itens
demasiado fáceis ou demasiado difíceis para si.

─── SELECÇÃO DE ITENS ───────────────────────────────────────────────────────
O critério clássico de selecção em CAT é MFI — Maximum Fisher
Information: seleccionar o item com maior I_i(θ) para o θ actual. Este
sistema usa uma aproximação prática, mais barata de calcular do que a
Fisher Information exacta de cada candidato:
  1. Filtrar por nível CEFR próximo de θ (item targeting)
  2. Dentro dos candidatos, ordenar por |β_i - θ| (proxy de informação,
     com um desvio conhecido: no 3PL o pico de I_i(θ) está em
     β + (1/α)·ln[(1+√(1+8c))/2] e não em β, o que com c = 0.25 e os α
     deste banco dá 0.22 a 0.28 acima de β — ver item_information_3pl)
  3. Seleccionar aleatoriamente entre os melhores candidatos (ver
     choose_best_candidate) em vez de escolher sempre o melhor

O passo 3 é uma forma de exposure control conhecida na literatura como
método "randomesque": em vez de administrar sempre o item mais
informativo, sorteia-se entre os N melhores candidatos, o que reduz a
sobre-exposição dos itens mais usados sem o custo de calibração de um
método probabilístico como Sympson-Hetter (que exige parâmetros de
exposição por item, derivados por simulação prévia sobre o banco —
não implementado aqui).

Este sistema também aplica content balancing (least_used_skills):
entre as candidatas já filtradas pelo nível, prefere as da skill menos
usada até ali, em vez de convergir para a que tem mais itens no banco.
O alcance é o do nível: uma skill sem itens no nível alvo não entra nas
candidatas, e por isso o balanceamento não é uma garantia de cobertura
das três skills.

─── REGRA DE PARAGEM ────────────────────────────────────────────────────────
Stopping rule híbrida baseada em SEM:
  - Mínimo: MIN_QUESTIONS itens, independentemente do SEM
  - Máximo: MAX_QUESTIONS itens, independentemente do SEM
  - Entre os dois: terminar quando SEM ≤ SEM_THRESHOLD

O mínimo garante evidência suficiente mesmo para utilizadores com
desempenho muito consistente (que atingiriam um SEM baixo cedo demais
para ser fiável).

─── CLASSIFICAÇÃO FINAL ─────────────────────────────────────────────────────
A decisão final não usa apenas θ — usa evidência múltipla (accuracy
global, evidência directa em itens de alto nível, SEM como gate de
fiabilidade). Ver final_level_from_evidence para o detalhe de cada
camada e as referências específicas dessa lógica.

─── REFERÊNCIAS ─────────────────────────────────────────────────────────────
- Lord, F.M. (1980). Applications of IRT to Practical Testing Problems.
  Erlbaum.
- Wainer, H. et al. (2000). Computerized Adaptive Testing: A Primer
  (2nd ed.). Erlbaum.
- van der Linden, W.J. & Glas, C.A.W., eds. (2010). Elements of
  Adaptive Testing. Springer.
- Sympson, J.B. & Hetter, R.D. (1985). Controlling item-exposure rates
  in computerized adaptive testing. Proceedings of the 27th Annual
  Meeting of the Military Testing Association, 973–977.
- Kingsbury, G.G. & Zara, A.R. (1989). Procedures for selecting items
  for computerized adaptive tests. Applied Measurement in Education,
  2(4), 359–375.
"""

from __future__ import annotations

import heapq
import math
import random
import re
from dataclasses import dataclass, field
from typing import Any, Iterable, Optional
from uuid import uuid4

from .irt_to_cefr_mapping import ability_to_level
from .irt_model import compute_sem, estimate_ability


# ─── PARÂMETROS DO CAT ────────────────────────────────────────────────────────

MIN_QUESTIONS = 12   # mínimo de itens — garante evidência suficiente
MAX_QUESTIONS = 18   # máximo de itens — limita a duração do teste
SEM_THRESHOLD = 0.75  # stopping rule: terminar quando SEM ≤ 0.75
# corresponde a um intervalo de confiança de 95% de ±1.47 em θ

# Os níveis CEFR por ordem crescente.
LEVEL_ORDER = ["A1", "A2", "B1", "B2", "C1", "C2"]
# Os skills do teste, por ordem de rotação das perguntas.
SKILL_ORDER = ["grammar", "vocabulary", "reading"]


# ─── ESTADO DA SESSÃO ─────────────────────────────────────────────────────────

@dataclass
class PlacementState:
    """
    Estado completo de uma sessão de placement. Em CAT, o estado é
    tudo — cada item seleccionado depende de todas as respostas
    anteriores. Guardado entre pedidos HTTP em cache, serializado com
    pickle (ver placement_session.py: _session_get/_session_set).

    Campos principais:
      session_id                — UUID único da sessão
      theta                     — estimativa corrente de capacidade (θ)
      responses                 — respostas com parâmetros IRT (input
                                   para estimate_ability e compute_sem)
      seen_question_ids         — IDs de itens já apresentados (anti-repetição)
      seen_question_signatures  — texto normalizado dos itens já vistos
                                   (anti-repetição mesmo com IDs diferentes
                                   mas texto igual)
      used_levels / used_skills — histórico para content balancing
      seen_content_groups       — evita itens do mesmo grupo temático seguidos
      recent_log                — log das respostas com metadata (nível,
                                   skill, correcto) — usado na classificação
                                   final (final_level_from_evidence)
    """
    session_id: str = field(default_factory=lambda: str(uuid4()))
    theta: float = 0.0
    responses: list[dict[str, Any]] = field(default_factory=list)
    seen_question_ids: list[int] = field(default_factory=list)
    seen_question_signatures: list[str] = field(default_factory=list)
    used_levels: list[str] = field(default_factory=list)
    used_skills: list[str] = field(default_factory=list)
    seen_content_groups: list[str] = field(default_factory=list)
    recent_log: list[dict[str, Any]] = field(default_factory=list)
    current_question_number: int = 0
    completed: bool = False
    estimated_level: str = "B1"


# ─── UTILITÁRIOS ─────────────────────────────────────────────────────────────

def _normalise(value: Any) -> str:
    """
    Normaliza texto para comparação — lowercase, espaços colapsados.
    Usado para comparar respostas abertas com respostas correctas, e
    para gerar assinaturas de itens para detecção de duplicados.
    """
    text = str(value or "").strip().lower()
    text = re.sub(r"\s+", " ", text)
    return text


def question_signature(question) -> str:
    """
    Assinatura textual normalizada de um item.

    Dois itens com o mesmo texto mas IDs diferentes seriam vistos como
    distintos por seen_question_ids sozinho. A assinatura cobre esse
    caso: mesmo que um item seja re-inserido na BD com outro ID, não é
    apresentado duas vezes à mesma sessão.
    """
    prompt = getattr(question, "prompt", None) or getattr(question, "question", "")
    return _normalise(prompt)


def _clamp(value: float, low: float = -3.0, high: float = 3.0) -> float:
    """Clamp especializado para θ — mantém dentro do intervalo operacional do CAT."""
    if not math.isfinite(value):
        return 0.0
    return max(low, min(high, value))


def _safe_options(question) -> dict[str, str]:
    """
    Extrai as opções de resposta de um item de escolha múltipla,
    normalizadas para dict {letra: texto} independentemente de como
    estão guardadas na BD (dict ou lista).
    """
    if hasattr(question, "options_as_dict"):
        options = question.options_as_dict()
    else:
        options = getattr(question, "options", {}) or {}

    if isinstance(options, dict):
        return {str(key).upper(): str(value) for key, value in options.items()}

    if isinstance(options, list):
        labels = ["A", "B", "C", "D", "E", "F"]
        return {
            labels[index]: str(value)
            for index, value in enumerate(options)
            if index < len(labels)
        }

    return {}


def serialise_question(question) -> dict[str, Any]:
    """
    Serializa um item da BD para o formato enviado ao frontend: o id, o
    enunciado, o formato de resposta e, nos de escolha múltipla, as opções.

    **Vai só o que o aluno precisa de ver.** O nível e os parâmetros IRT
    (difficulty, discrimination, guessing), a skill, o tema e o grupo de
    conteúdo ficam no servidor, que é onde o cálculo se faz. Dos quatro campos
    enviados, o PlacementQuestionCard desenha o `question` e as `options`, e o
    usePlacement usa o `id` para devolver a resposta.

    O `question_type` é o quarto, e nenhuma linha de produção do browser o lê: o
    PlacementQuestionCard ramifica pela presença de `options`. Fica no payload
    porque é ele que deixa os quatro formatos de resposta escrita de
    QUESTION_TYPE_CHOICES chegarem ao browser sem mexer no servidor, e o destino
    desses quatro é uma decisão de conteúdo por tomar — tirá-lo agora fechava-a
    por omissão.

    SECURITY: o nível da pergunta dizia ao candidato como estava a correr. O
    teste é adaptativo, por isso uma pergunta subir de nível é a confirmação de
    que a anterior foi acertada, e isso via-se no painel de rede.
    """
    data: dict[str, Any] = {
        "id":             question.id,
        "question":       getattr(question, "prompt", None) or getattr(question, "question", ""),
        "question_type":  question.question_type,
    }

    if question.question_type == "multiple_choice":
        data["options"] = _safe_options(question)

    return data


# ─── AVALIAÇÃO DE RESPOSTAS ───────────────────────────────────────────────────

def score_answer(question, user_answer: str) -> tuple[bool, float]:
    """
    Avalia a resposta do utilizador e devolve (is_correct, score).

    Para itens de escolha múltipla: compara a letra seleccionada com
    a(s) chave(s) correcta(s), aceitando tanto "A" como o texto
    completo da opção.

    correct_answer pode conter mais do que uma resposta aceite,
    separadas por "|" (ex.: "A|C") — para itens onde duas opções são
    ambas defensáveis gramaticalmente. O "|" foi escolhido por nunca
    aparecer no texto real de uma resposta, ao contrário da vírgula,
    já usada dentro de respostas combinadas de perguntas com vários
    gaps (ex.: "Have been, did go") — dividir por vírgula partiria
    essas ao meio.

    Para itens abertos (gap-fill, short answer): comparação
    normalizada, case-insensitive e whitespace-insensitive. Não usa
    fuzzy matching, para manter a pontuação dicotómica (0 ou 1) que o
    modelo 3PL assume.
    """
    answer = str(user_answer or "").strip()
    correct = getattr(question, "correct_answer", "")
    accepted = [a.strip() for a in str(correct or "").split("|") if a.strip()]

    if question.question_type == "multiple_choice":
        options = _safe_options(question)
        selected_key = answer.upper()[:1]
        accepted_keys = {a.upper()[:1] for a in accepted}

        if accepted_keys & set(options.keys()):
            is_correct = selected_key in accepted_keys
            return is_correct, 1.0 if is_correct else 0.0

        # Fallback: comparar o texto completo da opção seleccionada
        # contra qualquer uma das respostas aceites
        selected_text = options.get(selected_key, answer)
        is_correct = any(_normalise(selected_text) == _normalise(a) for a in accepted)
        return is_correct, 1.0 if is_correct else 0.0

    # Itens abertos: comparação normalizada contra qualquer uma das
    # respostas aceites
    is_correct = any(_normalise(answer) == _normalise(a) for a in accepted)
    return is_correct, 1.0 if is_correct else 0.0


# ─── REGRA DE PARAGEM ────────────────────────────────────────────────────────

def should_terminate(state: PlacementState, sem: float) -> bool:
    """
    Stopping rule do CAT — decide se o teste deve terminar.

    Regra híbrida:
      - Antes de MIN_QUESTIONS: nunca terminar
      - A partir de MAX_QUESTIONS: sempre terminar
      - Entre os dois: terminar se SEM ≤ SEM_THRESHOLD

    Equilibra dois objectivos em conflito: precisão (SEM baixo) e
    eficiência (não fazer mais perguntas do que o necessário).
    """
    answered = len(state.responses)

    if answered < MIN_QUESTIONS:
        return False

    if answered >= MAX_QUESTIONS:
        return True

    if not math.isfinite(sem):
        return False

    return sem <= SEM_THRESHOLD


# ─── SELECÇÃO DE ITENS ────────────────────────────────────────────────────────

def neighbouring_levels(level: str) -> list[str]:
    """
    Devolve os níveis CEFR ordenados por proximidade ao nível dado.

    Usado em choose_next_question para item targeting: quando não há
    itens no nível exacto do θ actual, a busca expande para níveis
    adjacentes por ordem de proximidade.

    Exemplo para B1 (index=2): [B1, A2, B2, A1, C1, C2]
    """
    if level not in LEVEL_ORDER:
        return ["B1", "A2", "B2", "A1", "C1", "C2"]  # fallback para B1

    index = LEVEL_ORDER.index(level)
    ordered = [level]

    for distance in range(1, len(LEVEL_ORDER)):
        left = index - distance
        right = index + distance
        if left >= 0:
            ordered.append(LEVEL_ORDER[left])
        if right < len(LEVEL_ORDER):
            ordered.append(LEVEL_ORDER[right])

    return ordered


def target_level_for_theta(theta: float) -> str:
    """Converte θ actual para o nível CEFR alvo para selecção de itens."""
    return ability_to_level(_clamp(theta))


def least_used_skills(state: PlacementState, candidates: list) -> list:
    """
    Content balancing por skill — restringe os candidatos à(s) skill(s)
    menos utilizada(s) até ao momento.

    Sem esta restrição, o CAT poderia convergir para usar sobretudo
    grammar (tipicamente a skill com mais itens no banco), ignorando
    vocabulary e reading.

    A contagem é sobre o histórico todo da sessão (state.used_skills),
    mas o mínimo é tirado só das skills presentes nos candidatos
    recebidos, que o choose_next_question já filtrou por nível: uma
    skill sem itens nesse nível não é escolhida aqui.
    """
    if not candidates:
        return []

    counts = {skill: state.used_skills.count(skill) for skill in SKILL_ORDER}
    min_count = min(counts.get(getattr(q, "skill", ""), 0) for q in candidates)

    balanced = [
        q for q in candidates
        if counts.get(getattr(q, "skill", ""), 0) == min_count
    ]

    return balanced or candidates


def choose_best_candidate(state: PlacementState, candidates: list):
    """
    Selecciona o melhor item de um conjunto de candidatos pré-filtrados.

    Aplica quatro critérios em sequência:
      1. Deduplicação por assinatura textual
      2. Evitar skills das últimas 3 perguntas (variedade)
      3. Least-used skills (content balancing)
      4. Ordenar por |β - θ| e escolher aleatoriamente entre os
         melhores (proxy de MFI + exposure control "randomesque",
         ver docstring do módulo). O MFI exacto escolheria um item um
         pouco mais difícil: o pico da informação do 3PL está acima de
         β quando c > 0 (irt_model.py: item_information_3pl)

    O passo 4 usa heapq.nsmallest para obter só os melhores 8 sem
    ordenar a lista inteira de candidatos — O(n log 8) em vez de
    O(n log n), relevante se o banco de itens crescer.
    """
    if not candidates:
        return None

    # 1. Deduplicação por texto
    unique_candidates = []
    seen = set()
    for q in candidates:
        sig = question_signature(q)
        if sig in seen:
            continue
        seen.add(sig)
        unique_candidates.append(q)
    candidates = unique_candidates or candidates

    # 2. Evitar repetição de skill nas últimas 3 perguntas
    recent_skills = [item.get("skill") for item in state.recent_log[-3:]]
    without_recent_skill = [q for q in candidates if q.skill not in recent_skills]
    if without_recent_skill:
        candidates = without_recent_skill

    # 3. Content balancing — preferir skills menos usadas
    candidates = least_used_skills(state, candidates)

    # 4. Proxy de MFI: os 8 candidatos com |β - θ| mais baixo, escolha
    # aleatória entre eles para exposure control. A distância a β é o
    # proxy, não a informação exacta — ver a docstring.
    theta = _clamp(state.theta)
    top = heapq.nsmallest(
        min(8, len(candidates)),
        candidates,
        key=lambda q: abs(float(q.difficulty or 0.0) - theta),
    )

    return random.choice(top)


def choose_initial_question(questions: list):
    """
    Selecciona o primeiro item do teste: dificuldade intermédia, nos
    níveis A2-B2.

    Justificação: começar com um item de β ≈ 0 corresponde a assumir
    θ_0 = 0, que é a média do prior gaussiano de estimate_ability e cai
    em B1 (ability_to_level(0)). Não é o ponto médio da escala, que vai
    de -1.90 a 3.05 nos centros dos níveis. Itens A1
    seriam pouco informativos para utilizadores B2+, e itens C1+ pouco
    informativos (e potencialmente frustrantes) para utilizadores A2-.

    Se não houver itens neste intervalo, a pool expande progressivamente.
    """
    active = [q for q in questions if getattr(q, "active", True)]
    if not active:
        return None

    # Pool preferida: A2-B2 com dificuldade intermédia
    pool = [
        q for q in active
        if q.level in {"A2", "B1", "B2"}
        and -0.8 <= float(q.difficulty or 0.0) <= 0.8
    ]

    if len(pool) < 5:
        pool = [q for q in active if q.level in {"A2", "B1", "B2"}]

    if not pool:
        pool = active  # fallback: qualquer item activo

    # Deduplicação por texto
    deduped = []
    seen = set()
    for q in pool:
        sig = question_signature(q)
        if sig in seen:
            continue
        seen.add(sig)
        deduped.append(q)
    pool = deduped or pool

    # Os 20 candidatos mais próximos de β=0, escolha aleatória entre eles
    top = heapq.nsmallest(min(20, len(pool)), pool, key=lambda q: abs(float(q.difficulty or 0.0)))
    return random.choice(top)


def choose_next_question(state: PlacementState, questions: list):
    """
    Selecciona o próximo item do CAT dado o estado actual.

    Algoritmo em duas passagens:
      1. Filtrar por nível alvo E content_group não visto (excluir os
         grupos temáticos já usados em toda a sessão, e não só na
         pergunta anterior)
      2. Sem essa segunda restrição (só por nível), se a primeira
         passagem não encontrar candidatos

    A primeira passagem só separa a segunda num banco em que várias
    perguntas partilhem content_group; com um grupo por pergunta, que é a
    convenção dos ficheiros de hoje, as duas devolvem o mesmo conjunto
    (ver o comentário do campo em models/placement/placement.py).

    O nível alvo é ability_to_level(θ_actual); os níveis são
    explorados por ordem de proximidade via neighbouring_levels().

    Devolve None se o banco estiver esgotado — o caller
    (submit_placement_answer) termina o teste se o mínimo de respostas
    já foi atingido.
    """
    seen_signatures = set(state.seen_question_signatures)

    unseen = [
        q for q in questions
        if getattr(q, "active", True)
        and q.id not in state.seen_question_ids
        and question_signature(q) not in seen_signatures
    ]

    if not unseen:
        return None

    target_level = target_level_for_theta(state.theta)

    # Passagem 1: com restrição de content_group
    for level in neighbouring_levels(target_level):
        candidates = [
            q for q in unseen
            if q.level == level
            and (not q.content_group or q.content_group not in state.seen_content_groups)
        ]
        if candidates:
            return choose_best_candidate(state, candidates)

    # Passagem 2: sem restrição de content_group
    for level in neighbouring_levels(target_level):
        candidates = [q for q in unseen if q.level == level]
        if candidates:
            return choose_best_candidate(state, candidates)

    # Último recurso: qualquer item não visto
    return choose_best_candidate(state, unseen)


def register_seen_question(state: PlacementState, question) -> None:
    """
    Regista um item como visto, actualizando as três estruturas de
    anti-repetição do estado. Chamado após seleccionar E após
    apresentar o item (evita reapresentar o mesmo item em caso de
    timeout entre os dois momentos).
    """
    if question.id not in state.seen_question_ids:
        state.seen_question_ids.append(question.id)

    signature = question_signature(question)
    if signature and signature not in state.seen_question_signatures:
        state.seen_question_signatures.append(signature)

    if question.content_group and question.content_group not in state.seen_content_groups:
        state.seen_content_groups.append(question.content_group)


# ─── INÍCIO DO TESTE ──────────────────────────────────────────────────────────

def start_placement(questions: Iterable) -> tuple[PlacementState, Optional[dict[str, Any]]]:
    """
    Inicializa o CAT: cria o estado e selecciona o primeiro item.

    O estado inicial tem θ = 0.0 (B1) — prior neutro correspondente ao
    utilizador médio esperado. A primeira pergunta é seleccionada para
    ser informativa para este θ inicial (choose_initial_question).

    Devolve (state, None) se não houver itens disponíveis.
    """
    state = PlacementState()
    all_questions = list(questions)

    question = choose_initial_question(all_questions)
    if question is None:
        return state, None

    state.current_question_number = 1
    register_seen_question(state, question)

    return state, serialise_question(question)


# ─── UTILITÁRIOS DE NÍVEL ────────────────────────────────────────────────────

def cap_level(level: str, maximum: str) -> str:
    """
    Limita o nível ao máximo especificado. Usado nos accuracy caps de
    final_level_from_evidence: mesmo que θ indique C1, se a accuracy
    for < 55%, o nível é limitado a B1.
    """
    if level not in LEVEL_ORDER:
        return maximum
    if maximum not in LEVEL_ORDER:
        return level
    return LEVEL_ORDER[min(LEVEL_ORDER.index(level), LEVEL_ORDER.index(maximum))]


def promote_level(level: str, minimum: str) -> str:
    """
    Promove o nível ao mínimo especificado (nunca abaixo). Usado
    quando a evidência directa em itens de alto nível justifica
    promover o utilizador acima do que θ sozinho indicaria.
    """
    if level not in LEVEL_ORDER:
        return minimum
    if minimum not in LEVEL_ORDER:
        return level
    return LEVEL_ORDER[max(LEVEL_ORDER.index(level), LEVEL_ORDER.index(minimum))]


# ─── CLASSIFICAÇÃO FINAL COM EVIDÊNCIA MÚLTIPLA ───────────────────────────────

def final_level_from_evidence(state: PlacementState, sem: float) -> str:
    """
    Determina o nível CEFR final combinando θ com evidência adicional,
    em vez de usar apenas o θ IRT bruto.

    ── PORQUÊ NÃO USAR APENAS θ ────────────────────────────────────────────
    Num teste curto, θ pode ser distorcido por sorte ou descuido:
      - Um utilizador A2 que acerta por sorte 2 itens C1 pode ter θ = B2
      - Um utilizador C1 que erra por descuido tem θ sub-estimado

    ── CAMADAS DE EVIDÊNCIA ─────────────────────────────────────────────────
    Camada 1 — Accuracy caps:
      Utilizadores com accuracy global baixa raramente pertencem a
      níveis altos, independentemente de θ:
        < 40% → cap A2
        < 55% → cap B1
        < 70% → cap B2
      Estes limiares são constantes de calibração deste sistema, não
      derivados de um estudo de standard-setting publicado.

    Camada 2 — Promoção a C1 por evidência:
      Sobe o nível base a C1 quando há evidência directa de alto nível.
      Critério: accuracy ≥ 80% AND high_correct ≥ 3 AND c1_correct ≥ 2
      AND SEM ≤ 0.80 — o SEM entra aqui como porta de fiabilidade, e
      não numa camada própria.

    Camada 3 — C2 guard:
      C2 exige accuracy ≥ 90%, n ≥ 16, SEM ≤ 0.75, c2_correct ≥ 2 e
      high_correct ≥ 4. É a única saída que devolve C2.

    Camada 4 — C2 sem essa evidência:
      Um nível base em C2 que não passe a camada 3 desce a C1.

    Camada 5 — Retenção de C1:
      Um nível base em C1 só se mantém com accuracy ≥ 76% AND
      high_correct ≥ 2 AND c1_correct ≥ 1; sem isso desce a B2. Os
      limiares são mais folgados do que os da camada 2, que é uma regra
      de subida e não de manutenção — um C1 promovido pela camada 2
      satisfaz sempre esta, e por isso só desce aqui o C1 que veio de θ.

    A abordagem geral — usar accuracy como cap conservador e exigir
    evidência directa em itens de alto nível antes de classificar um
    utilizador nesse nível — é uma escolha de produto deste sistema, não
    uma técnica com nome ou citação própria. Os limiares concretos
    (percentagens, contagens mínimas) são todos específicos deste
    sistema, sem correspondência a nenhum estudo publicado.
    """
    answered = len(state.responses)
    correct_count = sum(item["correct"] for item in state.responses)
    accuracy = correct_count / answered if answered else 0.0

    # Evidência directa em itens de alto nível
    high_items = [i for i in state.recent_log if i.get("level") in {"C1", "C2"}]
    high_correct = sum(1 for i in high_items if i.get("correct"))

    c1_items = [i for i in state.recent_log if i.get("level") == "C1"]
    c1_correct = sum(1 for i in c1_items if i.get("correct"))

    c2_items = [i for i in state.recent_log if i.get("level") == "C2"]
    c2_correct = sum(1 for i in c2_items if i.get("correct"))

    # Base: nível derivado directamente de θ
    base = ability_to_level(state.theta)

    # ── Camada 1: Accuracy caps ───────────────────────────────────────────
    if accuracy < 0.40:
        return cap_level(base, "A2")
    if accuracy < 0.55:
        return cap_level(base, "B1")
    if accuracy < 0.70:
        return cap_level(base, "B2")

    # ── Camada 2: Promoção para C1 com evidência ──────────────────────────
    if (
        accuracy >= 0.80
        and high_correct >= 3
        and c1_correct >= 2
        and sem <= 0.80
    ):
        base = promote_level(base, "C1")

    # ── Camada 3: C2 guard ────────────────────────────────────────────────
    if (
        accuracy >= 0.90
        and answered >= 16
        and sem <= 0.75
        and c2_correct >= 2
        and high_correct >= 4
    ):
        return "C2"

    # ── Camada 4: C2 sem a evidência da camada 3 → conservadoramente C1 ───
    if base == "C2":
        return "C1"

    # ── Camada 5: retenção de C1, com limiares mais folgados que a subida ─
    if base == "C1":
        if accuracy >= 0.76 and high_correct >= 2 and c1_correct >= 1:
            return "C1"
        return "B2"  # sem evidência → conservadoramente B2

    return base


# ─── PAYLOAD DE CONCLUSÃO ────────────────────────────────────────────────────

def completion_payload(
    state: PlacementState,
    sem: float,
    is_correct: bool,
    score: float,
) -> dict[str, Any]:
    """
    Gera o payload final quando o teste termina.

    Inclui o intervalo de confiança para θ:
        IC95% = [θ - 1.96×SEM, θ + 1.96×SEM]
    convertido para níveis CEFR via ability_to_level — permite ao
    utilizador ver a incerteza da classificação ("estás no limite
    B2/C1" é diferente de "estás claramente em B2").
    """
    state.completed = True

    safe_sem = sem if math.isfinite(sem) else 9.99
    final_level = final_level_from_evidence(state, safe_sem)
    state.estimated_level = final_level

    return {
        "completed": True,
        "correct": is_correct,
        "score": score,
        "theta": state.theta,
        "sem": safe_sem,
        "estimated_level": final_level,
        "ci_low": ability_to_level(_clamp(state.theta - 1.96 * safe_sem)),
        "ci_high": ability_to_level(_clamp(state.theta + 1.96 * safe_sem)),
        "total_questions": len(state.responses),
        "correct_count": sum(r["correct"] for r in state.responses),
        "log": state.recent_log,
        "next_question": None,
    }


# ─── CICLO PRINCIPAL DO CAT ───────────────────────────────────────────────────

def submit_placement_answer(
    state: PlacementState,
    question,
    user_answer: str,
    all_questions: Iterable,
) -> dict[str, Any]:
    """
    Processa uma resposta e avança o CAT. Executado após cada resposta
    do utilizador:

      1. Avaliar a resposta (score_answer)
      2. Acrescentar ao histórico de respostas com parâmetros IRT
      3. Re-estimar θ (estimate_ability)
      4. Calcular SEM (compute_sem)
      5. Actualizar estado (used_levels, used_skills, recent_log)
      6. Verificar stopping rule (should_terminate)
         → Se terminar: classificação final (completion_payload)
         → Se continuar: seleccionar próximo item (choose_next_question)
      7. Devolver payload ao frontend

    O passo 5 corre antes do 6 porque a classificação final conta os
    acertos em itens C1 e C2 a partir do recent_log
    (final_level_from_evidence): com a ordem trocada, a resposta que
    termina o teste não entrava na contagem.
    """
    is_correct, score = score_answer(question, user_answer)

    # ── Passo 2: Registar resposta com parâmetros IRT ─────────────────────
    response = {
        "beta": float(question.difficulty or 0.0),
        "correct": 1 if is_correct else 0,
        "a": float(question.discrimination or 1.0),
        "c": float(question.guessing if question.guessing is not None else 0.25),
    }
    state.responses.append(response)

    # ── Passo 3: Re-estimar θ ─────────────────────────────────────────────
    # Usa todas as respostas acumuladas — a estimativa MAP é recalculada
    # do zero a cada resposta (não incremental), garantindo o óptimo
    # global dado todo o histórico.
    raw_theta = estimate_ability(state.responses)
    # O intervalo operacional é o mesmo do estimador: o estimate_ability já
    # limita θ a [-3, 3] a cada iteração (irt_model.py), e este clamp só
    # garante que um valor não finito não entra no estado.
    state.theta = _clamp(raw_theta)

    # ── Passo 4: Calcular SEM ─────────────────────────────────────────────
    sem = compute_sem(state.responses, state.theta)
    if not math.isfinite(sem):
        sem = 9.99  # sem infinito → continuar o teste

    state.estimated_level = ability_to_level(state.theta)

    # ── Passo 5: Actualizar histórico ─────────────────────────────────────
    register_seen_question(state, question)
    state.used_levels.append(question.level)
    state.used_skills.append(question.skill)

    state.recent_log.append({
        "question_num": state.current_question_number,
        "level": question.level,
        "correct": is_correct,
        "format": question.question_type,
        "skill": question.skill,
        "topic": question.topic or question.skill,
    })

    # ── Passo 6: Stopping rule ────────────────────────────────────────────
    if should_terminate(state, sem):
        return completion_payload(state, sem, is_correct, score)

    # ── Passo 6b: Seleccionar próximo item ────────────────────────────────
    next_question = choose_next_question(state, list(all_questions))

    if next_question is None:
        # Banco de itens esgotado antes do mínimo — caso de erro
        if len(state.responses) >= MIN_QUESTIONS:
            return completion_payload(state, sem, is_correct, score)

        return {
            "completed": False,
            "next_question": None,
            "question_number": state.current_question_number,
            "total_questions": len(state.responses),
            "error": "No valid non-repeated next placement question found before the minimum number of questions.",
        }

    state.current_question_number += 1
    register_seen_question(state, next_question)

    # SECURITY: com o teste a decorrer não sai nada que diga como ele está a
    # correr — nem a correcção da resposta anterior ("correct" e "score"), nem a
    # contagem de acertos, nem o registo, nem o "theta", nem o "sem", nem o
    # "estimated_level". O teste é adaptativo: qualquer um deles deixa escolher
    # a resposta seguinte com o painel de rede aberto, e o nível estimado a
    # subir é a confirmação de que a anterior foi acertada, pela mesma razão
    # por que o serialise_question não envia o nível da pergunta.
    #
    # Vão todos na resposta final (completion_payload), onde já não há nada para
    # enganar. Uma tentativa que não chegue lá não tem nível nenhum para
    # mostrar, que é o que o usePlacement.ts faz com ela.
    return {
        "completed": False,
        "next_question": serialise_question(next_question),
        "question_number": state.current_question_number,
        "total_questions": len(state.responses),
    }
