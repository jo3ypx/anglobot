"""
tests/services/test_exam_scoring_helpers.py

As funções puras da correcção do exame, sem base de dados:

  - a expansão das variantes de uma resposta escrita
    (management/commands/load_exam_exercises.py);
  - a leitura do JSON devolvido pelos avaliadores de Writing e de Speaking
    e a soma dos critérios (services/ai/engines/);
  - o recurso do Long Turn quando não há fotos que cheguem
    (services/ai/engines/speaking_generation.py);
  - a conversão de uma resposta do cliente em texto seguro e a remoção das
    respostas certas do conteúdo enviado ao browser (services/exam/exam.py).
"""
import json

import pytest

# ─── EXPANSÃO DAS VARIANTES DE UMA RESPOSTA ───────────────────────────────────
# Usada nas respostas escritas do Sentence Completion e do Open Cloze.

from api.management.commands.load_exam_exercises import _expand_answer_variants


class ExpandAnswerVariantsTests:
    """A expansão de uma resposta escrita nas formas que são aceites."""
    def test_parenteses_geram_variante_com_e_sem(self):
        """Uma parte entre parênteses é opcional: gera a variante com ela e a variante sem ela."""
        variants = _expand_answer_variants("(world) population")
        assert "world population" in variants
        assert "population" in variants

    def test_barra_gera_uma_variante_por_alternativa(self):
        """
        Uma barra separa alternativas: cada uma dá a sua variante, e a forma com a barra não é aceite.
        """
        variants = _expand_answer_variants("building/construction material")
        assert "building material" in variants
        assert "construction material" in variants
        # A string original, com a barra por dentro, não é uma variante.
        assert "building/construction material" not in variants

    def test_palavra_unica_sem_parenteses_nem_barra(self):
        """Uma resposta sem parênteses nem barra dá uma só variante, igual a si própria."""
        variants = _expand_answer_variants("hormones")
        assert variants == ["hormones"]

    def test_combina_parenteses_e_barra_no_mesmo_texto(self):
        """Parênteses e barra no mesmo texto combinam-se: saem as quatro variantes possíveis."""
        variants = _expand_answer_variants("(the) building/construction material")
        assert "the building material" in variants
        assert "the construction material" in variants
        assert "building material" in variants
        assert "construction material" in variants

    def test_variantes_sao_minusculas_e_sem_espacos_a_mais(self):
        """As variantes saem em minúsculas e sem espaços seguidos."""
        variants = _expand_answer_variants("  (World)   Population  ")
        assert all(v == v.lower() for v in variants)
        assert all("  " not in v for v in variants)


# ─── LEITURA DO JSON DOS AVALIADORES ──────────────────────────────────────────
# Os avaliadores de Writing e de Speaking devolvem JSON gerado pelo modelo.

from api.services.ai.engines.ollama_client import extract_json as writing_extract_json
from api.services.ai.engines.writing_scoring import total_score as writing_total_score


# ─── O MOTOR EM BAIXO NÃO DÁ NOTA ─────────────────────────────────────────────
# Nem zeros, que fechavam a prova com uma nota que o aluno não teve, nem nota
# neutra. Quem apanha a excepção é o serviço da avaliação, que marca a
# tentativa como falha técnica (tests/services/
# test_assessment_technical_failure.py).

from api.core.exceptions import ScoringUnavailable
from api.services.ai.engines import speaking_scoring, writing_scoring


