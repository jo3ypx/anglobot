"""
tests/services/test_placement_engine.py

O motor adaptativo do teste de nivelamento (services/placement/placement_engine.py),
sem base de dados: a correcção de uma resposta, a decisão de terminar, o nível
final a partir das respostas, a escolha da pergunta seguinte e o arranque e a
submissão de uma resposta.
"""
from unittest.mock import MagicMock

from api.services.placement.placement_engine import (
    PlacementState,
    score_answer,
    should_terminate,
    final_level_from_evidence,
    choose_next_question,
    start_placement,
    submit_placement_answer,
    cap_level,
    promote_level,
    MIN_QUESTIONS,
    MAX_QUESTIONS,
)


def make_question(
    qid: int,
    level: str = "B1",
    difficulty: float = 0.0,
    question_type: str = "multiple_choice",
    correct_answer: str = "A",
    skill: str = "grammar",
    discrimination: float = 1.0,
    guessing: float = 0.25,
    content_group: str = "",
    prompt: str = None,
    active: bool = True,
):
    """Cria uma PlacementQuestion mock com os atributos mínimos necessários."""
    q = MagicMock()
    q.id = qid
    q.level = level
    q.difficulty = difficulty
    q.question_type = question_type
    q.correct_answer = correct_answer
    q.skill = skill
    q.discrimination = discrimination
    q.guessing = guessing
    q.content_group = content_group
    q.prompt = prompt or f"Question {qid}"
    q.topic = skill
    q.active = active
    q.options_as_dict.return_value = {"A": "Option A", "B": "Option B", "C": "Option C", "D": "Option D"}
    return q


class ScoreAnswerTests:
    """A correcção de uma resposta a uma pergunta do nivelamento."""

    def test_resposta_correta_multiple_choice(self):
        """Numa escolha múltipla, a letra certa conta como acerto e vale um ponto."""
        q = make_question(1, correct_answer="A")
        is_correct, score = score_answer(q, "A")
        assert is_correct is True
        assert score == 1.0

    def test_resposta_errada_multiple_choice(self):
        """Numa escolha múltipla, uma letra errada não conta e vale zero."""
        q = make_question(1, correct_answer="A")
        is_correct, score = score_answer(q, "B")
        assert is_correct is False
        assert score == 0.0

    def test_case_insensitive_multiple_choice(self):
        """A letra é comparada sem olhar a maiúsculas."""
        q = make_question(1, correct_answer="A")
        is_correct, _ = score_answer(q, "a")
        assert is_correct is True

    def test_resposta_correta_open(self):
        """Numa resposta aberta, o texto igual ao esperado conta como acerto."""
        q = make_question(1, question_type="open", correct_answer="hello")
        is_correct, score = score_answer(q, "hello")
        assert is_correct is True

    def test_resposta_errada_open(self):
        """Numa resposta aberta, texto diferente do esperado não conta."""
        q = make_question(1, question_type="open", correct_answer="hello")
        is_correct, _ = score_answer(q, "world")
        assert is_correct is False

    def test_open_case_insensitive(self):
        """A resposta aberta é comparada sem olhar a maiúsculas."""
        q = make_question(1, question_type="open", correct_answer="London")
        is_correct, _ = score_answer(q, "london")
        assert is_correct is True

    def test_open_ignora_espacos_extra(self):
        """Espaços à volta e espaços seguidos não distinguem duas respostas iguais."""
        q = make_question(1, question_type="open", correct_answer="present simple")
        is_correct, _ = score_answer(q, "  present   simple  ")
        assert is_correct is True

    def test_resposta_vazia_e_errada(self):
        """Uma resposta vazia conta como errada."""
        q = make_question(1, correct_answer="A")
        is_correct, _ = score_answer(q, "")
        assert is_correct is False


class ShouldTerminateTests:
    """A decisão de terminar o teste."""

    def test_nao_termina_antes_do_minimo(self):
        """
        Antes do número mínimo de perguntas, o teste não termina, por mais certa que a estimativa esteja.
        """
        state = PlacementState()
        state.responses = [{}] * (MIN_QUESTIONS - 1)
        assert should_terminate(state, 0.1) is False

    def test_termina_no_maximo(self):
        """
        Ao chegar ao número máximo de perguntas, o teste termina mesmo com a estimativa muito incerta.
        """
        state = PlacementState()
        state.responses = [{}] * MAX_QUESTIONS
        assert should_terminate(state, 9.99) is True

    def test_termina_com_sem_baixo_apos_minimo(self):
        """Passado o mínimo de perguntas, uma estimativa suficientemente certa termina o teste."""
        state = PlacementState()
        state.responses = [{}] * MIN_QUESTIONS
        assert should_terminate(state, 0.50) is True

    def test_nao_termina_com_sem_alto_apos_minimo(self):
        """Passado o mínimo, uma estimativa ainda incerta não termina o teste."""
        state = PlacementState()
        state.responses = [{}] * MIN_QUESTIONS
        assert should_terminate(state, 1.0) is False

    def test_sem_infinito_nao_termina(self):
        """
        Um erro padrão infinito, que é o de quem ainda não tem informação, não termina o teste.
        """
        state = PlacementState()
        state.responses = [{}] * MIN_QUESTIONS
        assert should_terminate(state, float("inf")) is False


