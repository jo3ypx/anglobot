# `hooks/dashboard/profile/`

Os dados da página de perfil (`pages/dashboard/Profile.tsx`). Na raiz ficam o
perfil e o que a página mostra; as secções do modal de definições vivem em
`settings/`.

- **`useProfile.ts`** — o perfil da conta (`GET /api/auth/me/`), a voz do bot da
  variante activa (`GET /api/progress/`) e a lista de interesses disponíveis
  (`GET /api/interests/`). Regista a variante activa como variante de
  aprendizagem, o que decide a ortografia da interface em inglês, e volta a ler
  quando o nível muda.
- **`profileTypes.ts`** — os tipos de perfil partilhados pelos hooks desta pasta
  e pelos de `settings/`.
- **`useAvatarUpload.ts`** — a foto de perfil: confere o tipo e o tamanho antes
  de enviar, mostra logo a foto escolhida e envia-a em multipart. Se o envio
  falhar, a foto anterior volta e fica um aviso.
- **`useInterests.ts`** — a edição dos interesses e a sua gravação. Com menos de
  dois interesses não grava; um erro de validação do servidor fica junto aos
  interesses, sem perder a escolha.
- **`useMetrics.ts`** — os KPIs mostrados no perfil, pedidos por variante: tempo
  total de estudo, taxa de acerto média, tempo até subir de nível e os marcos do
  percurso.
- **`useExamHistory.ts`** — o histórico de exames de nível e de Progress Checks
  concluídos, pedidos em paralelo. Um pedido falhado deixa o histórico
  respectivo vazio, sem erro no ecrã.
