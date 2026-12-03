Modelos de voz do motor de síntese de fala Piper. Usado para TTS (api/services/ai_shared/piper_tts.py).

Cada voz precisa de um par de ficheiros: <nome>.onnx e <nome>.onnx.json.

Vozes usadas (api/services/ai_shared/piper_tts.py:VOICE_MODELS):

- en_US-ryan-medium
- en_US-joe-medium
- en_US-hfc_female-medium
- en_US-kristin-medium
- en_GB-alan-medium
- en_GB-northern_english_male-medium
- en_GB-cori-high
- en_GB-jenny_dioco-medium

Ficheiros não versionados (.gitignore: *.onnx, *.onnx.json). Descarregar de https://github.com/rhasspy/piper/blob/master/VOICES.md e colocar aqui antes de correr TTS localmente.
