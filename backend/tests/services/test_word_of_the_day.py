"""
tests/services/test_word_of_the_day.py

A palavra do dia (services/curriculum/dictionary.py): a escolha da palavra no
word bank, as duas APIs de dicionário consultadas conforme a variante, o recurso
ao modelo quando a API não devolve nada, e a entrada única por (data, nível,
variante) que todos os alunos dessa combinação partilham.

As bordas são substituídas: o `urlopen` e o `ollama_chat` nunca saem da máquina.
Os testes da escolha da palavra e da persistência usam base de dados.
"""
import datetime
import json
import urllib.error
import urllib.request

import pytest

from api.services.curriculum import dictionary

HOJE = datetime.date(2026, 1, 15)


# ─── BORDAS SUBSTITUÍDAS ──────────────────────────────────────────────────────

class _FakeResponse:
    """O que o `urlopen` devolve: um `read()` e o protocolo do `with`."""

    def __init__(self, payload):
        """Guarda o corpo da resposta já em bytes."""
        self._corpo = json.dumps(payload).encode("utf-8")

    def read(self):
        """O corpo da resposta."""
        return self._corpo

    def __enter__(self):
        """Entra no `with` devolvendo-se a si próprio."""
        return self

    def __exit__(self, *_):
        """Sai do `with` sem engolir excepções."""
        return False


def _urlopen_devolve(monkeypatch, payload):
    """Põe o `urlopen` a devolver este JSON. Devolve a lista dos URLs pedidos."""
    pedidos: list[str] = []

    def falso(req, timeout=None):
        pedidos.append(req.full_url)
        return _FakeResponse(payload)

    monkeypatch.setattr(urllib.request, "urlopen", falso)
    return pedidos


def _urlopen_rebenta(monkeypatch, erro):
    """Põe o `urlopen` a levantar este erro."""

    def falso(req, timeout=None):
        raise erro

    monkeypatch.setattr(urllib.request, "urlopen", falso)


def _ollama_devolve(monkeypatch, *conteudos):
    """
    Põe o `ollama_chat` a devolver estes textos, um por chamada, repetindo o
    último quando as chamadas forem mais do que os textos. Devolve a lista dos
    argumentos de cada chamada.
    """
    chamadas: list[dict] = []
    restantes = list(conteudos)

    def falso(**kwargs):
        chamadas.append(kwargs)
        texto = restantes.pop(0) if restantes else conteudos[-1]
        return {"message": {"content": texto}}

    monkeypatch.setattr(dictionary, "ollama_chat", falso)
    return chamadas


def _ollama_rebenta(monkeypatch):
    """Põe o `ollama_chat` a falhar."""

    def falso(**kwargs):
        raise RuntimeError("modelo em baixo")

    monkeypatch.setattr(dictionary, "ollama_chat", falso)


@pytest.fixture(autouse=True)
def _cache_limpa():
    """
    Esvazia a cache de definições antes e depois de cada teste.

    Ela vive ao nível do módulo e sobrevive a qualquer teste: sem isto, um
    teste que já tivesse pedido a definição de uma palavra deixava a resposta
    pronta para o seguinte, e o seguinte deixava de chamar a API que queria
    testar.
    """
    dictionary._definition_cache.clear()
    yield
    dictionary._definition_cache.clear()


def _palavra(**campos):
    """Uma entrada do word bank, com valores por omissão que os testes alteram."""
    from api.models import WordBankEntry

    valores = {
        "word": "beam", "word_type": "noun", "level": "A1", "variant": "UK",
        "is_phrasal_verb": False, "is_idiom": False, "source_list": "oxford_3000",
    }
    valores.update(campos)
    return WordBankEntry.objects.create(**valores)


# ─── RESPOSTAS DE EXEMPLO DAS DUAS APIS ───────────────────────────────────────

