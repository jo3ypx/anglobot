"""
tests/services/test_pronunciation.py

O motor de pronúncia (services/ai/engines/pronunciation.py): a banda 0-5
derivada da confiança do Whisper, o recurso neutro quando a análise não corre,
o porteiro sim/não da parte oral do Practice, e a leitura das gravações
encriptadas para ficheiros temporários.

O Whisper nunca é chamado: é substituído por um modelo que devolve os segmentos
que cada teste indica. Os testes da leitura das gravações usam `MEDIA_ROOT`
temporário e uma chave de encriptação de teste, sem base de dados.
"""
import os

import pytest
from cryptography.fernet import Fernet
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage

from api.core.exceptions import ScoringUnavailable
from api.services.ai.engines import pronunciation


def _segmento(logprob, inicio=0.0, fim=1.0, no_speech=0.0):
    """Um segmento do Whisper com a confiança, a duração e a probabilidade de não ser fala."""
    return {
        "avg_logprob": logprob, "start": inicio, "end": fim,
        "no_speech_prob": no_speech,
    }


class ScoreFromSegmentsTests:
    """A banda 0-5 derivada dos segmentos devolvidos pelo Whisper."""

    def test_sem_segmentos_nao_ha_fala(self):
        """Uma transcrição sem segmentos é uma gravação sem fala, e vale zero."""
        resultado = pronunciation._score_from_whisper_segments([])

        assert resultado["score"] == 0
        assert "No speech detected" in resultado["justification"]

    def test_so_silencio_ou_ruido_tambem_vale_zero(self):
        """
        Segmentos que o Whisper marca como provável silêncio não são fala.

        Com todos acima do limiar não sobra nada para medir, e a justificação
        diz que o problema é não haver fala — e não a pronúncia ser má.
        """
        resultado = pronunciation._score_from_whisper_segments([
            _segmento(-0.2, no_speech=0.9), _segmento(-0.2, no_speech=0.7),
        ])

        assert resultado["score"] == 0
        assert "no clear speech" in resultado["justification"]

    @pytest.mark.parametrize("logprob,banda", [
        (-0.35, 5), (-0.36, 4),
        (-0.55, 4), (-0.56, 3),
        (-0.75, 3), (-0.76, 2),
        (-1.00, 2), (-1.01, 1),
        (-1.30, 1), (-1.31, 0),
    ])
    def test_cada_limiar_e_o_primeiro_valor_da_sua_banda(self, logprob, banda):
        """Os limiares são inclusivos: o valor exacto do limiar fica na banda de cima."""
        resultado = pronunciation._score_from_whisper_segments([_segmento(logprob)])

        assert resultado["score"] == banda

    def test_os_segmentos_longos_pesam_mais(self):
        """
        A média é ponderada pela duração.

        Nove segundos de fala confiante com um segundo mau à mistura dão uma
        banda alta; a média simples dos dois valores daria uma banda baixa.
        """
        resultado = pronunciation._score_from_whisper_segments([
            _segmento(-0.30, inicio=0.0, fim=9.0),
            _segmento(-2.00, inicio=9.0, fim=10.0),
        ])

        assert resultado["score"] == 4

    def test_um_segmento_sem_duracao_conta_na_mesma(self):
        """Um segmento de duração zero pesa um, para não desaparecer da conta."""
        resultado = pronunciation._score_from_whisper_segments([
            _segmento(-2.00, inicio=5.0, fim=5.0),
            _segmento(-0.30, inicio=5.0, fim=6.0),
        ])

        assert resultado["score"] == 1

    def test_so_a_fala_entra_na_conta(self):
        """Um segmento marcado como provável silêncio não baixa a banda dos outros."""
        resultado = pronunciation._score_from_whisper_segments([
            _segmento(-0.30), _segmento(-2.00, no_speech=0.9),
        ])

        assert resultado["score"] == 5

    def test_a_justificacao_diz_o_valor_e_o_que_a_medida_nao_e(self):
        """
        A justificação leva o `avg_logprob` e a ressalva.

        É o que impede a banda de passar por uma avaliação fonética com mais
        autoridade do que tem (ver o aviso no topo do módulo).
        """
        justificacao = pronunciation._score_from_whisper_segments(
            [_segmento(-0.40)],
        )["justification"]

        assert "avg_logprob=-0.40" in justificacao
        assert "not a full phonetic assessment" in justificacao


