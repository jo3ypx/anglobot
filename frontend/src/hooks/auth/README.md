# `hooks/auth/`

Sessão, pedidos autenticados e formulários de autenticação.

- **`useAuth.ts`** — Acesso ao contexto de autenticação (`context/AuthContext.tsx`): token em memória, estado da sessão, login e logout.
- **`useAuthFetch.ts`** — Função `authFetch`: `apiFetch` (`lib/api.ts`) com o token Bearer, renovando-o quando falta. É sempre a mesma função, por isso pode entrar nas dependências de efeitos e callbacks sem os fazer correr outra vez quando o token é renovado.
- **`useRegisterForm.ts`** — Formulário de registo: validação dos campos, termos, captcha e envio.
