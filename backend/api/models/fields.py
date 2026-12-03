"""
api/models/fields.py

Campos de modelo próprios da app.

`EncryptedCharField` guarda o valor encriptado na base de dados e devolve-o em
claro ao código (core/secret_encryption.py). Usado no segredo TOTP, que o
servidor precisa de ler para recalcular o código esperado e que por isso não
pode ser hasheado.

A encriptação é feita no campo e não nos serviços: qualquer caminho que grave
ou leia a coluna passa por aqui. Em contrapartida, a coluna não serve para
filtros — `filter(campo=valor)` compara o valor dado com o texto encriptado e
não encontra nada.
"""
from __future__ import annotations

from django.db import models

from ..core.secret_encryption import decrypt_secret, encrypt_secret


class EncryptedCharField(models.CharField):
    """CharField encriptado na base de dados e em claro para o código Python."""

    def from_db_value(self, value, expression, connection):  # noqa: ARG002
        """Decifra o valor lido da base de dados; None passa sem alteração."""
        if value is None:
            return value
        return decrypt_secret(value)

    def get_prep_value(self, value):
        """Encripta o valor antes de o gravar; None passa sem alteração."""
        value = super().get_prep_value(value)
        if value is None:
            return value
        return encrypt_secret(str(value))
