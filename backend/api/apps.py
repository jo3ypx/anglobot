"""
api/apps.py

A configuração da aplicação `api`, que é a única aplicação do projecto.

O método ready() corre no arranque do Django e, por omissão, não faz nada.
Serve só para carregar antecipadamente as vozes do motor de síntese de fala
quando isso for pedido por variável de ambiente.
"""
import os

from django.apps import AppConfig
from django.conf import settings


class ApiConfig(AppConfig):
    """Configuração da aplicação `api`."""

    # Tipo por omissão da chave primária dos modelos desta aplicação.
    default_auto_field = "django.db.models.BigAutoField"
    # Nome do pacote da aplicação.
    name = "api"
    # Nome apresentado no Django admin.
    verbose_name = "API"

    def ready(self):
        """
        Carrega antecipadamente as vozes do Piper, se isso for pedido.

        Está desligado por omissão porque o Django corre este método também
        nos comandos de gestão, nas migrações e em cada recarga automática do
        servidor de desenvolvimento, e carregar as vozes é lento. Liga-se com
        a variável de ambiente ANGLOBOT_PRELOAD_PIPER=True.

        Nenhuma falha a carregar uma voz impede o arranque: o que não for
        carregado aqui é carregado à primeira utilização.
        """
        if os.environ.get("ANGLOBOT_PRELOAD_PIPER", "False") != "True":
            return

        try:
            # A configuração do motor Piper vive toda no serviço de TTS.
            from .services.tts.tts import PIPER_MODELS_DIR, VOICE_MODELS, _piper_voice_cache
            from piper import PiperVoice

            loaded = []
            for model_name in VOICE_MODELS.values():
                model_path = os.path.join(PIPER_MODELS_DIR, f"{model_name}.onnx")
                if model_path not in _piper_voice_cache and os.path.exists(model_path):
                    try:
                        _piper_voice_cache[model_path] = PiperVoice.load(model_path)
                        loaded.append(model_name)
                    except Exception as exc:
                        print(f"[Piper] Failed to pre-load {model_name}: {exc}")

            unique = sorted(set(loaded))
            if unique and getattr(settings, "DEBUG", False):
                print(f"[Piper] Pre-loaded {len(unique)} voice(s): {', '.join(unique)}")
        except Exception as exc:
            if getattr(settings, "DEBUG", False):
                print(f"[Piper] Pre-warm skipped: {exc}")