class RunAnalysisTests:
    """A análise completa: escolha do ficheiro, corte do áudio e recurso neutro."""

    class _ModeloFalso:
        """O Whisper substituído: regista o que recebeu e devolve segmentos fixos."""

        def __init__(self, segmentos):
            """Guarda os segmentos a devolver e prepara o registo das chamadas."""
            self.segmentos = segmentos
            self.recebido = []

        def transcribe(self, source, **kwargs):
            """Regista a origem recebida e devolve os segmentos fixos."""
            self.recebido.append(source)
            return {"segments": self.segmentos}

    @pytest.fixture
    def modelo(self, monkeypatch):
        """Põe o Whisper substituído no lugar do verdadeiro."""
        falso = self._ModeloFalso([_segmento(-0.30)])
        from api.services.ai.engines import speech_to_text

        monkeypatch.setattr(speech_to_text, "get_whisper_model", lambda: falso)
        return falso

    def _ficheiros(self, tmp_path, *tamanhos):
        """Ficheiros de áudio de mentira, com os tamanhos dados, do menor para o maior."""
        caminhos = []
        for i, tamanho in enumerate(tamanhos):
            p = tmp_path / f"audio{i}.webm"
            p.write_bytes(b"x" * tamanho)
            caminhos.append(str(p))
        return caminhos

    def test_sem_ficheiros_nao_ha_analise(self):
        """
        Sem gravação nenhuma, a banda é zero e a justificação di-lo.

        É a fronteira do módulo: o aluno não ter gravado é uma nota, e por isso
        sai 0; a análise não correr é uma avaria, e por isso levanta
        ScoringUnavailable (os dois testes de falha abaixo).
        """
        resultado = pronunciation._run_pronunciation_analysis([], "B1")

        assert resultado["score"] == 0
        assert "No audio recordings found" in resultado["justification"]

    def test_analisa_o_ficheiro_maior(self, tmp_path, modelo):
        """Entre vários ficheiros é analisado o maior, que é o que dá mais segmentos."""
        pequeno, grande = self._ficheiros(tmp_path, 10, 500)

        pronunciation._run_pronunciation_analysis([pequeno, grande], "B1")

        assert modelo.recebido == [grande]

    def test_com_tecto_analisa_so_o_inicio(self, tmp_path, monkeypatch, modelo):
        """Com um tecto de segundos, o que vai para o Whisper é o áudio já cortado."""
        [caminho] = self._ficheiros(tmp_path, 100)
        cortado = object()
        monkeypatch.setattr(pronunciation, "_bounded_audio", lambda p, s: cortado)

        pronunciation._run_pronunciation_analysis([caminho], "B1", max_seconds=30)

        assert modelo.recebido == [cortado]

    def test_sem_conseguir_cortar_analisa_o_ficheiro_inteiro(self, tmp_path, monkeypatch, modelo):
        """
        O corte é uma optimização, não um requisito.

        Sem o pacote ou sem ffmpeg, `_bounded_audio` devolve nada e o ficheiro
        inteiro vai para o Whisper, que é o comportamento de sempre.
        """
        [caminho] = self._ficheiros(tmp_path, 100)
        monkeypatch.setattr(pronunciation, "_bounded_audio", lambda p, s: None)

        pronunciation._run_pronunciation_analysis([caminho], "B1", max_seconds=30)

        assert modelo.recebido == [caminho]

    def test_sem_o_pacote_do_whisper_nao_ha_nota(self, tmp_path, monkeypatch):
        """
        Sem o pacote instalado não há nota nenhuma.

        Nem 0, que penalizaria o aluno por uma avaria, nem uma banda neutra,
        que lhe daria pontos que não ganhou. Quem apanha a excepção é o serviço
        da avaliação, que marca a tentativa como falha técnica.
        """
        [caminho] = self._ficheiros(tmp_path, 100)
        from api.services.ai.engines import speech_to_text

        def rebenta():
            raise ImportError("openai-whisper")

        monkeypatch.setattr(speech_to_text, "get_whisper_model", rebenta)

        with pytest.raises(ScoringUnavailable):
            pronunciation._run_pronunciation_analysis([caminho], "B1")

    def test_a_transcricao_falhada_tambem_nao_da_nota(self, tmp_path, monkeypatch):
        """Uma falha a transcrever é a mesma avaria, e dá o mesmo: nota nenhuma."""
        [caminho] = self._ficheiros(tmp_path, 100)

        class _Rebenta:
            def transcribe(self, *a, **k):
                raise RuntimeError("sem memória")

        from api.services.ai.engines import speech_to_text

        monkeypatch.setattr(speech_to_text, "get_whisper_model", lambda: _Rebenta())

        with pytest.raises(ScoringUnavailable):
            pronunciation._run_pronunciation_analysis([caminho], "B1")



