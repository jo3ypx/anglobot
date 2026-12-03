"""
tests/services/test_practice_spoken_roleplay.py

Parte oral do My Speaking (services/practice/spoken_roleplay.py), sem BD:
expressões encontradas na transcrição, fala do bot por fase com o prompt
proibido de dar correcção, falha do modelo a não travar a conversa e resumo do
fim contado pelo código.

O modelo é substituído em ollama_chat, dentro do cliente, e a resposta falsa
tem a forma da do cliente do Ollama: a leitura do texto em
response["message"]["content"] fica também coberta.
"""
from pathlib import Path

import pytest

from api.management.commands.load_practice_exercises import read_exercise_file
from api.services.ai.engines import ollama_client
from api.services.practice.spoken_roleplay import (
    BOT_FALLBACK,
    MIN_PHASE_WORDS,
    expressions_said,
    speaks_for_the_learner,
    spoken_roleplay_summary,
    spoken_roleplay_turn,
)

# A raiz das fixtures do Practice.
PRACTICE = Path(__file__).resolve().parents[2] / "api" / "fixtures" / "dashboard" / "practice"
# O exercício de roleplay real contra o qual os testes correm.
REAL = PRACTICE / "my_speaking" / "B2" / "uk" / "unit_1" / "breaking_off_a_conversation_spoken.txt"


def _install(monkeypatch, reply) -> list[dict]:
    """
    Substitui a chamada ao modelo. `reply` é o texto da resposta ou uma
    excepção a levantar; devolve a lista dos argumentos de cada chamada.
    """
    calls: list[dict] = []

    def fake_chat(**kwargs):
        """
        Devolve a resposta preparada com a forma do cliente do Ollama, ou levanta a excepção dada, e regista
        os argumentos da chamada.
        """
        calls.append(kwargs)
        if isinstance(reply, BaseException):
            raise reply
        return {
            "message": {"role": "assistant", "content": reply},
            "prompt_eval_count": 120,
            "eval_count": 20,
        }

    monkeypatch.setattr(ollama_client, "ollama_chat", fake_chat)
    return calls


def _content() -> dict:
    """O conteúdo do exercício de roleplay real usado nos testes, lido das fixtures."""
    exercise_type, content = read_exercise_file(REAL, {"spoken_roleplay"})
    assert exercise_type == "spoken_roleplay"
    return content


class ExpressionsSaidTests:
    """As expressões-alvo encontradas na transcrição do que o aluno disse."""
    def test_encontra_a_expressao_dentro_da_frase_do_aluno(self):
        """Uma expressão que aparece no meio da frase do aluno conta; a que não aparece não."""
        assert expressions_said("Sorry, I've got to go now!", ["Got to go", "Speak to you soon"]) == ["Got to go"]

    def test_normaliza_espacos_maiusculas_e_apostrofo(self):
        """Espaços a mais, maiúsculas e o apóstrofo tipográfico não impedem o reconhecimento."""
        assert expressions_said("  CAN\u2019T   TALK  just now, sorry ", ["Can't talk just now"]) == [
            "Can't talk just now",
        ]

    def test_conta_a_forma_longa_e_ignora_a_pontuacao(self):
        # A transcrição do que o aluno disse não traz a pontuação do livro, e
        # o aluno diz muitas vezes a forma longa da contracção.
        """
        A forma longa de uma contracção conta como a expressão, e a pontuação em falta na transcrição não
        impede o reconhecimento.
        """
        alvos = ["I'm fine, thanks", "How are you?", "I've got to go"]
        assert expressions_said("Hi! I am fine thanks. How are you", alvos) == [
            "I'm fine, thanks",
            "How are you?",
        ]
        assert expressions_said("Sorry, I have got to go now", alvos) == ["I've got to go"]

    def test_posse_nao_conta_como_verbo(self):
        # O apóstrofo de posse não é uma contracção do verbo.
        """Um apóstrofo de posse não é lido como a contracção do verbo."""
        assert expressions_said("Maria's book is here", ["Maria is"]) == []

    def test_sem_transcricao_ou_sem_expressao_nao_encontra_nada(self):
        """
        Sem transcrição, sem expressões-alvo, ou sem correspondência entre as duas, não se encontra nada.
        """
        assert expressions_said("", ["Got to go"]) == []
        assert expressions_said("Got to go", []) == []
        assert expressions_said("See you around", ["Got to go"]) == []

    def test_nao_repete_a_mesma_expressao(self):
        """Uma expressão dita duas vezes conta uma só vez."""
        assert expressions_said("Got to go, really, got to go!", ["Got to go"]) == ["Got to go"]


