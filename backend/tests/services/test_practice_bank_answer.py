"""
tests/services/test_practice_bank_answer.py

Testes da correcção das respostas aos exercícios do banco do Practice, sem BD:
- services/practice/bank_grading.py: cada tipo com os ficheiros reais das
  fixtures (todas certas, erradas, em falta, formas aceites, explicação só da
  opção escolhida, glosses e transcrição) e recusa dos tipos sem correcção;
- correcção em duas fases: pista sem resposta na 1.ª, sem nova tentativa nas
  perguntas de 2 opções, glosses, transcrição e falantes só no fim; partes de
  caixa de um listening e ordens alternativas do word_order;
- services/practice/practice_bank.py: exercício bloqueado ou inexistente,
  tipo sem correcção, registo da 1.ª tentativa com a pontuação parcial e nova
  tentativa sem registo (modelos e registo substituídos por objectos de teste).
"""
from pathlib import Path
from types import SimpleNamespace

import pytest

from api.core.exceptions import ApplicationError
from api.management.commands.load_practice_exercises import PracticeFileError, PARSERS, exercise_files, read_exercise_file
from api.selectors.practice.practice_bank import HIDDEN_CONTENT_KEYS, HIDDEN_QUESTION_KEYS, content_for_learner
from api.services.practice import practice_bank as bank_service
from api.services.practice.bank_grading import (
    GRADABLE_TYPES,
    answer_letters,
    equivalent_answer_forms,
    grade_exercise,
    normalize_exact_answer,
    normalize_typed_answer,
)

# A raiz das fixtures do Practice.
PRACTICE = Path(__file__).resolve().parents[2] / "api" / "fixtures" / "dashboard" / "practice"

# Os tipos que o leitor aceita aqui: os corrigíveis mais a escrita guiada, que não é corrigida
# automaticamente mas precisa de ser lida.
VALID_TYPES = GRADABLE_TYPES | {"guided_writing"}


def _load(relative: str) -> tuple[str, dict]:
    """O par (tipo, conteúdo) de um exercício do Practice, lido pelo parser do loader."""
    return read_exercise_file(PRACTICE / relative, VALID_TYPES)


def _right_answers(exercise_type: str, content: dict) -> dict[str, str]:
    """O mapa número → resposta certa de todas as perguntas do exercício."""
    return {str(q["number"]): q["answer"] for q in content["questions"]}


# Um ficheiro real por tipo de exercício corrigível, para a correcção ser exercitada com o
# conteúdo das fixtures e não só com conteúdo montado.
REAL_FILES = [
    "my_vocabulary/B1/uk/unit_1/common_adjectives_01.txt",
    "my_vocabulary/B1/uk/unit_1/common_adjectives_02.txt",
    "my_vocabulary/B1/uk/unit_1/adverbs_01.txt",
    "my_grammar/B1/uk/unit_1/question_forms_02.txt",
    "my_grammar/B1/uk/unit_1/present_simple_continuous_02.txt",
    "my_grammar/B2/uk/unit_1/review_of_tenses_02.txt",
    "my_speaking/B1/us/unit_1/greeting_people_ending_conversations_01.txt",
    "my_speaking/B2/uk/unit_1/explaining_and_checking_understanding_01.txt",
    "my_reading/B1/uk/unit_1/reading_01.txt",
    "my_reading/B2/us/unit_1/reading_01.txt",
    "my_writing/B2/uk/unit_1/writing_skills_01.txt",
    "my_listening/B1/us/unit_1/listening_01/listening_01.txt",
]


