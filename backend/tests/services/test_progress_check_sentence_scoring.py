"""
tests/services/test_progress_check_sentence_scoring.py

Testes do Writing exercício 1 do Progress Check (sem BD):
- leitura das respostas alternativas (ACCEPTED) de sentence_mechanics e do
  exemplo de sentence_rewrite em load_progress_check_exercises;
- pontuação exacta de sentence_mechanics com alternativas;
- avaliação de sentence_rewrite (services/ai/engines/sentence_rewrite_scoring.py):
  sentido e instrução numa chamada, gramática numa chamada por frase aceite,
  com o LLM substituído por uma função de teste;
- o que conta como feedback para o cartão de resultado: a chave "objective",
  que o painel do perfil não desenha, não conta.
"""
from types import SimpleNamespace

import pytest

from api.management.commands.load_progress_check_exercises import Command, _parse_repeated_pairs
from api.core.exceptions import ScoringUnavailable
from api.services.ai.engines import sentence_rewrite_scoring
from api.services.ai.engines.sentence_rewrite_scoring import evaluate_sentence_rewrites, normalise_sentence
from api.services.progress_check.progress_check import (
    _score_objective_exercises,
    _tem_feedback_desenhavel,
    progress_check_weighted_score,
)
from api.selectors.progress_check.progress_check import progress_check_module_weights

# Um ficheiro de exercício de pontuação e maiúsculas, com alternativas.
MECHANICS_FILE = """INSTRUCTIONS: Add capital letters and punctuation to each sentence.

QUESTIONS:
1: hes carlos ferreira and hes brazilian
2: this isnt his first time in colombia
6: he likes languages movies and jazz

ANSWERS: 1=He's Carlos Ferreira and he's Brazilian. | 2=This isn't his first time in Colombia. | 6=He likes languages, movies, and jazz.
ACCEPTED: 1=He's Carlos Ferreira, and he's Brazilian. | 6=He likes languages, movies and jazz. | 6=He likes languages, movies, and jazz.
"""

# Um ficheiro de exercício de reescrita de frases.
REWRITE_FILE = """INSTRUCTIONS: Rewrite each blunt or overly direct sentence so it expresses the same opinion more diplomatically.

QUESTIONS:
1: You're wrong about that.
2: That's a stupid idea.

ANSWERS: 1=I'm not sure I'd agree with that. | 2=I'm not sure that idea would work.
"""


def _mechanics_exercise(questions):
    """Um exercício de sentence_mechanics da parte 1 com as perguntas indicadas."""
    return SimpleNamespace(part=1, exercise_type="sentence_mechanics", content={"questions": questions})


class ParseRepeatedPairsTests:
    """A leitura de uma linha de pares "chave=valor" separados por barra vertical."""
    def test_junta_valores_da_mesma_chave_pela_ordem(self):
        """Valores repetidos da mesma chave juntam-se numa lista, pela ordem em que aparecem."""
        assert _parse_repeated_pairs("3=a | 1=b | 3=c") == {"3": ["a", "c"], "1": ["b"]}

    def test_ignora_segmentos_sem_igual(self):
        """Segmentos sem sinal de igual são descartados."""
        assert _parse_repeated_pairs("lixo | 2=x") == {"2": ["x"]}


class ParseSentenceMechanicsTests:
    """A leitura do ficheiro de um exercício de pontuação e maiúsculas."""
    def test_accepted_comeca_pela_resposta_e_junta_alternativas_sem_repetidos(self):
        """
        A lista de respostas aceites começa pela resposta da chave e junta-lhe as alternativas, sem repetidos.
        """
        questions = Command()._parse_sentence_mechanics(MECHANICS_FILE, None)["questions"]
        by_number = {q["number"]: q for q in questions}
        assert by_number[1]["accepted"] == [
            "He's Carlos Ferreira and he's Brazilian.",
            "He's Carlos Ferreira, and he's Brazilian.",
        ]
        assert by_number[6]["accepted"] == [
            "He likes languages, movies, and jazz.",
            "He likes languages, movies and jazz.",
        ]

    def test_frase_sem_alternativas_aceita_so_a_resposta(self):
        """Uma frase sem alternativas declaradas aceita apenas a resposta da chave."""
        questions = Command()._parse_sentence_mechanics(MECHANICS_FILE, None)["questions"]
        assert {q["number"]: q for q in questions}[2]["accepted"] == ["This isn't his first time in Colombia."]

    def test_accepted_com_numero_inexistente_falha(self):
        """Uma alternativa para um número de frase que não existe é recusada com erro."""
        text = MECHANICS_FILE.replace("ACCEPTED: 1=", "ACCEPTED: 9=")
        with pytest.raises(ValueError):
            Command()._parse_sentence_mechanics(text, None)


