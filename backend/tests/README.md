Suite de testes automatizados do backend (pytest + pytest-django). É o único local de testes do backend.

Correr a partir de `backend/`:

    pytest

Para correr tudo de uma vez com o resultado separado por ficheiro num txt: `python run_tests.py` a partir de `backend/`. O relatório vai para o Desktop do utilizador; `--saida <caminho>` muda o destino, e qualquer outra opção passa à frente para o pytest.

Estrutura, por camada (espelha `api/`):

- `apis/` — endpoints (pedido e resposta), pelo `APIClient`, com base de dados real
- `models/` — modelos, validações e a lógica que vive neles
- `selectors/` — leituras e KPIs
- `services/` — regras de negócio e lógica de cálculo

Configuração em `pytest.ini` (em `backend/`): o módulo de settings de teste, o padrão dos ficheiros (`tests/**/test_*.py`), das classes (`*Tests`) e das funções (`test_*`), o `--reuse-db` e os filtros de aviso.

Fixtures partilhadas em `conftest.py` (em `backend/`): os clientes de API (anónimo e autenticado), os utilizadores nos vários estados do onboarding com os seus tokens, e o currículo mínimo (nível, unidade e progresso de uma edição).
