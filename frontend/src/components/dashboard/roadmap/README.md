# `components/dashboard/roadmap/`

O mapa de progresso do dashboard: os cartões de step, de Progress Check e de
exame, os conectores entre eles, os modais que abrem a partir de um cartão, e o
blur sobre o que ainda não existe.

## Ficheiros

- **`RoadmapPath.tsx`** — o caminho inteiro de um nível: as unidades, os steps
  de cada uma, o Progress Check e o exame final. Tapa com `UnderConstruction`,
  dentro de cada nível, tudo o que vem depois da primeira unidade em
  construção, e o lugar do exame num nível que não o tem. Uma unidade só com
  Introduction não desenha cartão de Progress Check.
- **`StepCard.tsx`** — o cartão de um step, nos três estados (concluído, actual
  e bloqueado), com "Rever lição" e "Conteúdo da lição".
- **`ProgressCheckCard.tsx`** — o cartão de um Progress Check, com a duração
  estimada.
- **`FinalExamCard.tsx`** — o cartão do exame final de nível.
- **`Connector.tsx`** — o traço tracejado entre dois cartões.
- **`NotificationDot.tsx`** — o ponto sobre um botão-recurso quando há algo que
  o aluno ainda não viu. Puramente visual.
- **`UnderConstruction.tsx`** — o que ainda não existe, tapado com blur:
  cartões genéricos, sem texto e sem cliques.
- **`StepContentModal.tsx`** — o modal "Conteúdo da lição" de um step
  concluído, um só para todos os steps, em três zonas: material de estudo,
  as gravações desse step, e o texto entregue com o feedback.
- **`BeforeYouBeginModal.tsx`** — o modal de arranque de uma avaliação, com as
  regras e a duração estimada.
- **`MicrophoneRequiredModal.tsx`** — o aviso de que a avaliação precisa de
  microfone.
- **`AssessmentCardNotices.tsx`** — os avisos dentro dos cartões do exame e do
  Progress Check: instalar a app, num browser de telemóvel, e o tempo até à
  próxima tentativa.
- **`roadmapUtils.ts`** — constantes e funções puras partilhadas por estes
  componentes, entre elas `STEP_CONFIG`.
