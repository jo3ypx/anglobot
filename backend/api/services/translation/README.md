# `api/services/translation/`

Tradução offline com Argos Translate.

- `translation.py` — `translate_text` (inglês para a língua nativa do aluno) e
  `translate_to_english`, usada na pista de mudança de língua
  (`services/moderation/hints.py`). A formatação por linhas e listas é
  preservada: o Argos junta tudo num parágrafo se lhe for dado o texto inteiro
  de uma vez.
- `learner_phrases.py` — traduções fixas das frases que a app diz ao aluno, que
  não devem passar pelo tradutor automático.

Domínio próprio: só é chamado pelo seu endpoint, nenhum outro domínio depende
dele.
