"""
tests/services/test_free_talk_moderation.py

A moderação do free talk (services/moderation/strikes.py): os avisos por conta,
o bloqueio de uma hora à terceira ofensa, o tratamento da pergunta sobre o
significado de um palavrão e a janela de 24 horas em que os avisos contam.

Precisa da base de dados (Postgres, via pytest-django): o estado vive em
FreeTalkModeration, uma linha por conta, para um refresh ou uma conversa nova
não o contornarem.

As regras que não tocam na base de dados — o que é considerado ofensivo e os
avisos dentro de uma lição — estão em test_moderation.py.

No fim ficam os testes do comando de gestão unblock_chat, que levanta o
bloqueio e limpa os avisos escritos aqui.
"""
import io
from datetime import timedelta

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError
from django.utils import timezone

from api.models import FreeTalkModeration
from api.services.moderation.strikes import (
    BLOCK_MINUTES,
    WARNINGS_BEFORE_BLOCK,
    WINDOW_HOURS,
    chat_blocked_until,
    moderate_chat,
)

# Uma mensagem que o filtro considera ofensiva e outra que não considera.
OFFENSIVE = "merda"
CLEAN = "I went to the beach with my sister."
# Uma pergunta sobre o significado de um palavrão.
MEANING_QUESTION = "what does fuck mean?"


def _row(user):
    """A linha de moderação da conta, relida da base de dados."""
    return FreeTalkModeration.objects.get(user=user)


@pytest.mark.django_db
class ModerateFreeTalkTests:
    """A moderação de uma mensagem do free talk."""

    def test_mensagem_sem_ofensa_nao_tem_resultado_nem_cria_estado(self, verified_user):
        """
        Uma mensagem limpa devolve None — segue para o modelo — e não chega a
        criar a linha de moderação da conta.
        """
        assert moderate_chat(user=verified_user, text=CLEAN) is None
        assert not FreeTalkModeration.objects.filter(user=verified_user).exists()

    def test_primeira_ofensa_e_o_primeiro_aviso(self, verified_user):
        """A primeira ofensa devolve um aviso de 1 em 2 e grava o momento."""
        outcome = moderate_chat(user=verified_user, text=OFFENSIVE)
        assert outcome.kind == "warning"
        assert (outcome.count, outcome.limit) == (1, WARNINGS_BEFORE_BLOCK)
        assert outcome.blocked_until is None
        assert len(_row(verified_user).warnings) == 1

    def test_segunda_ofensa_e_o_segundo_aviso_sem_bloquear(self, verified_user):
        """A segunda ofensa devolve o aviso 2 de 2 e ainda não bloqueia."""
        moderate_chat(user=verified_user, text=OFFENSIVE)
        outcome = moderate_chat(user=verified_user, text=OFFENSIVE)
        assert outcome.kind == "warning"
        assert outcome.count == WARNINGS_BEFORE_BLOCK
        assert _row(verified_user).blocked_until is None

    def test_terceira_ofensa_bloqueia_uma_hora_e_limpa_os_avisos(self, verified_user):
        """
        A terceira ofensa bloqueia o free talk durante BLOCK_MINUTES, devolve a
        contagem que passa o limite e põe os avisos e a pergunta de significado
        a zero.
        """
        before = timezone.now()
        for _ in range(WARNINGS_BEFORE_BLOCK):
            moderate_chat(user=verified_user, text=OFFENSIVE)
        outcome = moderate_chat(user=verified_user, text=OFFENSIVE)

        assert outcome.kind == "blocked"
        assert outcome.count == WARNINGS_BEFORE_BLOCK + 1
        assert outcome.blocked_until >= before + timedelta(minutes=BLOCK_MINUTES)

        row = _row(verified_user)
        assert row.blocked_until == outcome.blocked_until
        assert row.warnings == []
        assert row.meaning_asked_at is None

    def test_o_resultado_em_dicionario_leva_o_fim_do_bloqueio(self, verified_user):
        """
        Um aviso sai como tipo, contagem e limite; um bloqueio leva também a
        data do fim do bloqueio em ISO 8601.
        """
        warning = moderate_chat(user=verified_user, text=OFFENSIVE).as_dict()
        assert warning == {"kind": "warning", "count": 1, "limit": WARNINGS_BEFORE_BLOCK}

        moderate_chat(user=verified_user, text=OFFENSIVE)
        blocked = moderate_chat(user=verified_user, text=OFFENSIVE).as_dict()
        assert blocked["kind"] == "blocked"
        assert blocked["blocked_until"] == _row(verified_user).blocked_until.isoformat()

    def test_avisos_de_contas_diferentes_nao_se_misturam(self, verified_user, superuser):
        """O estado é por conta: as ofensas de um aluno não contam para outro."""
        moderate_chat(user=verified_user, text=OFFENSIVE)
        moderate_chat(user=verified_user, text=OFFENSIVE)
        outcome = moderate_chat(user=superuser, text=OFFENSIVE)
        assert outcome.kind == "warning" and outcome.count == 1