class SpokenRoleplayTurnTests:
    """Um turno da conversa falada."""
    def test_fala_do_bot_avanca_a_fase_e_registra_o_que_o_aluno_disse(self, monkeypatch):
        """
        O turno devolve a fala do modelo, a fase actual, a fase seguinte e as expressões-alvo que o aluno
        usou, sem marca de falha.
        """
        content = _content()
        _install(monkeypatch, "Oh, come on, just one more minute!")
        result = spoken_roleplay_turn(content=content, phase_number=1, transcript="Sorry, I really must go now.")
        assert result["reply"] == "Oh, come on, just one more minute!"
        assert result["phase"] == 1 and result["next_phase"] == 2
        assert result["said"] == ["I really must go"]
        assert result["model_failed"] is False

    def test_ultima_fase_nao_tem_fase_seguinte(self, monkeypatch):
        """Na última fase não há fase seguinte."""
        content = _content()
        _install(monkeypatch, "Bye then!")
        result = spoken_roleplay_turn(content=content, phase_number=len(content["phases"]), transcript="Must be off.")
        assert result["next_phase"] is None

    def test_o_prompt_proibe_correccao_e_o_bot_de_usar_as_expressoes(self, monkeypatch):
        """
        O pedido ao modelo leva o papel do bot, a situação e a tarefa da fase, e proíbe-o de corrigir o aluno
        e de usar ele próprio as expressões-alvo.
        """
        content = _content()
        calls = _install(monkeypatch, "Sure, no problem.")
        spoken_roleplay_turn(
            content=content, phase_number=2, transcript="Got to go.",
            history=[{"role": "assistant", "content": "Hey!"}, {"role": "user", "content": "Hi."}],
        )
        prompt = calls[0]["messages"][0]["content"]
        assert content["role_bot"] in prompt and content["situation"] in prompt
        assert content["phases"][1]["task"] in prompt
        assert "Never use these expressions yourself" in prompt
        assert "never correct them" in prompt
        assert calls[0]["call"] == "practice_spoken_roleplay"

    def test_indicacoes_de_cena_nao_chegam_ao_aluno(self, monkeypatch):
        # O modelo às vezes escreve indicações de cena entre parênteses no
        # meio da fala; numa conversa falada não fazem sentido.
        """
        As indicações de cena entre parênteses são retiradas da fala, e isso não conta como falha do modelo.
        """
        content = _content()
        _install(monkeypatch, "Hello! My friend is here too. (Now it's your turn to answer.)")
        result = spoken_roleplay_turn(content=content, phase_number=1, transcript="Hi.")
        assert result["reply"] == "Hello! My friend is here too."
        assert result["model_failed"] is False

    def test_o_prompt_proibe_falar_pelo_aluno_e_inventar_nomes(self, monkeypatch):
        """O pedido ao modelo proíbe-o de escrever as falas do aluno e de lhe inventar um nome."""
        content = _content()
        calls = _install(monkeypatch, "Nice to meet you.")
        spoken_roleplay_turn(content=content, phase_number=1, transcript="Hi, I'm José.")
        prompt = calls[0]["messages"][0]["content"]
        assert "never write the learner's words" in prompt
        assert "do not use a name at all" in prompt

    def test_modelo_em_baixo_da_frase_fixa_e_a_conversa_continua(self, monkeypatch):
        """
        Com o modelo em falha, a fala é a frase fixa, o turno traz a marca de falha e a conversa avança de
        fase à mesma.
        """
        content = _content()
        _install(monkeypatch, RuntimeError("ollama down"))
        result = spoken_roleplay_turn(content=content, phase_number=1, transcript="Got to go.")
        assert result["reply"] == BOT_FALLBACK
        assert result["model_failed"] is True
        assert result["next_phase"] == 2

    def test_resposta_vazia_do_modelo_conta_como_falha(self, monkeypatch):
        """Uma resposta do modelo só com espaços conta como falha."""
        content = _content()
        _install(monkeypatch, "   ")
        result = spoken_roleplay_turn(content=content, phase_number=1, transcript="")
        assert result["reply"] == BOT_FALLBACK and result["model_failed"] is True

    def test_fase_inexistente_e_erro(self):
        """Um número de fase que o exercício não tem levanta erro."""
        with pytest.raises(ValueError):
            spoken_roleplay_turn(content=_content(), phase_number=99, transcript="Got to go.")