# A forma do Merriam-Webster: a fonética na notação própria deles, o plural no
# campo das flexões e o exemplo enterrado na árvore das definições, com as
# marcas de formatação ({it}, {b}, …) por limpar.
MW_ENTRADA = {
    "hwi": {"prs": [{"mw": "ˈbēm"}]},
    "fl": "noun",
    "ins": [{"il": "plural", "if": "beams"}],
    "shortdef": ["a long piece of timber", "a ray of light", "a wide smile", "uma quarta"],
    "def": [{"sseq": [[["sense", {"dt": [["vis", [{"t": "a {it}beam{/it} of light"}]]]}]]]}],
}

# A forma do Free Dictionary: fonética em IPA, a primeira entrada sem texto, e
# o plural só deduzível a partir dos sinónimos do sentido de nome.
FD_ENTRADA = {
    "word": "beam",
    "phonetics": [{"text": ""}, {"text": "/biːm/"}],
    "meanings": [{
        "partOfSpeech": "noun",
        "definitions": [
            {"definition": "A long piece of timber.", "example": "The beam held the roof."},
            {"definition": "A ray of light."},
            {"definition": "A wide smile."},
            {"definition": "Uma quarta."},
        ],
        "synonyms": ["beams"],
    }],
}


# ─── ESCOLHA DA PALAVRA ───────────────────────────────────────────────────────

@pytest.mark.django_db
class CandidateWordsTests:
    """De onde sai a palavra: nível, nível de cima e variante."""

    def test_o_nivel_tambem_puxa_as_palavras_do_nivel_de_cima(self):
        """As candidatas de um nível são as dele e as do imediatamente acima, e mais nenhumas."""
        _palavra(word="cat", level="A1")
        _palavra(word="rope", level="A2")
        _palavra(word="ledge", level="B1")

        candidatas = {p["word"] for p in dictionary._get_candidate_words("UK", "A1")}

        assert candidatas == {"cat", "rope"}

    def test_o_c2_tira_de_todos_os_niveis(self):
        """O C2 não tem nível acima: as candidatas são as de todos os níveis."""
        for nivel in dictionary.CEFR_ORDER:
            _palavra(word=f"word{nivel}", level=nivel)

        candidatas = {p["word"] for p in dictionary._get_candidate_words("UK", "C2")}

        assert candidatas == {f"word{nivel}" for nivel in dictionary.CEFR_ORDER}

    def test_cada_variante_tem_o_seu_banco(self):
        """Uma palavra de uma variante não é candidata na outra."""
        _palavra(word="colour", variant="UK")
        _palavra(word="color", variant="US")

        assert [p["word"] for p in dictionary._get_candidate_words("UK", "A1")] == ["colour"]
        assert [p["word"] for p in dictionary._get_candidate_words("US", "A1")] == ["color"]

    def test_a_candidata_traz_as_marcas_da_entrada(self):
        """A candidata leva a classe, o nível, e as marcas de phrasal verb, idiom e lista de origem."""
        _palavra(word="give up", word_type="phrasal verb", level="A2",
                 is_phrasal_verb=True, source_list="oxford_5000")

        [candidata] = dictionary._get_candidate_words("UK", "A2")

        assert candidata["type"] == "phrasal verb"
        assert candidata["level"] == "A2"
        assert candidata["is_phrasal_verb"] is True
        assert candidata["is_idiom"] is False
        assert candidata["source_list"] == "oxford_5000"

    def test_sem_candidatas_nao_ha_palavra(self):
        """Com o banco vazio para a combinação pedida, não sai palavra nenhuma."""
        _palavra(word="cat", level="C1")

        assert dictionary.pick_random_word("UK", "A1") is None

    def test_a_palavra_escolhida_e_uma_das_candidatas(self):
        """A escolha ao acaso sai sempre de dentro do conjunto das candidatas."""
        _palavra(word="cat", level="A1")
        _palavra(word="rope", level="A2")

        assert dictionary.pick_random_word("UK", "A1")["word"] in {"cat", "rope"}


# ─── MERRIAM-WEBSTER, A FONTE DA VARIANTE AMERICANA ───────────────────────────

