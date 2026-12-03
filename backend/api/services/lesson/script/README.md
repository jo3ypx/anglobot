# `api/services/lesson/script/`

O motor das lições. **O código conduz, o modelo fala.**

Um step é um guião (`<step>.json` com `"engine": 2`) de blocos: `say`,
`picture`, `card`, `exercise`, `open`, `recording`, `spoken`, `writing`, `summary`.

| Ficheiro | O que faz |
|---|---|
| `script_format.py` | Formato do guião e a sua validação, feita no `load_lessons`. |
| `sheets.py` | Formato e validação das fichas de conteúdo. |
| `engine.py` | Máquina de estados: avançar, corrigir, responder a um momento aberto, perguntar, e o resumo contado pelo código. |
| `open_checks.py` | O que o código confere nos momentos abertos. |
| `countries.py` | Lista de países, com gentílicos e as grafias em português e espanhol. |
| `above_level.py` | Marcadores acima do nível do aluno. |
| `speech.py` | As falas pedidas ao modelo: reacção, resposta a uma pergunta livre e fala na parte oral. |
| `service.py` | O turno: corre o motor, grava o estado e trata da concorrência. |
| `completion.py` | A conclusão do step, decidida pelo servidor. |
| `derived.py` | O conteúdo do modal de material de estudo. |

## Estado e concorrência

O estado vive em `LessonStepSession.state` e **só este pacote o altera**. O
motor corre fora de qualquer transacção, porque pode esperar pelo modelo; a
gravação é optimista, com a versão do estado (`rev`) conferida sob
`select_for_update`. Um pedido que chegue depois de outro ter gravado recebe
409.

Um step concluído não se altera: só se lê.

## Quem conclui o step

O servidor, no turno em que o motor chega ao fim do guião, na mesma transacção
que grava a sessão (`completion.py`). O browser não marca steps.

Numa unidade só de introdução, é a introdução que conclui a unidade, porque não
há Progress Check para o fazer.

## Momentos abertos

`open_checks.py` decide sem modelo: país, lista de países, nacionalidade, frase
com uma expressão obrigatória. Um `contains` **nunca recusa** uma resposta — o
`any` serve para reconhecer o alvo, não para barrar. Ao fim de `MAX_ATTEMPTS` o
momento segue em frente mesmo sem o facto.

Uma mensagem que seja só uma pergunta curta conta como pergunta ao bot e não
como resposta ao momento.

O guião tem as respostas e **nunca vai para o browser**.
