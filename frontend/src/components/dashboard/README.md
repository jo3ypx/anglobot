# `components/dashboard/`

Componentes do dashboard fora das páginas (`pages/dashboard/`): barra lateral, cabeçalhos, feedback, perfil, roadmap e o banco de exercícios do Practice.

## Ficheiros

- **`FeedbackPanel.tsx`** — Painel de feedback por módulo (pontos fortes e fracos), mostrado no cartão do teste e no perfil.
- **`PageHeader.tsx`** — Cabeçalho de página do dashboard (título, subtítulo e descrição).
- **`Sidebar.tsx`** — Barra lateral de navegação do dashboard.

## Pastas

- **`practice/bank/`** — Um exercício do banco do Practice na aula de exercícios (`components/chat/practice/PracticeLessonItem.tsx`):
  - `PracticeExerciseBlock.tsx` — enunciado, material de apoio, perguntas do tipo, correcção e acções; escolhe o componente de cada tipo.
  - `ChoiceItems.tsx` — perguntas de escolha (frase, diálogo curto, diálogo contínuo) e o exemplo resolvido.
  - `MatchingGrid.tsx` — partes de correspondência (terminações uma vez, letras por item) e o tipo `matching`; com `eachOnce`, cada letra serve um só item, e com `exchange`, cada par aparece no fim como troca A/B.
  - `DialogueReference.tsx` — os diálogos de onde vêm as opções de um `matching` (ao lado da grelha), com as partes sublinhadas e a letra de cada uma.
  - `WrittenGapItems.tsx` — key word transformation (palavra-chave, lacuna e contador de palavras), formação de palavras (texto com a base de cada lacuna), gapped sentences (uma escrita para as três lacunas) e a parte de escrita de um listening; usa a lacuna e o marcador de `components/chat/assessment/shared/ui`.
  - `StatementTable.tsx` — a tabela do `statement_choice`.
  - `TypedItems.tsx` — caixa de palavras (com balões e letras na lacuna), caixa de verbos, ordenar palavras, letras trocadas, frases a corrigir, inserir uma palavra, forma do verbo (com mini-diálogos em cartões numerados).
  - `ExcerptOrderItem.tsx` — excertos ou falas a ordenar, com a conversa e os falantes no fim.
  - `WordBox.tsx` — a caixa partilhada pelos tipos com caixa (presa ao topo, ou no sítio numa parte de caixa de um listening).
  - `SpeechBubble.tsx`, `LetterCard.tsx`, `FactFile.tsx` (`FactFile` e `ProfileCard`) — balão de fala, carta (e artigo com parágrafos numerados) e ficha pessoal com o perfil, desenhados como no livro.
  - `GuidedWritingItem.tsx` — o writing guiado, com o feedback e a reescrita; com um post de fórum, o aluno responde num comentário; o excerto a que a tarefa responde fica num cartão de citação.
  - `ForumPost.tsx` — `ForumPost` (post de fórum como no livro, com a secção de comentários) e `ForumComment` (comentário publicado).
  - `SpokenRoleplayItem.tsx` — a parte oral por fases.
  - `SpokenLongTurnItem.tsx` — o long turn do C2: o cartão, o relógio-guia, as fases com o bot e o resumo do servidor com a resposta possível.
  - `PracticeAudioPlayer.tsx`, `ItemFeedback.tsx`, `renderGapStem.tsx` — leitor com limite de reproduções, correcção de uma pergunta e frase com lacunas.
  - `itemProps.ts` — as props que os componentes de perguntas recebem (`BankItemsProps`), escritas uma vez só porque quem as passa é sempre o `PracticeExerciseBlock`.
  Todo o texto do exercício passa por `renderBold` (`components/chat/assessment/utils/markdown.tsx`): o itálico, o negrito e o sublinhado do livro vêm nas fixtures em markdown (`*…*`, `**…**`, `__…__`).
- **`practice/`** — `PracticePageModals.tsx` (os modais de entrada e de saída das páginas dos cartões do Practice) e, em `practice/word/`, a entrada de uma palavra e os modais das palavras guardadas (ver `practice/word/README.md`).
- **`profile/`** — Secções do perfil (`CompletedLessonsSection.tsx`, `ExamHistorySection.tsx`, `ProgressCheckHistorySection.tsx`, `InfoTile.tsx`) e, em `settings/`, o modal de definições (`ProfileSettingsModal.tsx`) com uma secção por definição (nome, língua, voz, password, 2FA, terminar sessões, exportar dados, apagar conta) e as peças partilhadas (`SettingsSection.tsx`, `PasswordField.tsx`, `SettingsErrorRow.tsx`, `SettingsSuccessRow.tsx`, `SessionEndedNotice.tsx`). A lógica vive em `hooks/dashboard/profile/settings/`.
- **`roadmap/`** — Caminho das lições, cartões dos steps, do Progress Check e do exame, e os modais do roadmap (ver `roadmap/README.md`).
- **`sidebar/`** — Modais abertos pela barra lateral: reporte de erro, logout e troca de variante.
