"""
config/settings/audio_encryption.py

Chave de encriptação das gravações de Reading; a cifra está em
api/core/audio_encryption.py.

Gerar uma chave nova com:
    python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"

Guardar como variável de ambiente AUDIO_ENCRYPTION_KEY — NUNCA no
código, nunca na base de dados. Perder esta chave torna todas as
gravações de Reading já guardadas permanentemente ilegíveis (não há
recuperação possível — é a natureza de uma cifra simétrica).

Sem default: ausência da variável falha alto e cedo em
api/core/audio_encryption.py, em vez de gravar áudio em claro com
um nome de campo que sugere estar encriptado.
"""
from __future__ import annotations

from ..env import env

# A chave, vinda do ambiente. Vazia por omissão: a falta dela é apanhada em
# api/core/audio_encryption.py, que recusa gravar.
AUDIO_ENCRYPTION_KEY = env("AUDIO_ENCRYPTION_KEY", "")
