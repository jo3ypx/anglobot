"""
api/views/roadmap_media.py

Serve o conteúdo de media do Progress Check e das Lessons
(áudios/imagens) a partir de settings.ROADMAP_MEDIA_ROOTS — ver
config/urls.py, "/roadmap-media/<root_name>/<path>".

Não é uma cópia de exam_media.py: é a mesma disciplina de segurança
(allowlist de extensões, protecção de path traversal, X-Accel-Redirect em
produção) numa view só, parametrizada por `root_name`, que serve todas as
árvores de media do percurso em vez de uma view por árvore. O exam_media.py
serve a sua (EXAM_MEDIA_ROOT, "/exam-media/") e não tem acoplamento com
este ficheiro.

Sem estas rotas, as imagens do Speaking Exercise 1 do Progress Check
(option_1.png/option_2.png, CP1B p.104) ficam sem URL que as sirva, mesmo
estando carregadas em ProgressCheckExercise.content.
"""
from __future__ import annotations

from pathlib import Path
from urllib.parse import quote

from django.conf import settings
from django.http import Http404, HttpResponse
from django.views.static import serve as django_static_serve
from rest_framework.throttling import AnonRateThrottle

# Mesma allowlist do exam_media.py — extensões de media realmente
# usadas pelo conteúdo (áudio + imagem). Qualquer coisa fora disto
# (nomeadamente ".txt"/".json", que têm o conteúdo e as respostas
# certas) devolve 404, mesmo que o ficheiro exista fisicamente.
ALLOWED_ROADMAP_MEDIA_EXTENSIONS = {
    ".mp3", ".wav", ".m4a", ".ogg",
    ".png", ".jpg", ".jpeg", ".webp",
}

class RoadmapMediaThrottle(AnonRateThrottle):
    """
    Limite de pedidos do media do roadmap (scope "roadmap_media": 120 por
    minuto), por endereço IP.

    Pelo mesmo motivo de views/exam/exam_media.py, o endpoint não pode exigir
    autenticação: uma tag <audio> ou <img> não envia o cabeçalho Authorization.
    O limite dificulta varrer o conteúdo, mas não substitui autenticação.
    """

    scope = "roadmap_media"

# Tem de bater certo com os "location /internal-roadmap-media-<root>/ { internal; ... }"
# na configuração do nginx em produção — ver exemplo no fim deste ficheiro.
_NGINX_INTERNAL_PREFIX = "/internal-roadmap-media-{root_name}/"


def serve_roadmap_media(request, root_name: str, path: str):
    """GET /roadmap-media/<root_name>/<path> — root_name tem de ser uma
    chave de settings.ROADMAP_MEDIA_ROOTS ("progress-check" ou "lesson");
    qualquer outro valor devolve 404 imediatamente, antes de tocar no
    filesystem."""
    if not RoadmapMediaThrottle().allow_request(request, None):
        return HttpResponse("Too many requests.", status=429)

    root_path = settings.ROADMAP_MEDIA_ROOTS.get(root_name)
    if not root_path:
        raise Http404("Unknown media root")

    extension = Path(path).suffix.lower()
    if extension not in ALLOWED_ROADMAP_MEDIA_EXTENSIONS:
        raise Http404("Not a servable media file")

    # Segunda barreira contra sair da pasta, igual à de exam_media.py: o
    # caminho já resolvido tem de continuar dentro do root correspondente.
    root = Path(root_path).resolve()
    target = (root / path).resolve()
    if root not in target.parents and target != root:
        raise Http404("Invalid path")
    if not target.is_file():
        raise Http404("File not found")

    if getattr(settings, "ROADMAP_MEDIA_USE_ACCEL", False):
        response = HttpResponse()
        response["Content-Type"] = ""  # deixa o nginx decidir pelo mime.types
        response["X-Accel-Redirect"] = (
            _NGINX_INTERNAL_PREFIX.format(root_name=root_name) + quote(path)
        )
        return response

    return django_static_serve(request, path, document_root=root_path)


# ─── CONFIGURAÇÃO NGINX (produção) ──────────────────────────────────────────────
# Um bloco "internal;" por root_name (mesmo princípio do exam_media.py),
# com ROADMAP_MEDIA_USE_ACCEL=True nas settings de produção:
#
#   location /internal-roadmap-media-progress-check/ {
#       internal;
#       alias /caminho/absoluto/para/api/fixtures/dashboard/roadmap/progress_check/;
#   }
#   location /internal-roadmap-media-lesson/ {
#       internal;
#       alias /caminho/absoluto/para/api/fixtures/dashboard/roadmap/lesson/;
#   }
#   location /internal-roadmap-media-practice/ {
#       internal;
#       alias /caminho/absoluto/para/api/fixtures/dashboard/practice/;
#   }
