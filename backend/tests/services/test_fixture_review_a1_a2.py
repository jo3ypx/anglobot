"""
tests/services/test_fixture_review_a1_a2.py

Verificação do conteúdo do Practice, do Progress Check e do exame do A1 e do
A2: caixas de palavras, respostas, pistas, vocabulário de cada edição, áudio do
Progress Check britânico e pontuação das respostas.

Corre sem base de dados: lê os ficheiros de texto do disco, o Practice pelo
leitor do banco.
"""
import re
from collections import Counter
from pathlib import Path

from api.management.commands.load_practice_exercises import PARSERS, read_exercise_file

# As raízes das fixtures lidas: o Practice, o Progress Check e o exame de nível.
FIXTURES = Path(__file__).resolve().parents[2] / "api" / "fixtures" / "dashboard"
PRACTICE = FIXTURES / "practice"
PC = FIXTURES / "roadmap" / "progress_check"
EXAM = FIXTURES / "roadmap" / "level_exam"


def _text(path: Path) -> str:
    """O texto do ficheiro, com os fins de linha normalizados."""
    return path.read_text(encoding="utf-8").replace("\r\n", "\n")


def _field(text: str, name: str) -> str:
    """O valor do campo com o nome dado, da linha `NOME: valor`."""
    return re.search(rf"^{name}:\s*(.+)$", text, re.M).group(1).strip()


def _answers(text: str, name: str = "ANSWERS") -> dict:
    """O mapa número → resposta de um campo de respostas separadas por barra vertical."""
    return {k.strip(): v.strip() for k, v in (pair.split("=", 1) for pair in _field(text, name).split("|"))}


def _practice(rel: str):
    """O conteúdo de um exercício do Practice, lido pelo parser do loader."""
    return read_exercise_file(PRACTICE / rel, set(PARSERS))[1]


