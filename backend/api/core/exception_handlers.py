"""
api/core/exception_handlers.py

Exception handler central do Django REST Framework. Todas as respostas de
erro da API passam por aqui e têm o mesmo formato:

    {
        "message": "Mensagem em inglês, para registo e diagnóstico",
        "code": "codigo_estavel",
        "extra": {}
    }

O frontend decide o texto a mostrar a partir de "code" (nunca de "message").
"extra" está sempre presente, mesmo vazio, e pode ter dados estruturados:
"field" (campo a que o erro se refere), "next_available" (período de espera)
ou, nos erros de validação, "fields" (mensagens por campo) e "field_codes"
(códigos por campo, ex.: {"password": ["password_too_common"]}).

Códigos:
- ApplicationError: o `code` da excepção (GENERIC_ERROR_CODE sem código
  próprio);
- erros de validação: VALIDATION_ERROR_CODE;
- restantes excepções do DRF: o código do DRF ("throttled",
  "not_authenticated", "authentication_failed", "not_found", ...);
- falhas internas (ApplicationError 5xx e qualquer outra excepção não
  tratada, como erros de ficheiros ou da base de dados): INTERNAL_ERROR_CODE,
  com estado 500 nas excepções não tratadas, a excepção registada no log com
  o traceback e INTERNAL_ERROR_MESSAGE no lugar da mensagem. Nenhum erro de
  uma view do DRF chega ao cliente como a página HTML de erro do Django.

Registado em REST_FRAMEWORK["EXCEPTION_HANDLER"]
(config/settings/rest_framework.py). Um service ou selector só precisa de
levantar `ApplicationError(message, extra={"status": ...}, code=...)`.
"""
from __future__ import annotations

import logging

from django.core.exceptions import PermissionDenied
from django.core.exceptions import ValidationError as DjangoValidationError
from django.http import Http404
from rest_framework import exceptions
from rest_framework.response import Response
from rest_framework.serializers import as_serializer_error
from rest_framework.views import exception_handler, set_rollback

from .exceptions import ApplicationError

logger = logging.getLogger(__name__)

# Mensagem e código enviados ao cliente em vez dos de uma ApplicationError 5xx.
INTERNAL_ERROR_MESSAGE = "Internal server error."
INTERNAL_ERROR_CODE = "internal_error"

# Código dos erros de validação de serializers.
VALIDATION_ERROR_CODE = "validation_error"

# Chaves de `extra` que só servem o handler e não vão na resposta.
_HANDLER_ONLY_EXTRA_KEYS = ("status",)


def error_payload(message: str, code: str, extra: dict | None = None) -> dict:
    """Corpo de uma resposta de erro no formato da API, para as views que respondem directamente."""
    return {"message": message, "code": code, "extra": extra or {}}


def custom_exception_handler(exc, ctx):
    """
    Handler de excepções do DRF: converte qualquer excepção no corpo de erro
    normalizado da API.

    Args:
        exc: a excepção levantada na view.
        ctx: contexto do DRF (inclui "view" e "request").

    Returns:
        Uma Response com {"message", "code", "extra"} e o estado adequado.
    """
    # Excepções do Django com equivalente no DRF são convertidas primeiro, para
    # passarem pelo handler normal do DRF em vez de caírem no ramo dos 500.
    if isinstance(exc, DjangoValidationError):
        exc = exceptions.ValidationError(as_serializer_error(exc))

    if isinstance(exc, Http404):
        exc = exceptions.NotFound()

    if isinstance(exc, PermissionDenied):
        exc = exceptions.PermissionDenied()

    response = exception_handler(exc, ctx)

    # O handler do DRF devolve None para excepções que não são
    # APIException: as ApplicationError e as falhas internas.
    if response is None:
        if isinstance(exc, ApplicationError):
            return _application_error_response(exc, ctx)
        return _unhandled_error_response(exc, ctx)

    # Erros de validação de serializers: mensagens e códigos por campo.
    if isinstance(exc, exceptions.ValidationError):
        fields = response.data if isinstance(response.data, dict) else {"non_field_errors": response.data}
        codes = exc.get_codes()
        field_codes = codes if isinstance(codes, dict) else {"non_field_errors": codes}
        response.data = error_payload(
            "Validation error",
            VALIDATION_ERROR_CODE,
            {"fields": fields, "field_codes": field_codes},
        )
        return response

    # Restantes APIException: o código do DRF quando é uma string simples
    # (throttled, not_authenticated, not_found, ...), senão o código por omissão
    # da própria excepção.
    codes = exc.get_codes()
    code = codes if isinstance(codes, str) else exc.default_code
    detail = response.data.get("detail", response.data) if isinstance(response.data, dict) else response.data
    response.data = error_payload(str(detail), code)
    return response


def _view_name(ctx) -> str:
    """Nome da classe da view do contexto do DRF, para o log."""
    view = ctx.get("view") if ctx else None
    return type(view).__name__ if view is not None else "?"


def _unhandled_error_response(exc: Exception, ctx) -> Response:
    """
    Resposta 500 de uma excepção não tratada: desfaz a transacção do pedido
    (se houver), regista a excepção com o traceback e esconde os detalhes.
    """
    set_rollback()
    logger.error(
        "Excepção não tratada em %s: %s: %s",
        _view_name(ctx),
        type(exc).__name__,
        exc,
        exc_info=exc,
    )
    return Response(error_payload(INTERNAL_ERROR_MESSAGE, INTERNAL_ERROR_CODE), status=500)


def _application_error_response(exc: ApplicationError, ctx) -> Response:
    """Resposta de uma ApplicationError; nos 5xx, regista a excepção e esconde os detalhes."""
    status = exc.extra.get("status", 400)
    extra = {key: value for key, value in exc.extra.items() if key not in _HANDLER_ONLY_EXTRA_KEYS}
    message, code = exc.message, exc.code

    if status >= 500:
        logger.error(
            "ApplicationError %s em %s: %s",
            status,
            _view_name(ctx),
            exc.message,
            exc_info=exc,
        )
        message, code, extra = INTERNAL_ERROR_MESSAGE, INTERNAL_ERROR_CODE, {}

    response = Response(error_payload(message, code, extra), status=status)

    return response
