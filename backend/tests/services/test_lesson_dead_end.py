"""
tests/services/test_lesson_dead_end.py — nenhum step de lição prende o aluno.

A vistoria de conteúdo percorre os guiões com as respostas **certas**.
Aqui percorre-se o caminho contrário, que é o que acontece a um aluno com
dificuldades: **tudo errado**, duas vezes em cada exercício e em cada momento
aberto. O step tem de chegar ao `summary` à mesma.

O que isto apanha, e que mais nada apanha:
  - um exercício cuja 2.ª correcção não fica final e deixa o aluno a repetir;
  - um momento aberto cujo `check` nunca aceita nada e nunca desiste;
  - uma pergunta sem resposta certa nas opções (a correcção erra as duas vezes
    e o bloco não fecha).

Corre sem base de dados: só o loader dos exercícios e o motor.
"""
from __future__ import annotations

import json
from pathlib import Path

from api.management.commands.load_practice_exercises import PARSERS, read_exercise_file
from api.services.lesson.script import engine
from api.services.lesson.script.script_format import validate_and_resolve
from api.services.lesson.script.sheets import validate_sheet
from api.services.practice.bank_grading import GRADABLE_TYPES

# A raiz das fixtures das lições.
LESSON_ROOT = (Path(__file__).resolve().parents[2]
               / "api" / "fixtures" / "dashboard" / "roadmap" / "lesson")
# Uma resposta que não é a certa em lado nenhum: o aluno que escreve qualquer
# coisa, ou que carrega na opção errada.
WRONG = "zzz"
MAX_BLOCK_TURNS = 200


class Speaker:
    """O modelo, calado: nada do que ele diz muda o percurso."""

    variant = "UK"

    def react(self, **kwargs):
        """Reacção fixa do modelo a uma resposta aberta."""
        return "OK."

    def answer(self, **kwargs):
        """Resposta fixa do modelo a uma pergunta do aluno."""
        return "An answer."

    def to_english(self, **kwargs):
        """Tradução fixa para inglês do que o aluno escreveu na sua língua."""
        return "At work."

    def spoken_turn(self, **kwargs):
        """Turno falado fixo: fica na mesma fase, sem alvos ditos e sem falha do modelo."""
        return {"reply": "Hi!", "phase": kwargs["phase"], "next_phase": None, "said": [], "model_failed": False}

    def spoken_summary(self, content, transcripts):
        """Resumo do roleplay falado pela função real, sem correcção do modelo."""
        from api.services.practice.spoken_roleplay import spoken_roleplay_summary

        return spoken_roleplay_summary(content=content, transcripts=transcripts, clear=None)

    def writing_feedback(self, content, answer, stage):
        """
        Feedback de escrita com o modelo em falha, para o motor ter de seguir pelo caminho sem modelo.
        """
        return {"stage": stage, "criteria": [], "notes": [], "improvements": [], "strength": None,
                "possible_answer": None, "model_failed": True, "word_count": 1, "word_count_target": ""}


def _scripts():
    """Todos os guiões do motor novo, resolvidos, com o seu nome."""
    for unit_dir in sorted(LESSON_ROOT.glob("*/*/unit_*")):
        sheets = {}
        for path in sorted((unit_dir / "_sheets").glob("*.json")):
            sheets[path.stem] = validate_sheet(json.loads(path.read_text(encoding="utf-8")))
        for path in sorted(unit_dir.glob("*.json")):
            if path.name == "_unit.json":
                continue
            raw = json.loads(path.read_text(encoding="utf-8"))
            if raw.get("engine") != 2:
                continue
            label = "/".join(path.relative_to(LESSON_ROOT).parts)
            yield label, validate_and_resolve(
                raw,
                step_dir=unit_dir / path.stem,
                sheets=sheets,
                read_exercise=lambda p: read_exercise_file(p, set(PARSERS)),
                gradable_types=GRADABLE_TYPES,
            )


def _wrong_answers(block: dict) -> dict[str, str]:
    """Uma resposta errada para cada pergunta: outra letra, ou texto que não é resposta."""
    answers = {}
    for question in block["content"].get("questions") or []:
        options = question.get("options") or {}
        right = str(question.get("answer", ""))
        other = next((letter for letter in options if letter != right), None)
        answers[str(question["number"])] = other if other else WRONG
    return answers


