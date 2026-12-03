"""
config/settings/security_headers.py

Headers de segurança HTTPS/HSTS — só se aplicam em produção (DEBUG=False).
Em desenvolvimento (DEBUG=True) estas flags são ignoradas pelo Django.
Em produção, garantir que o servidor (nginx/caddy) termina o TLS e passa
X-Forwarded-Proto ao Django.

NOTA: DEBUG é recalculado aqui a partir do mesmo env var lido em
config/django/base.py, em vez de importado de lá — evitaria um import
circular (base.py é quem importa este ficheiro, no fim, via
`from config.settings.security_headers import *`). A fonte de verdade
continua a ser uma única variável de ambiente (DEBUG).
"""
from __future__ import annotations

from ..env import env, env_bool, env_list

# Lido outra vez aqui porque este ficheiro é importado antes de o valor de
# config/django/base.py estar disponível neste espaço de nomes.
DEBUG = env_bool("DEBUG", False)

if not DEBUG:
    SECURE_SSL_REDIRECT = True
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SECURE_HSTS_SECONDS = 31536000          # 1 ano
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = True
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_CONTENT_TYPE_NOSNIFF = True
    X_FRAME_OPTIONS = "DENY"
    # Restringir ALLOWED_HOSTS em produção via .env
    # split(",") directo, sem filtrar strings vazias: sem a variável
    # definida fica [""], e não o [] que o env_list daria. O efeito prático
    # é o mesmo, porque production.py recusa arrancar nos dois casos.
    ALLOWED_HOSTS = env("ALLOWED_HOSTS", "").split(",")
    # Sem valor por omissão: o projecto não está preso a nenhuma plataforma
    # de hosting, e um domínio escrito no código seria confiado em silêncio.
    # Sem a variável de ambiente fica [], e config/django/production.py
    # recusa arrancar nesse caso (ImproperlyConfigured).
    CSRF_TRUSTED_ORIGINS = env_list("CSRF_TRUSTED_ORIGINS", "")
