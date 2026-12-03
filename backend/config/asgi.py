"""
config/asgi.py

O ponto de entrada ASGI do projecto. Expõe a aplicação na variável de módulo
`application`, que é o que um servidor ASGI procura.

As settings usadas são as de `config.django.base`, a menos que a variável de
ambiente DJANGO_SETTINGS_MODULE já esteja definida.
"""

import os

from django.core.asgi import get_asgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.django.base")

# A aplicação ASGI que o servidor procura neste módulo.
application = get_asgi_application()
