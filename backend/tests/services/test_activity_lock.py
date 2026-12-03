"""
tests/services/test_activity_lock.py

O ferrolho de actividade de uma conta (services/system/activity_lock.py): pedir,
renovar e largar, e as três regras que o tornam útil — quem chega primeiro fica,
ninguém toma posse de uma linha viva, e uma linha sem batimento deixa de valer.

Precisa da base de dados: o ferrolho é uma linha em `ActivityLock`, uma por
conta, porque a outra metade — a do browser, em `lib/activityLock.ts` — não vê
um segundo dispositivo.

O tempo é manipulado escrevendo o `heartbeat_at` para trás com um `update` do
queryset, e não com um relógio falso: é o `heartbeat_at` gravado que a expiração
lê, e escrevê-lo é exactamente o que acontece quando um separador fecha e deixa
de bater.
"""
from datetime import timedelta

import pytest
from django.utils import timezone

from api.models import ActivityLock
from api.services.system.activity_lock import (
    activity_lock_claim,
    activity_lock_heartbeat,
    activity_lock_release,
)

# Dois separadores da mesma conta, ou um separador e um telemóvel: o que
# distingue os donos é só este identificador.
DONO = "separador-a"
OUTRO = "separador-b"


def _linha(user):
    """A linha do ferrolho da conta, relida da base de dados."""
    return ActivityLock.objects.get(user=user)


def _envelhecer(user, segundos):
    """Põe o último batimento `segundos` atrás, como um separador que parou."""
    ActivityLock.objects.filter(user=user).update(
        heartbeat_at=timezone.now() - timedelta(seconds=segundos),
    )


@pytest.mark.django_db
class PedirFerrolhoTests:
    """O pedido do ferrolho, que é quem decide se a actividade abre."""

    def test_conta_sem_linha_fica_com_o_ferrolho(self, verified_user):
        """Sem linha para a conta, o primeiro a pedir cria-a e fica com ela."""
        resultado = activity_lock_claim(user=verified_user, activity="lesson", holder=DONO)

        assert resultado == {"held": True}
        linha = _linha(verified_user)
        assert linha.activity == "lesson"
        assert linha.holder == DONO

    def test_segundo_separador_e_recusado_e_sabe_qual_a_actividade_aberta(self, verified_user):
        """
        O segundo é recusado, e a resposta diz que actividade está aberta — é o
        que o ecrã precisa para dizer ao aluno onde ele a deixou.
        """
        activity_lock_claim(user=verified_user, activity="level_exam", holder=DONO)

        resultado = activity_lock_claim(user=verified_user, activity="lesson", holder=OUTRO)

        assert resultado == {"held": False, "activity": "level_exam"}

    def test_recusa_nao_toca_na_linha_de_quem_la_esta(self, verified_user):
        """
        **A regra que protege a tentativa do primeiro.** Um pedido recusado não
        pode mexer no dono, na actividade nem no batimento: se mexesse, o
        segundo separador roubava o ferrolho ao primeiro pela porta das
        traseiras, que é o que todo este mecanismo existe para evitar.
        """
        activity_lock_claim(user=verified_user, activity="level_exam", holder=DONO)
        antes = _linha(verified_user)

        activity_lock_claim(user=verified_user, activity="lesson", holder=OUTRO)

        depois = _linha(verified_user)
        assert depois.holder == antes.holder
        assert depois.activity == antes.activity
        assert depois.heartbeat_at == antes.heartbeat_at

    def test_o_proprio_dono_renova_e_pode_mudar_de_actividade(self, verified_user):
        """
        Pedir o ferrolho que já se tem não é conflito: renova. É o que acontece
        quando o mesmo separador sai de uma lição e abre um exercício.
        """
        activity_lock_claim(user=verified_user, activity="lesson", holder=DONO)
        _envelhecer(verified_user, 5)
        antigo = _linha(verified_user).heartbeat_at

        resultado = activity_lock_claim(user=verified_user, activity="practice-bank", holder=DONO)

        assert resultado == {"held": True}
        linha = _linha(verified_user)
        assert linha.activity == "practice-bank"
        assert linha.heartbeat_at > antigo

    def test_linha_sem_batimento_e_tomada_por_outro(self, verified_user):
        """
        Passado o prazo sem batimento, a linha deixa de valer e qualquer
        separador a toma. É o que impede o ferrolho de ficar preso quando um
        separador fecha a meio de uma lição.
        """
        activity_lock_claim(user=verified_user, activity="lesson", holder=DONO)
        _envelhecer(verified_user, ActivityLock.STALE_SECONDS + 1)

        resultado = activity_lock_claim(user=verified_user, activity="free-talk", holder=OUTRO)

        assert resultado == {"held": True}
        linha = _linha(verified_user)
        assert linha.holder == OUTRO
        assert linha.activity == "free-talk"

    def test_linha_ainda_dentro_do_prazo_nao_e_tomada(self, verified_user):
        """
        O contrário do anterior, e é o que prende o valor do prazo: um segundo a
        menos do que `STALE_SECONDS` ainda é uma linha viva.
        """
        activity_lock_claim(user=verified_user, activity="lesson", holder=DONO)
        _envelhecer(verified_user, ActivityLock.STALE_SECONDS - 1)

        resultado = activity_lock_claim(user=verified_user, activity="free-talk", holder=OUTRO)

        assert resultado["held"] is False
        assert _linha(verified_user).holder == DONO

    def test_uma_conta_tem_no_maximo_uma_linha(self, verified_user):
        """Pedir várias vezes não acumula linhas: o ferrolho é um trinco, não um histórico."""
        activity_lock_claim(user=verified_user, activity="lesson", holder=DONO)
        activity_lock_claim(user=verified_user, activity="free-talk", holder=DONO)

        assert ActivityLock.objects.filter(user=verified_user).count() == 1


