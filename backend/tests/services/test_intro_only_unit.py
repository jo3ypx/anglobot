"""
tests/services/test_intro_only_unit.py

A unidade só com a Introduction e as duas feature flags que abrem o Progress
Check e o Exame para demonstração.

Cobre três coisas:
  - as regras que decidem se uma unidade é só Introduction e se está em
    construção (selectors/curriculum/curriculum.py), e o que vem a seguir ao
    último step (services/lesson/script/completion.py);
  - as fixtures das unidades marcadas como só Introduction: a marca no
    _unit.json, a presença de um único guião e o texto de fecho;
  - as duas flags: existirem, estarem atrás do interruptor geral e a descrição
    dizer que não gravam progresso.

Corre sem base de dados: as regras recebem um objecto mínimo com os campos que
leem, e as fixtures são lidas do disco.
"""
from __future__ import annotations

import json
from pathlib import Path

from api.selectors.curriculum.curriculum import LESSON_STEPS, unit_is_intro_only, unit_under_construction
from api.selectors.system.feature_flags import GUARDED_BY_MASTER_SWITCH, KNOWN_FLAGS
from api.services.lesson.script.completion import next_step_id

# A raiz das fixtures das lições.
FIXTURES = Path(__file__).resolve().parents[2] / "api" / "fixtures" / "dashboard" / "roadmap" / "lesson"
# Os níveis e as variantes percorridos nas verificações às fixtures.
LEVELS = ("A1", "A2", "B1", "B2", "C1", "C2")
VARIANTS = ("uk", "us")


class _Unit:
    """CurriculumUnit só com o que estas regras leem."""

    def __init__(self, data: dict, code: str = "X_U2"):
        """Guarda os dados e o código da unidade."""
        self.data = data
        self.code = code


class IntroOnlyRuleTests:
    """As regras da unidade só com a Introduction."""
    def test_a_unit_is_intro_only_only_with_the_flag_and_the_introduction(self):
        """
        Uma unidade só é considerada só Introduction se tiver a marca no _unit.json e a Introduction escrita;
        faltando qualquer das duas, não é.
        """
        assert unit_is_intro_only(_Unit({"intro_only": True, "steps": ["lesson_intro"]}))
        # Sem a marca no _unit.json não é: uma unidade a meio da construção
        # continua a ser uma unidade em construção.
        assert not unit_is_intro_only(_Unit({"steps": ["lesson_intro"]}))
        # Com a marca mas sem a Introduction escrita não é: a pasta ainda está vazia.
        assert not unit_is_intro_only(_Unit({"intro_only": True, "steps": []}))

    def test_an_intro_only_unit_is_not_under_construction(self):
        """
        Uma unidade só Introduction não está em construção, mesmo sem Progress Check na edição.
        """
        unit = _Unit({"intro_only": True, "steps": ["lesson_intro"]})
        # Sem Progress Check nenhum na edição, e mesmo assim não está em construção.
        assert not unit_under_construction(unit=unit, variant="UK", pc_units=set())

    def test_a_normal_unit_without_the_steps_is_still_under_construction(self):
        """
        Uma unidade sem a marca e sem os steps todos continua em construção, mesmo com Progress Check.
        """
        unit = _Unit({"steps": ["lesson_intro"]})
        assert unit_under_construction(unit=unit, variant="UK", pc_units={"X_U2"})

    def test_a_complete_unit_without_progress_check_is_still_under_construction(self):
        """
        Uma unidade com todos os steps mas sem Progress Check na edição está em construção; com Progress Check,
        deixa de estar.
        """
        unit = _Unit({"steps": list(LESSON_STEPS)})
        assert unit_under_construction(unit=unit, variant="UK", pc_units=set())
        assert not unit_under_construction(unit=unit, variant="UK", pc_units={"X_U2"})

    def test_nothing_comes_after_the_introduction_of_an_intro_only_unit(self):
        # Numa unidade normal, depois do último step vem o Progress Check.
        """
        Numa unidade normal, depois do último step vem o Progress Check; numa unidade só Introduction não vem
        step nenhum, e depois de um step que não é da unidade também não.
        """
        assert next_step_id(steps=["lesson_intro"], step="lesson_intro", under_construction=False) == "progress_check"
        # Numa unidade só Introduction não vem nada: a seguir é o exame do nível.
        assert next_step_id(steps=["lesson_intro"], step="lesson_intro", under_construction=False,
                            intro_only=True) is None
        # Um step que não é da unidade também não vem nada: sem saber onde ele
        # fica na ordem, o "progress_check" mandaria o aluno para o fim de uma
        # unidade que não percorreu.
        assert next_step_id(steps=["lesson_intro", "vocabulary"], step="writing",
                            under_construction=False) is None


