"""
api/views/exam/exam_media.py

Serve o conteúdo de media do exame (áudios/imagens) a partir de
EXAM_MEDIA_ROOT — ver config/urls.py, "/exam-media/<path>".

EXAM_MEDIA_ROOT aponta para a mesma pasta que contém os ficheiros .txt com as
respostas certas do exame (config/django/base.py), porque o áudio e as imagens
vivem ao lado do enunciado a que pertencem. Servir essa pasta com o helper
genérico do Django (django.conf.urls.static.static) entregaria qualquer ficheiro
pedido, incluindo os .txt. Esta view existe para isso não acontecer: serve
apenas extensões de media conhecidas, devolve 404 a tudo o resto e não deixa
sair da pasta por ".." no caminho.

Em produção o ficheiro não passa pelo Django: a decisão de servir continua a ser
tomada aqui, mas a resposta leva só um cabeçalho X-Accel-Redirect a apontar para
uma
localização INTERNA do nginx (nunca acessível directamente de fora, ver
"internal;" no bloco de configuração no fim deste ficheiro) — o nginx
trata da transferência real dos bytes. Em dev (sem nginx à frente),
settings.EXAM_MEDIA_USE_ACCEL=False (default) mantém o comportamento
anterior, servido directamente pelo Django.
"""
from __future__ import annotations

from pathlib import Path
from urllib.parse import quote

from django.conf import settings
from django.http import Http404, HttpResponse
from django.views.static import serve as django_static_serve
from rest_framework.throttling import AnonRateThrottle

# Extensões de media realmente usadas pelo conteúdo do exame — qualquer
# coisa fora desta lista (nomeadamente ".txt", que tem as respostas)
# devolve 404, mesmo que o ficheiro exista fisicamente na pasta.
ALLOWED_EXAM_MEDIA_EXTENSIONS = {
    ".mp3", ".wav", ".m4a", ".ogg",
    ".png", ".jpg", ".jpeg", ".webp",
}

# Este endpoint não pode exigir IsAuthenticated: uma tag <audio src=...> ou
# <img src=...> não envia o cabeçalho Authorization. A protecção é o limite
# de pedidos por IP, que torna impraticável varrer o banco de conteúdo em
# pouco tempo. Não substitui autenticação real.
class ExamMediaThrottle(AnonRateThrottle):
    """Limite de pedidos do media do exame (scope "exam_media": 120 por minuto), por endereço IP."""

    scope = "exam_media"

# Tem de bater certo com o "location /internal-exam-media/ { internal; ... }"
# na configuração do nginx em produção — ver exemplo no fim deste ficheiro.
_NGINX_INTERNAL_PREFIX = "/internal-exam-media/"


def serve_exam_media(request, path: str):
    """GET /exam-media/<path> — só extensões de media, nunca .txt."""
    if not ExamMediaThrottle().allow_request(request, None):
        return HttpResponse("Too many requests.", status=429)

    extension = Path(path).suffix.lower()
    if extension not in ALLOWED_EXAM_MEDIA_EXTENSIONS:
        raise Http404("Not a servable media file")

    # Segunda barreira contra sair da pasta: o caminho já resolvido tem de
    # continuar dentro de EXAM_MEDIA_ROOT. A validação de extensão acima não
    # chega — não apanha um symlink para fora da árvore nem um .mp3 colocado
    # noutro sítio.
    root = Path(settings.EXAM_MEDIA_ROOT).resolve()
    target = (root / path).resolve()
    if root not in target.parents and target != root:
        raise Http404("Invalid path")
    if not target.is_file():
        raise Http404("File not found")

    if getattr(settings, "EXAM_MEDIA_USE_ACCEL", False):
        # Produção — só a DECISÃO é do Django; o nginx trata da
        # transferência (ver bloco "internal;" na config do nginx).
        response = HttpResponse()
        response["Content-Type"] = ""  # deixa o nginx decidir pelo mime.types
        response["X-Accel-Redirect"] = _NGINX_INTERNAL_PREFIX + quote(path)
        return response

    # Dev / sem nginx à frente — django.views.static.serve já trata de
    # Range requests (essencial para <audio>/<video> conseguirem fazer
    # seek), ETag, Last-Modified, etc.
    return django_static_serve(request, path, document_root=settings.EXAM_MEDIA_ROOT)


# ─── CONFIGURAÇÃO NGINX (produção) ──────────────────────────────────────────────
# Adicionar ao server{} block, e definir EXAM_MEDIA_USE_ACCEL=True nas
# settings de produção:
#
#   location /internal-exam-media/ {
#       internal;                                      # nunca acessível directamente de fora
#       alias /caminho/absoluto/para/api/fixtures/level_exam/;
#   }
#
# "internal;" é o que garante que ninguém consegue pedir
# "/internal-exam-media/C2/uk/.../option_1.txt" directamente — o nginx
# só serve este location em resposta a um X-Accel-Redirect vindo da
# própria app, nunca a um pedido normal de um cliente.