class GradeExerciseTests:
    """A correcção de cada tipo de exercício, com conteúdo montado e com as fixtures reais."""
    def test_frase_de_duas_opcoes_mostra_logo_a_resposta(self):
        """
        Com duas opções não há nova tentativa: a resposta certa e a explicação da opção escolhida
        saem logo, e a correcção fica final.
        """
        content = {
            "questions": [
                {"number": 1, "stem": "write the article in your own language first.", "options": {"A": "Good", "B": "Bad"},
                 "answer": "B", "clue": "It rarely sounds natural."},
                {"number": 2, "stem": "check your writing when you have finished.", "options": {"A": "Good", "B": "Bad"},
                 "answer": "A", "clue": "Checking finds mistakes."},
            ],
        }
        result = grade_exercise("statement_choice", content, {"1": "A", "2": "A"}, reveal=False)
        wrong = next(r for r in result["results"] if r["number"] == 1)
        assert wrong["correct"] is False
        assert wrong["retry_allowed"] is False
        assert wrong["correct_answer"] == "B"
        assert result["correct_count"] == 1
        assert result["final"] is True

    def test_letras_trocadas_comparam_so_as_letras_e_devolvem_a_forma_da_chave(self):
        """
        A comparação ignora maiúsculas, espaços e pontuação; a primeira correcção dá a pista sem a
        resposta, e a segunda revela a forma escrita na chave.
        """
        assert answer_letters("the U.S.") == "theus"
        content = {
            "questions": [
                {"number": 1, "stem": "London is in [[1]].", "letters": ["u", "t", "e", "h", "k"], "answer": "the UK", "clue": "Two words."},
                {"number": 2, "stem": "New York is in [[2]].", "letters": ["s", "h", "u", "t", "e"], "answer": "the U.S.", "clue": "Two words."},
            ],
        }
        result = grade_exercise("letter_order", content, {"1": "theuk", "2": "THE us"}, reveal=False)
        assert [r["correct"] for r in result["results"]] == [True, True]
        assert result["results"][0]["correct_answer"] == "the UK"
        first = grade_exercise("letter_order", content, {"1": "tehuk", "2": ""}, reveal=False)
        wrong = first["results"][0]
        assert wrong["correct"] is False and wrong["retry_allowed"] is True
        assert wrong["correct_answer"] is None and wrong["clue"] == "Two words."
        assert first["results"][1]["correct"] is False
        assert first["final"] is False
        retry = grade_exercise("letter_order", content, {"1": "tehuk"}, reveal=True)
        assert retry["results"][0]["correct_answer"] == "the UK" and retry["final"] is True

    def test_frase_corrigida_conta_maiusculas_e_pontuacao(self):
        """
        A comparação de frase reduz os espaços e troca o apóstrofo tipográfico, mas conta
        maiúsculas e pontuação.
        """
        assert normalize_exact_answer("  This  is Diana\u2019s. ") == "This is Diana's."
        content = {
            "questions": [
                {"number": 1, "sentence": "This is diana", "answer": "This is Diana.", "accepted": ["This is Diana!"], "clue": "Names."},
                {"number": 2, "sentence": "I'm from Mexico.", "answer": "I'm from Mexico.", "accepted": [], "clue": "Look again."},
            ],
        }
        result = grade_exercise("sentence_correction", content, {"1": " This is  Diana! ", "2": "I'm from Mexico."}, reveal=False)
        assert [r["correct"] for r in result["results"]] == [True, True]
        first = grade_exercise("sentence_correction", content, {"1": "this is Diana.", "2": "I'm from mexico."}, reveal=False)
        assert [r["correct"] for r in first["results"]] == [False, False]
        assert first["results"][0]["retry_allowed"] and first["results"][0]["correct_answer"] is None

    def test_todas_certas_em_cada_tipo_real(self):
        """Em cada ficheiro real listado, as respostas da chave dão tudo certo."""
        for relative in REAL_FILES:
            exercise_type, content = _load(relative)
            result = grade_exercise(exercise_type, content, _right_answers(exercise_type, content))
            assert result["all_correct"], relative
            assert result["correct_count"] == result["total"] == len(content["questions"])

    def test_todas_as_fixtures_certas_erradas_e_sem_resposta_escondida(self):
        """
        Em cada ficheiro das fixtures: as respostas da chave dão tudo certo, a
        ausência de respostas dá tudo errado, e o que vai para o browser não
        traz nada que sirva para corrigir.
        """
        checked = 0
        for unit_dir in sorted(PRACTICE.glob("my_*/*/*/unit_*")):
            files, errors = exercise_files(unit_dir)
            assert errors == [], errors
            for path in files:
                try:
                    exercise_type, content = read_exercise_file(path, set(PARSERS))
                except PracticeFileError as exc:
                    raise AssertionError(f"{path}: {exc}") from exc
                visible = content_for_learner(content)
                assert not set(HIDDEN_CONTENT_KEYS) & set(visible), path
                for question in visible.get("questions") or []:
                    assert not set(HIDDEN_QUESTION_KEYS) & set(question), (path, question.get("number"))
                if exercise_type not in GRADABLE_TYPES:
                    continue
                right = grade_exercise(exercise_type, content, _right_answers(exercise_type, content))
                assert right["all_correct"], path
                empty = grade_exercise(exercise_type, content, {}, reveal=False)
                assert empty["correct_count"] == 0, path
                checked += 1
        assert checked >= 70

    def test_sem_respostas_tudo_errado(self):
        """Sem respostas, nenhuma conta certa e todas trazem a resposta certa."""
        exercise_type, content = _load("my_reading/B1/uk/unit_1/reading_01.txt")
        result = grade_exercise(exercise_type, content, {})
        assert result["correct_count"] == 0 and not result["all_correct"]
        assert all(r["given"] == "" and r["correct_answer"] for r in result["results"])

    def test_escolha_errada_traz_a_pista_e_so_a_explicacao_da_opcao_escolhida(self):
        """Uma escolha errada traz a pista e só a explicação da opção que o aluno escolheu."""
        exercise_type, content = _load("my_grammar/B1/uk/unit_1/present_simple_continuous_01.txt")
        answers = _right_answers(exercise_type, content)
        answers["1"] = "a"  # a certa é C; a letra em minúscula também é aceite
        result = grade_exercise(exercise_type, content, answers)
        first = result["results"][0]
        assert first["correct"] is False and first["given"] == "A" and first["correct_answer"] == "C"
        assert first["clue"]

    def test_formas_escritas_aceites_e_normalizacao(self):
        """
        As formas alternativas são aceites com espaços e maiúsculas a mais e com apóstrofo
        tipográfico; uma forma que não está na lista conta errada.
        """
        exercise_type, content = _load("my_grammar/B1/uk/unit_1/present_simple_continuous_02.txt")
        answers = _right_answers(exercise_type, content)
        answers["1"] = "  IS   buying "  # forma alternativa, com espaços e maiúsculas a mais
        answers["2"] = "don\u2019t"          # apóstrofo tipográfico
        result = grade_exercise(exercise_type, content, answers)
        assert result["results"][0]["correct"] and result["results"][1]["correct"]
        answers["3"] = "sends"
        assert not grade_exercise(exercise_type, content, answers)["results"][2]["correct"]

    def test_colocar_palavra_aceita_a_alternativa(self):
        """A posição alternativa da palavra é aceite."""
        exercise_type, content = _load("my_vocabulary/B1/uk/unit_1/adverbs_01.txt")
        question = next(q for q in content["questions"] if q.get("accepted"))
        result = grade_exercise(exercise_type, content, {str(question["number"]): question["accepted"][0]})
        assert next(r for r in result["results"] if r["number"] == question["number"])["correct"]

    def test_glosses_e_transcricao_so_no_resultado(self):
        """As definições e a transcrição saem no resultado da correcção, cada uma no seu tipo."""
        exercise_type, content = _load("my_vocabulary/B1/uk/unit_1/common_adjectives_01.txt")
        assert grade_exercise(exercise_type, content, {})["glosses"]
        exercise_type, content = _load("my_listening/B1/uk/unit_1/listening_01/listening_01.txt")
        result = grade_exercise(exercise_type, content, {})
        assert result["transcript"][0]["speaker"] == "PRESENTER"
        assert result["glosses"] is None

    def test_caixa_de_verbos_corrige_a_forma_escrita_e_aceita_alternativas(self):
        """
        A caixa de verbos aceita a forma alternativa e normaliza espaços e maiúsculas; a forma
        errada do verbo certo conta errada.
        """
        exercise_type, content = _load("my_grammar/B2/us/unit_1/review_of_tenses_02.txt")
        assert exercise_type == "gap_verb_box"
        answers = _right_answers(exercise_type, content)
        answers["8"] = "did not have"   # forma alternativa aceite
        answers["1"] = "  HAVE  "       # espaços e maiúsculas a mais
        answers["2"] = "meet"           # forma errada do verbo certo
        result = grade_exercise(exercise_type, content, answers)
        assert result["results"][7]["correct"] and result["results"][0]["correct"]
        assert not result["results"][1]["correct"]
        assert result["correct_count"] == result["total"] - 1

    def test_caixa_de_verbos_so_diz_o_verbo_de_cada_item_no_fim(self):
        """O verbo de cada item só sai na correcção final."""
        exercise_type, content = _load("my_grammar/B2/uk/unit_1/review_of_tenses_02.txt")
        primeira = grade_exercise(exercise_type, content, {}, reveal=False)
        assert primeira["final"] is False and primeira["item_verbs"] is None
        nova = grade_exercise(exercise_type, content, {}, reveal=True)
        assert nova["final"] is True and nova["item_verbs"]["8"] == "get"

    def test_recusa_tipos_sem_correcao_automatica(self):
        """Corrigir um tipo sem correcção automática levanta `ValueError`."""
        exercise_type, content = _load("my_writing/B1/uk/unit_1/writing_01.txt")
        with pytest.raises(ValueError):
            grade_exercise(exercise_type, content, {})

    def test_primeira_correcao_da_a_pista_e_esconde_a_resposta_das_que_podem_ser_tentadas(self):
        """
        Na primeira correcção, as perguntas com nova tentativa saem sem a resposta certa e as que
        não a têm saem com ela; a correcção não fica final.
        """
        exercise_type, content = _load("my_grammar/B1/uk/unit_1/present_simple_continuous_01.txt")
        answers = _right_answers(exercise_type, content)
        answers["1"] = "A"
        result = grade_exercise(exercise_type, content, answers, reveal=False)
        first = result["results"][0]
        assert first["retry_allowed"] and first["correct_answer"] is None
        assert result["results"][1]["correct_answer"] and not result["results"][1]["retry_allowed"]
        assert result["final"] is False

    def test_ordem_dos_excertos_compara_a_posicao_como_texto(self):
        """
        Duas posições trocadas contam as duas erradas, o excerto já numerado não é pergunta, e
        espaços a mais na posição escrita não contam como erro.
        """
        exercise_type, content = _load("my_speaking/B2/uk/unit_1/explaining_and_checking_understanding_01.txt")
        answers = _right_answers(exercise_type, content)
        # Trocar duas posições entre si dá as duas erradas, e o excerto que já vem numerado
        # não é pergunta nenhuma.
        first, second = content["questions"][0]["number"], content["questions"][1]["number"]
        answers[str(first)], answers[str(second)] = answers[str(second)], answers[str(first)]
        result = grade_exercise(exercise_type, content, answers, reveal=False)
        assert result["correct_count"] == result["total"] - 2
        assert content["given"]["number"] not in [question["number"] for question in content["questions"]]
        wrong = next(item for item in result["results"] if item["number"] == first)
        assert wrong["retry_allowed"] is True and wrong["correct_answer"] is None and wrong["clue"]
        # Espaços a mais na posição escrita não contam como erro.
        answers[str(first)], answers[str(second)] = answers[str(second)], answers[str(first)]
        answers[str(first)] = f" {answers[str(first)]} "
        assert grade_exercise(exercise_type, content, answers)["all_correct"]

    def test_escolha_com_duas_opcoes_nao_tem_nova_tentativa(self):
        """Uma pergunta de duas opções sai sem nova tentativa e a correcção fica final."""
        exercise_type, content = _load("my_reading/B1/uk/unit_1/reading_01.txt")
        answers = _right_answers(exercise_type, content)
        answers["2"] = "A"  # verdadeiro ou falso: a certa é B
        result = grade_exercise(exercise_type, content, answers, reveal=False)
        second = result["results"][1]
        assert not second["retry_allowed"] and second["correct_answer"] == "B"
        assert result["final"] is True

    def test_glosses_e_transcricao_so_quando_nada_fica_por_tentar(self):
        """As definições e a transcrição só saem quando não fica nada por tentar."""
        exercise_type, content = _load("my_vocabulary/B1/uk/unit_1/common_adjectives_01.txt")
        assert grade_exercise(exercise_type, content, {}, reveal=False)["glosses"] is None
        assert grade_exercise(exercise_type, content, _right_answers(exercise_type, content), reveal=False)["glosses"]
        exercise_type, content = _load("my_listening/B1/uk/unit_1/listening_01/listening_01.txt")
        assert grade_exercise(exercise_type, content, {}, reveal=False)["transcript"] is None
        assert grade_exercise(exercise_type, content, {}, reveal=True)["transcript"]

    def test_parte_de_caixa_do_listening_corrige_a_palavra_e_deixa_tentar_outra_vez(self):
        """
        Uma resposta escrita da parte de caixa é comparada com o apóstrofo normalizado, e uma
        errada dá nova tentativa sem revelar a resposta nem a transcrição.
        """
        content = {
            "questions": [
                {"number": 1, "part": 0, "options": {"A": "yes", "B": "no"}, "answer": "A", "clue": "c1"},
                {"number": 2, "part": 1, "options": None, "answer": "Spanish", "clue": "c2"},
                {"number": 3, "part": 1, "options": None, "answer": "doesn't have", "clue": "c3"},
            ],
            "transcript": [{"speaker": "PEDRO", "text": "Hi."}],
        }
        right = grade_exercise("listening_multiple_choice", content, {"1": "A", "2": "Spanish", "3": "Doesn\u2019t have"})
        assert right["all_correct"] and right["transcript"]
        wrong = grade_exercise("listening_multiple_choice", content, {"1": "A", "2": "plays", "3": "doesn't have"}, reveal=False)
        box_result = wrong["results"][1]
        assert box_result["correct"] is False and box_result["retry_allowed"] is True
        assert wrong["final"] is False and wrong["transcript"] is None

    def test_ordem_das_palavras_aceita_as_ordens_alternativas(self):
        """A ordem alternativa é aceite; outra ordem qualquer não."""
        content = {"questions": [{
            "number": 1, "answer": "It's tomorrow at half past six.",
            "accepted": ["It's at half past six tomorrow."], "clue": "c",
        }]}
        assert grade_exercise("word_order", content, {"1": "It's at half past six tomorrow."})["all_correct"]
        assert not grade_exercise("word_order", content, {"1": "Tomorrow it's at half past six."})["all_correct"]

    def test_falantes_da_conversa_so_no_fim(self):
        """Os falantes só saem na correcção final e nunca chegam ao conteúdo do aluno."""
        content = {
            "questions": [{"number": 1, "answer": "2", "clue": "c"}, {"number": 3, "answer": "3", "clue": "c"}],
            "speakers": {"1": "A", "2": "A", "3": "B"},
        }
        first = grade_exercise("excerpt_order", content, {"1": "3", "3": "2"}, reveal=False)
        assert first["final"] is False and first["speakers"] is None
        assert grade_exercise("excerpt_order", content, {"1": "2", "3": "3"})["speakers"] == {"1": "A", "2": "A", "3": "B"}
        assert "speakers" in HIDDEN_CONTENT_KEYS
        assert "speakers" not in content_for_learner(content)

    def test_normalizacao(self):
        """
        A normalização de uma resposta escrita reduz espaços, troca o apóstrofo e põe em minúsculas.
        """
        assert normalize_typed_answer("  I\u2019m   Reading ") == "i'm reading"


