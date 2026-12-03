# `api/selectors/exam/`

`exam.py` — leitura do exame de nível e do histórico de avaliações.

## Constantes partilhadas com o frontend

- `MODULE_EXAM_FIELD` — o campo de `ExamSession` que liga cada módulo ao `Exam`
  gerado para a sessão.
- `MODULE_DURATIONS` — duração de cada módulo, em minutos, por nível. **Tem de
  ficar igual a `MODULE_DURATIONS` em `frontend/src/lib/examDurations.ts`**:
  qualquer alteração feita aqui tem de ser feita lá.

## Funções

| Função | O que faz |
|---|---|
| `exam_session_get` | Sessão por id e aluno, com filtro opcional de estado. |
| `exam_recent_session_get` | A sessão mais recente do nível nos últimos sete dias, para o período de espera. Sessões em `technical_failure` não contam. |
| `exam_module_info_get` | Duração e número de partes de um módulo, para a mensagem de regras. Não cria sessão nem consulta o período de espera. |
| `exam_levels_available` | Os níveis que têm exame nesta variante. |
| `exam_exclude_numbers_build` | As opções já vistas pelo aluno, para o sorteio não as repetir. |
| `exam_history_get` | Histórico de exames concluídos, com as notas por componente, a pontuação na escala e o feedback por módulo. |
| `progress_check_history_get` | Histórico de Progress Checks concluídos, com o título da unidade e a marca `demo`. |
