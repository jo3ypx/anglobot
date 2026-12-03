# `api/services/user/`

Escrita do percurso e do conteúdo pessoal do aluno.

| Ficheiro | O que faz |
|---|---|
| `user_progress.py` | O progresso de cada variante: `progress_init` (no onboarding), `progress_update` (voz do bot e aprovação do Progress Check), `record_daily_activity` (sequência de dias, no dia local) e `resource_mark_seen`. |
| `study_time.py` | O relógio de estudo: soma o tempo confirmado ao progresso e ao `StudyDay` do dia local, e guarda o fuso do browser no perfil. |
| `learning_attempts.py` | As tentativas: a 1.ª de cada exercício do banco (`attempt_record`) e as de um step de lição concluído (`lesson_attempts_record`). |
| `audio_recordings.py` | Guardar, listar, apagar e reproduzir gravações, e a análise de inteligibilidade a pedido. |
| `vocabulary.py` | Guardar e retirar palavras da Word of the Day. |

## Quem conclui os steps

O motor das lições (`services/lesson/script/completion.py`), não este pacote. O
`progress_update` só actualiza a voz do bot e o resultado do Progress Check.

`progress_init` pode repetir-se durante o onboarding; depois disso só cria uma
variante que ainda não exista, no nível da outra, e devolve 409
`progress_already_exists` para uma já começada.

## Relógio de estudo

Cada envio soma no máximo o tempo real decorrido desde o envio anterior, e no
máximo 5 minutos. É o que impede contar a dobrar com dois separadores abertos.

## Gravações

As de leitura são encriptadas em repouso (`core/audio_encryption.py`) e
decifradas na altura de tocar. O limite de gravações é contado por
`exercise_key`, para dois exercícios orais da mesma unidade não se despejarem
um ao outro.

A análise de inteligibilidade é feita **a pedido**, gravação a gravação, e não
no fecho de um exercício: o Whisper leva segundos e o aluno ficaria à espera.
Devolve `{"clear": true | false | null}` — nunca uma nota.
