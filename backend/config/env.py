"""
config/env.py

Carrega o .env e expõe pequenos helpers de leitura de variáveis de
ambiente, usados por config/django/base.py e config/settings/*.py.

NOTA (desvio deliberado): este projecto usa python-dotenv + os.getenv
(ver requirements.txt) em vez de django-environ, para não acrescentar uma
dependência só por isto. O comportamento é equivalente: ambos carregam o .env e
lêem variáveis de ambiente, com fallback para um valor por omissão.
"""
from __future__ import annotations

from pathlib import Path

from dotenv import load_dotenv

# config/env.py -> config/ -> raiz do projecto (onde vive o .env, ao
# lado de manage.py). Um nível a menos do que config/django/base.py,
# porque este ficheiro está directamente em config/, não em
# config/django/.
BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")


def env(key: str, default: str | None = None) -> str | None:
    """Valor da variável de ambiente, ou o valor por omissão se não estiver definida."""
    import os
    return os.getenv(key, default)


def env_bool(key: str, default: bool = False) -> bool:
    """Variável de ambiente lida como booleano."""
    import os
    # Aceita as escritas comuns de verdadeiro ("true", "1", "yes", "on"),
    # ignorando maiúsculas e espaços. Um valor não reconhecido conta como
    # False.
    raw = os.getenv(key, str(default))
    return raw.strip().lower() in ("true", "1", "yes", "on")


def env_int(key: str, default: int = 0) -> int:
    """
    Variável de ambiente lida como inteiro.

    Um valor que não seja um número levanta ValueError: a configuração falha no
    arranque em vez de correr com um valor errado.
    """
    import os
    return int(os.getenv(key, str(default)))


def env_list(key: str, default: str = "") -> list[str]:
    """
    Variável de ambiente lida como lista separada por vírgulas, sem espaços à
    volta de cada item e sem itens vazios.
    """
    import os
    return [item.strip() for item in os.getenv(key, default).split(",") if item.strip()]
