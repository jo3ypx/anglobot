"""
api/core/exceptions.py

ApplicationError: excepção de negócio levantada por selectors/ e services/ para
sinalizar falhas sem depender do DRF. O exception handler central
(core/exception_handlers.py) converte-a na resposta HTTP, por isso as views não
precisam de a apanhar.
"""
from __future__ import annotations

from typing import Any

# Código atribuído a uma ApplicationError levantada sem `code` próprio.
GENERIC_ERROR_CODE = "error"


class ApplicationError(Exception):
    """
    Excepção de negócio genérica.

    `message` é o texto em inglês usado em registo e diagnóstico; o frontend
    escolhe o que mostrar a partir de `code`, que é estável e não muda com a
    redacção da mensagem. Só os erros que o utilizador pode resolver têm código
    próprio; os restantes ficam com GENERIC_ERROR_CODE.

    `extra` aceita "status" (estado HTTP, 400 por omissão), "field" (campo do
    pedido a que o erro se refere) e quaisquer outros dados a enviar ao
    cliente, como "next_available" no período de espera do exame.
    """

    def __init__(
        self,
        message: str,
        extra: dict[str, Any] | None = None,
        *,
        code: str = GENERIC_ERROR_CODE,
    ):
        """Guarda a mensagem, o código e o dicionário `extra` (vazio se omitido)."""
        super().__init__(message)
        # message: texto em inglês da falha.
        self.message = message
        # code: identificador estável do erro, lido pelo frontend.
        self.code = code
        # extra: dados auxiliares do erro, incluindo o estado HTTP.
        self.extra = extra or {}

    def __str__(self) -> str:
        """Representação textual da excepção: a própria mensagem."""
        return self.message


class ScoringUnavailable(Exception):
    """
    A correcção automática de um componente não produziu nota.

    Levantada pelos motores de `services/ai/engines/` quando a chamada ao
    modelo falha ou devolve resposta que não se consegue ler. Não é uma nota
    baixa: é a ausência de nota, e quem a apanha é o serviço da avaliação, que
    marca a sessão como falha técnica e não a fecha com um resultado.

    A separação importa porque zero é uma nota e `is_fully_scored`
    (models/exam/session.py) decide por `is not None`: um zero de avaria passa
    por componente pontuado e a prova fecha com ele na nota final.
    """

