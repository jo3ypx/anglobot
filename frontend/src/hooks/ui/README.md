# `hooks/ui/`

Comportamento de interface sem dados do servidor.

- **`useModalTransition.ts`** — Entrada e saída animadas dos modais, com o fecho adiado até a animação acabar. Usado pelo `Modal` partilhado e pelos modais com layout próprio.
- **`useDialogFocus.ts`** — o foco de um diálogo desenhado à mão: leva o foco
  para dentro do contentor, prende-o lá enquanto estiver activo, fecha com Esc
  e devolve o foco a quem o tinha antes.
