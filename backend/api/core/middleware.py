"""
api/core/middleware.py

Middleware que acrescenta dois cabeçalhos de segurança a respostas da API que
não têm setting dedicada no Django (ao contrário de HSTS, X-Frame-Options e
nosniff, configurados em config/settings/security_headers.py através do
SecurityMiddleware).

Registado em MIDDLEWARE (config/django/base.py).
"""
from __future__ import annotations


class SecurityHeadersMiddleware:
    """
    Acrescenta `Content-Security-Policy: frame-ancestors 'none'` a todas as
    respostas e `Cache-Control: no-store` às respostas JSON.

    Os dois cabeçalhos são postos com `setdefault`: uma view que já os tenha
    definido mantém o seu valor.
    """

    def __init__(self, get_response):
        """Guarda o próximo elemento da cadeia de middleware."""
        # get_response: callable que produz a resposta do resto da cadeia.
        self.get_response = get_response

    def __call__(self, request):
        """Obtém a resposta da cadeia e devolve-a com os cabeçalhos acrescentados."""
        response = self.get_response(request)

        response.setdefault(
            "Content-Security-Policy", "frame-ancestors 'none'",
        )

        # `no-store` só em JSON: o áudio e as imagens servidos por
        # views/exam/exam_media.py e views/roadmap_media.py definem o seu
        # próprio regime de cache e mantêm-no.
        content_type = response.get("Content-Type", "")
        if content_type.startswith("application/json"):
            response.setdefault("Cache-Control", "no-store")

        return response
