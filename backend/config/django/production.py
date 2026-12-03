"""
config/django/production.py

Overrides para produção. Continua "vazio" no sentido em que não duplica
nenhum valor de configuração — o guia continua a ser "tudo em base.py,
nada só em production.py". As diferenças reais de produção (HTTPS/HSTS,
ALLOWED_HOSTS restrito, CSRF_TRUSTED_ORIGINS) são inteiramente
controladas pela variável de ambiente DEBUG dentro de
config/settings/security_headers.py, pela lógica `if not DEBUG`.

Este projecto não está preso a nenhuma plataforma de hosting específica
— tudo aqui é lido de variáveis de ambiente, nunca hardcoded para um
fornecedor. Define DJANGO_SETTINGS_MODULE=config.django.production e
DEBUG=False no ambiente onde a app correr (VPS, Docker, PaaS, etc.).

Este ficheiro tem verificações de arranque ("fail fast", com
ImproperlyConfigured). Sem elas, uma variável de ambiente esquecida na
plataforma de hosting (DEBUG por definir, ALLOWED_HOSTS vazio) deixava a app
arrancar na mesma — insegura, em silêncio e sem aviso. Com elas, o arranque
(WSGI/ASGI/manage.py) falha antes de aceitar qualquer pedido, com uma
mensagem que diz exactamente o que falta corrigir.

Isto NÃO duplica a lógica de segurança (que continua toda em
security_headers.py) — só confirma que essa lógica produziu o
resultado esperado, especificamente quando este módulo de settings foi
escolhido de propósito para produção.
"""
from .base import *  # noqa: F401, F403
from django.core.exceptions import ImproperlyConfigured

# ImproperlyConfigured e não assert: o Python ignora os assert quando corre com
# -O, e as verificações desapareceriam em silêncio.
if DEBUG:  # noqa: F405
    raise ImproperlyConfigured(
        "config.django.production foi carregado com DEBUG=True. "
        "Define DEBUG=False na variável de ambiente da plataforma de "
        "hosting antes de arrancar em produção."
    )

if not ALLOWED_HOSTS or ALLOWED_HOSTS == [""]:  # noqa: F405
    raise ImproperlyConfigured(
        "ALLOWED_HOSTS está vazio em produção. Define a variável de "
        "ambiente ALLOWED_HOSTS (ex: api.anglobot.app) na plataforma de "
        "hosting — ver config/settings/security_headers.py."
    )

if not SECRET_KEY or SECRET_KEY.startswith("django-insecure-"):  # noqa: F405
    raise ImproperlyConfigured(
        "SECRET_KEY está em falta ou é o valor de desenvolvimento por "
        "omissão (.env.example). Gera uma chave real e define-a como "
        "variável de ambiente SECRET_KEY na plataforma de hosting."
    )

# CSRF_TRUSTED_ORIGINS não tem valor por omissão. Vazio em produção, nenhum
# pedido POST, PUT, PATCH ou DELETE do frontend passa a validação de CSRF, e o
# login e o registo falhariam com 403 genéricos. Falhar no arranque diz
# claramente o que está em falta.
if not CSRF_TRUSTED_ORIGINS:  # noqa: F405
    raise ImproperlyConfigured(
        "CSRF_TRUSTED_ORIGINS está vazio em produção. Define a variável de "
        "ambiente CSRF_TRUSTED_ORIGINS (ex: https://anglobot.app) na "
        "plataforma de hosting — ver config/settings/security_headers.py."
    )
