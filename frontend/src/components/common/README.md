# `components/common/`

Peças de interface sem conhecimento do domínio, usadas em toda a app.

## Ficheiros

- **`Modal.tsx`** — o modal partilhado, desenhado num portal: animação de
  entrada e saída, foco preso no diálogo e reposto ao fechar, Escape e clique
  fora opcionais, botão de voltar do browser bloqueado enquanto está aberto, e
  estado de carregamento.
- **`AlertModal.tsx`** — modal de aviso com ícone, título e texto, que só fecha
  por acção do utilizador. Traz um botão de confirmação, que pode ser
  substituído ou escondido, e aceita um segundo botão.
- **`MeshBackground.tsx`** — o fundo da app: quatro manchas de cor desfocadas
  sobre azul escuro, com o conteúdo por cima.
- **`PageBorderFrame.tsx`** — a moldura de página, com a mesma borda do chat, à
  volta do ecrã inteiro.
- **`FlagIcon.tsx`** — uma bandeira de país do pacote `flag-icons`, servida com
  a app e não por uma CDN.
- **`UserAvatar.tsx`** — a fotografia do utilizador ou, sem fotografia, as
  iniciais do nome; sem nome nem username, um ícone genérico.
- **`FieldRequirements.tsx`** — a ajuda dos campos de formulário: a lista de
  regras que ficam verdes à medida que são cumpridas, e a linha de ajuda por
  baixo do campo, que passa a vermelho com um erro.
- **`DocumentTitle.tsx`** — o título do separador do browser, traduzido e a
  seguir a página actual, e o link de saltar para o conteúdo.
- **`LiveAnnouncer.tsx`** — a região viva que anuncia ao leitor de ecrã só as
  falas novas do bot, uma vez cada.

## `reference/`

As fichas de estudo e o que as rodeia, partilhados pela lição, pelo Practice e
pelo modal de conteúdo de um step do roadmap.
