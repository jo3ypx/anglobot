"""
tests/apis/test_lesson_script_progress_api.py

Com a base de dados real (pytest-django):
- um step concluído do motor das lições não se altera: a conversa gravada
  (LessonStepSession) é a que o aluno revê, e nenhuma acção a muda — só se lê
  (services/lesson/script/service.py);
- concluir um step do motor novo (o servidor marca-o no fim do guião,
  services/lesson/script/completion.py) desbloqueia os exercícios dessa
  unidade no Practice (selectors/practice/practice_bank.py:
  unlocked_unit_codes), e o browser não consegue marcar steps pelo PATCH
  /api/progress/update/;
- a exportação dos dados pessoais (RGPD) leva a conversa de cada step;
- o Progress Check de uma unidade em construção não começa
  (selectors/curriculum/curriculum.py:unit_under_construction), e o roadmap
  diz quais são;
- o exame de um nível sem exame não começa (selectors/exam/exam.py:
  exam_levels_available: só conta um nível com exercícios **activos** nos
  quatro módulos), e o roadmap diz se o nível tem exame;
- as palavras guardadas da Word of the Day: Guardar (sem duplicar, só as marcas
  conhecidas), a lista por edição e Retirar (404 com a palavra de outro aluno).
"""
import pytest

from api.models import LessonStepContent, LessonStepSession, PracticeExercise

# O ponto de entrada do motor das lições.
URL = "/api/lesson/script/"

# O guião mínimo montado nos testes: uma fala, um cartão, um momento aberto e o resumo.
SCRIPT = {
    "engine": 2,
    "objective": "say hello.",
    "unit": "a1-u1",
    "blocks": [
        {"id": "hi", "type": "say", "text": "Hello!"},
        {"id": "card", "type": "card", "text": "Look.",
         "card": {"sheet": "", "section_id": "card", "title": "Hi", "blocks": [{"type": "text", "text": "Hi."}]}},
        {"id": "name", "type": "open", "text": "Write something.", "check": {"kind": "free"}},
        {"id": "end", "type": "summary", "text": "Bye."},
    ],
}


def _post(client, step="grammar_in_context", **data):
    """Envia um pedido ao motor das lições para a unidade a1-u1, na edição britânica."""
    return client.post(URL, {"unit_id": "a1-u1", "step": step, "variant": "UK", **data}, format="json")


def _finish(client, step="grammar_in_context"):
    """Percorre o guião até ao fim e confirma que o step ficou concluído."""
    _post(client, step, action="begin")
    _post(client, step, action="continue", block_id="card")
    done = _post(client, step, action="answer", block_id="name", text="I'm Ana.")
    assert done.data["state"]["done"] is True


@pytest.fixture
def script_step(curriculum_unit):
    """O conteúdo do step `grammar_in_context` da unidade, com o guião `SCRIPT`."""
    return LessonStepContent.objects.create(
        unit=curriculum_unit, variant="UK", step="grammar_in_context", content=SCRIPT,
    )


@pytest.mark.django_db
class FinishedStepIsReadOnlyTests:
    """Um step concluído só se lê: nenhuma acção altera a conversa gravada."""
    def test_no_action_changes_a_finished_step(self, auth_client, verified_user, script_step):
        """
        Todas as acções sobre um step concluído devolvem 409 `lesson_script_stale`, a de recomeçar
        devolve 400, e o estado gravado fica igual.
        """
        _finish(auth_client)
        session = LessonStepSession.objects.get(user=verified_user)
        saved_state = session.state

        attempts = [
            {"action": "continue", "block_id": "card"},
            {"action": "answer", "block_id": "name", "text": "Something else."},
            {"action": "message", "text": "Can we start again?"},
            {"action": "grade", "block_id": "name", "answers": {"1": "A"}},
            {"action": "spoken_finish", "block_id": "name", "transcripts": {"1": "hi"}},
            {"action": "writing", "block_id": "name", "text": "A new text.", "stage": "rewrite"},
        ]
        for attempt in attempts:
            response = _post(auth_client, **attempt)
            assert response.status_code == 409, attempt
            assert response.data["code"] == "lesson_script_stale"

        # Não há acção de recomeçar um step.
        assert _post(auth_client, action="restart").status_code == 400

        session.refresh_from_db()
        assert session.state == saved_state
        assert session.completed is True

    def test_reopening_a_finished_step_shows_the_saved_conversation(self, auth_client, verified_user, script_step):
        """Reabrir um step concluído devolve os eventos gravados sem lhes mexer na revisão."""
        _finish(auth_client)
        saved = LessonStepSession.objects.get(user=verified_user).state
        for action in ("begin", "start"):
            response = _post(auth_client, action=action)
            assert response.status_code == 200
            assert response.data["events"] == saved["events"]
            assert response.data["state"]["done"] is True
        assert LessonStepSession.objects.get(user=verified_user).state["rev"] == saved["rev"]


