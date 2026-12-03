"""
api/services/ai/engines/pronunciation.py

Análise de PRONÚNCIA a partir de ÁUDIO REAL — o único dos 6 critérios do
Speaking que não dá para avaliar só a partir da transcrição (os outros 5
estão em services/ai/engines/speaking_scoring.py).

ABORDAGEM (proxy de confiança do reconhecimento de fala, não fonética
verdadeira):

Reutiliza o Whisper já instalado (services/ai/engines/speech_to_text.py), sem
dependências, GPU nem modelos adicionais.
O Whisper não avalia pronúncia directamente (não é essa a sua função),
mas devolve, por segmento transcrito, duas métricas que servem de PROXY
razoável de inteligibilidade:
  - avg_logprob: confiança média do modelo nos tokens desse segmento —
    fala clara e bem pronunciada tende a dar confiança mais alta;
    articulação pouco clara, sotaque muito marcado, ou erros de
    pronúncia que dificultam o reconhecimento tendem a baixá-la.
  - no_speech_prob: probabilidade de o segmento ser silêncio/ruído, não
    fala real — usado para detectar gravações vazias/inaudíveis.

Isto é uma HEURÍSTICA, não uma avaliação fonética verdadeira (não
distingue "sotaque estrangeiro claro" de "erro de pronúncia" — os dois
podem baixar a confiança do ASR de forma parecida). Os limiares abaixo
(ver _score_from_whisper_segments) são um ponto de partida razoável,
não valores validados com dados reais rotulados — precisam de
calibração com gravações reais + notas de um avaliador humano antes de
se confiar cegamente neles em produção. Isto está reflectido na
"justification" devolvida, para nunca passar por uma avaliação fonética
com mais autoridade do que tem.

Falha ao carregar o modelo Whisper ou ao transcrever não dá nota: levanta
ScoringUnavailable, e a sessão da avaliação fica marcada como falha técnica
(core/exceptions.py, services/exam/exam.py). Uma nota neutra por avaria seria
uma nota que o aluno não ganhou, e nenhum sistema de avaliação a atribui.
"""
from __future__ import annotations

import logging
import os
from typing import Any

from ....core.exceptions import ScoringUnavailable

logger = logging.getLogger("anglobot.pronunciation")


# ─── LIMIARES DE CONFIANÇA → BANDA 0-5 ──────────────────────────────────────────
# Limiares de avg_logprob por banda. São os valores típicos que a comunidade do
# Whisper usa para distinguir fala clara de fala pouco confiante, e não estão
# calibrados contra gravações reais com notas de um avaliador humano. Ver o
# aviso no topo do módulo.
_LOGPROB_BANDS: list[tuple[float, int]] = [
    (-0.35, 5),
    (-0.55, 4),
    (-0.75, 3),
    (-1.00, 2),
    (-1.30, 1),
]

# Acima deste limiar, o segmento é tratado como "provavelmente não é
# fala" (silêncio, ruído de fundo, microfone mudo) — usado para detectar
# gravações vazias/inaudíveis em vez de as pontuar como pronúncia fraca.
_NO_SPEECH_THRESHOLD = 0.6


def _score_from_whisper_segments(segments: list[dict]) -> dict[str, Any]:
    """
    Deriva {"score": int 0-5, "justification": str} a partir dos
    segmentos devolvidos por whisper.transcribe() (com
    word_timestamps=False, cada segmento já vem com avg_logprob e
    no_speech_prob por omissão).
    """
    if not segments:
        return {
            "score": 0,
            "justification": "No speech detected in the recording.",
        }

    # Ignora segmentos que o próprio Whisper marca como provável
    # silêncio/ruído — só entram no cálculo os que são mesmo fala.
    speech_segments = [
        s for s in segments
        if s.get("no_speech_prob", 0.0) < _NO_SPEECH_THRESHOLD
    ]

    if not speech_segments:
        return {
            "score": 0,
            "justification": (
                "Recording appears to contain no clear speech "
                "(silence or background noise only)."
            ),
        }

    # Média ponderada pela duração de cada segmento — segmentos mais
    # longos pesam mais no resultado do que um único segmento curto e
    # anómalo (ex: uma interjeição mal apanhada no início da gravação).
    total_duration = 0.0
    weighted_logprob = 0.0
    for s in speech_segments:
        duration = max(0.0, float(s.get("end", 0.0)) - float(s.get("start", 0.0)))
        duration = duration or 1.0  # nunca deixar um segmento pesar zero
        weighted_logprob += float(s.get("avg_logprob", -1.0)) * duration
        total_duration += duration

    mean_logprob = weighted_logprob / total_duration if total_duration else -1.0

    score = 0
    for threshold, band in _LOGPROB_BANDS:
        if mean_logprob >= threshold:
            score = band
            break

    return {
        "score": score,
        "justification": (
            f"Automatic estimate from speech-recognition confidence "
            f"(avg_logprob={mean_logprob:.2f}) — a proxy for "
            f"intelligibility, not a full phonetic assessment. "
            f"Needs periodic calibration against human-rated samples."
        ),
    }


