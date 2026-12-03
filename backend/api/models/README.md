# `api/models/`

Modelos de dados, por domínio. `__init__.py` re-exporta todos, para o resto da
app escrever `from ..models import X` sem conhecer a pasta.

| Pasta / ficheiro | Modelos |
|---|---|
| `base.py` | `BaseModel` (`created_at` + `updated_at`) e `CreatedAtModel` (só `created_at`), abstractos. |
| `fields.py` | `EncryptedCharField`: encriptado na base de dados, em claro para o código. Uma coluna assim não serve para filtros. |
| `account/` | `PasswordResetToken`, `EmailVerificationToken` — uso único, 30 minutos e 24 horas. |
| `chat/` | `FreeTalkModeration` — avisos e bloqueio das conversas da conta (nome herdado de quando só havia free talk), uma linha por conta. |
| `curriculum/` | `CurriculumLevel`, `CurriculumUnit` — a espinha do roadmap; `WordOfTheDayEntry` — a palavra do dia, uma por (data, nível, variante). |
| `exam/` | `ExamExercise` (banco), `Exam` + `ExamManager` (sorteio por módulo), `ExamSession` (a tentativa) e a escala de pontuação. |
| `lesson/` | `LessonStepContent` (guião), `LessonStepSession` (estado do aluno no step), `ReferenceSheet` (fichas por unidade e skill). |
| `placement/` | `PlacementQuestion` (com os parâmetros IRT) e `PlacementAttempt` (registo agregado, sem utilizador). |
| `practice/` | `PracticeExercise` — banco do Practice; `EXERCISE_TYPE_CHOICES` documenta a forma de `content` de cada tipo. |
| `progress_check/` | `ProgressCheckExercise`, `ProgressCheckExam` + manager, `ProgressCheckSession`. |
| `system/` | `FeatureFlag` — flags editáveis no admin, com prazo opcional. |
| `user/` | `UserProfile`, `UserProgress`, `VocabularyEntry`, `LearningAttempt`, `AudioRecording`, `SavedSection`, `StudyDay`, `Interest`, `WordBankEntry`. |

## Convenções

- Registos ligados a conteúdo guardam também o código em texto (`unit_code`)
  ao lado da chave estrangeira, que é `SET_NULL`: apagar a unidade não apaga o
  histórico do aluno.
- As notas por componente são percentagens em `[0, 100]`, com `CheckConstraint`
  a garanti-lo na base de dados, e ficam a `NULL` enquanto não forem avaliadas.
- As sessões de avaliação (`ExamSession`, `ProgressCheckSession`) têm um estado
  `technical_failure`, marcado no admin, que não conta para o período de espera.
