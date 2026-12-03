# `api/models/account/`

`auth_token.py` — os dois tokens de uso único enviados por email:

| Modelo | Validade | Usado em |
|---|---|---|
| `PasswordResetToken` | 30 minutos | Fluxo de "esqueci-me da password" |
| `EmailVerificationToken` | 24 horas | Verificação do email do registo |

Os dois têm a mesma forma: `create_for_user()` marca como usados os tokens por
usar da conta e cria um novo com 48 bytes aleatórios; `is_valid()` verifica o
estado e o prazo. Apagar a conta apaga os tokens (`CASCADE`).

O resto dos dados da conta vive em `models/user/user.py` (`UserProfile`, que
guarda também o segredo TOTP encriptado e o corte de sessões) e no `User` do
Django.
