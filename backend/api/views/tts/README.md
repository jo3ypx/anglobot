# `api/views/tts/`

`tts.py` — `POST /api/tts/`: sintetiza fala com Piper (`services/tts/`), com a
voz do browser como reserva no frontend.

Limite de pedidos: scope `tts`, 60 por minuto.

Domínio próprio: só é chamado pelo seu endpoint, nenhum outro domínio depende
dele.