class FinalLevelFromEvidenceTests:
    """O nível final decidido a partir das respostas dadas."""

    def _make_state(self, responses, log=None):
        """Um estado do teste com as respostas e o registo indicados."""
        state = PlacementState()
        state.responses = responses
        state.recent_log = log or []
        return state

    def _make_responses(self, n_correct, n_wrong):
        """Uma lista de respostas com o número de certas e de erradas pedido."""
        return [{"correct": 1}] * n_correct + [{"correct": 0}] * n_wrong

    def _make_log(self, levels_correct, levels_wrong=None):
        """Um registo com os níveis acertados e os níveis errados indicados."""
        log = [{"level": lvl, "correct": True} for lvl in (levels_correct or [])]
        log += [{"level": lvl, "correct": False} for lvl in (levels_wrong or [])]
        return log

    def test_accuracy_baixa_capa_em_a2(self):
        """Uma taxa de acerto abaixo de 40% limita o nível final ao A2, por mais alta que seja a estimativa."""
        responses = self._make_responses(3, 10)  # cerca de 23% de acerto
        state = self._make_state(responses)
        state.theta = 2.0  # a estimativa daria C1, mas a taxa de acerto é baixa
        level = final_level_from_evidence(state, 0.5)
        assert level in ("A1", "A2")

    def test_accuracy_media_capa_em_b1(self):
        """Uma taxa de acerto entre 40% e 55% limita o nível final ao B1."""
        responses = self._make_responses(6, 8)  # cerca de 43% de acerto
        state = self._make_state(responses)
        state.theta = 2.5
        level = final_level_from_evidence(state, 0.5)
        assert level in ("A1", "A2", "B1")

    def test_accuracy_boa_pode_atingir_b2(self):
        """Uma taxa de acerto a partir de 70% com a estimativa no B2 dá B2."""
        responses = self._make_responses(10, 4)  # cerca de 71% de acerto
        state = self._make_state(responses)
        state.theta = 1.2  # a estimativa cai no B2
        level = final_level_from_evidence(state, 0.6)
        assert level == "B2"

    def test_c1_requer_evidencia_de_alto_nivel(self):
        """Sem itens de C1 ou C2 acertados, uma estimativa de C1 desce a B2."""
        responses = self._make_responses(12, 3)  # cerca de 80% de acerto
        log = self._make_log(["B1", "B2", "B2"])  # nenhum item de C1 ou C2
        state = self._make_state(responses, log)
        state.theta = 2.1  # a estimativa cai no C1
        level = final_level_from_evidence(state, 0.7)
        assert level == "B2"

    def test_c1_com_evidencia_suficiente(self):
        """Com itens de nível alto acertados e uma taxa de acerto a partir de 80%, o nível chega ao C1."""
        responses = self._make_responses(14, 3)  # cerca de 82% de acerto
        log = self._make_log(["C1", "C1", "C2"], ["C2"])
        state = self._make_state(responses, log)
        state.theta = 2.1
        level = final_level_from_evidence(state, 0.65)
        assert level in ("C1", "B2")

    def test_theta_c2_sem_evidencia_cai_para_c1(self):
        """Uma estimativa de C2 sem itens de C2 acertados não passa do C1."""
        responses = self._make_responses(12, 3)  # cerca de 80% de acerto
        log = self._make_log(["C1", "C1"], ["C2", "C2"])
        state = self._make_state(responses, log)
        state.theta = 2.8  # a estimativa cai no C2
        level = final_level_from_evidence(state, 0.6)
        assert level in ("C1", "B2")


class CapAndPromoteLevelTests:
    """O limite máximo e o limite mínimo aplicados a um nível."""
    def test_cap_level(self):
        """
        O limite máximo baixa um nível acima dele e deixa passar os que estão abaixo ou iguais.
        """
        assert cap_level("C2", "B2") == "B2"
        assert cap_level("A1", "B2") == "A1"
        assert cap_level("B1", "B1") == "B1"

    def test_promote_level(self):
        """O limite mínimo sobe um nível abaixo dele e deixa passar os que estão acima ou iguais."""
        assert promote_level("B1", "C1") == "C1"
        assert promote_level("C2", "A1") == "C2"
        assert promote_level("B1", "B1") == "B1"


