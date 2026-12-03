#!/usr/bin/env python
"""
backend/manage.py

O ponto de entrada dos comandos de gestão do Django (`python manage.py ...`).
Corre-se sempre a partir desta pasta, porque é daqui que o pacote `config` é
importável.

As settings usadas são as de `config.django.base`, a menos que a variável de
ambiente DJANGO_SETTINGS_MODULE já esteja definida.
"""
import os
import sys


def main():
    """Aponta o Django para as settings do projecto e entrega-lhe a linha de comando."""
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.django.base")
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        # A mensagem fica em inglês: é a do esqueleto do Django e é o texto
        # que aparece em qualquer resultado de pesquisa sobre este erro.
        raise ImportError(
            "Couldn't import Django. Are you sure it's installed and "
            "available on your PYTHONPATH environment variable? Did you "
            "forget to activate a virtual environment?"
        ) from exc
    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()
