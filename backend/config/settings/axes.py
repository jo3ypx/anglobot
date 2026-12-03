"""config/settings/axes.py — django-axes (protecção contra brute-force de login)."""
from __future__ import annotations

from datetime import timedelta

from ..env import env_int

# Tentativas de entrada falhadas antes de o endereço de origem ficar
# bloqueado. O que é contado vem do AXES_LOCKOUT_PARAMETERS, que não está
# definido aqui e por isso fica no valor por omissão do django-axes,
# ["ip_address"]: o bloqueio é por endereço e não por conta, e é o mesmo
# exista ou não a conta tentada.
AXES_FAILURE_LIMIT = 5
# Quanto tempo o endereço fica bloqueado.
AXES_COOLOFF_TIME = timedelta(minutes=15)
# Sem função própria de bloqueio: responde o handler por omissão.
AXES_LOCKOUT_CALLABLE = None
# Um login com êxito põe a contagem de falhas a zero.
AXES_RESET_ON_SUCCESS = True
# O bloqueio vale também para o Django admin.
AXES_ENABLE_ADMIN = True

# Quantos proxies existem à frente do servidor. Com zero, o endereço do
# cliente é o da ligação; com mais, conta-se para trás no cabeçalho.
AXES_IPWARE_PROXY_COUNT = env_int("AXES_PROXY_COUNT", 0)
# Onde procurar o endereço do cliente, por ordem de preferência.
AXES_IPWARE_META_PRECEDENCE_ORDER = [
    "HTTP_X_FORWARDED_FOR",
    "REMOTE_ADDR",
]