@pytest.mark.django_db
class MeaningQuestionTests:
    """A pergunta sobre o significado de um palavrão."""

    def test_a_primeira_pergunta_nao_conta_como_aviso(self, verified_user):
        """
        A primeira pergunta sobre o significado de um palavrão devolve o tipo
        próprio, não soma aviso nenhum e grava o momento em que foi feita.
        """
        outcome = moderate_chat(user=verified_user, text=MEANING_QUESTION)
        assert outcome.kind == "meaning"
        assert outcome.count == 0
        row = _row(verified_user)
        assert row.warnings == []
        assert row.meaning_asked_at is not None

    def test_a_segunda_pergunta_nas_mesmas_24_horas_conta_como_aviso(self, verified_user):
        """Insistir na pergunta dentro da janela de 24 horas soma um aviso."""
        moderate_chat(user=verified_user, text=MEANING_QUESTION)
        outcome = moderate_chat(user=verified_user, text=MEANING_QUESTION)
        assert outcome.kind == "warning"
        assert outcome.count == 1

    def test_passadas_24_horas_a_pergunta_volta_a_nao_contar(self, verified_user):
        """Fora da janela de 24 horas, a pergunta volta a ser respondida sem aviso."""
        moderate_chat(user=verified_user, text=MEANING_QUESTION)
        row = _row(verified_user)
        row.meaning_asked_at = timezone.now() - timedelta(hours=WINDOW_HOURS, minutes=1)
        row.save(update_fields=["meaning_asked_at"])

        outcome = moderate_chat(user=verified_user, text=MEANING_QUESTION)
        assert outcome.kind == "meaning"
        assert _row(verified_user).warnings == []

    def test_com_o_limite_de_avisos_atingido_a_pergunta_bloqueia(self, verified_user):
        """
        Já com os dois avisos e a pergunta de significado usada, uma pergunta
        nova cai na regra geral e bloqueia o free talk.
        """
        moderate_chat(user=verified_user, text=MEANING_QUESTION)
        moderate_chat(user=verified_user, text=OFFENSIVE)
        moderate_chat(user=verified_user, text=OFFENSIVE)
        outcome = moderate_chat(user=verified_user, text=MEANING_QUESTION)
        assert outcome.kind == "blocked"


@pytest.mark.django_db
class WarningWindowTests:
    """A janela de 24 horas em que um aviso conta."""

    def test_avisos_com_mais_de_24_horas_deixam_de_contar(self, verified_user):
        """
        Dois avisos antigos não somam para o bloqueio: a ofensa seguinte volta
        a ser o primeiro aviso, e os antigos saem da linha.
        """
        moderate_chat(user=verified_user, text=OFFENSIVE)
        row = _row(verified_user)
        old = (timezone.now() - timedelta(hours=WINDOW_HOURS, minutes=1)).isoformat()
        row.warnings = [old, old]
        row.save(update_fields=["warnings"])

        outcome = moderate_chat(user=verified_user, text=OFFENSIVE)
        assert outcome.kind == "warning"
        assert outcome.count == 1
        assert len(_row(verified_user).warnings) == 1
        assert old not in _row(verified_user).warnings

    def test_momentos_ilegiveis_sao_descartados(self, verified_user):
        """
        A coluna dos avisos é JSON e pode trazer valores que não são datas:
        esses são descartados em vez de rebentarem a moderação.
        """
        moderate_chat(user=verified_user, text=OFFENSIVE)
        row = _row(verified_user)
        row.warnings = ["lixo", None, 42]
        row.save(update_fields=["warnings"])

        outcome = moderate_chat(user=verified_user, text=OFFENSIVE)
        assert outcome.kind == "warning"
        assert outcome.count == 1


@pytest.mark.django_db
class FreeTalkBlockedUntilTests:
    """A consulta do bloqueio em vigor de uma conta."""

    def test_sem_estado_nao_ha_bloqueio(self, verified_user):
        """Uma conta que nunca foi moderada não está bloqueada."""
        assert chat_blocked_until(user=verified_user) is None

    def test_sem_bloqueio_gravado_nao_ha_bloqueio(self, verified_user):
        """Uma conta com avisos mas sem bloqueio gravado não está bloqueada."""
        moderate_chat(user=verified_user, text=OFFENSIVE)
        assert chat_blocked_until(user=verified_user) is None

    def test_bloqueio_em_vigor_devolve_a_data_do_fim(self, verified_user):
        """Com o bloqueio a decorrer, devolve a data em que ele acaba."""
        for _ in range(WARNINGS_BEFORE_BLOCK + 1):
            moderate_chat(user=verified_user, text=OFFENSIVE)
        assert chat_blocked_until(user=verified_user) == _row(verified_user).blocked_until

    def test_bloqueio_expirado_ja_nao_conta(self, verified_user):
        """Passada a hora do bloqueio, a conta deixa de estar bloqueada."""
        for _ in range(WARNINGS_BEFORE_BLOCK + 1):
            moderate_chat(user=verified_user, text=OFFENSIVE)
        row = _row(verified_user)
        row.blocked_until = timezone.now() - timedelta(minutes=1)
        row.save(update_fields=["blocked_until"])
        assert chat_blocked_until(user=verified_user) is None


