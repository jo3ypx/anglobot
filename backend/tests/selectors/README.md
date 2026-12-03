Testes de `api/selectors/`: as leituras e os KPIs.

- `test_analytics.py` — os KPIs agregados do painel de analytics (`selectors/analytics.py`). Com BD.
- `test_analytics_rules.py` — as regras de cálculo do mesmo painel (`selectors/analytics_rules.py`): a semana, os activos e o tempo por semana, a retenção por coorte, o funil e as desistências. Sem BD.
- `test_practice_bank_content.py` — `content_for_learner` e `practice_bank_next` (`selectors/practice/practice_bank.py`) não devolvem respostas, pistas, definições nem explicações das opções erradas, e a rotação escolhe primeiro um exercício nunca tentado e depois o de tentativa mais antiga. Sem BD: os modelos são substituídos por objectos de teste.
- `test_practice_suggestions.py` — as regras do *Suggested for you* (`selectors/practice/suggestions.py:build_suggestions`): rever, custou-te na lição, material guardado e exercícios novos, por esta ordem, e um lugar por skill no cartão. Sem BD.
- `test_roadmap_levels.py` — a janela de níveis do roadmap, o que o arranque do progresso grava, os estados de bloqueio das unidades e o valor por omissão do estado de bloqueio no serializer. Com BD.
