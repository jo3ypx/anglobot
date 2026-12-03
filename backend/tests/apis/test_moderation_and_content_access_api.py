"""
tests/apis/test_moderation_and_content_access_api.py

Com a base de dados real (pytest-django):
- o bloqueio das conversas (services/moderation/strikes.py): dois avisos, a 3.ª
  ofensa bloqueia 1 hora, o bloqueio resiste a uma conversa nova e acaba ao fim
  da hora; a 1.ª pergunta sobre o significado de um palavrão não conta. A
  contagem é da conta e não da conversa: as ofensas de modos diferentes somam
  umas às outras, e o bloqueio fecha-os todos;
- GET /api/lesson/step-content/ (selectors/lesson/step_content.py): só depois
  de o step estar concluído, e sem respostas;
- GET /api/practice/bank/list/ (selectors/practice/practice_bank.py): só os
  exercícios desbloqueados, sem conteúdo.

Nenhum destes pedidos chama o modelo: as mensagens ofensivas nunca lhe chegam.
"""
from datetime import timedelta

import pytest
from django.utils import timezone

from api.models import FreeTalkModeration, LessonStepContent, PracticeExercise

# O endpoint da conversa e uma conversa já aberta, com uma fala do bot.
CHAT = "/api/chat/"
HISTORY = [{"role": "assistant", "content": "Hi! What did you do today?"}]


def _say(client, text, history=HISTORY):
    """Envia uma mensagem ao endpoint da conversa, no modo free talk."""
    return client.post(CHAT, {"message": text, "history": history, "mode": "free-talk"}, format="json")


@pytest.mark.django_db
class FreeTalkModerationApiTests:
    """A moderação do free talk vista pelo endpoint da conversa."""
    def test_two_warnings_then_one_hour_block(self, auth_client, verified_user, progress):
        """
        As duas primeiras ofensas devolvem 200 com o aviso e a contagem; a terceira devolve 403 com o código
        do bloqueio e a data do fim. Abrir uma conversa nova continua bloqueado, e passada a hora os avisos
        recomeçam do primeiro.
        """
        first = _say(auth_client, "merda")
        assert first.status_code == 200
        assert first.data["status"] == "moderation"
        assert first.data["moderation"] == {"kind": "warning", "count": 1, "limit": 2}
        second = _say(auth_client, "you're useless")
        assert second.data["moderation"]["count"] == 2

        third = _say(auth_client, "cala-te")
        assert third.status_code == 403
        assert third.data["code"] == "chat_blocked"
        assert "blocked_until" in third.data["extra"]

        # Uma conversa nova (sem histórico, a abertura) continua bloqueada.
        opening = _say(auth_client, "Hello", history=[])
        assert opening.status_code == 403

        # Passada a hora, volta a funcionar (e os avisos recomeçaram do zero).
        row = FreeTalkModeration.objects.get(user=verified_user)
        row.blocked_until = timezone.now() - timedelta(seconds=1)
        row.save(update_fields=["blocked_until"])
        again = _say(auth_client, "merda")
        assert again.data["moderation"]["count"] == 1

    def test_first_meaning_question_is_not_a_warning(self, auth_client, verified_user, progress):
        """
        A primeira pergunta pelo significado de um palavrão devolve o tipo próprio sem somar aviso; insistir
        já dá aviso.
        """
        asked = _say(auth_client, "what does fuck mean?")
        assert asked.data["moderation"] == {"kind": "meaning", "count": 0, "limit": 2}
        insisted = _say(auth_client, "what does fuck mean?")
        assert insisted.data["moderation"]["kind"] == "warning"

    def test_offences_in_different_chats_add_up_to_the_same_block(self, auth_client, progress):
        # A contagem é da conta e não da conversa: ofender num sítio e continuar noutro é
        # continuar a contar, e o bloqueio que daí vem fecha os dois.
        """Ofensas em modos diferentes somam, e a terceira bloqueia seja onde for."""
        outside = auth_client.post(
            CHAT, {"message": "merda", "history": HISTORY, "mode": "progress_check",
                   "step_id": "progress_check_instructions"}, format="json",
        )
        assert outside.status_code == 200
        assert outside.data["moderation"] == {"kind": "warning", "count": 1, "limit": 2}

        # A segunda no free talk conta sobre a primeira, que foi noutro modo.
        assert _say(auth_client, "you're useless").data["moderation"]["count"] == 2

        # A terceira, outra vez fora do free talk, bloqueia.
        third = auth_client.post(
            CHAT, {"message": "cala-te", "history": HISTORY, "mode": "progress_check",
                   "step_id": "progress_check_instructions"}, format="json",
        )
        assert third.status_code == 403
        assert third.data["code"] == "chat_blocked"

        # E o free talk fica fechado com ele.
        assert _say(auth_client, "Hello").status_code == 403


