# `pages/auth/`

Toda a autenticação da app numa página só, em ecrã dividido: à esquerda o
fundo com o logótipo e os destaques, à direita o cartão com o formulário. O
alternador Entrar/Criar conta troca o formulário dentro do mesmo cartão. A
recuperação de password, a verificação de email e o reenvio da verificação
aparecem em modais por cima, e não em páginas próprias.

## Ficheiros

- **`AuthHome.tsx`** — o componente montado em `/`, `/login`, `/register`,
  `/pass-recovery`, `/password-reset/:token` e `/email-verify/:token` (ver
  `App.tsx`). Desenha a moldura, o alternador Entrar/Criar conta e o passo de
  verificação em dois passos (2.º passo do login), e decide qual dos modais
  abaixo abrir a partir da rota e dos parâmetros de query. É também aqui que se
  escolhe o destino depois de um login bem sucedido: o onboarding, se ainda
  faltar, senão o roadmap.
- **`LoginFields.tsx`** — o formulário de login (fragmento sem moldura
  própria): utilizador ou email, password, hCaptcha e o link de recuperação.
- **`RegisterForm.tsx`** — o formulário de registo (fragmento sem moldura
  própria).
- **`PasswordRecoveryModal.tsx`** — o modal de recuperação de password. Mostra
  `password_recovery/RequestForm.tsx` quando não há token na rota (pedir o
  link) e `password_recovery/ConfirmForm.tsx` quando há (definir a password
  nova); os dois ecrãs de sucesso são `AlertModal`.
- **`ResendVerificationModal.tsx`** — o modal de reenvio do email de
  verificação (`/register?resend=1`). Tem formulário próprio, para pedir o
  email, por isso não é um `AlertModal`.
- **`EmailVerifyModal.tsx`** — o modal da rota `/email-verify/:token`, com
  cinco estados (a verificar, verificado, link expirado, link já usado e link
  inválido), cada um um `AlertModal` com o seu ícone e a sua acção. Esta rota
  fica fora de `<PublicRoute/>` em `App.tsx`, porque tem de funcionar com e sem
  sessão iniciada.
- **`LanguageSelector.tsx`** — o selector da língua da interface, no topo
  direito da moldura.
- **`authLanguageStorage.ts`** — guarda e lê a língua escolhida nesta página.
