# `api/views/translation/`

`translation.py` — `POST /api/translate/`: traduz um texto para a língua nativa
do aluno, com Argos Translate, offline (`services/translation/`).

Limite de pedidos: scope `translate`, 60 por minuto.

Domínio próprio: só é chamado pelo seu endpoint, nenhum outro domínio depende
dele.
