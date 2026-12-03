"""
tests/apis/test_activity_lock_api.py

As três rotas do ferrolho de actividade vistas de fora, com a base de dados real
(pytest-django): `activity/claim/`, `activity/heartbeat/` e `activity/release/`.

O que elas são: a metade da conta do ferrolho que impede a mesma conta de correr
duas actividades ao mesmo tempo. A outra metade vive no browser
(`lib/activityLock.ts`) e não vê um segundo dispositivo; esta vê.

As regras do serviço estão provadas em `tests/services/test_activity_lock.py`.
O que se prova aqui é o que só o contrato HTTP decide: que as três exigem
sessão, que a recusa vem em **200 com `held` falso** e não num estado de erro, e
que um corpo inválido não chega ao serviço.

**O 200 na recusa não é descuido.** O browser distingue «o servidor disse que
não» de «o pedido não chegou», e trata as duas de maneiras opostas: a primeira
barra, a segunda deixa entrar (`hooks/system/useActivityLock.ts`). Um 409
misturava a recusa com a família dos erros que o cliente ignora.
"""
import pytest

from api.models import ActivityLock

CLAIM = "/api/activity/claim/"
HEARTBEAT = "/api/activity/heartbeat/"
RELEASE = "/api/activity/release/"

DONO = "separador-a"
OUTRO = "separador-b"


@pytest.mark.django_db
class SemSessaoTests:
    """As três rotas são da conta, e a conta vem do token."""

    @pytest.mark.parametrize("rota", [CLAIM, HEARTBEAT, RELEASE])
    def test_sem_token_recusa(self, api_client, rota):
        """Sem sessão não há conta, e sem conta não há ferrolho que pedir."""
        resposta = api_client.post(rota, {"activity": "lesson", "holder": DONO}, format="json")

        assert resposta.status_code == 401


@pytest.mark.django_db
class PedirPelaApiTests:
    """O pedido do ferrolho pela rota."""

    def test_primeiro_pedido_fica_com_o_ferrolho(self, auth_client, verified_user):
        """O primeiro a pedir recebe `held` verdadeiro e a linha é criada."""
        resposta = auth_client.post(CLAIM, {"activity": "lesson", "holder": DONO}, format="json")

        assert resposta.status_code == 200
        assert resposta.json() == {"held": True}
        assert ActivityLock.objects.filter(user=verified_user).count() == 1

    def test_segundo_separador_recebe_200_com_held_falso(self, auth_client):
        """
        A recusa é uma resposta à pergunta, não um erro do pedido: 200, com
        `held` falso e a actividade que está aberta.
        """
        auth_client.post(CLAIM, {"activity": "level_exam", "holder": DONO}, format="json")

        resposta = auth_client.post(CLAIM, {"activity": "lesson", "holder": OUTRO}, format="json")

        assert resposta.status_code == 200
        assert resposta.json() == {"held": False, "activity": "level_exam"}

    def test_actividade_fora_da_lista_e_recusada_antes_do_servico(self, auth_client, verified_user):
        """
        Uma actividade que não existe não chega ao serviço: o serializador
        recusa com 400 e nenhuma linha é criada.
        """
        resposta = auth_client.post(CLAIM, {"activity": "ginastica", "holder": DONO}, format="json")

        assert resposta.status_code == 400
        assert not ActivityLock.objects.filter(user=verified_user).exists()

    def test_pedido_sem_dono_e_recusado(self, auth_client, verified_user):
        """
        Sem `holder` não há a quem atribuir o ferrolho, e uma linha sem dono
        nunca mais seria libertada por ninguém.
        """
        resposta = auth_client.post(CLAIM, {"activity": "lesson"}, format="json")

        assert resposta.status_code == 400
        assert not ActivityLock.objects.filter(user=verified_user).exists()


@pytest.mark.django_db
class BatimentoPelaApiTests:
    """A renovação pela rota."""

    def test_o_dono_renova(self, auth_client):
        """O batimento do dono devolve `held` verdadeiro."""
        auth_client.post(CLAIM, {"activity": "lesson", "holder": DONO}, format="json")

        resposta = auth_client.post(HEARTBEAT, {"holder": DONO}, format="json")

        assert resposta.status_code == 200
        assert resposta.json() == {"held": True}

    def test_quem_nao_e_dono_recebe_held_falso(self, auth_client):
        """Quem não tem a linha fica a saber que a perdeu, e não é erro."""
        auth_client.post(CLAIM, {"activity": "lesson", "holder": DONO}, format="json")

        resposta = auth_client.post(HEARTBEAT, {"holder": OUTRO}, format="json")

        assert resposta.status_code == 200
        assert resposta.json() == {"held": False}


@pytest.mark.django_db
class LargarPelaApiTests:
    """A libertação pela rota."""

    def test_largar_apaga_a_linha(self, auth_client, verified_user):
        """Largar devolve 200 e a conta volta a poder abrir uma actividade."""
        auth_client.post(CLAIM, {"activity": "lesson", "holder": DONO}, format="json")

        resposta = auth_client.post(RELEASE, {"holder": DONO}, format="json")

        assert resposta.status_code == 200
        assert resposta.json() == {"released": True}
        assert not ActivityLock.objects.filter(user=verified_user).exists()

    def test_largar_sem_nada_para_largar_nao_e_erro(self, auth_client):
        """
        Idempotente pela rota, como no serviço: o browser larga o ferrolho ao
        desmontar o ecrã, e esse pedido chega muitas vezes depois de a sessão
        já ter terminado por outra via.
        """
        resposta = auth_client.post(RELEASE, {"holder": DONO}, format="json")

        assert resposta.status_code == 200
        assert resposta.json() == {"released": True}