@pytest.mark.django_db
class FinishingAStepUnlocksPracticeTests:
    """Concluir um step abre os exercícios dessa unidade no Practice."""
    def test_marking_the_grammar_step_unlocks_that_units_grammar_exercises(
        self, auth_client, curriculum_unit, progress, script_step,
    ):
        """
        Antes de concluir o step de gramática o banco vem vazio; depois traz os exercícios da
        unidade e o tema da conversa livre passa a sair dela.
        """
        progress.current_unit = curriculum_unit
        progress.current_unit_code = curriculum_unit.code
        progress.save(update_fields=["current_unit", "current_unit_code"])
        PracticeExercise.objects.create(
            unit=curriculum_unit, variant="UK", skill="grammar", exercise_type="gap_multiple_choice",
            content={"topic": "be", "instructions": "x", "questions": [{"number": 1, "answer": "A"}]},
            fixture_key="my_grammar/A1/uk/unit_1/be_01.txt",
        )
        bank = "/api/practice/bank/list/"
        assert auth_client.get(bank, {"skill": "grammar", "variant": "UK"}).data == {"exercises": []}

        _finish(auth_client)
        # O servidor marcou o step no fim do guião, sem pedido do browser.
        progress.refresh_from_db()
        assert "a1-u1:grammar_in_context" in progress.completed_steps

        exercises = auth_client.get(bank, {"skill": "grammar", "variant": "UK"}).data["exercises"]
        assert [exercise["topic"] for exercise in exercises] == ["be"]
        # E o tema da conversa livre do "Suggested for you" passa a sair dele.
        topic = auth_client.get("/api/practice/grammar/next/", {"variant": "UK"}).data["entry"]
        assert topic == {"unit_code": "a1-u1", "level": "A1", "grammar_point": "be"}


@pytest.mark.django_db
class UnitUnderConstructionTests:
    """Unidades em construção: o Progress Check não começa e o roadmap identifica-as."""
    def test_progress_check_of_a_unit_under_construction_does_not_start(self, auth_client, curriculum_unit, progress):
        """O Progress Check de uma unidade em construção devolve 409 `unit_under_construction`."""
        curriculum_unit.data = {"steps": ["lesson_intro"]}
        curriculum_unit.save(update_fields=["data"])
        response = auth_client.post(
            "/api/progress-check/start/", {"unit_code": "a1-u1", "variant": "UK"}, format="json",
        )
        assert response.status_code == 409
        assert response.data["code"] == "unit_under_construction"

    def test_the_roadmap_says_which_units_are_under_construction(self, curriculum_unit):
        """Uma unidade está em construção se lhe faltam steps ou se não tem Progress Check."""
        from api.selectors.curriculum.curriculum import LESSON_STEPS, unit_under_construction

        curriculum_unit.data = {"steps": ["lesson_intro"]}
        assert unit_under_construction(unit=curriculum_unit, variant="UK", pc_units={"a1-u1"}) is True
        curriculum_unit.data = {"steps": list(LESSON_STEPS)}
        assert unit_under_construction(unit=curriculum_unit, variant="UK", pc_units=set()) is True
        assert unit_under_construction(unit=curriculum_unit, variant="UK", pc_units={"a1-u1"}) is False


