"""
tests/services/test_fixture_review_b1_b2.py

Verificação do conteúdo do Practice, do Progress Check e do exame do B1 e do
B2: caixas de palavras, pontuação das respostas, partes faladas, vocabulário de
cada edição, sobreposição com o Progress Check, pistas e o campo EXTRA das
caixas do listening.

Corre sem base de dados: lê os ficheiros de texto do disco, o Practice pelo
leitor do banco.
"""
import re
from pathlib import Path

from api.management.commands.load_practice_exercises import PARSERS, read_exercise_file

# As raízes das fixtures lidas: o Practice, o Progress Check e o exame de nível.
FIXTURES = Path(__file__).resolve().parents[2] / "api" / "fixtures" / "dashboard"
PRACTICE = FIXTURES / "practice"
PC = FIXTURES / "roadmap" / "progress_check"
EXAM = FIXTURES / "roadmap" / "level_exam"

# As duas edições do conteúdo.
VARIANTS = ("uk", "us")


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


def _norm(s: str) -> str:
    """
    O texto em minúsculas, com o apóstrofo curvo trocado pelo direito e os espaços reduzidos a um.
    """
    return re.sub(r"\s+", " ", s.replace("\u2019", "'").lower()).strip()


def _practice_files(level: str):
    """Todos os ficheiros de exercício da Unit 1 do nível dado, nas duas edições."""
    return sorted(PRACTICE.glob(f"my_*/{level}/*/unit_1/**/*.txt"))