class PracticeReviewTests:
    """O conteúdo do Practice do A1 e do A2: caixas, maiúsculas, pontuação, edição e pistas."""
    def test_word_boxes_are_not_solved_by_elimination_or_copied_in_order(self):
        # Sem palavras a mais, a caixa resolve-se por eliminação; pela ordem das respostas,
        # resolve-se a copiar de cima para baixo.
        """
        Cada caixa de palavras tem pelo menos duas palavras a mais e a sua ordem não é a das
        respostas.
        """
        for rel in ("my_grammar/A1/{v}/unit_1/be_he_she_they_01.txt", "my_speaking/A1/{v}/unit_1/meeting_and_greeting_02.txt",
                    "my_vocabulary/A1/{v}/unit_1/nationalities_01.txt", "my_vocabulary/A2/{v}/unit_1/countries_01.txt",
                    "my_vocabulary/A2/{v}/unit_1/nationalities_01.txt"):
            for variant in ("uk", "us"):
                content = _practice(rel.format(v=variant))
                answers = [q["answer"] for q in content["questions"]]
                example = (content.get("example") or {}).get("answer")
                spare = len(content["box"]) - len(answers) - (1 if example in content["box"] else 0)
                assert spare >= 2, (rel, variant)
                assert [w for w in content["box"] if w in answers] != answers, (rel, variant)

    def test_a_sentence_never_starts_with_a_small_letter_from_the_box(self):
        """As respostas que abrem frase vêm com maiúscula na caixa."""
        for variant in ("uk", "us"):
            answers = _answers(_text(PRACTICE / f"my_speaking/A1/{variant}/unit_1/meeting_and_greeting_02.txt"))
            assert [answers[n] for n in ("1", "3", "6", "8")] == ["My", "Nice", "Hello", "And"], variant
            answers = _answers(_text(PRACTICE / f"my_grammar/A1/{variant}/unit_1/be_he_she_they_01.txt"))
            assert answers["2"] == "Are" and answers["4"] == "Is she", variant

    def test_no_double_full_stop_and_the_evening_starts_at_five(self):
        """O speaking do A1 não tem dois pontos seguidos e não trata as 18h por *6 o'clock*."""
        for variant in ("uk", "us"):
            for name in ("meeting_and_greeting_01.txt", "meeting_and_greeting_spoken.txt"):
                text = _text(PRACTICE / f"my_speaking/A1/{variant}/unit_1/{name}")
                assert "p.m.." not in text, (variant, name)
            assert "6 o'clock" not in _text(PRACTICE / f"my_speaking/A1/{variant}/unit_1/meeting_and_greeting_01.txt")

    def test_each_edition_uses_its_own_words(self):
        """O Practice britânico não usa *the U.K.*, *Hometown:* nem *Canadian*."""
        assert "the U.K." not in _practice("my_vocabulary/A1/uk/unit_1/nationalities_01.txt")["example"]["stem"]
        assert "Hometown:" not in _text(PRACTICE / "my_writing/A2/uk/unit_1/writing_02.txt")
        assert "Canadian" not in _text(PRACTICE / "my_writing/A1/uk/unit_1/writing_skills_02.txt")

    def test_clues_do_not_give_later_answers(self):
        """Nenhuma pista contém a resposta de outra pergunta."""
        assert "the USA" not in _practice("my_vocabulary/A1/uk/unit_1/countries_01.txt")["questions"][3]["clue"]
        assert "Thailand" not in _practice("my_vocabulary/A2/uk/unit_1/countries_01.txt")["questions"][8]["clue"]
        for variant in ("uk", "us"):
            text = _text(PRACTICE / f"my_listening/A2/{variant}/unit_1/listening_01/listening_01.txt")
            assert "doesn't have a car, so" not in text, variant
            assert "6: Pedro [[6]]" in text, variant

    def test_names_take_isnt_and_arent_as_in_the_lesson(self):
        # O A2 da lição só aceita as formas alternativas nos itens 4 e 6; depois de um nome a
        # resposta é *isn't*.
        """
        No `be_positive_negative_02` do A2 só os itens 4 e 6 aceitam forma alternativa, e a resposta
        do exemplo é *isn't*.
        """
        for variant in ("uk", "us"):
            text = _text(PRACTICE / f"my_grammar/A2/{variant}/unit_1/be_positive_negative_02.txt")
            assert set(_answers(text, "ACCEPTED")) == {"4", "6"}, variant
            assert _answers(text)["0"] == "isn't", variant


