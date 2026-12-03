# `i18n/chat/`

As chaves do ecrã de chat, partilhado pelo teste de proficiência inicial, pelas lições,
pelo free talk, pelo exame, pelo Progress Check e pela aula de exercícios do
Practice.

- **`chat.ts`** — a caixa de texto, o botão de dica, a gravação por voz, os
  botões de cada mensagem (ler em voz alta, leitura lenta, tradução) e o aviso
  de recarregar a página.
- **`header.ts`** — os títulos do cabeçalho do chat.
- **`ready_options.ts`** — os rótulos dos botões de arranque. As respostas do
  bot a esses botões ficam em inglês, no
  `hooks/chat/readyOptionMessages.ts`.
- **`exit_modals.ts`** — o modal de saída: título, texto e botão de
  confirmação, um conjunto por modo.

## Subpastas

- **`assessment/`** — o teste de proficiência inicial, o exame de nível e o Progress
  Check.
- **`lesson/`** — a lição em curso e os steps com guião.
- **`free_talk/`** — a conversa livre.