class PracticeB1B2ReviewTests:
    """O conteúdo do Practice do B1 e do B2: caixas, pontuação, partes faladas, edição e pistas."""
    def test_every_word_box_has_two_extra_words_in_alphabetical_order(self):
        """
        As oito caixas de palavras estão por ordem alfabética e têm pelo menos duas palavras a mais
        do que as usadas.
        """
        seen = 0
        for level in ("B1", "B2"):
            for path in _practice_files(level):
                exercise_type, content = read_exercise_file(path, set(PARSERS))
                if exercise_type != "gap_word_box":
                    continue
                seen += 1
                box = content["box"]
                used = {q["answer"] for q in content["questions"]} | {content["example"]["answer"]}
                assert box == sorted(box, key=str.lower), path
                assert len(set(box) - used) >= 2, path
        assert seen == 8  # B1 e B2, uk e us: duas caixas por nível e edição

    def test_no_answer_ending_in_a_full_stop_is_followed_by_another(self):
        """Nenhuma opção certa acaba em ponto quando a lacuna já é seguida de ponto."""
        for level in ("B1", "B2"):
            for path in _practice_files(level):
                text = _text(path)
                for number, stem in re.findall(r"^(\d+): (.*)$", text, re.M):
                    if f"[[{number}]]." not in stem:
                        continue
                    block = text.split(f"\n{number}: ", 1)[1].split("\n\n", 1)[0]
                    options = dict(re.findall(r"([A-D])=([^|\n]+)", block))
                    answer = _answers(text).get(number, "")
                    assert not options.get(answer, "").strip().endswith("."), (path, number)

    def test_the_learner_says_every_target_and_the_bot_says_none(self):
        """
        Na conversa modelo de uma parte falada, os alvos são todos ditos pela mesma personagem, e
        essa personagem di-los todos.
        """
        for level in ("B1", "B2"):
            for path in _practice_files(level):
                if not path.name.endswith("_spoken.txt"):
                    continue
                content = _practice(str(path.relative_to(PRACTICE)))
                speakers = {}
                for line in content["model"]:
                    speakers.setdefault(line["speaker"], []).append(_norm(line["text"]))
                owners = {
                    speaker for speaker, lines in speakers.items()
                    if any(_norm(target) in " ".join(lines) for target in content["targets"])
                }
                assert len(owners) == 1, (path, owners)
                learner = " ".join(speakers[owners.pop()])
                assert all(_norm(target) in learner for target in content["targets"]), path

    def test_the_american_ending_follows_the_american_book(self):
        """Os alvos da despedida americana do B1 são os do livro americano e nenhum usa *must*."""
        content = _practice("my_speaking/B1/us/unit_1/ending_conversations_spoken.txt")
        assert "I really need to get back" in content["targets"]
        assert "I'll give you a call" in content["targets"]
        assert not any("must" in target for target in content["targets"])

    def test_the_practice_has_no_question_and_answer_pair_of_the_progress_check(self):
        """
        Nenhum diálogo do speaking do B1 repete um par pergunta/resposta do listening do Progress
        Check.
        """
        for v in VARIANTS:
            pc = _text(PC / "B1" / v / "unit_1/listening/exercise_1/option_1/option_1.txt")
            key = _answers(pc)
            pairs = []
            for number, stimulus in re.findall(r"^(\d+): (.*)$", pc, re.M):
                block = pc.split(f"\n{number}: ", 1)[1].split("\n\n", 1)[0]
                options = dict(re.findall(r"([A-C])=([^|\n]+)", block))
                pairs.append((_norm(stimulus), _norm(options[key[number]]).rstrip(".!")))
            for path in (PRACTICE / "my_speaking" / "B1" / v / "unit_1").glob("*.txt"):
                content = read_exercise_file(path, set(PARSERS))[1]
                lines = [_norm(line["text"]) for line in content.get("lines") or content.get("model") or []]
                for first, second in zip(lines, lines[1:]):
                    for stimulus, reply in pairs:
                        assert not (stimulus.rstrip(".!?") in first and reply in second), (path, stimulus)

    def test_the_writing_task_is_not_the_progress_check_task(self):
        """A tarefa de escrita do B2 no Practice não é a do Progress Check."""
        for v in VARIANTS:
            practice = _text(PRACTICE / "my_writing" / "B2" / v / "unit_1" / "writing_01.txt")
            pc = _text(PC / "B2" / v / "unit_1/writing/exercise_1/option_1/option_1.txt")
            assert "walk or" in pc
            assert "walk or" not in practice and "for one week" not in practice

    def test_definitions_in_the_practice_are_not_the_progress_check_sentences(self):
        """As definições de vocabulário do B2 não repetem as frases do Progress Check."""
        for v in VARIANTS:
            adjectives = _text(PRACTICE / "my_vocabulary" / "B2" / v / "unit_1" / "character_adjectives_01.txt")
            assert "more important than other people" not in adjectives
            assert "better than everyone else" not in adjectives
        uk = _text(PRACTICE / "my_vocabulary/B2/uk/unit_1/trying_and_succeeding_02.txt")
        assert "applied for a new job" not in uk and "training programme" not in uk
        us = _text(PRACTICE / "my_vocabulary/B2/us/unit_1/trying_and_succeeding_02.txt")
        assert "training program" not in us

    def test_american_work_out_means_to_turn_out_well_as_in_the_book(self):
        """No B2 americano, *work out* é definido como resultar, e não no sentido de ginásio."""
        for n in ("01", "02"):
            text = _text(PRACTICE / f"my_vocabulary/B2/us/unit_1/trying_and_succeeding_{n}.txt")
            assert "work out=happen successfully, in the end" in text
            assert "gym" not in text

    def test_small_fixes(self):
        """
        Opção certa do item 4 dos advérbios americanos do B1, a frase dos tempos verbais do B2
        americano, a ausência de *Got to run now.*, as dicas de escrita fora de ordem inversa e as
        letras das respostas sem padrões repetidos.
        """
        us_adverbs = _practice("my_vocabulary/B1/us/unit_1/adverbs_02.txt")
        assert [q["options"][q["answer"]] for q in us_adverbs["questions"]][3] == "absolutely"
        assert "the design samples that Tom" in _text(PRACTICE / "my_grammar/B2/us/unit_1/review_of_tenses_02.txt")
        assert "Got to run now." not in _text(PRACTICE / "my_speaking/B2/us/unit_1/breaking_off_a_conversation_01.txt")
        for v in VARIANTS:
            tips = _answers(_text(PRACTICE / f"my_writing/B2/{v}/unit_1/writing_skills_01.txt"))
            assert list(tips.values()) != sorted(tips.values(), reverse=True)
        for rel in ("my_speaking/B1/{v}/unit_1/greeting_people_ending_conversations_01.txt",
                    "my_grammar/B2/uk/unit_1/review_of_tenses_01.txt"):
            for v in VARIANTS:
                letters = "".join(q["answer"] for q in _practice(rel.format(v=v))["questions"])
                assert "AABB" not in letters and "ABCABC" not in letters, rel

    def test_clues_do_not_give_later_answers(self):
        """Nenhuma pista do B1 nem do B2 contém a resposta de outra pergunta do mesmo exercício."""
        for v in VARIANTS:
            box = _practice(f"my_speaking/B1/{v}/unit_1/greeting_people_ending_conversations_02.txt")
            assert "meet" not in box["questions"][2]["clue"].split()
            breaking = _practice(f"my_speaking/B2/{v}/unit_1/breaking_off_a_conversation_01.txt")
            assert "to talk" not in breaking["questions"][0]["clue"]
            dialogue = _practice(f"my_speaking/B1/{v}/unit_1/greeting_people_ending_conversations_01.txt")
            assert "How lovely" not in str(dialogue["questions"][0]) and "How nice" not in str(dialogue["questions"][0])