class ProgressCheckReviewTests:
    """O conteúdo do Progress Check do A1 e do A2: respostas, áudio e vocabulário de cada edição."""
    def test_the_manuel_key_is_he_is_not(self):
        """A resposta certa do item 1 do reading do A2 é a opção *he's not*."""
        for variant in ("uk", "us"):
            for option in (1, 2):
                text = _text(PC / f"A2/{variant}/unit_1/reading_use_of_english/exercise_2/option_{option}/option_{option}.txt")
                options = dict(p.strip().split("=", 1) for p in re.search(r"^1: (.+)$", text, re.M).group(1).split("|"))
                assert options[_answers(text)["1"]] == "he's not", (variant, option)

    def test_listening_answers_are_not_the_first_options_or_all_one_letter(self):
        """
        As respostas da parte A não saem por ordem alfabética e as da parte B não são todas a mesma
        letra.
        """
        for level in ("A1", "A2"):
            for variant in ("uk", "us"):
                for option in ((1, 2) if level == "A1" else (1,)):
                    text = _text(PC / f"{level}/{variant}/unit_1/listening/exercise_2/option_{option}/option_{option}.txt")
                    part_a = _field(text, "PART_A_ANSWERS").split(",")
                    assert part_a != list("ABCDEF"[:len(part_a)]), (level, variant, option)
                    assert len(set(_answers(text, "PART_B_ANSWERS").values())) > 1, (level, variant, option)

    def test_the_british_text_says_what_the_american_audio_says(self):
        # O Progress Check britânico do A1 usa o áudio americano, por isso o texto tem de ser o
        # mesmo nas duas edições, tirando *Tick* / *Check*.
        """O texto dos listenings do A1 é igual nas duas edições, tirando *Tick* e *Check*."""
        for exercise in (1, 2):
            for option in (1, 2):
                rel = f"unit_1/listening/exercise_{exercise}/option_{option}/option_{option}.txt"
                uk = re.sub(r"\b(Tick)\b", "Check", _text(PC / "A1/uk" / rel))
                assert uk == _text(PC / "A1/us" / rel), (exercise, option)

    def test_the_reading_is_not_mostly_one_letter(self):
        """
        No reading do A1 nenhuma letra é resposta mais de três vezes, e o texto não contém
        *Does Erik*.
        """
        for variant in ("uk", "us"):
            for option in (1, 2):
                text = _text(PC / f"A1/{variant}/unit_1/reading_use_of_english/exercise_2/option_{option}/option_{option}.txt")
                assert max(Counter(_answers(text).values()).values()) <= 3, (variant, option)
                assert "Does Erik" not in text

    def test_the_a1_check_asks_only_what_the_unit_taught(self):
        """O Progress Check do A1 não pergunta nacionalidades nem adjectivos de personalidade."""
        for variant in ("uk", "us"):
            text = _text(PC / f"A1/{variant}/unit_1/reading_use_of_english/exercise_4/option_2/option_2.txt")
            assert "Portuguese" not in text, variant
            for option in (1, 2):
                writing = _text(PC / f"A1/{variant}/unit_1/writing/exercise_2/option_{option}/option_{option}.txt")
                assert "adjectives" not in writing and "personality" not in writing, (variant, option)
        uk = _text(PC / "A1/uk/unit_1/reading_use_of_english/exercise_4/option_2/option_2.txt")
        assert "Colombia" not in uk and "Canadian" not in uk

    def test_each_edition_uses_its_own_words(self):
        """
        O Progress Check britânico não usa palavras americanas e o americano não junta espaço antes
        do ponto.
        """
        for path in (PC / "A1/uk").rglob("*.txt"):
            text = _text(path)
            assert "downtown" not in text and "a.m." not in text and "Check the" not in text, path
        for path in (PC / "A2/uk").rglob("*.txt"):
            text = _text(path)
            assert "Check the" not in text and "U.S." not in text and "movies" not in text, path
        for path in (PC / "A1/us").rglob("*.txt"):
            assert "]] ." not in _text(path), path


