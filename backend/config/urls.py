"""
config/urls.py

Rotas do projecto: o admin, o login JWT, a API em /api/ e as duas views que
servem media.
"""
import os

from django.contrib import admin
from django.urls import path, re_path, include
from django.conf import settings
from django.conf.urls.static import static

from api.views.account.auth import CookieTokenObtainPairView
from api.views.analytics_dashboard import analytics_dashboard_view
from api.views.exam.exam_media import serve_exam_media
from api.views.roadmap_media import serve_roadmap_media

urlpatterns = [
    # Registada antes de "admin/", que é um catch-all de tudo o que comece por
    # "admin/": pela ordem inversa, o Django procuraria "analytics/" como um
    # modelo do próprio admin e não chegaria aqui. A autorização é feita dentro
    # da view, com staff_member_required.
    path("admin/analytics/", analytics_dashboard_view, name="admin-analytics"),
    path("admin/", admin.site.urls),

    # ── JWT auth ──────────────────────────────────────────────────────────────
    # Único endpoint de tokens do SimpleJWT exposto. As rotas de origem
    # api/token/refresh/ e api/token/blacklist/ não estão registadas: aceitariam
    # o refresh token no corpo do pedido, fora do cookie httpOnly. O refresh e o
    # logout são feitos por api/auth/refresh/ e api/auth/logout/, em
    # api/urls.py, que lêem o token só do cookie.
    path("api/token/", CookieTokenObtainPairView.as_view(), name="token_obtain_pair"),

    # ── App routes ────────────────────────────────────────────────────────────
    path("api-auth/", include("rest_framework.urls")),
    path("api/", include("api.urls")),
    

    # Registada sempre, não apenas com DEBUG ligado: EXAM_MEDIA_ROOT é a mesma
    # pasta que contém os .txt com as respostas do exame
    # (config/django/base.py). serve_exam_media só serve extensões de media
    # conhecidas e devolve 404 a tudo o resto, .txt incluído. Não pode ser
    # substituída pelo helper static() nem por um alias sem filtro no nginx, ou
    # as respostas do exame ficam descarregáveis.
    re_path(r"^exam-media/(?P<path>.*)$", serve_exam_media, name="exam-media"),

    # Mesma disciplina do exam-media acima: as pastas progress_check/ e lesson/
    # também têm conteúdo e respostas ao lado da media. Uma única view,
    # parametrizada por root_name, em vez de uma rota por árvore
    # (api/views/roadmap_media.py).
    re_path(
        r"^roadmap-media/(?P<root_name>[\w-]+)/(?P<path>.*)$",
        serve_roadmap_media, name="roadmap-media",
    ),
]

# Uploads dos utilizadores servidos pelo Django apenas em desenvolvimento; em
# produção são servidos pelo nginx. /exam-media/ e /roadmap-media/ não passam
# por aqui: têm views próprias, registadas acima em qualquer ambiente.
#
# ⚠️ SÓ os avatares. As outras pastas de MEDIA_ROOT são gravações de voz dos
# alunos — "recordings/" (AudioRecording), "exam_recordings/" e
# "progress_check_recordings/". O helper static() serve QUALQUER ficheiro da
# pasta que recebe, sem autenticação e sem verificar de quem é: apontá-lo a
# MEDIA_ROOT põe a voz de qualquer aluno a uma adivinha de distância, porque os
# nomes são previsíveis (speaking_<id do aluno>_<unidade>_<variante>_<n>.webm,
# exam_recordings/<id do aluno>/<id da sessão>/<pergunta>.webm).
#
# A única forma de ouvir uma gravação é /api/recordings/<id>/play/, que filtra
# por utilizador e decifra. O áudio das avaliações não tem endpoint nenhum: é
# apagado quando a nota de pronúncia está feita
# (services/user/assessment_recordings.py).
#
# A mesma disciplina vale no nginx em produção: um "location /media/" que
# aponte para MEDIA_ROOT inteiro repõe exactamente este buraco. Servir apenas
# /media/avatars/.
if settings.DEBUG:
    urlpatterns += static(
        f"{settings.MEDIA_URL}avatars/",
        document_root=os.path.join(settings.MEDIA_ROOT, "avatars"),
    )
