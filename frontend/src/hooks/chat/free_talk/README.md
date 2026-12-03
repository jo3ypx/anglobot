# `hooks/chat/free_talk/`

A conversa livre: o único modo em que o aluno escreve o que quer e o modelo
responde sem guião.

- **`useFreeTalk.ts`** — as duas tiras do modo (sugestões de resposta e temas) e
  o bloqueio da conversa. As sugestões vêm de
  `POST /api/chat/free-talk/suggested-replies/` e ficam no tema quando a conversa
  foi aberta a partir de conteúdo guardado; os temas vêm de
  `/api/chat/free-talk/topics/` e, se o pedido falhar, há quatro temas de
  reserva. O bloqueio é decidido no servidor, que responde 403 com a hora do
  fim; uma marca de bloqueio numa resposta do modelo também conta.
- **`useFreeTalkConversation.ts`** — liga essas tiras ao resto do chat: examina
  cada resposta nova do bot à procura da marca de bloqueio, fecha as tiras a
  cada resposta, abre o modal de saída quando a conversa fica bloqueada e trata
  a escolha de uma sugestão ou de um tema, que vão parar à caixa de texto.
