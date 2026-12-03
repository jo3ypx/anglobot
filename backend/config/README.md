# `config/`

Configuração do projecto Django.

| Ficheiro / pasta | O que contém |
|---|---|
| `env.py` | Leitura de variáveis de ambiente: `env`, `env_bool` (aceita `true`, `1`, `yes`, `on`) e `env_list`. |
| `urls.py` | Rotas do projecto: admin, `/admin/analytics/`, `POST /api/token/`, a API em `/api/`, e as views de media. |
| `asgi.py`, `wsgi.py` | Pontos de entrada dos servidores; ambos usam `config.django.base` por omissão. |
| `django/` | `base.py` (settings comuns) e os ficheiros por ambiente: `local.py`, `production.py`, `test.py`. |
| `settings/` | Settings agrupadas por assunto, importadas por `base.py`. |

## `config/django/`

- `base.py` — apps instaladas, middleware, base de dados, ficheiros estáticos e
  de media, e os caminhos do conteúdo (`EXAM_MEDIA_ROOT`,
  `ROADMAP_MEDIA_ROOTS`).
- `local.py` — desenvolvimento; não acrescenta nada a `base.py`.
- `test.py` — usado pelo pytest; a base de dados de testes é criada e migrada
  pelo pytest-django.
- `production.py` — verifica no arranque que o ambiente está configurado e
  falha com `ImproperlyConfigured` se `DEBUG` estiver ligado, se faltar
  `ALLOWED_HOSTS` ou `CSRF_TRUSTED_ORIGINS`, ou se a `SECRET_KEY` for a de
  desenvolvimento. É uma excepção e não um `assert`, para não desaparecer com
  `python -O`.

## Rotas de media

`/exam-media/` e `/roadmap-media/` estão registadas **sempre**, não apenas com
`DEBUG` ligado, e são servidas por views próprias. As pastas para onde apontam
contêm também os ficheiros de conteúdo com as respostas: o helper genérico
`static()` serviria qualquer ficheiro, incluindo esses. Os uploads dos
utilizadores (`/media/`) é que só são servidos pelo Django em desenvolvimento.

Do SimpleJWT só está registado `POST /api/token/`. As rotas de origem
`api/token/refresh/` e `api/token/blacklist/` não existem aqui: aceitariam o
refresh token no corpo do pedido, fora do cookie `httpOnly`.
