# `api/views/account/`

Endpoints da conta.

| Ficheiro | Rotas |
|---|---|
| `auth.py` | `POST /api/auth/register/`, `GET /api/auth/email-verify/<token>/`, `POST /api/auth/email-verify/resend/`, `POST /api/auth/password-reset/`, `POST /api/auth/password-reset/confirm/`, `POST /api/auth/change-password/`, `POST /api/auth/delete-account/`, `GET /api/auth/export-data/`, `POST /api/auth/refresh/`, `POST /api/auth/logout/` e `POST /api/token/` (`CookieTokenObtainPairView`). |
| `profile.py` | `GET`/`PATCH /api/auth/me/`, `GET /api/auth/check-username/`, `POST /api/auth/set-username/`. |
| `two_factor.py` | `POST /api/auth/2fa/{setup,enable,disable,login-verify,regenerate-backup-codes}/` e `POST /api/auth/logout-all-devices/`. |
| `support.py` | `POST /api/support/report-bug/`. |

## Login

`CookieTokenObtainPairView` substitui a view do SimpleJWT. Verifica o hCaptcha,
deixa o SimpleJWT validar as credenciais e depois:

- um email por verificar recebe a **mesma** resposta das credenciais erradas
  (código `no_active_account`), para não revelar que a conta existe;
- uma conta com 2FA activa recebe `two_factor_required` e um token intermédio
  de 5 minutos, em vez dos tokens de sessão; o segundo passo é
  `POST /api/auth/2fa/login-verify/`;
- qualquer erro inesperado nesta verificação faz o login falhar — os tokens
  nunca passam por omissão.

O refresh token nunca chega ao corpo da resposta: vai num cookie `httpOnly`
restrito ao path `/api/auth/`.

## Anti-enumeração

O registo com um email já existente devolve a mesma resposta 201 de um registo
novo (e envia um email a dizer que a conta já existe); o pedido de reposição de
password e o reenvio de verificação devolvem sempre a mesma mensagem.

`logout_view` é `AllowAny` de propósito: um access token já expirado não deve
impedir alguém de terminar a sessão.
