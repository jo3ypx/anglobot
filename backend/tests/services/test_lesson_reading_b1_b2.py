"""
tests/services/test_lesson_reading_b1_b2.py — o step Reading da Unit 1 do B1 e
do B2.

Confere a forma do guião, os textos de cada edição, os exercícios e a ausência
de frases do Practice e do Progress Check. O step não tem gravação de leitura em
voz alta, o texto acompanha sempre o exercício, e o primeiro texto do B2 é um
artigo diferente em cada edição.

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
STEP = "reading"

# Os identificadores dos blocos do guião, pela ordem em que saem, por nível.
BLOCKS = {
    "B1": ["welcome", "who_for", "missing_questions", "good_topic", "bridge", "headlines", "who_says",
           "why", "my_advice", "end"],
    "B2": ["welcome", "first_text", "second_text", "who_did", "in_context", "bridge", "missing_questions",
           "challenges", "my_challenge", "end"],
}


def _script(level: str, variant: str) -> dict:
    """O guião do step Reading da Unit 1, no nível e na edição dados."""
    return json.loads((LESSON / level / variant / "unit_1" / f"{STEP}.json").read_text(encoding="utf-8"))


def _exercise(level: str, variant: str, name: str) -> dict:
    """O conteúdo de um ficheiro de exercício do step, lido pelo parser do loader."""
    return read_exercise_file(LESSON / level / variant / "unit_1" / STEP / name, set(PARSERS))[1]


def _reference_text(block: dict) -> str:
    """
    O texto de referência que acompanha um bloco, juntando os pedaços de texto e as falas dos
    diálogos.
    """
    out = []
    for piece in block.get("reference") or []:
        if piece["type"] == "text":
            out.append(piece["text"])
        elif piece["type"] == "dialogue":
            out.extend(line["text"] for line in piece["lines"])
    return " ".join(out)


def _norm(text: str) -> str:
    """
    O texto em minúsculas, com o apóstrofo curvo trocado pelo direito, sem asteriscos nem
    underscores e com tudo o que não seja letra, dígito, apóstrofo ou espaço trocado por espaço.
    """
    text = re.sub(r"[*_]+", "", str(text).replace("\u2019", "'").lower())
    return re.sub(r"[^a-z0-9' ]+", " ", re.sub(r"\s+", " ", text)).strip()


def _sentences(content: dict) -> list[str]:
    """As frases que o aluno lê no exercício: enunciados e falas de diálogo."""
    out = []
    for question in content.get("questions") or []:
        for key in ("stem", "sentence"):
            if question.get(key):
                out.append(_norm(question[key]))
        for line in question.get("dialogue") or []:
            out.append(_norm(line["text"]))
    return out


class ReadingShapeTests:
    """
    A forma do step: blocos, ausência de gravação, texto ao lado do exercício e ausência de media.
    """
    def test_the_blocks_are_the_approved_ones(self):
        """O guião corre no motor 2 e os blocos saem pela ordem de `BLOCKS`, nas duas edições."""
        for level, ids in BLOCKS.items():
            for variant in VARIANTS:
                script = _script(level, variant)
                assert script["engine"] == 2, (level, variant)
                assert [block["id"] for block in script["blocks"]] == ids, (level, variant)

    def test_there_is_no_read_aloud_recording(self):
        # Ler em voz alta é opcional e não é um exercício do step.
        """Nenhum bloco do guião é do tipo `recording`."""
        for level in BLOCKS:
            for variant in VARIANTS:
                kinds = {block["type"] for block in _script(level, variant)["blocks"]}
                assert "recording" not in kinds, (level, variant)

    def test_every_exercise_has_the_text_beside_it(self):
        """Cada bloco de exercício traz um texto de referência com mais de 40 palavras."""
        for level in BLOCKS:
            for variant in VARIANTS:
                for block in _script(level, variant)["blocks"]:
                    if block["type"] != "exercise":
                        continue
                    text = _reference_text(block)
                    assert len(text.split()) > 40, (level, variant, block["id"])

    def test_the_step_has_no_media(self):
        """A pasta do step só tem ficheiros `.txt`."""
        for level in BLOCKS:
            for variant in VARIANTS:
                folder = LESSON / level / variant / "unit_1" / STEP
                assert {path.suffix for path in folder.iterdir()} == {".txt"}, (level, variant)


class ReadingTextTests:
    """Os textos do step: o artigo próprio de cada edição, o vocabulário e as lacunas numeradas."""
    def test_the_american_first_text_of_b2_is_another_article(self):
        # O livro americano do B2 traz *Apple's Design Genius* onde o britânico
        # traz *Protector of the sea*.
        """
        O primeiro texto do B2 é um artigo em cada edição: o britânico fala de Swietenia e o
        americano de Jony Ive.
        """
        uk = _reference_text([b for b in _script("B2", "uk")["blocks"] if b["id"] == "first_text"][0])
        us = _reference_text([b for b in _script("B2", "us")["blocks"] if b["id"] == "first_text"][0])
        assert "Swietenia" in uk and "Jony Ive" not in uk
        assert "Jony Ive" in us and "Swietenia" not in us

    def test_the_american_text_is_not_truncated(self):
        # O artigo vai até ao fim: a última frase fecha o texto.
        """O primeiro texto americano do B2 chega ao fim do artigo."""
        us = _reference_text([b for b in _script("B2", "us")["blocks"] if b["id"] == "first_text"][0])
        assert "but can you name him?" in us

    def test_the_who_did_items_follow_each_edition(self):
        """No `who_did.txt` do B2, a opção A e os enunciados seguem o artigo da sua edição."""
        uk = _exercise("B2", "uk", "who_did.txt")
        us = _exercise("B2", "us", "who_did.txt")
        assert uk["options"]["A"] == "Swietenia" and us["options"]["A"] == "Jony Ive"
        uk_items = " ".join(_norm(q["stem"]) for q in uk["questions"])
        us_items = " ".join(_norm(q["stem"]) for q in us["questions"])
        assert "was encouraged by a family member" in uk_items and "has won prizes" not in uk_items
        assert "has won prizes for their work" in us_items and "encouraged by a family member" not in us_items

    def test_each_edition_uses_the_words_of_its_own_book(self):
        """
        Os textos e os exercícios do B1 e do B2 usam as formas da sua edição e não as da outra.
        """
        b1_uk = _reference_text([b for b in _script("B1", "uk")["blocks"] if b["id"] == "headlines"][0])
        b1_us = _reference_text([b for b in _script("B1", "us")["blocks"] if b["id"] == "headlines"][0])
        assert "the cinema tonight" in b1_uk and "straight away" in b1_uk
        assert "the movies tonight" in b1_us and "right away" in b1_us
        b2_uk = _reference_text([b for b in _script("B2", "uk")["blocks"] if b["id"] == "missing_questions"][0])
        b2_us = _reference_text([b for b in _script("B2", "us")["blocks"] if b["id"] == "missing_questions"][0])
        assert "vegan" in b2_uk and "vegetarian" not in b2_uk
        assert "vegetarian" in b2_us and "vegan" not in b2_us
        assert "practise with" in json.dumps(_exercise("B2", "uk", "missing_questions.txt"), ensure_ascii=False)
        assert "practice with" in json.dumps(_exercise("B2", "us", "missing_questions.txt"), ensure_ascii=False)

    def test_every_numbered_gap_of_a_text_has_a_question(self):
        """
        Cada texto com lacunas numeradas tem-nas todas por ordem e o exercício traz uma pergunta
        por lacuna.
        """
        for level, name, gaps in (("B1", "missing_questions.txt", 8), ("B2", "missing_questions.txt", 5)):
            for variant in VARIANTS:
                block = [b for b in _script(level, variant)["blocks"] if b["id"] == "missing_questions"][0]
                text = _reference_text(block)
                assert [f"({n})" in text for n in range(1, gaps + 1)] == [True] * gaps, (level, variant)
                content = _exercise(level, variant, name)
                assert len(content["questions"]) == gaps, (level, variant)


class ReadingExerciseTests:
    """Os exercícios do step: letras de resposta, ordem das correspondências e pistas."""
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

    def test_the_matching_letters_do_not_follow_the_order_of_the_gaps(self):
        # Com 1=A, 2=B, … acertava-se sem ler o texto.
        """No exercício de lacunas, as letras das respostas não saem por ordem alfabética."""
        for level in BLOCKS:
            for variant in VARIANTS:
                content = _exercise(level, variant, "missing_questions.txt")
                letters = [question["answer"] for question in content["questions"]]
                in_order = [chr(ord("A") + i) for i in range(len(letters))]
                assert letters != in_order, (level, variant)

    def test_every_question_has_a_clue(self):
        """Todas as perguntas dos exercícios do step têm pista."""
        for level in BLOCKS:
            for variant in VARIANTS:
                for path in sorted((LESSON / level / variant / "unit_1" / STEP).glob("*.txt")):
                    content = read_exercise_file(path, set(PARSERS))[1]
                    for question in content["questions"]:
                        assert question.get("clue"), (path, question["number"])


class ReadingNoOverlapTests:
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

    def test_the_progress_check_speaking_stays_out_of_the_b2_reading(self):
        # O §e do 1A (*Who is more inspiring…?*) e a fotografia da Bell-Burnell
        # são o Speaking do Progress Check.
        """
        O guião do B2 não refere *Bell-Burnell* nem *more inspiring*, que são do Speaking do
        Progress Check.
        """
        for variant in VARIANTS:
            text = json.dumps(_script("B2", variant), ensure_ascii=False).lower()
            assert "bell-burnell" not in text
            assert "more inspiring" not in text
