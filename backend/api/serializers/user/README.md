# `api/serializers/user/`

Corpos dos endpoints do aluno.

| Ficheiro | Serializers |
|---|---|
| `progress.py` | `InitUserProgressSerializer`, `UpdateUserProgressSerializer`, `MarkResourceSeenSerializer`, `StudyPingSerializer`. |
| `audio_recordings.py` | `SaveRecordingSerializer`, `DeleteRecordingSerializer`. |
| `vocabulary.py` | `AddVocabularyWordSerializer`. |

Notas:

- `UpdateUserProgressSerializer` só aceita a voz do bot. Os steps e as unidades
  **não se marcam por aqui**: o servidor conclui o step no fim do guião
  (`services/lesson/script/completion.py`) e a unidade quando o Progress Check é
  aprovado. Campos não declarados são ignorados.
- `StudyPingSerializer` aceita no máximo 3600 segundos por envio, mais o fuso do
  browser.
- `SaveRecordingSerializer`: o ficheiro vem em `request.FILES`. `keep=True`
  acrescenta a leitura às guardadas; com `False`, substitui a da unidade. Um
  valor não numérico em `duration` faz o pedido falhar com 400.
- `DeleteRecordingSerializer` tem `recording_id` opcional porque a view também o
  aceita nos parâmetros da query (num `DELETE` sem corpo).
