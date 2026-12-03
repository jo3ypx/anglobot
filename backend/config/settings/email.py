"""config/settings/email.py — Resend (envio de emails transaccionais)."""
from __future__ import annotations

from ..env import env, env_list

# Chave da API do Resend. Sem ela, os emails não são enviados.
RESEND_API_KEY = env("RESEND_API_KEY", "")
# O remetente dos emails transaccionais.
DEFAULT_FROM_EMAIL = env("DEFAULT_FROM_EMAIL", "AngloBot <noreply@anglobot.app>")
# A base dos endereços que os emails levam lá dentro (verificar o email,
# repor a password).
FRONTEND_URL = env("FRONTEND_URL", "http://localhost:5173")

# Para onde vão os relatórios de erro que os alunos enviam da aplicação.
BUG_REPORT_EMAILS = env_list("BUG_REPORT_EMAILS", "anglobot.dev@outlook.com")
