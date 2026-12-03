# `api/services/tts/`

`tts.py` — síntese de fala com Piper, devolvida como áudio ao browser, que tem a
voz do sistema como reserva.

O Piper escreve para um ficheiro WAV temporário, que é lido e **sempre apagado a
seguir**, mesmo quando a síntese ou a leitura falham.

Domínio próprio: só é chamado pelo seu endpoint, pelo pre-warm no arranque
(`api/apps.py`) e pela criação do utilizador de teste.