class MotorEmBaixoTests:
    """O que os dois avaliadores fazem quando a chamada ao modelo falha."""

    def _ollama_rebenta(self, monkeypatch, modulo):
        """Põe a chamada ao modelo deste módulo a rebentar."""
        def rebenta(**kwargs):
            raise RuntimeError("ollama em baixo")

        monkeypatch.setattr(modulo, "ollama_chat", rebenta)

    def test_writing_sem_modelo_nao_da_zeros(self, monkeypatch):
        """
        O avaliador de Writing levanta em vez de devolver 0 em todos os
        critérios.

        Os oito avaliadores de Writing passam todos pelo `_run_evaluation`, por
        isso basta prendê-lo aqui.
        """
        self._ollama_rebenta(monkeypatch, writing_scoring)

        with pytest.raises(ScoringUnavailable):
            writing_scoring.evaluate_writing_essay(
                level="B2", candidate_answer="texto do aluno",
                input_texts=[], word_count="140-190",
            )

    def test_speaking_sem_modelo_nao_da_zeros(self, monkeypatch):
        """O mesmo no avaliador holístico de Speaking."""
        self._ollama_rebenta(monkeypatch, speaking_scoring)

        with pytest.raises(ScoringUnavailable):
            speaking_scoring.evaluate_speaking_holistic(
                level="B2", full_transcript="Part 1: what the learner said",
            )

    def test_speaking_sem_transcricao_da_zero_e_nao_e_avaria(self, monkeypatch):
        """
        Sem transcrição, a nota é 0 e o modelo não é chamado.

        É a fronteira: o aluno não ter falado é uma nota, a avaria não é.
        """
        self._ollama_rebenta(monkeypatch, speaking_scoring)

        avaliacao = speaking_scoring.evaluate_speaking_holistic(
            level="B2", full_transcript="   ",
        )

        assert all(c["score"] == 0 for c in avaliacao.values())


class WritingScoringHelpersTests:
    """A leitura e a soma da avaliação de Writing."""
    def test_extrai_json_com_markdown_fences(self):
        """O JSON é lido mesmo quando o modelo o envolve em marcas de bloco de código."""
        raw = '```json\n{"content": {"score": 4, "justification": "ok"}}\n```'
        parsed = writing_extract_json(raw)
        assert parsed["content"]["score"] == 4

    def test_extrai_json_sem_fences(self):
        """O JSON sozinho também é lido."""
        raw = '{"content": {"score": 5, "justification": "great"}}'
        parsed = writing_extract_json(raw)
        assert parsed["content"]["score"] == 5

    def test_json_invalido_lanca_excepcao(self):
        """
        Texto que não é JSON levanta json.JSONDecodeError, que é o que quem
        chama apanha para cair na avaliação de recurso.
        """
        with pytest.raises(json.JSONDecodeError):
            writing_extract_json("I think this essay is quite good, 4/5.")

    def test_json_que_nao_e_objecto_lanca_excepcao(self):
        """
        Uma lista (ou um número, ou null) é JSON válido mas não tem as chaves
        que quem chama vai pedir: levanta ValueError e cai no mesmo caminho de
        recurso do JSON partido, em vez de rebentar com AttributeError fora do
        `try` de quem o chamou.
        """
        for raw in ['["content"]', "42", '"content"', "null"]:
            with pytest.raises(ValueError):
                writing_extract_json(raw)

    def test_total_score_soma_os_4_criterios(self):
        """O total de Writing é a soma dos quatro critérios."""
        evaluation = {
            "content": {"score": 4, "justification": ""},
            "communicative_achievement": {"score": 5, "justification": ""},
            "organisation": {"score": 3, "justification": ""},
            "language": {"score": 4, "justification": ""},
        }
        assert writing_total_score(evaluation) == 16


from api.services.ai.engines.speaking_scoring import build_full_transcript
from api.services.ai.engines.speaking_scoring import total_score as speaking_total_score


