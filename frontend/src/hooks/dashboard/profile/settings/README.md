# `hooks/dashboard/profile/settings/`

Uma secção do modal de definições do perfil por ficheiro. Cada hook guarda os
campos da sua secção, valida-os e faz o seu próprio pedido; nenhum sabe dos
outros.

- **`useNameSettings.ts`** — o primeiro e o último nome, com validação por campo
  (começa por letra; só letras, espaços, hífens e apóstrofos) e gravação em
  `PATCH /api/auth/me/`.
- **`useUsernameSettings.ts`** — o nome de utilizador, com as regras do
  onboarding e do servidor (3 a 30 caracteres; letras, algarismos, `_`, `.` e
  `-`), a disponibilidade pedida a `GET /api/auth/check-username/` meio segundo
  depois da última tecla, e a gravação em `PATCH /api/auth/me/`. Uma recusa do
  servidor (`username_taken`, `username_invalid_chars`) fica no campo.
- **`useLanguageSettings.ts`** — o menu da língua da interface, gravado assim que
  é escolhido. A escolha muda a língua da interface de imediato.
- **`useVoiceSettings.ts`** — as amostras das vozes (`POST /api/tts/`) e a
  gravação da voz escolhida para a variante activa.
- **`usePasswordChange.ts`** — a mudança de password: os três campos, as regras
  do registo aplicadas à nova, e os erros do servidor mostrados no campo a que
  pertencem. Com sucesso, a sessão deixa de ser válida e a secção passa a
  mostrar o botão para sair.
- **`useTwoFactor.ts`** — a autenticação em dois passos, nas duas direcções: o QR
  code e o código de confirmação para activar, a password para desactivar. Os
  códigos de recuperação aparecem uma única vez e ficam só em memória.
- **`useLogoutAllDevices.ts`** — termina a sessão em todos os dispositivos. Como
  o servidor invalida também a sessão actual, a página segue para o login.
- **`useDataExport.ts`** — descarrega a exportação dos dados da conta. O pedido
  precisa de autenticação, por isso o ficheiro vem como blob e é guardado
  através de um link temporário.
- **`useAccountDeletion.ts`** — apaga a conta, exigindo a password actual e o
  texto de confirmação escrito tal e qual. Apagada a conta, o aviso fica no ecrã
  uns segundos e a sessão termina sozinha, pelo `logout` do contexto de
  autenticação.
