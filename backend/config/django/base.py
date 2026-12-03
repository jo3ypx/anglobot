"""
config/django/base.py

Settings principais do Django — tudo o que é comum a todos os
ambientes. Diferenças de comportamento por ambiente são controladas por
variáveis de ambiente (ver config/settings/security_headers.py para o
exemplo mais claro: DEBUG decide o que se aplica, não qual ficheiro de
settings é importado) — não por overrides em local.py/production.py.

Estrutura:
  config/django/  — settings específicas do Django (este ficheiro + variantes por ambiente)
  config/settings/ — configuração de cada integração/3rd-party, um ficheiro por integração
"""
from __future__ import annotations

import os
from pathlib import Path

from ..env import env, env_bool

# config/django/base.py -> config/django -> config -> raiz do projecto
BASE_DIR = Path(__file__).resolve().parent.parent.parent

# Chave de assinatura do Django, obrigatória e sem valor por omissão.
SECRET_KEY = env("SECRET_KEY")
# Modo de desenvolvimento. Desligado por omissão, para um esquecimento não
# expor um servidor em produção.
DEBUG = env_bool("DEBUG", False)

# Os nomes de domínio por que o servidor responde. A filtragem é feita à
# frente, pelo servidor web.
ALLOWED_HOSTS = ["*"]

# O site único do projecto, exigido pela app `sites` do Django.
SITE_ID = 1

# ─── INSTALLED APPS ────────────────────────────────────────────────────────────

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.sites",
    # Third-party
    "django_extensions",
    "rest_framework",
    "corsheaders",
    "axes",
    "rest_framework_simplejwt.token_blacklist",
    # App
    "api",
]

# ─── MIDDLEWARE ─────────────────────────────────────────────────────────────────

MIDDLEWARE = [
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "axes.middleware.AxesMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    # CSP + Cache-Control (ver api/core/middleware.py). A fase de
    # resposta do middleware corre de BAIXO para CIMA desta lista —
    # por estar no fim, é o primeiro a mexer na resposta que vem da
    # view, não o último. Como usa setdefault() e nenhum dos outros
    # middleware mexe nestes dois headers, a posição exacta na lista
    # não muda o resultado final — mas fica aqui por ser o middleware
    # mais próximo da view/API em si.
    "api.core.middleware.SecurityHeadersMiddleware",
]

# A autenticação passa por estes três, por esta ordem: o bloqueio por
# tentativas, o login por username ou email com o email verificado, e o do
# Django para o resto.
AUTHENTICATION_BACKENDS = [
    "axes.backends.AxesStandaloneBackend",
    "api.services.account.login_gate_backend.EmailOrUsernameBackend",
    "django.contrib.auth.backends.ModelBackend",
]

# O módulo onde começam as rotas.
ROOT_URLCONF = "config.urls"

# Os templates são usados só pelo Django admin e pelo painel de analytics: a
# aplicação do aluno é servida pelo frontend.
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        # A pasta de templates da app "api" vem à frente do carregador das
        # apps, que segue a ordem do INSTALLED_APPS e encontraria primeiro os
        # templates do django.contrib.admin. É isto que faz o
        # api/templates/admin/base_site.html sobrepor-se ao do Django.
        "DIRS": [BASE_DIR / "api" / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

# O ponto de entrada WSGI.
WSGI_APPLICATION = "config.wsgi.application"

# ─── PASSWORD VALIDATION ────────────────────────────────────────────────────────

# ─── PASSWORD HASHING ──────────────────────────────────────────────────────────
# Argon2 é o algoritmo recomendado pelo OWASP — mais resistente a ataques GPU.
# Passwords existentes (PBKDF2) continuam a funcionar e são migradas
# automaticamente para Argon2 no próximo login do utilizador.
PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.Argon2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2SHA1PasswordHasher",
]

AUTH_PASSWORD_VALIDATORS = [
    # Recusa passwords parecidas com o username, o email e o nome da conta.
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 8}},
    # Recusa as 19 640 passwords mais usadas, da lista que o Django traz.
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    # Recusa passwords só de algarismos.
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
    # Recusa passwords que contenham palavras do contexto da aplicação
    # (api/core/password_validation.py). A comparação ignora maiúsculas e
    # acentos e procura a palavra dentro da password.
    {
        "NAME": "api.core.password_validation.ContextWordValidator",
        "OPTIONS": {"words": ["anglobot", "anglo", "english", "ingles"]},
    },
]

# ─── INTERNATIONALISATION ───────────────────────────────────────────────────────

# A língua do Django admin.
LANGUAGE_CODE = "en-us"
# As datas são guardadas e comparadas em UTC; o dia local do aluno é calculado
# a partir do fuso que ele envia (services/user/study_time.py).
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

# ─── STATIC & MEDIA ─────────────────────────────────────────────────────────────

# Onde os ficheiros estáticos do admin são servidos e recolhidos.
STATIC_URL = "static/"
STATIC_ROOT = os.path.join(BASE_DIR, "staticfiles")
# Os ficheiros enviados vão para o disco; os estáticos são comprimidos e
# servidos com o nome versionado.
STORAGES = {
    "default": {
        "BACKEND": "django.core.files.storage.FileSystemStorage",
    },
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage",
    },
}

# Onde os ficheiros enviados pelos alunos (avatares, gravações) são servidos e
# guardados.
MEDIA_URL = "/media/"
MEDIA_ROOT = os.path.join(BASE_DIR, "media")

