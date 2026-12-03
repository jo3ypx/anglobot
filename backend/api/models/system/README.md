# `api/models/system/`

`FeatureFlag` (`feature_flag.py`) — flags editáveis no Django admin, lidas por
`selectors/system/feature_flags.py:get_feature_flags`.

- `key` identifica o flag no código; `enabled` é o estado escolhido;
  `enabled_until` dá-lhe um prazo, depois do qual volta a contar como desligado.
- `is_active()` devolve o valor efectivo (ligado **e** dentro do prazo).

Flags em uso:

| Flag | Efeito |
|---|---|
| `word_of_the_day_manual_refresh` | Mostra o botão de refresh manual da palavra do dia. |
| `exam_guard_disabled` | Desliga as protecções de integridade do exame, do teste de nivelamento e do Progress Check, para **todos** os alunos. Só produz efeito se `settings.EXAM_GUARD_TOGGLE_ALLOWED` for `True`: o valor na base de dados não chega. |
| `progress_check_unlocked` | Abre o Progress Check em unidades ainda não disponíveis no percurso; as sessões assim abertas ficam com `ProgressCheckSession.demo = True` e não contam para o progresso. |
