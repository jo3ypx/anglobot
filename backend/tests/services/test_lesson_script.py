"""
tests/services/test_lesson_script.py

Motor das lições com guião (services/lesson/script/), sem BD e sem modelo:
países e nacionalidades, verificações dos momentos abertos, validação das
fichas e dos guiões, a máquina de estados (avançar, corrigir, responder,
perguntar, acções fora do momento) e as fixtures reais do A1 (UK e US), que
têm de ser válidas e nunca pôr respostas nos eventos que vão para o browser.
"""
import copy
import json
import re
import tempfile
from pathlib import Path

import pytest

from api.management.commands.load_practice_exercises import read_exercise_file
from api.services.lesson.script import engine
from api.services.lesson.script import derived
from api.services.lesson.script.countries import find_countries, find_country, find_nationality
from api.services.lesson.script.open_checks import check_open
from api.services.lesson.script.script_format import ScriptError, is_script, validate_and_resolve
from api.services.lesson.script.sheets import SheetError, validate_sheet
from api.services.practice.bank_grading import GRADABLE_TYPES

# A raiz das fixtures das lições.
LESSON = Path(__file__).resolve().parents[2] / "api" / "fixtures" / "dashboard" / "roadmap" / "lesson"

# Os tipos de exercício que o leitor aceita aqui: os corrigíveis mais a escrita guiada e a
# parte falada, que não são corrigidas automaticamente.
VALID_TYPES = GRADABLE_TYPES | {"guided_writing", "spoken_roleplay"}


def _read(path):
    """O par (tipo, conteúdo) de um ficheiro de exercício, lido pelo parser do loader."""
    return read_exercise_file(path, VALID_TYPES)


def _sheets(unit_dir: Path) -> dict:
    """As fichas de referência da unidade, já validadas, por nome de ficheiro."""
    return {
        f.stem: validate_sheet(json.loads(f.read_text(encoding="utf-8")))
        for f in sorted((unit_dir / "_sheets").glob("*.json"))
    }


def _script(level: str, variant: str, step: str, unit: str = "unit_1") -> dict:
    """O guião de um step, validado e com os cartões e exercícios resolvidos."""
    unit_dir = LESSON / level / variant / unit
    raw = json.loads((unit_dir / f"{step}.json").read_text(encoding="utf-8"))
    return validate_and_resolve(
        raw, step_dir=unit_dir / step, sheets=_sheets(unit_dir), read_exercise=_read, gradable_types=GRADABLE_TYPES,
    )


def _photos(script: dict) -> list[str]:
    """
    As fotografias que o guião mostra, pela ordem, venham de um bloco `picture`
    ou do `reference` de um exercício (onde ficam as que servem as perguntas: o
    `ReferenceSplit` põe-nas ao lado delas em vez de acima).
    """
    images = []
    for block in script["blocks"]:
        if block["type"] == "picture":
            images.append(block["image"])
        for piece in block.get("reference") or []:
            if piece.get("type") == "image":
                images.append(piece["image"])
    return images


class FakeSpeaker:
    """O modelo substituído: regista as chamadas e devolve textos fixos."""

    def __init__(self, answer="Here is an idea.", english="I'm from Portugal."):
        """Guarda os textos fixos a devolver e prepara a lista das chamadas recebidas."""
        self.reply = answer
        self.english = english
        self.calls = []

    def to_english(self, **kwargs):
        """Regista a chamada e devolve o texto fixo da tradução."""
        self.calls.append(("to_english", kwargs))
        return self.english

    def answer(self, **kwargs):
        """Regista a chamada e devolve o texto fixo da resposta."""
        self.calls.append(("answer", kwargs))
        return self.reply

    def spoken_turn(self, **kwargs):
        """Regista a chamada e devolve uma fala fixa do bot."""
        self.calls.append(("spoken_turn", kwargs))
        if kwargs["phase"] > 3:
            raise ValueError("no such phase")
        return {"reply": "Hello!", "phase": kwargs["phase"], "next_phase": None, "said": [], "model_failed": False}

    def spoken_summary(self, *, content, transcripts):
        """Regista a chamada e devolve um resumo fixo da parte falada."""
        from api.services.practice.spoken_roleplay import spoken_roleplay_summary

        return spoken_roleplay_summary(content=content, transcripts=transcripts, clear=None)

    def writing_feedback(self, **kwargs):
        """Regista a chamada e devolve um feedback de escrita fixo."""
        self.calls.append(("writing_feedback", kwargs))
        return {"stage": kwargs["stage"], "word_count": 5, "word_count_target": "", "notes": [], "criteria": [],
                "improvements": [], "strength": None, "possible_answer": None, "model_failed": False}


# Uma ficha de referência mínima, com uma secção de palavras e sílabas.
SHEET = {
    "title": "Test",
    "sections": [{"id": "words", "title": "Words", "blocks": [
        {"type": "words", "items": [{"text": "American", "syllables": "A|mer|i|can", "stress": 1}]},
    ]}],
}

# Um exercício mínimo de escolha múltipla, com duas perguntas sobre o artigo antes do país.
EXERCISE = {
    "topic": "Countries",
    "instructions": "Select.",
    "questions": [
        {"number": 1, "stem": "I'm from [[1]].", "options": {"A": "the Japan", "B": "Japan"}, "answer": "B",
         "clue": "No the."},
        {"number": 2, "stem": "We're from [[2]].", "options": {"A": "the UK", "B": "UK"}, "answer": "A",
         "clue": "The."},
    ],
}


def _mini_script():
    """Um guião mínimo com uma fala, um cartão, um exercício, um momento aberto e o resumo."""
    return {
        "engine": 2,
        "objective": "say countries.",
        "blocks": [
            {"id": "hi", "type": "say", "text": "Hello!"},
            {"id": "card", "type": "card", "text": "Look.", "card": {"sheet": "vocabulary", "section_id": "words",
                                                                     "title": "Words", "blocks": []}},
            {"id": "ex", "type": "exercise", "text": "Try.", "exercise_type": "gap_multiple_choice",
             "content": copy.deepcopy(EXERCISE)},
            {"id": "open", "type": "open", "text": "Where are you from?", "check": {"kind": "country",
                                                                                     "save_as": "country"}},
            {"id": "end", "type": "summary", "text": "Bye!"},
        ],
    }


class CountriesTests:
    """O reconhecimento de países e nacionalidades no texto do aluno."""
    def test_english_and_native_names(self):
        """Os nomes em inglês e na língua do aluno são reconhecidos e devolvidos em inglês."""
        assert find_country("I'm from Portugal.").country.name == "Portugal"
        match = find_country("Sou da Alemanha")
        assert match.country.name == "Germany" and not match.written_in_english
        assert find_country("I'm from the USA").country.nationality == "American"
        assert find_country("España").country.name == "Spain"

    def test_pronoun_us_is_not_a_country(self):
        """O pronome *us* não é tomado pelo nome do país."""
        assert find_country("Tell us more") is None
        assert find_country("US").country.name == "the United States"

    def test_nationality(self):
        """A nacionalidade é reconhecida a partir do texto."""
        assert find_nationality("She's south korean").name == "South Korea"
        assert find_nationality("nothing here") is None


class OpenCheckTests:
    """As verificações dos momentos abertos: país, nacionalidade e frase."""
    def test_country_in_english_is_accepted_with_a_reaction(self):
        """Um país escrito em inglês é aceite e o bot reage."""
        result = check_open({"kind": "country", "save_as": "country"}, "I'm from Portugal.", {}, 1)
        assert result.status == "ok" and result.facts == {"country": "Portugal"}
        assert result.praise == "Great! You're from **Portugal**."
        assert result.reply == ""

    def test_country_in_portuguese_teaches_the_english_name(self):
        """Um país escrito na língua do aluno é aceite e o bot ensina o nome inglês."""
        result = check_open({"kind": "country"}, "Japão", {}, 1)
        assert result.status == "ok" and "**Japan**" in result.reply

    def test_capital_letter_note(self):
        """Um país escrito sem maiúscula é aceite com uma nota sobre a maiúscula."""
        result = check_open({"kind": "country"}, "i'm from portugal", {}, 1)
        assert "capital letter" in result.reply

    def test_no_country_gives_one_retry_then_moves_on(self):
        """Sem país, o momento pede nova tentativa e à segunda passa à frente."""
        first = check_open({"kind": "country"}, "hmm", {}, 1)
        second = check_open({"kind": "country"}, "hmm", {}, 2)
        assert first.status == "retry" and second.status == "moved_on"

    def test_nationality_must_match_the_country(self):
        """A nacionalidade tem de corresponder ao país guardado."""
        check = {"kind": "nationality", "from_fact": "country", "save_as": "nationality"}
        good = check_open(check, "I'm Portuguese.", {"country": "Portugal"}, 1)
        assert good.status == "ok" and good.praise and good.facts["nationality"] == "Portuguese"
        wrong = check_open(check, "I'm Portugal", {"country": "Portugal"}, 1)
        assert wrong.status == "ok" and not wrong.praise and "**Portuguese**" in wrong.reply

    def test_sentence_needs_a_nationality_and_be(self):
        """A frase tem de trazer uma nacionalidade e o verbo *be*."""
        check = {"kind": "sentence", "needs": "nationality", "subjects": ["He's", "She's"]}
        assert check_open(check, "Shakira is Colombian.", {}, 1).reply == ""
        assert "She's" not in check_open(check, "She's Colombian.", {}, 1).reply
        assert "*He's Portuguese.*" in check_open(check, "Ronaldo Portuguese", {}, 1).reply
        assert check_open(check, "no idea", {}, 1).status == "retry"


class SheetTests:
    """A validação das fichas de referência."""
    def test_valid_sheet(self):
        """Uma ficha bem formada passa a validação."""
        assert validate_sheet(copy.deepcopy(SHEET))["title"] == "Test"

    def test_syllables_must_spell_the_word(self):
        """As sílabas têm de soletrar a própria palavra."""
        sheet = copy.deepcopy(SHEET)
        sheet["sections"][0]["blocks"][0]["items"][0]["syllables"] = "A|mer|can"
        with pytest.raises(SheetError, match="sílabas"):
            validate_sheet(sheet)

    def test_table_rows_match_columns(self):
        """Cada linha de uma tabela tem de ter tantas células quantas as colunas."""
        sheet = copy.deepcopy(SHEET)
        sheet["sections"][0]["blocks"] = [{"type": "table", "columns": ["A", "B"], "rows": [["x"]]}]
        with pytest.raises(SheetError, match="células"):
            validate_sheet(sheet)


    def test_posts_need_a_name_and_a_text_each(self):
        # O bloco `posts` guarda perfis, cada um com nome e texto.
        """Cada perfil do bloco de perfis tem de ter nome e texto."""
        posts = {"type": "posts", "title": "Now Photo!",
                 "posts": [{"name": "Suzi", "text": "This is me in Rio."}, {"name": "James", "text": "Hi."}]}
        sheet = copy.deepcopy(SHEET)
        sheet["sections"][0]["blocks"] = [posts]
        assert validate_sheet(sheet)
        for broken in ({"posts": []}, {"posts": [{"name": "Suzi", "text": " "}]},
                       {"posts": [{"text": "No name."}]}, {"title": " "}):
            sheet = copy.deepcopy(SHEET)
            sheet["sections"][0]["blocks"] = [{**posts, **broken}]
            with pytest.raises(SheetError):
                validate_sheet(sheet)

    def test_posts_are_flattened_to_text(self):
        """Os perfis são convertidos em texto corrido para o material de estudo."""
        posts = {"type": "posts", "title": "Now Photo!",
                 "posts": [{"name": "Suzi", "text": "This is me in Rio."}, {"name": "Alex", "text": "Hi."}]}
        assert engine._sheet_block_text(posts) == "Now Photo!\nSuzi: This is me in Rio.\nAlex: Hi."


class ScriptFormatTests:
    """A validação do guião: cartões, objectivo, can do, resumo, exercícios e imagens."""
    def _resolve(self, raw):
        """Valida e resolve o guião dado, com as fichas e o exercício de teste."""
        return validate_and_resolve(raw, step_dir=Path("/nowhere"), sheets={"vocabulary": SHEET},
                                    read_exercise=_read, gradable_types=GRADABLE_TYPES)

    def test_card_gets_the_sheet_section(self):
        """Um bloco de cartão recebe a secção da ficha a que aponta."""
        raw = {"engine": 2, "objective": "x", "blocks": [
            {"id": "c", "type": "card", "text": "Look.", "sheet": "vocabulary", "section": "words"},
            {"id": "e", "type": "summary", "text": "Bye."},
        ]}
        resolved = self._resolve(raw)
        assert resolved["blocks"][0]["card"]["title"] == "Words"

    def test_objective_i18n_is_optional_and_checked(self):
        # O resumo diz "Agora já consegues: …" na língua do aluno: o guião pode
        # trazer o objectivo traduzido, e o que vier tem de estar certo.
        """As traduções do objectivo são opcionais e o seu formato é conferido."""
        base = {"engine": 2, "objective": "say countries.", "blocks": [
            {"id": "e", "type": "summary", "text": "Bye."},
        ]}
        assert "objective_i18n" not in self._resolve(dict(base))

        com_traducao = {**base, "objective_i18n": {"pt-PT": "dizer países."}}
        resolved = self._resolve(com_traducao)
        assert resolved["objective_i18n"]["pt-PT"] == "dizer países."

        with pytest.raises(ScriptError, match="objective_i18n"):
            self._resolve({**base, "objective_i18n": "dizer países."})
        with pytest.raises(ScriptError, match="língua desconhecida"):
            self._resolve({**base, "objective_i18n": {"fr": "dire les pays."}})
        with pytest.raises(ScriptError, match="objective_i18n"):
            self._resolve({**base, "objective_i18n": {"pt-PT": "   "}})

    def test_can_do_is_optional_and_checked(self):
        # Os Can do objectives da unidade, que o modal do roadmap mostra em
        # lista: são itens de uma lista, por isso curtos e sem markdown.
        """A lista de can do é opcional e o seu formato é conferido."""
        base = {"engine": 2, "objective": "x", "blocks": [
            {"id": "e", "type": "summary", "text": "Bye."},
        ]}
        assert "can_do" not in self._resolve(dict(base))
        assert self._resolve({**base, "can_do": ["say hello", "say goodbye"]})["can_do"][0] == "say hello"

        with pytest.raises(ScriptError, match="can_do"):
            self._resolve({**base, "can_do": ["say hello"]})           # menos de dois
        with pytest.raises(ScriptError, match="can_do"):
            self._resolve({**base, "can_do": ["say hello", "  "]})     # vazio
        with pytest.raises(ScriptError, match="markdown"):
            self._resolve({**base, "can_do": ["say **hello**", "say goodbye"]})
        with pytest.raises(ScriptError, match="repetido"):
            self._resolve({**base, "can_do": ["say hello", "Say hello"]})

    def test_can_do_is_the_study_material_of_an_introduction(self):
        """Numa Introduction, os can do são o material de estudo do step."""
        script = self._resolve({"engine": 2, "objective": "x",
                                "can_do": ["say hello", "say goodbye"], "blocks": [
                                    {"id": "s", "type": "say", "text": "Hi."},
                                    {"id": "e", "type": "summary", "text": "Bye."}]})
        sections = derived.step_content_sections(script)
        assert sections == [{"title": derived.CAN_DO_TITLE,
                             "blocks": [{"type": "examples", "items": ["say hello", "say goodbye"]}],
                             "audio": None}]

    def test_summary_must_be_last(self):
        """O bloco de resumo tem de ser o último do guião."""
        raw = {"engine": 2, "objective": "x", "blocks": [
            {"id": "e", "type": "summary", "text": "Bye."},
            {"id": "s", "type": "say", "text": "Hi."},
        ]}
        with pytest.raises(ScriptError, match="summary"):
            self._resolve(raw)

    def test_unknown_section_and_missing_exercise(self):
        """Uma secção que não existe na ficha e um ficheiro de exercício em falta são recusados."""
        with pytest.raises(ScriptError, match="secção"):
            self._resolve({"engine": 2, "objective": "x", "blocks": [
                {"id": "c", "type": "card", "text": "Look.", "sheet": "vocabulary", "section": "nope"},
                {"id": "e", "type": "summary", "text": "Bye."}]})
        with pytest.raises(ScriptError, match="não encontrado"):
            self._resolve({"engine": 2, "objective": "x", "blocks": [
                {"id": "x", "type": "exercise", "text": "Try.", "file": "missing.txt"},
                {"id": "e", "type": "summary", "text": "Bye."}]})

    def test_open_check_kind(self):
        """O tipo de verificação de um momento aberto é conferido."""
        with pytest.raises(ScriptError, match="check.kind"):
            self._resolve({"engine": 2, "objective": "x", "blocks": [
                {"id": "o", "type": "open", "text": "Hi?", "check": {"kind": "magic"}},
                {"id": "e", "type": "summary", "text": "Bye."}]})

    def test_question_photos_must_exist_but_stay_out_of_the_step_content(self):
        """As fotografias das perguntas têm de existir, mas não entram no material de estudo."""
        raw_file = ("TYPE: gap_word_box\nTOPIC: T\nINSTRUCTIONS: Look.\n\nBOX: Spanish | Brazilian\n\nQUESTIONS:\n"
                    "1: Rubio: [[1]]\nIMAGE: row_1.png | Rubio and Neymar.\nCLUE: Spain.\n\n"
                    "2: Neymar: [[2]]\nCLUE: Brazil.\n\nANSWERS: 1=Spanish | 2=Brazilian\n")
        with tempfile.TemporaryDirectory() as folder:
            step_dir = Path(folder)
            (step_dir / "stars.txt").write_text(raw_file, encoding="utf-8")
            raw = {"engine": 2, "objective": "x", "blocks": [
                {"id": "stars", "type": "exercise", "text": "Look.", "file": "stars.txt"},
                {"id": "e", "type": "summary", "text": "Bye."}]}
            resolve = lambda: validate_and_resolve(  # noqa: E731
                raw, step_dir=step_dir, sheets={}, read_exercise=lambda p: read_exercise_file(p, GRADABLE_TYPES),
                gradable_types=GRADABLE_TYPES)
            with pytest.raises(ScriptError, match="row_1.png"):
                resolve()
            (step_dir / "row_1.png").write_bytes(b"png")
            script = resolve()
        # A fotografia da pergunta tem de existir (o bloco acima falha sem ela),
        # mas não é material de consulta: no modal do roadmap chegava solta, sem
        # a pergunta ao lado.
        sections = derived.step_content_sections(script)
        images = [piece for section in sections for piece in section["blocks"] if piece["type"] == "image"]
        assert images == []

    def test_a_picture_block_stays_out_but_an_image_in_a_card_stays(self):
        # O par da regra anterior: o que sai é a imagem de contexto; a que foi
        # escrita dentro de um cartão é material de estudo e fica.
        """
        Um bloco de fotografia fica fora do material de estudo; uma imagem dentro de um cartão fica.
        """
        with tempfile.TemporaryDirectory() as folder:
            step_dir = Path(folder)
            (step_dir / "map.png").write_bytes(b"png")
            (step_dir / "table.png").write_bytes(b"png")
            script = validate_and_resolve(
                {"engine": 2, "objective": "x", "blocks": [
                    {"id": "map", "type": "picture", "text": "Look.", "image": "map.png",
                     "alt": "A world map with numbers."},
                    {"id": "card", "type": "card", "text": "Here.", "title": "Endings",
                     "blocks": [{"type": "image", "image": "table.png", "alt": "A table of endings."}]},
                    {"id": "e", "type": "summary", "text": "Bye."}]},
                step_dir=step_dir, sheets={}, read_exercise=_read, gradable_types=GRADABLE_TYPES)
        images = [piece["image"] for section in derived.step_content_sections(script)
                  for piece in section["blocks"] if piece["type"] == "image"]
        assert images == ["table.png"]

    def test_correct_sentence_uses_the_text_line_of_the_gap(self):
        """A correcção de frase usa a linha de texto da lacuna."""
        content = {"lines": [{"speaker": None, "text": "Letter **a**: [[1]]"},
                             {"speaker": None, "text": "Letter **g**: [[7]]"}]}
        assert engine.correct_sentence("gap_verb_form", content, {"number": 7, "answer": "Italy"}) == "Letter **g**: Italy"

    def test_countries_exclude_must_be_known_names(self):
        """Os países excluídos de uma verificação têm de ser nomes conhecidos."""
        with pytest.raises(ScriptError, match="check.exclude"):
            self._resolve({"engine": 2, "objective": "x", "blocks": [
                {"id": "o", "type": "open", "text": "Other countries?",
                 "check": {"kind": "countries", "exclude": ["Japan", "the UK"]}},
                {"id": "e", "type": "summary", "text": "Bye."}]})