# Conteúdo fixo do exame: áudios do Listening, imagens do Reading & Use of
# English e fotos do Speaking. Vem com o código e não muda por utilizador, por
# isso vive em api/fixtures/ e não em MEDIA_ROOT, que fica reservado aos
# uploads reais (avatares e gravações).
#
# Os áudios e as imagens ficam na mesma pasta que os .txt a que pertencem (por
# exemplo option_1.txt e option_1_extract_1.mp3 juntos), por isso
# EXAM_MEDIA_ROOT aponta para a mesma pasta que o loader usa para os .txt
# (FIXTURES_DIR, em load_exam_exercises.py).
#
# ⚠️ Por causa disto, "/exam-media/" NUNCA pode servir esta pasta
# directamente com o helper genérico django.conf.urls.static.static()
# (que serve QUALQUER ficheiro, sem filtro) — os .txt têm as RESPOSTAS
# CERTAS do exame, e ficariam descarregáveis sem autenticação nenhuma.
# Ver config/urls.py: usa-se uma view própria (serve_exam_media, em
# api/views/exam/exam_media.py) que só serve extensões de media conhecidas
# (mp3/imagens) e devolve 404 para tudo o resto, incluindo .txt.
EXAM_MEDIA_URL = "/exam-media/"
EXAM_MEDIA_ROOT = os.path.join(BASE_DIR, "api", "fixtures", "dashboard", "roadmap", "level_exam")

# Pastas de media do Progress Check, das lições e do banco do Practice, pela
# mesma razão do EXAM_MEDIA_ROOT acima: o áudio e as imagens ficam ao lado dos
# ficheiros de conteúdo e de respostas. Uma só view
# (api/views/roadmap_media.py:serve_roadmap_media), parametrizada por
# "root_name", serve as três com a mesma lista de extensões permitidas e a
# mesma protecção de caminho.
ROADMAP_MEDIA_ROOTS = {
    "progress-check": os.path.join(BASE_DIR, "api", "fixtures", "dashboard", "roadmap", "progress_check"),
    "lesson": os.path.join(BASE_DIR, "api", "fixtures", "dashboard", "roadmap", "lesson"),
    # Ficheiros de apoio dos exercícios do banco do Practice (áudio dos
    # listenings); os .txt ficam de fora pela allowlist de extensões.
    "practice": os.path.join(BASE_DIR, "api", "fixtures", "dashboard", "practice"),
}

# Entrega do media do exame pelo nginx, com X-Accel-Redirect. False em
# desenvolvimento, onde o Django serve o ficheiro directamente. Em produção
# define-se True por variável de ambiente e configura-se o "location
# /internal-exam-media/ { internal; ... }" no nginx — o bloco exacto está no
# fim de api/views/exam/exam_media.py.
EXAM_MEDIA_USE_ACCEL = env_bool("EXAM_MEDIA_USE_ACCEL", False)

# Mesma lógica do EXAM_MEDIA_USE_ACCEL acima, para os roots de
# roadmap (progress_check/lesson) — variável de ambiente PRÓPRIA e
# separada, para poder activar/desactivar cada uma independentemente
# em produção (ex: activar para o exame antes de activar para o resto,
# durante um rollout faseado).
ROADMAP_MEDIA_USE_ACCEL = env_bool("ROADMAP_MEDIA_USE_ACCEL", False)

# ─── UPLOAD LIMITS ─────────────────────────────────────────────────────────────
# Limite global de 10 MB por upload (avatar, recordings, etc.)
# Para ficheiros maiores (ex: áudio do exame), servir directamente via storage.
DATA_UPLOAD_MAX_MEMORY_SIZE = 10 * 1024 * 1024   # 10 MB
FILE_UPLOAD_MAX_MEMORY_SIZE = 10 * 1024 * 1024   # 10 MB
# Avatar especificamente: validado também na view (views/account/profile.py)
AVATAR_MAX_SIZE_MB = 2

# ─── DJANGO-EXTENSIONS ─────────────────────────────────────────────────────────────
# Opções do django-extensions para desenhar o diagrama dos modelos.
GRAPH_MODELS = {
  'all_applications': True,
  'group_models': True,
}

# ─── INTEGRAÇÕES (config/settings/) ─────────────────────────────────────────────
# Cada ficheiro cuida de uma integração/3rd-party. Importados no fim,
# tal como o guia recomenda, para que tudo fique disponível neste
# módulo (o que o Django efectivamente usa como "settings").

from ..settings.database import *  # noqa: E402, F401, F403
from ..settings.rest_framework import *  # noqa: E402, F401, F403
from ..settings.jwt import *  # noqa: E402, F401, F403
from ..settings.axes import *  # noqa: E402, F401, F403
from ..settings.cors import *  # noqa: E402, F401, F403
from ..settings.email import *  # noqa: E402, F401, F403
from ..settings.hcaptcha import *  # noqa: E402, F401, F403
from ..settings.merriam_webster import *  # noqa: E402, F401, F403
from ..settings.security_headers import *  # noqa: E402, F401, F403
from ..settings.logging import *  # noqa: E402, F401, F403
from ..settings.audio_encryption import *  # noqa: E402, F401, F403
from ..settings.secret_encryption import *  # noqa: E402, F401, F403
from ..settings.feature_flags import *  # noqa: E402, F401, F403