class ProgressCheckB1B2ReviewTests:
    """
    O conteúdo do Progress Check do B1 e do B2: respostas, repetições e vocabulário de cada edição.
    """
    def _pc(self, level, v, rel):
        """O texto de um ficheiro do Progress Check da Unit 1, no nível e edição dados."""
        return _text(PC / level / v / "unit_1" / rel)

    def test_listening_part_b_is_not_one_letter_nor_given_by_part_a(self):
        """As respostas da parte B não são todas a mesma letra e a parte A não as dá."""
        for v in VARIANTS:
            for o in (1, 2):
                text = self._pc("B1", v, f"listening/exercise_2/option_{o}/option_{o}.txt")
                assert len(set(_answers(text, "PART_B_ANSWERS").values())) > 1
            first = self._pc("B1", v, "listening/exercise_2/option_1/option_1.txt")
            assert "A=near" not in first and "A=café" not in first and "restaurant" not in first.split("PART_B")[2]
            second = self._pc("B1", v, "listening/exercise_2/option_2/option_2.txt")
            assert "in person" not in second.split("PART_B")[2]

    def test_the_reading_item_does_not_repeat_the_answer_before_it(self):
        """Nenhum item do reading do B1 repete a resposta do item anterior."""
        for v in VARIANTS:
            for o in (1, 2):
                text = self._pc("B1", v, f"reading_use_of_english/exercise_2/option_{o}/option_{o}.txt")
                assert "Ben gives" not in text

    def test_each_edition_uses_its_own_words(self):
        """O Progress Check britânico não usa palavras americanas, e o americano usa as suas."""
        for o in (1, 2):
            assert "Check the statements" not in self._pc("B1", "uk", f"listening/exercise_2/option_{o}/option_{o}.txt")
        assert "neighbor" not in self._pc("B1", "uk", "reading_use_of_english/exercise_3/option_2/option_2.txt")
        assert "bik" not in self._pc("B2", "uk", "writing/exercise_1/option_1/option_1.txt")
        assert "iking" not in self._pc("B2", "uk", "listening/exercise_2/option_2/option_2.txt")
        assert "calls her parents" in self._pc("B1", "us", "listening/exercise_2/option_2/option_2.txt")

    def test_small_fixes(self):
        """
        A escrita do B1 pede a forma longa e a imagem do speaking não descreve as pessoas de pé.
        """
        for v in VARIANTS:
            assert "1=I am having a" in self._pc("B1", v, "writing/exercise_1/option_1/option_1.txt")
            assert "standing close together" not in self._pc("B1", v, "speaking/exercise_1/option_2/option_2.txt")