class AudioIsClearTests:
    """O porteiro sim/não da parte oral do Practice."""

    def _analise_devolve(self, monkeypatch, score, justification):
        """Põe a análise a devolver este resultado."""
        monkeypatch.setattr(
            pronunciation, "_run_pronunciation_analysis",
            lambda *a, **k: {"score": score, "justification": justification},
        )

    def test_sem_ficheiros_nao_se_sabe(self):
        """Sem gravação nenhuma não há veredicto, e isso não é «mal pronunciado»."""
        assert pronunciation.audio_is_clear([]) is None

    def test_a_partir_da_banda_tres_a_fala_foi_percebida(self, monkeypatch):
        """A porta está na banda 3."""
        self._analise_devolve(monkeypatch, 3, "estimate")

        assert pronunciation.audio_is_clear(["/tmp/a.webm"]) is True

    def test_abaixo_da_banda_tres_nao_foi(self, monkeypatch):
        """Abaixo da porta, o veredicto é que não se percebeu."""
        self._analise_devolve(monkeypatch, 2, "estimate")

        assert pronunciation.audio_is_clear(["/tmp/a.webm"]) is False

    def test_uma_falha_tecnica_e_nao_sei_e_nao_um_sim(self, monkeypatch):
        """
        Uma avaria da análise dá «não sei», e não um veredicto.

        No Practice não há sessão nem nota, por isso a falha não marca nada:
        o porteiro apanha-a e devolve None, que quem chama trata como «não
        sei» e nunca como «mal pronunciado».
        """
        def rebenta(*a, **k):
            raise ScoringUnavailable("x")

        monkeypatch.setattr(pronunciation, "_run_pronunciation_analysis", rebenta)

        assert pronunciation.audio_is_clear(["/tmp/a.webm"]) is None


@pytest.fixture
def gravacoes(settings, tmp_path):
    """`MEDIA_ROOT` temporário e chave Fernet de teste."""
    settings.MEDIA_ROOT = str(tmp_path)
    settings.AUDIO_ENCRYPTION_KEY = Fernet.generate_key().decode()
    return settings


