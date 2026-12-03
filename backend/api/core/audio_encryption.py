"""
api/core/audio_encryption.py

Encriptação em repouso de gravações de áudio, com Fernet (biblioteca
cryptography): AES-128 em modo CBC mais HMAC-SHA256, com IV aleatório embutido
em cada token.

A chave é lida de settings.AUDIO_ENCRYPTION_KEY, que vem do ambiente e não é
guardada na base de dados.

**Toda a voz do aluno guardada em disco passa por aqui.** Não há tipo de
gravação isento:

- gravações AudioRecording, dos três tipos — "reading", "speaking" e
  "pronunciation" (services/user/audio_recordings.py);
- áudio das respostas de Speaking do exame de nível e do Progress Check
  (media/exam_recordings/ e media/progress_check_recordings/), gravado por
  services/exam/exam.py e services/progress_check/progress_check.py sem passar
  por AudioRecording, e lido por services/ai/engines/pronunciation.py.

Esse segundo grupo é **temporário**: existe entre a resposta falada e a nota de
pronúncia, e é apagado assim que ela está calculada
(services/user/assessment_recordings.py). Encriptado na mesma enquanto lá
está — a janela é curta, não é nula.

A voz é um dado pessoal que identifica quem fala, e o Whisper nunca precisa do
ficheiro em repouso: transcreve a partir do upload, num ficheiro temporário que
é apagado a seguir. Não há, por isso, razão de funcionamento para guardar
qualquer gravação em claro, e guardá-la seria deixar legível no disco — e em
qualquer cópia de segurança — a voz de toda a gente.
"""
from __future__ import annotations

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured

from .exceptions import ApplicationError


def _get_fernet():
    """
    Instância Fernet criada a partir de settings.AUDIO_ENCRYPTION_KEY.

    Levanta ImproperlyConfigured se a chave estiver vazia ou ausente: sem chave
    não há caminho alternativo que grave ou leia áudio em claro.
    """
    from cryptography.fernet import Fernet

    # key: a chave em str (vinda do ambiente) ou em bytes.
    key = getattr(settings, "AUDIO_ENCRYPTION_KEY", "")
    if not key:
        raise ImproperlyConfigured(
            "AUDIO_ENCRYPTION_KEY não está definida — obrigatória para "
            "gravar/ler qualquer gravação de voz do aluno. Gerar com "
            "Fernet.generate_key() e guardar como secret de ambiente, "
            "nunca no código nem na base de dados.",
        )
    return Fernet(key.encode() if isinstance(key, str) else key)


def encrypt_audio(raw_bytes: bytes) -> bytes:
    """Encripta bytes de áudio e devolve o token Fernet correspondente."""
    return _get_fernet().encrypt(raw_bytes)


def decrypt_audio(encrypted_bytes: bytes) -> bytes:
    """
    Decifra um token Fernet e devolve os bytes originais.

    Um token inválido (chave diferente, ficheiro corrompido ou ficheiro que
    nunca foi encriptado) é convertido em ApplicationError com estado 500.
    """
    from cryptography.fernet import InvalidToken

    try:
        return _get_fernet().decrypt(encrypted_bytes)
    except InvalidToken:
        raise ApplicationError(
            "Could not decrypt recording.", extra={"status": 500},
        )
