"""
tests/services/test_lesson_vocabulary_b1_b2.py — o step Vocabulary da Unit 1 do
B1 e do B2.

Confere a forma do guião e da ficha de referência, os exercícios, as palavras
próprias de cada edição e a ausência de frases do Practice e do Progress Check.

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

# As duas edições do conteúdo.
VARIANTS = ("uk", "us")

# Os identificadores dos blocos do guião, pela ordem em que saem, por nível.
BLOCKS = {
    "B1": ["welcome", "meanings", "very_good_or_bad", "what_they_say", "card_adjectives", "my_meal",
           "bridge", "stronger_or_weaker", "how_often", "card_adverbs", "how_often_you", "end"],
    "B2": ["welcome", "five_adjectives", "definitions", "in_context", "card_character", "someone_you_know",
           "bridge", "meanings", "card_trying", "a_time_when", "end"],
}
# Os identificadores das secções da ficha de referência, por nível.
SECTIONS = {"B1": ["common_adjectives", "adverbs"], "B2": ["character_adjectives", "trying_and_succeeding"]}


def _script(level: str, variant: str) -> dict:
    """O guião do step Vocabulary da Unit 1, no nível e na edição dados."""
    return json.loads((LESSON / level / variant / "unit_1" / "vocabulary.json").read_text(encoding="utf-8"))


def _sheet(level: str, variant: str) -> dict:
    """A ficha de referência do Vocabulary da Unit 1, no nível e na edição dados."""
    return json.loads((LESSON / level / variant / "unit_1" / "_sheets" / "vocabulary.json")
                      .read_text(encoding="utf-8"))


def _exercises(level: str, variant: str):
    """
    Os pares (caminho, conteúdo) de todos os ficheiros de exercício do step, por ordem de nome.
    """
    folder = LESSON / level / variant / "unit_1" / "vocabulary"
    for path in sorted(folder.glob("*.txt")):
        yield path, read_exercise_file(path, set(PARSERS))[1]


def _norm(text: str) -> str:
    """
    O texto em minúsculas, com o apóstrofo curvo trocado pelo direito e com tudo o que não seja
    letra, apóstrofo ou espaço trocado por espaço.
    """
    return re.sub(r"[^a-z' ]+", " ", re.sub(r"\s+", " ", text.replace("\u2019", "'").lower())).strip()


def _sentences(content: dict) -> list[str]:
    """As frases que o aluno lê num exercício (sem enunciado nem pistas)."""
    out = []
    for question in content.get("questions") or []:
        if question.get("stem"):
            out.append(_norm(question["stem"]))
        for line in question.get("dialogue") or []:
            out.append(_norm(line["text"]))
    example = content.get("example") or {}
    if example.get("stem"):
        out.append(_norm(example["stem"]))
    return out


class VocabularyShapeTests:
    """A forma do step: blocos do guião, ordem dos cartões, secções da ficha e ausência de media."""
    def test_the_blocks_are_the_approved_ones(self):
        """O guião corre no motor 2 e os blocos saem pela ordem de `BLOCKS`, nas duas edições."""
        for level, ids in BLOCKS.items():
            for variant in VARIANTS:
                script = _script(level, variant)
                assert script["engine"] == 2, (level, variant)
                assert [block["id"] for block in script["blocks"]] == ids, (level, variant)

    def test_every_card_comes_after_the_exercises_it_would_answer(self):
        # Um cartão à vista por cima de um exercício dá a resposta dele: o primeiro cartão só
        # aparece depois de pelo menos um exercício.
        """Antes do primeiro cartão do guião há pelo menos um exercício."""
        for level in BLOCKS:
            for variant in VARIANTS:
                blocks = _script(level, variant)["blocks"]
                first_card = next(i for i, b in enumerate(blocks) if b["type"] == "card")
                assert any(b["type"] == "exercise" for b in blocks[:first_card]), (level, variant)

    def test_the_sheet_has_the_two_approved_sections_and_every_card_shows_one(self):
        """
        As secções da ficha são as de `SECTIONS` e os cartões do guião mostram exactamente essas.
        """
        for level, ids in SECTIONS.items():
            for variant in VARIANTS:
                sheet = _sheet(level, variant)
                assert [section["id"] for section in sheet["sections"]] == ids, (level, variant)
                shown = {block["section"] for block in _script(level, variant)["blocks"]
                         if block["type"] == "card"}
                assert shown == set(ids), (level, variant)

    def test_the_step_has_no_media_and_no_audio(self):
        # Sem áudio (faixas de listen and check e de pronúncia) e sem imagens.
        """A pasta do step só tem `.txt` e nenhum bloco do guião refere áudio ou imagem."""
        for level in BLOCKS:
            for variant in VARIANTS:
                folder = LESSON / level / variant / "unit_1" / "vocabulary"
                assert {path.suffix for path in folder.iterdir()} == {".txt"}, (level, variant)
                for block in _script(level, variant)["blocks"]:
                    assert "audioFile" not in block and "image" not in block, (level, variant, block["id"])


class VocabularyExerciseTests:
    """Os exercícios do step: respostas, caixas de palavras, pistas e opções erradas."""
    def test_no_exercise_has_the_same_answer_letter_everywhere(self):
        # Com a mesma letra em todas as respostas, acerta-se sem ler os enunciados.
        """
        Num exercício de resposta de um carácter com mais de duas perguntas, a resposta não é sempre
        a mesma.
        """
        for level in BLOCKS:
            for variant in VARIANTS:
                for path, content in _exercises(level, variant):
                    answers = [question["answer"] for question in content["questions"]]
                    if len(answers) > 2 and all(len(str(a)) == 1 for a in answers):
                        assert len(set(answers)) > 1, path

    def test_every_word_box_uses_each_word_once_and_is_alphabetical(self):
        """
        As seis caixas de palavras estão por ordem alfabética, as respostas não se repetem e todas
        saem da caixa.
        """
        seen = 0
        for level in BLOCKS:
            for variant in VARIANTS:
                for path, content in _exercises(level, variant):
                    if "box" not in content:
                        continue
                    seen += 1
                    box = content["box"]
                    assert box == sorted(box, key=str.lower), path
                    answers = [question["answer"] for question in content["questions"]]
                    assert len(answers) == len(set(answers)), path
                    assert set(answers) <= set(box), path
        assert seen == 6  # B1 duas caixas, B2 uma, nas duas edições

    def test_only_the_b2_box_has_extra_words(self):
        # Nos adjectivos comuns do B1 qualquer palavra a mais do cartão também
        # responde a alguma frase (*Don't be silly! Join in.*): as duas caixas
        # do B1 ficam sem palavras a mais. A do B2 tem duas (as frases são
        # definições e nenhuma lhes serve).
        """
        As caixas do B1 não têm palavras a mais e a do `definitions.txt` do B2 tem exactamente
        *respected* e *stubborn*.
        """
        for variant in VARIANTS:
            for path, content in _exercises("B1", variant):
                if "box" in content:
                    assert set(content["box"]) == {q["answer"] for q in content["questions"]}, path
            definitions = read_exercise_file(
                LESSON / "B2" / variant / "unit_1" / "vocabulary" / "definitions.txt", set(PARSERS))[1]
            extra = set(definitions["box"]) - {q["answer"] for q in definitions["questions"]}
            assert extra == {"respected", "stubborn"}, variant

    def test_every_question_has_a_clue_and_no_clue_gives_another_answer(self):
        """
        Todas as perguntas têm pista e nenhuma pista contém a resposta de outra pergunta do mesmo
        exercício, entre as respostas de uma só palavra com mais de três letras.
        """
        for level in BLOCKS:
            for variant in VARIANTS:
                for path, content in _exercises(level, variant):
                    answers = {str(question["answer"]) for question in content["questions"]}
                    for question in content["questions"]:
                        assert question.get("clue"), (path, question["number"])
                        others = answers - {str(question["answer"])}
                        words = set(_norm(question["clue"]).split())
                        assert not (words & {a for a in others if " " not in a and len(a) > 3}), (
                            path, question["number"])

    def test_each_edition_uses_the_words_of_its_own_book(self):
        """As fichas do B1 e do B2 trazem as expressões da sua edição e não as da outra."""
        uk = json.dumps(_sheet("B2", "uk"), ensure_ascii=False)
        us = json.dumps(_sheet("B2", "us"), ensure_ascii=False)
        assert "have a go at" in uk and "keep to" in uk and "unsympathetic" not in uk
        assert "take a chance on" in us and "stick with" in us and "unsympathetic" in us
        assert "have a go at" not in us and "take a chance on" not in uk
        b1_uk = json.dumps(_sheet("B1", "uk"), ensure_ascii=False)
        b1_us = json.dumps(_sheet("B1", "us"), ensure_ascii=False)
        assert "gorgeous" in b1_uk and "lovely" in b1_uk
        assert "wonderful" in b1_us and "gorgeous" not in b1_us

    def test_no_british_spelling_in_the_american_step(self):
        """
        O guião e os exercícios da edição americana não contêm nenhuma das grafias britânicas
        listadas.
        """
        british = ("practise", "favourite", "colour", "theatre", "programme", "neighbour", "flat is", "cinema")
        for level in BLOCKS:
            text = json.dumps(_script(level, "us"), ensure_ascii=False).lower()
            for path, _ in _exercises(level, "us"):
                text += path.read_text(encoding="utf-8").lower()
            for word in british:
                assert word not in text, (level, word)


class VocabularyNoOverlapTests:
    """Nenhuma frase do Practice nem do Progress Check entra na lição (regra do utilizador)."""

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
                for path, content in _exercises(level, variant):
                    for sentence in _sentences(content):
                        assert sentence not in others, (path, sentence)

    def test_the_silly_game_balloon_of_the_book_stays_out(self):
        # É o "what a s____ idea!" do reading 4 do PC do B1.
        """Os exercícios do B1 não contêm a expressão *silly game*, que é do Progress Check."""
        for variant in VARIANTS:
            text = " ".join(path.read_text(encoding="utf-8").lower()
                            for path, _ in _exercises("B1", variant))
            assert "silly game" not in text, variant

    def test_the_b2_definitions_are_not_the_progress_check_ones(self):
        # A VF 1A b do livro é o reading 4 do PC: as definições são reescritas.
        """As definições do B2 não repetem nenhuma das três definições do Progress Check."""
        for variant in VARIANTS:
            definitions = read_exercise_file(
                LESSON / "B2" / variant / "unit_1" / "vocabulary" / "definitions.txt", set(PARSERS))[1]
            text = " ".join(_sentences(definitions))
            for book in ("believes things that people say too easily",
                         "more important than other people",
                         "always support something or someone"):
                assert book not in text, (variant, book)
