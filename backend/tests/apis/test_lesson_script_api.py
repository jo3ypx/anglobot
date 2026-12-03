"""
tests/apis/test_lesson_script_api.py

POST /api/lesson/script/ de ponta a ponta com a BD real (pytest-django):
abrir a página ("begin") recomeça um step por concluir e mostra inteiro um
step concluído, "start" devolve o estado sem recomeçar nem gravar, avançar, perguntar ao bot (modelo
substituído), a acção fora do momento (409) e a gravação optimista — se o
estado mudou enquanto o motor corria (outro pedido, outro separador), o
turno não grava por cima e devolve 409 (services/lesson/script/service.py).
"""
import pytest

from api.models import LessonStepContent, LessonStepSession
from api.services.lesson.script import engine
from api.services.lesson.script.speech import ModelSpeaker

# O endpoint do guião das lições.
URL = "/api/lesson/script/"

# Um guião mínimo: um cartão, um momento aberto e o resumo.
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


@pytest.fixture
def script_step(curriculum_unit):
    """O step de vocabulário da unidade com o guião de teste carregado."""
    return LessonStepContent.objects.create(unit=curriculum_unit, variant="UK", step="vocabulary", content=SCRIPT)


def _post(client, **data):
    """Envia um pedido ao endpoint do guião para o step de vocabulário UK da unidade a1-u1."""
    return client.post(URL, {"unit_id": "a1-u1", "step": "vocabulary", "variant": "UK", **data}, format="json")


@pytest.mark.django_db
class LessonScriptApiTests:
    """O endpoint do guião das lições de ponta a ponta."""
    def test_start_then_resume_without_saving_again(self, auth_client, verified_user, script_step):
        """
        "start" abre o step no primeiro cartão e grava a sessão; repetir "start" devolve os mesmos eventos e
        não volta a gravar.
        """
        first = _post(auth_client, action="start")
        assert first.status_code == 200
        assert [e["kind"] for e in first.data["events"]] == ["bot", "bot", "card"]
        assert first.data["state"]["waiting"] == "card"
        session = LessonStepSession.objects.get(user=verified_user)
        assert session.state["rev"] == 1

        again = _post(auth_client, action="start")
        assert again.data["events"] == first.data["events"]
        session.refresh_from_db()
        assert session.state["rev"] == 1  # retomar não grava

    def test_begin_restarts_an_unfinished_step_and_shows_a_finished_one(
        self, auth_client, verified_user, script_step, monkeypatch,
    ):
        """
        "begin" recomeça do princípio um step deixado a meio; depois de o step estar concluído, mostra a
        conversa inteira para rever, sem recomeçar e sem desmarcar a conclusão.
        """
        _post(auth_client, action="begin")
        _post(auth_client, action="continue", block_id="card")
        # Refresh a meio: o step volta ao início.
        again = _post(auth_client, action="begin")
        assert again.status_code == 200
        assert again.data["state"]["waiting"] == "card"
        assert [e["kind"] for e in again.data["events"]] == ["bot", "bot", "card"]
        # Acabado, abrir outra vez mostra a conversa inteira (rever), sem recomeçar.
        _post(auth_client, action="continue", block_id="card")
        _post(auth_client, action="answer", block_id="name", text="I'm Ana.")
        review = _post(auth_client, action="begin")
        assert review.data["state"]["done"] is True
        assert review.data["events"][-1]["kind"] == "summary"
        assert LessonStepSession.objects.get(user=verified_user).completed is True

    def test_continue_message_and_finish(self, auth_client, verified_user, script_step, monkeypatch):
        """
        Avançar leva ao momento aberto; uma pergunta ao bot devolve a resposta do modelo seguida da frase que
        leva de volta à tarefa, com os eventos marcados como conversa ao lado; responder fecha o step no
        resumo e marca-o concluído.
        """
        monkeypatch.setattr(ModelSpeaker, "answer", lambda self, **kwargs: "It means hi.")
        _post(auth_client, action="start")
        moved = _post(auth_client, action="continue", block_id="card")
        assert moved.data["state"]["waiting"] == "open"
        asked = _post(auth_client, action="message", text="What does hello mean?")
        # A resposta do modelo e a frase fixa que leva de volta à tarefa; os
        # eventos da pergunta ficam na conversa ao lado (aside).
        assert asked.data["events"][-1]["text"] == "It means hi. Now answer my question."
        assert all(event.get("aside") for event in asked.data["events"])
        done = _post(auth_client, action="answer", block_id="name", text="I'm Ana.")
        assert done.data["state"]["done"] is True
        assert done.data["events"][-1]["kind"] == "summary"
        assert LessonStepSession.objects.get(user=verified_user).completed is True

    def test_action_out_of_turn_is_409(self, auth_client, script_step):
        """
        Uma acção que não é a que o momento espera devolve 409 com o código de estado desactualizado.
        """
        _post(auth_client, action="start")
        response = _post(auth_client, action="answer", block_id="name", text="Hi")
        assert response.status_code == 409
        assert response.data["code"] == "lesson_script_stale"

    def test_state_changed_while_the_engine_ran_is_409_and_not_overwritten(
        self, auth_client, verified_user, script_step, monkeypatch,
    ):
        """
        Se outro pedido gravar enquanto o motor corre, o turno devolve 409 e não escreve por cima: fica o
        estado gravado pelo outro pedido.
        """
        _post(auth_client, action="start")
        original = engine.continue_block

        def racing_continue(script, state, block_id, speaker=None):
            # Outro pedido grava enquanto este ainda corre.
            """
            Grava uma revisão nova da sessão antes de deixar o motor avançar, simulando outro pedido em paralelo.
            """
            session = LessonStepSession.objects.get(user=verified_user)
            session.state = {**session.state, "rev": session.state["rev"] + 1}
            session.save(update_fields=["state"])
            return original(script, state, block_id, speaker)

        monkeypatch.setattr(engine, "continue_block", racing_continue)
        response = _post(auth_client, action="continue", block_id="card")
        assert response.status_code == 409
        session = LessonStepSession.objects.get(user=verified_user)
        assert session.state["waiting"] == "card" and session.state["rev"] == 2

    def test_step_without_script_is_404(self, auth_client, curriculum_unit):
        """Um step cujo conteúdo não é um guião do motor devolve 404."""
        LessonStepContent.objects.create(unit=curriculum_unit, variant="UK", step="reading", content={"fullText": "x"})
        response = auth_client.post(URL, {"unit_id": "a1-u1", "step": "reading", "action": "start"}, format="json")
        assert response.status_code == 404
