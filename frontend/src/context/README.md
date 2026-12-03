# `context/`

Providers de contexto React globais à aplicação (autenticação e onboarding).

## Ficheiros

- **`AuthContext.tsx`** — o provider da autenticação: access e refresh token,
  login e logout, e a renovação automática do token. Declara o tipo do
  contexto.
- **`authContextObject.ts`** — o objecto de contexto da autenticação, separado
  do provider e do hook que o consomem.
- **`OnboardingContext.tsx`** — o provider do estado do onboarding, com os
  dados recolhidos ao longo dos passos. Declara o tipo do contexto.
- **`onboardingContextObject.ts`** — o objecto de contexto do onboarding,
  separado do provider e do hook que o consomem.