@pytest.mark.django_db
class PersonalDataExportTests:
    """A exportação dos dados pessoais e o que leva de cada step."""
    def test_export_has_the_learners_side_of_each_lesson_step(self, auth_client, script_step):
        """A exportação traz os steps com a parte do aluno e não traz a chave `conversations`."""
        import json

        _finish(auth_client)
        data = json.loads(auth_client.get("/api/auth/export-data/").content)
        assert "conversations" not in data
        [step] = data["lesson_steps"]
        assert step["unit_code"] == "a1-u1" and step["step"] == "grammar_in_context"
        assert step["completed"] is True
        assert step["your_turns"][-1]["kind"] == "summary"
        assert step["your_turns"][-1]["report"]

    def test_export_leaves_the_lesson_script_out(self, auth_client, script_step):
        """
        O guião da lição não sai na exportação: nem as falas do bot, nem as
        fichas, nem os enunciados dos exercícios.

        A portabilidade é sobre os dados do aluno. O conteúdo do curso é do
        AngloBot: levá-lo inteiro num JSON que qualquer conta descarrega com um
        clique é entregar o currículo, e não dar ao aluno nada de si.
        """
        import json

        _finish(auth_client)
        data = json.loads(auth_client.get("/api/auth/export-data/").content)
        [step] = data["lesson_steps"]

        assert "events" not in step
        kinds = {event["kind"] for event in step["your_turns"]}
        assert not kinds & {"bot", "card", "picture"}
        # Nenhum evento leva o enunciado nem o material de apoio.
        for event in step["your_turns"]:
            assert not {"content", "reference", "suggestions", "audio", "text"} & set(event) - {"text"}
        # "text" só existe no que o próprio aluno escreveu (e no texto que
        # entregou num exercício de escrita), nunca numa fala da lição.
        assert all(
            event["kind"] in {"user", "writing"} for event in step["your_turns"] if "text" in event
        )


@pytest.mark.django_db
class LevelWithoutExamTests:
    """O exame de um nível sem exercícios nos quatro módulos."""
    def test_the_exam_of_a_level_without_exercises_does_not_start(self, auth_client, progress):
        """Começar o exame de um nível sem exercícios devolve 404 `level_exam_not_found`."""
        response = auth_client.post(
            "/api/exam/start/", {"level": "C1", "variant": "UK", "module": "listening"}, format="json",
        )
        assert response.status_code == 404
        assert response.data["code"] == "level_exam_not_found"

    def test_a_level_needs_the_four_modules_to_have_an_exam(self, db):
        """
        Um nível só entra na lista de exames quando tem exercícios nos quatro módulos, e a edição
        é comparada sem distinguir maiúsculas.
        """
        from api.models.exam.level_exam import ExamExercise
        from api.selectors.exam.exam import exam_levels_available

        modules = [choice for choice, _label in ExamExercise.MODULE_CHOICES]
        for module in modules[:-1]:
            ExamExercise.objects.create(
                level="B1", variant="UK", module=module, part=1, number=1,
                exercise_type="multiple_choice_extracts", content={},
            )
        assert exam_levels_available(variant="UK") == set()
        ExamExercise.objects.create(
            level="B1", variant="UK", module=modules[-1], part=1, number=1,
            exercise_type="multiple_choice_extracts", content={},
        )
        assert exam_levels_available(variant="uk") == {"B1"}
        assert exam_levels_available(variant="US") == set()

    def test_an_inactive_module_takes_the_level_out_of_the_list(self, db):
        """
        Desactivar os exercícios de um módulo tira o nível da lista: é a mesma
        condição que o sorteio da prova aplica, e sem ela o módulo abria sem
        exercícios e era pontuado a zero.
        """
        from api.models.exam.level_exam import ExamExercise
        from api.selectors.exam.exam import exam_levels_available

        modules = [choice for choice, _label in ExamExercise.MODULE_CHOICES]
        for module in modules:
            ExamExercise.objects.create(
                level="B1", variant="UK", module=module, part=1, number=1,
                exercise_type="multiple_choice_extracts", content={},
            )
        assert exam_levels_available(variant="UK") == {"B1"}

        ExamExercise.objects.filter(level="B1", variant="UK", module=modules[0]).update(active=False)
        assert exam_levels_available(variant="UK") == set()


