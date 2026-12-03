# `api/views/user/`

| Ficheiro | Rotas |
|---|---|
| `progress.py` | `GET /api/progress/`, `POST /api/progress/init/`, `PATCH /api/progress/update/`, `POST /api/progress/resource-seen/`, `POST /api/progress/study-ping/`, `GET /api/profile/metrics/`. |
| `vocabulary.py` | `POST /api/vocabulary/add/`, `GET /api/vocabulary/bank/`, `DELETE /api/vocabulary/<id>/`, `GET /api/dictionary/random-word/`. |
| `audio_recordings.py` | `POST /api/recordings/save/`, `GET /api/recordings/`, `POST /api/recordings/delete/`, `GET /api/recordings/<id>/clarity/`, `GET /api/recordings/reading/<id>/play/`. |
| `interests.py` | `GET /api/interests/`. |

Notas:

- `PATCH /api/progress/update/` só actualiza a voz do bot. Os steps e as
  unidades são concluídos pelo servidor: o step no fim do guião, a unidade
  quando o Progress Check é aprovado.
- `POST /api/progress/study-ping/` é o relógio de estudo: o browser envia de 30
  em 30 segundos, e cada envio soma no máximo o tempo real decorrido desde o
  anterior, o que impede contar a dobrar com dois separadores abertos.
- `GET /api/dictionary/random-word/` devolve a palavra do dia, igual para todos
  os alunos do mesmo nível e variante nesse dia. `?refresh=true` só tem efeito
  com a feature flag `word_of_the_day_manual_refresh` ligada.
- `GET /api/recordings/<id>/clarity/` devolve `{"clear": true | false | null}` —
  "percebi-te", "diz outra vez" ou "não sei". **Nunca uma nota**: os limiares
  não estão calibrados e a heurística não distingue sotaque de erro.
- As gravações de leitura são decifradas na altura de tocar
  (`core/audio_encryption.py`).
