# `api/services/account/`

Escrita da conta: criação, autenticação, segurança e dados pessoais.

| Ficheiro | O que faz |
|---|---|
| `registration.py` | Cria o User e o UserProfile, conclui o registo e envia o aviso a quem já tem conta. |
| `verification.py` | Email de verificação, confirmação do token e reenvio. |
| `password.py` | Reposição por link e mudança de password autenticada. |
| `tokens.py` | Par access/refresh, cookie do refresh, lista negra e corte de todas as sessões. |
| `two_factor.py` | Activação, desactivação, códigos de recuperação e o segundo passo do login. |
| `totp.py` | TOTP (RFC 6238): segredo, código, verificação com tolerância de relógio e URI de provisionamento. |
| `profile.py` | Perfil, variante activa e username. |
| `login_gate_backend.py` | Backend de autenticação: login por username ou email, com recusa de contas por verificar. |
| `captcha.py` | Verificação do hCaptcha. |
| `email.py` | Envio de email pelo Resend. |
| `gdpr.py` | Exportação e eliminação de dados pessoais. |
| `support.py` | Relato de problemas por email. |

## Corte de sessões

Um access token não é revogável e vale até 30 minutos. `end_all_sessions` põe
os refresh tokens na lista negra **e** marca `UserProfile.sessions_valid_from`,
que faz a autenticação recusar os access tokens já emitidos
(`core/authentication.py`). É o que torna o corte imediato.

É usado em "terminar sessão em todos os dispositivos" e nas duas mudanças de
password. **Não** é usado na verificação de email: aí o aluno está a seguir o
link e segue para o onboarding na mesma sessão.

## Anti-enumeração

O registo com email existente devolve a mesma resposta de um registo novo; o
pedido de reposição e o reenvio de verificação devolvem sempre a mesma
mensagem; e o backend de login devolve `None` tanto para password errada como
para email por verificar.

## 2FA

O segredo TOTP é guardado encriptado (`models/fields.py:EncryptedCharField`) e
os códigos de recuperação em hash. Além do limite de pedidos por IP há um
contador de falhas **por conta**
(`UserProfile.two_factor_failed_attempts`), que não se contorna trocando de IP.

## RGPD

A exportação leva conta, progresso, dias de estudo, histórico de exames e de
Progress Checks, vocabulário, secções guardadas, conversas dos steps,
tentativas, moderação do free talk e os caminhos das gravações. O teste de
nivelamento não entra: `PlacementAttempt` não guarda o aluno.

A eliminação apaga primeiro os ficheiros em disco, põe os tokens na lista negra
e só depois apaga a conta.
