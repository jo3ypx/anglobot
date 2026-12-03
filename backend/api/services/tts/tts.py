"""
api/services/tts/tts.py

Síntese de voz via Piper — carregamento do modelo (com cache em memória
partilhado com o pre-warm de arranque em apps.py) e geração do áudio.
Não acede à base de dados; interage com o sistema de ficheiros e o motor
Piper (biblioteca externa).

O VOICE_MODELS, o PIPER_MODELS_DIR e o _piper_voice_cache vivem aqui, e não
junto das views: são configuração do motor de TTS. O pre-warm do arranque
(apps.py) importa-os daqui.
"""
from __future__ import annotations

import os
import tempfile
import wave
from typing import Any

from ...core.exceptions import ApplicationError

# ─── CONFIGURAÇÃO DE VOZES ──────────────────────────────────────────────────────
# Modelos de voz em piper/ na raiz do projecto (junto ao manage.py).

# api/services/tts/tts.py -> tts -> services -> api -> raiz de backend/
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
# Onde os modelos de voz do Piper estão instalados.
PIPER_MODELS_DIR = os.path.join(BASE_DIR, "piper")

# O nome de cada voz da aplicação e o modelo do Piper que a produz.
VOICE_MODELS: dict[str, str] = {
    "en-US-male-1":   "en_US-ryan-medium",
    "en-US-male-2":   "en_US-joe-medium",
    "en-US-female-1": "en_US-hfc_female-medium",
    "en-US-female-2": "en_US-kristin-medium",
    "en-GB-male-1":   "en_GB-alan-medium",
    "en-GB-male-2":   "en_GB-northern_english_male-medium",
    "en-GB-female-1": "en_GB-cori-high",
    "en-GB-female-2": "en_GB-jenny_dioco-medium",
}

_piper_voice_cache: dict[str, Any] = {}


def speech_synthesize(*, text: str, voice_id: str = "en-US-female-1") -> bytes:
    """
    Sintetiza `text` na voz `voice_id` e devolve os bytes WAV resultantes.
    Levanta ApplicationError (com extra["status"]) em todos os casos de
    falha — a view só precisa de traduzir isso para a Response certa.
    """
    if not text:
        raise ApplicationError("text is required", extra={"status": 400})

    model_name = VOICE_MODELS.get(voice_id)
    if not model_name:
        raise ApplicationError("Invalid voice_id", extra={"status": 400})

    model_path = os.path.join(PIPER_MODELS_DIR, f"{model_name}.onnx")
    if not os.path.exists(model_path):
        raise ApplicationError(f"Voice model not found: {model_name}", extra={"status": 404})

    config_path = f"{model_path}.json"
    if not os.path.exists(config_path):
        raise ApplicationError(
            f"Voice config file missing: {model_name}.onnx.json", extra={"status": 404},
        )
    if os.path.getsize(config_path) == 0:
        raise ApplicationError(
            f"Voice config file is empty: {model_name}.onnx.json", extra={"status": 500},
        )

    try:
        from piper import PiperVoice, SynthesisConfig  # import lazy

        voice = _piper_voice_cache.get(model_path)
        if voice is None:
            voice = PiperVoice.load(model_path)
            _piper_voice_cache[model_path] = voice

        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
            wav_path = tmp.name

        try:
            with wave.open(wav_path, "wb") as wav_file:
                voice.synthesize_wav(text, wav_file, syn_config=SynthesisConfig())

            with open(wav_path, "rb") as audio_file:
                audio = audio_file.read()
        finally:
            # O ficheiro temporário é apagado mesmo quando a síntese ou a
            # leitura falham, para não ficar espaço ocupado por cada falha.
            if os.path.exists(wav_path):
                os.remove(wav_path)

        return audio
    except ImportError as exc:
        raise ApplicationError(
            "piper-tts is not installed. Run: pip install piper-tts --break-system-packages",
            extra={"status": 500},
        ) from exc
    except ApplicationError:
        raise
    except Exception as exc:
        raise ApplicationError(str(exc), extra={"status": 500}) from exc