class IntroOnlyFixtureTests:
    """A marca de só Introduction nas fixtures das unidades."""
    def test_every_unit_2_is_marked_as_intro_only_and_has_only_the_introduction(self):
        """
        As doze unidades 2 em disco (seis níveis × duas edições) têm a marca no _unit.json e um único guião,
        o da Introduction.
        """
        seen = 0
        for level in LEVELS:
            for variant in VARIANTS:
                unit_dir = FIXTURES / level / variant / "unit_2"
                if not unit_dir.is_dir():
                    continue
                seen += 1
                metadata = json.loads((unit_dir / "_unit.json").read_text(encoding="utf-8"))
                assert metadata.get("intro_only") is True, (level, variant)
                scripts = {path.stem for path in unit_dir.glob("*.json") if path.name != "_unit.json"}
                assert scripts == {"lesson_intro"}, (level, variant, sorted(scripts))
        assert seen == 12

    def test_no_unit_1_is_marked_as_intro_only(self):
        """Nenhuma unidade 1 está marcada como só Introduction."""
        for level in LEVELS:
            for variant in VARIANTS:
                metadata = json.loads((FIXTURES / level / variant / "unit_1" / "_unit.json")
                                      .read_text(encoding="utf-8"))
                assert not metadata.get("intro_only"), (level, variant)


class DemoFlagTests:
    """As duas flags que abrem o Progress Check e o Exame para demonstração."""
    def test_the_two_flags_exist_and_are_behind_the_master_switch(self):
        """
        As duas flags são conhecidas e estão na lista das que só ligam com o interruptor geral autorizado.
        """
        for key in ("progress_check_unlocked", "level_exam_unlocked"):
            assert key in KNOWN_FLAGS, key
            # Passam por cima da ordem do percurso, por isso nunca contam em
            # produção real (settings.EXAM_GUARD_TOGGLE_ALLOWED).
            assert key in GUARDED_BY_MASTER_SWITCH, key

    def test_the_description_says_that_progress_is_not_recorded(self):
        """
        A descrição da flag do Progress Check diz que passar o teste com ela ligada não conclui a unidade.
        """
        text = KNOWN_FLAGS["progress_check_unlocked"].lower()
        assert "não conclui a unidade" in text or "nao conclui a unidade" in text

    def test_the_level_exam_description_says_the_same_about_the_level(self):
        # As duas flags abrem a mesma porta e têm de prometer o mesmo: uma
        # descrição que não fale da certificação deixa quem a liga a pensar
        # que o percurso fica como está.
        """
        A descrição da flag do Exame de Nível diz que passar com ela ligada não certifica o nível.
        """
        text = KNOWN_FLAGS["level_exam_unlocked"].lower()
        assert "não certifica o nível" in text or "nao certifica o nivel" in text
        assert "demonstração" in text or "demonstracao" in text


class IntroOnlyIntroductionTextTests:
    """
    O texto da Introduction de uma unidade só Introduction: o fecho nomeia o
    exame do nível e nenhuma fala promete partes da unidade que não existem.
    """

    PROMISES = ("By the end of this unit", "Let's start with", "In the next part", "next lesson",
                "Vocabulary lesson", "Grammar lesson")

    def _intro_only_introductions(self, levels):
        """
        Para cada unidade marcada como só Introduction nos níveis dados, o nível, a pasta e o guião da
        Introduction.
        """
        for level in levels:
            for variant in ("uk", "us"):
                for unit_dir in sorted((FIXTURES / level / variant).glob("unit_*")):
                    unit = json.loads((unit_dir / "_unit.json").read_text(encoding="utf-8"))
                    if unit.get("intro_only"):
                        yield level, unit_dir, json.loads((unit_dir / "lesson_intro.json").read_text(encoding="utf-8"))

    def test_the_end_of_an_intro_only_introduction_names_the_level_exam(self):
        """
        O último bloco de cada uma das doze Introductions é o resumo e nomeia o exame do nível e o roadmap.
        """
        seen = 0
        for level, unit_dir, script in self._intro_only_introductions(LEVELS):
            seen += 1
            end = script["blocks"][-1]
            assert end["type"] == "summary", unit_dir
            assert f"**{level} Level Exam**" in end["text"], (unit_dir, end["text"])
            assert "roadmap" in end["text"], unit_dir
        assert seen == 12  # A1, A2, B1, B2, C1 e C2, uk e us

    def test_no_line_promises_a_part_of_the_unit_that_does_not_exist(self):
        """Nenhuma fala destas Introductions anuncia lições ou partes da unidade que não existem."""
        for level, unit_dir, script in self._intro_only_introductions(LEVELS):
            for block in script["blocks"]:
                for promise in self.PROMISES:
                    assert promise not in (block.get("text") or ""), (unit_dir, block["id"], promise)