def _bloquear(user):
    """Leva a conta ao bloqueio pelo caminho normal: ofensas até à terceira."""
    for _ in range(WARNINGS_BEFORE_BLOCK + 1):
        moderate_chat(user=user, text=OFFENSIVE)
    return _row(user)


def _correr(*args):
    """Corre o unblock_chat sem o prompt e devolve o que ele escreveu."""
    saida = io.StringIO()
    call_command("unblock_chat", *args, "--confirm", stdout=saida)
    return saida.getvalue()


@pytest.mark.django_db
class UnblockChatCommandTests:
    """O comando de gestão que levanta o bloqueio de conversas de uma conta."""

    def test_levanta_o_bloqueio_em_vigor(self, verified_user):
        """Depois do comando, a conta deixa de estar bloqueada."""
        assert _bloquear(verified_user).blocked_until is not None

        _correr("--user", verified_user.username)

        assert _row(verified_user).blocked_until is None
        assert chat_blocked_until(user=verified_user) is None

    def test_limpa_tambem_os_avisos_e_a_pergunta_de_significado(self, verified_user):
        """Por omissão repõe a conta a zero, e não só o bloqueio."""
        moderate_chat(user=verified_user, text=OFFENSIVE)
        moderate_chat(user=verified_user, text=MEANING_QUESTION)
        row = _row(verified_user)
        assert row.warnings and row.meaning_asked_at is not None

        _correr("--user", verified_user.username)

        row = _row(verified_user)
        assert row.warnings == []
        assert row.meaning_asked_at is None

    def test_keep_warnings_levanta_so_o_bloqueio(self, verified_user):
        """Com --keep-warnings, os avisos ainda válidos ficam na conta."""
        moderate_chat(user=verified_user, text=OFFENSIVE)
        row = _row(verified_user)
        row.blocked_until = timezone.now() + timedelta(minutes=BLOCK_MINUTES)
        row.save(update_fields=["blocked_until"])

        _correr("--user", verified_user.username, "--keep-warnings")

        row = _row(verified_user)
        assert row.blocked_until is None
        assert len(row.warnings) == 1

    def test_a_ofensa_seguinte_volta_a_avisar_do_principio(self, verified_user):
        """Limpos os avisos, a conta recomeça no aviso 1 de 2 em vez de bloquear."""
        _bloquear(verified_user)
        moderate_chat(user=verified_user, text=OFFENSIVE)
        _correr("--user", verified_user.username)

        outcome = moderate_chat(user=verified_user, text=OFFENSIVE)

        assert outcome.kind == "warning"
        assert outcome.count == 1

    def test_dry_run_nao_altera_nada(self, verified_user):
        """Com --dry-run mostra o estado e deixa o bloqueio como estava."""
        antes = _bloquear(verified_user).blocked_until
        saida = io.StringIO()

        call_command("unblock_chat", "--user", verified_user.username, "--dry-run", stdout=saida)

        assert _row(verified_user).blocked_until == antes
        assert "dry-run" in saida.getvalue()

    def test_conta_sem_estado_de_moderacao_nao_da_erro(self, verified_user):
        """Uma conta que nunca foi moderada não tem linha, e o comando diz isso."""
        saida = _correr("--user", verified_user.username)

        assert "Nada a fazer" in saida
        assert not FreeTalkModeration.objects.filter(user=verified_user).exists()

    def test_username_que_nao_existe_da_erro(self, verified_user):
        """Um username desconhecido é CommandError, com o nome na mensagem."""
        with pytest.raises(CommandError, match="nao_existe"):
            _correr("--user", "nao_existe")

    def test_all_users_desbloqueia_todas_as_contas(self, verified_user, django_user_model):
        """Com --all-users levanta o bloqueio de todas as contas não-superuser."""
        outro = django_user_model.objects.create_user(
            username="outro_aluno", email="outro@exemplo.pt", password="x",
        )
        _bloquear(verified_user)
        FreeTalkModeration.objects.create(
            user=outro, blocked_until=timezone.now() + timedelta(minutes=BLOCK_MINUTES),
        )

        _correr("--all-users")

        assert _row(verified_user).blocked_until is None
        assert _row(outro).blocked_until is None
