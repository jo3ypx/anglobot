# Comandos de gestão

Todos os comandos correm a partir de `backend/` com `python manage.py <comando>`.
`--help` em qualquer comando mostra todas as opções.

## Repopular a base de dados do zero

```bash
python manage.py reset_db --confirm      # só com DEBUG=True
python manage.py makemigrations api      # as migrações não estão no repositório
python manage.py migrate
python manage.py load_all                # todo o conteúdo, pela ordem certa
python manage.py create_test_user_at_step --all-levels   # opcional
```

`makemigrations api` não é opcional num clone novo: a pasta
`backend/api/migrations/` está no `.gitignore` e sem ela o `migrate` trata a
app `api` como uma app sem migrações — não cria uma única tabela, e o
`load_all` falha logo a seguir. Numa árvore onde já se correu uma vez, o passo
não faz nada e não custa nada.

Não há migrações de dados: o esquema regenera-se inteiro a partir dos modelos e
o conteúdo vem todo do `load_all`.

`load_all` corre, por esta ordem: `load_interests`, `load_lessons`,
`load_exam_exercises`, `load_progress_check_exercises`,
`load_practice_exercises`, `load_placement_questions`, `load_feature_flags`
e `load_word_bank`.

Dependências que determinam esta ordem:
- `load_lessons` cria os `CurriculumLevel`/`CurriculumUnit`.
  `load_progress_check_exercises` e `load_practice_exercises` resolvem cada
  pasta `unit_<N>` para uma unidade existente e reportam erro se não a
  encontrarem. `load_exam_exercises` não depende do currículo.
- `load_interests` e `load_lessons` têm de correr antes de
  `create_test_user_*` (interesses do perfil e unidades do roadmap) e de
  `simulate_kpi_data` (unidades).
- `load_placement_questions` tem de correr antes de `simulate_placement`.
- `load_word_bank`, `load_feature_flags` e `load_placement_questions` não
  dependem de nada além das migrações.

`--skip word_bank` evita o passo mais lento.

## Carregar conteúdo (`load_*`)

| Comando | O que carrega | Opções principais |
|---|---|---|
| `load_all` | tudo, pela ordem acima | `--only`, `--skip`, `--overwrite`, `--keep-going` |
| `load_interests` | catálogo de interesses (`fixtures/onboarding/interests.json`) | — |
| `load_lessons` | `LessonStepContent` + currículo | `--level --variant --unit --dry-run --overwrite --flush` |
| `load_exam_exercises` | `ExamExercise` | `--level --variant --module --dry-run --overwrite --flush` |
| `load_progress_check_exercises` | `ProgressCheckExercise` | `--level --variant --unit --module --dry-run --overwrite --flush` |
| `load_practice_exercises` | `PracticeExercise` | `--level --variant --unit --skill --dry-run --overwrite --flush` |
| `load_placement_questions` | `PlacementQuestion` (default: `fixtures/onboarding/placement/`) | `[caminho] --deactivate-missing --dry-run` |
| `load_feature_flags` | linhas de `FeatureFlag` das flags conhecidas | `--update-descriptions` |
| `load_word_bank` | `WordBankEntry` a partir dos PDFs Oxford | `--clear --dry-run` |

Os `--flush` dos `load_*` apagam sem confirmação. Para apagar com
confirmação e filtros mais finos, usar os `flush_*`.

## Consultar (`list_*` e `audit_*`)

| Comando | Mostra |
|---|---|
| `list_curriculum` | níveis e unidades com contagem de lições / Progress Check / Practice por variante |
| `list_lessons` | matriz de steps de lição carregados por unidade e variante |
| `list_exam_exercises` | resumo ou detalhe (`--detail`) dos exercícios de exame |
| `list_progress_check_exercises` | resumo ou detalhe dos exercícios de Progress Check |
| `list_practice_exercises` | banco de Practice com número de tentativas |
| `list_placement_questions` | banco de placement por nível e skill, ou `--detail` |
| `list_exam_sessions` | sessões de exame, com cooldown (`--blocking`) |
| `list_progress_check_sessions` | sessões de Progress Check, com cooldown (`--blocking`) |
| `list_user_activity --user X` | progresso, contagens de actividade e sessões recentes de um utilizador |
| `list_users` | contas com estado de onboarding e posição no roadmap |
| `list_interests` | catálogo de interesses e quantos perfis escolheram cada um |
| `list_feature_flags` | flags com valor gravado e valor efectivo |
| `audit_exam_variety` | partes do exame com uma única opção (repetição inevitável) |
| `audit_word_bank` | contagens do word bank e amostra |