class EngineTests:
    """A máquina de estados: avançar, corrigir, responder, perguntar e acções fora do momento."""
    def test_the_state_does_not_keep_the_items_of_each_exercise(self):
        """
        O estado não tem campo para os enunciados e as respostas por item.

        Guardava-os em `state["items"]` e nada os lia: o relatório do fim sai
        das contagens e dos nomes dos cartões, e a exportação de dados
        pessoais lê os eventos. Sem leitor, eram respostas do aluno guardadas
        sem uso.
        """
        assert "items" not in engine.new_state()

    def test_a_graded_exercise_writes_only_the_score_and_the_misses(self):
        """Corrigir um exercício não acrescenta ao estado nenhum campo de itens."""
        script, state = _mini_script(), engine.new_state()
        engine.start(script, state)
        engine.continue_block(script, state, "card")
        campos = set(state)
        engine.grade(script, state, "ex", {"1": "B", "2": "B"}, "first")
        assert state["scores"]["ex"] == {"correct": 1, "total": 2}
        assert set(state) == campos
        assert "items" not in state

    def test_start_runs_until_the_first_card(self):
        """O arranque corre até ao primeiro bloco que espera pelo aluno."""
        script, state = _mini_script(), engine.new_state()
        events = engine.start(script, state)
        assert [e["kind"] for e in events] == ["bot", "bot", "card"]
        assert state["waiting"] == "card"
        assert engine.start(script, state) == []  # retomar não repete nada

    def test_exercise_events_have_no_answers(self):
        """Os eventos de um exercício não levam respostas para o browser."""
        script, state = _mini_script(), engine.new_state()
        engine.start(script, state)
        events = engine.continue_block(script, state, "card")
        exercise = next(e for e in events if e["kind"] == "exercise")
        for question in exercise["content"]["questions"]:
            assert not {"answer", "clue"} & set(question)

    def test_cannot_skip_an_unfinished_exercise(self):
        """Não se passa à frente de um exercício por acabar."""
        script, state = _mini_script(), engine.new_state()
        engine.start(script, state)
        engine.continue_block(script, state, "card")
        with pytest.raises(engine.ScriptStateError):
            engine.continue_block(script, state, "ex")
        with pytest.raises(engine.ScriptStateError):
            engine.continue_block(script, state, "card")

    def test_grading_records_first_score_and_misses(self):
        """A primeira correcção grava a pontuação e os erros."""
        script, state = _mini_script(), engine.new_state()
        engine.start(script, state)
        engine.continue_block(script, state, "card")
        result, updated = engine.grade(script, state, "ex", {"1": "B", "2": "B"}, "first")
        assert result["correct_count"] == 1 and result["final"]  # 2 opções: sem nova tentativa
        # O evento do exercício volta actualizado, para o browser ter a pontuação do servidor.
        assert [e["result"] for e in updated] == [{"correct": 1, "total": 2}]
        assert state["scores"]["ex"] == {"correct": 1, "total": 2}
        assert state["misses"]["ex"] == ["We're from the UK."]
        exercise_event = next(e for e in state["events"] if e["kind"] == "exercise")
        assert exercise_event["result"] == {"correct": 1, "total": 2}
        with pytest.raises(engine.ScriptStateError):
            engine.grade(script, state, "ex", {"1": "B", "2": "A"}, "first")

    def test_repeated_first_grading_keeps_the_first_score(self):
        """Repetir a primeira correcção mantém a pontuação inicial."""
        script = _mini_script()
        script["blocks"][2]["content"]["questions"][0]["options"]["C"] = "Japan!"  # 3 opções: há nova tentativa
        state = engine.new_state()
        engine.start(script, state)
        engine.continue_block(script, state, "card")
        first, updated = engine.grade(script, state, "ex", {"1": "A", "2": "A"}, "first")
        assert not first["final"] and updated == []
        again, updated = engine.grade(script, state, "ex", {"1": "B", "2": "A"}, "first")
        assert again["final"] and state["scores"]["ex"] == {"correct": 1, "total": 2}
        assert updated[0]["result"] == {"correct": 1, "total": 2}

    def test_open_answer_retry_then_summary(self):
        """Um momento aberto dá nova tentativa e depois segue para o resumo."""
        script, state = _mini_script(), engine.new_state()
        speaker = FakeSpeaker()
        engine.start(script, state)
        engine.continue_block(script, state, "card")
        engine.grade(script, state, "ex", {"1": "B", "2": "A"}, "first")
        engine.continue_block(script, state, "ex")
        retry = engine.answer_open(script, state, "open", "hmm", speaker)
        assert [e["kind"] for e in retry] == ["user", "bot"] and state["waiting"] == "open"
        # Em português: a pista de como dizer em inglês, sem contar como tentativa.
        hinted = engine.answer_open(script, state, "open", "Eu sou de Portugal", speaker)
        assert [e["kind"] for e in hinted] == ["user", "hint"]
        assert hinted[1] == {**hinted[1], "language": "pt", "english": "I'm from Portugal."}
        assert state["attempts"]["open"] == 1 and state["waiting"] == "open"
        events = engine.answer_open(script, state, "open", "I'm from Portugal.", speaker)
        # A fala do bot é fixa (o modelo não reage às respostas).
        assert events[1]["text"] == "Great! You're from **Portugal**."
        assert all(call[0] != "answer" for call in speaker.calls)
        assert state["facts"]["country"] == "Portugal" and state["done"]
        summary = events[-1]
        assert summary["kind"] == "summary" and "lines" not in summary
        assert summary["report"]["first_try"] == {"correct": 2, "total": 2}
        assert summary["report"]["objective"] == "say countries."

    def test_question_during_an_open_moment_is_answered_without_counting(self):
        """Uma pergunta a meio de um momento aberto é respondida sem contar como resposta."""
        script, state = _mini_script(), engine.new_state()
        speaker = FakeSpeaker()
        engine.start(script, state)
        engine.continue_block(script, state, "card")
        engine.grade(script, state, "ex", {"1": "B", "2": "A"}, "first")
        engine.continue_block(script, state, "ex")
        events = engine.answer_open(script, state, "open", "What does from mean?", speaker)
        assert events[-1]["text"] == "Here is an idea. Now answer my question." and state["waiting"] == "open"
        assert "open" not in state["attempts"]
        # Uma pergunta que responde (tem um país) conta como resposta.
        engine.answer_open(script, state, "open", "Is Portugal OK?", speaker)
        assert state["facts"]["country"] == "Portugal"

    def test_message_uses_block_context_without_answers(self):
        """O contexto enviado ao modelo traz o bloco actual e nenhuma resposta."""
        script, state = _mini_script(), engine.new_state()
        speaker = FakeSpeaker(answer="")
        engine.start(script, state)
        engine.continue_block(script, state, "card")
        events = engine.message(script, state, "Why the?", speaker)
        assert events[-1]["text"] == "Now go back to the exercise."
        context = speaker.calls[0][1]["context"]
        # As lacunas vão como "___": com o marcador à vista, o modelo copiava-o
        # para a resposta ("which is ((2))").
        assert "I'm from ___." in context and "[[1]]" not in context and "No the." not in context
        # O que o step já ensinou vai como única fonte (os cartões mostrados).
        assert speaker.calls[0][1]["reference"].startswith("Words:")
        # Pergunta livre: a pergunta e a resposta ficam na conversa ao lado da tarefa.
        assert [event.get("aside") for event in events] == [True, True]

    def test_context_says_what_the_learner_has_to_do(self):
        # Sem isto, o modelo respondia a "o que é para fazer?" com uma conversa
        # inventada, em vez de explicar a tarefa que está no ecrã.
        """O contexto diz ao modelo o que o aluno tem de fazer."""
        script, state = _mini_script(), engine.new_state()
        speaker = FakeSpeaker(answer="Choose the word that fits.")
        engine.start(script, state)
        engine.continue_block(script, state, "card")
        engine.message(script, state, "What do I do?", speaker)
        context = speaker.calls[0][1]["context"]
        assert "The learner has to choose the option that completes each sentence." in context

    def test_a_long_answer_comes_in_short_messages(self):
        # Uma resposta de cinco frases chegava num bloco só, difícil de ler na
        # conversa ao lado da tarefa.
        """Uma resposta longa do modelo é partida em mensagens curtas."""
        script, state = _mini_script(), engine.new_state()
        speaker = FakeSpeaker(answer="One. Two. Three. Four. Five.")
        engine.start(script, state)
        engine.continue_block(script, state, "card")
        events = engine.message(script, state, "Explain, please.", speaker)
        bot_texts = [event["text"] for event in events if event["kind"] == "bot"]
        assert bot_texts == ["One. Two.", "Three. Four.", "Five.", "Now go back to the exercise."]
        assert all(event.get("aside") for event in events)

    def test_a_short_answer_stays_in_one_message(self):
        """Uma resposta curta fica numa só mensagem."""
        script, state = _mini_script(), engine.new_state()
        speaker = FakeSpeaker(answer="It means the evening.")
        engine.start(script, state)
        engine.continue_block(script, state, "card")
        events = engine.message(script, state, "What does it mean?", speaker)
        bot_texts = [event["text"] for event in events if event["kind"] == "bot"]
        assert bot_texts == ["It means the evening. Now go back to the exercise."]

    def test_answer_out_of_turn_is_refused(self):
        """Responder a um momento que não é o actual levanta erro de estado."""
        script, state = _mini_script(), engine.new_state()
        engine.start(script, state)
        with pytest.raises(engine.ScriptStateError):
            engine.answer_open(script, state, "open", "Portugal", FakeSpeaker())


# Uma parte falada mínima, com duas expressões-alvo e duas fases.
SPOKEN = {
    "topic": "Meeting", "instructions": "Talk.", "situation": "A party.", "role_bot": "Karl", "role_student": "You",
    "targets": ["Good evening", "Nice to meet you"],
    "model": [{"speaker": "A", "text": "Good evening."}],
    "phases": [{"number": 1, "task": "Greet.", "targets": ["Good evening"]},
               {"number": 2, "task": "Answer.", "targets": ["Nice to meet you"]}],
}
# Uma tarefa de escrita mínima, com resposta modelo.
WRITING = {"topic": "Message", "instructions": "Write.", "task": "Write a message.", "possible_answer": "Hi, I'm Ana."}


def _new_blocks_script():
    """Um guião com os blocos de fotografia, parte falada e escrita."""
    return {
        "engine": 2,
        "objective": "meet people.",
        "blocks": [
            {"id": "pic", "type": "picture", "text": "Look.", "image": "a/b.png", "alt": "Balloons"},
            {"id": "talk", "type": "spoken", "text": "Talk.", "exercise_type": "spoken_roleplay",
             "content": copy.deepcopy(SPOKEN)},
            {"id": "write", "type": "writing", "text": "Write.", "exercise_type": "guided_writing",
             "content": copy.deepcopy(WRITING), "reference": [{"type": "text", "text": "Model."}]},
            {"id": "end", "type": "summary", "text": "Bye."},
        ],
    }


class SplitReplyTests:
    """A resposta do bot em mensagens curtas (speech.split_reply)."""

    def test_duas_frases_por_mensagem(self):
        """Um texto de quatro frases sai em mensagens de duas."""
        from api.services.lesson.script.speech import split_reply

        assert split_reply("One. Two. Three.") == ["One. Two.", "Three."]

    def test_uma_frase_fica_uma_mensagem(self):
        """Um texto de uma frase fica numa só mensagem."""
        from api.services.lesson.script.speech import split_reply

        assert split_reply("Just one sentence.") == ["Just one sentence."]

    def test_sem_texto_nao_ha_mensagens(self):
        """Um texto vazio não gera mensagens."""
        from api.services.lesson.script.speech import split_reply

        assert split_reply("") == [] and split_reply("   ") == []


class NewChecksTests:
    """As verificações de listas de países, de nacionalidades e de expressões-alvo."""
    def test_country_lists(self):
        """Uma lista de países aceita os nomes escritos pelo aluno."""
        found = find_countries("Alemanha, France and Canada")
        assert [m.country.name for m in found] == ["Germany", "France", "Canada"]
        assert [m.written_in_english for m in found] == [False, True, True]
        assert [m.country.name for m in find_countries("Turkey, Japan")] == ["Turkey", "Japan"]

    def test_countries_check_teaches_english_names(self):
        """A verificação ensina os nomes ingleses dos países escritos noutra língua."""
        result = check_open({"kind": "countries", "save_as": "countries"}, "Alemanha e França", {}, 1)
        assert result.status == "ok" and result.facts == {"countries": ["Germany", "France"]}
        assert result.reply == "In English, we say **Germany** and **France**."
        assert check_open({"kind": "countries"}, "no idea", {}, 1).status == "retry"
        assert check_open({"kind": "countries"}, "no idea", {}, 2).status == "moved_on"

    def test_sentences_about_known_people_check_each_nationality(self):
        """Cada frase sobre pessoas conhecidas é verificada pela nacionalidade que menciona."""
        check = {"kind": "sentence", "min": 2, "example": "Ricky Rubio is Spanish.", "people": [
            {"names": ["Ricky Rubio", "Rubio"], "nationality": "Spanish"},
            {"names": ["Zhu Ting"], "nationality": "Chinese"},
            {"names": ["Javier Hernández", "Guillermo Ochoa", "Hernández", "Ochoa"], "nationality": "Mexican",
             "label": "Javier Hernández and Guillermo Ochoa"},
        ]}
        both = check_open(check, "Ricky Rubio is Spanish. Hernandez and Ochoa are Mexican.", {}, 1)
        assert both.status == "ok"
        assert both.praise == "Good! You wrote about Ricky Rubio, and Javier Hernández and Guillermo Ochoa."
        # Uma nacionalidade errada: nova tentativa, sem dizer a resposta.
        wrong = check_open(check, "Zhu Ting is Japanese. Rubio is Spanish.", {}, 1)
        assert wrong.status == "retry" and "**Zhu Ting**" in wrong.reply and "Chinese" not in wrong.reply
        # Só uma pessoa: pede outra; à 2.ª tentativa aceita.
        assert check_open(check, "Rubio is Spanish.", {}, 1).status == "retry"
        assert check_open(check, "Rubio is Spanish.", {}, 2).status == "ok"
        # À 2.ª tentativa, a errada é corrigida e segue.
        last = check_open(check, "Zhu Ting is Japanese.", {}, 2)
        assert last.status == "moved_on" and "**Zhu Ting** is **Chinese**" in last.reply
        # Sem nenhuma das pessoas: o exemplo.
        assert "Ricky Rubio is Spanish" in check_open(check, "He's Spanish.", {}, 1).reply

    def test_countries_check_excludes_the_countries_in_the_picture(self):
        """Os países que já estão na fotografia ficam fora da verificação."""
        check = {"kind": "countries", "save_as": "countries", "exclude": ["Japan", "the United Kingdom"]}
        # Só países da imagem: nova tentativa, com os países nomeados.
        only_picture = check_open(check, "Japan and the UK", {}, 1)
        assert only_picture.status == "retry"
        assert only_picture.reply.startswith("**Japan** and **the United Kingdom** are in the picture.")
        one = check_open(check, "Japão", {}, 1)
        assert one.status == "retry" and one.reply.startswith("**Japan** is in the picture.")
        assert check_open(check, "Japan", {}, 2).status == "moved_on"
        # Com outros países: conta e guarda só esses.
        mixed = check_open(check, "Japan, Peru and India", {}, 1)
        assert mixed.status == "ok" and mixed.facts == {"countries": ["Peru", "India"]}
        # O nome inglês ensina-se também para um país da imagem escrito em português.
        taught = check_open(check, "Japão e Índia", {}, 1)
        assert taught.facts == {"countries": ["India"]} and "**Japan**" in taught.reply
        # Sem nenhum país, a mensagem de sempre.
        assert "Write the names" in check_open(check, "no idea", {}, 1).reply

    def test_contains_check(self):
        """
        A verificação por expressão-alvo elogia quem a usa e ensina quem não a usa, sem recusar.
        """
        check = {"kind": "contains", "any": ["I'm not", "I am not"], "hint": "Use *I'm not*.", "example": "I'm not sad."}
        with_target = check_open(check, "I’m not a teacher.", {}, 1)  # apóstrofo tipográfico
        assert with_target.status == "ok" and "*I'm not*" in with_target.praise
        # Sem o alvo, a resposta é aceite na mesma e o exemplo vai como acrescento: o `contains`
        # é um alvo de ensino, não uma cancela.
        without = check_open(check, "I'm a teacher.", {}, 1)
        assert without.status == "ok"
        assert without.praise == ("Good answer! Here's another way to say it, with the words from this "
                                  "lesson: *I'm not sad.*")
        assert "Use *I'm not*." not in without.praise
        # Uma palavra só conta inteira: "she's" não serve para "he's" — o que
        # muda é a fala, não o facto de a resposta seguir.
        other = check_open({"kind": "contains", "any": ["he's"]}, "She's Italian.", {}, 1)
        assert other.status == "ok" and "*he\'s*" not in other.praise


class NewBlocksTests:
    """Os blocos de fotografia, parte falada e escrita, e o relatório do resumo."""
    def test_picture(self):
        """O bloco de fotografia mostra a imagem e passa sem esperar pelo aluno."""
        script, state = _new_blocks_script(), engine.new_state()
        events = engine.start(script, state)
        assert [e["kind"] for e in events] == ["bot", "picture", "bot", "spoken"]
        assert state["waiting"] == "spoken"

    def test_spoken_turn_does_not_change_state_and_finish_is_counted_by_code(self):
        """Um turno falado não muda o estado, e o fecho da parte falada é contado pelo código."""
        script, state, speaker = _new_blocks_script(), engine.new_state(), FakeSpeaker()
        engine.start(script, state)
        before = copy.deepcopy(state)
        assert engine.spoken_turn(script, state, "talk", 1, "Good evening!", [], speaker)["reply"] == "Hello!"
        assert state == before
        with pytest.raises(engine.ScriptStateError):
            engine.spoken_turn(script, state, "talk", 9, "", [], speaker)
        with pytest.raises(engine.ScriptStateError):
            engine.continue_block(script, state, "talk")  # sem resumo, não passa
        summary, updated = engine.spoken_finish(script, state, "talk", {"1": "Good evening!", "2": "Hi."}, speaker)
        assert summary["said"] == ["Good evening"] and summary["missing"] == ["Nice to meet you"]
        assert updated[0]["summary"]["said"] == ["Good evening"]
        assert state["facts"]["spoken_said"] == ["Good evening"] and state["facts"]["spoken_total"] == 2
        engine.continue_block(script, state, "talk")
        assert state["waiting"] == "writing"

    def test_writing_feedback_then_optional_rewrite(self):
        """A escrita dá feedback e a reescrita é opcional."""
        script, state, speaker = _new_blocks_script(), engine.new_state(), FakeSpeaker()
        engine.start(script, state)
        engine.spoken_finish(script, state, "talk", {}, speaker)
        engine.continue_block(script, state, "talk")
        writing_event = next(e for e in state["events"] if e["kind"] == "writing")
        assert "possible_answer" not in writing_event["content"]
        assert writing_event["reference"] == [{"type": "text", "text": "Model."}]
        with pytest.raises(engine.ScriptStateError):
            engine.writing_feedback(script, state, "write", "Hi.", "rewrite", speaker)
        feedback, updated = engine.writing_feedback(script, state, "write", "Hi, I'm Ana.", "first", speaker)
        assert feedback["stage"] == "first" and updated[0]["text"] == "Hi, I'm Ana."
        engine.writing_feedback(script, state, "write", "Hi, I'm Ana. I'm from Lima.", "rewrite", speaker)
        assert state["facts"]["writing"] == "Hi, I'm Ana. I'm from Lima."
        engine.continue_block(script, state, "write")
        assert state["done"]

    def test_summary_report_carries_the_translated_objective(self):
        # Sem tradução no guião fica um dicionário vazio e o resumo usa o
        # inglês; com tradução, o browser mostra a frase na língua do aluno.
        """O relatório do resumo leva o objectivo traduzido."""
        script, state, speaker = _new_blocks_script(), engine.new_state(), FakeSpeaker()
        engine.start(script, state)
        engine.spoken_finish(script, state, "talk", {"1": "Good evening"}, speaker)
        engine.continue_block(script, state, "talk")
        engine.writing_feedback(script, state, "write", "Hi.", "first", speaker)
        engine.continue_block(script, state, "write")
        assert state["events"][-1]["report"]["objective_i18n"] == {}

        script2, state2, speaker2 = _new_blocks_script(), engine.new_state(), FakeSpeaker()
        script2["objective_i18n"] = {"pt-PT": "dizer países."}
        engine.start(script2, state2)
        engine.spoken_finish(script2, state2, "talk", {"1": "Good evening"}, speaker2)
        engine.continue_block(script2, state2, "talk")
        engine.writing_feedback(script2, state2, "write", "Hi.", "first", speaker2)
        engine.continue_block(script2, state2, "write")
        report = state2["events"][-1]["report"]
        assert report["objective_i18n"] == {"pt-PT": "dizer países."}

    def test_a_step_without_graded_exercises_reports_no_count_and_no_judgement(self):
        # A parte falada e a escrita não são corrigidas item a item, por isso
        # não há acertos à 1.ª para contar nem itens por onde julgar áreas. O
        # que sobra é o objectivo, que é o que fecha o step.
        """Um step sem exercícios corrigidos fica sem contagem e sem juízo."""
        script, state, speaker = _new_blocks_script(), engine.new_state(), FakeSpeaker()
        engine.start(script, state)
        engine.spoken_finish(script, state, "talk", {"1": "Good evening", "2": "Nice to meet you"}, speaker)
        engine.continue_block(script, state, "talk")
        engine.writing_feedback(script, state, "write", "Hi.", "first", speaker)
        engine.continue_block(script, state, "write")
        report = state["events"][-1]["report"]
        assert report["first_try"] is None
        assert report["feedback"] is None
        assert report["objective"]
        # O que o aluno disse e escreveu fica na sessão e não no relatório.
        assert "Nice to meet you" not in str(report)
        assert not hasattr(engine, "rate")