class MerriamWebsterTests:
    """A leitura da resposta do Merriam-Webster e os casos em que não há resposta."""

    def test_sem_chave_de_api_nao_se_chega_a_pedir(self, monkeypatch):
        """Sem a chave configurada não há pedido nenhum, e a função devolve nada."""
        monkeypatch.setattr(dictionary, "MERRIAM_WEBSTER_API_KEY", "")
        pedidos = _urlopen_devolve(monkeypatch, [MW_ENTRADA])

        assert dictionary._fetch_merriam_webster("beam") is None
        assert pedidos == []

    def test_a_entrada_e_lida_por_inteiro(self, monkeypatch):
        """Fonética, classe, plural, até três definições e o exemplo sem as marcas de formatação."""
        monkeypatch.setattr(dictionary, "MERRIAM_WEBSTER_API_KEY", "chave-de-teste")
        pedidos = _urlopen_devolve(monkeypatch, [MW_ENTRADA])

        definicao = dictionary._fetch_merriam_webster("beam")

        assert definicao["phonetic"] == "ˈbēm"
        assert definicao["type"] == "noun"
        assert definicao["plural"] == "beams"
        assert definicao["definitions"] == [
            "a long piece of timber", "a ray of light", "a wide smile",
        ]
        # As marcas {it} e {/it} do Merriam-Webster não chegam ao aluno.
        assert definicao["example"] == "a beam of light"
        assert definicao["source"] == "merriam-webster"
        assert "chave-de-teste" in pedidos[0]

    def test_o_plural_tambem_sai_da_flexao_sem_rotulo(self, monkeypatch):
        """Sem o rótulo `plural`, aceita-se a primeira flexão que tenha o aspecto do plural da palavra."""
        monkeypatch.setattr(dictionary, "MERRIAM_WEBSTER_API_KEY", "chave-de-teste")
        entrada = {**MW_ENTRADA, "ins": [{"if": "beams*"}]}
        _urlopen_devolve(monkeypatch, [entrada])

        assert dictionary._fetch_merriam_webster("beam")["plural"] == "beams"

    def test_a_palavra_que_nao_existe_nao_da_definicao(self, monkeypatch):
        """Quando a palavra não existe, o Merriam-Webster devolve sugestões em texto, que não são entradas."""
        monkeypatch.setattr(dictionary, "MERRIAM_WEBSTER_API_KEY", "chave-de-teste")
        _urlopen_devolve(monkeypatch, ["beam", "bream", "bam"])

        assert dictionary._fetch_merriam_webster("beem") is None

    def test_a_entrada_sem_definicoes_curtas_nao_serve(self, monkeypatch):
        """Sem `shortdef` não há nada para mostrar, e a função devolve nada."""
        monkeypatch.setattr(dictionary, "MERRIAM_WEBSTER_API_KEY", "chave-de-teste")
        _urlopen_devolve(monkeypatch, [{**MW_ENTRADA, "shortdef": []}])

        assert dictionary._fetch_merriam_webster("beam") is None

    def test_um_pedido_falhado_nao_rebenta(self, monkeypatch):
        """Uma falha de rede sai como ausência de definição, não como excepção."""
        monkeypatch.setattr(dictionary, "MERRIAM_WEBSTER_API_KEY", "chave-de-teste")
        _urlopen_rebenta(monkeypatch, urllib.error.URLError("sem rede"))

        assert dictionary._fetch_merriam_webster("beam") is None


# ─── FREE DICTIONARY, A FONTE DA VARIANTE BRITÂNICA ───────────────────────────