class SpeakingScoringHelpersTests:
    """A montagem do transcrito e a soma da avaliação de Speaking."""
    def test_build_full_transcript_agrupa_por_parte(self):
        """
        O transcrito agrupa as respostas pelas partes que o número da pergunta indica e mantém o texto de cada uma.
        """
        answers = {
            "1-1": "I'm from Lisbon.",
            "2-1": "In photo A, tourists visit a historic site.",
            "3-card-a-1": "Athletes need support from coaches.",
        }
        transcript = build_full_transcript(answers)
        assert "PART 1" in transcript
        assert "PART 2" in transcript
        assert "PART 3" in transcript
        assert "I'm from Lisbon." in transcript

    def test_build_full_transcript_ignora_respostas_vazias(self):
        """Respostas vazias ou só com espaços não entram no transcrito."""
        answers = {"1-1": "", "1-2": "   ", "1-3": "Real answer"}
        transcript = build_full_transcript(answers)
        assert transcript.count("Real answer") == 1
        # Na parte 1 fica só a linha com conteúdo.
        assert transcript.strip().endswith("Real answer")

    def test_total_score_soma_os_5_criterios_de_texto(self):
        """O total de Speaking é a soma dos cinco critérios de texto."""
        evaluation = {
            "grammatical_resource": {"score": 4},
            "lexical_resource": {"score": 4},
            "discourse_management": {"score": 3},
            "interactive_communication": {"score": 4},
            "global_achievement": {"score": 4},
        }
        assert speaking_total_score(evaluation) == 19


from api.services.ai.engines.speaking_generation import generate_long_turn_prompt


class LongTurnValidationTests:
    """A geração do enunciado do Long Turn quando não há fotos que cheguem."""

    def test_fallback_quando_ha_menos_de_2_fotos_disponiveis(self):
        """
        Com menos de duas fotos disponíveis, o enunciado sai com as fotos que existem e com as duas perguntas
        do enunciado de recurso.
        """
        result = generate_long_turn_prompt(topic="Effects of tourism", photo_letters=["A"])
        assert len(result["selected_photos"]) <= 1
        assert len(result["questions"]) == 2  # o enunciado de recurso traz sempre duas perguntas


# ─── RESPOSTAS DO CLIENTE EM TEXTO SEGURO ─────────────────────────────────────
# O dicionário de respostas vem do browser como JSON. Uma chave presente com um
# valor que não é texto (None, um número, uma lista) passaria pelo valor por
# omissão de dict.get e rebentaria no .lower() seguinte: a correcção do exame
# passa cada resposta por esta função antes de a tratar como texto.

from api.services.exam.exam import _safe_answer_str, _strip_exercise_answers


class SafeAnswerStrTests:
    """A conversão de uma resposta do cliente em texto seguro."""
    def test_string_normal_passa_inalterada(self):
        """Um texto normal passa tal como veio."""
        assert _safe_answer_str("hello world") == "hello world"

    def test_string_vazia_passa_inalterada(self):
        """Um texto vazio continua vazio."""
        assert _safe_answer_str("") == ""

    def test_none_vira_string_vazia(self):
        """Uma resposta None passa a string vazia."""
        assert _safe_answer_str(None) == ""

    def test_tipos_inesperados_viram_string_vazia(self):
        """Um número, uma lista ou um objecto passam a string vazia."""
        assert _safe_answer_str(123) == ""
        assert _safe_answer_str([]) == ""
        assert _safe_answer_str({}) == ""

    def test_resultado_e_sempre_seguro_para_encadear_lower_strip(self):
        """
        O valor devolvido é sempre texto, por isso encadear .lower().strip()
        nunca levanta excepção — é o que a correcção faz no Sentence
        Completion, no Open Cloze, no Word Formation e na Key Word
        Transformation.
        """
        for raw in [None, "", "Hello", 123, [], {}]:
            result = _safe_answer_str(raw).lower().strip()
            assert isinstance(result, str)


# ─── REMOÇÃO DAS RESPOSTAS CERTAS DO CONTEÚDO ENVIADO AO BROWSER ──────────────
# O início do exame envia o conteúdo dos exercícios ao browser sem as respostas.

