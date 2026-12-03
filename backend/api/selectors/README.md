# `api/selectors/`

Leitura: consultas à base de dados e a montagem dos dados que as views
devolvem. Nenhuma função aqui escreve.

| Pasta / ficheiro | O que lê |
|---|---|
| `account/` | Procura de contas por email e por id, username ocupado, e a montagem do perfil devolvido pelos endpoints de conta. |
| `analytics.py` | KPIs agregados do painel do admin: utilizadores, distribuição de níveis, aprovação no exame, pontos de bloqueio, desempenho por componente, estatísticas do motor IRT, cobertura de conteúdo, actividade nas lições, moderação, estudo, funil, Practice e desistências. |
| `analytics_rules.py` | As regras de cálculo do painel em funções puras, sem base de dados nem Django, testadas à parte. |
| `chat/` | Interesses do aluno para o contexto da conversa. |
| `curriculum/` | Roadmap, detalhe de unidade, unidade em construção e unidade só de introdução. |
| `exam/` | Sessões de exame, período de espera, duração e número de partes de um módulo, níveis com exame, e o histórico de exames e de Progress Checks do perfil. |
| `lesson/` | Conteúdo de um step concluído para o modal de material de estudo. |
| `placement/` | Perguntas activas do teste de nivelamento. |
| `practice/` | Escolha do exercício seguinte do banco, unidades desbloqueadas, sugestões, temas e fichas de referência. |
| `progress_check/` | Sessões, período de espera, pesos por módulo (`PROGRESS_CHECK_MODULE_WEIGHTS` e os ajustes por nível) e o limiar de aprovação. |
| `system/` | Leitura dos feature flags, com o reforço de `EXAM_GUARD_TOGGLE_ALLOWED`. |
| `user/` | Progresso, lições concluídas, sequência de dias, total de palavras, gravações e interesses. |

## Convenções

- Argumentos só por nome (`*`), como no resto do projecto.
- O que é devolvido ao browser não leva respostas nem material de correcção: é
  aqui que essas chaves são retiradas do `content` dos exercícios.
- Constantes partilhadas com o frontend (`MODULE_DURATIONS` em `exam/exam.py`)
  têm de ser alteradas nos dois lados.
