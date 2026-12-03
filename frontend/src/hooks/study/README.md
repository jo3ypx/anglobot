# `hooks/study/`

O relógio que conta o tempo de estudo do aluno.

- **`studyClockScope.ts`** — diz se a rota actual é uma página de estudo, e
  guarda os pedidos de componentes que seguram o relógio fora dessas rotas.
- **`useStudyClock.ts`** — liga o relógio às interacções do aluno, ao áudio a
  tocar e à visibilidade da página, e envia o tempo contado ao servidor de 30
  em 30 segundos e ao sair.
