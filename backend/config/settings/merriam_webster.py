"""config/settings/merriam_webster.py — a chave da API do dicionário Merriam-Webster.

Usada pela Word of the Day na edição americana
(services/curriculum/dictionary.py). Sem chave, a definição vem do modelo.
"""
from __future__ import annotations

from ..env import env

# A chave, vinda do ambiente. Vazia por omissão: sem ela, a definição da
# palavra do dia na edição americana vem do modelo de linguagem.
MERRIAM_WEBSTER_API_KEY = env("MERRIAM_WEBSTER_API_KEY", "")
