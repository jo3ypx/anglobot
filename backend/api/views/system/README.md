# `api/views/system/`

`feature_flags.py` — `GET /api/feature-flags/`: o estado efectivo de cada flag,
lido por `selectors/system/feature_flags.py:get_feature_flags`.

Um flag só conta como ligado se estiver activo **e** dentro do prazo
(`FeatureFlag.enabled_until`). O `exam_guard_disabled` e os flags que passam por
cima da ordem do percurso exigem ainda `settings.EXAM_GUARD_TOGGLE_ALLOWED`:
ligá-los no admin não chega.