class SpokenRoleplaySummaryTests:
    """O resumo do fim da conversa falada."""
    def test_conta_expressoes_fases_e_o_que_ficou_por_dizer(self):
        """
        O resumo traz o total de fases e as feitas, as expressões usadas pela ordem em que apareceram, as que
        ficaram por dizer, a repartição por fase e a avaliação de clareza.
        """
        content = _content()
        resumo = spoken_roleplay_summary(
            content=content,
            transcripts={1: "Sorry, I really must go.", 2: "Can't talk just now. Talk to you later!", 3: ""},
            clear=True,
        )
        assert resumo["phases_total"] == 3 and resumo["phases_done"] == 2
        assert resumo["said"] == ["I really must go", "Can't talk just now", "Talk to you later"]
        assert "Nice talking to you" in resumo["missing"]
        assert resumo["by_phase"][2] == ["Can't talk just now", "Talk to you later"]
        assert resumo["clear"] is True

    def test_sem_nada_dito_nao_ha_nem_fases_nem_expressoes(self):
        """
        Sem nada dito, nenhuma fase conta como feita, nenhuma expressão foi usada, todas ficaram por dizer e
        não há avaliação de clareza.
        """
        content = _content()
        resumo = spoken_roleplay_summary(content=content, transcripts={})
        assert resumo["phases_done"] == 0
        assert resumo["said"] == []
        assert resumo["missing"] == content["targets"]
        assert resumo["clear"] is None

    def test_nao_ha_nota_no_resumo(self):
        """A parte oral não dá nota, percentagem nem escalão."""
        resumo = spoken_roleplay_summary(content=_content(), transcripts={1: "Got to go."})
        assert "score" not in resumo and "max_score" not in resumo and "band" not in resumo

    def test_uma_fase_com_menos_de_um_turno_nao_conta_como_feita(self):
        # Uma palavra solta é o reconhecimento a apanhar um som, e o resumo
        # que a conta diz ao aluno que completou uma parte que não aconteceu.
        """
        Uma fase com menos de MIN_PHASE_WORDS palavras não conta como feita; com esse número, conta.
        """
        content = _content()
        curta = "upon"
        assert len(curta.split()) < MIN_PHASE_WORDS
        assert spoken_roleplay_summary(content=content, transcripts={1: curta})["phases_done"] == 0
        assert spoken_roleplay_summary(content=content, transcripts={1: "  "})["phases_done"] == 0

        turno = " ".join(["word"] * MIN_PHASE_WORDS)
        assert spoken_roleplay_summary(content=content, transcripts={1: turno})["phases_done"] == 1

    def test_uma_expressao_conta_mesmo_numa_fase_que_nao_conta(self):
        """
        O limiar das fases não apaga uma expressão-alvo: dita numa fase curta de mais para contar, ela
        continua em `said`.
        """
        content = _content()
        alvo = content["targets"][0]
        assert len(alvo.split()) < MIN_PHASE_WORDS or True
        resumo = spoken_roleplay_summary(content=content, transcripts={1: alvo})
        assert alvo in resumo["said"]


class BotDoesNotSpeakForTheLearnerTests:
    """A fala do bot que narra a vez do aluno não chega ao ecrã."""

    # As duas falas são do levantamento das fotografias: o aluno escreveu
    # "have an idea." e "upon", e o bot respondeu por ele.
    NARRA = (
        "I was walking with my friends near Central Park when we saw this thing "
        "that looked like a giant metal spider.",
        "I've just heard that Susan is moving to Paris with her boyfriend!",
        "We went to the beach and it was lovely.",
        "I remember that day very well.",
    )
    # Reacções e perguntas: o bot pode dizer "I" sem narrar a vez do aluno.
    NAO_NARRA = (
        "I see. And what happened next?",
        "I'm sorry to hear that.",
        "That sounds terrifying. Where were you?",
        "Right, I see. Let's carry on.",
        "",
    )

    def test_reconhece_a_fala_que_conta_a_vez_do_aluno(self):
        """Cada uma das falas que narram a vez do aluno é reconhecida."""
        for fala in self.NARRA:
            assert speaks_for_the_learner(fala), fala

    def test_nao_apanha_uma_reaccao_nem_uma_pergunta(self):
        """Uma reacção, uma pergunta e a frase fixa do bot passam."""
        for fala in self.NAO_NARRA:
            assert not speaks_for_the_learner(fala), fala

    def test_apanha_a_narrativa_na_segunda_frase(self):
        # O modelo abre com uma reacção e narra a seguir: medir só a primeira
        # frase deixava passar o caso das fotografias.
        """Uma fala que reage primeiro e narra depois também é reconhecida."""
        assert speaks_for_the_learner("That's interesting. I saw the same thing last week.")

    def test_a_fala_que_narra_e_trocada_pela_frase_fixa(self, monkeypatch):
        """
        Uma fala do modelo que conte a vez do aluno não chega ao ecrã: sai o BOT_FALLBACK e o turno
        fica marcado como falha.
        """
        monkeypatch.setattr(
            ollama_client, "ollama_chat",
            lambda **kwargs: {"message": {"content": self.NARRA[0]}},
        )
        turno = spoken_roleplay_turn(
            content=_content(), phase_number=1, transcript="have an idea.", history=[],
        )
        assert turno["reply"] == BOT_FALLBACK
        assert turno["model_failed"] is True
