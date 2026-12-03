# `api/selectors/system/`

`feature_flags.py` — `get_feature_flags()`, os flags devolvidos ao frontend.

Lê `FeatureFlag` (criando as linhas em falta com os valores por omissão) e
aplica o estado efectivo de cada um: ligado **e** dentro do prazo
(`FeatureFlag.is_active()`).

`exam_guard_disabled` tem um reforço próprio: só é devolvido como ligado se
`settings.EXAM_GUARD_TOGGLE_ALLOWED` for `True`. Ter `enabled = True` na base de
dados não chega — a variável de ambiente não deve existir em produção.