class FreeDictionaryTests:
    """A leitura da resposta do Free Dictionary e os casos em que não há resposta."""

    def test_a_entrada_e_lida_por_inteiro(self, monkeypatch):
        """A primeira fonética com texto, a classe, o plural pelos sinónimos, três definições e o exemplo."""
        _urlopen_devolve(monkeypatch, [FD_ENTRADA])

        definicao = dictionary._fetch_free_dictionary("beam")

        # A primeira fonética da lista vem vazia: a escolhida é a primeira com texto.
        assert definicao["phonetic"] == "/biːm/"
        assert definicao["type"] == "noun"
        assert definicao["plural"] == "beams"
        assert definicao["example"] == "The beam held the roof."
        assert definicao["source"] == "free-dictionary"

    def test_no_maximo_tres_definicoes(self, monkeypatch):
        """A quarta definição da resposta não é mostrada."""
        _urlopen_devolve(monkeypatch, [FD_ENTRADA])

        definicoes = dictionary._fetch_free_dictionary("beam")["definitions"]

        assert len(definicoes) == 3
        assert "Uma quarta." not in definicoes

    def test_a_palavra_que_nao_existe_nao_da_definicao(self, monkeypatch):
        """O 404 do Free Dictionary é a palavra não existir, e sai como ausência de definição."""
        _urlopen_rebenta(
            monkeypatch,
            urllib.error.HTTPError("https://api.dictionaryapi.dev/", 404, "Not Found", {}, None),
        )

        assert dictionary._fetch_free_dictionary("beem") is None

    def test_a_entrada_sem_definicoes_nao_serve(self, monkeypatch):
        """Uma entrada com sentidos mas sem texto de definição nenhum devolve nada."""
        _urlopen_devolve(monkeypatch, [{
            "word": "beam",
            "meanings": [{"partOfSpeech": "noun", "definitions": [{"definition": ""}]}],
        }])

        assert dictionary._fetch_free_dictionary("beam") is None

    def test_um_pedido_falhado_nao_rebenta(self, monkeypatch):
        """Uma falha de rede sai como ausência de definição, não como excepção."""
        _urlopen_rebenta(monkeypatch, urllib.error.URLError("sem rede"))

        assert dictionary._fetch_free_dictionary("beam") is None


# ─── RECURSO AO MODELO ────────────────────────────────────────────────────────

class LlmFallbackTests:
    """A definição pedida ao modelo quando a API do dicionário não devolve nada."""

    RESPOSTA = json.dumps({
        "phonetic": "/biːm/",
        "type": "noun",
        "plural": "beams",
        "definitions": ["A long piece of timber.", "A ray of light.", "A wide smile.", "Uma quarta."],
        "example": "The beam held the roof.",
    })

    def test_o_json_do_modelo_vira_entrada(self, monkeypatch):
        """Os campos do JSON passam à entrada, com a origem a dizer que veio do modelo."""
        _ollama_devolve(monkeypatch, self.RESPOSTA)

        definicao = dictionary._fetch_llm_definition("beam", "noun", "UK", "A1")

        assert definicao["phonetic"] == "/biːm/"
        assert definicao["plural"] == "beams"
        assert definicao["source"] == "llm-fallback"
        assert len(definicao["definitions"]) == 3

    def test_o_json_entre_marcas_de_bloco_e_lido_na_mesma(self, monkeypatch):
        """O modelo às vezes envolve o JSON em marcas de bloco de código, e elas saem antes da leitura."""
        _ollama_devolve(monkeypatch, f"```json\n{self.RESPOSTA}\n```")

        assert dictionary._fetch_llm_definition("beam", "noun", "UK", "A1")["phonetic"] == "/biːm/"

    def test_uma_resposta_que_nao_e_json_nao_da_definicao(self, monkeypatch):
        """Resposta ilegível: não sai definição nenhuma, para quem chama saber que falhou."""
        _ollama_devolve(monkeypatch, "Sure! Here is the definition of beam.")

        assert dictionary._fetch_llm_definition("beam", "noun", "UK", "A1") is None

    def test_o_modelo_em_baixo_nao_da_definicao(self, monkeypatch):
        """Uma falha da chamada ao modelo não rebenta, e também não inventa uma entrada."""
        _ollama_rebenta(monkeypatch)

        assert dictionary._fetch_llm_definition("beam", "noun", "UK", "A1") is None