# Um caso por tipo de exercício com respostas a remover. A forma de cada
# conteúdo é a que models/exam/level_exam.py documenta e a que a correcção em
# services/exam/exam.py lê. Cada entrada é (tipo, conteúdo, caminho até ao item
# onde a resposta está).
_ANSWER_BEARING_CASES = [
    ("multiple_choice_extracts", {
        "extracts": [{"questions": [{"number": 1, "stem": "What?", "answer": "A"}]}],
    }, ["extracts", 0, "questions", 0]),
    ("picture_multiple_choice", {
        "items": [{"number": 1, "answer": "B", "options": [{"letter": "A"}]}],
    }, ["items", 0]),
    ("multiple_choice_short_extracts", {
        "items": [{"number": 1, "answer": "C"}],
    }, ["items", 0]),
    ("simple_matching", {
        "items": [{"number": 1, "answer": "D"}], "options": [{"letter": "A"}],
    }, ["items", 0]),
    ("sentence_completion", {
        "sentences": [{"number": 1, "answer": "word", "accepted": ["word", "words"]}],
    }, ["sentences", 0]),
    ("multiple_choice_long", {
        "questions": [{"number": 1, "answer": "A"}],
    }, ["questions", 0]),
    ("reading_short_texts", {
        "items": [{"number": 1, "answer": "A"}],
    }, ["items", 0]),
    ("reading_multiple_matching", {
        "questions": [{"number": 1, "answer": "A"}],
    }, ["questions", 0]),
    ("multiple_choice_cloze", {
        "questions": [{"number": 1, "answer": "B"}],
    }, ["questions", 0]),
    ("open_cloze", {
        "gaps": [{"number": 1, "answer": "the", "accepted": ["the", "a"]}],
    }, ["gaps", 0]),
    ("word_formation", {
        "gaps": [{"number": 1, "base_word": "HAPPY", "answer": "happiness"}],
    }, ["gaps", 0]),
    ("multiple_choice_reading", {
        "questions": [{"number": 1, "answer": "A"}],
    }, ["questions", 0]),
    ("multiple_matching_simple", {
        "people": {"A": "James"}, "questions": [{"number": 1, "stem": "Who?", "answer": "A"}],
    }, ["questions", 0]),
    ("multiple_select", {
        "options": {"A": "Bed"}, "questions": [{"number": 1, "stem": "What?", "answer": ["A", "C"]}],
    }, ["questions", 0]),
    ("grammar_multiple_choice", {
        "questions": [{"number": 1, "stem": "I [[1]] here.", "options": {"A": "am"}, "answer": "A"}],
    }, ["questions", 0]),
    ("listening_gap_fill", {
        "items": [{"number": 1, "sentence": "On [[1]].", "answer": "Sunday", "accepted": ["Sunday"]}],
    }, ["items", 0]),
]


def _get_nested(d, path):
    """O valor no fim de um caminho de chaves e índices dentro de um conteúdo."""
    for p in path:
        d = d[p]
    return d


