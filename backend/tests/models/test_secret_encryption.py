"""
tests/models/test_secret_encryption.py

Encriptação em repouso dos segredos curtos (core/secret_encryption.py e
models/fields.py:EncryptedCharField), aplicada ao segredo TOTP.

O teste que importa é o último: lê a coluna em SQL puro e confirma que o
segredo **não** está lá em claro. É isso que muda o que um dump da base de
dados vale para um atacante.
"""
import pytest

from api.core.secret_encryption import PREFIX, decrypt_secret, encrypt_secret
from api.models import UserProfile


class SecretEncryptionTests:
    """A encriptação e a desencriptação de um segredo curto."""
    def test_ida_e_volta(self):
        """
        O valor encriptado leva o prefixo que o identifica, não contém o segredo em claro, e desencriptado dá
        o original.
        """
        encrypted = encrypt_secret("JBSWY3DPEHPK3PXP")
        assert encrypted.startswith(PREFIX)
        assert "JBSWY3DPEHPK3PXP" not in encrypted
        assert decrypt_secret(encrypted) == "JBSWY3DPEHPK3PXP"

    def test_o_vazio_continua_vazio(self):
        """Encriptar ou desencriptar uma string vazia devolve string vazia."""
        assert encrypt_secret("") == ""
        assert decrypt_secret("") == ""

    def test_nao_encripta_duas_vezes(self):
        """Encriptar um valor já encriptado devolve-o tal como está."""
        once = encrypt_secret("JBSWY3DPEHPK3PXP")
        assert encrypt_secret(once) == once

    def test_valor_antigo_em_claro_e_devolvido_como_esta(self):
        # Contas que já tinham 2FA activa antes da encriptação continuam a
        # funcionar; a coluna fica encriptada na gravação seguinte.
        """
        Um valor sem o prefixo é devolvido tal como está: as contas com 2FA anterior à encriptação continuam a
        funcionar, e a coluna fica encriptada na gravação seguinte.
        """
        assert decrypt_secret("JBSWY3DPEHPK3PXP") == "JBSWY3DPEHPK3PXP"

    def test_token_de_outra_chave_devolve_vazio(self):
        """
        Um valor encriptado com outra chave devolve string vazia, o que faz a verificação do 2FA recusar em
        vez de levantar excepção a meio do login.
        """
        from cryptography.fernet import Fernet

        other = Fernet(Fernet.generate_key()).encrypt(b"JBSWY3DPEHPK3PXP").decode()
        # Falha fechada: "" faz a verificação do 2FA recusar, em vez de
        # rebentar a meio do login.
        assert decrypt_secret(PREFIX + other) == ""


@pytest.mark.django_db
class TotpSecretColumnTests:
    """O que fica gravado na coluna do segredo TOTP."""
    def test_o_segredo_nao_esta_em_claro_na_base_de_dados(self, verified_user):
        """
        O código continua a ler o segredo em claro, mas a coluna lida em SQL puro traz o valor encriptado e
        não contém o segredo.
        """
        from django.db import connection

        profile = UserProfile.objects.get(user=verified_user)
        profile.totp_secret = "JBSWY3DPEHPK3PXP"
        profile.save(update_fields=["totp_secret"])

        # o código continua a ler o segredo em claro
        assert UserProfile.objects.get(pk=profile.pk).totp_secret == "JBSWY3DPEHPK3PXP"

        # a coluna, não
        with connection.cursor() as cursor:
            cursor.execute(
                f"SELECT totp_secret FROM {UserProfile._meta.db_table} WHERE id = %s",
                [profile.pk],
            )
            raw = cursor.fetchone()[0]
        assert raw.startswith(PREFIX)
        assert "JBSWY3DPEHPK3PXP" not in raw

    def test_apagar_o_segredo_deixa_a_coluna_vazia(self, verified_user):
        """Apagar o segredo deixa a coluna vazia, sem prefixo nem valor encriptado."""
        from django.db import connection

        profile = UserProfile.objects.get(user=verified_user)
        profile.totp_secret = "JBSWY3DPEHPK3PXP"
        profile.save(update_fields=["totp_secret"])
        profile.totp_secret = ""
        profile.save(update_fields=["totp_secret"])

        with connection.cursor() as cursor:
            cursor.execute(
                f"SELECT totp_secret FROM {UserProfile._meta.db_table} WHERE id = %s",
                [profile.pk],
            )
            assert cursor.fetchone()[0] == ""