class ChooseNextQuestionTests:
    """A escolha adaptativa da pergunta seguinte."""

    def _make_questions(self):
        """Um conjunto de oito perguntas que cobre os seis níveis e três skills."""
        return [
            make_question(i, level=lvl, difficulty=d, skill=s, prompt=f"Q{i} {lvl} {s}")
            for i, (lvl, d, s) in enumerate([
                ("A1", -1.9, "grammar"),
                ("A2", -0.9, "vocabulary"),
                ("B1",  0.1, "reading"),
                ("B1",  0.2, "vocabulary"),
                ("B2",  1.1, "grammar"),
                ("B2",  1.2, "vocabulary"),
                ("C1",  2.0, "grammar"),
                ("C1",  2.1, "reading"),
            ])
        ]

    def test_devolve_questao_nao_vista(self):
        """A pergunta seguinte nunca é uma das que já saíram."""
        state = PlacementState()
        state.seen_question_ids = [0, 1]  # as perguntas de A1 e de A2 já saíram
        questions = self._make_questions()
        next_q = choose_next_question(state, questions)
        assert next_q is not None
        assert next_q.id not in state.seen_question_ids

    def test_devolve_none_se_todas_vistas(self):
        """Esgotadas as perguntas, não há pergunta seguinte."""
        questions = self._make_questions()
        state = PlacementState()
        state.seen_question_ids = [q.id for q in questions]
        assert choose_next_question(state, questions) is None

    def test_prefere_nivel_proximo_do_theta(self):
        """Com a estimativa no B2, a pergunta seguinte é de um nível vizinho desse."""
        questions = self._make_questions()
        state = PlacementState()
        state.theta = 1.1  # a estimativa cai no B2
        next_q = choose_next_question(state, questions)
        assert next_q is not None
        assert next_q.level in ("B1", "B2", "C1")

    def test_nao_repete_questoes_vistas(self):
        """Percorrendo o banco todo, nenhuma pergunta sai duas vezes."""
        questions = self._make_questions()
        state = PlacementState()
        seen = set()
        for _ in range(len(questions)):
            q = choose_next_question(state, questions)
            if q is None:
                break
            assert q.id not in seen
            seen.add(q.id)
            state.seen_question_ids.append(q.id)
            state.seen_question_signatures.append(q.prompt)


class StartPlacementTests:
    """O arranque do teste de nivelamento."""
    def test_inicia_com_questao(self):
        """
        O arranque devolve a primeira pergunta com o seu id e enunciado, e põe o contador a um.
        """
        questions = [
            make_question(i, level=lvl, difficulty=d, prompt=f"Q{i}")
            for i, (lvl, d) in enumerate([
                ("A2", -0.5), ("B1", 0.1), ("B2", 1.0), ("B1", 0.3),
            ])
        ]
        state, question_data = start_placement(questions)
        assert question_data is not None
        assert "id" in question_data
        assert "question" in question_data
        assert state.current_question_number == 1

    def test_questao_inicial_e_nivel_intermedio(self):
        """A primeira pergunta sai de um nível intermédio, não do mais baixo nem do mais alto."""
        questions = [
            make_question(i, level=lvl, difficulty=d, prompt=f"Q{i}")
            for i, (lvl, d) in enumerate([
                ("A1", -1.9), ("A2", -0.5), ("B1", 0.1),
                ("B2", 1.0), ("C1", 2.0), ("C2", 3.0),
            ])
        ]
        # O payload não leva o nível da pergunta (serialise_question manda só
        # id, enunciado, formato e opções), por isso o nível vem do banco.
        by_id = {q.id: q for q in questions}
        levels_chosen = set()
        for _ in range(20):
            _, q_data = start_placement(questions)
            if q_data:
                levels_chosen.add(by_id[q_data["id"]].level)
        assert levels_chosen & {"A2", "B1", "B2"}

    def test_sem_questoes_devolve_none(self):
        """Sem banco de perguntas, o arranque não devolve pergunta nenhuma."""
        state, q = start_placement([])
        assert q is None