class EvaluatePronunciationTests:
    """A leitura das gravações encriptadas de uma sessão."""

    RAIZ = "exam_recordings"

    def _grava(self, user_id, session_id, nome, conteudo, raiz=RAIZ):
        """Escreve uma gravação encriptada na pasta da sessão."""
        from api.core.audio_encryption import encrypt_audio

        default_storage.save(
            f"{raiz}/{user_id}/{session_id}/{nome}", ContentFile(encrypt_audio(conteudo)),
        )

    @pytest.fixture
    def analise(self, monkeypatch):
        """Substitui a análise e guarda os caminhos e o conteúdo que recebeu."""
        visto = {"caminhos": [], "conteudos": []}

        def falsa(audio_paths, level, max_seconds=None):
            visto["caminhos"] = list(audio_paths)
            visto["conteudos"] = [open(p, "rb").read() for p in audio_paths]
            return {"score": 4, "justification": "estimate"}

        monkeypatch.setattr(pronunciation, "_run_pronunciation_analysis", falsa)
        return visto

    def test_as_gravacoes_chegam_decifradas_a_analise(self, gravacoes, analise):
        """O que a análise recebe é o áudio em claro, decifrado dos ficheiros guardados."""
        self._grava(7, 42, "q1.webm", b"primeiro audio")
        self._grava(7, 42, "q2.webm", b"segundo audio")

        pronunciation.evaluate_pronunciation(user_id=7, session_id=42, level="B1")

        assert sorted(analise["conteudos"]) == [b"primeiro audio", b"segundo audio"]

    def test_os_temporarios_sao_apagados_no_fim(self, gravacoes, analise):
        """
        O áudio em claro só existe enquanto a análise corre.

        Os ficheiros temporários são apagados a seguir, com ou sem sucesso, e
        nada em claro fica na pasta de armazenamento.
        """
        self._grava(7, 42, "q1.webm", b"primeiro audio")

        pronunciation.evaluate_pronunciation(user_id=7, session_id=42, level="B1")

        assert analise["caminhos"], "a análise não chegou a receber ficheiros"
        assert not any(os.path.exists(p) for p in analise["caminhos"])
        guardado = default_storage.open("exam_recordings/7/42/q1.webm", "rb").read()
        assert b"primeiro audio" not in guardado

    def test_os_temporarios_sao_apagados_mesmo_com_a_analise_a_falhar(self, gravacoes, monkeypatch):
        """Uma falha da análise não deixa áudio em claro para trás."""
        self._grava(7, 42, "q1.webm", b"primeiro audio")
        vistos = []

        def rebenta(audio_paths, level, max_seconds=None):
            vistos.extend(audio_paths)
            raise RuntimeError("falhou a meio")

        monkeypatch.setattr(pronunciation, "_run_pronunciation_analysis", rebenta)

        with pytest.raises(RuntimeError):
            pronunciation.evaluate_pronunciation(user_id=7, session_id=42, level="B1")

        assert vistos and not any(os.path.exists(p) for p in vistos)

    def test_uma_gravacao_que_nao_decifra_e_saltada(self, gravacoes, analise):
        """Um ficheiro corrompido ou com outra chave sai da análise; os restantes ficam."""
        self._grava(7, 42, "boa.webm", b"audio bom")
        default_storage.save("exam_recordings/7/42/ma.webm", ContentFile(b"isto nao e um token"))

        pronunciation.evaluate_pronunciation(user_id=7, session_id=42, level="B1")

        assert analise["conteudos"] == [b"audio bom"]

    def test_a_extensao_do_ficheiro_e_mantida(self, gravacoes, analise):
        """O temporário fica com a extensão do original, que é o que o Whisper lê."""
        self._grava(7, 42, "q1.mp3", b"audio bom")

        pronunciation.evaluate_pronunciation(user_id=7, session_id=42, level="B1")

        assert analise["caminhos"][0].endswith(".mp3")

    def test_as_duas_raizes_nao_se_misturam(self, gravacoes, analise):
        """
        O Progress Check lê da sua raiz e não da do exame.

        As duas tabelas de sessão têm chaves primárias independentes: com uma
        raiz só, o id 42 de um Progress Check ia buscar o áudio do exame 42.
        """
        self._grava(7, 42, "exame.webm", b"audio do exame")
        self._grava(7, 42, "pc.webm", b"audio do progress check",
                    raiz="progress_check_recordings")

        pronunciation.evaluate_pronunciation(
            user_id=7, session_id=42, level="B1",
            recordings_root="progress_check_recordings",
        )

        assert analise["conteudos"] == [b"audio do progress check"]

    def test_uma_sessao_sem_pasta_nao_rebenta(self, gravacoes):
        """Sem pasta de gravações, a resposta é a de não haver áudio nenhum."""
        resultado = pronunciation.evaluate_pronunciation(user_id=7, session_id=999, level="B1")

        assert resultado["score"] == 0
        assert "No audio recordings found" in resultado["justification"]