def _install(monkeypatch, *, exercise, unlocked):
    """
    Substitui os modelos, o desbloqueio e o registo de tentativas, e devolve a lista dos
    registos feitos.
    """
    recorded = []

    class _Query:
        """
        Consulta falsa de PracticeExercise: só encontra o exercício com o identificador e a edição
        dados.
        """
        def select_related(self, *args):
            """Devolve a própria consulta."""
            return self

        def filter(self, **kwargs):
            """
            Um resultado com o exercício quando o identificador e a edição batem, e vazio caso contrário.
            """
            match = exercise is not None and kwargs.get("id") == exercise.id and kwargs.get("variant") == exercise.variant
            return SimpleNamespace(first=lambda: exercise if match else None)

    monkeypatch.setattr(bank_service, "PracticeExercise", SimpleNamespace(objects=_Query()))
    monkeypatch.setattr(bank_service, "unlocked_unit_codes", lambda **kwargs: unlocked)
    monkeypatch.setattr(bank_service, "attempt_record", lambda **kwargs: recorded.append(kwargs))
    # O juízo por área da 1.ª correcção fala com o modelo: aqui fica mudo. Os
    # testes que o verificam voltam a substituí-lo com o que querem que diga.
    monkeypatch.setattr(bank_service, "practice_area_feedback", lambda **kwargs: None)
    return recorded


