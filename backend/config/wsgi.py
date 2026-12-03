"""
config/wsgi.py

O ponto de entrada WSGI do projecto. Expõe a aplicação na variável de módulo
`application`, que é o que um servidor WSGI procura.

As settings usadas são as de `config.django.base`, a menos que a variável de
ambiente DJANGO_SETTINGS_MODULE já esteja definida.
"""

import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.django.base")

# A aplicação WSGI que o servidor procura neste módulo.
application = get_wsgi_application()
