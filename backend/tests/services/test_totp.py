"""
tests/services/test_totp.py

Os códigos TOTP do segundo factor de autenticação
(services/account/totp.py), sem base de dados: os cinco vectores oficiais da
RFC 6238, a geração do segredo, a verificação de um código com a tolerância de
relógio, o endereço que o leitor de código de barras recebe e os códigos de
recuperação.
"""
import base64
import time

import pytest

from api.services.account.totp import (
    build_provisioning_uri,
    generate_backup_codes,
    generate_totp_secret,
    totp_now,
    totp_verify,
)


class Rfc6238VectorsTests:
    """
    Os vectores oficiais do apêndice B da RFC 6238: SHA-1, com o segredo de 20
    bytes "12345678901234567890" em ASCII.
    """

    SECRET_B32 = base64.b32encode(b"12345678901234567890").decode("ascii")

    @pytest.mark.parametrize("unix_time,expected", [
        (59, "287082"),
        (1111111109, "081804"),
        (1111111111, "050471"),
        (1234567890, "005924"),
        (2000000000, "279037"),
    ])
    def test_vector_oficial_rfc6238(self, unix_time, expected):
        """Cada um dos cinco vectores da norma dá exactamente o código publicado."""
        assert totp_now(self.SECRET_B32, for_time=unix_time) == expected


class GenerateTotpSecretTests:
    """A geração do segredo."""
    def test_gera_20_bytes_decodificados(self):
        """O segredo tem 20 bytes depois de descodificado da base 32."""
        secret = generate_totp_secret()
        assert len(base64.b32decode(secret)) == 20

    def test_dois_segredos_sao_diferentes(self):
        """Duas gerações seguidas dão segredos diferentes."""
        assert generate_totp_secret() != generate_totp_secret()


class TotpVerifyTests:
    """A verificação de um código."""
    def setup_method(self):
        """Gera um segredo novo antes de cada teste."""
        self.secret = generate_totp_secret()

    def test_codigo_actual_e_aceite(self):
        """O código do momento é aceite."""
        code = totp_now(self.secret)
        assert totp_verify(self.secret, code)

    def test_tolera_desvio_de_relogio_30s(self):
        """
        Um código de uma janela à frente é aceite, para tolerar o desvio do relógio do telemóvel.
        """
        future_code = totp_now(self.secret, for_time=time.time() + 30)
        assert totp_verify(self.secret, future_code)

    def test_rejeita_desvio_de_relogio_90s(self):
        """Um código de três janelas à frente já é recusado."""
        far_future_code = totp_now(self.secret, for_time=time.time() + 90)
        assert not totp_verify(self.secret, far_future_code)

    def test_rejeita_segredo_errado(self):
        """Um código válido não passa quando verificado contra outro segredo."""
        code = totp_now(self.secret)
        other_secret = generate_totp_secret()
        assert not totp_verify(other_secret, code)

    @pytest.mark.parametrize("bad_code", ["", "abcdef", None, "12345", "1234567"])
    def test_rejeita_inputs_invalidos_sem_rebentar(self, bad_code):
        """
        Um código vazio, com letras, ausente, curto ou comprido demais é recusado sem levantar excepção.
        """
        assert not totp_verify(self.secret, bad_code)


class BuildProvisioningUriTests:
    """O endereço que a aplicação de códigos lê do código de barras."""
    def test_uri_bem_formado(self):
        """
        O endereço tem o esquema de TOTP e traz o segredo, o emissor, o número de dígitos e o período.
        """
        uri = build_provisioning_uri("JBSWY3DPEHPK3PXP", "user@example.com", issuer="AngloBot")
        assert uri.startswith("otpauth://totp/")
        assert "secret=JBSWY3DPEHPK3PXP" in uri
        assert "issuer=AngloBot" in uri
        assert "digits=6" in uri
        assert "period=30" in uri

    def test_escapa_caracteres_especiais_no_account_name(self):
        """Os caracteres especiais do nome da conta vão escapados no endereço."""
        uri = build_provisioning_uri("SECRET", "user+test@example.com")
        assert "user%2Btest%40example.com" in uri


class GenerateBackupCodesTests:
    """Os códigos de recuperação."""
    def test_gera_10_codigos_unicos_por_omissao(self):
        """Por omissão saem dez códigos, todos diferentes."""
        codes = generate_backup_codes()
        assert len(codes) == 10
        assert len(set(codes)) == 10

    def test_formato_xxxx_xxxx(self):
        """Cada código tem nove caracteres, com um hífen a meio."""
        for code in generate_backup_codes(20):
            assert len(code) == 9
            assert code[4] == "-"

    def test_sem_caracteres_ambiguos(self):
        """Os códigos não usam caracteres que se confundem entre si ao copiar à mão."""
        for code in generate_backup_codes(50):
            for ch in "O0I1":
                assert ch not in code

    def test_1000_codigos_sem_colisao(self):
        """Mil códigos gerados de uma vez saem todos diferentes."""
        codes = generate_backup_codes(1000)
        assert len(set(codes)) == 1000