def _bank_exercise(relative, exercise_id=9, skill="listening"):
    """Um exercício do banco na edição americana, com o conteúdo do ficheiro dado."""
    exercise_type, content = _load(relative)
    return SimpleNamespace(
        id=exercise_id, variant="US", skill=skill, exercise_type=exercise_type, content=content,
        unit=SimpleNamespace(code="B1_U1", level=SimpleNamespace(code="B1")),
    )


class LongAndShortFormsTests:
    """A forma longa não conta como erro onde o exercício pede a curta."""

    CONTENT = {
        "topic": "be: he / she / they",
        "instructions": "Complete the sentences with isn't or aren't.",
        "questions": [
            {"number": 1, "stem": "She [[1]] Italian.", "answer": "isn't", "clue": "she → isn't"},
            {"number": 2, "stem": "They [[2]] American.", "answer": "aren't"},
        ],
    }

    def test_forma_curta_continua_certa_sem_nota(self):
        """A forma curta conta certa e não traz a nota da outra forma."""
        results = grade_exercise("gap_word_box", self.CONTENT, {"1": "isn't", "2": "aren't"})["results"]
        assert [r["correct"] for r in results] == [True, True]
        assert [r["other_form"] for r in results] == [False, False]

    def test_forma_longa_conta_como_certa_com_nota(self):
        # "She is not Italian" é inglês correcto: conta certo, com a nota da outra forma.
        """A forma longa conta certa e traz a nota da outra forma."""
        results = grade_exercise("gap_word_box", self.CONTENT, {"1": "is not", "2": "are not"})["results"]
        assert [r["correct"] for r in results] == [True, True]
        assert [r["other_form"] for r in results] == [True, True]

    def test_uma_forma_errada_continua_errada(self):
        """Uma forma que não é equivalente continua errada."""
        results = grade_exercise("gap_word_box", self.CONTENT, {"1": "am not", "2": "aren't"})["results"]
        assert [r["correct"] for r in results] == [False, True]

    def test_equivalencias_nos_dois_sentidos(self):
        """As equivalências valem nos dois sentidos e dentro de uma frase."""
        assert "isn't" in equivalent_answer_forms("is not")
        assert "is not" in equivalent_answer_forms("isn't")
        assert "cannot" in equivalent_answer_forms("can't")
        assert "i'm" in equivalent_answer_forms("i am")
        # A equivalência vale dentro de uma frase, não só na expressão sozinha.
        assert "she isn't italian" in equivalent_answer_forms("she is not italian")


