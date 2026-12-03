"""
api/services/account/support.py

Report a problem — permite ao utilizador reportar um erro da app,
enviado por email para os endereços de desenvolvimento definidos para
este propósito (BUG_REPORT_EMAILS, em config/settings/email.py).

Sem modelo/persistência na BD de propósito — é só um envio de email,
não um sistema de tickets. Se algum dia precisar de histórico/estado
(ex: "resolvido"/"por resolver"), aí sim justifica-se um modelo.
"""
from __future__ import annotations

import html as html_lib

from django.conf import settings
from django.utils import timezone

from ...core.exceptions import ApplicationError
from .email import send_email


def bug_report_submit(
    *, user, description: str, page: str = "", user_agent: str = "",
) -> None:
    """
    Envia um relato de problema por email para os endereços de
    BUG_REPORT_EMAILS.

    Args:
        user: a conta que reportou.
        description: o texto do relato; obrigatório.
        page: a página onde o problema ocorreu.
        user_agent: o user agent, lido de request.META pela view.

    Raises:
        ApplicationError: 400 se a descrição vier vazia.
    """
    description = (description or "").strip()
    if not description:
        raise ApplicationError("description is required", extra={"status": 400})

    page = page or "(não indicada)"
    user_agent = user_agent or "(não indicado)"
    timestamp = timezone.now().isoformat()

    text = (
        f"Novo reporte de problema — AngloBot\n\n"
        f"Utilizador: {user.email}\n"
        f"Página: {page}\n"
        f"User-Agent: {user_agent}\n"
        f"Data/hora: {timestamp}\n\n"
        f"Descrição:\n{description}\n"
    )

    # SECURITY: description/page/user_agent vêm do utilizador/cliente —
    # nunca interpolados em HTML sem escapar (protege contra alguém a
    # tentar injectar markup/scripts que seriam renderizados no cliente
    # de email de quem lê a caixa dos devs).
    e_user = html_lib.escape(user.email)
    e_page = html_lib.escape(page)
    e_agent = html_lib.escape(user_agent)
    e_desc = html_lib.escape(description).replace("\n", "<br>")

    html = (
        "<div style=\"font-family:system-ui,sans-serif;\">"
        "<h2>Novo reporte de problema — AngloBot</h2>"
        f"<p><strong>Utilizador:</strong> {e_user}</p>"
        f"<p><strong>Página:</strong> {e_page}</p>"
        f"<p><strong>User-Agent:</strong> {e_agent}</p>"
        f"<p><strong>Data/hora:</strong> {timestamp}</p>"
        f"<p><strong>Descrição:</strong></p><p>{e_desc}</p>"
        "</div>"
    )

    send_email(
        to=settings.BUG_REPORT_EMAILS,
        subject="AngloBot — Novo reporte de problema",
        html=html,
        text=text,
    )