class ExamReviewTests:
    """
    O conteúdo do exame do A1 e do A2: respostas, opções, enunciados e vocabulário de cada edição.
    """
    def test_the_police_station_is_next_to_the_school(self):
        # "He lives beside the police station": o texto diz que a esquadra fica ao
        # lado da escola, e a escola perto de casa → False (B).
        """O item 7 do reading do A1 é falso e o texto não diz que há um parque perto de casa."""
        for variant in ("uk", "us"):
            text = _text(EXAM / f"A1/{variant}/reading_use_of_english/exercise_2/option_1/option_1.txt")
            assert "7: He lives beside the police station." in text and _answers(text)["7"] == "B", variant
            assert "playground near his home" not in text, variant

    def test_every_gap_has_one_right_option(self):
        """As lacunas do reading do A1 não têm mais do que uma opção certa."""
        for variant in ("uk", "us"):
            base = EXAM / f"A1/{variant}/reading_use_of_english"
            assert "C=will stay" not in _text(base / "exercise_1/option_1/option_1.txt"), variant
            text = _text(base / "exercise_1/option_2/option_2.txt")
            assert "6: A=am working | B=work |" not in text and "A=are telling" not in text, variant
            assert "Are you working" not in _text(base / "exercise_4/option_2/option_2.txt"), variant

    def test_each_listening_has_its_own_instructions(self):
        """As duas opções do listening 3 do A1 têm enunciados diferentes."""
        for variant in ("uk", "us"):
            first = _field(_text(EXAM / f"A1/{variant}/listening/exercise_3/option_1/option_1.txt"), "INSTRUCTIONS")
            second = _field(_text(EXAM / f"A1/{variant}/listening/exercise_3/option_2/option_2.txt"), "INSTRUCTIONS")
            # Cada opção traz o seu enunciado; a segunda é sobre o que as pessoas estão a fazer.
            assert first != second and "two people talking about what they are doing" in second, variant

    def test_each_edition_uses_its_own_words(self):
        """
        O exame britânico não usa *last name* e o americano não usa grafias nem nomes britânicos.
        """
        assert "last name" not in _text(EXAM / "A1/uk/speaking/exercise_1/option_1/option_1.txt")
        for level in ("A1", "A2"):
            for path in (EXAM / level / "us").rglob("*.txt"):
                text = _text(path)
                assert "favourite" not in text and "the USA" not in text and "the UK" not in text, path

    def test_each_person_wears_exactly_two_things_on_the_list(self):
        # A app junta as opções de todas as pessoas numa lista só: uma opção genérica como
        # "Shoes" ou "Trousers" ficaria certa em mais de uma pergunta.
        """
        As opções do listening 4 do A1 não são genéricas e cada pessoa tem exactamente as duas peças
        da chave.
        """
        key = {"1": {"A grey suit", "A pink shirt"}, "2": {"A hat", "A scarf"}, "3": {"A sweater", "Jeans"},
               "4": {"Red gloves", "Purple boots"}, "5": {"A white shirt", "A blue cap"}}
        for variant in ("uk", "us"):
            text = _text(EXAM / f"A1/{variant}/listening/exercise_4/option_2/option_2.txt")
            options = dict(p.strip().split("=", 1) for p in _field(text, "OPTIONS").split("|"))
            assert not {"Shoes", "Purple shoes", "A blouse", "Trousers"} & set(options.values()), variant
            chosen = {n: {options[letter] for letter in letters.split(",")} for n, letters in _answers(text).items()}
            assert chosen == key, variant

    def test_american_a2_listening_says_what_the_audio_says(self):
        # O texto acompanha o que se ouve no áudio, mesmo onde a palavra é a britânica.
        """O listening americano do A2 mantém as palavras que se ouvem no áudio."""
        base = EXAM / "A2/us/listening"
        assert "new flat?" in _text(base / "exercise_1/option_2/option_2.txt")
        assert "about a holiday." in _text(base / "exercise_4/option_2/option_2.txt")
        assert "C: football" in _text(base / "exercise_5/option_1/option_1.txt")


class ProgressCheckAudioTests:
    """O áudio do Progress Check britânico do A1."""
    def test_the_british_a1_check_has_the_audio_of_every_listening(self):
        # O texto é o mesmo nas duas edições, por isso o áudio britânico é o ficheiro americano,
        # byte a byte.
        """Cada listening britânico do A1 tem o ficheiro de áudio e é byte a byte o americano."""
        for exercise in (1, 2):
            for option in (1, 2):
                rel = f"unit_1/listening/exercise_{exercise}/option_{option}/option_{option}.mp3"
                uk, us = PC / "A1/uk" / rel, PC / "A1/us" / rel
                assert uk.exists() and uk.read_bytes() == us.read_bytes(), rel


class PracticeFullStopTests:
    """A pontuação das respostas do Practice dentro das frases."""
    def test_no_answer_ending_in_a_full_stop_is_followed_by_another(self):
        # Uma resposta acabada em ponto dentro de uma frase acabada em ponto mostraria dois
        # pontos seguidos no ecrã.
        """Nenhuma resposta acabada em ponto fica numa lacuna seguida de ponto."""
        for path in sorted(PRACTICE.glob("my_*/*/*/unit_*/**/*.txt")):
            _type, content = read_exercise_file(path, set(PARSERS))
            for question in content.get("questions") or []:
                answer, stem = question.get("answer"), question.get("stem") or ""
                if isinstance(answer, str) and answer.endswith("."):
                    assert f"[[{question.get('number')}]]." not in stem, (path.name, stem)
