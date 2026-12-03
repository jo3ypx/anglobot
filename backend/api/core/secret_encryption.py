"""
api/core/secret_encryption.py

Encriptação em repouso de segredos curtos guardados em colunas de texto. O
único utilizador actual é o segredo TOTP da verificação em dois passos
(UserProfile.totp_secret), que o servidor precisa de ler em claro para
recalcular o código esperado e por isso não pode ser hasheado.

Usa Fernet (biblioteca cryptography), o mesmo mecanismo de
core/audio_encryption.py.

Chave: `TOTP_ENCRYPTION_KEY` do ambiente. Se não estiver definida, a chave é
derivada do `SECRET_KEY` do Django (SHA-256 em base64 urlsafe) e fica
registado um aviso. Consequência da derivação: mudar o `SECRET_KEY` sem
`TOTP_ENCRYPTION_KEY` definida torna os segredos guardados ilegíveis e obriga
os utilizadores a voltar a activar a 2FA — os códigos de recuperação
continuam a servir, porque são guardados noutro campo.

Valores sem o prefixo `fernet:` são devolvidos tal como estão na leitura e
ficam encriptados na gravação seguinte, o que permite encriptar uma base de
dados que já tenha segredos em claro.
"""
from __future__ import annotations

import base64
import hashlib
import logging

from django.conf import settings

logger = logging.getLogger("anglobot.security")

# Marca dos valores encriptados por esta função. Sem ela não havia forma de
# distinguir um segredo em claro de um token Fernet na mesma coluna.
PREFIX = "fernet:"

# O aviso da chave derivada é escrito uma vez por processo: a alternativa era
# uma linha de log por cada leitura ou gravação de segredo.
_derived_key_warned = False


def _fernet_key() -> bytes:
    """
    Chave Fernet: TOTP_ENCRYPTION_KEY do ambiente, ou derivada do SECRET_KEY.

    A derivação é SHA-256 do SECRET_KEY em base64 urlsafe — o formato que o
    Fernet exige (32 bytes codificados).
    """
    # configured: chave explícita do ambiente, se existir.
    configured = getattr(settings, "TOTP_ENCRYPTION_KEY", "")
    if configured:
        return configured.encode() if isinstance(configured, str) else configured

    global _derived_key_warned
    if not _derived_key_warned:
        _derived_key_warned = True
        logger.warning(
            "TOTP_ENCRYPTION_KEY não está definida: a chave dos segredos TOTP "
            "está derivada do SECRET_KEY. Definir a chave própria antes de "
            "produção.",
        )
    # digest: 32 bytes derivados do SECRET_KEY, o tamanho que o Fernet exige.
    digest = hashlib.sha256(settings.SECRET_KEY.encode()).digest()
    return base64.urlsafe_b64encode(digest)


def _fernet():
    """Instância Fernet com a chave devolvida por _fernet_key()."""
    from cryptography.fernet import Fernet

    return Fernet(_fernet_key())


def encrypt_secret(value: str) -> str:
    """
    Encripta um segredo para guardar na base de dados.

    Args:
        value: o segredo em claro; "" devolve "" (coluna vazia continua vazia).

    Returns:
        O token Fernet com o prefixo `fernet:`. Um valor que já comece por esse
        prefixo é devolvido tal como está, sem ser encriptado outra vez.
    """
    if not value:
        return ""
    if value.startswith(PREFIX):
        return value
    return PREFIX + _fernet().encrypt(value.encode()).decode()


def decrypt_secret(value: str) -> str:
    """
    Lê um segredo guardado.

    Args:
        value: o conteúdo da coluna.

    Returns:
        O segredo em claro. Um valor sem o prefixo é devolvido tal como está.
        Um valor com o prefixo que não seja decifrável com a chave actual
        devolve "" e fica registado um erro: o 2FA falha a verificação em vez
        de levantar excepção a meio do login.
    """
    from cryptography.fernet import InvalidToken

    if not value:
        return ""
    if not value.startswith(PREFIX):
        return value
    try:
        return _fernet().decrypt(value[len(PREFIX):].encode()).decode()
    except (InvalidToken, ValueError):
        logger.error(
            "Segredo TOTP não decifrável com a chave actual — o utilizador tem "
            "de voltar a activar a 2FA (os códigos de recuperação continuam a servir).",
        )
        return ""
