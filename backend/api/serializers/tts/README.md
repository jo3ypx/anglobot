# `api/serializers/tts/`

`tts.py` — `SynthesizeSpeechSerializer`: `text` e `voice_id` (por omissão
`en-US-female-1`), ambos opcionais.

Síntese de fala com Piper (`services/tts/`), com a voz do browser como reserva
no frontend. Domínio próprio: só é chamado pelo seu endpoint, nenhum outro
domínio depende dele.
