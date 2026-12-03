# `hooks/dashboard/sidebar/`

Os dados e as acções da barra lateral do dashboard.

- **`sidebarTypes.ts`** — os tipos da variante, dos dados do utilizador
  mostrados na barra e do estado de cada variante.
- **`useSidebarData.ts`** — lê o perfil e o progresso das duas variantes em
  paralelo, e volta a ler quando o perfil ou o nível mudam.
- **`useVariantSwitch.ts`** — conduz a troca de variante pelos passos do modal:
  confirmar, escolher a voz, e os pedidos. Com um pedido falhado, o modal volta
  ao passo onde estava e o botão repete só o que faltou.
- **`useBugReport.ts`** — o modal de reportar um problema, que envia a
  descrição com a rota actual e o User-Agent.
