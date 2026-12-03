"""
api/services/ai/engines/speech_to_text.py — Transcrição de áudio para texto.

Usa o Whisper da OpenAI a correr LOCALMENTE (sem chamadas a API externa,
sem custos por pedido, sem enviar áudio dos candidatos para fora do
servidor) — o mesmo espírito do Ollama já usado para o chat.

Requisitos no servidor (ver nota de instalação no fim do ficheiro):
    pip install openai-whisper
    + binário "ffmpeg" instalado no sistema (o Whisper usa-o para
      descodificar o áudio recebido do browser, tipicamente webm/opus).

Porquê Whisper e não a Web Speech API do browser:
    A Web Speech API (SpeechRecognition) só existe no Chrome/Edge —
    Firefox e Safari não a implementam (ou implementam de forma parcial e
    pouco fiável). MediaRecorder (para GRAVAR o áudio) é suportado em
    todos os browsers modernos; ao mover a TRANSCRIÇÃO para o servidor,
    deixa de haver qualquer dependência do browser usado pelo candidato.
"""
from __future__ import annotations

import logging
import threading

logger = logging.getLogger(__name__)

# Carregar o modelo Whisper é lento (alguns segundos a minutos,
# consoante o tamanho) e consome memória — carrega-se UMA vez só, à
# primeira transcrição pedida, e fica em memória para os pedidos
# seguintes. Um lock evita carregar o modelo em duplicado se dois
# pedidos chegarem ao mesmo tempo logo no arranque do servidor.
_model = None
_model_lock = threading.Lock()

# "base" é um bom equilíbrio para CPU (sem GPU): rápido o suficiente e
# já bastante preciso para inglês falado com clareza normal. Se o
# servidor tiver GPU disponível, "small" ou "medium" dão mais precisão
# pelo mesmo custo de tempo. Ver a lista completa de tamanhos no
# repositório do Whisper (tiny/base/small/medium/large).
WHISPER_MODEL_SIZE = "base"


def get_whisper_model():
    """
    Carrega (uma única vez, em cache a nível de módulo) e devolve a
    instância do modelo Whisper.

    A análise de pronúncia (engines/pronunciation.py) usa este mesmo modelo e
    esta mesma cache, para não haver uma segunda cópia em memória.
    """
    global _model
    if _model is None:
        with _model_lock:
            if _model is None:  # confirmado outra vez já dentro do lock
                import whisper  # import tardio — só quando é mesmo preciso
                logger.info(f"A carregar modelo Whisper '{WHISPER_MODEL_SIZE}'...")
                _model = whisper.load_model(WHISPER_MODEL_SIZE)
                logger.info("Modelo Whisper carregado.")
    return _model


def transcribe_audio_file(file_path: str, language: str = "en") -> str:
    """
    Transcreve um ficheiro de áudio já gravado em disco (qualquer formato
    que o ffmpeg consiga descodificar — webm, mp4, wav, m4a, ogg, ...).

    Levanta a excepção original do Whisper/ffmpeg em caso de falha — quem
    chama decide como responder ao cliente (ver views/exam/assessment.py).
    """
    model = get_whisper_model()
    result = model.transcribe(file_path, language=language, fp16=False)
    return result["text"].strip()


"""
NOTA DE INSTALAÇÃO (servidor):

1. pip install openai-whisper --break-system-packages
   (ou dentro do virtualenv do projecto, sem a flag)

2. Instalar o binário ffmpeg no sistema operativo do servidor:
     Ubuntu/Debian:  sudo apt install ffmpeg
     macOS:           brew install ffmpeg
     Windows:         https://ffmpeg.org/download.html (adicionar ao PATH)

3. Primeira transcrição vai demorar mais (download do modelo, ~140MB para
   "base", guardado em ~/.cache/whisper/) — pedidos seguintes são rápidos,
   porque o modelo fica em memória (ver _model acima).

4. Sem GPU, cada transcrição de ~15-30 segundos de áudio demora
   tipicamente 2-8 segundos numa CPU normal de servidor — aceitável para
   este caso de uso (não é tempo real, é "grava, pára, aguarda o
   resultado").
"""
