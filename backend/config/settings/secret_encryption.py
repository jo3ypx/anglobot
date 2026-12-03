"""
config/settings/secret_encryption.py

Chave de encriptação dos segredos curtos guardados em colunas de texto —
hoje o segredo TOTP da verificação em dois passos. Ver
api/core/secret_encryption.py para o mecanismo e para o compromisso da
derivação.

Gerar uma chave nova com:
    python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"

Guardar como variável de ambiente TOTP_ENCRYPTION_KEY — nunca no código,
nunca na base de dados.

Sem a variável, a chave é derivada do SECRET_KEY (que também é um secret de
ambiente): a protecção contra um dump da base de dados mantém-se, e nenhum
ambiente fica com a 2FA em baixo por lhe faltar uma chave nova. A troco
disto, rodar o SECRET_KEY sem definir esta chave torna os segredos TOTP
guardados ilegíveis e obriga quem tem 2FA a voltar a activá-la (os códigos de
recuperação continuam a servir). Em produção, define-se a chave própria.
"""
from __future__ import annotations

from ..env import env

# A chave, vinda do ambiente. Vazia por omissão: nesse caso é derivada do
# SECRET_KEY, como a docstring acima explica.
TOTP_ENCRYPTION_KEY = env("TOTP_ENCRYPTION_KEY", "")
