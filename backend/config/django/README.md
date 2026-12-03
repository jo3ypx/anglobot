# `config/django/`

Settings do Django, divididas por ambiente.

| Ficheiro | Quando é usado |
|---|---|
| `base.py` | Sempre. Importa tudo o que está em `config/settings/`. |
| `local.py` | Desenvolvimento. Não acrescenta nada a `base.py`. |
| `test.py` | Pytest (`DJANGO_SETTINGS_MODULE = config.django.test` em `pytest.ini`). |
| `production.py` | Produção. Aperta a configuração e verifica-a no arranque. |

## O que `production.py` exige

Falha o arranque com `ImproperlyConfigured` se:

- `DEBUG` estiver ligado;
- `ALLOWED_HOSTS` estiver vazio;
- `CSRF_TRUSTED_ORIGINS` estiver vazio — sem isto, nenhum `POST`, `PUT`,
  `PATCH` ou `DELETE` do frontend passaria a validação de CSRF, e o login e o
  registo falhariam com 403 genéricos;
- a `SECRET_KEY` for a de desenvolvimento.

Nenhum destes valores tem domínio por omissão no código.

## Caminhos de conteúdo (`base.py`)

- `MEDIA_ROOT` — apenas uploads dos utilizadores: avatares e gravações.
- `EXAM_MEDIA_ROOT` — conteúdo do exame, dentro de `api/fixtures/`, na mesma
  pasta que os `.txt` com as respostas.
- `ROADMAP_MEDIA_ROOTS` — o mesmo para o Progress Check, as lições e o Practice.
- `EXAM_MEDIA_USE_ACCEL` — entrega pelo nginx com `X-Accel-Redirect`; `False` em
  desenvolvimento.