class ParseSentenceRewriteTests:
    """A leitura do ficheiro de um exercício de reescrita de frases."""
    def test_le_original_e_exemplo_sem_accepted(self):
        """
        Cada item fica com o número, a frase original e o exemplo de resposta; não há lista de respostas
        aceites, porque a correcção é feita pelo modelo.
        """
        questions = Command()._parse_sentence_rewrite(REWRITE_FILE, None)["questions"]
        assert questions[0] == {
            "number": 1,
            "original": "You're wrong about that.",
            "answer": "I'm not sure I'd agree with that.",
        }


class ScoreSentenceMechanicsTests:
    """A pontuação de um exercício de pontuação e maiúsculas."""
    def test_alternativa_conta_como_certa(self):
        """Uma resposta igual a uma das alternativas aceites conta como certa."""
        exercise = _mechanics_exercise([{
            "number": 6,
            "original": "he likes languages movies and jazz",
            "answer": "He likes languages, movies, and jazz.",
            "accepted": ["He likes languages, movies, and jazz.", "He likes languages, movies and jazz."],
        }])
        correct, total, results = _score_objective_exercises([exercise], {"1-6": "He likes languages, movies and jazz."})
        assert (correct, total) == (1, 1)
        assert results[0]["is_correct"] is True

    def test_comparacao_continua_exacta(self):
        """A comparação é exacta: a mesma frase com a inicial em minúscula conta como errada."""
        exercise = _mechanics_exercise([{
            "number": 6,
            "original": "he likes languages movies and jazz",
            "answer": "He likes languages, movies, and jazz.",
            "accepted": ["He likes languages, movies, and jazz.", "He likes languages, movies and jazz."],
        }])
        correct, _, _ = _score_objective_exercises([exercise], {"1-6": "he likes languages, movies and jazz."})
        assert correct == 0

    def test_conteudo_sem_accepted_usa_answer(self):
        """Um conteúdo sem lista de aceites compara com a resposta da chave."""
        exercise = _mechanics_exercise([{"number": 1, "original": "hes here", "answer": "He's here."}])
        correct, total, _ = _score_objective_exercises([exercise], {"1-1": "He's here."})
        assert (correct, total) == (1, 1)

    def test_resposta_vazia_e_errada(self):
        """Uma pergunta sem resposta do aluno conta como errada."""
        exercise = _mechanics_exercise([{"number": 1, "original": "hes here", "answer": "He's here.", "accepted": ["He's here."]}])
        correct, _, _ = _score_objective_exercises([exercise], {})
        assert correct == 0


class NormaliseSentenceTests:
    """A normalização de uma frase antes de a comparar."""
    def test_ignora_maiusculas_espacos_apostrofos_e_pontuacao_final(self):
        """
        Maiúsculas, espaços à volta e a mais, apóstrofo tipográfico e pontuação final não distinguem duas
        frases iguais.
        """
        assert normalise_sentence("  I\u2019m  NOT sure.  ") == normalise_sentence("i'm not sure")


