# `components/dashboard/profile/`

As secções da página de Perfil. A página em si (`pages/dashboard/Profile.tsx`)
junta o cabeçalho do aluno com estas secções; os dados vêm dos hooks em
`hooks/dashboard/profile/`.

## Ficheiros

- **`InfoTile.tsx`** — um cartão de indicador com o ⓘ: carregar nele troca o
  conteúdo do cartão pela explicação do número, no mesmo sítio. As duas faces
  estão sempre no DOM, sobrepostas, para o cartão não saltar de altura.
- **`CompletedLessonsSection.tsx`** — *Lições concluídas*: uma caixa por
  unidade e, dentro dela, uma linha por lição, com a data e o relatório que o
  aluno viu no fim do step. Um step sem relatório aparece só com o nome.
- **`ExamHistorySection.tsx`** — *Exames de Nível*.
- **`ProgressCheckHistorySection.tsx`** — *Progress Checks*. É separado do
  anterior porque os campos de feedback são diferentes: aqui o Reading & Use of
  English vem num só campo, e no exame vem em dois.

## Pastas

- **`settings/`** — o modal de definições e as suas secções.
