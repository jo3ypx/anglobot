Testes de `api/models/`: validações e lógica associada aos modelos.

- `test_assessment_session.py` — a escala Cambridge unificada e a descida de um nível na certificação (`api/models/exam/session.py`). Sem BD.
- `test_secret_encryption.py` — a encriptação em repouso dos segredos curtos (`api/core/secret_encryption.py` e `api/models/fields.py:EncryptedCharField`), aplicada ao segredo TOTP, incluindo a leitura da coluna em SQL puro para confirmar que o segredo não está lá em claro. Com BD.
