# `api/models/exam/`

Exame de nível (A1 a C2, formato adaptado do Cambridge).

- `level_exam.py` — `ExamExercise` (banco, uma linha por
  nível/variante/módulo/exercício/opção), `ExamManager.generate()` (sorteia uma
  opção por parte, evitando as já vistas e a da tentativa imediatamente
  anterior) e `Exam` (o conjunto sorteado para um módulo de uma sessão).
- `session.py` — `ExamSession` (a tentativa: notas por componente, feedback,
  estado, resultado) e a escala de pontuação.

## Escala e certificação (`session.py`)

`LEVEL_SCALE_WINDOWS` é a única tabela a alterar para mudar a escala: dá a
janela `(mínimo, máximo)` de cada nível, seguindo os intervalos publicados da
Cambridge English Scale. `to_cambridge_scale()` mapeia a percentagem na janela
do **nível tentado**; `determine_certified_level()` decide a partir daí:

| Pontuação na escala | Resultado |
|---|---|
| ≥ mínimo da janela + 20 | Certifica o nível tentado |
| Entre o mínimo e esse valor | Certifica o nível imediatamente anterior (nunca mais do que um abaixo) |
| Abaixo da janela | Não certifica nenhum nível |

## Componentes

`ExamSession` tem cinco notas, mas nem todos os níveis usam as cinco:

| Níveis | Componentes | Pesos |
|---|---|---|
| A1, A2 | Reading+Writing (um só), Listening, Speaking | 50 / 25 / 25 |
| B1 | Reading, Writing, Listening, Speaking | 25 cada |
| B2 a C2 | Os cinco, com Use of English separado | 20 cada |

A lista de níveis sem Use of English está escrita em dois sítios que têm de
concordar: `READING_NO_SEPARATE_USE_OF_ENGLISH_LEVELS`
(`services/exam/exam.py`), que decide onde `use_of_english_score` fica a `NULL`,
e os ramos de `is_fully_scored()` e `percentage()` neste ficheiro. O modelo não
pode importar dos serviços, daí a duplicação.
