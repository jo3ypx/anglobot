"""
config/django/local.py

Overrides para desenvolvimento local. Vazio por agora — todo o
comportamento específico de ambiente já é controlado por variáveis de
ambiente dentro de base.py e config/settings/*.py (ex: DEBUG=True
localmente desactiva os headers HTTPS/HSTS em security_headers.py).

Usar este ficheiro (aponta manage.py para "config.django.local") se um
dia for necessário overrides que só façam sentido em dev e não caibam
numa variável de ambiente — ex: adicionar "debug_toolbar" a
INSTALLED_APPS/MIDDLEWARE só localmente.

Ao contrário de production.py, não faz sentido este ficheiro ter
asserts de segurança — dev é precisamente o ambiente onde DEBUG=True e
ALLOWED_HOSTS permissivo são esperados, não erros a apanhar.
"""
from .base import *  # noqa: F401, F403