## Apagar (`flush_*`)

Todos pedem confirmação escrita (`yes`), aceitam `--dry-run` e `--confirm`.

| Comando | Apaga |
|---|---|
| `flush_exam_sessions` | sessões de exame (default: só `in_progress`; `--all` para libertar o cooldown), exames gerados e gravações |
| `flush_progress_check_sessions` | o mesmo para o Progress Check |
| `flush_user_activity --user X` | actividade de utilizadores sem apagar as contas (`--only`/`--except` por categoria) |
| `flush_exam_exercises` | `ExamExercise` (filtros até à opção) |
| `flush_progress_check_exercises` | `ProgressCheckExercise` |
| `flush_lessons` | `LessonStepContent` |
| `flush_practice_exercises` | `PracticeExercise` (`--with-attempts` apaga também a rotação) |
| `flush_placement_questions` | todo o banco de placement |
| `flush_placement_attempts` | resultados agregados de placement (incluindo os de `simulate_kpi_data`) |
| `flush_orphan_exams` | `Exam`/`ProgressCheckExam` sem sessão |
| `flush_word_bank` | todo o word bank |
| `flush_users` | todas as contas não-superuser, dados e ficheiros |
| `flush_personal_data` | tokens inválidos, logs de login antigos, JWT expirados (tarefa diária) |

### Ordem

Os comandos são independentes entre si, excepto nestes casos:

1. **Sessões antes de exercícios.** Uma sessão em curso aponta para os
   exercícios do exame que lhe foi gerado; apagá-los primeiro deixa a sessão
   sem conteúdo para pontuar (`flush_*_exercises` avisa quando isso
   acontece).

   ```bash
   python manage.py flush_exam_sessions --all
   python manage.py flush_exam_exercises --level B2
   python manage.py load_exam_exercises --level B2
   ```

   O mesmo para `flush_progress_check_sessions` → `flush_progress_check_exercises`
   → `load_progress_check_exercises`.

2. **Contas antes de exames órfãos.** `flush_users` deixa os `Exam`/
   `ProgressCheckExam` das sessões apagadas sem sessão; `flush_orphan_exams`
   só os apanha depois. Os `flush_*_sessions` já apagam os seus próprios
   exames gerados e não precisam deste passo.

   ```bash
   python manage.py flush_users
   python manage.py flush_orphan_exams --min-age-minutes 0
   ```

3. **`simulate_kpi_data --clear` não chega para limpar a simulação.** Apaga
   os utilizadores `demo_*` mas não os `PlacementAttempt`, que não têm
   utilizador associado:

   ```bash
   python manage.py simulate_kpi_data --clear --num-users 0
   python manage.py flush_placement_attempts
   python manage.py flush_orphan_exams --min-age-minutes 0
   ```

4. **Banco de placement: apagar e recarregar logo a seguir.** Um teste de
   nivelamento em curso (estado em cache durante 2 horas) guarda ids de
   perguntas; depois de `flush_placement_questions` + `load_placement_questions`
   os ids mudam e esse teste falha com "Placement question not found". Não
   é preciso para actualizar o banco: `load_placement_questions` actualiza as
   perguntas existentes sem as apagar.

5. **Conteúdo de lições e Practice.** `flush_lessons` não apaga as
   conversas dos alunos nesses steps nem `CurriculumUnit.data["steps"]`;
   para repor também o chat: `flush_user_activity --only conversations`.
   `flush_practice_exercises` sem `--with-attempts` deixa a rotação dos
   alunos na BD (inofensiva, os ids não são reutilizados).

Os `--flush` dos `load_*` apagam e recarregam no mesmo comando, pelo que
não criam o problema do ponto 4 para exercícios de exame, Progress Check,
lições ou Practice — mas criam o do ponto 1 se houver sessões em curso.