class StripExerciseAnswersTests:
    """A remoção das respostas certas do conteúdo enviado ao browser."""

    @pytest.mark.parametrize("exercise_type,content,item_path", _ANSWER_BEARING_CASES)
    def test_remove_chave_answer_e_accepted(self, exercise_type, content, item_path):
        """
        Em cada tipo com respostas, o item fica sem a chave da resposta e sem a lista de respostas aceites.
        """
        result = _strip_exercise_answers(content, exercise_type)
        item = _get_nested(result, item_path)
        assert "answer" not in item
        assert "accepted" not in item

    def test_note_completion_remove_so_dos_segmentos_gap(self):
        """
        Nas notas a completar, só os segmentos de lacuna perdem a resposta; o texto fixo e o número da lacuna ficam.
        """
        content = {
            "notes": [{"label": "L", "segments": [
                {"type": "given", "text": "fixed text"},
                {"type": "gap", "number": 1, "answer": "x", "accepted": ["x", "y"]},
            ]}],
        }
        result = _strip_exercise_answers(content, "note_completion")
        given, gap = result["notes"][0]["segments"]
        assert given["text"] == "fixed text"  # o segmento de texto fixo não é tocado
        assert "answer" not in gap
        assert "accepted" not in gap
        assert gap["number"] == 1  # o resto do segmento de lacuna fica

    def test_multiple_matching_remove_answer_dos_speakers(self):
        """
        Na associação múltipla, cada falante perde a resposta e mantém o resto, incluindo o ficheiro de áudio.
        """
        content = {"tasks": [{"speakers": {
            "1": {"question_number": 1, "answer": "C", "audio_file": "a.mp3"},
        }}]}
        result = _strip_exercise_answers(content, "multiple_matching")
        spk = result["tasks"][0]["speakers"]["1"]
        assert "answer" not in spk
        assert spk["audio_file"] == "a.mp3"  # o resto do falante fica

    def test_key_word_transformation_remove_as_3_variantes_de_accepted(self):
        """
        Na Key Word Transformation saem as três listas de respostas aceites e fica a palavra de uso obrigatório.
        """
        content = {"questions": [{
            "number": 1, "keyword": "MUST",
            "accepted": ["x"], "part_1_accepted": ["y"], "part_2_accepted": ["z"],
        }]}
        result = _strip_exercise_answers(content, "key_word_transformation")
        q = result["questions"][0]
        assert "accepted" not in q
        assert "part_1_accepted" not in q
        assert "part_2_accepted" not in q
        assert q["keyword"] == "MUST"  # a palavra de uso obrigatório fica, que o aluno precisa dela

    @pytest.mark.parametrize("exercise_type,content", [
        ("essay", {"word_count": "200-260", "input_texts": [{"title": "T", "text": "..."}]}),
        ("writing_task_choice", {"options": [{"key": "a", "rubric": "..."}]}),
        ("guided_email", {"context": "...", "task": "..."}),
        ("picture_story", {"image": "x.jpg", "word_count": "35-45"}),
        ("interview", {}),
        ("collaborative_task", {}),
        ("long_turn", {}),
        ("picture_discussion", {"image": "x.jpg", "prompt": "p", "opinions": ["a"]}),
    ])
    def test_tipos_sem_resposta_ficam_inalterados(self, exercise_type, content):
        """
        Os tipos de Writing e de Speaking são avaliados pelo modelo e não têm
        resposta certa no conteúdo: saem tal como entraram.
        """
        result = _strip_exercise_answers(content, exercise_type)
        assert result == content

    def test_nunca_muta_o_dict_original(self):
        """A função devolve uma cópia e não altera o conteúdo que recebeu."""
        original = {"items": [{"number": 1, "answer": "A"}]}
        original_copy = {"items": [{"number": 1, "answer": "A"}]}
        _strip_exercise_answers(original, "picture_multiple_choice")
        assert original == original_copy  # devolve uma cópia e deixa o argumento intacto

    def test_content_none_ou_vazio_nao_rebenta(self):
        """Um conteúdo ausente ou vazio devolve um objecto vazio sem levantar excepção."""
        assert _strip_exercise_answers(None, "picture_multiple_choice") == {}
        assert _strip_exercise_answers({}, "open_cloze") == {}

    def test_exercise_type_desconhecido_tambem_perde_as_respostas(self):
        """
        As chaves de resposta são removidas mesmo num tipo sem tratamento
        próprio, para que um tipo novo não envie as respostas ao browser. O
        resto do conteúdo fica.
        """
        content = {"whatever": "stays", "answer": "A", "items": [{"number": 1, "accepted": ["x"]}]}
        result = _strip_exercise_answers(content, "tipo_novo_sem_tratamento")
        assert result == {"whatever": "stays", "items": [{"number": 1}]}


# ─── O QUE NÃO CABE NESTE FICHEIRO ────────────────────────────────────────────
# Precisam de base de dados e estão noutros ficheiros de teste:
#   - services/user/user_progress.py e study_time.py, em
#     test_user_progress_kpis.py;
#   - selectors/analytics.py, em tests/selectors/test_analytics.py;
#   - services/placement/placement_session.py, em
#     test_placement_privacy_and_cleanup.py.
# A correcção dos exercícios em services/exam/exam.py:_score_exercises precisa
# de ExamExercise na base de dados e não tem teste próprio.
