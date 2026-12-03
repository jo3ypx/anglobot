"""
tests/apis/test_chat_block_api.py

O bloqueio das conversas visto de fora, com a base de dados real
(pytest-django).

O que ele é: uma ofensa escrita em **qualquer** conversa conta para a mesma
linha da conta, e a terceira fecha-as **todas** durante uma hora
(services/moderation/strikes.py). As conversas são cinco — o step do roadmap, a
aula de exercícios do Practice, o chat, o Progress Check e o exame de nível —,
e cada uma tem o seu caminho até ao servidor; o que se prova aqui é que
nenhuma delas o deixa passar.

Porque é de ponta a ponta e não por serviço: o guard está em cinco sítios
diferentes (services/chat/chat.py, services/lesson/script/service.py,
services/practice/practice_bank.py, services/exam/exam.py e
services/progress_check/progress_check.py), e o que interessa provar é que não
há porta nenhuma aberta, não que cada função chama a sua linha.

O step perdido não se apaga em lado nenhum: um step por concluir recomeça do
princípio na abertura seguinte (a acção "begin" em
services/lesson/script/service.py), e é por isso que o bloqueio o leva.

Nenhum destes pedidos chama o modelo: uma mensagem ofensiva nunca lhe chega, e
onde o modelo é preciso ele é substituído.
"""
from datetime import timedelta

import pytest
from django.utils import timezone

from api.models import FreeTalkModeration, LessonStepContent

# Os três caminhos até uma conversa.
CHAT = "/api/chat/"
SCRIPT = "/api/lesson/script/"
STATUS = "/api/chat/block-status/"

# Uma conversa já aberta, para a mensagem não ser a abertura.
HISTORY = [{"role": "assistant", "content": "Hi! What did you do today?"}]

# Um guião mínimo com **dois** momentos abertos: com um só, um step recomeçado
# fica no mesmo sítio onde estava e o teste do reinício não provava nada.
STEP_SCRIPT = {
    "engine": 2,
    "objective": "say hello.",
    "unit": "a1-u1",
    "blocks": [
        {"id": "hi", "type": "say", "text": "Hello!"},
        {"id": "name", "type": "open", "text": "Write your name.", "check": {"kind": "free"}},
        {"id": "age", "type": "open", "text": "Write your age.", "check": {"kind": "free"}},
        {"id": "end", "type": "summary", "text": "Bye."},
    ],
}


@pytest.fixture
def script_step(curriculum_unit):
    """O step de vocabulário da unidade com o guião de teste carregado."""
    return LessonStepContent.objects.create(
        unit=curriculum_unit, variant="UK", step="vocabulary", content=STEP_SCRIPT,
    )


def _say(client, text, history=HISTORY):
    """Uma mensagem no chat, no modo free talk."""
    return client.post(CHAT, {"message": text, "history": history, "mode": "free-talk"}, format="json")


def _step(client, **data):
    """Um pedido ao motor do guião, para o step de vocabulário UK da unidade a1-u1."""
    return client.post(SCRIPT, {"unit_id": "a1-u1", "step": "vocabulary", "variant": "UK", **data}, format="json")


def _block(user):
    """Põe a conta bloqueada por uma hora, sem passar pelas ofensas."""
    FreeTalkModeration.objects.update_or_create(
        user=user, defaults={"blocked_until": timezone.now() + timedelta(hours=1)},
    )


@pytest.mark.django_db
class ChatBlockStatusTests:
    """GET /api/chat/block-status/, que os cartões lêem antes de abrir uma conversa."""

    def test_sem_bloqueio_diz_que_nao_ha(self, auth_client, verified_user):
        """Uma conta limpa não está bloqueada e não tem hora de fim."""
        response = auth_client.get(STATUS)

        assert response.status_code == 200
        assert response.data == {"blocked": False, "blocked_until": None}

    def test_com_bloqueio_diz_ate_quando(self, auth_client, verified_user):
        """Bloqueada, devolve a hora do fim, que é o que o aviso mostra ao aluno."""
        _block(verified_user)

        response = auth_client.get(STATUS)

        assert response.data["blocked"] is True
        assert response.data["blocked_until"] is not None

    def test_um_bloqueio_que_ja_passou_nao_conta(self, auth_client, verified_user):
        """Passada a hora, a conta volta a estar livre sem ninguém lhe tocar."""
        FreeTalkModeration.objects.update_or_create(
            user=verified_user, defaults={"blocked_until": timezone.now() - timedelta(seconds=1)},
        )

        assert auth_client.get(STATUS).data["blocked"] is False


