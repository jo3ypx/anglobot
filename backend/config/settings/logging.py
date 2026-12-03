"""config/settings/logging.py — configuração de logging."""
from __future__ import annotations

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "verbose": {
            "format": "{asctime} {levelname} {name} {message}",
            "style": "{",
        },
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "verbose",
        },
    },
    "loggers": {
        # Todos os loggers da app têm nomes "anglobot.<área>". A entrada
        # "anglobot" apanha-os a todos pela hierarquia de nomes do logging do
        # Python, incluindo os que vierem a existir, sem precisar de uma
        # entrada por área; as entradas mais específicas abaixo continuam a
        # ganhar para as suas próprias mensagens. Sem a entrada genérica, um
        # logger sem registo próprio ficaria no nível por omissão (WARNING) e
        # sem handler: as mensagens INFO desapareciam e as de erro saíam sem
        # timestamp nem nível.
        "anglobot": {
            "handlers": ["console"],
            "level": "INFO",
            "propagate": False,
        },
        "anglobot.auth": {
            "handlers": ["console"],
            "level": "INFO",
            "propagate": False,
        },
        "anglobot.email": {
            "handlers": ["console"],
            "level": "ERROR",
            "propagate": False,
        },
        "anglobot.security": {
            "handlers": ["console"],
            "level": "WARNING",
            "propagate": False,
        },
        "anglobot.upload": {
            "handlers": ["console"],
            "level": "WARNING",
            "propagate": False,
        },
        "django.security": {
            "handlers": ["console"],
            "level": "WARNING",
            "propagate": False,
        },
        "django.request": {
            "handlers": ["console"],
            "level": "ERROR",
            "propagate": False,
        },
        # django-axes (bloqueio de força bruta no login, ver
        # config/settings/axes.py) regista com logging.getLogger(__name__)
        # dentro dos seus próprios módulos (ex: axes.handlers.database,
        # axes.backends) — não um logger único e fixo. Uma entrada só
        # para o pai "axes" chega: qualquer "axes.<submódulo>" herda
        # automaticamente por hierarquia de nomes do Python logging,
        # mesmo mecanismo já usado para "anglobot" acima. Sem esta
        # entrada, ia tudo parar ao logger raiz, sem o formatter
        # "verbose" e sem garantia de handler.
        "axes": {
            "handlers": ["console"],
            "level": "WARNING",
            "propagate": False,
        },
    },
}
