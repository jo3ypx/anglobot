# `api/views/progress_check/`

`progress_check.py` — o teste de fim de unidade:

`POST /api/progress-check/{start,abandon,answers,score-module,complete}/`,
`POST /api/progress-check/speaking/transcribe/` e
`GET /api/progress-check/{module-info,availability}/`.

São os mesmos endpoints do exame de nível, com duas diferenças: a sessão é
identificada pela unidade (`unit_code`) em vez do nível, e o período de espera
entre tentativas é de 2 dias e não de 7.

`GET /api/progress-check/availability/` diz se o aluno pode começar, e indica o
período de espera em curso quando o houver. Uma sessão aberta com a feature flag
`progress_check_unlocked` numa unidade indisponível fica marcada como
demonstração e não avança o percurso, mesmo quando aprovada.

O histórico está em `views/exam/assessment.py`
(`GET /api/progress-check/history/`).
