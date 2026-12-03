# `components/chat/assessment/shared/modals/`

Os modais do exame de nível, do Progress Check e do teste de nivelamento. Todos
interrompem o que está a acontecer, por isso nenhum fecha pelo overlay: fecham
pelos botões.

## Ficheiros

- **`AssessmentAbandonedModal.tsx`** — mostrado quando o guard de integridade
  cancela a avaliação (saída de fullscreen, de separador ou da página). O botão
  sai da rota.
- **`AudioPlayingWarningModal.tsx`** — aviso de áudio a tocar antes de mudar de
  exercício, terminar o módulo ou trocar de leitor. A reprodução em curso já
  conta como gasta.
- **`CalculatingResultsModal.tsx`** — espera enquanto o resultado final é
  calculado, no exame e no placement.
- **`SubmitModuleModal.tsx`** — confirmação antes de submeter um módulo do
  exame, com o tempo que ainda resta.
- **`TimeExpiredModal.tsx`** — aviso de tempo esgotado. Quando aparece, a
  submissão automática já foi feita pelo fluxo.
