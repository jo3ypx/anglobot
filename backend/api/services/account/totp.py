"""
api/services/account/totp.py

TOTP (RFC 6238) — 2FA por app autenticador (Google Authenticator,
Authy, etc.). Implementação com stdlib puro (hmac/hashlib/struct/
base64/secrets) — sem dependência nova, seguindo a mesma filosofia já
usada noutros pontos do projecto (ex: config/env.py preferir
python-dotenv+os.getenv a django-environ).

Testada directamente contra os 5 vectores de teste oficiais da RFC
6238, Apêndice B (SHA1, segredo "12345678901234567890" em ASCII) —
todos passam. Ver também backend/tests/services/test_totp.py.

NOTA (segredo encriptado em repouso): o TOTP secret tem de estar
disponível em claro para o servidor calcular o código esperado a cada
verificação, ao contrário de uma password (que só precisa de
comparação, nunca do valor original) — por isso não pode ser hasheado.
É guardado encriptado (models/fields.py:EncryptedCharField, com a chave em
core/secret_encryption.py): um dump da base de dados sozinho não dá os segundos
factores das contas, porque a chave vive no ambiente da aplicação. O código lê
e escreve o valor em claro — a encriptação está no campo do modelo, não nos
serviços.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import secrets
import struct
import time
from urllib.parse import quote, urlencode

# Quanto tempo dura cada código.
TOTP_STEP_SECONDS = 30
# Quantos dígitos o código tem.
TOTP_DIGITS = 6
TOTP_WINDOW = 1  # tolera ±30s de desvio de relógio entre servidor e telemóvel


def generate_totp_secret() -> str:
    """Segredo aleatório de 20 bytes (160 bits, recomendado pela RFC
    4226), codificado em base32 — o formato que os apps autenticadores
    esperam. secrets.token_bytes (não random) — geração criptograficamente
    segura, obrigatória para um segredo que protege uma conta."""
    return base64.b32encode(secrets.token_bytes(20)).decode("ascii")


def _hotp(secret_bytes: bytes, counter: int, digits: int = TOTP_DIGITS) -> str:
    """HOTP (RFC 4226) — a base sobre a qual o TOTP (RFC 6238) constrói,
    usando o "counter" como time-step em vez de um contador incremental."""
    counter_bytes = struct.pack(">Q", counter)
    h = hmac.new(secret_bytes, counter_bytes, hashlib.sha1).digest()
    offset = h[-1] & 0x0F
    truncated = h[offset:offset + 4]
    code_int = struct.unpack(">I", truncated)[0] & 0x7FFFFFFF
    return str(code_int % (10 ** digits)).zfill(digits)


def totp_now(secret_b32: str, *, for_time: float | None = None) -> str:
    """
    Código TOTP do passo de tempo actual.

    Args:
        secret_b32: o segredo em base32.
        for_time: instante a usar, em segundos desde a época; por omissão, o
            momento actual. Serve para testar contra os vectores da RFC.
    """
    secret_bytes = base64.b32decode(secret_b32.upper())
    t = for_time if for_time is not None else time.time()
    counter = int(t) // TOTP_STEP_SECONDS
    return _hotp(secret_bytes, counter)


def totp_verify(secret_b32: str, code: str, *, window: int = TOTP_WINDOW) -> bool:
    """
    Aceita o código do passo actual + `window` passos antes/depois —
    tolerância a pequeno desvio de relógio entre servidor e telemóvel.
    Sem isto, códigos genuinamente válidos seriam rejeitados por
    diferenças de poucos segundos, o que na prática aconteceria com
    frequência incómoda para os utilizadores.

    hmac.compare_digest (não ==) — comparação em tempo constante,
    protege contra timing attacks para adivinhar o código certo dígito
    a dígito (baixo risco real aqui, dado o código já ter só 6 dígitos
    e expirar a cada 30s, mas é o padrão correcto para qualquer
    comparação de segredos).
    """
    code = (code or "").strip()
    if not code or not code.isdigit() or len(code) != TOTP_DIGITS:
        return False
    now = time.time()
    for offset in range(-window, window + 1):
        expected = totp_now(secret_b32, for_time=now + offset * TOTP_STEP_SECONDS)
        if hmac.compare_digest(expected, code):
            return True
    return False


def build_provisioning_uri(secret_b32: str, account_name: str, issuer: str = "AngloBot") -> str:
    """
    otpauth://totp/... — formato padrão que qualquer app autenticador
    reconhece (Google Authenticator, Authy, 1Password, etc.), quer via
    QR code quer por introdução manual do URI completo.
    """
    label = quote(f"{issuer}:{account_name}")
    params = urlencode({
        "secret": secret_b32,
        "issuer": issuer,
        "algorithm": "SHA1",
        "digits": TOTP_DIGITS,
        "period": TOTP_STEP_SECONDS,
    })
    return f"otpauth://totp/{label}?{params}"


def generate_backup_codes(count: int = 10) -> list[str]:
    """
    Códigos de recuperação — usados quando o utilizador perde acesso
    ao telemóvel/app autenticador. Formato "XXXX-XXXX" (8 caracteres
    alfanuméricos maiúsculos, sem O/0/I/1 para evitar confusão visual
    ao escrever à mão). Devolvidos em claro aqui — só uma vez, no
    momento em que são gerados; nunca mais recuperáveis depois disso
    (guardados hasheados, ver services/account/two_factor.py).
    """
    alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # sem O/0/I/1
    codes = []
    for _ in range(count):
        raw = "".join(secrets.choice(alphabet) for _ in range(8))
        codes.append(f"{raw[:4]}-{raw[4:]}")
    return codes
