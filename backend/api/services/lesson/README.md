Serviços das lições: o motor das lições (`script/`) e o contexto de um step para abrir a página (`lesson_content.py`, `lesson_context_get`). Steps: lesson_intro, vocabulary, grammar_in_context, reading, listening, speaking, writing.

Todos os steps são guiões do motor das lições; o `load_lessons` recusa os que não são.

## `script/` — steps com guião

O código conduz, o modelo fala. Um step com `"engine": 2` é um guião de blocos (`say`, `picture`, `card`, `exercise`, `open`, `recording`, `spoken`, `writing`, `summary`).

- `script_format.py` — formato do guião; validação e resolução no `load_lessons` (os cartões recebem a secção da ficha, os exercícios `.txt` do Practice são lidos pelo mesmo parser).
- `sheets.py` — formato e validação das fichas de conteúdo.
- `engine.py` — máquina de estados pura: começar, continuar, corrigir (com `bank_grading`), responder a um momento aberto, perguntar; resumo contado pelo código.
- `open_checks.py` e `countries.py` — o que o código confere nos momentos abertos (país, lista de países — com `exclude` para os que não contam, como os de uma imagem —, nacionalidade, frase — com `people`, a nacionalidade certa de cada pessoa conhecida —, expressão obrigatória; `praise` troca a fala de elogio, ex.: "Good guess!" num palpite), com os nomes em português e espanhol.
- `speech.py` — as falas do modelo: reacção e resposta a uma pergunta (prompts curtos, recurso fixo), e a fala do bot na parte oral e o feedback do texto (pelos serviços do Practice).
- `service.py` — o turno: o motor corre fora de qualquer transacção (pode esperar pelo modelo) e a gravação é optimista, com a versão do estado (`rev`) conferida sob `select_for_update`; 409 se outro pedido gravou entretanto. Um step concluído não se altera: só se lê.
- `completion.py` — a conclusão de um step, decidida pelo servidor no fim do guião, na transacção do `service.py`: o step no progresso com o relatório (`summary_report`), o step actual a avançar e as tentativas para o Practice. O browser não marca steps.
- `derived.py` — o que o modal "Conteúdo da lição" do roadmap lê de um guião (`step_content_sections`; as secções que vêm de uma ficha levam `ref`, para o *Guardar*).

## Regras do motor

- Não há bloco de auto-avaliação nem acção de classificação.
- O exercício feito guarda `answers` e `grade` no evento, que fica à vista, só
  de leitura.
- O resumo vai em dados (`report`, `engine.summary_report`); é o browser que
  escreve as frases.
- As falas depois das respostas abertas são fixas
  (`open_checks.CheckResult.praise`). O modelo só responde a perguntas livres
  (`speech.ModelSpeaker.answer`, com os cartões do step como fonte e sem fazer
  perguntas), e o motor junta a frase de regresso à tarefa.
- Os eventos de uma pergunta livre vêm com `aside: true`: conversa ao lado da
  tarefa.
- Eventos `moderation` e `hint` vêm de `services/moderation/`.
- `derived.step_content_sections` produz o conteúdo do modal de material de
  estudo.
