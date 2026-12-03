# `i18n/auth/`

As chaves dos ecrãs de autenticação, um ficheiro por ecrã de `pages/auth/` e de
`pages/password_recovery/`, mais dois ficheiros para o que se repete entre eles.

- **`home.ts`** — a página de entrada: a frase do painel da esquerda, o selector
  de língua e o passo da verificação em dois passos que vem depois de uma
  password correcta.
- **`login.ts`** — o formulário de início de sessão: título, subtítulo, aviso de
  sessão expirada, link de password esquecida e erros do login.
- **`register.ts`** — o formulário de criação de conta: título, subtítulo,
  estado de espera e a opção de activar a verificação em dois passos no registo.
- **`terms.ts`** — a caixa de aceitação dos termos e o erro de a não ter
  assinalado.
- **`password_recovery.ts`** — os dois ecrãs da recuperação: pedir o link por
  email e definir a password nova a partir do link recebido.
- **`email_verify.ts`** — o ecrã que abre pelo link de verificação: a espera, o
  sucesso (com um corpo para quem já tem sessão e outro para quem chega de
  fora) e as falhas de link inválido ou expirado.
- **`resend_verification.ts`** — o ecrã de reenvio do email de verificação.
- **`shared.ts`** — o que se repete entre ecrãs: os botões de trocar entre
  entrar e criar conta, o aviso para ver a caixa de correio, o voltar ao login
  e os estados de espera.
- **`validation.ts`** — as mensagens de validação e de erro dos formulários.