class ExampleGenerationTests:
    """A frase de exemplo pedida ao modelo."""

    def test_as_aspas_a_volta_da_frase_saem(self, monkeypatch):
        """O modelo às vezes devolve a frase entre aspas, e elas não chegam ao aluno."""
        _ollama_devolve(monkeypatch, '"The beam held the roof."')

        assert dictionary._generate_example("beam", "A timber.", "UK", "A1") == "The beam held the roof."

    def test_a_variante_e_o_nivel_vao_no_pedido(self, monkeypatch):
        """O pedido diz a variante por extenso e o nível CEFR a que a frase se destina."""
        chamadas = _ollama_devolve(monkeypatch, "The beam held the roof.")

        dictionary._generate_example("beam", "A timber.", "UK", "B2")

        pedido = chamadas[0]["messages"][0]["content"]
        assert "British" in pedido and "B2" in pedido

    def test_o_modelo_em_baixo_da_frase_nenhuma(self, monkeypatch):
        """Uma falha da chamada ao modelo deixa a frase vazia, sem rebentar."""
        _ollama_rebenta(monkeypatch)

        assert dictionary._generate_example("beam", "A timber.", "UK", "A1") == ""


# ─── A ENTRADA DO DIA, MONTADA ────────────────────────────────────────────────

@pytest.mark.django_db
class GenerateWordOfTheDayTests:
    """A montagem da entrada: que dicionário se consulta, de onde vêm as frases e o que se guarda."""

    def test_a_variante_decide_o_dicionario_consultado(self, monkeypatch):
        """A variante americana vai ao Merriam-Webster e a britânica ao Free Dictionary."""
        _palavra(word="beam", variant="UK")
        _palavra(word="beam", variant="US")
        consultados = []
        monkeypatch.setattr(dictionary, "_fetch_merriam_webster",
                            lambda w: consultados.append("mw") or dict(FD_ENTRADA_SIMPLES))
        monkeypatch.setattr(dictionary, "_fetch_free_dictionary",
                            lambda w: consultados.append("fd") or dict(FD_ENTRADA_SIMPLES))
        _ollama_devolve(monkeypatch, "The beam held the roof.")

        dictionary._generate_word_of_the_day("US", "A1")
        dictionary._generate_word_of_the_day("UK", "A1")

        assert consultados == ["mw", "fd"]

    def test_no_us_o_free_dictionary_e_a_segunda_fonte(self, monkeypatch):
        # Sem chave do Merriam-Webster, uma conta US não chegava a dicionário nenhum e ia
        # direita ao modelo. O Free Dictionary é o segundo elo, com o texto passado à grafia
        # americana.
        """Sem o Merriam-Webster, o US passa pelo Free Dictionary antes do modelo."""
        _palavra(word="color", variant="US")
        monkeypatch.setattr(dictionary, "_fetch_merriam_webster", lambda w: None)
        monkeypatch.setattr(dictionary, "_fetch_free_dictionary", lambda w: {
            **FD_ENTRADA_SIMPLES,
            "word": "colour",
            "phonetic": "/ˈkʌlə/",
            "definitions": ["The colour of a centre."],
            "example": "",
        })
        _ollama_devolve(monkeypatch, "Gerada.")

        entrada = dictionary._generate_word_of_the_day("US", "A1")

        assert entrada["source"] == "free-dictionary-us"
        assert entrada["definitions"] == ["The color of a center."]
        # A palavra é a do word bank, e a transcrição britânica não passa com a marca US.
        assert entrada["word"] == "color" and entrada["phonetic"] == ""

    def test_sem_fonte_nenhuma_a_entrada_fica_marcada_como_erro(self, monkeypatch):
        """Nem dicionário nem modelo: sai a entrada de substituição, marcada com `error`."""
        _palavra(word="beam")
        monkeypatch.setattr(dictionary, "_fetch_free_dictionary", lambda w: None)
        _ollama_rebenta(monkeypatch)

        entrada = dictionary._generate_word_of_the_day("UK", "A1")

        assert entrada["source"] == "error"
        assert entrada["definitions"] == ["Definition temporarily unavailable for 'beam'."]
        # E não fica no cache do processo: a tentativa seguinte volta às fontes.
        assert ("beam", "UK") not in dictionary._definition_cache

    def test_sem_resposta_da_api_entra_o_modelo(self, monkeypatch):
        """Quando a API não devolve nada, a definição é pedida ao modelo."""
        _palavra(word="beam")
        monkeypatch.setattr(dictionary, "_fetch_free_dictionary", lambda w: None)
        _ollama_devolve(monkeypatch, LlmFallbackTests.RESPOSTA, "The beam held the roof.")

        assert dictionary._generate_word_of_the_day("UK", "A1")["source"] == "llm-fallback"

    def test_a_primeira_frase_vem_da_api_e_as_outras_do_modelo(self, monkeypatch):
        """Há uma frase por definição: a primeira é a da API, se a houver, e as restantes são geradas."""
        _palavra(word="beam")
        monkeypatch.setattr(dictionary, "_fetch_free_dictionary", lambda w: dict(FD_ENTRADA_SIMPLES))
        _ollama_devolve(monkeypatch, "Gerada 2.", "Gerada 3.")

        entrada = dictionary._generate_word_of_the_day("UK", "A1")

        assert entrada["examples"] == ["The beam held the roof.", "Gerada 2.", "Gerada 3."]
        # "example" repete a primeira, para quem só mostra uma.
        assert entrada["example"] == "The beam held the roof."

    def test_as_marcas_do_word_bank_entram_na_entrada(self, monkeypatch):
        """O nível da própria palavra e as marcas da entrada do banco juntam-se à definição."""
        _palavra(word="give up", word_type="phrasal verb", level="A2",
                 is_phrasal_verb=True, source_list="oxford_5000")
        monkeypatch.setattr(dictionary, "_fetch_free_dictionary", lambda w: dict(FD_ENTRADA_SIMPLES))
        _ollama_devolve(monkeypatch, "Gerada.")

        entrada = dictionary._generate_word_of_the_day("UK", "A1")

        assert entrada["level"] == "A2"
        assert entrada["variant"] == "UK"
        assert entrada["is_phrasal_verb"] is True
        assert entrada["source_list"] == "oxford_5000"

    def test_a_mesma_palavra_nao_volta_ao_dicionario(self, monkeypatch):
        """A definição fica guardada no processo: a segunda vez não repete a chamada à API."""
        _palavra(word="beam")
        consultas = []
        monkeypatch.setattr(dictionary, "_fetch_free_dictionary",
                            lambda w: consultas.append(w) or dict(FD_ENTRADA_SIMPLES))
        _ollama_devolve(monkeypatch, "Gerada.")

        dictionary._generate_word_of_the_day("UK", "A1")
        dictionary._generate_word_of_the_day("UK", "A1")

        assert consultas == ["beam"]

    def test_com_o_banco_vazio_sai_a_entrada_de_substituicao(self, monkeypatch):
        """Sem palavra candidata nenhuma, sai a entrada de substituição e não se chama ninguém."""
        chamados = []
        monkeypatch.setattr(dictionary, "_fetch_free_dictionary", lambda w: chamados.append(w))
        _ollama_rebenta(monkeypatch)

        entrada = dictionary._generate_word_of_the_day("UK", "A1")

        assert entrada["word"] == "example"
        assert entrada["source"] == "fallback"
        assert chamados == []

    def test_a_entrada_de_substituicao_traz_a_frase_que_fica_gravada(self, monkeypatch):
        """A frase da entrada de substituição está na chave que a linha guarda.

        O que `_save_word_of_the_day` grava é `examples`, e é da lista que o
        `to_response_dict` deriva a frase que o aluno lê. Com a frase só em
        `example`, a palavra de substituição chegava ao ecrã sem frase nenhuma.
        """
        monkeypatch.setattr(dictionary, "_fetch_free_dictionary", lambda w: None)
        _ollama_rebenta(monkeypatch)

        entrada = dictionary._generate_word_of_the_day("UK", "A1")

        assert entrada["examples"] == ["This is an example sentence."]
        assert entrada["example"] == entrada["examples"][0]


