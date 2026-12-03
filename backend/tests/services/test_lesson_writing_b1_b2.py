"""
tests/services/test_lesson_writing_b1_b2.py

O step Writing da Unit 1 do B1 e do B2, o último da unidade, nas duas edições.

Cobre a forma do step (os blocos aprovados, a tarefa de escrita no fim, o texto
modelo ao lado dela), a separação face ao Progress Check e ao Practice (nenhuma
frase e nenhuma tarefa repetida), a qualidade dos exercícios e o que distingue
cada edição.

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
EXAM = FIXTURES / "roadmap" / "level_exam"
# As duas edições do curso e o step coberto aqui.
VARIANTS = ("uk", "us")
STEP = "writing"

# Os blocos aprovados do step, por nível e pela ordem em que aparecem.
BLOCKS = {
    "B1": ["welcome", "who_to", "subjects", "mistakes_kind", "card_correcting", "correct_them", "my_email",
           "end"],
    "B2": ["welcome", "true_false", "structure", "linking", "comment_adverbs", "card_organising",
           "my_article", "end"],
}


def _script(level: str, variant: str) -> dict:
    """O guião do step Writing da unidade 1 deste nível e edição."""
    return json.loads((LESSON / level / variant / "unit_1" / f"{STEP}.json").read_text(encoding="utf-8"))


def _exercise(level: str, variant: str, name: str):
    """O tipo e o conteúdo de um exercício da pasta do step, lidos pelo leitor do banco."""
    return read_exercise_file(LESSON / level / variant / "unit_1" / STEP / name, set(PARSERS))


def _norm(text: str) -> str:
    """
    O texto em minúsculas, sem formatação, sem pontuação e com um só espaço entre palavras, para comparar
    frases vindas de sítios diferentes.
    """
    text = re.sub(r"[*_]+", "", str(text).replace("\u2019", "'").lower())
    return re.sub(r"[^a-z0-9' ]+", " ", re.sub(r"\s+", " ", text)).strip()


def _my_sentences(level: str, variant: str) -> list[str]:
    """As frases que a lição pede ao aluno para ler ou corrigir."""
    out = []
    for path in sorted((LESSON / level / variant / "unit_1" / STEP).glob("*.txt")):
        exercise_type, content = read_exercise_file(path, set(PARSERS))
        if exercise_type == "guided_writing":
            continue
        for question in content.get("questions") or []:
            for key in ("stem", "sentence"):
                if question.get(key):
                    out.append(_norm(question[key]))
    return out


class WritingShapeTests:
    """A forma do step."""
    def test_the_blocks_are_the_approved_ones(self):
        """Cada guião é do motor e tem exactamente os blocos aprovados, pela ordem aprovada."""
        for level, ids in BLOCKS.items():
            for variant in VARIANTS:
                script = _script(level, variant)
                assert script["engine"] == 2, (level, variant)
                assert [block["id"] for block in script["blocks"]] == ids, (level, variant)

    def test_the_step_ends_with_the_writing_task_and_has_no_media(self):
        """
        O penúltimo bloco é a tarefa de escrita, e a pasta do step só tem ficheiros de exercício: este step
        não usa áudio nem imagens.
        """
        for level in BLOCKS:
            for variant in VARIANTS:
                blocks = _script(level, variant)["blocks"]
                assert blocks[-2]["type"] == "writing", (level, variant)
                folder = LESSON / level / variant / "unit_1" / STEP
                assert {path.suffix for path in folder.iterdir()} == {".txt"}, (level, variant)

    def test_the_model_text_is_beside_the_task(self):
        """
        A tarefa de escrita traz ao lado um texto modelo com mais de sessenta palavras, para o aluno ter o que
        seguir. O modelo é o `SOURCE_TEXT:` do ficheiro `guided_writing` que o bloco aponta.
        """
        for level in BLOCKS:
            for variant in VARIANTS:
                writing = [b for b in _script(level, variant)["blocks"] if b["type"] == "writing"][0]
                exercise_type, content = _exercise(level, variant, writing["file"])
                assert exercise_type == "guided_writing", (level, variant, exercise_type)
                source = content["source"]
                words = sum(len(str(section.get("text", "")).split()) for section in source["sections"])
                assert words > 60, (level, variant, words)


class NotTheProgressCheckTests:
    """A separação entre a lição, o Progress Check e o Practice."""
    def test_the_sentences_of_the_book_that_the_progress_check_uses_stay_out(self):
        # As frases do exercício de escrita do Progress Check do B1 vêm da
        # mesma página do livro, e por isso não podem entrar na lição.
        """
        Nenhuma frase que a lição do B1 pede para ler ou corrigir aparece no exercício de escrita do Progress
        Check do mesmo nível.
        """
        pc_sentences: set[str] = set()
        for variant in VARIANTS:
            for path in sorted((PC / "B1" / variant / "unit_1" / "writing").rglob("*.txt")):
                for line in path.read_text(encoding="utf-8").split("\n"):
                    match = re.match(r"^\d+:\s*(.+)$", line)
                    if match:
                        pc_sentences.add(_norm(match.group(1)))
            for sentence in _my_sentences("B1", variant):
                assert sentence not in pc_sentences, (variant, sentence)

    def test_no_lesson_sentence_is_a_practice_or_exam_sentence(self):
        """
        Nenhuma frase da lição, com cinco palavras ou mais, é também uma frase do Practice ou do exame do
        mesmo nível e edição.
        """
        for level in BLOCKS:
            for variant in VARIANTS:
                others: set[str] = set()
                for path in sorted(PRACTICE.glob(f"my_*/{level}/{variant}/unit_1/**/*.txt")):
                    content = read_exercise_file(path, set(PARSERS))[1]
                    for question in content.get("questions") or []:
                        for key in ("stem", "sentence"):
                            if question.get(key):
                                others.add(_norm(question[key]))
                for path in sorted((EXAM / level / variant).rglob("*.txt")):
                    for line in path.read_text(encoding="utf-8").split("\n"):
                        match = re.match(r"^\d+:\s*(.+)$", line)
                        if match:
                            others.add(_norm(match.group(1)))
                others = {sentence for sentence in others if len(sentence.split()) >= 5}
                for sentence in _my_sentences(level, variant):
                    assert sentence not in others, (level, variant, sentence)

    def test_the_writing_task_is_not_the_progress_check_task(self):
        """
        A tarefa de escrita da lição partilha menos de 60% das palavras com a do Progress Check: são tarefas
        diferentes, não a mesma reescrita.
        """
        for level, name in (("B1", "my_email.txt"), ("B2", "my_article.txt")):
            for variant in VARIANTS:
                mine = _norm(_exercise(level, variant, name)[1]["task"])
                for path in sorted((PC / level / variant / "unit_1" / "writing").rglob("*.txt")):
                    text = path.read_text(encoding="utf-8")
                    match = re.search(r"^TASK:\s*(.+)$", text, re.M)
                    if not match:
                        continue
                    theirs = _norm(match.group(1))
                    shared = set(mine.split()) & set(theirs.split())
                    assert len(shared) < len(set(mine.split())) * 0.6, (level, variant, path.name)


class WritingExerciseTests:
    """Os exercícios do step."""
    def test_every_correction_changes_the_sentence(self):
        """
        Em cada item do exercício de correcção, a resposta é diferente da frase dada: não há item já correcto.
        """
        for variant in VARIANTS:
            content = _exercise("B1", variant, "correct_them.txt")[1]
            for question in content["questions"]:
                # Comparadas sem normalizar: há um item em que a correcção só
                # muda maiúsculas para minúsculas.
                assert question["sentence"].strip() != question["answer"].strip(), (variant, question["number"])

    def test_no_exercise_has_the_same_answer_letter_everywhere(self):
        """
        Num exercício de letras com mais de dois itens, a resposta certa não sai sempre na mesma letra.
        """
        for level in BLOCKS:
            for variant in VARIANTS:
                for path in sorted((LESSON / level / variant / "unit_1" / STEP).glob("*.txt")):
                    exercise_type, content = read_exercise_file(path, set(PARSERS))
                    if exercise_type == "guided_writing":
                        continue
                    answers = [question["answer"] for question in content.get("questions") or []]
                    if len(answers) > 2 and all(isinstance(a, str) and len(a) == 1 for a in answers):
                        assert len(set(answers)) > 1, path

    def test_every_question_has_a_clue(self):
        """Todas as perguntas dos exercícios têm pista."""
        for level in BLOCKS:
            for variant in VARIANTS:
                for path in sorted((LESSON / level / variant / "unit_1" / STEP).glob("*.txt")):
                    exercise_type, content = read_exercise_file(path, set(PARSERS))
                    if exercise_type == "guided_writing":
                        continue
                    for question in content.get("questions") or []:
                        assert question.get("clue"), (path, question["number"])


class WritingEditionTests:
    """O que distingue as duas edições, e a unidade completa."""
    def test_each_edition_follows_its_own_book(self):
        """Cada edição traz os nomes e as palavras do seu livro, e não os da outra."""
        b1_uk = json.dumps(_script("B1", "uk"), ensure_ascii=False)
        b1_us = json.dumps(_script("B1", "us"), ensure_ascii=False)
        assert "Salamanca" in b1_uk and "Mexico City" not in b1_uk
        assert "Mexico City" in b1_us and "Salamanca" not in b1_us
        b2_uk = json.dumps(_script("B2", "uk"), ensure_ascii=False)
        b2_us = json.dumps(_script("B2", "us"), ensure_ascii=False)
        assert "smartphone" in b2_uk and "queue" in b2_uk and "realise" in b2_uk
        assert "cell phone" in b2_us and "stand in line" in b2_us and "realize" in b2_us

    def test_the_unit_is_complete_in_both_levels_and_editions(self):
        """
        Com este step, a unidade 1 fica com os sete guiões do motor nos dois níveis e nas duas edições.
        """
        steps = {"lesson_intro", "vocabulary", "grammar_in_context", "reading", "listening", "speaking",
                 "writing"}
        for level in BLOCKS:
            for variant in VARIANTS:
                unit = LESSON / level / variant / "unit_1"
                built = {path.stem for path in unit.glob("*.json")
                         if path.name != "_unit.json"
                         and json.loads(path.read_text(encoding="utf-8")).get("engine") == 2}
                assert built == steps, (level, variant, sorted(steps - built))