class EvaluateSentenceRewritesTests:
    """A avaliação das reescritas de frases pelo modelo."""
    ITEMS = [
        {"number": 1, "original": "You're wrong about that.", "model_answer": "I'm not sure I'd agree with that.", "student_answer": ""},
        {"number": 2, "original": "That's a stupid idea.", "model_answer": "I'm not sure that idea would work.", "student_answer": "that's a stupid idea"},
        {"number": 3, "original": "Nobody agrees with you.", "model_answer": "Not everyone would agree with that, I think.", "student_answer": "not everyone would agree with that, i think"},
        {"number": 4, "original": "Your argument makes no sense.", "model_answer": "I'm finding it hard to follow your argument.", "student_answer": "I'm not sure your argument quite works."},
        {"number": 5, "original": "That's not true at all.", "model_answer": "I don't think that's quite right.", "student_answer": "That's totally false."},
    ]

    def _patch_llm(self, monkeypatch, judgment, grammar=None):
        """
        Substitui o LLM. `judgment` responde à chamada de sentido e instrução;
        `grammar` ({número da frase: resposta}) responde às chamadas de
        gramática, e por omissão diz que todas as frases estão correctas.
        Devolve a lista de chamadas feitas: ("judgment" | "grammar", prompt).
        """
        calls = []
        grammar = grammar or {}
        answers = {item["student_answer"]: item["number"] for item in self.ITEMS}

        def fake_judgment(prompt):
            """
            Devolve a resposta de gramática ou a de sentido conforme o prompt, e regista a chamada.
            """
            if prompt.startswith("You are checking the grammar"):
                calls.append(("grammar", prompt))
                sentence = prompt.split("<<<", 1)[1].split(">>>", 1)[0]
                return grammar.get(answers[sentence], {"grammatical": True})
            calls.append(("judgment", prompt))
            return judgment

        monkeypatch.setattr(sentence_rewrite_scoring.AngloBotService, "get_structured_judgment", fake_judgment)
        return calls

    def test_vazia_igual_ao_original_e_igual_ao_exemplo_decididas_sem_llm(self, monkeypatch):
        """
        Uma resposta vazia, uma igual à frase original e uma igual ao exemplo são decididas sem chamar o
        modelo; só as restantes vão numa única chamada de sentido.
        """
        calls = self._patch_llm(monkeypatch, {"results": [{"number": 4, "correct": True}, {"number": 5, "correct": False}]})
        verdicts = evaluate_sentence_rewrites(level="C1", instructions="Rewrite diplomatically.", items=self.ITEMS)
        assert verdicts == {1: False, 2: False, 3: True, 4: True, 5: False}
        judgment_prompts = [prompt for kind, prompt in calls if kind == "judgment"]
        assert len(judgment_prompts) == 1
        assert "Sentence 4" in judgment_prompts[0] and "Sentence 5" in judgment_prompts[0]
        assert "Sentence 1" not in judgment_prompts[0] and "Sentence 3" not in judgment_prompts[0]

    def test_sem_frases_por_decidir_nao_chama_o_llm(self, monkeypatch):
        """Se todas as frases forem decididas pelas regras, o modelo não é chamado."""
        calls = self._patch_llm(monkeypatch, None)
        verdicts = evaluate_sentence_rewrites(level="C1", instructions="x", items=self.ITEMS[:3])
        assert verdicts == {1: False, 2: False, 3: True}
        assert calls == []

    def test_falha_do_llm_nao_da_veredicto_nenhum(self, monkeypatch):
        """
        Se o modelo não responder, não há veredicto: nem as frases que
        dependiam dele, nem as que as regras já tinham decidido.

        Marcá-las como erradas era dar ao aluno uma nota que ele não teve. Quem
        apanha a excepção é o serviço do Progress Check, que marca a tentativa
        como falha técnica (services/progress_check/progress_check.py).
        """
        calls = self._patch_llm(monkeypatch, None)
        with pytest.raises(ScoringUnavailable):
            evaluate_sentence_rewrites(level="C1", instructions="x", items=self.ITEMS)
        assert [kind for kind, _ in calls] == ["judgment"]

    def test_entradas_mal_formadas_sao_ignoradas(self, monkeypatch):
        """
        Entradas da resposta do modelo sem o formato esperado são ignoradas e a frase fica errada; um número
        em texto continua a ser aceite.
        """
        self._patch_llm(monkeypatch, {"results": [{"number": 4, "correct": "yes"}, {"number": "5", "correct": True}, "lixo"]})
        verdicts = evaluate_sentence_rewrites(level="C1", instructions="x", items=self.ITEMS)
        assert verdicts[4] is False
        assert verdicts[5] is True

    def test_gramatica_so_e_verificada_nas_frases_aceites(self, monkeypatch):
        """
        A gramática só é verificada nas frases que o modelo aceitou, uma chamada por frase, e o pedido indica
        o nível do aluno.
        """
        calls = self._patch_llm(monkeypatch, {"results": [{"number": 4, "correct": True}, {"number": 5, "correct": False}]})
        evaluate_sentence_rewrites(level="C1", instructions="x", items=self.ITEMS)
        grammar_prompts = [prompt for kind, prompt in calls if kind == "grammar"]
        assert len(grammar_prompts) == 1
        assert "<<<I'm not sure your argument quite works.>>>" in grammar_prompts[0]
        assert "C1-level student" in grammar_prompts[0]

    def test_frase_aceite_com_erro_de_gramatica_conta_como_errada(self, monkeypatch):
        """Uma frase aceita no sentido mas com erro de gramática conta como errada."""
        self._patch_llm(
            monkeypatch,
            {"results": [{"number": 4, "correct": True}, {"number": 5, "correct": True}]},
            grammar={4: {"grammatical": False}},
        )
        verdicts = evaluate_sentence_rewrites(level="C1", instructions="x", items=self.ITEMS)
        assert verdicts[4] is False
        assert verdicts[5] is True

    def test_falha_do_llm_na_gramatica_nao_da_veredicto_nenhum(self, monkeypatch):
        """
        O modelo não responder à verificação de gramática é avaria, e não um
        erro de gramática do aluno: não há veredicto.
        """
        self._patch_llm(
            monkeypatch,
            {"results": [{"number": 4, "correct": True}, {"number": 5, "correct": True}]},
            grammar={4: None},
        )
        with pytest.raises(ScoringUnavailable):
            evaluate_sentence_rewrites(level="C1", instructions="x", items=self.ITEMS)

    def test_resposta_invalida_na_gramatica_conta_como_errada(self, monkeypatch):
        """
        Uma resposta com o campo no formato errado é diferente de uma falha: o
        modelo respondeu, a resposta não serve, e a frase fica por correcta não
        provada.
        """
        self._patch_llm(
            monkeypatch,
            {"results": [{"number": 4, "correct": True}, {"number": 5, "correct": True}]},
            grammar={4: {"grammatical": "yes"}, 5: {"grammatical": True}},
        )
        verdicts = evaluate_sentence_rewrites(level="C1", instructions="x", items=self.ITEMS)
        assert verdicts[4] is False
        assert verdicts[5] is True