@pytest.mark.django_db
class BlockClosesEveryChatTests:
    """Bloqueada a conta, nenhuma das conversas abre."""

    def test_o_chat_recusa_a_mensagem_e_a_abertura(self, auth_client, verified_user, progress):
        """
        Com a conta bloqueada o chat recusa tudo: a mensagem do aluno e também a
        abertura, que é pedida pela app e não escrita por ele.
        """
        _block(verified_user)

        sent = _say(auth_client, "Hello")
        assert sent.status_code == 403
        assert sent.data["code"] == "chat_blocked"

        # A abertura (sem histórico) também: sem isto o aluno entrava na
        # conversa e só descobria o bloqueio ao escrever.
        opening = _say(auth_client, "Hello", history=[])
        assert opening.status_code == 403
        assert opening.data["code"] == "chat_blocked"

    def test_o_step_do_roadmap_nao_abre(self, auth_client, verified_user, script_step):
        """O motor do guião recusa abrir o step: um step é uma conversa como as outras."""
        _block(verified_user)

        response = _step(auth_client, action="begin")

        assert response.status_code == 403
        assert response.data["code"] == "chat_blocked"

    def test_um_step_a_meio_morre_com_o_bloqueio_e_recomeca_depois(
        self, auth_client, verified_user, script_step,
    ):
        """
        Bloqueada a conta a meio de um step, nenhuma acção dele passa; passada a
        hora, o step volta do princípio — é a consequência, e não é preciso
        apagar nada para ela acontecer.
        """
        _step(auth_client, action="begin")
        answered = _step(auth_client, action="answer", block_id="name", text="I'm Ana.")
        assert answered.data["state"]["progress"]["done"] == 1

        _block(verified_user)
        assert _step(auth_client, action="answer", block_id="age", text="I'm twenty.").status_code == 403

        # Passada a hora, abrir a página recomeça o step por concluir: o que
        # estava respondido perdeu-se.
        FreeTalkModeration.objects.filter(user=verified_user).update(
            blocked_until=timezone.now() - timedelta(seconds=1),
        )
        again = _step(auth_client, action="begin")
        assert again.status_code == 200
        assert again.data["state"]["block_id"] == "name"
        assert again.data["state"]["progress"]["done"] == 0

    def test_a_aula_do_practice_nao_responde(self, auth_client, verified_user, progress):
        """A aula de um exercício também é uma conversa, e fecha com as outras."""
        _block(verified_user)

        response = auth_client.post(
            "/api/practice/bank/lesson-turn/",
            {"exercise_id": 1, "variant": "UK", "stage": "open"},
            format="json",
        )

        assert response.status_code == 403
        assert response.data["code"] == "chat_blocked"


@pytest.mark.django_db
class OffencesCountAcrossChatsTests:
    """A contagem é da conta: as ofensas somam venham de onde vierem."""

    def test_uma_ofensa_num_step_conta_no_chat(self, auth_client, verified_user, script_step, progress):
        """
        Uma ofensa escrita num step do roadmap soma à mesma conta: a seguinte,
        escrita no chat, já é a segunda.
        """
        _step(auth_client, action="begin")
        offended = _step(auth_client, action="answer", block_id="name", text="merda")

        assert offended.status_code == 200
        # O texto do aluno não entra na conversa; fica o aviso.
        moderation = [event for event in offended.data["events"] if event["kind"] == "moderation"]
        assert moderation and moderation[0]["moderation"]["count"] == 1

        # A segunda, no chat, conta sobre a primeira.
        assert _say(auth_client, "you're useless").data["moderation"]["count"] == 2

    def test_a_terceira_ofensa_num_step_bloqueia_tudo(
        self, auth_client, verified_user, script_step, progress,
    ):
        """A terceira ofensa fecha a conta, mesmo quando é escrita dentro de um step."""
        _step(auth_client, action="begin")
        _step(auth_client, action="answer", block_id="name", text="merda")
        _say(auth_client, "you're useless")

        third = _step(auth_client, action="answer", block_id="name", text="cala-te")
        assert third.status_code == 403
        assert third.data["code"] == "chat_blocked"

        # E o chat fica fechado com o step.
        assert _say(auth_client, "Hello").status_code == 403

    def test_o_exame_de_nivel_nao_abre(self, auth_client, verified_user):
        """
        O exame recusa antes de olhar para o nível, para as unidades ou para o
        período de espera: a conta bloqueada não abre nenhuma das cinco
        actividades, e o exame é uma delas. A ordem importa — a seguir ao
        bloqueio vem a verificação do nível, que nesta base de dados daria 404,
        e o que se quer ver é o 403.
        """
        _block(verified_user)

        response = auth_client.post(
            "/api/exam/start/", {"level": "A1", "variant": "UK", "module": "listening"}, format="json",
        )

        assert response.status_code == 403
        assert response.data["code"] == "chat_blocked"
        assert "blocked_until" in response.data["extra"]

    def test_o_progress_check_nao_abre(self, auth_client, verified_user):
        """
        O mesmo no Progress Check, e também antes da unidade: uma unidade que
        não existe daria 404, e aqui a resposta é o bloqueio.
        """
        _block(verified_user)

        response = auth_client.post(
            "/api/progress-check/start/",
            {"unit_code": "a1-u1", "variant": "UK", "module": "listening"},
            format="json",
        )

        assert response.status_code == 403
        assert response.data["code"] == "chat_blocked"

    def test_sem_bloqueio_as_duas_avaliacoes_passam_deste_ponto(self, auth_client, verified_user):
        """
        A porta nova não fecha nada a quem não está bloqueado: sem bloqueio, os
        dois pedidos passam do guard e param na regra seguinte — o nível sem
        exame e a unidade que não existe nesta base de dados. O que se prova é
        que a recusa não é 403.
        """
        exame = auth_client.post(
            "/api/exam/start/", {"level": "A1", "variant": "UK", "module": "listening"}, format="json",
        )
        check = auth_client.post(
            "/api/progress-check/start/",
            {"unit_code": "a1-u1", "variant": "UK", "module": "listening"},
            format="json",
        )

        assert exame.status_code != 403
        assert check.status_code != 403
