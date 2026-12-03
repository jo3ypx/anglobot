# `api/core/`

Código transversal, usado por mais do que um domínio e sem pertencer a nenhum.

| Ficheiro | O que contém |
|---|---|
| `exceptions.py` | `ApplicationError`, a excepção de negócio que selectors e services levantam, com `message`, `code` e `extra` (`status`, `field`, ...). |
| `exception_handlers.py` | `custom_exception_handler`, registado em `REST_FRAMEWORK["EXCEPTION_HANDLER"]`. Normaliza todas as respostas de erro em `{"message", "code", "extra"}`, regista as falhas 5xx com o traceback e esconde os detalhes ao cliente. |
| `authentication.py` | `SessionCutoffJWTAuthentication`: o JWT do SimpleJWT, mais a recusa de access tokens emitidos antes de `UserProfile.sessions_valid_from` (o corte de "terminar sessão em todos os dispositivos"). |
| `middleware.py` | `SecurityHeadersMiddleware`: `Content-Security-Policy: frame-ancestors 'none'` em todas as respostas e `Cache-Control: no-store` nas respostas JSON. |
| `password_validation.py` | `ContextWordValidator`, em `AUTH_PASSWORD_VALIDATORS`: recusa passwords que contenham palavras do contexto da aplicação, dadas em `OPTIONS["words"]` (código de erro `password_context_word`). A comparação ignora maiúsculas e acentos. |
| `audio_encryption.py` | Encriptação Fernet das gravações de áudio, com a chave em `AUDIO_ENCRYPTION_KEY`. Sem chave, não há caminho alternativo: levanta `ImproperlyConfigured`. |
| `secret_encryption.py` | Encriptação Fernet de segredos curtos em colunas de texto (hoje, o segredo TOTP). Chave em `TOTP_ENCRYPTION_KEY`, ou derivada do `SECRET_KEY` com aviso registado. Valores sem o prefixo `fernet:` são lidos tal como estão. |
| `word_limit.py` | Limite de palavras lido do enunciado do exercício (`between two and five words` no B2, `three and six` no C1, `three and eight` no C2) e contagem das palavras de uma resposta pelas regras do Cambridge: contracções valem duas, o `'s` vale uma, hífen vale uma. Usado pelo exame, pelo Progress Check e pelo banco do Practice. |

Nada aqui importa de `models/`, `selectors/`, `services/` ou `views/`, à excepção
de `authentication.py`, que lê `UserProfile`.