class PracticeBankAnswerCheckTests:
    """O serviço do banco: correcção, registo da tentativa e exercícios bloqueados."""
    def test_corrige_e_regista_uma_tentativa_por_exercicio(self, monkeypatch):
        """A correcção certa regista uma tentativa com a pontuação cheia e os dados da unidade."""
        exercise = _bank_exercise("my_listening/B1/us/unit_1/listening_01/listening_01.txt")
        recorded = _install(monkeypatch, exercise=exercise, unlocked=["B1_U1"])
        answers = _right_answers(exercise.exercise_type, exercise.content)
        result = bank_service.practice_bank_answer_check(user="u", exercise_id=9, answers=answers, variant="US")
        assert result["exercise_id"] == 9 and result["all_correct"]
        assert recorded == [{
            "user": "u", "item_type": "listening", "item_key": "bank:9", "correct": True,
            "unit_code": "B1_U1", "variant": "US", "source": "verified", "score": 7, "max_score": 7,
        }]

    def test_uma_errada_regista_tentativa_errada(self, monkeypatch):
        """
        Uma resposta errada regista a tentativa como errada com a pontuação parcial, e a resposta
        certa fica escondida na primeira tentativa.
        """
        exercise = _bank_exercise("my_listening/B1/us/unit_1/listening_01/listening_01.txt")
        recorded = _install(monkeypatch, exercise=exercise, unlocked=["B1_U1"])
        answers = _right_answers(exercise.exercise_type, exercise.content)
        answers["5"] = "B"
        result = bank_service.practice_bank_answer_check(user="u", exercise_id=9, answers=answers, variant="US")
        assert result["correct_count"] == result["total"] - 1
        assert recorded[0]["correct"] is False
        assert (recorded[0]["score"], recorded[0]["max_score"]) == (6, 7)
        assert result["attempt"] == "first" and result["final"] is False
        assert next(r for r in result["results"] if r["number"] == 5)["correct_answer"] is None

    def test_a_primeira_correccao_leva_o_juizo_por_area(self, monkeypatch):
        """
        O juízo por área vai na 1.ª correcção, com os resultados dessa correcção:
        é ela que diz o que o aluno sabia, e é dela que o modal vive.
        """
        exercise = _bank_exercise("my_listening/B1/us/unit_1/listening_01/listening_01.txt")
        _install(monkeypatch, exercise=exercise, unlocked=["B1_U1"])
        seen: list[dict] = []

        def _feedback(**kwargs):
            seen.append(kwargs)
            return {"strong": ["Present simple"], "to_work_on": []}

        monkeypatch.setattr(bank_service, "practice_area_feedback", _feedback)
        answers = _right_answers(exercise.exercise_type, exercise.content)

        result = bank_service.practice_bank_answer_check(user="u", exercise_id=9, answers=answers, variant="US")

        assert result["feedback"] == {"strong": ["Present simple"], "to_work_on": []}
        assert seen[0]["exercise"] is exercise
        assert seen[0]["results"] == result["results"]

    def test_nova_tentativa_nao_leva_juizo_por_area(self, monkeypatch):
        """
        Na nova tentativa as respostas já foram corrigidas: o juízo seria de um
        aluno que acertou tudo, por isso não se pede nem se manda.
        """
        exercise = _bank_exercise("my_listening/B1/us/unit_1/listening_01/listening_01.txt")
        _install(monkeypatch, exercise=exercise, unlocked=["B1_U1"])
        called: list[dict] = []
        monkeypatch.setattr(bank_service, "practice_area_feedback", lambda **kwargs: called.append(kwargs))
        answers = _right_answers(exercise.exercise_type, exercise.content)

        result = bank_service.practice_bank_answer_check(
            user="u", exercise_id=9, answers=answers, variant="US", attempt="retry",
        )

        assert "feedback" not in result
        assert called == []

    def test_nova_tentativa_mostra_tudo_e_nao_regista(self, monkeypatch):
        """A segunda tentativa mostra a resposta certa e a transcrição, e não regista nada."""
        exercise = _bank_exercise("my_listening/B1/us/unit_1/listening_01/listening_01.txt")
        recorded = _install(monkeypatch, exercise=exercise, unlocked=["B1_U1"])
        answers = _right_answers(exercise.exercise_type, exercise.content)
        answers["5"] = "B"
        result = bank_service.practice_bank_answer_check(
            user="u", exercise_id=9, answers=answers, variant="US", attempt="retry",
        )
        assert recorded == []
        assert result["final"] is True and result["transcript"]
        assert next(r for r in result["results"] if r["number"] == 5)["correct_answer"] == "C"

    def test_exercicio_bloqueado_inexistente_ou_de_outra_variante_da_404(self, monkeypatch):
        """Um exercício bloqueado, inexistente ou de outra edição dá 404 e não regista nada."""
        exercise = _bank_exercise("my_listening/B1/us/unit_1/listening_01/listening_01.txt")
        for unlocked, exercise_id, variant in ((["B2_U1"], 9, "US"), (["B1_U1"], 10, "US"), (["B1_U1"], 9, "UK")):
            recorded = _install(monkeypatch, exercise=exercise, unlocked=unlocked)
            with pytest.raises(ApplicationError) as error:
                bank_service.practice_bank_answer_check(user="u", exercise_id=exercise_id, answers={}, variant=variant)
            assert error.value.extra["status"] == 404
            assert recorded == []

    def test_writing_sem_correcao_automatica(self, monkeypatch):
        """Um exercício de escrita dá o código `practice_type_not_gradable` e não regista nada."""
        exercise = _bank_exercise("my_writing/B1/uk/unit_1/writing_01.txt", skill="writing")
        recorded = _install(monkeypatch, exercise=exercise, unlocked=["B1_U1"])
        with pytest.raises(ApplicationError) as error:
            bank_service.practice_bank_answer_check(user="u", exercise_id=9, answers={}, variant="US")
        assert error.value.code == "practice_type_not_gradable"
        assert recorded == []