# Segundos de áudio que chegam para um veredicto de inteligibilidade. A média
# do avg_logprob é ponderada pela duração e estabiliza em poucos segmentos de
# fala: ouvir três minutos de leitura em vez de trinta segundos não muda o
# veredicto, só multiplica o tempo de espera. O exame não usa este tecto (passa
# max_seconds=None) — lá a gravação já é curta e é uma nota que está em causa.
CLARITY_SAMPLE_SECONDS = 30

# Taxa de amostragem a que o Whisper trabalha (whisper.audio.SAMPLE_RATE).
_WHISPER_SAMPLE_RATE = 16000


def _bounded_audio(path: str, max_seconds: float):
    """
    Os primeiros `max_seconds` do ficheiro, prontos para o Whisper.

    Devolve None se o corte não for possível (sem o pacote, sem ffmpeg): quem
    chama volta a passar o caminho e analisa o ficheiro inteiro, que é o
    comportamento de sempre.
    """
    try:
        import whisper

        audio = whisper.load_audio(path)
        return audio[: int(max_seconds * _WHISPER_SAMPLE_RATE)]
    except Exception as exc:  # noqa: BLE001 — cortar é uma optimização, não um requisito
        logger.warning("[Pronunciation] Não foi possível cortar o áudio (%s); analisa-se inteiro", exc)
        return None


def _run_pronunciation_analysis(
    audio_paths: list[str], level: str, max_seconds: float | None = None,
) -> dict[str, Any]:
    """
    Analisa o áudio real e devolve {"score": int, "justification": str}.

    Devolve 0 com justificação própria quando não há ficheiro de áudio
    nenhum: o aluno não gravou, e isso é uma nota. **Não há nota de
    recurso**: uma avaria não dá 3 nem nenhum valor neutro, porque uma nota
    por avaria é uma nota que o aluno não ganhou (ver o parágrafo seguinte).

    Levanta ScoringUnavailable quando a análise não corre — o pacote
    'openai-whisper' não está instalado (o mesmo que já é exigido por
    services/ai/engines/speech_to_text.py), ou a transcrição falha por
    qualquer razão. Quem a apanha é o serviço da avaliação, que marca a
    sessão como falha técnica em vez de a fechar com uma nota inventada.

    `level` é aceite por compatibilidade com a assinatura pública
    (evaluate_pronunciation) e para uso futuro (ex: limiares diferentes
    por nível), mas não afecta o cálculo actual — a confiança do ASR não
    tem relação directa com o nível CEFR do candidato.
    """
    if not audio_paths:
        return {
            "score": 0,
            "justification": "No audio recordings found to analyse.",
        }

    try:
        # Reutiliza o MESMO modelo Whisper (mesma cache a nível de
        # módulo) já carregado por services/ai/engines/speech_to_text.py para as
        # transcrições do Speaking — nunca carrega um segundo modelo em
        # memória à parte.
        from .speech_to_text import get_whisper_model

        model = get_whisper_model()

        # Usa só UM áudio (o mais longo disponível — mais segmentos, e
        # portanto uma média mais estável) — mesma escolha da versão
        # anterior (Phi-4), preservada aqui por simplicidade; nada
        # impede, no futuro, agregar os 3 áudios do Speaking em vez de
        # escolher só um.
        longest_path = max(audio_paths, key=os.path.getsize)

        # Com tecto, transcreve-se só o início (o Whisper aceita o áudio já
        # carregado em vez do caminho); sem tecto, o ficheiro inteiro.
        source = _bounded_audio(longest_path, max_seconds) if max_seconds else None
        if source is None:
            source = longest_path

        result = model.transcribe(source, language="en", fp16=False)
        segments = result.get("segments", [])

        return _score_from_whisper_segments(segments)

    except ImportError as exc:
        logger.error(
            "[Pronunciation] Required package not installed (%s). Install "
            "'openai-whisper' (the same package already required for Speaking "
            "transcription, see services/ai/engines/speech_to_text.py) to "
            "enable real pronunciation analysis.", exc,
        )
        raise ScoringUnavailable("Pronunciation analysis unavailable.") from exc
    except Exception as exc:
        logger.error("[Pronunciation] Analysis failed: %s", exc)
        raise ScoringUnavailable("Pronunciation analysis unavailable.") from exc