# ─── GRAVAÇÃO DE LEITURA ──────────────────────────────────────────────────────
# O bloco "recording" põe o aluno a ler o texto em voz alta. O áudio nunca passa pelo motor:
# o browser fala com /api/recordings/. Daqui confere-se o que o guião promete.

def _recording_script(reference=None, blocks=None):
    """Um guião com um bloco de gravação de leitura em voz alta."""
    text = [{"type": "text", "text": "I'm Vilma. I'm from Rio de Janeiro, in Brazil."}]
    return {"engine": 2, "objective": "x", "blocks": blocks or [
        {"id": "read", "type": "recording", "text": "Now read it out loud.",
         "reference": text if reference is None else reference},
        {"id": "e", "type": "summary", "text": "Bye."},
    ]}


class ReadingRecordingTests:
    """O bloco de gravação de leitura: o texto a ler, o contexto do modelo e a validação."""
    def _resolve(self, raw):
        """Valida e resolve o guião de gravação dado."""
        return validate_and_resolve(raw, step_dir=Path("/nowhere"), sheets={"vocabulary": SHEET},
                                    read_exercise=_read, gradable_types=GRADABLE_TYPES)

    def test_the_text_to_read_reaches_the_event(self):
        """O texto a ler chega ao evento que vai para o browser."""
        script = self._resolve(_recording_script())
        state = engine.new_state()
        events = engine.start(script, state)
        assert [e["kind"] for e in events] == ["bot", "recording"]
        assert events[1]["block_id"] == "read"
        assert events[1]["reference"][0]["text"].startswith("I'm Vilma")
        assert state["waiting"] == "recording"

    def test_continue_passes_without_recording_anything(self):
        # Gravar é opcional: sem microfone, ou com a permissão recusada, o aluno
        # tem de poder seguir. Nada do áudio passa pelo motor.
        """Passar à frente do bloco não grava nada."""
        script = self._resolve(_recording_script())
        state = engine.new_state()
        engine.start(script, state)
        engine.continue_block(script, state, "read")
        assert state["done"] and state["waiting"] is None

    def test_the_text_being_read_goes_to_the_model_context(self):
        # Uma pergunta livre a meio ("what does 'teacher' mean?") tem de chegar
        # ao modelo com o texto à frente, senão ele responde sobre nada.
        """O texto que está a ser lido entra no contexto do modelo."""
        script = self._resolve(_recording_script())
        state = engine.new_state()
        engine.start(script, state)
        assert "Rio de Janeiro" in engine.block_context(script, state)

    def test_only_one_recording_block_per_step(self):
        # Uma gravação de leitura por unidade e variante (AudioRecording tem
        # order=1 e unique_together): dois blocos escreviam um por cima do outro.
        """Um step só pode ter um bloco de gravação."""
        raw = _recording_script(blocks=[
            {"id": "read", "type": "recording", "text": "Read it."},
            {"id": "again", "type": "recording", "text": "Read it again."},
            {"id": "e", "type": "summary", "text": "Bye."},
        ])
        with pytest.raises(ScriptError, match="recording"):
            self._resolve(raw)

    def test_the_reference_is_validated_like_any_sheet_block(self):
        """A referência do bloco é validada como qualquer bloco de ficha."""
        with pytest.raises(ScriptError):
            self._resolve(_recording_script(reference=[{"type": "chat", "messages": [{"name": "Vilma"}]}]))

    def test_the_text_read_aloud_is_step_content_without_repeating_it(self):
        # O mesmo chat é mostrado antes e volta a aparecer como texto a ler: no
        # modal do roadmap aparece uma vez só (step_content_sections deduplica).
        """O texto lido em voz alta entra no material de estudo uma só vez."""
        chat = [{"type": "chat", "title": "Our group",
                 "messages": [{"name": "Vilma", "text": "I'm from Brazil."}]}]
        script = self._resolve({"engine": 2, "objective": "x", "blocks": [
            {"id": "show", "type": "card", "text": "Look.", "title": "Our group", "blocks": chat},
            {"id": "read", "type": "recording", "text": "Read it.", "reference": chat},
            {"id": "e", "type": "summary", "text": "Bye."},
        ]})
        chats = [piece for section in derived.step_content_sections(script)
                 for piece in section["blocks"] if piece["type"] == "chat"]
        assert len(chats) == 1


class DerivedTests:
    """Os leitores do guião que servem o modal do step."""
    def test_only_the_step_modal_reads_the_script(self):
        # Os leitores do guião são só os que o modal do step usa: não existem bancos de
        # reading, listening e speaking nem marcador de gramática.
        """Só existem os leitores que o modal do step usa."""
        for name in ("reading_text", "listening_items", "speaking_scenario", "sheet_text", "grammar_text"):
            assert not hasattr(derived, name), name
        assert callable(derived.step_content_sections)


class A1FixtureTests:
    """As fixtures do A1 nas duas edições: guiões válidos, jogáveis e sem respostas nos eventos."""
    def test_vocabulary_scripts_are_valid_and_play_through(self):
        """Os guiões de vocabulário são válidos, correm até ao resumo e dão o relatório esperado."""
        for variant in ("uk", "us"):
            script = _script("A1", variant, "vocabulary")
            assert is_script(script)
            state, speaker = engine.new_state(), FakeSpeaker()
            engine.start(script, state)
            for _ in range(40):
                if state["done"]:
                    break
                block = script["blocks"][state["position"]]
                if state["waiting"] == "card":
                    engine.continue_block(script, state, block["id"])
                elif state["waiting"] == "exercise":
                    answers = {str(q["number"]): q["answer"] for q in block["content"]["questions"]}
                    assert engine.grade(script, state, block["id"], answers, "first")[0]["all_correct"]
                    engine.continue_block(script, state, block["id"])
                else:
                    text = {"my_country": "Portugal", "my_nationality": "I'm Portuguese."}[block["id"]]
                    engine.answer_open(script, state, block["id"], text, speaker)
            assert state["done"], variant
            report = state["events"][-1]["report"]
            # Mapa-mundo (9), desportistas (8) e tabela de nacionalidades (8).
            assert report["first_try"] == {"correct": 25, "total": 25}
            # O país e a nacionalidade ficam nos factos, para os blocos
            # seguintes; o relatório não os repete ao aluno.
            assert state["facts"]["country"] == "Portugal"
            assert state["facts"]["nationality"] == "Portuguese"
            for event in state["events"]:
                if event["kind"] == "exercise":
                    assert all("answer" not in q for q in event["content"]["questions"])

    def test_a1_sheets_use_tts_not_book_clips(self):
        # O som das palavras das fichas vem do TTS; sem clips do livro.
        """As fichas do A1 usam voz sintetizada e não faixas de áudio do livro."""
        for variant in ("uk", "us"):
            unit_dir = LESSON / "A1" / variant / "unit_1"
            assert '"audio"' not in json.dumps(_sheets(unit_dir)), variant
            assert not (unit_dir / "_sheets" / "audio").exists(), variant

    def test_step_content_has_the_listening_exercises_of_the_speaking_with_answers(self):
        # O áudio de um exercício de listening sem cartão com a transcrição, como o do Speaking,
        # aparece no modal do roadmap com o texto já resolvido; o Listening, que tem os cartões,
        # não repete nada.
        """
        O material de estudo traz o áudio do Speaking com o texto resolvido e não repete o do
        Listening.
        """
        def sections(variant, step):
            """As secções do material de estudo do step dado, na edição dada."""
            return derived.step_content_sections(_script("A1", variant, step))

        for variant in ("uk", "us"):
            sophia = next(s for s in sections(variant, "speaking") if s["audio"] == "sophia_names.mp3")
            assert sophia["title"] == "Sophia and David"
            assert sophia["blocks"] == [{"type": "text", "text": "My name's Sophia Taylor.\nI'm David."}]
            listening = sections(variant, "listening")
            assert [s["audio"] for s in listening] == ["kelly_questions.mp3", "mia_gaps.mp3"]
            assert all(any(p["type"] == "dialogue" for p in s["blocks"]) for s in listening)
        us = next(s for s in sections("us", "speaking") if s["audio"] == "how_are_you.mp3")
        assert us["blocks"][1] == {"type": "dialogue", "lines": [
            {"speaker": "A", "text": "Hi! How are you?"}, {"speaker": "B", "text": "Oh, not bad, thanks."}]}
        # O UK não tem o 01.27 (é "listen and check" no livro UK).
        assert not any(s["audio"] == "how_are_you.mp3" for s in sections("uk", "speaking"))

    def test_unit_2_introduction_follows_the_book(self):
        # A Introduction do A1 Unit 2 segue o livro (SB p. 15).
        """A Introduction da Unit 2 segue o livro e corre até ao fim."""
        for variant in ("uk", "us"):
            unit_dir = LESSON / "A1" / variant / "unit_2"
            script = validate_and_resolve(
                json.loads((unit_dir / "lesson_intro.json").read_text(encoding="utf-8")),
                step_dir=unit_dir / "lesson_intro", sheets={}, read_exercise=_read, gradable_types=GRADABLE_TYPES,
            )
            first = script["blocks"][0]
            assert "Welcome to **Unit 2: All About Me!**" in first["text"] and "**Introduction**" in first["text"]
            # A unidade é só a Introduction: os can do ficam no guião e no Material de estudo, e
            # a abertura não os promete.
            assert "By the end of this unit" not in first["text"]
            assert ("hometown" if variant == "us" else "home town") in json.dumps(script["can_do"])
            # A fotografia aparece uma só vez em todo o guião.
            assert json.dumps(script).count("a1_u2_dotty_wotty_house.png") == 1, variant
            state, speaker = engine.new_state(), FakeSpeaker()
            engine.start(script, state)
            guess = engine.answer_open(script, state, "country", "Brasil", speaker)
            assert any(e["kind"] == "bot" and e["text"].startswith("Good guess!") for e in guess)
            usa = "the **U.S.**" if variant == "us" else "the **USA**"
            assert any(e["kind"] == "bot" and f"It's in {usa}!" in e["text"] for e in guess), variant
            block = script["blocks"][state["position"]]
            answers = {str(q["number"]): q["answer"] for q in block["content"]["questions"]}
            # Só há duas perguntas: a fotografia não responde a mais nenhuma.
            assert answers == {"1": "A", "2": "B"}
            engine.grade(script, state, "house_questions", answers, "first")
            engine.continue_block(script, state, "house_questions")
            colours = engine.answer_open(script, state, "colours", "I see red and yellow.", speaker)
            assert state["done"] and any(e["kind"] == "summary" for e in colours)
            assert state["events"][-1]["report"]["first_try"] == {"correct": 2, "total": 2}

    def test_writing_capital_letters_must_be_capitals(self):
        # Writing Plus 1C b: "b" (a letra que já vem na caixa) não conta como "B".
        """As perguntas sobre maiúsculas têm mesmo maiúsculas na resposta."""
        from api.services.practice.bank_grading import grade_exercise
        for variant in ("uk", "us"):
            block = next(b for b in _script("A1", variant, "writing")["blocks"] if b["id"] == "write_capitals")
            answers = {str(q["number"]): q["answer"] for q in block["content"]["questions"]}
            answers["1"] = "b"
            results = grade_exercise(block["exercise_type"], block["content"], answers, reveal=False)["results"]
            assert [r["correct"] for r in results][:2] == [False, True], variant

    def test_a1_texts_have_no_double_full_stop(self):
        # Uma abreviatura acabada em ponto seguida do ponto final mostraria dois pontos seguidos.
        """Nenhum texto do A1 mostra dois pontos seguidos."""
        import re
        double = re.compile(r"[A-Za-z]\.\.(?!\.)")
        for path in (LESSON / "A1").rglob("*"):
            if path.suffix in (".txt", ".json"):
                for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
                    cleaned = line.replace("...", "")
                    assert not double.search(cleaned), f"{path.relative_to(LESSON)}:{number}: {line.strip()}"

    def test_every_a1_step_opens_with_a_welcome_naming_the_lesson(self):
        # Cada step abre com boas-vindas que nomeiam o separador onde o aluno está.
        """Cada step do A1 abre com boas-vindas que nomeiam o separador."""
        names = {"lesson_intro": "Introduction", "vocabulary": "Vocabulary", "grammar_in_context": "Grammar",
                 "reading": "Reading", "listening": "Listening", "speaking": "Speaking", "writing": "Writing"}
        for variant in ("uk", "us"):
            for step, name in names.items():
                first = _script("A1", variant, step)["blocks"][0]
                assert first["type"] == "say" and "Welcome to" in first["text"], (variant, step)
                assert f"**{name}**" in first["text"], (variant, step)

    def test_every_a1_step_is_valid_plays_through_and_hides_answers(self):
        """Cada step do A1 é válido, corre até ao resumo e não deixa respostas nos eventos."""
        answers_for_open = {
            "my_country": "Portugal", "my_nationality": "I'm Portuguese.",
            "other_countries": "Alemanha, Peru and India", "hello": "Hi, I'm Rita.",
            "about_me": "I'm a student. I'm not from Spain.",
            "stars": "Ricky Rubio is Spanish. Zhu Ting is Chinese.",
        }
        for variant in ("uk", "us"):
            for step in ("lesson_intro", "vocabulary", "grammar_in_context", "reading", "listening", "speaking", "writing"):
                script = _script("A1", variant, step)
                state, speaker = engine.new_state(), FakeSpeaker()
                engine.start(script, state)
                for _ in range(60):
                    if state["done"]:
                        break
                    block = script["blocks"][state["position"]]
                    waiting = state["waiting"]
                    if waiting in ("card", "recording"):
                        # A gravação de leitura é opcional: passa-se sem gravar.
                        engine.continue_block(script, state, block["id"])
                    elif waiting == "exercise":
                        answers = {str(q["number"]): q["answer"] for q in block["content"]["questions"]}
                        assert engine.grade(script, state, block["id"], answers, "first")[0]["all_correct"], (step, block["id"])
                        engine.continue_block(script, state, block["id"])
                    elif waiting == "open":
                        engine.answer_open(script, state, block["id"], answers_for_open[block["id"]], speaker)
                    elif waiting == "spoken":
                        said = {str(p["number"]): " ".join(p["targets"]) for p in block["content"]["phases"]}
                        summary, _ = engine.spoken_finish(script, state, block["id"], said, speaker)
                        assert summary["missing"] == []
                        engine.continue_block(script, state, block["id"])
                    elif waiting == "writing":
                        engine.writing_feedback(script, state, block["id"], "Hi, I'm Rita.", "first", speaker)
                        engine.continue_block(script, state, block["id"])
                assert state["done"], (variant, step)
                for event in state["events"]:
                    if event["kind"] in ("exercise", "spoken", "writing"):
                        content = event["content"]
                        assert "possible_answer" not in content and "answers" not in content, (variant, step)
                        assert all("answer" not in q and "accepted" not in q for q in content.get("questions") or [])

    def test_step_content_for_the_roadmap_modal(self):
        """O material de estudo de cada step tem o que o modal do roadmap mostra."""
        for variant in ("uk", "us"):
            for step in ("lesson_intro", "vocabulary", "grammar_in_context", "reading", "listening", "speaking", "writing"):
                sections = derived.step_content_sections(_script("A1", variant, step))
                text = json.dumps(sections)
                assert sections, (variant, step)
                # A Introduction não ensina nada para consultar — a fotografia
                # é contexto do exercício e saiu do modal. O que fica é o que
                # se espera do aluno na unidade, em lista.
                if step == "lesson_intro":
                    assert len(sections) == 1 and sections[0]["title"] == derived.CAN_DO_TITLE
                    assert sections[0]["blocks"] == [
                        {"type": "examples", "items": _script("A1", variant, step)["can_do"]}
                    ]
                # Só o que foi ensinado: nada de exercícios nem respostas.
                assert '"answer"' not in text and '"questions"' not in text and '"accepted"' not in text
                images = [p["image"] for s in sections for p in s["blocks"] if p["type"] == "image"]
                assert len(images) == len(set(images)), (variant, step, images)
            reading = derived.step_content_sections(_script("A1", variant, "reading"))
            assert any(p["type"] == "chat" for s in reading for p in s["blocks"])
            listening = derived.step_content_sections(_script("A1", variant, "listening"))
            assert any(s["audio"] for s in listening)

    def test_step_content_sections_from_a_sheet_carry_the_reference_to_save(self):
        """Só as secções que vêm de uma ficha têm `ref` (o *Guardar*, FLUXO 7.6)."""
        for variant in ("uk", "us"):
            script = _script("A1", variant, "vocabulary")
            sheet_cards = [b["card"] for b in script["blocks"] if b["type"] == "card" and b["card"].get("sheet")]
            sections = derived.step_content_sections(script)
            refs = [s["ref"] for s in sections if "ref" in s]
            assert refs, variant
            assert {r["section"] for r in refs} <= {c["section_id"] for c in sheet_cards}
            assert all(r["skill"] == "vocabulary" for r in refs)
            reading = derived.step_content_sections(_script("A1", variant, "reading"))
            assert all("ref" not in s for s in reading if any(p["type"] == "chat" for p in s["blocks"]))

    def test_every_a1_media_file_exists(self):
        """Todos os ficheiros de media referidos pelos guiões do A1 existem em disco."""
        for variant in ("uk", "us"):
            unit_dir = LESSON / "A1" / variant / "unit_1"
            for step_file in unit_dir.glob("*.json"):
                if step_file.name == "_unit.json":
                    continue
                raw = json.loads(step_file.read_text(encoding="utf-8"))
                for block in raw.get("blocks") or []:
                    for key in ("audioFile", "image"):
                        if block.get(key):
                            assert (unit_dir / step_file.stem / block[key]).is_file(), (variant, step_file.stem, block[key])


