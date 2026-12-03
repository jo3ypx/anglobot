# `hooks/dashboard/roadmap/`

Os dados da página de lições.

- **`useRoadmap.ts`** — lê a variante activa da conta e o roadmap dessa
  variante, e volta a ler quando o nível muda, quando uma unidade é concluída e
  quando a barra lateral troca de variante. Declara os tipos da resposta de
  `/api/roadmap/`.
- **`useAssessmentAvailability.ts`** — diz se uma avaliação pode começar e, no
  período de espera, mantém a contagem decrescente actualizada a cada segundo.
- **`useMicrophoneCheck.ts`** — confirma que o browser consegue gravar, pede
  permissão e liberta logo o microfone, antes de uma avaliação com Speaking.
