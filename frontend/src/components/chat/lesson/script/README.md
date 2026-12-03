# `components/chat/lesson/script/`

A conversa de um step de lição com guião. Os eventos vêm do servidor
(`hooks/chat/lesson/useScriptLesson.ts`) e são desenhados aqui; o motor e o
estado do step vivem no backend.

## Ficheiros

- **`ScriptLessonView.tsx`** — a conversa em si: as falas do bot e do aluno em
  bolhas normais do chat, os cartões de ensino, os exercícios e o resumo final.
- **`AsideConversation.tsx`** — a conversa ao lado da tarefa: as perguntas
  livres do aluno e as respostas do bot. Só aparece quando o aluno pergunta,
  para a tarefa ficar no seu sítio. Tem duas formas conforme o espaço.
- **`RecordingBlock.tsx`** — a gravação do aluno a ler um texto em voz alta.
  Faz três coisas e mais nenhuma: gravar, ouvir a tentativa e guardar ou
  repetir. Ouvir as guardadas, analisar a pronúncia e apagar são da tabela.
- **`ScriptNotices.tsx`** — os dois avisos da app numa conversa, sempre na
  língua da interface: o de linguagem ofensiva e o de resposta noutra língua.
