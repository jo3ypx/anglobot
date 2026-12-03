"""
tests/services/test_lesson_speaking_b1_b2.py — o step Speaking da Unit 1 do B1
e do B2.

Confere a estrutura do guião e da ficha de referência, a ordenação de excertos,
a parte falada e os exercícios, contra as fixtures em disco.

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

# As duas edições do conteúdo e o step que este ficheiro cobre.
VARIANTS = ("uk", "us")
STEP = "speaking"

# Os identificadores dos blocos do guião, pela ordem em que saem, por nível.
BLOCKS = {
    "B1": ["welcome", "who_to", "card_greeting", "showing_interest", "card_interest", "card_ending",
           "ending_order", "spoken", "end"],
    "B2": ["welcome", "break_off", "card_breaking", "order_the_call", "bridge", "explaining",
           "checking", "card_explaining", "spoken", "end"],
}
# Os identificadores das secções da ficha de referência, por nível.
SECTIONS = {"B1": ["greeting_people", "showing_interest", "ending_conversations"],
            "B2": ["breaking_off", "explaining_and_checking"]}


def _script(level: str, variant: str) -> dict:
    """O guião do step Speaking da Unit 1, no nível e na edição dados."""
    return json.loads((LESSON / level / variant / "unit_1" / f"{STEP}.json").read_text(encoding="utf-8"))


def _sheet(level: str, variant: str) -> dict:
    """A ficha de referência do Speaking da Unit 1, no nível e na edição dados."""
    return json.loads((LESSON / level / variant / "unit_1" / "_sheets" / "speaking.json")
                      .read_text(encoding="utf-8"))


def _exercise(level: str, variant: str, name: str):
    """O par (tipo, conteúdo) de um ficheiro de exercício do step, lido pelo parser do loader."""
    return read_exercise_file(LESSON / level / variant / "unit_1" / STEP / name, set(PARSERS))


def _norm(text: str) -> str:
    """
    O texto em minúsculas, com o apóstrofo curvo trocado pelo direito, sem asteriscos nem
    underscores e com tudo o que não seja letra, dígito, apóstrofo ou espaço trocado por espaço.
    """
    text = re.sub(r"[*_]+", "", str(text).replace("\u2019", "'").lower())
    return re.sub(r"[^a-z0-9' ]+", " ", re.sub(r"\s+", " ", text)).strip()


class SpeakingShapeTests:
    """A forma do step: blocos do guião, secções da ficha, ausência de media e ordem dos cartões."""
    def test_the_blocks_are_the_approved_ones(self):
        """O guião corre no motor 2 e os blocos saem pela ordem de `BLOCKS`, nas duas edições."""
        for level, ids in BLOCKS.items():
            for variant in VARIANTS:
                script = _script(level, variant)
                assert script["engine"] == 2, (level, variant)
                assert [block["id"] for block in script["blocks"]] == ids, (level, variant)

    def test_the_sheet_sections_are_all_shown_by_a_card(self):
        """As secções da ficha são as de `SECTIONS` e cada uma é mostrada por um bloco de cartão."""
        for level, ids in SECTIONS.items():
            for variant in VARIANTS:
                assert [section["id"] for section in _sheet(level, variant)["sections"]] == ids, (level, variant)
                shown = {block["section"] for block in _script(level, variant)["blocks"]
                         if block["type"] == "card"}
                assert shown == set(ids), (level, variant)

    def test_the_step_ends_with_the_spoken_part_and_has_no_media(self):
        """
        O penúltimo bloco é a parte falada, a pasta do step só tem `.txt` e nenhum bloco refere
        áudio ou imagem.
        """
        for level in BLOCKS:
            for variant in VARIANTS:
                blocks = _script(level, variant)["blocks"]
                assert blocks[-2]["type"] == "spoken", (level, variant)
                folder = LESSON / level / variant / "unit_1" / STEP
                assert {path.suffix for path in folder.iterdir()} == {".txt"}, (level, variant)
                for block in blocks:
                    assert "audioFile" not in block and "image" not in block, (level, variant, block["id"])

    def test_the_first_exercise_comes_before_its_card(self):
        # O exercício resolve-se a ler a própria frase e o cartão agrupa-as: à frente dele, o
        # cartão daria a resposta.
        """
        O primeiro exercício de cada nível aparece antes do cartão que agrupa as suas expressões.
        """
        for level, first in (("B1", ("who_to", "card_greeting")), ("B2", ("break_off", "card_breaking"))):
            for variant in VARIANTS:
                ids = [block["id"] for block in _script(level, variant)["blocks"]]
                assert ids.index(first[0]) < ids.index(first[1]), (level, variant)


class ExcerptOrderTests:
    """O exercício de ordenar excertos: a ordem impressa e a cobertura das posições."""
    def test_the_excerpts_are_never_printed_in_the_right_order(self):
        # Impressos pela ordem certa, bastava aceitar a lista como está para acertar.
        """As posições certas das perguntas não estão por ordem crescente."""
        for level, name in (("B1", "ending_order.txt"), ("B2", "order_the_call.txt")):
            for variant in VARIANTS:
                content = _exercise(level, variant, name)[1]
                positions = [int(question["answer"]) for question in content["questions"]]
                assert positions != sorted(positions), (level, variant, positions)

    def test_every_excerpt_has_a_place_and_only_the_given_one_has_none_to_find(self):
        """
        As posições das perguntas mais a do excerto dado cobrem 1 até ao número de excertos, e o
        excerto dado não está entre as perguntas.
        """
        for level, name in (("B1", "ending_order.txt"), ("B2", "order_the_call.txt")):
            for variant in VARIANTS:
                content = _exercise(level, variant, name)[1]
                positions = sorted([int(question["answer"]) for question in content["questions"]]
                                   + [content["given"]["position"]])
                assert positions == list(range(1, len(content["excerpts"]) + 1)), (level, variant)
                numbers = {question["number"] for question in content["questions"]}
                assert content["given"]["number"] not in numbers, (level, variant)


class SpokenPartTests:
    """A parte falada do step: a situação, as expressões-alvo e a conversa modelo."""
    def test_the_spoken_part_is_a_situation_the_practice_does_not_use(self):
        """
        O exercício é do tipo `spoken_roleplay` e a sua situação difere de todas as do Practice do
        mesmo nível e edição, com menos de 70% das palavras em comum.
        """
        for level in BLOCKS:
            for variant in VARIANTS:
                exercise_type, content = _exercise(level, variant, "spoken.txt")
                assert exercise_type == "spoken_roleplay", (level, variant)
                mine = _norm(content["situation"])
                for path in sorted(PRACTICE.glob(f"my_speaking/{level}/{variant}/unit_1/*spoken*.txt")):
                    theirs = _norm(read_exercise_file(path, set(PARSERS))[1]["situation"])
                    assert mine != theirs, (level, variant, path.name)
                    shared = set(mine.split()) & set(theirs.split())
                    assert len(shared) < len(set(mine.split())) * 0.7, (level, variant, path.name)

    def test_every_target_of_a_phase_is_in_the_box_and_used_once(self):
        """Os alvos pedidos nas fases estão todos na lista de alvos e nenhum se repete."""
        for level in BLOCKS:
            for variant in VARIANTS:
                content = _exercise(level, variant, "spoken.txt")[1]
                targets = content["targets"]
                used = [target for phase in content["phases"] for target in phase["targets"]]
                assert set(used) <= set(targets), (level, variant)
                assert len(used) == len(set(used)), (level, variant)

    def test_the_model_conversation_shows_the_targets(self):
        """Cada alvo aparece no texto da conversa modelo."""
        for level in BLOCKS:
            for variant in VARIANTS:
                content = _exercise(level, variant, "spoken.txt")[1]
                model = _norm(" ".join(line["text"] for line in content["model"]))
                for target in content["targets"]:
                    assert _norm(target) in model, (level, variant, target)


class SpeakingExerciseTests:
    """Os exercícios do step, tirando a parte falada: letras de resposta e pistas."""
    def test_no_exercise_has_the_same_answer_letter_everywhere(self):
        """
        Num exercício de resposta por letra com mais de duas perguntas, a resposta não é sempre a
        mesma letra.
        """
        for level in BLOCKS:
            for variant in VARIANTS:
                for path in sorted((LESSON / level / variant / "unit_1" / STEP).glob("*.txt")):
                    exercise_type, content = read_exercise_file(path, set(PARSERS))
                    if exercise_type == "spoken_roleplay":
                        continue
                    answers = [question["answer"] for question in content.get("questions") or []]
                    if len(answers) > 2 and all(isinstance(a, str) and len(a) == 1 for a in answers):
                        assert len(set(answers)) > 1, path

    def test_every_question_has_a_clue(self):
        """Todas as perguntas dos exercícios que não são `spoken_roleplay` têm pista."""
        for level in BLOCKS:
            for variant in VARIANTS:
                for path in sorted((LESSON / level / variant / "unit_1" / STEP).glob("*.txt")):
                    exercise_type, content = read_exercise_file(path, set(PARSERS))
                    if exercise_type == "spoken_roleplay":
                        continue
                    for question in content.get("questions") or []:
                        assert question.get("clue"), (path, question["number"])


class SpeakingNoOverlapTests:
    """Sobreposição dos enunciados do step com os do Practice e os do Progress Check."""
    def test_no_exercise_item_is_a_practice_or_progress_check_item(self):
        """
        Nenhum enunciado do step, entre os de cinco ou mais palavras, coincide com um enunciado do
        Practice ou do Progress Check do mesmo nível e edição.
        """
        for level in BLOCKS:
            for variant in VARIANTS:
                others: set[str] = set()
                for path in sorted(PRACTICE.glob(f"my_*/{level}/{variant}/unit_1/**/*.txt")):
                    content = read_exercise_file(path, set(PARSERS))[1]
                    others |= {_norm(q["stem"]) for q in content.get("questions") or [] if q.get("stem")}
                for path in sorted((PC / level / variant).rglob("*.txt")):
                    for line in path.read_text(encoding="utf-8").split("\n"):
                        match = re.match(r"^\d+:\s*(.+)$", line)
                        if match:
                            others.add(_norm(match.group(1)))
                others = {sentence for sentence in others if len(sentence.split()) >= 5}
                for path in sorted((LESSON / level / variant / "unit_1" / STEP).glob("*.txt")):
                    exercise_type, content = read_exercise_file(path, set(PARSERS))
                    if exercise_type == "spoken_roleplay":
                        continue
                    for question in content.get("questions") or []:
                        if question.get("stem"):
                            assert _norm(question["stem"]) not in others, (path, question["number"])