# Um guião mínimo com um cartão, um exercício com referência e o resumo.
SCRIPT = {
    "engine": 2,
    "objective": "say hello.",
    "blocks": [
        {"id": "card", "type": "card", "text": "Look.",
         "card": {"sheet": "", "section_id": "card", "title": "Hi", "blocks": [{"type": "text", "text": "Hi."}]}},
        {"id": "ex", "type": "exercise", "text": "Try.", "exercise_type": "gap_multiple_choice",
         "content": {"topic": "T", "instructions": "x", "questions": [
             {"number": 1, "stem": "[[1]]", "options": {"A": "a", "B": "b"}, "answer": "B"}]},
         "reference": [{"type": "chat", "title": "Our group", "messages": [{"name": "Li", "text": "Hi, I'm Li."}]}]},
        {"id": "end", "type": "summary", "text": "Bye."},
    ],
}


@pytest.mark.django_db
class StepContentApiTests:
    """O endpoint do material de estudo de um step."""
    def _get(self, client, step="reading"):
        """Pede o material de estudo do step indicado da unidade a1-u1, na edição britânica."""
        return client.get("/api/lesson/step-content/", {"unit_id": "a1-u1", "step": step, "variant": "UK"})

    def test_only_after_the_step_is_completed_and_without_answers(self, auth_client, curriculum_unit, progress):
        """
        Antes de o step estar concluído devolve 404; depois, devolve as secções dos cartões e das referências
        pela ordem do guião, e nenhuma resposta certa.
        """
        LessonStepContent.objects.create(unit=curriculum_unit, variant="UK", step="reading", content=SCRIPT)
        assert self._get(auth_client).status_code == 404
        progress.completed_steps = ["a1-u1:reading"]
        progress.save(update_fields=["completed_steps"])
        response = self._get(auth_client)
        assert response.status_code == 200
        assert set(response.data) == {"sections", "writing"}
        assert [section["title"] for section in response.data["sections"]] == ["Hi", "Our group"]
        assert '"answer"' not in str(response.data).replace("'", '"')

    def test_a_step_without_a_script_is_not_found(self, auth_client, curriculum_unit, progress):
        # Um conteúdo sem "engine": 2 não é um guião do motor, e o loader
        # recusa-o.
        """Um step cujo conteúdo não é um guião do motor devolve 404, mesmo estando concluído."""
        LessonStepContent.objects.create(unit=curriculum_unit, variant="UK", step="reading", content={"fullText": "x"})
        progress.completed_steps = ["a1-u1:reading"]
        progress.save(update_fields=["completed_steps"])
        assert self._get(auth_client).status_code == 404


@pytest.mark.django_db
class PracticeBankListApiTests:
    """O endpoint da lista do banco de Practice."""
    def test_only_unlocked_exercises_without_content(self, auth_client, curriculum_unit, progress):
        """
        Enquanto o step que desbloqueia o skill não estiver concluído a lista vem vazia; depois, o exercício
        aparece com o tema e por fazer, e sem o conteúdo nem as respostas.
        """
        PracticeExercise.objects.create(
            unit=curriculum_unit, variant="UK", skill="grammar", exercise_type="gap_multiple_choice",
            content={"topic": "be", "instructions": "x", "questions": [{"number": 1, "answer": "A"}]},
            fixture_key="my_grammar/A1/uk/unit_1/be_01.txt",
        )
        url = "/api/practice/bank/list/"
        assert auth_client.get(url, {"skill": "grammar", "variant": "UK"}).data == {"exercises": []}
        progress.completed_steps = ["a1-u1:grammar_in_context"]
        progress.save(update_fields=["completed_steps"])
        exercises = auth_client.get(url, {"skill": "grammar", "variant": "UK"}).data["exercises"]
        assert len(exercises) == 1
        assert exercises[0]["topic"] == "be" and exercises[0]["done"] is False
        assert "content" not in exercises[0] and "answer" not in str(exercises[0])