@pytest.mark.django_db
class SavedWordsApiTests:
    # A palavra enviada para guardar, com uma marca de detalhe desconhecida (`unknown`).
    """As palavras guardadas da Word of the Day: guardar, listar por edição e retirar."""
    WORD = {
        "word": "Gorgeous", "variant": "UK", "level": "B1",
        "definitions": ["Very beautiful.", "Very pleasant."],
        "examples": ["What a gorgeous day!", "The food was gorgeous."],
        "details": {"phonetic": "/ˈɡɔː.dʒəs/", "type": "adjective", "is_idiom": False, "unknown": "x"},
    }

    def test_saving_lists_and_removing_a_word(self, auth_client, verified_user):
        """
        Guardar grava a palavra em minúsculas e só com as marcas de detalhe conhecidas, guardar
        outra vez não duplica, a lista é por edição, e retirar devolve 204.
        """
        saved = auth_client.post("/api/vocabulary/add/", self.WORD, format="json")
        assert saved.status_code == 200
        assert saved.data["word"] == "gorgeous"
        # Só as marcas conhecidas e com valor.
        assert saved.data["details"] == {"phonetic": "/ˈɡɔː.dʒəs/", "type": "adjective"}
        # Guardar outra vez não duplica.
        auth_client.post("/api/vocabulary/add/", self.WORD, format="json")

        listed = auth_client.get("/api/vocabulary/bank/", {"variant": "UK"}).data
        assert [entry["word"] for entry in listed] == ["gorgeous"]
        assert listed[0]["definitions"] == self.WORD["definitions"]
        assert listed[0]["examples"] == self.WORD["examples"]
        assert auth_client.get("/api/vocabulary/bank/", {"variant": "US"}).data == []

        removed = auth_client.delete(f"/api/vocabulary/{listed[0]['id']}/")
        assert removed.status_code == 204
        assert auth_client.get("/api/vocabulary/bank/", {"variant": "UK"}).data == []

    def test_another_learners_word_is_not_removed(self, auth_client, verified_user, db):
        """Retirar a palavra de outro aluno devolve 404 e a palavra continua gravada."""
        from django.contrib.auth import get_user_model

        from api.models import VocabularyEntry

        other = get_user_model().objects.create_user(username="other31", email="o31@example.com", password="x-Pass-12345")
        entry = VocabularyEntry.objects.create(user=other, word="gorgeous", level="B1", variant="UK")
        assert auth_client.delete(f"/api/vocabulary/{entry.id}/").status_code == 404
        assert VocabularyEntry.objects.filter(id=entry.id).exists()

    def test_a_word_is_required(self, auth_client):
        """Guardar sem palavra devolve 400."""
        assert auth_client.post("/api/vocabulary/add/", {"word": " ", "variant": "UK"}, format="json").status_code == 400


@pytest.mark.django_db
class ServerCompletesTheStepTests:
    """Quem marca o step como concluído é o servidor, no fim do guião."""
    def _progress(self, progress, unit):
        """Põe o progresso do aluno na unidade dada e no step de gramática."""
        progress.current_unit = unit
        progress.current_unit_code = unit.code
        progress.current_step_id = "grammar_in_context"
        progress.save(update_fields=["current_unit", "current_unit_code", "current_step_id"])

    def test_the_last_turn_marks_the_step_with_the_report(self, auth_client, curriculum_unit, progress, script_step):
        """O último turno do guião marca o step e grava o registo com o relatório e a data."""
        self._progress(progress, curriculum_unit)
        _post(auth_client, action="begin")
        _post(auth_client, action="continue", block_id="card")
        last = _post(auth_client, action="answer", block_id="name", text="I'm Ana.")
        assert last.data["state"]["done"] is True
        progress.refresh_from_db()
        assert progress.completed_steps == ["a1-u1:grammar_in_context"]
        entry = progress.completed_steps_log[-1]
        assert entry["step_key"] == "a1-u1:grammar_in_context"
        assert isinstance(entry["report"], dict) and entry["completed_at"]

    def test_the_step_is_marked_only_once(self, auth_client, curriculum_unit, progress, script_step):
        """Rever um step concluído não o marca outra vez."""
        self._progress(progress, curriculum_unit)
        _finish(auth_client)
        _post(auth_client, action="begin")  # rever um step concluído
        progress.refresh_from_db()
        assert progress.completed_steps.count("a1-u1:grammar_in_context") == 1
        assert len(progress.completed_steps_log) == 1

    def test_an_unfinished_step_marks_nothing(self, auth_client, curriculum_unit, progress, script_step):
        """Um step deixado a meio não marca nada."""
        self._progress(progress, curriculum_unit)
        _post(auth_client, action="begin")
        _post(auth_client, action="continue", block_id="card")
        progress.refresh_from_db()
        assert progress.completed_steps == []

    def test_the_browser_cannot_mark_steps_or_units(self, auth_client, progress):
        """O PATCH do progresso não marca steps nem unidades, e grava os campos que lhe competem."""
        response = auth_client.patch(
            "/api/progress/update/",
            {"variant": "UK", "completed_step": "grammar_in_context", "completed_unit": "a1-u1",
             "next_step_id": "reading", "bot_voice": "amy"},
            format="json",
        )
        assert response.status_code == 200
        progress.refresh_from_db()
        assert progress.completed_steps == [] and progress.completed_units == []
        assert progress.bot_voice == "amy"