# ─── MATERIAL DE ESTUDO ───────────────────────────────────────────────────────
# As fichas de conteúdo de uma skill (selectors/practice/reference_sheets.py). A teoria é a
# excepção à regra de não trazer nada das lições para o Practice: o exercício não se repete, a
# matéria por trás é a mesma. Testa-se a porta, ou seja que uma unidade por desbloquear não
# passa, e o filtro por unidade, que impede a ficha de uma unidade de aparecer noutra.

def _sheet_row(code, title, level, order=1):
    """Uma ficha de referência de uma unidade, com o código, o título e o nível dados."""
    return SimpleNamespace(
        unit=SimpleNamespace(code=code, title=title, order=order, level=SimpleNamespace(code=level)),
        content={"title": f"{title} sheet", "sections": [{"id": "s1", "title": "S1", "blocks": []}]},
    )


def _install_sheets(monkeypatch, *, rows, unlocked):
    """Substitui o modelo das fichas e o desbloqueio, e devolve o módulo dos selectores."""
    from api.selectors.practice import reference_sheets as module

    class _Query:
        """
        Consulta falsa de ReferenceSheet: devolve as fichas cujas unidades estão nos códigos pedidos.
        """
        def select_related(self, *args):
            """Devolve a própria consulta."""
            return self

        def filter(self, **kwargs):
            """As fichas das unidades pedidas."""
            codes = set(kwargs.get("unit__code__in") or [])
            kept = [row for row in rows if row.unit.code in codes]
            return SimpleNamespace(order_by=lambda *args: kept)

    monkeypatch.setattr(module, "ReferenceSheet", SimpleNamespace(objects=_Query()))
    monkeypatch.setattr(module, "unlocked_unit_codes", lambda **kwargs: unlocked)
    return module


