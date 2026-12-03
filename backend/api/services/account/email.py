"""
api/services/account/email.py

Envio de email transaccional, pelo Resend, e a moldura dos emails que o aluno
recebe. Usado pela verificação de email, pela reposição de password, pelo aviso
de conta já existente e pelo relato de problemas.

`to` aceita um endereço ou uma lista, porque o relato de problemas envia para
vários endereços.

O corpo do email só é escrito na consola com `DEBUG` ligado. Os links de
verificação e de reposição levam tokens: em produção isso escreveria segredos
nos logs do servidor.

A moldura (`account_email_html`) é uma só para os três emails do aluno: o
logótipo, o título, o texto, o botão e o rodapé, com as cores em `_PALETTE`. O
relato de problemas não passa por aqui — vai para a equipa e é uma ficha de
dados, não um aviso ao aluno.
"""
from __future__ import annotations

import logging
from pathlib import Path

from django.conf import settings

# As cores da moldura, num sítio só.
#
# O cartão é quase-preto e não o `#1A1C26` do Modal da app: um cliente de
# email em modo escuro clareia um fundo escuro azulado e devolve-o cinzento,
# e deixa um quase-preto em paz. O `color-scheme` do cabeçalho diz ao cliente
# que o email já é escuro, o que reduz o resto dos ajustes automáticos.
#
# O rodapé partilha a cor do corpo. Numa cor mais apagada deixava de se ler
# sobre este fundo, e é a linha que diz a quem não pediu o email que não
# aconteceu nada.
_PALETTE = {
    "page": "#0a0a0a",
    "card": "#111111",
    "border": "rgba(255,255,255,0.08)",
    "title": "#ffffff",
    "body": "rgba(255,255,255,0.5)",
    "button": "#4338ca",
}

# O logótipo vai dentro do email, como anexo inline, e o HTML aponta-lhe com
# `cid:`. Um `<img>` com endereço só carrega se o cliente de email alcançar o
# servidor, o que não acontece em desenvolvimento nem com quem bloqueia
# imagens remotas; e `data:` não é desenhado por quase nenhum cliente.
LOGO_CONTENT_ID = "anglobot-logo"
LOGO_FILE = Path(__file__).resolve().parents[2] / "static" / "email" / "anglobot-logo.png"


def account_email_html(*, title: str, body_html: str, cta_label: str, cta_url: str, footer: str) -> str:
    """
    A moldura dos emails do aluno: marca, título, texto, botão e rodapé.

    Em tabelas e com os estilos em linha porque é o que os clientes de email
    desenham de forma previsível. O logótipo vem antes do título e dispensa a
    linha "ANGLOBOT" que lá estava: diz o mesmo e é a marca a sério.

    Args:
        title: o título, já na língua do email.
        body_html: o parágrafo do corpo; pode levar `<strong>`. Os três corpos
            são texto escrito aqui, sem nada vindo do aluno.
        cta_label: o texto do botão.
        cta_url: o destino do botão.
        footer: a linha por baixo do separador, para quem não pediu o email.
    """
    colour = _PALETTE
    return f"""
<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <meta name="color-scheme" content="dark">
  <meta name="supported-color-schemes" content="dark">
</head>
<body style="margin:0;padding:0;background:{colour['page']};font-family:system-ui,sans-serif;">
  <table width="100%" cellpadding="0" cellspacing="0">
    <tr><td align="center" style="padding:48px 24px;">
      <table width="560" cellpadding="0" cellspacing="0"
             style="background:{colour['card']};border:1px solid {colour['border']};
                    border-radius:24px;overflow:hidden;">
        <tr>
          <td style="padding:40px 48px 32px;text-align:center;">
            <img src="cid:{LOGO_CONTENT_ID}" width="200" height="65" alt="AngloBot"
                 style="display:block;margin:0 auto 24px;border:0;width:200px;height:auto;">
            <h1 style="margin:0 0 24px;font-size:32px;font-weight:900;font-style:italic;
                       text-transform:uppercase;letter-spacing:-.02em;color:{colour['title']};">
              {title}
            </h1>
            <p style="margin:0 0 32px;font-size:15px;color:{colour['body']};line-height:1.6;">
              {body_html}
            </p>
            <a href="{cta_url}"
               style="display:inline-block;padding:16px 40px;background:{colour['button']};
                      color:#fff;font-size:12px;font-weight:900;text-transform:uppercase;
                      letter-spacing:.25em;text-decoration:none;border-radius:14px;">
              {cta_label}
            </a>
          </td>
        </tr>
        <tr>
          <td style="padding:24px 48px 40px;border-top:1px solid {colour['border']};">
            <p style="margin:0;font-size:12px;color:{colour['body']};text-align:center;line-height:1.6;">
              {footer}
            </p>
          </td>
        </tr>
      </table>
    </td></tr>
  </table>
</body>
</html>"""