class OpenSuggestionsAndReportTests:
    """
    As ajudas de um momento aberto: os botões de resposta escritos no guião e o
    que o `save_as` guarda.

    Porquê aqui: a ajuda de um aluno de A1/A2 não pode vir do modelo (muda a
    cada sessão e já chegou ao aluno com erros de gramática). Estas são dados,
    validados no carregamento e cobertos por testes.

    O resumo do fim deixou de mostrar as respostas abertas: devolver ao aluno o
    que ele escreveu não lhe ensina nada. O `save_as` continua a guardar o
    facto, para os blocos seguintes do guião lhe pegarem.
    """

    def _open_script(self, check: dict) -> dict:
        """Um guião com um momento aberto montado a partir da verificação dada."""
        return {
            "engine": 2,
            "objective": "answer a question.",
            "blocks": [
                {"id": "ask", "type": "open", "text": "When do you meet people?", "check": check},
                {"id": "end", "type": "summary", "text": "Done!"},
            ],
        }

    def _resolved(self, check: dict) -> dict:
        """O guião do momento aberto, validado e resolvido."""
        with tempfile.TemporaryDirectory() as folder:
            return validate_and_resolve(
                self._open_script(check), step_dir=Path(folder), sheets={},
                read_exercise=_read, gradable_types=GRADABLE_TYPES,
            )

    def _play(self, check: dict, answer: str):
        """Corre o guião até ao fim, respondendo ao momento aberto com o texto dado."""
        script, state, speaker = self._resolved(check), engine.new_state(), FakeSpeaker()
        engine.start(script, state)
        engine.answer_open(script, state, "ask", answer, speaker)
        return state

    # ── as sugestões chegam ao browser ───────────────────────────────────────

    def test_suggestions_travel_in_the_open_event(self):
        """As sugestões de resposta chegam ao evento do momento aberto."""
        state = self._play(
            {"kind": "contains", "any": ["at work"], "suggestions": ["at work", "never"]},
            "I meet people at work.",
        )
        opened = next(e for e in state["events"] if e["kind"] == "open")
        assert opened["suggestions"] == ["at work", "never"]

    def test_an_open_moment_without_suggestions_sends_an_empty_list(self):
        # A chave é opcional: o browser recebe sempre uma lista e não tem de
        # tratar o caso de ela não existir.
        """Um momento sem sugestões envia uma lista vazia."""
        state = self._play({"kind": "contains", "any": ["at work"]}, "I meet people at work.")
        opened = next(e for e in state["events"] if e["kind"] == "open")
        assert opened["suggestions"] == []

    # ── o que o `save_as` guarda, e o que o resumo não mostra ────────────────

    def test_the_answer_is_saved_as_a_fact(self):
        """A resposta fica guardada no facto, como o aluno a escreveu."""
        state = self._play(
            {"kind": "contains", "any": ["at work"], "save_as": "meeting"},
            "  I meet people at work.  ",
        )
        assert state["facts"]["meeting"] == "I meet people at work."

    def test_the_summary_never_repeats_the_answer_back(self):
        # A razão da reescrita do modal: "Encontras pessoas: at work" é a
        # resposta do aluno devolvida em eco, e não lhe ensina nada. O
        # relatório passou a ter só a contagem, o juízo por área e o objectivo.
        """O resumo não devolve ao aluno o que ele escreveu."""
        state = self._play(
            {"kind": "contains", "any": ["at work"], "save_as": "meeting"},
            "I meet people at work.",
        )
        report = state["events"][-1]["report"]
        assert set(report) == {"first_try", "feedback", "objective", "objective_i18n"}
        assert "I meet people at work." not in str(report)

    def test_a_greeting_is_answered_by_the_bot_and_does_not_count(self):
        # Um "Hello there." não é uma resposta: vai ao bot como mensagem e o
        # momento continua à espera.
        """Um cumprimento é respondido pelo bot e não conta como tentativa."""
        check = {"kind": "contains", "any": ["at work"], "save_as": "meeting"}
        script, state, speaker = self._resolved(check), engine.new_state(), FakeSpeaker()
        engine.start(script, state)
        engine.answer_open(script, state, "ask", "Hello there.", speaker)
        assert state["waiting"] == "open"
        assert state["attempts"].get("ask", 0) == 0
        engine.answer_open(script, state, "ask", "I meet them at work.", speaker)
        assert state["facts"]["meeting"] == "I meet them at work."

    def test_a_country_moment_that_never_got_the_fact_leaves_nothing_behind(self):
        # Onde a nova tentativa continua a existir (o código precisa do facto),
        # duas tentativas sem ele seguem e nada fica guardado.
        """Um momento de país que nunca recebeu o facto não deixa facto nenhum."""
        check = {"kind": "country", "save_as": "home_country"}
        script, state, speaker = self._resolved(check), engine.new_state(), FakeSpeaker()
        engine.start(script, state)
        engine.answer_open(script, state, "ask", "Hello there.", speaker)
        engine.answer_open(script, state, "ask", "Hello again.", speaker)
        assert "home_country" not in state["facts"]

    def test_free_and_sentence_checks_also_save_the_answer(self):
        # O `save_as` valia só no `contains`: as respostas destes dois tipos
        # ficavam na sessão sem chegar a lado nenhum.
        """As verificações livres e de frase também guardam a resposta."""
        assert check_open({"kind": "free", "save_as": "note"}, "Anything.", {}, 1).facts == {"note": "Anything."}
        result = check_open({"kind": "sentence", "save_as": "who"}, "She's Brazilian.", {}, 1)
        assert result.facts["who"] == "She's Brazilian."

    # ── validação no carregamento ────────────────────────────────────────────

    def test_bad_suggestions_are_refused(self):
        """Sugestões mal formadas são recusadas na validação."""
        for suggestions in (
            ["only one"],                                   # menos de duas
            ["a", "b", "c", "d", "e"],                       # mais do que quatro
            ["at work", "x" * 60],                           # comprida de mais para um botão
            ["at work", "*never*"],                          # markdown, que chegaria em cru à caixa
            ["at work", "the gap is [[1]]"],                 # marcador de lacuna
            ["at work", "At Work"],                          # repetida
        ):
            with pytest.raises(ScriptError):
                self._resolved({"kind": "contains", "any": ["at work"], "suggestions": suggestions})


class ImageAltTests:
    """
    O texto alternativo de uma imagem não pode responder ao exercício.

    Os textos dos balões, das linhas de desportistas e das imagens dentro dos
    exercícios descrevem as bandeiras pelas cores, e não pelo país: nomear o
    país daria a chave da tabela Sim/Não e da caixa de nacionalidades a quem usa
    leitor de ecrã. É a mesma informação que quem vê a fotografia tem.
    """

    def _alts(self):
        """(ficheiro, texto) de todos os textos alternativos das lições."""
        found = []
        for step_json in sorted(LESSON.rglob("*.json")):
            if step_json.name == "_unit.json" or step_json.parent.name == "_sheets":
                continue
            raw = json.loads(step_json.read_text(encoding="utf-8"))
            if raw.get("engine") != 2:
                continue
            where = step_json.relative_to(LESSON)
            for block in raw.get("blocks") or []:
                if block.get("alt"):
                    found.append((f"{where}:{block['id']}", block["alt"]))
                for piece in block.get("reference") or []:
                    if piece.get("alt"):
                        found.append((f"{where}:{block['id']}", piece["alt"]))
            for exercise in sorted((step_json.parent / step_json.stem).glob("*.txt")):
                for number, line in enumerate(exercise.read_text(encoding="utf-8").splitlines(), start=1):
                    if line.startswith("IMAGE:") and "|" in line:
                        found.append((f"{exercise.relative_to(LESSON)}:{number}", line.split("|", 1)[1]))
        return found

    def test_no_image_alt_names_a_country_or_a_nationality(self):
        """Nenhum texto alternativo nomeia um país ou uma nacionalidade."""
        alts = self._alts()
        assert alts, "nenhum texto alternativo encontrado: o teste deixou de verificar o que devia"
        for where, text in alts:
            assert not find_countries(text), f"{where}: o alt nomeia um país — {text}"
            assert find_nationality(text) is None, f"{where}: o alt nomeia uma nacionalidade — {text}"


class A2FixtureTests:
    """A Introduction do A2 Unit 1 ("People", SB p. 9), pelo livro e pelo método."""

    def _intro(self, variant: str) -> dict:
        """A Introduction do A2 Unit 1, na edição dada."""
        return _script("A2", variant, "lesson_intro")

    def test_the_introduction_is_valid_plays_through_and_hides_answers(self):
        """A Introduction é válida, corre até ao resumo e não deixa respostas nos eventos."""
        for variant in ("uk", "us"):
            script = self._intro(variant)
            state, speaker = engine.new_state(), FakeSpeaker()
            engine.start(script, state)
            for _ in range(40):
                if state["done"]:
                    break
                block = script["blocks"][state["position"]]
                if state["waiting"] == "exercise":
                    answers = {str(q["number"]): q["answer"] for q in block["content"]["questions"]}
                    result, _events = engine.grade(script, state, block["id"], answers, "first")
                    assert result["all_correct"], (variant, block["id"], result["results"])
                    engine.continue_block(script, state, block["id"])
                elif state["waiting"] == "open":
                    engine.answer_open(script, state, block["id"], "I meet people at work.", speaker)
                else:
                    engine.continue_block(script, state, block["id"])
            assert state["done"], variant
            for event in state["events"]:
                if event["kind"] == "exercise":
                    assert "answers" not in event["content"]
                    for question in event["content"].get("questions") or []:
                        assert "answer" not in question and "accepted" not in question

    def test_it_opens_with_the_four_can_do_objectives_of_the_unit(self):
        """A abertura lista os quatro can do da unidade."""
        for variant in ("uk", "us"):
            first = self._intro(variant)["blocks"][0]
            assert first["type"] == "say" and "**Unit 1: People!**" in first["text"]
            assert "**Introduction**" in first["text"]
            for can_do in ("talk about where you're from", "talk about people you know",
                           "ask for and give information", "write an online profile"):
                assert f"- {can_do}" in first["text"], (variant, can_do)

    def test_the_photo_is_beside_the_exercise_and_appears_once(self):
        # A fotografia é o material de apoio do exercício que pergunta sobre
        # ela: ao lado das perguntas, e não num bloco acima que obriga a subir.
        # Uma só vez — nunca no bloco e na referência ao mesmo tempo.
        """A fotografia está ao lado do exercício e aparece uma só vez."""
        for variant in ("uk", "us"):
            blocks = self._intro(variant)["blocks"]
            assert not [b for b in blocks if b["type"] == "picture"], variant
            com_imagem = [b for b in blocks
                          if any(p.get("type") == "image" for p in b.get("reference") or [])]
            assert [b["type"] for b in com_imagem] == ["exercise"], variant
            assert _photos(self._intro(variant)) == ["a2_u1_sports_fans.png"], variant

    def test_the_flags_answer_key_matches_the_photo(self):
        # As bandeiras que se vêem na fotografia das fixtures. Os Países Baixos
        # estão na do livro e **não** nesta: a rapariga ao centro não tem
        # bandeira pintada.
        """A chave das bandeiras corresponde ao que a fotografia mostra."""
        for variant in ("uk", "us"):
            usa = "the U.S." if variant == "us" else "the USA"
            uk = "the U.K." if variant == "us" else "the UK"
            block = next(b for b in self._intro(variant)["blocks"] if b.get("file") == "countries_in_the_photo.txt")
            key = {q["stem"]: q["answer"] for q in block["content"]["questions"]}
            assert key == {"Italy": "A", "Japan": "B", "Germany": "A",
                           "France": "B", uk: "B", "Spain": "A", usa: "A"}, variant
            assert "Netherlands" not in json.dumps(block["content"])
            # O México fica de fora: na fotografia o verde-branco-vermelho está numa pulseira,
            # sem águia à vista, e não se distingue da Itália.
            assert "Mexico" not in json.dumps(block["content"])

    def test_the_feelings_have_one_possible_answer_each(self):
        # Cada frase ancora-se no seu oposto, *bored* e *sad*: sem isso, *excited* e *happy*
        # serviriam nos dois itens.
        """Cada frase de sentimento tem uma só resposta possível."""
        for variant in ("uk", "us"):
            block = next(b for b in self._intro(variant)["blocks"] if b.get("file") == "how_they_feel.txt")
            by_answer = {q["answer"]: q["stem"] for q in block["content"]["questions"]}
            assert "aren't bored" in by_answer["excited"], variant
            assert "aren't sad" in by_answer["happy"], variant

    def test_the_open_moment_has_the_ideas_of_the_book_before_the_answer(self):
        # No livro a pergunta b é de conversa, com as ideias impressas ao lado.
        # A pista do `check` só aparece depois de falhar: as ideias têm de estar
        # no enunciado, antes de o aluno responder.
        """O momento aberto traz as ideias do livro antes da resposta."""
        for variant in ("uk", "us"):
            block = next(b for b in self._intro(variant)["blocks"] if b["type"] == "open")
            holiday = "on vacation" if variant == "us" else "on holiday"
            course = "in a language class" if variant == "us" else "on a language course"
            for idea in (holiday, course, "at work", "at parties", "never"):
                assert f"- {idea}" in block["text"], (variant, idea)
            assert block["check"]["suggestions"][1] == holiday
            assert block["check"]["save_as"] == "meeting"

    def test_the_two_variants_never_use_the_other_edition_wording(self):
        """Nenhuma das edições usa as palavras da outra."""
        wrong = {"uk": ("the U.S.", "the U.K.", "on vacation", "in a language class", "color"),
                 "us": ("the USA", "the UK", "on holiday", "on a language course", "colour")}
        for variant in ("uk", "us"):
            unit_dir = LESSON / "A2" / variant / "unit_1"
            text = (unit_dir / "lesson_intro.json").read_text(encoding="utf-8")
            for exercise in sorted((unit_dir / "lesson_intro").glob("*.txt")):
                text += exercise.read_text(encoding="utf-8")
            for term in wrong[variant]:
                assert term not in text, (variant, term)


class A2VocabularyTests:
    """
    O Vocabulary do A2 Unit 1 (Vocabulary Focus 1A e 1B): o mapa-mundo, as
    partes do mundo, os adjectivos e os seus cartões.
    """

    def _block(self, variant: str, file: str) -> dict:
        """O bloco do guião de vocabulário com o ficheiro dado."""
        return next(b for b in _script("A2", variant, "vocabulary")["blocks"] if b.get("file") == file)

    def test_the_map_has_twenty_items_in_both_editions(self):
        # A Tailândia está na tabela das duas edições, por isso as duas têm vinte itens.
        """O mapa-mundo tem vinte itens nas duas edições."""
        for variant in ("uk", "us"):
            questions = self._block(variant, "world_map.txt")["content"]["questions"]
            assert len(questions) == 20, variant
            assert questions[18]["answer"] == "Thailand", variant
            sheet = _sheets(LESSON / "A2" / variant / "unit_1")["vocabulary"]
            assert "Thailand" in json.dumps(sheet), variant

    def test_the_list_of_countries_is_not_in_the_order_of_the_answers(self):
        # Pela ordem dos números, o aluno copiava a lista de cima para baixo.
        """A lista de países não está pela ordem das respostas."""
        for variant in ("uk", "us"):
            content = self._block(variant, "world_map.txt")["content"]
            listed = re.findall(r"\*([^*]+)\*", content["instructions"].split("Use these countries:")[1])
            assert listed == sorted(listed, key=str.lower), variant
            assert listed != [q["answer"] for q in content["questions"]], variant

    def test_both_spellings_of_the_usa_and_the_uk_are_accepted(self):
        """As duas grafias dos nomes curtos dos Estados Unidos e do Reino Unido são aceites."""
        for variant in ("uk", "us"):
            questions = self._block(variant, "world_map.txt")["content"]["questions"]
            usa = {questions[0]["answer"], *questions[0]["accepted"]}
            uk = {questions[3]["answer"], *questions[3]["accepted"]}
            assert {"the USA", "the U.S.", "the US"} <= usa, variant
            assert {"the UK", "the U.K."} <= uk, variant

    def test_no_letter_on_the_map_answers_its_own_option(self):
        # Uma letra de item que coincide com a letra da sua opção dá a resposta.
        """Nenhuma letra de item coincide com a letra da sua opção."""
        for variant in ("uk", "us"):
            content = self._block(variant, "parts_of_the_world.txt")["content"]
            pairs = [(content["example"]["stem"], content["example"]["answer"])]
            pairs += [(q["stem"], q["answer"]) for q in content["questions"]]
            assert all(letter.upper() != option for letter, option in pairs), (variant, pairs)

    def test_the_adjective_exercises_come_before_their_card(self):
        # O cartão tem as colunas "Very good / Not very good" e "Adjective /
        # Opposite": à vista por cima dos exercícios, era a chave deles.
        """Os exercícios de adjectivos aparecem antes do cartão que os resolveria."""
        for variant in ("uk", "us"):
            ids = [b["id"] for b in _script("A2", variant, "vocabulary")["blocks"]]
            assert ids.index("good_or_not") < ids.index("opposites") < ids.index("card_adjectives"), variant

    def test_the_very_good_exercise_has_no_example_that_answers_an_item(self):
        """O exemplo do exercício não responde a nenhum dos itens."""
        for variant in ("uk", "us"):
            content = self._block(variant, "very_good_or_not.txt")["content"]
            assert content["example"] is None, variant

    def test_the_opposites_are_not_solved_by_elimination(self):
        # Com a caixa de quatro palavras, o último item saía sozinho.
        """O exercício de opostos não se resolve por eliminação."""
        for variant in ("uk", "us"):
            block = self._block(variant, "opposites.txt")
            assert block["exercise_type"] == "gap_multiple_choice", variant
            for question in block["content"]["questions"]:
                assert len(question["options"]) == 3 and question["clue"], (variant, question["number"])


class A2GrammarTests:
    """
    O Grammar do A2 Unit 1 (Grammar Focus 1A e 1B, pp. 138–139; 1A §3, 1B §4):
    as formas negativas, a tabela de respostas curtas, os cartões e a ausência
    de sobreposição com o Progress Check.
    """

    def _grammar(self, variant: str) -> dict:
        """O guião de gramática do A2 Unit 1, na edição dada."""
        return _script("A2", variant, "grammar_in_context")

    def _block(self, variant: str, file: str) -> dict:
        """O bloco do guião de gramática com o identificador dado."""
        return next(b for b in self._grammar(variant)["blocks"] if b.get("file") == file)

    def test_the_grammar_is_valid_plays_through_and_hides_answers(self):
        """O step é válido, corre até ao resumo e não deixa respostas nos eventos."""
        for variant in ("uk", "us"):
            script = self._grammar(variant)
            open_answers = {"about_me": "I'm a student. I'm not from Spain.",
                            "people": "My friend Camilla is British."}
            state, speaker = engine.new_state(), FakeSpeaker()
            engine.start(script, state)
            for _ in range(60):
                if state["done"]:
                    break
                block = script["blocks"][state["position"]]
                if state["waiting"] == "exercise":
                    answers = {str(q["number"]): q["answer"] for q in block["content"]["questions"]}
                    result, _events = engine.grade(script, state, block["id"], answers, "first")
                    assert result["all_correct"], (variant, block["id"], result["results"])
                    engine.continue_block(script, state, block["id"])
                elif state["waiting"] == "open":
                    engine.answer_open(script, state, block["id"], open_answers[block["id"]], speaker)
                else:
                    engine.continue_block(script, state, block["id"])
            assert state["done"], variant
            for event in state["events"]:
                if event["kind"] == "exercise":
                    assert "answers" not in event["content"]
                    for question in event["content"].get("questions") or []:
                        assert "answer" not in question and "accepted" not in question
            # As duas respostas abertas ficam guardadas nos factos, pelo nome
            # que o `save_as` de cada momento indica. O resumo não as mostra.
            assert state["facts"]["about_me"] == open_answers["about_me"], variant
            assert state["facts"]["person"] == open_answers["people"], variant

    def test_the_negative_open_moment_accepts_every_negative_form(self):
        # O `contains` não casava com "'m not" dentro de "I'm not" (a expressão
        # começava por apóstrofo, colado a uma letra): a resposta certa dava
        # nova tentativa e não chegava ao resumo.
        """O momento aberto aceita todas as formas negativas, e também as respostas sem negativa."""
        for variant in ("uk", "us"):
            check = next(b for b in self._grammar(variant)["blocks"] if b["id"] == "about_me")["check"]
            for answer in ("I'm not from Spain.", "I am not a teacher.", "My city isn't big.",
                           "We aren't sisters.", "She's not here.", "They're not Italian."):
                assert check_open(check, answer, {}, 1).status == "ok", (variant, answer)
            # Sem uma negativa, a resposta segue na mesma, com o exemplo como acrescento.
            without = check_open(check, "I'm a student.", {}, 1)
            assert without.status == "ok" and without.praise.startswith("Good answer!"), variant

    def test_every_sheet_section_is_shown_by_a_card_in_the_order_of_the_sheet(self):
        """Cada secção da ficha é mostrada por um cartão, pela ordem da ficha."""
        for variant in ("uk", "us"):
            sheet = _sheets(LESSON / "A2" / variant / "unit_1")["grammar"]
            cards = [b["card"]["section_id"] for b in self._grammar(variant)["blocks"] if b["type"] == "card"]
            assert cards == [section["id"] for section in sheet["sections"]], variant

    def test_the_step_has_no_audio(self):
        # 01.07 e 01.14 são listen and repeat; 01.13 e 01.15, listen and check.
        """O step não tem áudio nenhum."""
        for variant in ("uk", "us"):
            for block in self._grammar(variant)["blocks"]:
                assert not block.get("audioFile"), (variant, block["id"])

    def test_no_lesson_uses_the_progress_check_conversation(self):
        # A conversa 01.06 (o Thomas de Rouen, as amigas no hotel, o café antes do jogo) é o
        # listening do Progress Check da unidade: não pode aparecer na lição.
        """Nenhum step usa a conversa que é o listening do Progress Check."""
        for variant in ("uk", "us"):
            unit = LESSON / "A2" / variant / "unit_1"
            texts = [path.read_text(encoding="utf-8") for path in unit.rglob("*") if path.suffix in (".json", ".txt")]
            for phrase in ("Rouen", "how about a coffee", "isn't on yet"):
                assert not any(phrase in text for text in texts), (variant, phrase)
        assert not (LESSON / "A2" / "uk" / "unit_1" / "grammar_in_context" / "conversation.txt").exists()

    def test_the_yes_no_table_pairs_each_question_with_its_answer(self):
        # O britânico do livro dá "Are you ready? — Yes, you are."; nas duas
        # edições a app dá os pares do americano.
        """A tabela de sim e não emparelha cada pergunta com a sua resposta curta."""
        for variant in ("uk", "us"):
            section = next(s for s in _sheets(LESSON / "A2" / variant / "unit_1")["grammar"]["sections"]
                           if s["id"] == "be_questions")
            table = next(b for b in section["blocks"] if b["type"] == "table" and len(b["columns"]) == 3)
            rows = {row[0]: row[1] for row in table["rows"]}
            assert rows["**Are** you ready?"] == "Yes, I **am**.", variant
            assert rows["**Am** I late?"] == "Yes, you **are**.", variant

    def test_each_edition_gives_its_own_negative_contraction_first(self):
        # O britânico ensina *isn't*, o americano *'s not*; depois de um pronome
        # as duas contam.
        """Cada edição põe a sua contracção negativa em primeiro lugar."""
        for variant, first, other in (("uk", "isn't", "'s not"), ("us", "'s not", "isn't")):
            question = self._block(variant, "positive_negative.txt")["content"]["questions"][0]
            assert question["answer"] == first and question["accepted"] == [other], variant

    def test_re_is_never_accepted_after_names_or_a_plural_noun(self):
        # A Tip do primeiro cartão: *Tom and Jo're* está errado.
        """A forma *'re* não é aceite depois de nomes nem de um nome no plural."""
        cases = {"positive_negative.txt": (5, 8), "conversations.txt": (4,)}
        for variant in ("uk", "us"):
            for file, numbers in cases.items():
                questions = {q["number"]: q for q in self._block(variant, file)["content"]["questions"]}
                for number in numbers:
                    forms = [questions[number]["answer"], *questions[number]["accepted"]]
                    assert not any(form.startswith("'re") for form in forms), (variant, file, number, forms)
            add_be = self._block(variant, "add_be.txt")["content"]["questions"]
            for question in (add_be[1], add_be[3]):
                for form in [question["answer"], *question["accepted"]]:
                    assert "'re" not in form, (variant, form)

    def test_the_tip_about_names_comes_before_the_first_exercise_that_needs_it(self):
        """A dica sobre nomes aparece antes do primeiro exercício que precisa dela."""
        for variant in ("uk", "us"):
            blocks = self._grammar(variant)["blocks"]
            ids = [b["id"] for b in blocks]
            card = blocks[ids.index("card_positive_negative")]["card"]
            assert "Tom and Jo're my friends." in json.dumps(card), variant
            assert ids.index("card_positive_negative") < ids.index("positive_negative"), variant

    def test_the_old_flow_grammar_is_gone(self):
        """Não sobra nenhum ficheiro do fluxo antigo da gramática."""
        for variant in ("uk", "us"):
            raw = json.loads((LESSON / "A2" / variant / "unit_1" / "grammar_in_context.json").read_text(encoding="utf-8"))
            assert raw["engine"] == 2 and "points" not in raw, variant


