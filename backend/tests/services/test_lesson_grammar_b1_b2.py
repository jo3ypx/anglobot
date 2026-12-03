"""
tests/services/test_lesson_grammar_b1_b2.py — o step Grammar da Unit 1 do B1 e
do B2, e a regra da ordem dos cartões.

A regra: um cartão de gramática vem **antes** do exercício que precisa dela,
porque uma regra não se deduz do contexto como se deduz uma palavra. A condição
que isso obriga a respeitar — e que este ficheiro testa — é que **nenhum exemplo
de um cartão seja a resposta do exercício que vem a seguir**. No A1 e no A2 a
regra vai na fala do bot em vez de num cartão, porque lá os cartões trazem as
respostas dos exercícios.

Corre sem base de dados: lê os ficheiros do disco pelo parser do loader.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from api.management.commands.load_practice_exercises import PARSERS, read_exercise_file

# As raízes das fixtures lidas: as lições, o Practice e o Progress Check.
FIXTURES = Path(__file__).resolve().parents[2] / "api" / "fixtures" / "dashboard"
LESSON = FIXTURES / "roadmap" / "lesson"
PRACTICE = FIXTURES / "practice"
PC = FIXTURES / "roadmap" / "progress_check"

# As duas edições do conteúdo e o nome da pasta do step.
VARIANTS = ("uk", "us")
STEP = "grammar_in_context"

# Os identificadores dos blocos do guião, pela ordem em que saem, por nível.
BLOCKS = {
    "B1": ["welcome", "be_or_auxiliary", "card_questions", "make_questions", "correct_the_mistake",
           "my_question", "bridge", "endings", "card_simple_continuous", "choose_the_form",
           "conversation", "my_week", "end"],
    "B2": ["welcome", "card_tenses", "name_the_tense", "correct_the_mistakes", "in_brackets",
           "my_year", "bridge", "card_questions", "choose_the_question", "ask_about_the_words",
           "indirect", "interview", "end"],
}
# Os identificadores das secções da ficha de referência, por nível.
SECTIONS = {"B1": ["question_forms", "present_simple_continuous"], "B2": ["review_of_tenses", "questions"]}


def _script(level: str, variant: str) -> dict:
    """O guião do step Grammar da Unit 1, no nível e na edição dados."""
    return json.loads((LESSON / level / variant / "unit_1" / f"{STEP}.json").read_text(encoding="utf-8"))


def _sheet(level: str, variant: str) -> dict:
    """A ficha de referência da gramática da Unit 1, no nível e na edição dados."""
    return json.loads((LESSON / level / variant / "unit_1" / "_sheets" / "grammar.json")
                      .read_text(encoding="utf-8"))


def _exercise(level: str, variant: str, name: str) -> dict:
    """O conteúdo de um ficheiro de exercício do step, lido pelo parser do loader."""
    return read_exercise_file(LESSON / level / variant / "unit_1" / STEP / name, set(PARSERS))[1]


def _norm(text: str) -> str:
    """
    O texto em minúsculas, com o apóstrofo curvo trocado pelo direito, sem asteriscos nem
    underscores e com tudo o que não seja letra, dígito, apóstrofo ou espaço trocado por espaço.
    """
    text = re.sub(r"[*_]+", "", str(text).replace("\u2019", "'").lower())
    return re.sub(r"[^a-z0-9' ]+", " ", re.sub(r"\s+", " ", text)).strip()


def _answers(content: dict) -> set[str]:
    """Tudo o que conta como resposta certa deste exercício."""
    out: set[str] = set()
    for question in content.get("questions") or []:
        answer = question.get("answer")
        options = question.get("options") or content.get("options") or {}
        if isinstance(answer, str) and answer in options:
            out.add(_norm(options[answer]))
        elif answer is not None:
            out.add(_norm(answer))
        out.update(_norm(form) for form in question.get("accepted") or [])
    return {answer for answer in out if len(answer.split()) >= 3}


def _card_texts(section: dict) -> set[str]:
    """As frases que um cartão mostra (exemplos, células de tabela, textos)."""
    out: set[str] = set()

    def walk(value):
        """
        Junta a `out` as frases de três ou mais palavras encontradas nos campos de texto do bloco.
        """
        if isinstance(value, dict):
            for key, item in value.items():
                if key in ("wrong", "right", "text", "items", "rows", "groups", "lines", "columns", "blocks"):
                    walk(item)
        elif isinstance(value, list):
            for item in value:
                walk(item)
        elif isinstance(value, str):
            for piece in re.split(r"[.!?·]", value):
                piece = _norm(piece)
                if len(piece.split()) >= 3:
                    out.add(piece)

    walk(section["blocks"])
    return out


def _sentences(content: dict) -> list[str]:
    """As frases que o aluno lê no exercício: enunciados, falas de diálogo, o exemplo e o texto."""
    out = []
    for question in content.get("questions") or []:
        for key in ("stem", "sentence"):
            if question.get(key):
                out.append(_norm(question[key]))
        for line in question.get("dialogue") or []:
            out.append(_norm(line["text"]))
    example = content.get("example") or {}
    for key in ("stem", "sentence"):
        if example.get(key):
            out.append(_norm(example[key]))
    if content.get("text"):
        out.extend(_norm(line) for line in str(content["text"]).split("\n") if line.strip())
    return out


class GrammarShapeTests:
    """A forma do step: blocos do guião, secções da ficha e ausência de media."""
    def test_the_blocks_are_the_approved_ones(self):
        """O guião corre no motor 2 e os blocos saem pela ordem de `BLOCKS`, nas duas edições."""
        for level, ids in BLOCKS.items():
            for variant in VARIANTS:
                script = _script(level, variant)
                assert script["engine"] == 2, (level, variant)
                assert [block["id"] for block in script["blocks"]] == ids, (level, variant)

    def test_the_sheet_has_the_two_sections_and_every_card_shows_one(self):
        """
        As secções da ficha são as de `SECTIONS` e os cartões do guião mostram exactamente essas.
        """
        for level, ids in SECTIONS.items():
            for variant in VARIANTS:
                assert [section["id"] for section in _sheet(level, variant)["sections"]] == ids, (level, variant)
                shown = {block["section"] for block in _script(level, variant)["blocks"]
                         if block["type"] == "card"}
                assert shown == set(ids), (level, variant)

    def test_the_step_has_no_media_and_no_audio(self):
        """A pasta do step só tem `.txt` e nenhum bloco do guião refere áudio ou imagem."""
        for level in BLOCKS:
            for variant in VARIANTS:
                folder = LESSON / level / variant / "unit_1" / STEP
                assert {path.suffix for path in folder.iterdir()} == {".txt"}, (level, variant)
                for block in _script(level, variant)["blocks"]:
                    assert "audioFile" not in block and "image" not in block, (level, variant, block["id"])


class CardOrderTests:
    """A ordem entre os cartões de regra e os exercícios."""
    def test_a_card_never_gives_the_answers_of_the_exercises_that_follow_it(self):
        """Nenhum exemplo de um cartão é resposta de um exercício que venha depois dele."""
        checked = 0
        for level in BLOCKS:
            for variant in VARIANTS:
                sections = {section["id"]: section for section in _sheet(level, variant)["sections"]}
                current: set[str] = set()
                for block in _script(level, variant)["blocks"]:
                    if block["type"] == "card":
                        current = _card_texts(sections[block["section"]])
                    elif block["type"] == "exercise" and current:
                        checked += 1
                        given = current & _answers(_exercise(level, variant, block["file"]))
                        assert not given, (level, variant, block["id"], sorted(given))
        assert checked >= 12

    def test_the_two_exercises_that_read_the_sentence_come_before_their_card(self):
        # Resolvem-se sem a regra: o be_or_auxiliary vê-se na própria pergunta e o endings
        # decide-se pelo sentido.
        """No B1, o `be_or_auxiliary` e o `endings` aparecem antes do cartão da sua secção."""
        for variant in VARIANTS:
            ids = [block["id"] for block in _script("B1", variant)["blocks"]]
            assert ids.index("be_or_auxiliary") < ids.index("card_questions"), variant
            assert ids.index("endings") < ids.index("card_simple_continuous"), variant

    def test_every_other_exercise_comes_after_a_card(self):
        """Todos os outros exercícios aparecem depois de já ter saído um cartão."""
        for level in BLOCKS:
            for variant in VARIANTS:
                seen_card = False
                for block in _script(level, variant)["blocks"]:
                    if block["type"] == "card":
                        seen_card = True
                    elif block["type"] == "exercise" and block["id"] not in ("be_or_auxiliary", "endings"):
                        assert seen_card, (level, variant, block["id"])


class GrammarExerciseTests:
    """Os exercícios do step: letras de resposta, pistas e exercícios de correcção."""
    def test_no_exercise_has_the_same_answer_letter_everywhere(self):
        """
        Num exercício de resposta por letra com mais de duas perguntas, a resposta não é sempre a
        mesma letra.
        """
        for level in BLOCKS:
            for variant in VARIANTS:
                for path in sorted((LESSON / level / variant / "unit_1" / STEP).glob("*.txt")):
                    content = read_exercise_file(path, set(PARSERS))[1]
                    answers = [question["answer"] for question in content["questions"]]
                    if len(answers) > 2 and all(isinstance(a, str) and len(a) == 1 for a in answers):
                        assert len(set(answers)) > 1, path

    def test_every_question_has_a_clue(self):
        """Todas as perguntas dos exercícios do step têm pista."""
        for level in BLOCKS:
            for variant in VARIANTS:
                for path in sorted((LESSON / level / variant / "unit_1" / STEP).glob("*.txt")):
                    content = read_exercise_file(path, set(PARSERS))[1]
                    for question in content["questions"]:
                        assert question.get("clue"), (path, question["number"])

    def test_a_correction_exercise_always_changes_the_sentence(self):
        """Num exercício de corrigir o erro, a resposta difere sempre da frase dada."""
        for level, name in (("B1", "correct_the_mistake.txt"), ("B2", "correct_the_mistakes.txt")):
            for variant in VARIANTS:
                content = _exercise(level, variant, name)
                for question in content["questions"]:
                    assert _norm(question["sentence"]) != _norm(question["answer"]), (level, question["number"])


class GrammarEditionTests:
    """O vocabulário próprio de cada edição."""
    def test_each_edition_uses_its_own_words(self):
        """
        Os exercícios britânicos trazem as formas britânicas, os americanos as americanas, e nenhuma
        das formas britânicas listadas aparece na edição americana.
        """
        uk = " ".join(path.read_text(encoding="utf-8") for level in BLOCKS
                      for path in (LESSON / level / "uk" / "unit_1" / STEP).glob("*.txt"))
        us = " ".join(path.read_text(encoding="utf-8") for level in BLOCKS
                      for path in (LESSON / level / "us" / "unit_1" / STEP).glob("*.txt"))
        assert "city centre" in uk and "maths" in uk and "cancelled" in uk
        assert "city center" in us and "math " in us and "canceled" in us
        for british in ("city centre", "maths ", "cancelled", "at university", "the film finish"):
            assert british not in us, british


class GrammarNoOverlapTests:
    """Sobreposição das frases do step com as do Practice e as do Progress Check."""
    def _other_sentences(self, level: str, variant: str) -> set[str]:
        """
        As frases de cinco ou mais palavras do Practice e do Progress Check do nível e edição dados.
        """
        out: set[str] = set()
        for path in sorted(PRACTICE.glob(f"my_*/{level}/{variant}/unit_1/**/*.txt")):
            out |= set(_sentences(read_exercise_file(path, set(PARSERS))[1]))
        for path in sorted((PC / level / variant).rglob("*.txt")):
            for line in path.read_text(encoding="utf-8").split("\n"):
                match = re.match(r"^\d+:\s*(.+)$", line)
                if match:
                    out.add(_norm(match.group(1)))
        return {sentence for sentence in out if len(sentence.split()) >= 5}

    def test_no_lesson_sentence_is_a_practice_or_progress_check_sentence(self):
        """Nenhuma frase dos exercícios do step aparece no Practice nem no Progress Check."""
        for level in BLOCKS:
            for variant in VARIANTS:
                others = self._other_sentences(level, variant)
                for path in sorted((LESSON / level / variant / "unit_1" / STEP).glob("*.txt")):
                    content = read_exercise_file(path, set(PARSERS))[1]
                    for sentence in _sentences(content):
                        assert sentence not in others, (path, sentence)

    def test_the_progress_check_speaking_stays_out_of_the_b2_grammar(self):
        # O GF 1B b do livro abre com a Jocelyn Bell-Burnell, que é a fotografia
        # do Speaking do PC do B2.
        """
        Os exercícios do B2 não referem *Bell-Burnell* nem *pulsars*, que são do Speaking do
        Progress Check.
        """
        for variant in VARIANTS:
            text = " ".join(path.read_text(encoding="utf-8").lower()
                            for path in (LESSON / "B2" / variant / "unit_1" / STEP).glob("*.txt"))
            assert "bell-burnell" not in text and "pulsars" not in text, variant