def account_email_text(*, title: str, body: str, cta_label: str, cta_url: str, footer: str) -> str:
    """
    A mesma coisa em texto simples, pela mesma ordem, para o cliente que não
    desenha HTML ler o mesmo que o outro mostra.
    """
    return f"{title}\n\n{body}\n\n{cta_label}: {cta_url}\n\n{footer}\n\nAngloBot"


def _logo_attachment() -> list[dict]:
    """
    O logótipo como anexo inline, para o `cid:` do HTML lhe chegar.

    Lista vazia quando o ficheiro não está no sítio: o email segue com o
    `alt="AngloBot"` no lugar da imagem, que é melhor do que não seguir.
    """
    try:
        content = LOGO_FILE.read_bytes()
    except OSError as exc:
        logging.getLogger("anglobot.email").warning("Email logo not readable (%s): %s", LOGO_FILE, exc)
        return []
    return [{
        "filename": LOGO_FILE.name,
        "content": list(content),
        "content_type": "image/png",
        "content_id": LOGO_CONTENT_ID,
    }]


def send_email(*, to: str | list[str], subject: str, html: str, text: str, logo: bool = False) -> None:
    """
    Envia um email em HTML, com versão em texto simples.

    Args:
        to: o destinatário, ou a lista de destinatários.
        subject: o assunto.
        html: o corpo em HTML.
        text: o corpo em texto simples.
        logo: junta o logótipo como anexo inline. É o que a moldura
            `account_email_html` precisa, e não o relato de problemas, que vai
            para a equipa sem moldura nenhuma.

    Com `DEBUG` ligado, o email é escrito na consola. Sem `RESEND_API_KEY`
    definida, não há envio. Uma falha do envio fica registada e não levanta
    excepção: o fluxo que pediu o email não deve falhar por causa disso.
    """
    recipients = [to] if isinstance(to, str) else list(to)

    if settings.DEBUG:
        print(f"\n{'='*60}")
        print(f"TO: {', '.join(recipients)}")
        print(f"SUBJECT: {subject}")
        print(f"BODY:\n{text}")
        print(f"{'='*60}\n")

    if not settings.RESEND_API_KEY:
        logging.getLogger("anglobot.email").warning(
            "RESEND_API_KEY not configured — email to %s ('%s') was not sent.",
            recipients, subject,
        )
        return

    try:
        import resend
        resend.api_key = settings.RESEND_API_KEY
        payload = {
            "from": settings.DEFAULT_FROM_EMAIL,
            "to": recipients,
            "subject": subject,
            "html": html,
            "text": text,
        }
        # `content_id` é o campo do Attachment do SDK que faz o `cid:` do HTML
        # resolver para o anexo (resend/emails/_attachment.py).
        attachments = _logo_attachment() if logo else []
        if attachments:
            payload["attachments"] = attachments
        resend.Emails.send(payload)
    except Exception as exc:
        logging.getLogger("anglobot.email").error(
            "Failed to send email to %s: %s", recipients, exc
        )
