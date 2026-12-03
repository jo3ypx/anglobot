"""
tests/services/test_lesson_listening_b1_b2.py

O step Listening da Unit 1 do B1 e do B2, nas duas edições.

Cobre a forma do step (os blocos aprovados, os dois áudios de cada nível e os
seus nomes, as reproduções contadas, o transcrito depois dos exercícios do seu
áudio e sem os rótulos do audioscript), a qualidade dos exercícios, o que
distingue cada edição e a ausência de frases repetidas do Practice ou do
Progress Check.

Lê os ficheiros directamente, sem base de dados.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from api.management.commands.load_practice_exercises import PARSERS, read_exercise_file

# As raízes das fixtures que este ficheiro compara entre si.
FIXTURES = Path(__file__).resolve().parents[2] / "api" / "fixtures" / "dashboard"
LESSON = FIXTURES / "roadmap" / "lesson"
PRACTICE = FIXTURES / "practice"
PC = FIXTURES / "roadmap" / "progress_check"
# As duas edições do curso e o step coberto aqui.
VARIANTS = ("uk", "us")
STEP = "listening"

# Os blocos aprovados do step, por nível e pela ordem em que aparecem.
BLOCKS = {
    "B1": ["welcome", "topics", "not_enjoying", "script_1", "bridge", "speakers",
           "happy", "script_2", "like_who", "end"],
    "B2": ["welcome", "about_her", "true_false", "script_1", "bridge", "main_point",
           "notes", "script_2", "would_you", "end"],
}


def _script(level: str, variant: str) -> dict:
    """O guião do step Listening da unidade 1 deste nível e edição."""
    return json.loads((LESSON / level / variant / "unit_1" / f"{STEP}.json").read_text(encoding="utf-8"))


def _exercise(level: str, variant: str, name: str) -> dict:
    """O conteúdo de um exercício da pasta do step, lido pelo leitor do banco."""
    return read_exercise_file(LESSON / level / variant / "unit_1" / STEP / name, set(PARSERS))[1]


def _card_text(block: dict) -> str:
    """Todo o texto de um cartão: os blocos de texto e as falas dos diálogos, uma por linha."""
    out = []
    for piece in block.get("blocks") or []:
        if piece["type"] == "text":
            out.append(piece["text"])
        elif piece["type"] == "dialogue":
            out.extend(f"{line['speaker']}: {line['text']}" for line in piece["lines"])
    return "\n".join(out)


def _norm(text: str) -> str:
    """
    O texto em minúsculas, sem formatação, sem pontuação e com um só espaço entre palavras, para comparar
    frases vindas de sítios diferentes.
    """
    text = re.sub(r"[*_]+", "", str(text).replace("\u2019", "'").lower())
    return re.sub(r"[^a-z0-9' ]+", " ", re.sub(r"\s+", " ", text)).strip()


class ListeningShapeTests:
    """A forma do step."""
    def test_the_blocks_are_the_approved_ones(self):
        """Cada guião é do motor e tem exactamente os blocos aprovados, pela ordem aprovada."""
        for level, ids in BLOCKS.items():
            for variant in VARIANTS:
                script = _script(level, variant)
                assert script["engine"] == 2, (level, variant)
                assert [block["id"] for block in script["blocks"]] == ids, (level, variant)

    def test_the_two_audio_files_exist_and_are_the_ones_used(self):
        """
        A pasta de cada step tem dois ficheiros de áudio, e são exactamente os dois que o guião usa.
        """
        for level in BLOCKS:
            for variant in VARIANTS:
                folder = LESSON / level / variant / "unit_1" / STEP
                files = {path.name for path in folder.glob("*.mp3")}
                assert len(files) == 2, (level, variant, files)
                used = {block["audioFile"] for block in _script(level, variant)["blocks"]
                        if block.get("audioFile")}
                assert used == files, (level, variant, used)

    def test_the_audio_files_are_named_like_the_a1_and_a2_ones(self):
        # O ficheiro tem o nome do que se ouve, igual nas duas edições, e não
        # um nome montado a partir do nível, da unidade e do step.
        """
        Os áudios têm o nome do que se ouve, iguais nas duas edições e pela ordem em que aparecem, e nenhum
        guião refere os nomes montados a partir do nível e do step.
        """
        names = {"B1": ["party.mp3", "four_people.mp3"], "B2": ["amelia_and_chloe.mp3", "challenge_podcast.mp3"]}
        for level in BLOCKS:
            for variant in VARIANTS:
                script = _script(level, variant)
                used = list(dict.fromkeys(block["audioFile"] for block in script["blocks"] if block.get("audioFile")))
                assert used == names[level], (level, variant, used)
                assert "_u1_listening" not in json.dumps(script), (level, variant)

    def test_the_detail_exercises_count_the_plays(self):
        """Todos os exercícios indicam o áudio a que pertencem e limitam-no a três reproduções."""
        for level in BLOCKS:
            for variant in VARIANTS:
                for block in _script(level, variant)["blocks"]:
                    if block["type"] != "exercise":
                        continue
                    assert block.get("audioFile"), (level, variant, block["id"])
                    assert block.get("plays") == 3, (level, variant, block["id"])

    def test_the_transcript_comes_after_the_exercises_of_its_audio(self):
        # O transcrito entregaria as respostas se viesse antes dos exercícios
        # sobre esse áudio.
        """Depois do cartão com o transcrito de um áudio já não há exercícios sobre esse áudio."""
        for level in BLOCKS:
            for variant in VARIANTS:
                blocks = _script(level, variant)["blocks"]
                for position, block in enumerate(blocks):
                    if block["type"] != "card":
                        continue
                    audio = block["audioFile"]
                    later = [b for b in blocks[position + 1:]
                             if b["type"] == "exercise" and b.get("audioFile") == audio]
                    assert not later, (level, variant, block["id"])

    def test_the_transcript_has_no_audioscript_labels(self):
        # O audioscript do livro rotula cada falante com o tema dele, entre
        # parênteses a seguir ao nome — e esse tema é a resposta do exercício
        # de associação.
        """
        O transcrito não traz os rótulos que o livro põe a seguir ao nome de cada falante, porque esses são a
        resposta do exercício de associação.
        """
        for level in BLOCKS:
            for variant in VARIANTS:
                for block in _script(level, variant)["blocks"]:
                    if block["type"] == "card":
                        text = _card_text(block)
                        assert "(" not in text.split(":")[0], (level, variant, block["id"])
                        assert "relationships and texts)" not in text, (level, variant)


class ListeningExerciseTests:
    """Os exercícios do step."""
    def test_no_exercise_has_the_same_answer_letter_everywhere(self):
        """
        Num exercício de letras com mais de dois itens, a resposta certa não sai sempre na mesma letra.
        """
        for level in BLOCKS:
            for variant in VARIANTS:
                for path in sorted((LESSON / level / variant / "unit_1" / STEP).glob("*.txt")):
                    content = read_exercise_file(path, set(PARSERS))[1]
                    answers = [question["answer"] for question in content["questions"]]
                    if len(answers) > 2 and all(isinstance(a, str) and len(a) == 1 for a in answers):
                        assert len(set(answers)) > 1, path

    def test_every_question_has_a_clue(self):
        """Todas as perguntas dos exercícios têm pista."""
        for level in BLOCKS:
            for variant in VARIANTS:
                for path in sorted((LESSON / level / variant / "unit_1" / STEP).glob("*.txt")):
                    content = read_exercise_file(path, set(PARSERS))[1]
                    for question in content["questions"]:
                        assert question.get("clue"), (path, question["number"])

    def test_the_notes_box_has_two_words_that_are_not_needed(self):
        """
        A caixa de palavras do exercício de notas do B2 tem duas palavras a mais do que as respostas, para a
        escolha não sair por eliminação.
        """
        for variant in VARIANTS:
            content = _exercise("B2", variant, "notes.txt")
            box = set(content["box"])
            used = {question["answer"] for question in content["questions"]}
            assert len(box - used) == 2, variant


class ListeningEditionTests:
    """O que distingue as duas edições."""
    def test_each_edition_uses_the_topics_of_its_own_book(self):
        """O exercício dos falantes traz os temas do livro de cada edição, e não os da outra."""
        uk = json.dumps(_exercise("B1", "uk", "speakers.txt"), ensure_ascii=False)
        us = json.dumps(_exercise("B1", "us", "speakers.txt"), ensure_ascii=False)
        assert "Facebook" in uk and "blogs, calls and writing" in uk
        assert "Instagram" in us and "blogs and emails" in us
        assert "Facebook" not in us

    def test_the_transcripts_follow_each_edition(self):
        """Os transcritos seguem o vocabulário e a grafia da sua edição."""
        uk = _card_text([b for b in _script("B1", "uk")["blocks"] if b["id"] == "script_1"][0])
        us = _card_text([b for b in _script("B1", "us")["blocks"] if b["id"] == "script_1"][0])
        assert "at university together" in uk and "neighbour" in uk
        assert "at college together" in us and "neighbor" in us


class ListeningNoOverlapTests:
    """A separação entre a lição, o Practice e o Progress Check."""
    def test_no_exercise_sentence_is_a_practice_or_progress_check_sentence(self):
        """
        Nenhum enunciado do step, com cinco palavras ou mais, é também um enunciado do Practice ou do Progress
        Check do mesmo nível e edição.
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
                    content = read_exercise_file(path, set(PARSERS))[1]
                    for question in content.get("questions") or []:
                        if question.get("stem"):
                            assert _norm(question["stem"]) not in others, (path, question["number"])
