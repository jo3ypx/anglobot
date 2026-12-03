"""
config/django/test.py

Settings usadas pelo pytest (pytest.ini: DJANGO_SETTINGS_MODULE =
config.django.test).

Não acrescenta nada a base.py: a base de dados de testes é criada e migrada
pelo pytest-django.
"""
from .base import *  # noqa: F401, F403