class WeightedScoreTests:
    """A nota global do Progress Check, a partir das notas por módulo."""

    def test_com_os_quatro_modulos_e_a_media_ponderada_de_sempre(self):
        """Com os quatro módulos pontuados, o resultado é a soma de nota × peso."""
        pesos = {"listening": 0.25, "reading_use_of_english": 0.25, "writing": 0.25, "speaking": 0.25}
        notas = {"listening": 80.0, "reading_use_of_english": 60.0, "writing": 40.0, "speaking": 20.0}
        assert progress_check_weighted_score(notas, pesos) == pytest.approx(50.0)

    def test_um_modulo_sem_nota_nao_conta_como_zero(self):
        # Contado como zero, um módulo que a avaliação não corre reprova um
        # aluno que acertou em tudo o que lhe foi perguntado.
        """
        Um módulo a None sai da média e os pesos repartem-se pelos restantes, em vez de ele entrar a zero.
        """
        pesos = {"listening": 0.25, "reading_use_of_english": 0.25, "writing": 0.25, "speaking": 0.25}
        notas = {"listening": None, "reading_use_of_english": 100.0, "writing": 100.0, "speaking": 100.0}
        assert progress_check_weighted_score(notas, pesos) == pytest.approx(100.0)

    def test_os_pesos_dos_que_ficam_mantem_a_proporcao_entre_si(self):
        """Saindo um módulo, os que ficam pesam entre si na mesma proporção."""
        pesos = {"listening": 0.4, "reading_use_of_english": 0.3, "writing": 0.2, "speaking": 0.1}
        notas = {"listening": None, "reading_use_of_english": 100.0, "writing": 0.0, "speaking": 0.0}
        # 0,3 de 0,6 é metade do peso que resta.
        assert progress_check_weighted_score(notas, pesos) == pytest.approx(50.0)

    def test_sem_nenhum_modulo_com_nota_a_nota_global_e_zero(self):
        """Sem nada por onde fazer média, a nota global é zero e não um erro."""
        pesos = progress_check_module_weights("A1")
        notas = {module: None for module in pesos}
        assert progress_check_weighted_score(notas, pesos) == 0.0

    def test_os_pesos_de_cada_nivel_somam_um(self):
        # É o que faz a média ponderada com os quatro módulos ser uma
        # percentagem, e o que a repartição acima mantém verdadeiro.
        """Em cada um dos seis níveis, os pesos dos quatro módulos somam 1."""
        for nivel in ("A1", "A2", "B1", "B2", "C1", "C2"):
            pesos = progress_check_module_weights(nivel)
            assert sum(pesos.values()) == pytest.approx(1.0), (nivel, pesos)


class FeedbackDesenhavelTests:
    """
    O que o cartão de resultado pode prometer é o que o painel do perfil
    desenha, e o painel deixa de fora a chave "objective".
    """

    def test_so_o_certo_ou_errado_por_pergunta_nao_conta(self):
        """Um módulo que correu e não produziu critérios não promete feedback."""
        assert _tem_feedback_desenhavel({"objective": [{"question": 1, "correct": True}]}) is False

    def test_a_lista_vazia_do_objective_tambem_nao_conta(self):
        # `{"objective": []}` é um dicionário com conteúdo e era por aqui que a
        # conta antiga dava True: o campo estava preenchido.
        """Nem o campo com a chave e a lista vazia."""
        assert _tem_feedback_desenhavel({"objective": []}) is False

    def test_uma_entrada_de_criterios_conta(self):
        """Com uma entrada além do objective, há o que desenhar."""
        gravado = {"objective": [], "guided_email": {"criteria": {"task": {"score": 3}}}}
        assert _tem_feedback_desenhavel(gravado) is True

    def test_o_campo_vazio_e_o_por_gravar_nao_contam(self):
        """Um módulo que não correu não promete nada."""
        assert _tem_feedback_desenhavel({}) is False
        assert _tem_feedback_desenhavel(None) is False