# Banda a partir da qual a fala conta como percebida na parte oral do Practice.
# Não é nota: é só a porta entre "percebi-te" e "diz outra vez mais devagar".
_CLEAR_MIN_BAND = 3


def audio_is_clear(
    audio_paths: list[str], level: str = "", max_seconds: float | None = None,
) -> bool | None:
    """
    A fala destes ficheiros foi percebida? Porteiro da parte oral do Practice.

    Usa a mesma análise do Speaking do exame (_run_pronunciation_analysis, um
    proxy de confiança do Whisper, não fonética), mas devolve só sim/não, em
    vez de uma banda 0-5: no Practice não há notas, e os limiares ainda não
    estão calibrados com gravações reais.

    Args:
        audio_paths: ficheiros de áudio a analisar.
        level:       nível CEFR, aceite por compatibilidade (não afecta o
                     cálculo, como em _run_pronunciation_analysis).
        max_seconds: analisa só os primeiros segundos, para o custo não crescer
                     com o tamanho da gravação (CLARITY_SAMPLE_SECONDS é o
                     valor usado na leitura). None analisa tudo.

    Returns:
        True quando a fala foi percebida, False quando não, e None quando a
        análise não correu (sem ficheiros, sem Whisper ou falha técnica) — quem
        chama trata None como "não sei", nunca como "mal pronunciado".

    Ao contrário das avaliações, uma falha aqui não marca nada: o Practice não
    tem sessão nem nota, e "não sei" é a resposta certa.
    """
    if not audio_paths:
        return None

    try:
        result = _run_pronunciation_analysis(audio_paths, level, max_seconds=max_seconds)
    except ScoringUnavailable:
        return None
    return int(result.get("score") or 0) >= _CLEAR_MIN_BAND


def evaluate_pronunciation(
    *, user_id: int, session_id: int, level: str,
    recordings_root: str = "exam_recordings",
) -> dict[str, Any]:
    """
    Analisa as gravações de Speaking de uma sessão e devolve a avaliação.

    Args:
        user_id: o aluno.
        session_id: a sessão de exame ou de Progress Check.
        level: o nível CEFR, que define os limiares aplicados.
        recordings_root: a pasta de onde ler. "exam_recordings" para o exame de
            nível, "progress_check_recordings" para o Progress Check. São raízes
            separadas de propósito: as duas tabelas de sessão têm chaves
            primárias independentes, e com uma raiz só um id de Progress Check
            podia coincidir com o de um exame e ir buscar o áudio errado.

    As gravações são lidas de `{recordings_root}/{user_id}/{session_id}/` com
    `default_storage.open()`, que funciona com qualquer backend de
    armazenamento.

    Estão encriptadas em repouso (core/audio_encryption.py) e o Whisper precisa
    de um caminho de ficheiro: cada gravação é decifrada para um ficheiro
    temporário, analisada, e o temporário é apagado a seguir, com ou sem
    sucesso. O áudio em claro nunca é escrito na pasta de armazenamento.

    Uma gravação que não possa ser lida ou decifrada é saltada, com o erro
    registado; as restantes são analisadas na mesma.
    """
    import tempfile as _tempfile

    from django.core.files.storage import default_storage

    from ....core.audio_encryption import decrypt_audio
    from ....core.exceptions import ApplicationError as _ApplicationError

    folder = f"{recordings_root}/{user_id}/{session_id}/"
    try:
        _dirs, files = default_storage.listdir(folder)
    except (FileNotFoundError, NotADirectoryError, OSError):
        files = []

    temp_paths: list[str] = []
    try:
        for f in files:
            try:
                with default_storage.open(f"{folder}{f}", "rb") as fh:
                    encrypted = fh.read()
                raw_bytes = decrypt_audio(encrypted)
            except _ApplicationError:
                # Chave errada, ficheiro corrompido, ou um ficheiro que não
                # está encriptado — salta este ficheiro, não bloqueia os
                # restantes nem a análise no seu todo.
                logger.error("[Pronunciation] Could not decrypt %s%s — skipped.", folder, f)
                continue
            except Exception:
                # Qualquer outro erro de leitura fica registado, para uma
                # gravação não desaparecer da análise em silêncio.
                logger.error(
                    "[Pronunciation] Unexpected error reading %s%s — skipped.",
                    folder, f,
                )
                continue

            suffix = os.path.splitext(f)[1] or ".webm"
            with _tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
                tmp.write(raw_bytes)
                temp_paths.append(tmp.name)

        return _run_pronunciation_analysis(temp_paths, level)
    finally:
        for p in temp_paths:
            try:
                os.unlink(p)
            except OSError:
                pass