class A2ReadingTests:
    """
    O Reading do A2 Unit 1: os perfis do *Now Photo!* (1B §1 e §2, pp. 12–13).
    """

    NAMES = ["Suzi", "James", "Alex", "Saddah"]

    def _reading(self, variant: str) -> dict:
        """O guião de leitura do A2 Unit 1, na edição dada."""
        return _script("A2", variant, "reading")

    def _block(self, variant: str, block_id: str) -> dict:
        """O bloco do guião de leitura com o identificador dado."""
        return next(b for b in self._reading(variant)["blocks"] if b["id"] == block_id)

    def test_the_reading_is_valid_plays_through_and_hides_answers(self):
        """O step é válido, corre até ao resumo e não deixa respostas nos eventos."""
        for variant in ("uk", "us"):
            script = self._reading(variant)
            state = engine.new_state()
            engine.start(script, state)
            for _ in range(40):
                if state["done"]:
                    break
                block = script["blocks"][state["position"]]
                if state["waiting"] == "exercise":
                    answers = {str(q["number"]): q["answer"] for q in block["content"]["questions"]}
                    result, _events = engine.grade(script, state, block["id"], answers, "first")
                    assert result["all_correct"], (variant, block["id"], result["results"])
                engine.continue_block(script, state, block["id"])
            assert state["done"], variant
            for event in state["events"]:
                if event["kind"] == "exercise":
                    assert "answers" not in event["content"]
                    for question in event["content"].get("questions") or []:
                        assert "answer" not in question and "accepted" not in question

    def test_the_four_photos_appear_once_next_to_the_matching(self):
        """As quatro fotografias aparecem uma vez cada, ao lado do exercício de correspondência."""
        for variant in ("uk", "us"):
            blocks = self._reading(variant)["blocks"]
            with_images = [b["id"] for b in blocks if any(r["type"] == "image" for r in b.get("reference") or [])]
            assert with_images == ["match_photos"], variant
            assert not any(b["type"] == "picture" for b in blocks), variant
            images = [r["image"] for r in self._block(variant, "match_photos")["reference"] if r["type"] == "image"]
            assert images == [f"a2_u1_now_photo_{letter}.png" for letter in "abcd"], variant

    def test_each_option_has_the_letter_of_its_photo(self):
        # A letra de cada opção é a da sua fotografia, para o botão na grelha corresponder ao
        # que o aluno vê. A chave é a do livro: Suzi→c, James→d, Alex→a, Saddah→b, o que deixa
        # as respostas fora da ordem dos itens.
        """A letra de cada opção é a da sua fotografia, e a chave é a do livro."""
        for variant in ("uk", "us"):
            content = self._block(variant, "match_photos")["content"]
            options = content["options"]
            assert options == {letter: f"photo {letter.lower()}" for letter in "ABCD"}, variant
            key = {q["stem"]: options[q["answer"]] for q in content["questions"]}
            assert key == {"Suzi": "photo c", "James": "photo d", "Alex": "photo a", "Saddah": "photo b"}, variant
            answers = "".join(q["answer"] for q in content["questions"])
            assert not any(answer == "ABCD"[i] for i, answer in enumerate(answers)), (variant, answers)

    def test_the_profiles_are_one_text_everywhere_and_the_recording_reads_it(self):
        """Os perfis são um só texto em todo o lado, e é esse que a gravação manda ler."""
        for variant in ("uk", "us"):
            blocks = self._reading(variant)["blocks"]
            texts = [next(r for r in b["reference"] if r["type"] == "posts") for b in blocks if b.get("reference")]
            assert len(texts) == 5 and all(text == texts[0] for text in texts), variant
            assert [post["name"] for post in texts[0]["posts"]] == self.NAMES, variant
            recordings = [b for b in blocks if b["type"] == "recording"]
            assert len(recordings) == 1 and recordings[0]["reference"] == [texts[0]], variant

    def test_each_edition_has_its_own_profiles(self):
        """Cada edição tem os seus perfis."""
        words = {"uk": ("lovely", "Sydney", "pleasant", "brilliant", "on holiday", "colleague"),
                 "us": ("wonderful", "San Francisco", "nice guy", "great doctor", "on vacation", "coworker")}
        for variant, own in words.items():
            other = words["us" if variant == "uk" else "uk"]
            text = json.dumps(self._block(variant, "read_aloud")["reference"])
            assert all(word in text for word in own), variant
            assert not any(word in text for word in other), variant

    def test_every_adjective_goes_to_the_group_the_card_gives_it(self):
        # O exercício (2b) e o cartão (a ficha `vocabulary`) dizem o mesmo.
        """Cada adjectivo pertence ao grupo que o cartão lhe dá."""
        for variant in ("uk", "us"):
            sheet = _sheets(LESSON / "A2" / variant / "unit_1")["vocabulary"]
            section = next(s for s in sheet["sections"] if s["id"] == "personality_adjectives")
            # A secção abre com a lista de palavras e a tabela vem a seguir: procura-se pelo tipo.
            table = next(b for b in section["blocks"] if b["type"] == "table")
            group_of = {row[0]["text"] if isinstance(row[0], dict) else row[0]: group["label"]
                        for group in table["groups"] for row in group["rows"]}
            content = self._block(variant, "adjective_groups")["content"]
            items = [content["example"], *content["questions"]]
            for item in items:
                word = re.search(r"\*\*(.+?)\*\*", item["stem"]).group(1)
                options = item.get("options") or {}
                assert options[item["answer"]] == group_of[word], (variant, word)

    def test_the_card_comes_after_the_adjectives_and_is_from_the_vocabulary_sheet(self):
        """O cartão aparece depois dos adjectivos e vem da ficha de vocabulário."""
        for variant in ("uk", "us"):
            blocks = self._reading(variant)["blocks"]
            ids = [b["id"] for b in blocks]
            card = blocks[ids.index("card_adjectives")]["card"]
            assert (card["sheet"], card["section_id"]) == ("vocabulary", "personality_adjectives"), variant
            assert ids.index("adjective_groups") < ids.index("card_adjectives") < ids.index("read_aloud"), variant

    def test_nice_is_not_asked_in_the_american_edition(self):
        # O grupo chama-se *nice*: a pergunta respondia-se pelo nome do grupo.
        """O adjectivo *nice* não é perguntado na edição americana."""
        stems = [q["stem"] for q in self._block("us", "adjective_groups")["content"]["questions"]]
        assert not any("**nice**" in stem for stem in stems)
        assert len(stems) == 7
        assert len(self._block("uk", "adjective_groups")["content"]["questions"]) == 9

    def test_the_photo_texts_do_not_say_whose_photo_it_is(self):
        """Os textos das fotografias não dizem de quem é cada uma."""
        for variant in ("uk", "us"):
            for piece in self._block(variant, "match_photos")["reference"]:
                if piece["type"] == "image":
                    for name in self.NAMES + ["Claudia", "Eric", "Tom", "Maram"]:
                        assert name not in piece["alt"], (variant, name)

    def test_the_old_flow_reading_is_gone(self):
        """Não sobra nenhum ficheiro do fluxo antigo da leitura."""
        for variant in ("uk", "us"):
            raw = json.loads((LESSON / "A2" / variant / "unit_1" / "reading.json").read_text(encoding="utf-8"))
            assert raw["engine"] == 2 and "fullText" not in raw, variant


class A2ListeningTests:
    """
    O Listening do A2 Unit 1: a conversa 01.02 (1A §1) e a 01.12/01.10 (1B §3).
    """

    def _listening(self, variant: str) -> dict:
        """O guião de compreensão oral do A2 Unit 1, na edição dada."""
        return _script("A2", variant, "listening")

    def _block(self, variant: str, block_id: str) -> dict:
        """O bloco do guião de compreensão oral com o identificador dado."""
        return next(b for b in self._listening(variant)["blocks"] if b["id"] == block_id)

    def test_the_listening_is_valid_plays_through_and_hides_answers(self):
        """O step é válido, corre até ao resumo e não deixa respostas nos eventos."""
        for variant in ("uk", "us"):
            script = self._listening(variant)
            state = engine.new_state()
            engine.start(script, state)
            for _ in range(40):
                if state["done"]:
                    break
                block = script["blocks"][state["position"]]
                if state["waiting"] == "exercise":
                    answers = {str(q["number"]): q["answer"] for q in block["content"]["questions"]}
                    result, _events = engine.grade(script, state, block["id"], answers, "first")
                    assert result["all_correct"], (variant, block["id"], result["results"])
                engine.continue_block(script, state, block["id"])
            assert state["done"], variant
            for event in state["events"]:
                if event["kind"] == "exercise":
                    assert "answers" not in event["content"]
                    for question in event["content"].get("questions") or []:
                        assert "answer" not in question and "accepted" not in question

    def test_the_questions_come_before_the_transcript(self):
        # Cada áudio é ouvido dentro dos exercícios, que trazem o seu leitor com
        # três reproduções; a transcrição só vem depois deles.
        """Cada áudio é exercícios primeiro e transcrição no fim."""
        for variant in ("uk", "us"):
            blocks = self._listening(variant)["blocks"]
            for audio in ("meeting.mp3", "friends.mp3"):
                kinds = [(b["type"], b.get("plays")) for b in blocks if b.get("audioFile") == audio]
                assert kinds[-1][0] == "card", (variant, audio, kinds)
                assert all(kind == ("exercise", 3) for kind in kinds[:-1]) and len(kinds) == 3, (variant, audio)

    def test_nothing_is_recorded_in_the_listening(self):
        """O step não tem bloco de gravação."""
        for variant in ("uk", "us"):
            assert not any(b["type"] in ("recording", "spoken") for b in self._listening(variant)["blocks"])

    def test_the_gaps_are_the_transcript_of_the_card(self):
        # O 1d e o cartão são a mesma conversa: com as respostas nas lacunas,
        # as falas do exercício são as do cartão.
        """As lacunas correspondem à transcrição do cartão."""
        for variant in ("uk", "us"):
            content = self._block(variant, "meeting_gaps")["content"]
            answers = {q["number"]: q["answer"] for q in content["questions"]}
            filled = [re.sub(r"\[\[(\d+)\]\]", lambda m: answers[int(m.group(1))], line["text"])
                      for line in content["lines"]]
            card = self._block(variant, "meeting_script")["card"]["blocks"][0]["lines"]
            assert filled == [line["text"] for line in card], variant
            assert [line["speaker"] for line in content["lines"]] == [line["speaker"].upper() for line in card]

    def test_each_edition_has_its_own_conversations(self):
        """Cada edição tem as suas conversas."""
        own = {"uk": ("Thomas", "Lena", "Russia", "St Petersburg", "Are they Spanish?", "No, they aren't."),
               "us": ("André", "Valentina", "Colombia", "Cartagena", "Are they Brazilian?", "No, they're not.")}
        for variant, words in own.items():
            other = own["us" if variant == "uk" else "uk"]
            text = json.dumps([self._block(variant, "meeting_script")["card"],
                               self._block(variant, "friends_script")["card"]], ensure_ascii=False)
            assert all(word in text for word in words), variant
            assert not any(word in text for word in other), variant

    def test_the_nationalities_are_the_ones_the_conversations_give(self):
        # O áudio diz o país (Poland, Mexico, Spain) e o aluno escreve a nacionalidade.
        """As nacionalidades perguntadas são as que as conversas dão."""
        for variant in ("uk", "us"):
            answers = [q["answer"] for q in self._block(variant, "friends_nationality")["content"]["questions"]]
            assert answers == ["Polish", "Mexican", "Spanish"], variant
            text = json.dumps(self._block(variant, "friends_script")["card"])
            assert all(country in text for country in ("Poland", "Mexico", "Spain")), variant

    def test_the_adjectives_are_taught_before_in_the_reading(self):
        # *friendly*, *great* e *cool* estão no cartão do Reading.
        """Os adjectivos usados já tinham sido ensinados na leitura."""
        for variant in ("uk", "us"):
            sheet = _sheets(LESSON / "A2" / variant / "unit_1")["vocabulary"]
            section = json.dumps(next(s for s in sheet["sections"] if s["id"] == "personality_adjectives"))
            for question in self._block(variant, "friends_personality")["content"]["questions"]:
                assert f'"{question["answer"]}"' in section, (variant, question["answer"])

    def test_the_old_flow_listening_is_gone(self):
        """Não sobra nenhum ficheiro do fluxo antigo da compreensão oral."""
        for variant in ("uk", "us"):
            raw = json.loads((LESSON / "A2" / variant / "unit_1" / "listening.json").read_text(encoding="utf-8"))
            assert raw["engine"] == 2, variant
            assert "a2_u1_listening" not in json.dumps(raw), variant


class A2SpeakingTests:
    """
    O Speaking do A2 Unit 1 (1C *Everyday English* e a Communication 1C).

    O britânico passa-se num ginásio, com o Leo e a Sonia, e o americano num
    hotel, com a Jenny e o Richard.
    """

    def _speaking(self, variant: str) -> dict:
        """O guião de speaking do A2 Unit 1, na edição dada."""
        return _script("A2", variant, "speaking")

    def _block(self, variant: str, block_id: str) -> dict:
        """O bloco do guião de speaking com o identificador dado."""
        return next(b for b in self._speaking(variant)["blocks"] if b["id"] == block_id)

    def test_the_speaking_is_valid_plays_through_and_hides_answers(self):
        """O step é válido, corre até ao resumo e não deixa respostas nos eventos."""
        for variant in ("uk", "us"):
            script = self._speaking(variant)
            state, speaker = engine.new_state(), FakeSpeaker()
            engine.start(script, state)
            for _ in range(60):
                if state["done"]:
                    break
                block = script["blocks"][state["position"]]
                if state["waiting"] == "exercise":
                    answers = {str(q["number"]): q["answer"] for q in block["content"]["questions"]}
                    result, _events = engine.grade(script, state, block["id"], answers, "first")
                    assert result["all_correct"], (variant, block["id"], result["results"])
                    engine.continue_block(script, state, block["id"])
                elif state["waiting"] == "spoken":
                    said = {p["number"]: " ".join(p.get("targets") or []) for p in block["content"]["phases"]}
                    engine.spoken_finish(script, state, block["id"], said, speaker)
                    engine.continue_block(script, state, block["id"])
                else:
                    engine.continue_block(script, state, block["id"])
            assert state["done"], variant
            for event in state["events"]:
                if event["kind"] == "exercise":
                    assert "answers" not in event["content"]
                    for question in event["content"].get("questions") or []:
                        assert "answer" not in question and "accepted" not in question

    def test_the_receptionist_never_says_the_students_expressions(self):
        # As expressões-alvo são do aluno: se o bot as disser, deixa de haver o que praticar.
        """Na conversa modelo, o bot não diz nenhuma das expressões-alvo do aluno."""
        for variant in ("uk", "us"):
            content = self._block(variant, "spoken")["content"]
            targets = [t.lower() for t in content["targets"]]
            for line in content["model"]:
                if line["speaker"] == "RECEPTIONIST":
                    assert not any(t in line["text"].lower() for t in targets), (variant, line["text"])

    def test_the_student_is_the_visitor_not_the_receptionist_of_the_practice(self):
        # No Practice (asking_for_information_spoken) o aluno é o recepcionista
        # de uma escola de línguas; a lição dá-lhe o outro papel.
        """O papel do aluno é o do visitante, e não o do rececionista do Practice."""
        for variant in ("uk", "us"):
            content = self._block(variant, "spoken")["content"]
            assert "music school" in content["situation"] and "AngloBot is the receptionist" in content["situation"]
            assert "You are the visitor." in content["instructions"], variant

    def test_every_target_is_taught_before_the_spoken_part(self):
        # No americano, o 2d ensina *class* e não *lesson*: com
        # *lesson* nos alvos, *When's the first class?* contava como falhado.
        # Os exercícios contam como o aluno os deixa, com as respostas nas
        # lacunas: *Where's the lesson* só aparece no 2d britânico com o
        # *where's* escrito pelo aluno.
        """Todas as expressões-alvo são ensinadas antes da parte falada."""
        for variant in ("uk", "us"):
            blocks = self._speaking(variant)["blocks"]
            earlier = blocks[:[b["id"] for b in blocks].index("spoken")]
            completed = [derived._completed_pieces(b) for b in earlier if b["type"] == "exercise"]
            before = json.dumps([earlier, completed], ensure_ascii=False).lower()
            for target in self._block(variant, "spoken")["content"]["targets"]:
                assert target.lower() in before, (variant, target)

    def test_the_transcript_comes_after_the_exercises_it_would_answer(self):
        # A conversa tem as frases do 2a, do 2b e do 4a.
        """A transcrição aparece depois dos exercícios que resolveria."""
        for variant in ("uk", "us"):
            ids = [b["id"] for b in self._speaking(variant)["blocks"]]
            for exercise in ("booking_want", "booking_true_false", "who_says", "match_answers", "checking", "meaning"):
                assert ids.index(exercise) < ids.index("booking_script"), (variant, exercise)

    def test_the_audio_goes_with_its_transcript_in_the_step_modal(self):
        # Sem o cartão da transcrição, o áudio do `listen` agarrava-se ao
        # cartão Checking understanding (no americano, o hotel ao lado do Leo).
        """No material de estudo, o áudio vai acompanhado da sua transcrição."""
        titles = {"uk": "At the gym", "us": "At the hotel"}
        for variant in ("uk", "us"):
            sections = derived.step_content_sections(self._speaking(variant))
            with_audio = [s["title"] for s in sections if s["audio"]]
            assert with_audio == [titles[variant]], (variant, with_audio)

    def test_each_edition_has_its_own_story(self):
        """Cada edição tem a sua história."""
        own = {"uk": ("Sonia", "Leo", "Studio 1", "Seymour"), "us": ("Jenny", "Richard", "second floor", "Taylor")}
        for variant, words in own.items():
            other = own["us" if variant == "uk" else "uk"]
            text = json.dumps(self._block(variant, "booking_script")["card"], ensure_ascii=False)
            assert all(word in text for word in words), variant
            assert not any(word in text for word in other[2:]), variant

    def test_no_pair_is_the_progress_check_answer(self):
        # O item 1 do listening do Progress Check tem a resposta *I'd like to
        # do/take a computer class* — o par do 2d do livro. O 2d usa outro curso.
        """Nenhum par pergunta/resposta é o do Progress Check."""
        for variant in ("uk", "us"):
            unit = LESSON / "A2" / variant / "unit_1"
            texts = [path.read_text(encoding="utf-8") for path in (unit / "speaking").glob("*.txt")]
            texts += [(unit / "speaking.json").read_text(encoding="utf-8"),
                      (unit / "_sheets" / "speaking.json").read_text(encoding="utf-8")]
            assert not any("computer class" in t or "computer course" in t for t in texts), variant

    def test_the_who_says_clues_do_not_name_the_answer(self):
        """As pistas do exercício de quem diz o quê não nomeiam a resposta."""
        for variant in ("uk", "us"):
            for question in self._block(variant, "who_says")["content"]["questions"]:
                clue = question["clue"].lower()
                assert not any(word in clue for word in ("visitor", "guest", "receptionist")), (variant, clue)

    def test_every_sheet_section_is_shown_by_a_card(self):
        """Cada secção da ficha é mostrada por um cartão."""
        for variant in ("uk", "us"):
            sheet = _sheets(LESSON / "A2" / variant / "unit_1")["speaking"]
            cards = [b["card"]["section_id"] for b in self._speaking(variant)["blocks"]
                     if b["type"] == "card" and b["card"].get("sheet") == "speaking"]
            assert cards == [section["id"] for section in sheet["sections"]], variant

    def test_the_old_flow_speaking_is_gone(self):
        """Não sobra nenhum ficheiro do fluxo antigo do speaking."""
        for variant in ("uk", "us"):
            raw = json.loads((LESSON / "A2" / variant / "unit_1" / "speaking.json").read_text(encoding="utf-8"))
            assert raw["engine"] == 2 and "conversationScenario" not in raw, variant