## Utilizadores de teste e simulação

| Comando | Faz |
|---|---|
| `create_test_user_at_step` | utilizador numa unidade e step concretos, ou com o nível concluído (`--complete-level`, `--all-levels`) |
| `create_test_user_from_placement` | utilizador acabado de sair do placement |
| `unlock_steps` | marca steps, a conclusão de uma unidade, uma tentativa aprovada de Progress Check (`--pass-check`) e o exame de nível (`--pass-exam`) numa conta que já existe, para testar o que vem a seguir sem passar as avaliações. `--as-done` escreve os steps como o aluno os deixa, com relatório e tentativas; `--exam-scores` e `--demo` escrevem exames que não são aprovações a 100 (`--undo` desfaz) |
| `simulate_kpi_data` | utilizadores e actividade fictícios para o dashboard de analytics |
| `simulate_placement` | simulação do algoritmo de placement com perfis sintéticos |
| `decrypt_exam_recording` | decifra gravações de Speaking para revisão |
| `reset_db` | apaga e recria a base de dados (só com `DEBUG=True`) |

Os dois `create_test_user_*` aceitam `--reset-activity` para apagar a
actividade anterior de um utilizador reaproveitado.

O `unlock_steps` é para a conta em que já se está a testar: escreve as
mesmas listas que o motor das lições e a aprovação do Progress Check
escrevem, pelas mesmas funções, por isso o que ele marca conta para a
progressão, para o Practice e para o cartão do exame de nível.

A acção `✓ Mark as passed` do admin faz menos do que parece: reescreve a
tentativa e não mexe no percurso. `unlock_steps --pass-check` faz as duas
coisas de uma vez — a tentativa aprovada no histórico e a unidade
concluída — e é reversível com `--undo`.

O mesmo vale para o exame: `✓ Mark as passed — 100%` no admin reescreve a
tentativa e não sobe ninguém de nível. `unlock_steps --pass-exam` escreve
uma sessão com 100 em todos os componentes e entrega-a ao `exam_complete`,
que é quem certifica o nível e abre o seguinte.

### Escrever o percurso como o aluno o deixa

As marcas acima chegam para destrancar o que vem a seguir, mas não enchem o
perfil: um step marcado aparece lá só com o nome, e as sugestões do Practice
não têm desempenho dele para ler. Para isolar uma parte da app e descrever o
comportamento correcto, há três opções que escrevem o estado que o aluno vê.

| Opção | O que escreve |
|---|---|
| `--as-done [--score N]` | a `LessonStepSession` com os exercícios corrigidos, o relatório do fim no `completed_steps_log` e as tentativas para o Practice — o que o perfil mostra na secção das lições concluídas e o que o modal de fim de step desenha |
| `--exam-scores MÓDULO=NOTA …` | um exame que não é uma aprovação a 100: uma reprovação, um nível certificado abaixo do tentado, uma nota rente ao limiar |
| `--demo` | um exame aberto por uma flag de demonstração: fica no histórico com o crachá e não certifica nem mexe no percurso |

```powershell
python manage.py unlock_steps --user <conta> --all-steps --as-done
python manage.py unlock_steps --user <conta> --all-steps --as-done --score 60
python manage.py unlock_steps --user <conta> --pass-exam --exam-scores reading=40 speaking=0
python manage.py unlock_steps --user <conta> --pass-exam --demo
```

Nenhuma delas copia uma regra: os exercícios passam pelo `grade_exercise` do
banco, o fecho do step pelo `completion.step_completion_record` — a função que
o motor chama quando o guião acaba — e o exame pelo `exam_complete`.

**O que nenhuma escreve é o feedback por módulo.** O texto por padrão temático
(`services/ai/engines/pattern_feedback.py`) vem do modelo, e sem o Ollama a
correr não há como o produzir: as tentativas escritas aqui ficam com o painel de
feedback vazio no perfil. É a única parte do histórico que só se vê fazendo a
prova a sério.

**E `--as-done` não escreve a conversa.** O `state["events"]` fica vazio, porque
correr o guião precisa do modelo. O relatório do fim é contado pelo código e
fica; a cópia da conversa que o aluno revê, não.
