"""
api/services/moderation/strikes.py

O que acontece quando o aluno escreve algo ofensivo (offensive.py). Decide o
código, nunca o modelo: a mensagem ofensiva não chega ao modelo.

Onde se ganha o bloqueio (por conta, em FreeTalkModeration):
  1.ª e 2.ª ofensa nas últimas 24 horas, **em qualquer conversa** → aviso
        (1 de 2, 2 de 2);
  3.ª → a conta fica bloqueada durante 1 hora (BLOCK_MINUTES); os avisos voltam
        a zero.
  Pergunta sobre o significado de um palavrão: a 1.ª não conta — a app diz que
  é um palavrão e volta à conversa; outra nas 24 horas seguintes conta como
  ofensa.

O que o bloqueio fecha: **cinco actividades**, e não só o free talk — os steps
do roadmap, a aula de exercícios do Practice, o free talk, o exame de nível e o
Progress Check. Durante o bloqueio o servidor recusa-as (403, code
"chat_blocked"), mesmo depois de um refresh ou numa conversa nova, e o browser
lê `chat_blocked_until` antes de entrar para barrar logo nos cartões.

As ofensas contam-se nas três primeiras, que são as que passam texto do aluno ao
modelo; o exame e o Progress Check apenas verificam o bloqueio
(assert_chat_not_blocked) e nunca o ganham.

A contagem é uma só, da conta: ofender num step do roadmap, depois numa aula
do Practice e depois no free talk são três ofensas na mesma conta, e a terceira
bloqueia. Quem conta é sempre a camada que tem o utilizador — o motor das
lições corre sem base de dados e recebe o aviso já decidido.

O texto dos avisos é do browser (na língua da interface); daqui só sai o tipo
e a contagem.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone as dt_timezone

from .offensive import find_offence

# Avisos que o aluno recebe antes de as conversas lhe serem fechadas.
WARNINGS_BEFORE_BLOCK = 2
# Quanto tempo dura esse bloqueio.
BLOCK_MINUTES = 60
# A janela em que um aviso conta: passado este tempo, deixa de contar.
WINDOW_HOURS = 24


@dataclass(frozen=True)
class ModerationOutcome:
    """Resultado da moderação de uma mensagem: o que dizer ao aluno e o estado em que fica."""

    # "warning": aviso (count de limit); "blocked": conversas da conta
    # bloqueadas até blocked_until; "meaning": 1.ª pergunta sobre o significado
    # de um palavrão.
    kind: str
    count: int = 0
    limit: int = WARNINGS_BEFORE_BLOCK
    blocked_until: datetime | None = None

    def as_dict(self) -> dict:
        """O resultado no formato que a resposta da conversa devolve ao browser."""
        data = {"kind": self.kind, "count": self.count, "limit": self.limit}
        if self.blocked_until is not None:
            data["blocked_until"] = self.blocked_until.isoformat()
        return data


# O Django é importado dentro das funções que o usam, para este módulo poder
# ser lido sem ele.


def warnings_in_force(stamps: list, now: datetime) -> list[str]:
    """
    Dos momentos gravados, só os das últimas WINDOW_HOURS horas, em ISO 8601.

    É a regra que decide o que é um aviso em vigor, e tem de ser aplicada por
    quem lê a coluna: `FreeTalkModeration.warnings` só é podada quando a conta
    volta a ofender (moderate_chat), pelo que uma linha pode ter momentos já
    expirados gravados. Contar o comprimento da lista conta avisos que já não
    valem.

    Valores ilegíveis são descartados: a lista vem de uma coluna JSON.
    """
    limit = now - timedelta(hours=WINDOW_HOURS)
    recent = []
    for stamp in stamps or []:
        try:
            moment = datetime.fromisoformat(str(stamp))
        except ValueError:
            continue
        if moment.tzinfo is None:
            moment = moment.replace(tzinfo=dt_timezone.utc)
        if moment > limit:
            recent.append(moment.isoformat())
    return recent


def chat_blocked_until(*, user) -> datetime | None:
    """Até quando as conversas da conta estão bloqueadas; None se não estiverem."""
    from django.utils import timezone

    from ...models import FreeTalkModeration

    row = FreeTalkModeration.objects.filter(user=user).only("blocked_until").first()
    if row is None or row.blocked_until is None:
        return None
    return row.blocked_until if row.blocked_until > timezone.now() else None


def assert_chat_not_blocked(*, user) -> None:
    """
    Levanta 403 chat_blocked quando a conta está bloqueada.

    Chamado à entrada das cinco actividades que o bloqueio fecha — o chat, o
    motor das lições, a aula do Practice, o exame de nível e o Progress Check —,
    para o bloqueio valer em toda a aplicação e não só no sítio onde foi ganho.

    Raises:
        ApplicationError: 403, code "chat_blocked", com `blocked_until`.
    """
    from ...core.exceptions import ApplicationError

    if user is None:
        return
    until = chat_blocked_until(user=user)
    if until is None:
        return
    raise ApplicationError(
        "Chat is blocked", code="chat_blocked",
        extra={"status": 403, "blocked_until": until.isoformat()},
    )


def moderate_chat(*, user, text: str) -> ModerationOutcome | None:
    """
    Confere uma mensagem de uma conversa, seja ela qual for. None quando não há
    ofensa (a mensagem segue para o modelo); senão o aviso, a pergunta sobre o
    significado ou o bloqueio, já gravados.

    A contagem é da conta e não da conversa: o aluno leva os avisos consigo de
    um chat para o outro, e o bloqueio que a terceira ofensa traz fecha-os
    todos (assert_chat_not_blocked).
    """
    offence = find_offence(text)
    if offence is None:
        return None

    from django.db import transaction
    from django.utils import timezone

    from ...models import FreeTalkModeration

    now = timezone.now()
    with transaction.atomic():
        row, _ = FreeTalkModeration.objects.select_for_update().get_or_create(user=user)
        warnings = warnings_in_force(row.warnings, now)
        if offence.kind == "meaning_question":
            asked = row.meaning_asked_at
            if asked is None or asked <= now - timedelta(hours=WINDOW_HOURS):
                row.meaning_asked_at = now
                row.warnings = warnings
                row.save(update_fields=["meaning_asked_at", "warnings", "updated_at"])
                return ModerationOutcome("meaning", count=len(warnings))
        if len(warnings) >= WARNINGS_BEFORE_BLOCK:
            row.blocked_until = now + timedelta(minutes=BLOCK_MINUTES)
            row.warnings = []
            row.meaning_asked_at = None
            row.save(update_fields=["blocked_until", "warnings", "meaning_asked_at", "updated_at"])
            return ModerationOutcome("blocked", count=WARNINGS_BEFORE_BLOCK + 1, blocked_until=row.blocked_until)
        warnings.append(now.isoformat())
        row.warnings = warnings
        row.save(update_fields=["warnings", "updated_at"])
        return ModerationOutcome("warning", count=len(warnings))