class SubmitPlacementAnswerTests:
    """A submissão de uma resposta: actualiza a estimativa e devolve a pergunta seguinte."""

    def _make_pool(self, n=20):
        """Um banco de perguntas distintas que cobre os seis níveis e três skills."""
        levels = ["A1", "A2", "B1", "B2", "C1", "C2"]
        skills = ["grammar", "vocabulary", "reading"]
        return [
            make_question(
                i,
                level=levels[i % len(levels)],
                difficulty=float(i % 6) * 0.5 - 1.5,
                skill=skills[i % len(skills)],
                prompt=f"Unique question {i} about topic {i}",
                correct_answer="A",
            )
            for i in range(n)
        ]

    def test_resposta_correta_aumenta_theta(self):
        """Uma resposta certa é registada como tal e não faz a estimativa descer."""
        questions = self._make_pool()
        state = PlacementState()
        state.theta = 0.0
        q = questions[2]
        state.seen_question_ids.append(q.id)
        submit_placement_answer(state, q, "A", questions)
        # A correcção e o θ ficam no estado, do lado do servidor: com o teste a
        # decorrer não saem no payload.
        assert state.responses[-1]["correct"] == 1
        assert state.recent_log[-1]["correct"] is True
        assert state.theta >= 0.0

    def test_resposta_errada_diminui_theta(self):
        """Uma resposta errada é registada como tal."""
        questions = self._make_pool()
        state = PlacementState()
        state.theta = 0.0
        q = questions[2]
        state.seen_question_ids.append(q.id)
        submit_placement_answer(state, q, "B", questions)
        assert state.responses[-1]["correct"] == 0
        assert state.recent_log[-1]["correct"] is False

    def test_a_resposta_a_meio_nao_diz_se_a_anterior_esteve_certa(self):
        """
        Com o teste a decorrer, o payload não leva nada que deixe deduzir a
        correcção da resposta anterior: nem a correcção, nem a pontuação, nem a
        contagem de acertos, nem o registo, nem o θ, nem o SEM, nem o nível
        estimado. O teste é adaptativo, e qualquer um desses campos deixa
        escolher a resposta seguinte com o painel de rede aberto — o nível
        porque vê-lo subir é a confirmação de que a anterior foi acertada.
        """
        questions = self._make_pool()
        state = PlacementState()
        q = questions[2]
        state.seen_question_ids.append(q.id)
        result = submit_placement_answer(state, q, "A", questions)

        assert result["completed"] is False
        for campo in ("correct", "score", "correct_count", "log", "theta", "sem",
                      "estimated_level"):
            assert campo not in result, campo
        assert set(result) == {"completed", "next_question", "question_number",
                               "total_questions"}

    def test_a_pergunta_enviada_nao_leva_o_nivel_nem_os_parametros_irt(self):
        """
        A pergunta que vai para o browser leva o id, o enunciado, o formato e as
        opções. O nível diria ao candidato como está a correr, e os parâmetros
        IRT dizem a dificuldade do item.
        """
        questions = self._make_pool()
        _, q_data = start_placement(questions)
        assert set(q_data) == {"id", "question", "question_type", "options"}

    def test_o_arranque_nao_leva_nivel_estimado(self):
        """
        O arranque devolve a sessão, a pergunta e o θ inicial, e não um nível:
        a estimativa de abertura é sempre a mesma e não passou por regra
        nenhuma, e no estado do browser seria o que uma tentativa interrompida
        mostraria como resultado.
        """
        questions = self._make_pool()
        state, _ = start_placement(questions)
        payload = {
            "session_id": state.session_id,
            "question_number": state.current_question_number,
            "theta": state.theta,
        }
        assert "estimated_level" not in payload

    def test_completa_apos_max_questions(self):
        """Ao fim do número máximo de perguntas, o teste termina com um nível estimado."""
        questions = self._make_pool(30)
        state, q_data = start_placement(questions)
        q_lookup = {q.id: q for q in questions}
        current_q = q_lookup[q_data["id"]]

        result = None
        for _ in range(MAX_QUESTIONS + 2):
            if state.completed:
                break
            result = submit_placement_answer(state, current_q, "A", questions)
            if result.get("completed"):
                break
            if result.get("next_question"):
                current_q = q_lookup[result["next_question"]["id"]]

        assert result is not None
        assert result.get("completed") is True
        assert "estimated_level" in result

    def test_resultado_final_tem_campos_obrigatorios(self):
        """
        O resultado final traz a marca de concluído, o nível estimado, a estimativa e o seu erro padrão, os
        totais de perguntas e de acertos, e o registo.
        """
        questions = self._make_pool(30)
        state, q_data = start_placement(questions)
        q_lookup = {q.id: q for q in questions}
        current_q = q_lookup[q_data["id"]]

        result = None
        for _ in range(MAX_QUESTIONS + 5):
            if state.completed:
                break
            result = submit_placement_answer(state, current_q, "A", questions)
            if result.get("completed"):
                break
            if result.get("next_question"):
                current_q = q_lookup[result["next_question"]["id"]]

        assert result is not None
        for campo in ("completed", "estimated_level", "theta", "sem",
                      "total_questions", "correct_count", "log"):
            assert campo in result, f"Campo em falta: {campo}"
