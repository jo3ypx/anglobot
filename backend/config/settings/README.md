# `config/settings/`

Settings agrupadas por assunto, todas importadas por `config/django/base.py`.

| Ficheiro | O que define |
|---|---|
| `database.py` | Ligação ao PostgreSQL. |
| `rest_framework.py` | Autenticação e permissões por omissão, o exception handler central e os limites de pedidos. |
| `jwt.py` | SimpleJWT e o cookie de refresh. |
| `axes.py` | django-axes: protecção contra tentativas de login repetidas. |
| `cors.py` | django-cors-headers: origens permitidas e envio de credenciais. |
| `security_headers.py` | Cabeçalhos e cookies seguros, aplicados com `DEBUG` desligado. |
| `logging.py` | Handlers, formatters e os loggers `anglobot.*`. |
| `email.py` | Resend, para os emails transaccionais. |
| `hcaptcha.py` | hCaptcha, usado no registo, no login e na reposição de password. |
| `merriam_webster.py` | API do dicionário, usada na palavra do dia. |
| `audio_encryption.py` | Chave de encriptação das gravações de áudio. |
| `secret_encryption.py` | Chave de encriptação dos segredos TOTP. |
| `feature_flags.py` | `EXAM_GUARD_TOGGLE_ALLOWED`, o trinco dos flags que desligam protecções de avaliação. |

## Limites de pedidos (`rest_framework.py`)

Além de `anon` (60/min) e `user` (300/min), que o DRF aplica a qualquer endpoint
sem scope próprio:

| Scope | Limite |
|---|---|
| `register`, `password_reset`, `bug_report` | 5/hora |
| `two_factor_verify` | 5/minuto |
| `study_ping` | 4/minuto |
| `chat_transcribe` | 20/minuto |
| `chat` | 30/minuto |
| `check_username` | 30/minuto |
| `lesson`, `saved_sections`, `tts`, `translate` | 60/minuto |
| `exam_media`, `roadmap_media` | 120/minuto |

`chat` e `lesson` são contadores **separados**: um turno de lição não gasta o
limite do free talk.

`exam_media` e `roadmap_media` aplicam-se a endpoints que não exigem
autenticação — uma tag `<audio>` ou `<img>` não envia `Authorization`. O limite
dificulta varrer o conteúdo, mas não substitui autenticação.

## Cabeçalhos de segurança

`security_headers.py` cobre HSTS, `SECURE_SSL_REDIRECT`, cookies `secure`,
`nosniff` e `X_FRAME_OPTIONS = "DENY"`, e lê `ALLOWED_HOSTS` e
`CSRF_TRUSTED_ORIGINS` só do ambiente, sem domínio por omissão no código.

`Content-Security-Policy: frame-ancestors 'none'` e `Cache-Control: no-store`
nas respostas JSON vêm de `api/core/middleware.py`, por não terem setting
dedicada no Django.