class ReferenceSheetsTests:
    """As fichas de conteúdo: o desbloqueio por unidade e o filtro por unidade."""
    ROWS = [_sheet_row("A1_U1", "Hello!", "A1"), _sheet_row("A2_U1", "People", "A2")]

    def test_only_unlocked_units(self, monkeypatch):
        """Só vêm as fichas das unidades desbloqueadas, com o nível e o título da unidade."""
        module = _install_sheets(monkeypatch, rows=self.ROWS, unlocked=["A1_U1"])
        sheets = module.reference_sheets_for(user=None, skill="grammar", variant="UK")
        assert [sheet["unit_id"] for sheet in sheets] == ["A1_U1"]
        assert sheets[0]["level"] == "A1" and sheets[0]["unit_title"] == "Hello!"
        # O número da unidade vai junto: é com ele que o browser escreve
        # "Unidade 1 — Hello!", como no roadmap.
        assert sheets[0]["unit_order"] == 1

    def test_nothing_unlocked_gives_nothing(self, monkeypatch):
        """Sem unidades desbloqueadas não vem ficha nenhuma."""
        module = _install_sheets(monkeypatch, rows=self.ROWS, unlocked=[])
        assert module.reference_sheets_for(user=None, skill="grammar", variant="UK") == []

    def test_unit_id_narrows_to_that_unit(self, monkeypatch):
        # O botão dentro de um exercício abre a ficha da unidade desse exercício: com duas
        # desbloqueadas, só vem a pedida.
        """Pedir uma unidade devolve só a ficha dessa unidade."""
        module = _install_sheets(monkeypatch, rows=self.ROWS, unlocked=["A1_U1", "A2_U1"])
        both = module.reference_sheets_for(user=None, skill="grammar", variant="UK")
        assert [sheet["unit_id"] for sheet in both] == ["A1_U1", "A2_U1"]
        one = module.reference_sheets_for(user=None, skill="grammar", variant="UK", unit_id="A2_U1")
        assert [sheet["unit_id"] for sheet in one] == ["A2_U1"]

    def test_unit_id_of_a_locked_unit_gives_nothing(self, monkeypatch):
        # O filtro nunca abre uma porta: pedir uma unidade por desbloquear não a devolve.
        """Pedir uma unidade por desbloquear não devolve nada."""
        module = _install_sheets(monkeypatch, rows=self.ROWS, unlocked=["A1_U1"])
        assert module.reference_sheets_for(user=None, skill="grammar", variant="UK", unit_id="A2_U1") == []


class KeyWordTransformationWordLimitTests:
    """
    O limite de palavras na key word transformation do banco do Practice
    (api/core/word_limit.py, partilhado com o exame e o Progress Check).

    Uma transformação certa que passe o limite conta como errada, e o resultado
    diz qual é o intervalo. A contagem é a do Cambridge: uma contraída conta
    por duas palavras.
    """

    CONTENT = {
        "topic": "Key word transformations",
        "instructions": "Complete the second sentence using the word given.",
        "word_limits": [3, 8],
        "questions": [{
            "number": 1,
            "sentence": "He had to accept the offer.",
            "keyword": "choice",
            "template": "He ........... the offer.",
            "answer": "had no choice other than to accept",
            "accepted": ["was left with no choice other than to accept"],
            "clue": "Think of a phrase with \"choice\".",
        }],
    }

    def _grade(self, given: str, content: dict | None = None) -> dict:
        """O resultado da primeira pergunta ao corrigir a resposta dada."""
        return grade_exercise("key_word_transformation", content or self.CONTENT,
                              {"1": given})["results"][0]

    def test_a_resposta_dentro_do_intervalo_continua_certa(self):
        """Uma resposta dentro do intervalo conta certa e não traz o limite."""
        result = self._grade("had no choice other than to accept")  # 7 palavras
        assert result["correct"] and result["word_limit"] is None

    def test_a_transformacao_certa_fora_do_intervalo_vale_zero_e_diz_o_intervalo(self):
        # Nove palavras: as duas partes são legítimas, a soma não cabe no intervalo.
        """Uma transformação certa que passa o limite conta errada e o resultado diz o intervalo."""
        result = self._grade("was left with no choice other than to accept")
        assert not result["correct"]
        assert result["word_limit"] == [3, 8]

    def test_a_resposta_errada_fora_do_intervalo_nao_e_confundida_com_o_limite(self):
        # Quem erra a transformação vê a pista, não uma explicação sobre palavras a mais: o
        # campo só vem quando a transformação estava certa.
        """Uma transformação errada e longa conta errada sem trazer o limite."""
        result = self._grade("was absolutely obliged by the circumstances to say yes at once")
        assert not result["correct"] and result["word_limit"] is None

    def test_as_contraidas_contam_por_duas_como_no_cambridge(self):
        """Uma contraída conta por duas palavras, o que pode pôr a resposta fora do intervalo."""
        content = {**self.CONTENT, "word_limits": [3, 4], "questions": [{
            "number": 1, "sentence": "x", "keyword": "not", "template": "He ........... .",
            "answer": "isn't going to come", "accepted": [], "clue": "c",
        }]}
        # "isn't going to come" são quatro palavras por espaços e cinco pela contagem do
        # Cambridge.
        assert not self._grade("isn't going to come", content)["correct"]

    def test_sem_limite_no_exercicio_nada_muda(self):
        """Sem limite no exercício, a resposta longa conta certa."""
        content = {key: value for key, value in self.CONTENT.items() if key != "word_limits"}
        result = self._grade("was left with no choice other than to accept", content)
        assert result["correct"] and result["word_limit"] is None

    def test_os_outros_tipos_nao_contam_palavras(self):
        # O campo `word_limits` num conteúdo de outro tipo não muda a correcção desse tipo.
        """Um limite num conteúdo de outro tipo não muda a correcção desse tipo."""
        content = {"topic": "t", "instructions": "i", "word_limits": [3, 4], "questions": [{
            "number": 1, "answer": "a very long answer indeed with many words", "accepted": [],
            "clue": "c", "sentence": "s", "base": "LONG",
        }]}
        result = grade_exercise("word_formation", content,
                                {"1": "a very long answer indeed with many words"})["results"][0]
        assert result["correct"] and result["word_limit"] is None

    def test_todas_as_chaves_das_fixtures_cabem_no_intervalo(self):
        # Todas as formas aceites das fixtures cabem no intervalo pela contagem do Cambridge,
        # que é mais apertada do que a contagem por espaços.
        """Todas as formas aceites das fixtures cabem no intervalo pela contagem do Cambridge."""
        from api.core.word_limit import breaks_limits
        seen = 0
        for variant in ("uk", "us"):
            _type, content = _load(f"my_grammar/C2/{variant}/unit_1/key_word_transformations_01.txt")
            limits = content["word_limits"]
            for question in content["questions"]:
                for form in [question["answer"], *question.get("accepted", [])]:
                    seen += 1
                    assert not breaks_limits(limits, form), (variant, form)
        assert seen >= 20


