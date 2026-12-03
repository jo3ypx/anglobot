# `pages/password_recovery/`

Os dois passos da recuperação de password. São fragmentos sem moldura própria:
quem os desenha é `pages/auth/PasswordRecoveryModal.tsx`, num modal por cima de
`AuthHome.tsx`.

## Ficheiros

- **`RequestForm.tsx`** — pedir o link de recuperação (email + hCaptcha). Não
  mostra o ecrã de sucesso: chama `onSuccess(email)` e é o modal que abre o
  `AlertModal` a seguir.
- **`ConfirmForm.tsx`** — definir a password nova, a partir do `:token` do link
  recebido por email. Chama `onSuccess()` pela mesma razão.