class A2WritingTests:
    """O Writing do A2 Unit 1 (1D *Skills for writing*, pp. 16–17)."""

    def _writing(self, variant: str) -> dict:
        """O guião de escrita do A2 Unit 1, na edição dada."""
        return _script("A2", variant, "writing")

    def _block(self, variant: str, block_id: str) -> dict:
        """O bloco do guião de escrita com o identificador dado."""
        return next(b for b in self._writing(variant)["blocks"] if b["id"] == block_id)

    def test_carla_and_the_first_day_track_are_not_in_the_lesson(self):
        # O listening 2, opção 1, do Progress Check é a faixa do 1c/1d (01.25 /
        # 01.22), e o item 1 pergunta onde a Carla estuda — o perfil dela dizia-o.
        """A personagem e a faixa do Progress Check não aparecem na lição."""
        for variant in ("uk", "us"):
            unit = LESSON / "A2" / variant / "unit_1"
            texts = [path.read_text(encoding="utf-8") for path in unit.rglob("*") if path.suffix in (".json", ".txt")]
            for name in ("Carla", "Masato", "Orhan", "Marisa"):
                assert not any(name in text for text in texts), (variant, name)

    def test_the_profile_is_one_text_in_the_card_and_next_to_the_writing(self):
        """O perfil é um só texto, no cartão e ao lado da escrita."""
        for variant in ("uk", "us"):
            card = self._block(variant, "profile")["card"]["blocks"]
            assert self._block(variant, "my_profile")["reference"] == card, variant
            assert card[0]["type"] == "posts" and card[0]["posts"][0]["name"] == "Kate Marks", variant

    def test_every_capital_letter_question_can_be_checked_in_kates_profile(self):
        # Não há pergunta de *names of sports*: essa confirma-se no perfil da
        # Carla, que a lição não usa.
        """Todas as perguntas sobre maiúsculas se confirmam no perfil mostrado."""
        for variant in ("uk", "us"):
            stems = [q["stem"] for q in self._block(variant, "capitals")["content"]["questions"]]
            assert len(stems) == 8 and not any("sports" in stem for stem in stems), variant

    def test_each_edition_writes_its_own_lists(self):
        # A vírgula antes de *and* é a norma do americano; as duas aceitam as duas.
        """Cada edição escreve as suas listas à sua maneira."""
        lists = {"uk": "I like basketball, old cars and jazz.", "us": "I like basketball, old cars, and jazz."}
        for variant, own in lists.items():
            question = self._block(variant, "correct_sentences")["content"]["questions"][1]
            other = lists["us" if variant == "uk" else "uk"]
            assert question["answer"] == own and question["accepted"] == [other], variant

    def test_the_writing_ends_the_unit(self):
        """A escrita é o último step da unidade."""
        for variant in ("uk", "us"):
            end = self._writing(variant)["blocks"][-1]
            assert end["type"] == "summary" and "You finished **Unit 1**" in end["text"], variant


class A2UnitTests:
    """O A2 Unit 1 inteiro: cada step válido, jogável de fio a pavio e sem respostas nos eventos."""

    STEPS = {"lesson_intro": "Introduction", "vocabulary": "Vocabulary", "grammar_in_context": "Grammar",
             "reading": "Reading", "listening": "Listening", "speaking": "Speaking", "writing": "Writing"}
    OPEN = {"meeting": "I meet people from other countries at work.", "my_country": "Portugal",
            "my_nationality": "I'm Portuguese.", "my_things": "My phone is old.",
            "about_me": "I'm a student. I'm not from Spain.", "people": "My friend Ana is Brazilian."}

    def test_every_a2_step_is_valid_plays_through_and_hides_answers(self):
        """Cada step do A2 é válido, corre até ao resumo e não deixa respostas nos eventos."""
        for variant in ("uk", "us"):
            for step in self.STEPS:
                script = _script("A2", variant, step)
                assert script["engine"] == 2, (variant, step)
                state, speaker = engine.new_state(), FakeSpeaker()
                engine.start(script, state)
                for _ in range(80):
                    if state["done"]:
                        break
                    block = script["blocks"][state["position"]]
                    waiting = state["waiting"]
                    if waiting == "exercise":
                        answers = {str(q["number"]): q["answer"] for q in block["content"]["questions"]}
                        assert engine.grade(script, state, block["id"], answers, "first")[0]["all_correct"], (
                            variant, step, block["id"])
                        engine.continue_block(script, state, block["id"])
                    elif waiting == "open":
                        engine.answer_open(script, state, block["id"], self.OPEN[block["id"]], speaker)
                    elif waiting == "spoken":
                        said = {str(p["number"]): " ".join(p["targets"]) for p in block["content"]["phases"]}
                        summary, _ = engine.spoken_finish(script, state, block["id"], said, speaker)
                        assert summary["missing"] == [], (variant, step)
                        engine.continue_block(script, state, block["id"])
                    elif waiting == "writing":
                        engine.writing_feedback(script, state, block["id"], "I'm Rita. I'm from Braga.", "first",
                                                speaker)
                        engine.continue_block(script, state, block["id"])
                    else:
                        engine.continue_block(script, state, block["id"])
                assert state["done"], (variant, step)
                for event in state["events"]:
                    if event["kind"] in ("exercise", "spoken", "writing"):
                        content = event["content"]
                        assert "possible_answer" not in content and "answers" not in content, (variant, step)
                        assert all("answer" not in q and "accepted" not in q for q in content.get("questions") or [])

    def test_every_step_welcomes_with_its_tab_name(self):
        """Cada step abre com boas-vindas que nomeiam o separador."""
        for variant in ("uk", "us"):
            for step, name in self.STEPS.items():
                first = _script("A2", variant, step)["blocks"][0]
                assert first["type"] == "say" and "Welcome to" in first["text"], (variant, step)
                assert f"**{name}**" in first["text"], (variant, step)

    def test_the_step_modal_never_shows_answers(self):
        """O material de estudo nunca mostra respostas."""
        for variant in ("uk", "us"):
            for step in self.STEPS:
                text = json.dumps(derived.step_content_sections(_script("A2", variant, step)))
                assert '"answer"' not in text and '"questions"' not in text and '"accepted"' not in text, (
                    variant, step)

    def test_every_sheet_section_is_shown_by_some_step(self):
        """Cada secção das fichas é mostrada por algum step da unidade."""
        for variant in ("uk", "us"):
            shown = {(b["card"].get("sheet"), b["card"].get("section_id"))
                     for step in self.STEPS for b in _script("A2", variant, step)["blocks"] if b["type"] == "card"}
            for name, sheet in _sheets(LESSON / "A2" / variant / "unit_1").items():
                for section in sheet["sections"]:
                    assert (name, section["id"]) in shown, (variant, name, section["id"])


class A2Unit2IntroTests:
    """A Introduction do A2 Unit 2 ("Work and study", SB p. 19)."""

    def _intro(self, variant: str) -> dict:
        """A Introduction do A2 Unit 2, na edição dada."""
        return _script("A2", variant, "lesson_intro", unit="unit_2")

    def test_the_intro_is_valid_plays_through_and_keeps_the_open_answer(self):
        """A Introduction é válida, corre até ao fim e guarda a resposta do momento aberto."""
        for variant in ("uk", "us"):
            script = self._intro(variant)
            state, speaker = engine.new_state(), FakeSpeaker()
            engine.start(script, state)
            for _ in range(30):
                if state["done"]:
                    break
                block = script["blocks"][state["position"]]
                if state["waiting"] == "exercise":
                    answers = {str(q["number"]): q["answer"] for q in block["content"]["questions"]}
                    assert engine.grade(script, state, block["id"], answers, "first")[0]["all_correct"], block["id"]
                    engine.continue_block(script, state, block["id"])
                elif state["waiting"] == "open":
                    engine.answer_open(script, state, block["id"], "I think working with animals is interesting.",
                                       speaker)
                else:
                    engine.continue_block(script, state, block["id"])
            assert state["done"], variant
            assert state["facts"]["interesting_work"] == "I think working with animals is interesting.", variant

    def test_the_photo_is_beside_the_exercise_and_its_text_does_not_answer(self):
        # Quem usa leitor de ecrã não recebe a chave do exercício.
        """A fotografia está ao lado do exercício e o seu texto não responde."""
        for variant in ("uk", "us"):
            script = self._intro(variant)
            assert not [b for b in script["blocks"] if b["type"] == "picture"], variant
            alts = [p["alt"] for b in script["blocks"] for p in b.get("reference") or []
                    if p.get("type") == "image"]
            assert len(alts) == 1 and len(_photos(script)) == 1, variant
            assert not any(word in alts[0].lower() for word in ("penguin", "camera")), variant

    def test_the_can_do_are_the_books_and_the_welcome_does_not_promise_them(self):
        # A unidade é só a Introduction: os can do ficam no guião e a abertura não os promete.
        """Os can do são os do livro e a abertura não os promete."""
        can_do = ["talk about jobs", "talk about study habits", "ask for things and reply", "complete a form"]
        for variant in ("uk", "us"):
            script = self._intro(variant)
            assert script["can_do"] == can_do, variant
            assert not any(f"- {item}" in script["blocks"][0]["text"] for item in can_do), variant

    def test_the_end_sends_the_student_to_the_level_exam(self):
        # Não há step seguinte na unidade: o passo a seguir é o exame de nível.
        """O fecho manda o aluno para o exame de nível."""
        for variant in ("uk", "us"):
            assert not (LESSON / "A2" / variant / "unit_2" / "vocabulary.json").exists()
            end = self._intro(variant)["blocks"][-1]
            assert end["text"] == ("Well done! That's **Unit 2: Work and study** finished. "
                                   "Your next step is the **A2 Level Exam**. It's on your roadmap."), variant

    def test_the_open_check_takes_every_idea_and_nothing_else(self):
        """A verificação do momento aberto aceita todas as ideias da lista e nada de fora dela."""
        for variant in ("uk", "us"):
            check = next(b for b in self._intro(variant)["blocks"] if b["id"] == "interesting_work")["check"]
            for answer in [*check["suggestions"], "Working on my own.", "I like working with kids."]:
                result = check_open(check, answer, {}, 1)
                assert result.status == "ok" and result.praise.startswith("Good!"), (variant, answer)
            # Nenhuma resposta é recusada, por isso o que separa os dois casos é a fala: com o
            # alvo é "Good! You used …" e sem ele é a nota de ensino. A lista de alvos tem de
            # casar só palavras inteiras: *art* não pode casar dentro de *start*.
            for answer in ("I don't know.", "It's interesting.", "I start at nine."):
                result = check_open(check, answer, {}, 1)
                assert result.status == "ok", (variant, answer)
                assert result.praise.startswith("Thanks!"), (variant, answer, result.praise)

    def test_both_editions_are_the_same_like_the_book(self):
        """As duas edições são iguais, como no livro."""
        assert self._intro("uk") == self._intro("us")


class AnswerPromptTests:
    """
    O prompt da única fala livre do modelo num step (speech.answer).

    A regra de usar só o material da lição e nunca inventar é independente dos
    cartões já mostrados: num step sem cartões, como a Introduction de uma
    unidade, o bloco do material vem vazio e a regra continua no prompt.
    """

    def _prompt(self, *, level="A2", reference="") -> str:
        """O prompt enviado ao modelo na fala livre, no nível e com o material dados."""
        from api.services.lesson.script.speech import ModelSpeaker

        captured = {}

        class Spy(ModelSpeaker):
            """Falante que guarda o prompt em vez de o enviar ao modelo."""
            def _ask(self, call, prompt):
                """Guarda o prompt recebido e devolve um texto fixo."""
                captured["prompt"] = prompt
                return "Fine."

        Spy(level=level, variant="UK").answer(
            question="What is a nationality?", context="Look at this photo.",
            objective="say which countries you see.", reference=reference,
        )
        return captured["prompt"]

    def test_the_rule_against_inventing_is_there_without_any_cards(self):
        """A regra de não inventar está no prompt mesmo num step sem cartões."""
        assert "Never invent" in self._prompt(reference="")

    def test_the_rule_is_still_there_with_cards(self):
        """A regra de não inventar continua no prompt quando há cartões."""
        prompt = self._prompt(reference="Countries: Brazil, Italy.")
        assert "Never invent" in prompt and "Countries: Brazil, Italy." in prompt

    def test_beginners_get_one_extra_line_and_no_one_else_does(self):
        """Só os níveis iniciais recebem a linha extra do prompt."""
        for level in ("A1", "A2"):
            assert "This learner is a beginner" in self._prompt(level=level)
        for level in ("B1", "B2", "C1", "C2"):
            assert "This learner is a beginner" not in self._prompt(level=level)

    def test_the_model_is_never_asked_for_an_example_of_its_own(self):
        # A instrução antiga ("explain it with an example of your own")
        # contradizia a proibição de inventar.
        """O prompt nunca pede ao modelo um exemplo da sua lavra."""
        assert "example of your own" not in self._prompt()


class VariantMixTests:
    """
    Uma edição nunca usa as palavras da outra no que o aluno lê.

    O teste olha só para o que aparece no ecrã: falas, enunciados, pistas,
    exemplos, sugestões e textos alternativos. Os ids dos blocos, os `save_as`,
    as listas de nomes de países do código e as formas aceites numa resposta não
    são texto do aluno e ficam de fora.
    """

    TERMS = {
        # "periods" e não "period": no singular a palavra também é britânica no
        # sentido de intervalo de tempo ("a period of the past", "the honeymoon
        # period"), e o teste não distingue sentidos. No plural só aparece como
        # nome do sinal de pontuação, que em britânico é "full stop".
        #
        # As formas do verbo e não "practice": em britânico o substantivo
        # *practice* está certo ("out of practice", "two hours of practice") e
        # só o verbo muda (*practise*). Do lado americano, "practis" apanha
        # todas as formas britânicas do verbo (practise, practises, practising,
        # practised), que "practise" sozinho deixava passar.
        "uk": ("the U.S.", "the U.K.", "on vacation", "in a language class", "color", "practicing",
               "practiced", "to practice", "hometown", "periods"),
        "us": ("the USA", "the UK", "on holiday", "on a language course", "colour", "practis",
               "home town", "full stop"),
    }

    def _learner_text(self, variant: str):
        """(onde, texto) de tudo o que o aluno lê nas lições de uma variante."""
        found = []
        for step_json in sorted(LESSON.rglob("*.json")):
            if step_json.name == "_unit.json" or step_json.parent.name == "_sheets":
                continue
            if f"/{variant}/" not in step_json.as_posix():
                continue
            raw = json.loads(step_json.read_text(encoding="utf-8"))
            if raw.get("engine") != 2:
                continue
            where = step_json.relative_to(LESSON)
            for block in raw.get("blocks") or []:
                place = f"{where}:{block['id']}"
                for key in ("text", "alt"):
                    if block.get(key):
                        found.append((place, block[key]))
                for piece in block.get("reference") or []:
                    if piece.get("alt"):
                        found.append((place, piece["alt"]))
                    # O texto de apoio também é lido pelo aluno.
                    for key in ("text",):
                        if piece.get(key):
                            found.append((place, piece[key]))
                    for line in piece.get("lines") or []:
                        found.append((place, line["text"]))
                    for message in piece.get("messages") or []:
                        found.append((place, message["text"]))
                    for post in piece.get("posts") or []:
                        found.append((place, post["text"]))
                check = block.get("check") or {}
                for key in ("hint", "example", "praise"):
                    if check.get(key):
                        found.append((place, check[key]))
                for suggestion in check.get("suggestions") or []:
                    found.append((f"{place}:suggestion", suggestion))
            for exercise in sorted((step_json.parent / step_json.stem).glob("*.txt")):
                for number, line in enumerate(exercise.read_text(encoding="utf-8").splitlines(), start=1):
                    # ANSWERS:/ACCEPTED: são chaves de correcção: a forma da
                    # outra edição pode ser aceite de propósito.
                    if line.startswith(("ANSWERS:", "ACCEPTED:")):
                        continue
                    found.append((f"{exercise.relative_to(LESSON)}:{number}", line))
        return found

    def test_no_lesson_text_uses_the_other_editions_wording(self):
        """Nenhum texto lido pelo aluno usa as palavras da outra edição."""
        for variant, terms in self.TERMS.items():
            texts = self._learner_text(variant)
            assert texts, variant
            for where, text in texts:
                for term in terms:
                    assert term not in text, f"{where}: {variant} com uma palavra da outra edição ({term!r}) — {text}"


class IntroSummaryTests:
    """
    O fecho de uma Introduction nomeia a unidade.

    Havia três fórmulas diferentes sem motivo ("Great start!", "Great start to
    Unit 2!", "Great start to Unit 1: People!"). Um aluno que faça dois níveis
    tem de encontrar a mesma casa.
    """

    def test_every_introduction_closes_naming_the_unit(self):
        """Cada Introduction fecha com a fórmula que nomeia a unidade."""
        found = 0
        for step_json in sorted(LESSON.rglob("lesson_intro.json")):
            raw = json.loads(step_json.read_text(encoding="utf-8"))
            if raw.get("engine") != 2:
                continue
            unit = json.loads((step_json.parent / "_unit.json").read_text(encoding="utf-8"))
            last = raw["blocks"][-1]
            where = step_json.relative_to(LESSON)
            assert last["type"] == "summary", where
            number = unit["unit"].split("_U")[-1]
            # Uma unidade só com Introduction acaba ali: tem a sua própria fórmula de fecho,
            # igual em todos os níveis, e diz que a seguir vem o exame.
            opening = f"Well done! That's **Unit {number}:" if unit.get("intro_only") else f"Great start to **Unit {number}:"
            assert last["text"].startswith(opening), f"{where}: {last['text']}"
            # O título da unidade, comparado sem maiúsculas: o guião escreve-o
            # como o livro o imprime ("All About Me"), o _unit.json guarda-o em
            # minúsculas ("All about me").
            assert unit["unitTitle"].lower() in last["text"].lower(), f"{where}: {last['text']}"
            found += 1
        assert found >= 6, found


def _block(script: dict, block_id: str) -> dict:
    """O bloco do guião com o identificador ou ficheiro dado."""
    return next(b for b in script["blocks"] if b["id"] == block_id)


def _order(script: dict) -> list[str]:
    """Os identificadores dos blocos do guião, pela ordem em que saem."""
    return [b["id"] for b in script["blocks"]]


