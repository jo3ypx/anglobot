# `api/serializers/account/`

Corpos dos endpoints da conta.

| Ficheiro | Serializers |
|---|---|
| `auth.py` | `RegisterSerializer`, `CheckUsernameSerializer`, `UserProfileSerializer`, `PasswordResetRequestSerializer`, `PasswordResetConfirmSerializer`, `ChangePasswordSerializer`, `EmailVerifyResendSerializer`, `DeleteAccountSerializer`. |
| `two_factor.py` | `TwoFactorEnableSerializer`, `TwoFactorPasswordConfirmSerializer` (partilhado por desactivar e regenerar códigos), `TwoFactorLoginVerifySerializer`. |
| `support.py` | `ReportBugSerializer`. |

## Regras

- `_validate_new_password` é partilhado pelo registo, pela reposição por token e
  pela mudança de password: compara a confirmação e aplica
  `AUTH_PASSWORD_VALIDATORS`, preservando o código de cada falha.
- Códigos de erro estáveis: `password_mismatch`, `terms_not_accepted`,
  `username_invalid_chars`, `interests_too_few`, `password_context_word` e os
  dos validadores do Django.
- Os campos de password levam `trim_whitespace=False` e `max_length=128`,
  incluindo o do login em `CookieTokenObtainPairSerializer`.
- Os interesses são limpos e validados em `validate_interests`: sem repetidos
  nem vazios, mínimo `INTERESTS_MIN` (2) e máximo `INTERESTS_MAX` (20).
- `two_factor_enabled` é só de leitura: muda apenas pelos endpoints de 2FA, que
  exigem o código TOTP ou a password.
- `ReportBugSerializer` não aceita o user agent no corpo; a view lê-o de
  `request.META`.
