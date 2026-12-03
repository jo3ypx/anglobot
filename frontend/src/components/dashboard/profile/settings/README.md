# `components/dashboard/profile/settings/`

O modal de definições do perfil e as suas secções. Cada secção grava-se
sozinha; os hooks estão em `hooks/dashboard/profile/settings/`.

## Ficheiros

- **`ProfileSettingsModal.tsx`** — o modal: chama os hooks de todas as secções
  e desenha-as por ordem.
- **`SettingsSection.tsx`** — a secção colapsável em que cada uma vive. Começa
  fechada.
- **`SettingsErrorRow.tsx`** — a linha de erro de uma secção, anunciada ao
  aparecer e ligada ao campo a que se refere.
- **`SettingsSuccessRow.tsx`** — a linha de sucesso de uma secção.
- **`SessionEndedNotice.tsx`** — a mensagem que aparece depois de mudar a
  password, com o botão para sair. A sessão já está cortada no servidor; o
  botão limpa o browser.
- **`NameSection.tsx`** — *Nome*: primeiro e último nome, com erro por campo.
- **`UsernameSection.tsx`** — *Nome de utilizador*: o campo, o estado da
  verificação de disponibilidade e o botão de gravar, activo só com um nome
  livre e diferente do actual.
- **`LanguageSection.tsx`** — *Língua da app*: a escolha grava-se de imediato.
- **`VoiceSection.tsx`** — *Voz do bot*: as quatro vozes da variante activa, com
  botão de amostra.
- **`PasswordSection.tsx`** — *Mudar password*: password actual, nova e
  confirmação.
- **`PasswordField.tsx`** — o campo de password dessa secção, com o botão de
  mostrar ou esconder e a mensagem de erro ligada ao campo.
- **`TwoFactorSection.tsx`** — *Autenticação em dois passos*: activar com QR
  code e código, os códigos de recuperação, e desactivar com a password.
- **`LogoutAllDevicesSection.tsx`** — *Terminar sessão em todos os
  dispositivos*, com um passo de confirmação.
- **`ExportDataSection.tsx`** — *Exportar dados*: descreve o ficheiro e
  descarrega-o.
- **`DeleteAccountSection.tsx`** — *Apagar conta*: password actual e a palavra
  `DELETE`. Apagada a conta, mostra o aviso da saída, que corre sozinha.
- **`DeleteAccountSection.tsx`** — *Apagar conta*, destacada a vermelho: aviso,
  password actual e confirmação escrevendo `DELETE`.
