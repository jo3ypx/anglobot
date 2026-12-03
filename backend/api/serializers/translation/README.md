# `api/serializers/translation/`

`translation.py` — `TranslateTextSerializer`: `text` (obrigatório, não pode ser
vazio) e `target_language` (por omissão `pt-PT`).

Tradução offline com Argos Translate (`services/translation/`). Domínio próprio:
só é chamado pelo seu endpoint, nenhum outro domínio depende dele.
