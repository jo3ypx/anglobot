"""
tests/services/test_us_spelling.py

A lista de grafia britânica → americana (services/curriculum/us_spelling.py),
que deixa o Free Dictionary servir de segunda fonte numa conta US.

O que importa provar não é só que *colour* vira *color*: é que nada fora da
lista é tocado. As palavras das famílias -our, -ise e -re que **não** mudam em
americano são o teste que uma conversão por regras falharia.
"""
import pytest

from api.services.curriculum.us_spelling import to_us_spelling

pytestmark = pytest.mark.django_db


class ConversaoTests:
    """As palavras da lista passam à forma americana."""

    @pytest.mark.parametrize(
        "britanico, americano",
        [
            ("colour", "color"),
            ("centre", "center"),
            ("organise", "organize"),
            ("analysed", "analyzed"),
            ("defence", "defense"),
            ("catalogue", "catalog"),
            ("travelling", "traveling"),
            ("jewellery", "jewelry"),
            ("programme", "program"),
            ("tyre", "tire"),
        ],
    )
    def test_uma_palavra_da_lista_muda(self, britanico, americano):
        """Cada par da lista é convertido."""
        assert to_us_spelling(britanico) == americano

    def test_uma_frase_inteira_muda_so_o_que_esta_na_lista(self):
        """Numa frase, as palavras da lista mudam e as outras ficam."""
        frase = "The colour of the theatre centre was a marvellous grey."
        assert to_us_spelling(frase) == "The color of the theater center was a marvelous gray."

    def test_a_caixa_da_palavra_original_mantem_se(self):
        """Uma palavra no início da frase ou em maiúsculas não perde a forma."""
        assert to_us_spelling("Colour") == "Color"
        assert to_us_spelling("COLOUR") == "COLOR"
        assert to_us_spelling("colour") == "color"


class ExcepcoesTests:
    """O que uma conversão por regras estragaria."""

    @pytest.mark.parametrize(
        "palavra",
        [
            # -our que não vira -or.
            "glamour", "flour", "tour", "contour", "velour",
            # -ise que não vira -ize.
            "advertise", "surprise", "exercise", "compromise", "franchise", "wise",
            # -re que não vira -er.
            "genre", "acre", "massacre", "mediocre", "sincere",
            # -ogue que não vira -og.
            "vogue", "rogue",
        ],
    )
    def test_uma_palavra_fora_da_lista_fica_como_esta(self, palavra):
        """Uma palavra que não está na lista não é tocada."""
        assert to_us_spelling(palavra) == palavra

    def test_uma_palavra_dentro_de_outra_nao_muda(self):
        """Só palavras inteiras: *colourless* está na lista, *discolouration* não."""
        assert to_us_spelling("discolouration") == "discolouration"

    def test_texto_vazio_passa(self):
        """Um campo vazio não rebenta nem inventa texto."""
        assert to_us_spelling("") == ""
