# `pages/`

Componentes de rota: cada um é montado directamente por uma rota de
`App.tsx`, ou pelo `Outlet` de `dashboard/Dashboard.tsx`.

## Pastas

- **`auth/`** — Ver `auth/README.md`. Toda a autenticação vive numa página só,
  `AuthHome.tsx`, montada em `/`, `/login`, `/register`, `/pass-recovery`,
  `/password-reset/:token` e `/email-verify/:token`; a rota decide o modo do
  formulário e qual dos modais abre por cima.
- **`onboarding/`** — Ver `onboarding/README.md`. `OnboardingLayout.tsx` é a
  moldura dos cinco passos (`NativeLanguage`, `AvatarName`, `EnglishVariant`,
  `VoiceSelection`, `Interests`), montada em `/onboarding`.
- **`dashboard/`** — Ver `dashboard/README.md`. `Dashboard.tsx` é a moldura com
  a barra lateral e o `Outlet` onde entram `Lessons.tsx`, `Profile.tsx` e o hub
  do Practice; `dashboard/practice/` tem as páginas de cada cartão do Practice,
  que têm rota própria fora desse `Outlet`.
- **`password_recovery/`** — `RequestForm.tsx` e `ConfirmForm.tsx`, os dois
  passos da recuperação de password. São fragmentos sem moldura própria, porque
  quem os desenha é o modal `auth/PasswordRecoveryModal.tsx`.
