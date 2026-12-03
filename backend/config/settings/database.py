"""config/settings/database.py — configuração da base de dados Postgres."""
from __future__ import annotations

import dj_database_url

from ..env import env

# A ligação à base de dados num só endereço. Quando não está definida, os
# campos são lidos um a um das variáveis DB_*.
DATABASE_URL = env("DATABASE_URL")

if DATABASE_URL:
    DATABASES = {
        "default": dj_database_url.config(
            default=DATABASE_URL,
            conn_max_age=600,
        )
    }
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": env("DB_NAME"),
            "USER": env("DB_USER"),
            "PASSWORD": env("DB_PASSWORD"),
            "HOST": env("DB_HOST"),
            "PORT": env("DB_PORT"),
        }
    }