class ExamB1B2ReviewTests:
    """O conteúdo do exame do B1 e do B2: vocabulário americano, negrito e maiúsculas."""
    def test_the_american_readings_use_american_words(self):
        """
        Os readings e a escrita americanos não contêm palavras, tratamentos nem moeda britânicos.
        """
        british = re.compile(r"\b(football|rubbish|fortnight|cinema|queue|sweets|learnt|lift|moving house)\b|"
                             r"\bthe (UK|USA)\b|public transport\b|Mrs? [A-Z]|£")
        for level in ("B1", "B2"):
            for path in sorted((EXAM / level / "us").glob("reading_use_of_english/*/*/*.txt")) + sorted(
                    (EXAM / level / "us").glob("writing/*/*/*.txt")):
                text = _text(path)
                if level == "B2" and "writing/exercise_2/option_2" in str(path):
                    assert "film" not in text.lower(), path
                assert not british.search(text), (path, british.search(text))

    def test_the_words_in_bold_are_marked_in_both_editions(self):
        """As palavras que o exercício do B2 pede em negrito estão marcadas nas duas edições."""
        for v in VARIANTS:
            text = _text(EXAM / "B2" / v / "reading_use_of_english/exercise_5/option_1/option_1.txt")
            assert "**baffled**" in text and "**similar experience**" in text

    def test_every_bullet_starts_with_a_capital(self):
        """Todos os pontos do cartão de speaking do B2 começam por maiúscula."""
        for v in VARIANTS:
            for o in (1, 2):
                bullets = _field(_text(EXAM / "B2" / v / f"speaking/exercise_3/option_{o}/option_{o}.txt"), "BULLETS")
                assert all(b.strip()[0].isupper() for b in bullets.split("|"))


# Um exercício de listening com parte de caixa, para exercitar o campo EXTRA do leitor.
LISTENING_WITH_BOX = """TYPE: listening_multiple_choice
TOPIC: Test
INSTRUCTIONS: Play it.

AUDIO_FILE: listening_01.mp3
PLAYS_ALLOWED: 2
TRANSCRIPT:
ANA: I love tea.

PART: Select the word from the box.
BOX: coffee | hates | loves | tea
EXTRA: {extra}
EXAMPLE: Ana drinks [[0]].
EXAMPLE_ANSWER: tea

1: Ana [[1]] tea.
CLUE: "I love tea."

ANSWERS: 1={answer}
"""


class ListeningBoxExtraTests:
    """O campo EXTRA das partes de caixa do listening, no leitor dos exercícios."""
    def _parse(self, extra, answer):
        """Lê o exercício de exemplo com o campo EXTRA e a resposta dados."""
        return PARSERS["listening_multiple_choice"](LISTENING_WITH_BOX.format(extra=extra, answer=answer))

    def test_extra_words_are_accepted_and_do_not_go_to_the_content(self):
        """As palavras a mais entram na caixa ordenada e o campo EXTRA não fica no conteúdo."""
        content = self._parse("coffee | hates", "loves")
        assert content["parts"][0]["box"] == ["coffee", "hates", "loves", "tea"]
        assert "extra" not in content["parts"][0]

    def test_an_extra_word_cannot_be_an_answer_nor_be_missing_from_the_box(self):
        """
        Uma palavra a mais que seja resposta, que não esteja na caixa, ou uma caixa que não fique
        coberta, fazem o leitor recusar o ficheiro.
        """
        import pytest
        from api.management.commands.load_practice_exercises import PracticeFileError
        with pytest.raises(PracticeFileError):
            self._parse("coffee | loves", "loves")
        with pytest.raises(PracticeFileError):
            self._parse("coffee | milk", "loves")
        with pytest.raises(PracticeFileError):
            self._parse("coffee", "loves")  # sobra "hates": a caixa não fecha

    def test_the_listening_boxes_are_not_solved_by_elimination(self):
        """
        A caixa do listening do A2 tem duas palavras a mais e está ordenada; no B1 cada pergunta
        tem quatro opções próprias, todas diferentes entre perguntas.
        """
        for v in VARIANTS:
            a2 = _practice(f"my_listening/A2/{v}/unit_1/listening_01/listening_01.txt")
            box_part = next(i for i, part in enumerate(a2["parts"]) if "box" in part)
            box = a2["parts"][box_part]["box"]
            used = {q["answer"] for q in a2["questions"] if q["part"] == box_part} | {a2["parts"][box_part]["example"]["answer"]}
            assert len(set(box) - used) >= 2 and box == sorted(box, key=str.lower)
            # No B1 cada pergunta tem as suas quatro opções, todas diferentes entre perguntas.
            b1 = _practice(f"my_listening/B1/{v}/unit_1/listening_01/listening_01.txt")
            first = [q for q in b1["questions"] if q["part"] == 0]
            assert "once" not in b1["parts"][0]["instructions"]
            assert all(len(q["options"]) == 4 for q in first)
            assert len({tuple(q["options"].values()) for q in first}) == len(first)