# A definição que as duas APIs devolvem nos testes da montagem: uma frase vinda
# da API e três definições, para se ver quais as frases que o modelo gera.
FD_ENTRADA_SIMPLES = {
    "word": "beam",
    "phonetic": "/biːm/",
    "type": "noun",
    "plural": "beams",
    "definitions": ["A long piece of timber.", "A ray of light.", "A wide smile."],
    "example": "The beam held the roof.",
    "source": "free-dictionary",
}


# ─── UMA POR DIA, PARTILHADA ──────────────────────────────────────────────────

@pytest.mark.django_db
class WordOfTheDayEntryTests:
    """A entrada é uma só por (data, nível, variante), e é gerada uma vez."""

    @pytest.fixture(autouse=True)
    def _banco_e_bordas(self, monkeypatch):
        """Uma palavra no banco, a API a responder e o modelo a gerar as frases."""
        _palavra(word="beam")
        monkeypatch.setattr(dictionary, "_fetch_free_dictionary", lambda w: dict(FD_ENTRADA_SIMPLES))
        self.geracoes = _ollama_devolve(monkeypatch, "Gerada.")

    def test_a_primeira_vez_gera_e_grava(self):
        """A primeira chamada do dia gera a palavra e deixa-a gravada."""
        from api.models import WordOfTheDayEntry

        resposta = dictionary.get_word_of_the_day("UK", "A1", today=HOJE)

        assert resposta["word"] == "beam"
        assert WordOfTheDayEntry.objects.filter(date=HOJE, level="A1", variant="UK").count() == 1

    def test_a_segunda_vez_devolve_a_mesma_sem_gerar(self, monkeypatch):
        """
        Pedida outra vez no mesmo dia, a palavra vem da linha gravada.

        É o que faz dela a palavra *do dia*: todos os alunos do mesmo nível e
        variante vêem a mesma, e o dicionário é consultado uma vez só.
        """
        from api.models import WordOfTheDayEntry

        primeira = dictionary.get_word_of_the_day("UK", "A1", today=HOJE)
        # Daqui para a frente, gerar seria um erro.
        monkeypatch.setattr(dictionary, "_generate_word_of_the_day",
                            lambda *a, **k: pytest.fail("gerou outra vez"))

        segunda = dictionary.get_word_of_the_day("UK", "A1", today=HOJE)

        assert segunda == primeira
        assert WordOfTheDayEntry.objects.count() == 1

    def test_uma_entrada_sem_definicao_e_tentada_de_novo(self, monkeypatch):
        # Uma falha gravada prendia-se ao dia inteiro e a todos os alunos daquele nível e
        # variante: o aluno via "Definition temporarily unavailable" até à meia-noite, mesmo
        # com as fontes já de pé.
        """Uma entrada marcada com erro não é resposta: a leitura seguinte volta às fontes."""
        from api.models import WordOfTheDayEntry

        monkeypatch.setattr(dictionary, "_fetch_free_dictionary", lambda w: None)
        _ollama_rebenta(monkeypatch)
        primeira = dictionary.get_word_of_the_day("UK", "A1", today=HOJE)
        assert primeira["source"] == "error"

        # As fontes voltam: a leitura seguinte traz a definição e substitui a linha.
        monkeypatch.setattr(dictionary, "_fetch_free_dictionary", lambda w: dict(FD_ENTRADA_SIMPLES))
        _ollama_devolve(monkeypatch, "Gerada.")
        segunda = dictionary.get_word_of_the_day("UK", "A1", today=HOJE)

        assert segunda["source"] == "free-dictionary"
        assert WordOfTheDayEntry.objects.filter(date=HOJE).count() == 1
        # A falha fica contada, mesmo depois de a entrada passar a boa.
        entrada = WordOfTheDayEntry.objects.get(date=HOJE, level="A1", variant="UK")
        assert entrada.failed_attempts == 1

    def test_cada_dia_tem_a_sua(self):
        """Dois dias seguidos são duas entradas."""
        from api.models import WordOfTheDayEntry

        dictionary.get_word_of_the_day("UK", "A1", today=HOJE)
        dictionary.get_word_of_the_day("UK", "A1", today=HOJE + datetime.timedelta(days=1))

        assert WordOfTheDayEntry.objects.count() == 2

    def test_cada_nivel_e_variante_tem_a_sua(self):
        """O mesmo dia, em níveis ou variantes diferentes, são entradas diferentes."""
        from api.models import WordOfTheDayEntry

        _palavra(word="beam", variant="US")
        dictionary.get_word_of_the_day("UK", "A1", today=HOJE)
        dictionary.get_word_of_the_day("US", "A1", today=HOJE)
        dictionary.get_word_of_the_day("UK", "A2", today=HOJE)

        assert WordOfTheDayEntry.objects.filter(date=HOJE).count() == 3

    def test_a_variante_e_o_nivel_em_minusculas_dao_a_mesma_entrada(self):
        """Os dois argumentos sobem a maiúsculas antes de procurar, e não geram uma linha a mais."""
        from api.models import WordOfTheDayEntry

        dictionary.get_word_of_the_day("UK", "A1", today=HOJE)
        dictionary.get_word_of_the_day("uk", "a1", today=HOJE)

        assert WordOfTheDayEntry.objects.count() == 1

    def test_o_refresh_manual_substitui_a_de_hoje(self):
        """Forçar uma palavra nova troca a entrada do dia em vez de acrescentar outra."""
        from api.models import WordOfTheDayEntry

        dictionary.get_word_of_the_day("UK", "A1", today=HOJE)
        _palavra(word="ledge", level="A1")
        dictionary._definition_cache.clear()
        dictionary.regenerate_word_of_the_day("UK", "A1", today=HOJE)

        assert WordOfTheDayEntry.objects.filter(date=HOJE, level="A1", variant="UK").count() == 1

    def test_a_resposta_tem_a_forma_que_o_browser_le(self):
        """A resposta é a da entrada gravada, com a lista de frases e a primeira repetida em `example`."""
        resposta = dictionary.get_word_of_the_day("UK", "A1", today=HOJE)

        assert set(resposta) == {
            "word", "phonetic", "type", "level", "word_level", "variant", "definitions",
            "examples", "example", "plural", "is_phrasal_verb", "is_idiom", "source_list",
            "source",
        }
        assert resposta["example"] == resposta["examples"][0]

    def test_o_nivel_da_palavra_e_o_do_aluno_sao_campos_diferentes(self):
        """
        O `level` da entrada é o nível do aluno a quem ela é servida e é parte
        da chave única; o `word_level` é o nível da própria palavra no word
        bank. Com o sorteio do LEVEL_POOL a tirar do nível de cima, os dois
        podem não coincidir — e é esse o caso aqui: um aluno de A1 a receber
        uma palavra de A2.
        """
        from api.models import WordBankEntry, WordOfTheDayEntry

        # A fixture da classe pôs uma palavra de A1 no banco. Fica só a de A2,
        # para o sorteio não ter outra escolha e o caso ser o que se quer ver.
        WordBankEntry.objects.filter(level="A1").delete()
        _palavra(word="ledge", level="A2")

        resposta = dictionary.get_word_of_the_day("UK", "A1", today=HOJE)

        assert resposta["level"] == "A1"
        assert resposta["word_level"] == "A2"
        linha = WordOfTheDayEntry.objects.get(date=HOJE, level="A1", variant="UK")
        assert (linha.level, linha.word_level) == ("A1", "A2")
