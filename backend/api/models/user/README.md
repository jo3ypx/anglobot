# `api/models/user/`

Perfil, percurso e conteúdo pessoal do aluno.

| Ficheiro | Modelos |
|---|---|
| `user.py` | `UserProfile` — preferências e segurança da conta: avatar, língua, interesses, variante activa, fuso horário do browser, verificação de email, termos, 2FA (segredo TOTP encriptado, códigos de recuperação em hash, contador de falhas por conta) e `sessions_valid_from`, o corte de sessões. `UserProgress` — o percurso, uma linha por (aluno, variante). |
| `learning.py` | `VocabularyEntry` (palavras guardadas), `LearningAttempt` (tentativas do banco do Practice), `AudioRecording` (gravações), `SavedSection` (secções de fichas guardadas, por referência e não por cópia), `StudyDay` (tempo de estudo por dia local). |
| `interest.py` | `Interest` — os interesses seleccionáveis no onboarding. |
| `wordbank.py` | `WordBankEntry` — banco de palavras por nível e variante, de onde a palavra do dia é escolhida. |

## `UserProgress` — dois níveis, dois papéis

- `placement_level`: o resultado do teste de nivelamento, escrito uma vez em
  `progress_init` e nunca mais alterado.
- `current_roadmap_level`: o nível mais alto já desbloqueado, que sobe quando o
  aluno termina um nível. É o que o roadmap usa para decidir até onde mostrar.

As conclusões estão em pares: `completed_units` / `completed_steps` são listas
de strings, e `completed_units_log` / `completed_steps_log` registam os mesmos
eventos com data.

## Gravações

`AudioRecording.exercise_key` é a chave por que o limite de gravações é contado
(`bank:<id>` no Practice, `<step>:<unidade>` numa lição), para dois exercícios
orais da mesma unidade não se despejarem um ao outro. `step` separa a origem: as
gravações das lições não aparecem no Practice.

Só as gravações de leitura são encriptadas em repouso
(`core/audio_encryption.py`). O áudio dos exames e dos Progress Checks não passa
por este modelo.
