"""
tests/services/test_password_validation.py

O validador próprio da password (api/core/password_validation.py): recusa
palavras do contexto da aplicação.
"""
import pytest
from django.core.exceptions import ValidationError

from api.core.password_validation import ContextWordValidator

PALAVRAS = ["anglobot", "anglo", "english", "ingles"]


class ContextWordTests:
    """O validador de palavras do contexto."""

    def test_comparacao_ignora_maiusculas_e_acentos(self):
        """A palavra é encontrada em qualquer caixa, com ou sem acentos, e em qualquer posição."""
        validator = ContextWordValidator(words=PALAVRAS)
        for password in ("anglobot2026", "AngloBot2026", "o meu Inglês diário", "xxANGLOxx"):
            with pytest.raises(ValidationError) as error:
                validator.validate(password)
            assert error.value.code == "password_context_word", password

    def test_passwords_sem_palavras_do_contexto_passam(self):
        """Uma password sem nenhuma das palavras não levanta erro."""
        validator = ContextWordValidator(words=PALAVRAS)
        for password in ("chuva janela verde", "Xilofone2024k", "  espaços  ", ""):
            validator.validate(password)

    def test_sem_palavras_configuradas_nao_recusa_nada(self):
        """Sem palavras em OPTIONS, o validador deixa passar tudo."""
        ContextWordValidator().validate("anglobot2026")