class A1ReviewTests:
    """
    A verificação do conteúdo das fixtures do A1: caixas de palavras, ordem dos
    cartões, sobreposição com o Practice e com o Progress Check, e chaves de
    resposta que se adivinham.
    """

    STEPS = ("lesson_intro", "vocabulary", "grammar_in_context", "reading", "listening", "speaking", "writing")

    def _exercises(self, variant):
        """Os conteúdos dos exercícios do step dado, na edição dada."""
        for step in self.STEPS:
            for block in _script("A1", variant, step)["blocks"]:
                if block["type"] == "exercise":
                    yield step, block

    def test_no_word_box_is_in_answer_order_or_solved_by_elimination(self):
        # Armadilhas 25 e 26: a caixa do nationality_table e a do Reading iam pela
        # ordem das respostas; várias tinham uma palavra por item, uma vez cada.
        """Nenhuma caixa de palavras está pela ordem das respostas nem se resolve por eliminação."""
        for variant in ("uk", "us"):
            for step, block in self._exercises(variant):
                if block["exercise_type"] != "gap_word_box":
                    continue
                content = block["content"]
                answers = [q["answer"] for q in content["questions"]]
                if len(answers) < 3:
                    continue
                box = content.get("box") or content.get("words")
                in_order = [w for w in box if w in answers]
                assert in_order != answers, (variant, step, block["id"])
                assert len(box) > len(set(answers)), (variant, step, block["id"])

    def test_the_times_of_day_are_not_a_three_word_box(self):
        """As alturas do dia não formam uma caixa de três palavras."""
        for variant in ("uk", "us"):
            block = _block(_script("A1", variant, "speaking"), "times_of_day")
            assert block["exercise_type"] == "gap_multiple_choice", variant
            assert all(len(q["options"]) == 3 for q in block["content"]["questions"]), variant

    def test_every_greeting_time_is_inside_the_times_on_the_card(self):
        # O livro tem "6 am", e o cartão diz que a manhã começa às 7.
        """Cada hora de cumprimento cai dentro dos intervalos do cartão."""
        for variant in ("uk", "us"):
            block = _block(_script("A1", variant, "speaking"), "times")
            stems = [q["stem"] for q in block["content"]["questions"]]
            assert not any(re.search(r"\b6 a\.?m\.?", stem) for stem in stems), variant

    def test_meeting_order_has_no_mistake_and_no_reversed_order(self):
        """A ordenação do encontro não tem erros nem sai pela ordem inversa."""
        for variant in ("uk", "us"):
            block = _block(_script("A1", variant, "speaking"), "meeting_order")
            texts = " ".join(e["text"] for e in block["content"]["excerpts"])
            assert "Sophie" not in texts, variant
            positions = [q["answer"] for q in block["content"]["questions"]]
            count = len(positions)
            assert positions != list(range(count, 0, -1)) and positions != list(range(1, count + 1)), variant

    def test_the_meeting_card_comes_after_the_exercise_it_solves(self):
        """O cartão do encontro aparece depois do exercício que resolveria."""
        for variant in ("uk", "us"):
            order = _order(_script("A1", variant, "speaking"))
            assert order.index("meeting") > order.index("meeting_order"), variant

    def test_the_speaking_introduction_does_not_answer_the_practice_listening(self):
        """A introdução do speaking não responde ao listening do Practice."""
        for variant in ("uk", "us"):
            text = _block(_script("A1", variant, "speaking"), "sophia_intro")["text"]
            assert "first day" not in text and "manager" not in text, variant

    def test_the_student_says_every_target_and_the_bot_none(self):
        # Handoff 27: o Karl/Jorge (o bot) dizia "Nice to meet you", e no modelo
        # quem dizia os alvos era a Amira/Lee, não a personagem do aluno.
        """Na conversa modelo, o aluno diz todas as expressões-alvo e o bot nenhuma."""
        for variant, bot, student in (("uk", "KARL", "LARISSA"), ("us", "JORGE", "MICHELLE")):
            content = _block(_script("A1", variant, "speaking"), "spoken")["content"]
            assert f"you are {student.title()}" in content["instructions"], variant
            speakers = {line["speaker"] for line in content["model"]}
            assert speakers == {bot, student}, (variant, speakers)
            said_by_bot = " ".join(line["text"] for line in content["model"] if line["speaker"] == bot).lower()
            said_by_student = " ".join(line["text"] for line in content["model"] if line["speaker"] == student).lower()
            for target in content["targets"]:
                assert target.lower() not in said_by_bot, (variant, target)
                assert target.lower() in said_by_student, (variant, target)

    def test_the_kelly_question_does_not_give_away_the_next_one(self):
        """Uma pergunta não entrega a resposta da seguinte."""
        for variant, name in (("uk", "Berkay"), ("us", "Rubén")):
            questions = _block(_script("A1", variant, "listening"), "kelly_questions")["content"]["questions"]
            assert questions[0]["stem"].startswith("Kelly"), variant

    def test_the_reading_answers_are_not_in_blocks_of_one_letter(self):
        """As respostas da leitura não saem em blocos da mesma letra."""
        for variant in ("uk", "us"):
            questions = _block(_script("A1", variant, "reading"), "questions")["content"]["questions"]
            assert "".join(q["answer"] for q in questions) != "BBBAAA", variant

    def test_the_grammar_uses_only_nationalities_it_taught(self):
        """A gramática só usa nacionalidades que já foram ensinadas."""
        for variant in ("uk", "us"):
            script = _script("A1", variant, "grammar_in_context")
            for block_id in ("negative", "correct_questions"):
                assert "English" not in json.dumps(_block(script, block_id)["content"]), (variant, block_id)

    def test_the_grammar_cards_follow_the_exercises_they_would_solve(self):
        # Um cartão vem depois do exercício que resolveria. A excepção é o grammar_1, que fica
        # antes das respostas curtas por serem forma nova.
        """Os cartões de gramática aparecem depois dos exercícios que resolveriam."""
        for variant in ("uk", "us"):
            order = _order(_script("A1", variant, "grammar_in_context"))
            assert order.index("grammar_1") > order.index("questions") > order.index("short_forms"), variant
            assert order.index("grammar_4") > order.index("correct_questions") > order.index("negative"), variant
            short_forms = _block(_script("A1", variant, "grammar_in_context"), "short_forms")
            assert any(piece["type"] == "dialogue" for piece in short_forms.get("reference") or []), variant

    def test_no_two_cards_in_a_row_in_the_grammar_and_the_speaking(self):
        """Não há dois cartões seguidos na gramática nem no speaking."""
        for variant in ("uk", "us"):
            for step in ("grammar_in_context", "speaking"):
                types = [b["type"] for b in _script("A1", variant, step)["blocks"]]
                assert ("card", "card") not in list(zip(types, types[1:])), (variant, step)

    def test_capital_letters_are_not_copied_from_the_profile_above(self):
        """As respostas sobre maiúsculas não se copiam do perfil que está por cima."""
        for variant in ("uk", "us"):
            script = _script("A1", variant, "writing")
            profile = json.dumps(_block(script, "profile")["card"])
            for question in _block(script, "write_capitals")["content"]["questions"]:
                assert question["answer"] not in profile, (variant, question["answer"])
            # O americano tinha "Megan Jackson" (a história americana é o Isaac).
            assert "Megan" not in json.dumps(_block(script, "write_capitals")["content"]), variant

    def test_the_map_accepts_the_other_spelling_of_the_short_names(self):
        """O mapa aceita as duas grafias dos nomes curtos."""
        for variant, usa, uk in (("uk", "the U.S.", "the U.K."), ("us", "the USA", "the UK")):
            questions = _block(_script("A1", variant, "vocabulary"), "world_map")["content"]["questions"]
            accepted = {form for q in questions for form in q["accepted"]}
            assert {usa, uk} <= accepted, variant


class A2ReviewTests:
    """
    A verificação do conteúdo das fixtures do A2: pistas que não dão respostas,
    ordem dos cartões, caixas que não se resolvem por eliminação e sobreposição
    com o Progress Check.
    """

    def _exercise_texts(self, block):
        """Os textos dos exercícios do step dado, na edição dada."""
        content = block["content"]
        return [q.get("clue") or "" for q in content["questions"]]

    def test_the_grammar_example_is_not_the_progress_check_answer(self):
        # "My friend Camilla is British." era a resposta do PC Speaking (opção 1).
        """O exemplo da gramática não é a resposta do Progress Check."""
        for variant in ("uk", "us"):
            check = _block(_script("A2", variant, "grammar_in_context"), "people")["check"]
            assert "Camilla" not in check["example"], variant

    def test_add_be_does_not_set_the_progress_check_scene(self):
        """O exercício de acrescentar o verbo não usa o cenário do Progress Check."""
        for variant in ("uk", "us"):
            instructions = _block(_script("A2", variant, "grammar_in_context"), "add_be")["content"]["instructions"]
            assert "World Cup" not in instructions and "café" not in instructions, variant

    def test_the_cards_follow_the_exercises_they_would_solve(self):
        # Um cartão vem depois do exercício que resolveria. A excepção é o
        # card_positive_negative, que fica antes por ensinar a regra "depois de nomes, só
        # aren't/isn't" que o exercício exige.
        """Os cartões aparecem depois dos exercícios que resolveriam."""
        for variant in ("uk", "us"):
            grammar = _order(_script("A2", variant, "grammar_in_context"))
            assert grammar.index("card_rules") > grammar.index("add_be"), variant
            assert grammar.index("card_questions") > grammar.index("conversations") > grammar.index("word_order"), variant
            vocabulary = _script("A2", variant, "vocabulary")
            assert _order(vocabulary).index("card_countries") > _order(vocabulary).index("groups"), variant
            assert "card" not in _block(vocabulary, "groups")["content"]["instructions"], variant
            speaking = _script("A2", variant, "speaking")
            assert _order(speaking).index("card_information") > _order(speaking).index("complete_conversation"), variant
            assert "card" not in _block(speaking, "complete_conversation")["content"]["instructions"], variant

    def test_reading_clues_do_not_give_away_the_comprehension_answers(self):
        """As pistas da leitura não dão as respostas de compreensão."""
        for variant, trip in (("uk", "on holiday"), ("us", "on vacation")):
            script = _script("A2", variant, "reading")
            for block_id in ("match_photos", "who_says"):
                texts = " ".join(self._exercise_texts(_block(script, block_id)))
                for answer in ("cousin", trip, "school", "Brazil", "Spain"):
                    assert answer not in texts, (variant, block_id, answer)

    def test_the_nationality_clue_does_not_name_the_next_answer(self):
        """A pista da nacionalidade não nomeia a resposta seguinte."""
        for variant in ("uk", "us"):
            questions = _block(_script("A2", variant, "listening"), "friends_nationality")["content"]["questions"]
            assert questions[2]["answer"] not in questions[1]["clue"], variant

    def test_speaking_clues_do_not_quote_later_answers(self):
        """As pistas do speaking não citam respostas posteriores."""
        for variant in ("uk", "us"):
            script = _script("A2", variant, "speaking")
            matched = _block(script, "match_answers")["content"]
            answers = [matched["options"][q["answer"]] for q in matched["questions"]]
            for clue in self._exercise_texts(_block(script, "booking_true_false")):
                assert not any(answer in clue for answer in answers), (variant, clue)

    def test_the_american_checking_is_the_hotel_story(self):
        # O livro americano tem aqui o Leo e a Sonia (as personagens britânicas),
        # com "7:20" e "fourth floor"; a história americana é a aula de ioga às
        # 6:30, no segundo andar.
        """A verificação americana passa-se na história do hotel."""
        script = _script("A2", "us", "speaking")
        for block_id in ("checking", "meaning"):
            text = json.dumps(_block(script, block_id), ensure_ascii=False)
            assert "Leo" not in text and "Sonia" not in text, block_id
        checking = json.dumps(_block(script, "checking")["content"], ensure_ascii=False)
        assert "six thirty" in checking and "second floor" in checking and "fourth" not in checking
        sheet = json.dumps(_sheets(LESSON / "A2" / "us" / "unit_1")["speaking"], ensure_ascii=False)
        assert "Sonia" not in sheet and "Leo" not in sheet

    def test_no_small_box_is_solved_by_elimination(self):
        """Nenhuma caixa pequena se resolve por eliminação."""
        for variant in ("uk", "us"):
            content = _block(_script("A2", variant, "speaking"), "checking")["content"]
            assert len(content["box"]) > len(content["questions"]), variant

    def test_the_odd_one_out_is_not_mostly_one_letter(self):
        """O exercício do intruso não tem uma letra na maioria das respostas."""
        for variant in ("uk", "us"):
            letters = [q["answer"] for q in _block(_script("A2", variant, "vocabulary"), "odd")["content"]["questions"]]
            assert max(letters.count(letter) for letter in set(letters)) <= 2, (variant, letters)

    def test_the_feelings_box_is_alphabetical(self):
        """A caixa dos sentimentos está por ordem alfabética."""
        for variant in ("uk", "us"):
            box = _block(_script("A2", variant, "lesson_intro"), "feelings")["content"]["box"]
            assert box == sorted(box), variant

    def test_good_or_bad_does_not_alternate(self):
        """As respostas de bom ou mau não alternam."""
        for variant in ("uk", "us"):
            letters = "".join(q["answer"] for q in _block(_script("A2", variant, "lesson_intro", unit="unit_2"),
                                                          "good_or_bad")["content"]["questions"])
            assert letters not in ("ABAB", "BABA"), variant


class B1B2IntroTests:
    """
    A Introduction da Unit 1 do B1 ("Communicating") e do B2 ("Outstanding
    people"), SB p. 7.

    A fotografia do B1 não é a do livro: o exercício descreve a que está na
    pasta.
    """

    LEVELS = {
        "B1": ("Communicating", "b1_u1_women_laughing.png",
               ["ask and answer personal questions", "talk about how you communicate",
                "greet people and end conversations", "write a personal email"]),
        "B2": ("Outstanding people", "b2_u1_selfie_footballer.png",
               ["discuss people you admire", "discuss a challenge",
                "explain what to do and check understanding", "write an article"]),
    }

    def test_it_is_valid_plays_through_and_hides_answers(self):
        """A Introduction é válida, corre até ao resumo e não deixa respostas nos eventos."""
        for level in self.LEVELS:
            for variant in ("uk", "us"):
                script = _script(level, variant, "lesson_intro")
                state, speaker = engine.new_state(), FakeSpeaker()
                engine.start(script, state)
                for _ in range(40):
                    if state["done"]:
                        break
                    block = script["blocks"][state["position"]]
                    if state["waiting"] == "exercise":
                        answers = {str(q["number"]): q["answer"] for q in block["content"]["questions"]}
                        result, _events = engine.grade(script, state, block["id"], answers, "first")
                        assert result["all_correct"], (level, variant, block["id"])
                        engine.continue_block(script, state, block["id"])
                    elif state["waiting"] == "open":
                        engine.answer_open(script, state, block["id"], "I think they're friends because they laugh.", speaker)
                    else:
                        engine.continue_block(script, state, block["id"])
                assert state["done"], (level, variant)
                for event in state["events"]:
                    if event["kind"] == "exercise":
                        assert "answers" not in event["content"]
                        for question in event["content"].get("questions") or []:
                            assert "answer" not in question and "accepted" not in question

    def test_it_opens_with_the_unit_title_and_the_can_do_of_the_book(self):
        """A abertura traz o título da unidade e os can do do livro."""
        for level, (title, image, can_do) in self.LEVELS.items():
            for variant in ("uk", "us"):
                script = _script(level, variant, "lesson_intro")
                assert script["can_do"] == can_do
                first = script["blocks"][0]["text"]
                # O "!" da fala só se junta a um título que não traga já pontuação final: um
                # título acabado em "?" daria "?!", que em inglês se lê como sarcasmo.
                mark = "" if title.rstrip().endswith(("!", "?", ".")) else "!"
                assert f"**Unit 1: {title}{mark}**" in first
                assert "?!" not in first
                assert all(f"- {item}" in first for item in can_do)
                assert _photos(script) == [image]

    def test_yes_and_no_are_mixed_and_the_answers_are_what_the_photo_shows(self):
        """A chave mistura as duas letras e as respostas correspondem ao que a fotografia mostra."""
        for level in self.LEVELS:
            for variant in ("uk", "us"):
                block = next(b for b in _script(level, variant, "lesson_intro")["blocks"] if b["id"] == "see")
                letters = "".join(q["answer"] for q in block["content"]["questions"])
                # Cada Introduction tem a sua chave: com a mesma nas oito, o aluno fazia as
                # outras sete sem olhar.
                assert letters == {"B1": "ABBABA", "B2": "BAABAB"}[level], (level, variant, letters)

    @staticmethod
    def _shown(level, variant):
        """O que o aluno lê: as falas, o texto alternativo, as sugestões e os exercícios
        (a lista de aceitação do `check` aceita de propósito as duas edições)."""
        parts = []
        for block in _script(level, variant, "lesson_intro")["blocks"]:
            parts += [block.get("text") or "", block.get("alt") or ""]
            parts += [piece.get("alt") or "" for piece in block.get("reference") or []]
            parts += (block.get("check") or {}).get("suggestions") or []
            parts.append((block.get("check") or {}).get("example") or "")
            if block["type"] == "exercise":
                parts.append(json.dumps(block["content"]))
        return " ".join(parts)

    def test_each_edition_uses_its_own_words(self):
        """Cada edição usa as suas palavras e não as da outra."""
        us = self._shown("B1", "us")
        uk = self._shown("B1", "uk")
        assert "coworkers" in us and "colleagues" not in us and "trousers" not in us
        assert "colleagues" in uk and "coworkers" not in uk
        us2 = self._shown("B2", "us")
        assert "soccer player" in us2 and "footballer" not in us2 and "favourite" not in us2
        assert "footballer" in self._shown("B2", "uk")

    def test_no_question_overlaps_the_tests(self):
        # Nada da Introduction se sobrepõe ao Progress Check nem ao exame.
        """Nenhuma pergunta se sobrepõe ao Progress Check nem ao exame."""
        for variant in ("uk", "us"):
            b1 = json.dumps(_script("B1", variant, "lesson_intro")).lower()
            assert "free time" not in b1 and "good friend" not in b1
            b2 = json.dumps(_script("B2", variant, "lesson_intro")).lower()
            assert "inspir" not in b2 and "role model" not in b2

    def test_no_open_moment_still_carries_the_summary_label(self):
        """Nenhum momento aberto traz o rótulo de resumo, que saiu do formato."""
        for level in self.LEVELS:
            script = _script(level, "uk", "lesson_intro")
            for block in script["blocks"]:
                check = block.get("check") or {}
                assert not any(str(item).startswith("'") for item in check.get("any") or [])
                assert "report_label_i18n" not in check


class B1B2Unit2IntroTests:
    """A Introduction da Unit 2 do B1 ("Travel and tourism", SB p. 17) e do B2
    ("Survival", SB p. 19). As fotografias batem com as do livro."""

    LEVELS = {
        "B1": ("Travel and tourism", "b1_u2_girl_pigeons.png", ["feel", "photo_like_this"]),
        "B2": ("Survival", "b2_u2_flooded_house.png", ["happened", "disasters"]),
    }

    def test_it_is_valid_plays_through_and_hides_answers(self):
        """A Introduction é válida, corre até ao resumo e não deixa respostas nos eventos."""
        for level, (_title, _image, opens) in self.LEVELS.items():
            for variant in ("uk", "us"):
                script = _script(level, variant, "lesson_intro", unit="unit_2")
                assert [b["id"] for b in script["blocks"] if b["type"] == "open"] == opens
                state, speaker = engine.new_state(), FakeSpeaker()
                engine.start(script, state)
                for _ in range(40):
                    if state["done"]:
                        break
                    block = script["blocks"][state["position"]]
                    if state["waiting"] == "exercise":
                        answers = {str(q["number"]): q["answer"] for q in block["content"]["questions"]}
                        result, _events = engine.grade(script, state, block["id"], answers, "first")
                        assert result["all_correct"], (level, variant, block["id"])
                        engine.continue_block(script, state, block["id"])
                    elif state["waiting"] == "open":
                        engine.answer_open(script, state, block["id"], "I think she's nervous because of the flood.", speaker)
                    else:
                        engine.continue_block(script, state, block["id"])
                assert state["done"], (level, variant)
                # As duas respostas abertas ficam nos factos. O resumo não as
                # mostra: devolvê-las ao aluno não lhe ensina nada.
                saved = [block.get("check", {}).get("save_as") for block in script["blocks"]]
                assert len([name for name in saved if name and name in state["facts"]]) == 2

    def test_title_can_do_photo_and_the_end_sends_the_student_to_the_level_exam(self):
        """
        O título, os can do e a fotografia são os esperados, e o fecho manda o aluno para o exame.
        """
        for level, (title, image, _opens) in self.LEVELS.items():
            for variant in ("uk", "us"):
                script = _script(level, variant, "lesson_intro", unit="unit_2")
                welcome = script["blocks"][0]["text"]
                # O "!" da fala só se junta a um título que não traga já pontuação final: um
                # título acabado em "?" daria "?!", que em inglês se lê como sarcasmo.
                mark = "" if title.rstrip().endswith(("!", "?", ".")) else "!"
                assert f"**Unit 2: {title}{mark}**" in welcome
                assert "?!" not in welcome
                # A unidade é só a Introduction: a abertura não promete o resto da unidade.
                assert "By the end of this unit" not in welcome and "Let's start" not in welcome
                assert "**Introduction**" in welcome
                assert len(script["can_do"]) == 4
                assert _photos(script) == [image]
                assert script["blocks"][-1]["text"] == (
                    f"Well done! That's **Unit 2: {title}** finished: this Introduction is the whole unit. "
                    f"Your next step is the **{level} Level Exam**. You'll find it on your roadmap.")
                letters = "".join(q["answer"] for b in script["blocks"] if b["type"] == "exercise"
                                  for q in b["content"]["questions"])
                assert letters == {"B1": "BABBAA", "B2": "AABBAB"}[level], (level, letters)

    def test_each_edition_uses_its_own_words(self):
        """Cada edição usa as suas palavras e não as da outra."""
        us = json.dumps(_script("B1", "us", "lesson_intro", unit="unit_2"))
        assert "talk about past vacations" in us and "holiday" not in us and "grey" not in us
        assert "talk about past holidays" in json.dumps(_script("B1", "uk", "lesson_intro", unit="unit_2"))
        us2 = json.dumps(_script("B2", "us", "lesson_intro", unit="unit_2"))
        assert "yard" in us2 and "trousers" not in us2 and "coloured" not in us2 and "grey" not in us2