class NoDeadEndTests:
    """Nenhum step prende o aluno quando ele erra tudo."""
    def test_every_step_ends_with_everything_wrong(self):
        """
        Percorre todos os guiões a responder sempre errado e exige que cada step chegue ao resumo: cada
        exercício fica final à segunda correcção, cada momento aberto desiste ao fim de duas tentativas e
        nenhum bloco volta a pedir a mesma resposta uma terceira vez.
        """
        walked = 0
        for label, script in _scripts():
            state = engine.new_state()
            speaker = Speaker()
            engine.start(script, state)
            for _ in range(MAX_BLOCK_TURNS):
                if state["done"]:
                    break
                block = script["blocks"][state["position"]]
                waiting = state["waiting"]
                if waiting in ("card", "recording"):
                    engine.continue_block(script, state, block["id"])
                elif waiting == "exercise":
                    answers = _wrong_answers(block)
                    first, _ = engine.grade(script, state, block["id"], answers, "first")
                    if not first["final"]:
                        second, _ = engine.grade(script, state, block["id"], answers, "retry")
                        assert second["final"], f"{label}: {block['id']} não fecha à 2.ª correcção"
                    engine.continue_block(script, state, block["id"])
                elif waiting == "open":
                    engine.answer_open(script, state, block["id"], WRONG, speaker)
                    if state["waiting"] == "open" and state["position"] == script["blocks"].index(block):
                        engine.answer_open(script, state, block["id"], WRONG, speaker)
                    assert state["waiting"] != "open" or script["blocks"][state["position"]] is not block, (
                        f"{label}: {block['id']} pede a resposta uma 3.ª vez")
                elif waiting == "spoken":
                    phases = {phase["number"]: WRONG for phase in block["content"]["phases"]}
                    engine.spoken_finish(script, state, block["id"], phases, speaker)
                    engine.continue_block(script, state, block["id"])
                elif waiting == "writing":
                    engine.writing_feedback(script, state, block["id"], WRONG, "first", speaker)
                    engine.continue_block(script, state, block["id"])
                else:
                    raise AssertionError(f"{label}: preso em {waiting!r} ({block['id']})")
            assert state["done"], f"{label}: não chegou ao fim a errar tudo"
            walked += 1
        assert walked >= 40, walked

    def test_a_wrong_answer_never_shows_the_answer_in_the_event(self):
        """A 1.ª correcção errada não pode revelar a resposta no evento do bloco."""
        for label, script in _scripts():
            state = engine.new_state()
            engine.start(script, state)
            for _ in range(MAX_BLOCK_TURNS):
                if state["done"]:
                    break
                block = script["blocks"][state["position"]]
                waiting = state["waiting"]
                if waiting == "exercise":
                    engine.grade(script, state, block["id"], _wrong_answers(block), "first")
                    for event in state["events"]:
                        if event["kind"] != "exercise" or event["block_id"] != block["id"]:
                            continue
                        questions = event["content"].get("questions") or []
                        assert not any("answer" in q or "accepted" in q for q in questions), (
                            f"{label}: {block['id']} revela a resposta depois de uma tentativa errada")
                    if not state["final"].get(block["id"]):
                        engine.grade(script, state, block["id"], _wrong_answers(block), "retry")
                    engine.continue_block(script, state, block["id"])
                elif waiting == "open":
                    engine.answer_open(script, state, block["id"], WRONG, Speaker())
                elif waiting in ("card", "recording"):
                    engine.continue_block(script, state, block["id"])
                elif waiting == "spoken":
                    phases = {phase["number"]: WRONG for phase in block["content"]["phases"]}
                    engine.spoken_finish(script, state, block["id"], phases, Speaker())
                    engine.continue_block(script, state, block["id"])
                elif waiting == "writing":
                    engine.writing_feedback(script, state, block["id"], WRONG, "first", Speaker())
                    engine.continue_block(script, state, block["id"])
                else:
                    break
