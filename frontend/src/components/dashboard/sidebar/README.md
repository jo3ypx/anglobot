# `components/dashboard/sidebar/`

Os modais abertos pela barra lateral do dashboard. A barra em si é o
`Sidebar.tsx`, um nível acima.

## Ficheiros

- **`VariantSwitchModal.tsx`** — a troca da variante do inglês: confirmação e,
  na primeira vez que se começa uma variante, a escolha da voz do bot. Os dois
  passos nunca estão no DOM ao mesmo tempo.
- **`BugReportModal.tsx`** — o reporte de erro. O estado vive em
  `hooks/dashboard/sidebar/useBugReport.ts`.
- **`LogoutModal.tsx`** — a confirmação de logout. Não tem hook próprio: o
  estado vive no `Sidebar.tsx`.