class WritingFeedbackAttemptTests:
    """
    Uma avaria do modelo no feedback de escrita não fica registada como
    resposta errada.

    O `writing_feedback` devolve `criteria: []` e `model_failed` quando a
    chamada ao modelo falha. Com a lista vazia não há veredicto nenhum, e a
    tentativa que se registasse ficava `correct=False` — era dela que as
    sugestões do Practice se alimentavam, pelos motivos da nota baixa e da
    competência fraca, e o aluno levava treino por causa de uma falha do
    servidor.
    """

    EXERCISE = "my_writing/B1/us/unit_1/an_email_to_a_friend_01.txt"

    def _exercise(self):
        """Um exercício de escrita guiada do banco."""
        return SimpleNamespace(
            id=9, variant="US", skill="writing", exercise_type="guided_writing",
            content={"task": "Write an email.", "notes": [], "word_count": "About 100 words"},
            unit=SimpleNamespace(code="B1_U1", level=SimpleNamespace(code="B1")),
        )

    def _run(self, monkeypatch, feedback):
        """Corre o feedback do banco com a resposta dada pelo motor de escrita."""
        recorded = _install(monkeypatch, exercise=self._exercise(), unlocked={"B1_U1"})
        monkeypatch.setattr(bank_service, "writing_feedback", lambda **kwargs: feedback)
        resultado = bank_service.practice_writing_feedback(
            user=SimpleNamespace(id=1), exercise_id=9, answer="Hello.",
            variant="US", stage="first", ui_language="en-GB",
        )
        return recorded, resultado

    def test_a_avaria_do_modelo_nao_regista_tentativa(self, monkeypatch):
        """Sem critérios não há registo: uma avaria não é um juízo."""
        recorded, resultado = self._run(
            monkeypatch,
            {"criteria": [], "improvements": [], "strength": None,
             "possible_answer": None, "model_failed": True},
        )
        assert recorded == []
        # O aviso continua a chegar ao ecrã, que é por onde o aluno sabe.
        assert resultado["model_failed"] is True

    def test_com_criterios_a_tentativa_e_registada_com_o_veredicto(self, monkeypatch):
        """Com critérios, o registo é o de sempre e o veredicto é o deles."""
        recorded, _ = self._run(
            monkeypatch,
            {"criteria": [{"met": True}, {"met": False}], "improvements": [],
             "strength": None, "possible_answer": None, "model_failed": False},
        )
        assert len(recorded) == 1
        assert recorded[0]["correct"] is False
        assert recorded[0]["source"] == "llm_judge"

    def test_todos_os_criterios_cumpridos_registam_certo(self, monkeypatch):
        """E o caminho certo continua a registar certo."""
        recorded, _ = self._run(
            monkeypatch,
            {"criteria": [{"met": True}, {"met": True}], "improvements": [],
             "strength": None, "possible_answer": None, "model_failed": False},
        )
        assert len(recorded) == 1 and recorded[0]["correct"] is True