@pytest.mark.django_db
class BatimentoTests:
    """A renovação do ferrolho enquanto a actividade está aberta."""

    def test_o_dono_renova_o_batimento(self, verified_user):
        """O batimento do dono empurra o prazo para a frente."""
        activity_lock_claim(user=verified_user, activity="lesson", holder=DONO)
        _envelhecer(verified_user, 10)
        antigo = _linha(verified_user).heartbeat_at

        resultado = activity_lock_heartbeat(user=verified_user, holder=DONO)

        assert resultado == {"held": True}
        assert _linha(verified_user).heartbeat_at > antigo

    def test_quem_ja_nao_e_dono_sabe_que_perdeu_o_ferrolho(self, verified_user):
        """
        Um separador cuja linha foi tomada por outro recebe `held` falso. É o
        sinal de que tem de fechar a actividade deste lado, em vez de continuar
        a escrever por cima de quem lá está agora.
        """
        activity_lock_claim(user=verified_user, activity="lesson", holder=DONO)
        _envelhecer(verified_user, ActivityLock.STALE_SECONDS + 1)
        activity_lock_claim(user=verified_user, activity="free-talk", holder=OUTRO)

        assert activity_lock_heartbeat(user=verified_user, holder=DONO) == {"held": False}

    def test_batimento_de_quem_nao_e_dono_nao_renova_a_linha_alheia(self, verified_user):
        """Um batimento alheio não pode prolongar o ferrolho de outro separador."""
        activity_lock_claim(user=verified_user, activity="lesson", holder=DONO)
        _envelhecer(verified_user, 10)
        antes = _linha(verified_user).heartbeat_at

        activity_lock_heartbeat(user=verified_user, holder=OUTRO)

        assert _linha(verified_user).heartbeat_at == antes

    def test_batimento_sem_linha_nenhuma_devolve_held_falso(self, verified_user):
        """Sem linha para a conta não há nada a renovar, e isso não é erro."""
        assert activity_lock_heartbeat(user=verified_user, holder=DONO) == {"held": False}


@pytest.mark.django_db
class LargarTests:
    """A libertação do ferrolho à saída da actividade."""

    def test_o_dono_larga_e_a_linha_desaparece(self, verified_user):
        """Largar apaga a linha: a conta volta a poder abrir uma actividade."""
        activity_lock_claim(user=verified_user, activity="lesson", holder=DONO)

        activity_lock_release(user=verified_user, holder=DONO)

        assert not ActivityLock.objects.filter(user=verified_user).exists()

    def test_largar_o_que_ja_e_de_outro_nao_lho_tira(self, verified_user):
        """
        Largar um ferrolho que já não é seu não é erro **e não apaga nada**: a
        linha pode ter expirado e sido tomada por outro separador, e apagá-la
        aqui era tirar-lhe o ferrolho a meio da actividade.
        """
        activity_lock_claim(user=verified_user, activity="lesson", holder=DONO)
        _envelhecer(verified_user, ActivityLock.STALE_SECONDS + 1)
        activity_lock_claim(user=verified_user, activity="free-talk", holder=OUTRO)

        activity_lock_release(user=verified_user, holder=DONO)

        assert _linha(verified_user).holder == OUTRO

    def test_largar_sem_linha_nenhuma_nao_rebenta(self, verified_user):
        """Idempotente: largar duas vezes, ou sem nunca ter pedido, não é erro."""
        activity_lock_release(user=verified_user, holder=DONO)
        activity_lock_release(user=verified_user, holder=DONO)

        assert not ActivityLock.objects.filter(user=verified_user).exists()


@pytest.mark.django_db
class FerrolhoPorContaTests:
    """O ferrolho é por conta, e não global."""

    def test_duas_contas_abrem_actividades_ao_mesmo_tempo(self, verified_user, superuser):
        """
        Duas contas diferentes não se barram uma à outra: o que se evita é a
        **mesma** conta a escrever no mesmo progresso de dois sítios.
        """
        assert activity_lock_claim(user=verified_user, activity="lesson", holder=DONO) == {"held": True}
        assert activity_lock_claim(user=superuser, activity="lesson", holder=OUTRO) == {"held": True}

        assert ActivityLock.objects.count() == 2
