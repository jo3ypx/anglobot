# `api/services/exam/`

`exam.py` — o exame de nível de ponta a ponta.

| Função | O que faz |
|---|---|
| `exam_start` | Inicia ou retoma a sessão e devolve os exercícios do módulo. |
| `exam_score_module` | Corrige um módulo no servidor. |
| `exam_submit_speaking` | Recebe e avalia o módulo de Speaking. |
| `exam_transcribe_speaking_answer` | Transcreve e guarda o áudio de uma resposta oral, encriptado. |
| `exam_save_answers` | Grava respostas parciais e a posição actual. |
| `exam_abandon` | Fecha a sessão como abandonada. |
| `exam_complete` | Calcula a percentagem, a pontuação na escala e o nível certificado. |
| `exam_submit_module_score` | Endpoint antigo; recusa sempre. |

## O servidor é que pontua

`exam_submit_module_score` não aceita nenhum módulo e devolve sempre 400.
Aceitar uma nota enviada pelo cliente permitiria sobrepor a nota real.

`exam_score_module` devolve o resultado de cada pergunta **sem as respostas
certas**: o exame ainda decorre e o corpo da resposta é visível no browser.

## Componentes de Reading & Use of English

O módulo dá duas notas, conforme o tipo de cada exercício
(`READING_EXERCISE_TYPES` e `USE_OF_ENGLISH_EXERCISE_TYPES`).

`READING_NO_SEPARATE_USE_OF_ENGLISH_LEVELS` = `{"A1", "A2", "B1"}` são os níveis
sem Use of English separado: aí o módulo dá uma nota só e
`use_of_english_score` fica a `NULL`.

**Esta lista tem de concordar com os ramos de `ExamSession.is_fully_scored()` e
`ExamSession.percentage()`** (`models/exam/session.py`), que definem os mesmos
níveis como sendo de quatro componentes. É a mesma regra escrita em dois
sítios, porque o modelo não pode importar dos serviços: alterar um obriga a
alterar o outro.

## Transacções e repetições

`exam_start` corre numa transacção: se a geração do exame falhar, a sessão
criada é desfeita, para o aluno não ficar em período de espera sem ter feito o
exame. Um início repetido pouco depois de outro com sucesso reaproveita a
sessão e o exame já gerados.
