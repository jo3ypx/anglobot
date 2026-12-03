# `hooks/chat/lesson/`

Os steps de uma unidade do roadmap. O servidor é que conduz a lição: o browser
envia a acção do aluno e desenha os eventos que voltam.

- **`useScriptLesson.ts`** — o estado de um step com guião contra
  `POST /api/lesson/script/`: os eventos da conversa e o momento do step tal como
  o servidor os guarda. Abre com `begin`, que recomeça um step por concluir e
  devolve a conversa gravada de um step já concluído, só de leitura; num 409
  recarrega o estado sem recomeçar. A correcção dos exercícios, a parte oral e o
  comentário ao texto do aluno passam por aqui e recebem de volta o evento
  actualizado.
- **`useAsideConversation.ts`** — as perguntas livres feitas a meio de uma
  tarefa, reunidas numa conversa ao lado. O `useAsideToggle` que exporta serve
  também a aula de exercícios do Practice.
- **`lessonSteps.ts`** — funções puras sobre a ordem dos steps: os steps de uma
  unidade, os que estão concluídos, o estado de cada um na barra de progresso e
  qual é o step seguinte.
- **`useLessonCompletion.ts`** — os steps da unidade e os já concluídos, e a
  conclusão do step no servidor, que é o que desbloqueia o Practice e abre o
  modal com o que vem a seguir.
- **`useReadingRecording.ts`** — a gravação do aluno a ler o texto do Reading,
  para ouvir depois e sem avaliação. Liga o controlador `lib/readingRecorder.ts`
  ao React, ao `MediaRecorder` e aos endpoints de gravações; a reprodução faz um
  pedido autenticado e toca um Object URL, porque o áudio é guardado encriptado.
