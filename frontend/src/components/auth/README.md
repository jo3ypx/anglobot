# `components/auth/`

Guardas de rota (route guards) ligados ao `AuthContext`.

## Ficheiros

- **`ProtectedRoute.tsx`** — Guarda de rota — exige autenticação e, fora do onboarding, onboarding_completed=true.
- **`PublicRoute.tsx`** — Guarda de rota inversa — redirige utilizadores já autenticados para fora das páginas públicas (login/registo).