class C1C2IntroTests:
    """
    As quatro Introductions do C1 e do C2.

    A Unit 1 de cada nível é a Introduction de uma unidade inteira; a Unit 2 é a
    unidade toda (`intro_only`), e o que vem a seguir é o exame do nível.

    As imagens são as dos livros: a abertura da unidade do *Empower* C1 e as
    montagens de abertura do *Upstream Proficiency*.
    """

    UNITS = {
        ("C1", "1"): ("Language", "c1_u1_bonobo_language.png", "AABABB",
                      ["ape_learning", "animal"]),
        ("C1", "2"): ("Going to extremes", "c1_u2_ice_swimming.png", "ABABBA",
                      ["why_swim", "coldest"]),
        ("C2", "1"): ("Getting the Message Across", "c2_u1_communication_montage.png", "AAAABB",
                      ["how_you_communicate", "good_communication"]),
        ("C2", "2"): ("The Happiest Days of your Life?", "c2_u2_school_montage.png", "ABAABA",
                      ["subjects", "school_memory"]),
    }

    def test_each_one_is_valid_plays_through_and_never_leaks_an_answer(self):
        """Cada Introduction é válida, corre até ao resumo e não deixa respostas nos eventos."""
        for (level, unit), (_title, _image, _letters, opens) in self.UNITS.items():
            for variant in ("uk", "us"):
                script = _script(level, variant, "lesson_intro", unit=f"unit_{unit}")
                assert [b["id"] for b in script["blocks"] if b["type"] == "open"] == opens
                state, speaker = engine.new_state(), FakeSpeaker()
                engine.start(script, state)
                for _ in range(40):
                    if state["done"]:
                        break
                    block = script["blocks"][state["position"]]
                    if state["waiting"] == "exercise":
                        answers = {str(q["number"]): q["answer"] for q in block["content"]["questions"]}
                        result, _events = engine.grade(script, state, block["id"], answers, "first")
                        assert result["all_correct"], (level, unit, variant, block["id"])
                        engine.continue_block(script, state, block["id"])
                    elif state["waiting"] == "open":
                        engine.answer_open(script, state, block["id"],
                                           "I think it is learning to use symbols for words.", speaker)
                    else:
                        engine.continue_block(script, state, block["id"])
                assert state["done"], (level, unit, variant)
                for event in state["events"]:
                    if event["kind"] == "exercise":
                        assert "answers" not in event["content"]
                        for question in event["content"].get("questions") or []:
                            assert "answer" not in question and "accepted" not in question

    def test_the_unit_1_opens_with_the_can_do_and_promises_the_vocabulary(self):
        """A Unit 1 abre com os can do e anuncia o step seguinte."""
        for level in ("C1", "C2"):
            title, image, _letters, _opens = self.UNITS[(level, "1")]
            for variant in ("uk", "us"):
                script = _script(level, variant, "lesson_intro")
                assert len(script["can_do"]) == 4
                first = script["blocks"][0]["text"]
                # O "!" da fala só se junta a um título que não traga já pontuação final: um
                # título acabado em "?" daria "?!", que em inglês se lê como sarcasmo.
                mark = "" if title.rstrip().endswith(("!", "?", ".")) else "!"
                assert f"**Unit 1: {title}{mark}**" in first
                assert "?!" not in first
                assert all(f"- {item}" in first for item in script["can_do"])
                assert _photos(script) == [image]
                assert script["blocks"][-1]["text"] == (
                    f"Great start to **Unit 1: {title}**! In the next part, you learn some new vocabulary.")

    def test_the_unit_2_is_the_whole_unit_and_sends_the_student_to_the_level_exam(self):
        """A Unit 2 é a unidade inteira e o fecho manda o aluno para o exame de nível."""
        for level in ("C1", "C2"):
            title, image, _letters, _opens = self.UNITS[(level, "2")]
            for variant in ("uk", "us"):
                script = _script(level, variant, "lesson_intro", unit="unit_2")
                welcome = script["blocks"][0]["text"]
                # O "!" da fala só se junta a um título que não traga já pontuação final: um
                # título acabado em "?" daria "?!", que em inglês se lê como sarcasmo.
                mark = "" if title.rstrip().endswith(("!", "?", ".")) else "!"
                assert f"**Unit 2: {title}{mark}**" in welcome
                assert "?!" not in welcome
                # A abertura não promete uma unidade que não vem.
                assert "By the end of this unit" not in welcome and "Let's start" not in welcome
                assert "**Introduction**" in welcome
                assert len(script["can_do"]) == 4
                assert _photos(script) == [image]
                assert script["blocks"][-1]["text"] == (
                    f"Well done! That's **Unit 2: {title}** finished: this Introduction is the whole unit. "
                    f"Your next step is the **{level} Level Exam**. You'll find it on your roadmap.")

    def test_each_key_is_its_own_and_mixes_yes_and_no(self):
        """Cada chave é própria e mistura as duas letras."""
        for (level, unit), (_title, _image, letters, _opens) in self.UNITS.items():
            for variant in ("uk", "us"):
                block = next(b for b in _script(level, variant, "lesson_intro", unit=f"unit_{unit}")["blocks"]
                             if b["id"] == "see")
                found = "".join(q["answer"] for q in block["content"]["questions"])
                assert found == letters, (level, unit, variant, found)
                # Nenhuma letra fica sem sair, e a chave não é a de nenhuma das
                # outras três nem a das do B1/B2.
                assert set(found) == {"A", "B"}
        keys = [letters for _key, (_t, _i, letters, _o) in self.UNITS.items()]
        assert len(set(keys)) == len(keys)
        assert not set(keys) & {"ABBABA", "BAABAB", "BABBAA", "AABBAB"}

    @staticmethod
    def _shown(level, unit, variant):
        """O que o aluno lê: as falas, o texto alternativo, as sugestões, os
        exemplos e os exercícios. A lista de aceitação do `check` fica de fora:
        aceita de propósito as palavras das duas edições."""
        parts = []
        for block in _script(level, variant, "lesson_intro", unit=f"unit_{unit}")["blocks"]:
            parts += [block.get("text") or "", block.get("alt") or ""]
            parts += [piece.get("alt") or "" for piece in block.get("reference") or []]
            parts += (block.get("check") or {}).get("suggestions") or []
            parts += [(block.get("check") or {}).get("example") or "",
                      (block.get("check") or {}).get("hint") or ""]
            if block["type"] == "exercise":
                parts.append(json.dumps(block["content"]))
        return " ".join(parts)

    def test_each_edition_uses_its_own_words(self):
        """Cada edição usa as suas palavras e não as da outra."""
        us = self._shown("C1", "1", "us")
        assert "backpack" in us and "rucksack" not in us and "coloured" not in us
        assert "rucksack" in self._shown("C1", "1", "uk")
        assert "gray" in self._shown("C1", "2", "us") and "grey" not in self._shown("C1", "2", "us")
        us2 = self._shown("C2", "1", "us")
        assert "cell phone" in us2 and "mobile phone" not in us2 and "nail varnish" not in us2
        assert "mobile phone" in self._shown("C2", "1", "uk")
        us3 = self._shown("C2", "2", "us")
        assert "math" in us3 and "maths" not in us3 and "jumper" not in us3
        assert "soccer ball" in us3 and "football" not in us3
        assert "maths" in self._shown("C2", "2", "uk")

    def test_nothing_overlaps_the_speaking_of_the_progress_check(self):
        # O 5c/5d do livro do C1 é o speaking do Progress Check inteiro: nada da Introduction
        # pode tocar nesses sete factores nem nos três perfis.
        """Nada da Introduction se sobrepõe ao speaking do Progress Check."""
        for variant in ("uk", "us"):
            text = json.dumps(_script("C1", variant, "lesson_intro")).lower()
            assert "bilingual upbringing" not in text and "language learning factors" not in text

    def test_each_intro_saves_exactly_one_open_answer(self):
        """Cada Introduction guarda uma resposta aberta, e nenhuma traz o rótulo já retirado."""
        for (level, unit) in self.UNITS:
            script = _script(level, "uk", "lesson_intro", unit=f"unit_{unit}")
            saved = 0
            for block in script["blocks"]:
                check = block.get("check") or {}
                # Armadilha 28: nada na lista de aceitação começa por apóstrofo.
                assert not any(str(item).startswith("'") for item in check.get("any") or [])
                assert "report_label_i18n" not in check, (level, unit, block["id"])
                if check.get("kind") == "contains" and check.get("save_as"):
                    saved += 1
            assert saved == 1, (level, unit)


class SheetBlocksTests:
    """As fichas de consulta: o que cada secção mostra ao aluno."""

    def test_no_chip_row_repeats_what_the_table_already_shows(self):
        """
        Nenhuma barra de palavras repete inteiramente a tabela da sua secção.

        As duas aparecem uma por baixo da outra no material de estudo, e uma
        barra que só repita o que está acima é ruído — sem o botão de áudio por
        palavra, que saiu, nem sequer acrescenta uma forma de ouvir.
        """
        def texto(celula):
            return str(celula.get("text", "") if isinstance(celula, dict) else celula).strip().lower()

        repetidas = []
        for caminho in sorted(LESSON.glob("*/*/*/_sheets/*.json")):
            ficha = json.loads(caminho.read_text(encoding="utf-8"))
            for section in ficha.get("sections") or []:
                blocks = section.get("blocks") or []
                noutro = set()
                for block in blocks:
                    if block.get("type") == "table":
                        for row in block.get("rows") or []:
                            noutro.update(texto(cell) for cell in row)
                    if block.get("type") == "examples":
                        noutro.update(texto(item) for item in block.get("items") or [])
                for block in blocks:
                    items = [texto(item) for item in block.get("items") or []]
                    if block.get("type") == "words" and items and all(item in noutro for item in items):
                        repetidas.append((caminho.name, section.get("id")))
        assert repetidas == []


class ScriptsOwnAnswerTests:
    """
    O juízo do modelo nunca contradiz o guião.

    O levantamento de 3 de Outubro apanhou onze casos em que o aluno mandou de
    volta o `example` do enunciado ou tocou num botão das `suggestions` e leu
    por baixo que a resposta não respondia à pergunta. Os dois campos são
    escritos na fixture, e o `_judge_open` passa a devolver None quando a
    resposta coincide com um deles.

    A comparação é sempre contra o `check` do bloco em mão, nunca contra uma
    lista escrita aqui: dez dos momentos abertos têm o exemplo ou os botões
    diferentes entre as variantes.
    """

    def test_normaliser_ignores_case_punctuation_and_the_dash(self):
        """Maiúsculas, pontuação e o travessão dos exemplos não contam."""
        assert engine._normalised("  For a Competition!  ") == "for a competition"
        assert engine._normalised("Messages, easily — I can answer them.") == (
            "messages easily i can answer them"
        )
        assert engine._normalised("") == ""

    def test_the_example_and_the_chips_are_recognised_in_both_variants(self):
        """Cada exemplo e cada botão das fixtures reais é reconhecido como do guião."""
        seen = 0
        for level in ("A1", "A2", "B1", "B2", "C1", "C2"):
            for variant in ("uk", "us"):
                for unit in ("unit_1", "unit_2"):
                    unit_dir = LESSON / level / variant / unit
                    for path in sorted(unit_dir.glob("*.json")):
                        raw = json.loads(path.read_text(encoding="utf-8"))
                        for block in raw.get("blocks", []):
                            if block.get("type") != "open":
                                continue
                            check = block.get("check") or {}
                            example = check.get("example")
                            if example:
                                seen += 1
                                assert engine._is_the_scripts_own_answer(example, check)
                                # O exemplo com texto à volta continua a ser o exemplo.
                                assert engine._is_the_scripts_own_answer(f"Well, {example} That's it.", check)
                            for chip in check.get("suggestions") or []:
                                seen += 1
                                assert engine._is_the_scripts_own_answer(chip, check), (path, chip)
                                assert engine._is_the_scripts_own_answer(chip.upper() + ".", check)
        # Se as fixtures deixarem de ter exemplos, o teste passava a vazio.
        assert seen > 100, seen

    def test_an_answer_the_script_never_offered_is_still_judged(self):
        """Uma resposta que não vem do guião continua a ir ao modelo."""
        check = {
            "kind": "contains",
            "example": "I think he does it for his health.",
            "suggestions": ["for his health", "for a competition"],
        }
        assert not engine._is_the_scripts_own_answer("because he is mad", check)
        assert not engine._is_the_scripts_own_answer("for his healthy lifestyle", check)
        assert not engine._is_the_scripts_own_answer("   ", check)
        assert not engine._is_the_scripts_own_answer("anything", {})

    def test_judge_open_stays_silent_on_the_scripts_own_answer(self, monkeypatch):
        """Com o exemplo do enunciado, não se pergunta ao modelo e não há nota."""
        asked = []
        monkeypatch.setattr(
            engine, "judge_open_answer",
            lambda **kwargs: asked.append(kwargs) or {"answered": "no"},
        )
        block = {"text": "Why is this man swimming here?", "check": {
            "kind": "contains", "target": "content",
            "example": "I think he does it for his health.",
            "suggestions": ["for his health"],
        }}

        class Result:
            status = "ok"
            counts_as_answer = True

        speaker = FakeSpeaker()
        speaker.level = "C1"
        assert engine._judge_open(block, "for his health", Result(), speaker) is None
        assert engine._judge_open(block, "I think he does it for his health.", Result(), speaker) is None
        assert asked == []


class AreasByCardTests:
    """
    As áreas do resumo saem dos cartões do próprio step (engine._areas_by_card).

    Até 3 de Outubro de 2026 vinham de um juízo do modelo sobre a lista do
    cefr_topics, acumulada desde o A1: o levantamento apanhou catorze modais de
    C1 e C2 a nomear `verb 'to be' (am/is/are)` e
    `articles (a/an/the) and basic plurals`. Os nomes passaram a ser os títulos
    das secções da ficha, e a repartição a ser aritmética.
    """

    def _step(self, blocks):
        """Um guião mínimo com os cartões já resolvidos, como o loader os deixa."""
        return {"objective": "do the thing", "blocks": blocks}

    def _card(self, block_id, sheet, section_id, title):
        return {"id": block_id, "type": "card",
                "card": {"sheet": sheet, "section_id": section_id, "title": title}}

    def _inline(self, block_id, title):
        return {"id": block_id, "type": "card",
                "card": {"sheet": "", "section_id": block_id, "title": title}}

    def _exercise(self, block_id, file_name=None):
        return {"id": block_id, "type": "exercise", "file": file_name or f"{block_id}.txt"}

    def test_a_card_names_the_exercises_that_follow_it(self):
        """Os exercícios a seguir a um cartão de ficha ficam com o título dele."""
        script = self._step([
            self._card("c1", "grammar", "adverb_position", "Adverbs and adverbial phrases"),
            self._exercise("e1"), self._exercise("e2"),
            self._card("c2", "grammar", "perfect_aspect", "The perfect aspect"),
            self._exercise("e3"),
        ])
        state = {"scores": {"e1": {"correct": 6, "total": 6}, "e2": {"correct": 6, "total": 6},
                            "e3": {"correct": 0, "total": 6}}}
        assert engine._areas_by_card(script, state) == {
            "strong": ["Adverbs and adverbial phrases"], "to_work_on": ["The perfect aspect"]}

    def test_the_middle_ground_names_nothing(self):
        """Entre os dois limiares, a secção não entra em nenhuma das listas."""
        script = self._step([self._card("c", "grammar", "s", "Questions"), self._exercise("e")])
        for correct, expected in ((10, "strong"), (5, "to_work_on"), (7, None), (8, "strong")):
            areas = engine._areas_by_card(script, {"scores": {"e": {"correct": correct, "total": 10}}})
            if expected is None:
                assert areas == {"strong": [], "to_work_on": []}, correct
            else:
                assert areas[expected] == ["Questions"], correct

    def test_one_item_is_not_a_pattern(self):
        """Uma secção com um item só não é nomeada."""
        script = self._step([self._card("c", "grammar", "s", "Questions"), self._exercise("e")])
        assert engine._areas_by_card(script, {"scores": {"e": {"correct": 0, "total": 1}}}) == {
            "strong": [], "to_work_on": []}

    def test_a_transcript_card_names_nothing_and_cuts_the_attribution(self):
        """Um cartão escrito no guião é contexto: não dá nome nem deixa passar."""
        script = self._step([
            self._exercise("e1"),
            self._inline("transcript", "Kelly and Berkay"),
            self._exercise("e2"),
        ])
        state = {"scores": {"e1": {"correct": 0, "total": 6}, "e2": {"correct": 0, "total": 6}}}
        assert engine._areas_by_card(script, state) == {"strong": [], "to_work_on": []}

    def test_a_card_that_closes_a_finished_exercise_does_not_claim_the_next_one(self):
        """
        Na Compreensão oral a ficha aparece depois do exercício que a pratica.
        Nesse caso ela nomeia esse exercício e não reclama os seguintes — era
        assim que o exercício das décadas do C1 saía debaixo de "Noun forms".
        """
        script = self._step([
            self._exercise("noun_forms"),
            self._inline("transcript", "Linguistically Speaking"),
            self._card("c", "vocabulary", "noun_forms", "Noun forms"),
            self._exercise("decades"),
        ])
        sections = engine._section_of_each_exercise(script)
        assert sections == {"noun_forms": "Noun forms"}

    def test_the_real_steps_only_ever_name_a_section_of_their_own_unit(self):
        """Nenhum step real nomeia uma área que não seja uma secção da sua ficha."""
        checked = 0
        for level in ("A1", "A2", "B1", "B2", "C1", "C2"):
            for variant in ("uk", "us"):
                for unit in ("unit_1", "unit_2"):
                    unit_dir = LESSON / level / variant / unit
                    sheets = _sheets(unit_dir)
                    titles = {section["title"] for sheet in sheets.values()
                              for section in sheet.get("sections", [])}
                    for path in sorted(unit_dir.glob("*.json")):
                        if path.stem == "_unit":
                            continue
                        script = _script(level, variant, path.stem, unit=unit)
                        ids = [b["id"] for b in script["blocks"] if b["type"] in ("exercise", "spoken", "writing")]
                        scores = {block_id: {"correct": 0, "total": 6} for block_id in ids}
                        for name in engine._areas_by_card(script, {"scores": scores})["to_work_on"]:
                            checked += 1
                            assert name in titles, (level, variant, unit, path.stem, name)
        assert checked > 20, checked

    def test_the_name_comes_from_the_sheet_of_the_students_own_edition(self):
        """O título da secção é o da ficha da variante, e as duas diferem."""
        names = {}
        for variant in ("uk", "us"):
            script = _script("A1", variant, "writing")
            ids = [b["id"] for b in script["blocks"] if b["type"] in ("exercise", "writing")]
            scores = {block_id: {"correct": 6, "total": 6} for block_id in ids}
            names[variant] = engine._areas_by_card(script, {"scores": scores})["strong"]
        assert names["uk"] == ["Capital letters and full stops"]
        assert names["us"] == ["Capital letters and periods"]

    def test_the_report_leaves_the_areas_out_when_there_are_none(self):
        """Sem secções atribuíveis, `feedback` vem None e o modal fica sem a secção."""
        script = self._step([self._exercise("e")])
        script["objective_i18n"] = {}
        report = engine.summary_report(script, {"scores": {"e": {"correct": 0, "total": 6}}})
        assert report["feedback"] is None
        assert report["first_try"] == {"correct": 0, "total": 6}
