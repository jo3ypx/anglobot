"""
api/services/lesson/script/countries.py

Tabela de países e nacionalidades para os momentos abertos das lições
("Where are you from?", "What nationality are you?"): o código reconhece o
país na resposta do aluno, mesmo escrito em português ou espanhol (as línguas
nativas da app), e sabe a nacionalidade certa. O modelo nunca decide isto.

Cada entrada: nome em inglês (com "the" quando o leva), código ISO 3166-1
alpha-2 (para a bandeira), nacionalidade e outros nomes por que o aluno o pode
escrever (inglês sem "the", siglas, português e espanhol). Os nomes
comparam-se sem maiúsculas, acentos nem pontuação.
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass


@dataclass(frozen=True)
class Country:
    """Um país da lista COUNTRIES, com o que é preciso para o reconhecer e o nomear."""

    # Nome em inglês, como aparece na conversa.
    name: str
    # Código ISO de duas letras, usado para a bandeira.
    code: str
    # Gentílico em inglês ("Portuguese").
    nationality: str
    # Outras grafias reconhecidas, já sem acentos e em minúsculas.
    aliases: tuple[str, ...] = ()


# Todos os países aceites, com o nome em inglês, a bandeira, a nacionalidade
# e as formas por que o aluno os pode escrever na sua língua.
COUNTRIES: tuple[Country, ...] = (
    Country("Afghanistan", "af", "Afghan", ("afeganistao", "afganistan")),
    Country("Albania", "al", "Albanian", ("albania",)),
    Country("Algeria", "dz", "Algerian", ("argelia",)),
    Country("Angola", "ao", "Angolan", ()),
    Country("Argentina", "ar", "Argentinian", ("argentina",)),
    Country("Australia", "au", "Australian", ("australia",)),
    Country("Austria", "at", "Austrian", ("austria",)),
    Country("Belgium", "be", "Belgian", ("belgica",)),
    Country("Bolivia", "bo", "Bolivian", ()),
    Country("Brazil", "br", "Brazilian", ("brasil",)),
    Country("Bulgaria", "bg", "Bulgarian", ()),
    Country("Cape Verde", "cv", "Cape Verdean", ("cabo verde", "cabo-verde")),
    Country("Canada", "ca", "Canadian", ("canada",)),
    Country("Chile", "cl", "Chilean", ()),
    Country("China", "cn", "Chinese", ()),
    Country("Colombia", "co", "Colombian", ("colombia",)),
    Country("Costa Rica", "cr", "Costa Rican", ()),
    Country("Croatia", "hr", "Croatian", ("croacia",)),
    Country("Cuba", "cu", "Cuban", ()),
    Country("the Czech Republic", "cz", "Czech", ("czech republic", "czechia", "republica checa", "chequia")),
    Country("Denmark", "dk", "Danish", ("dinamarca",)),
    Country("the Dominican Republic", "do", "Dominican", ("dominican republic", "republica dominicana")),
    Country("Ecuador", "ec", "Ecuadorian", ("equador",)),
    Country("Egypt", "eg", "Egyptian", ("egito", "egipto")),
    Country("El Salvador", "sv", "Salvadorean", ()),
    Country("Finland", "fi", "Finnish", ("finlandia",)),
    Country("France", "fr", "French", ("franca", "francia")),
    Country("Germany", "de", "German", ("alemanha", "alemania")),
    Country("Ghana", "gh", "Ghanaian", ()),
    Country("Greece", "gr", "Greek", ("grecia",)),
    Country("Guatemala", "gt", "Guatemalan", ()),
    Country("Guinea-Bissau", "gw", "Bissau-Guinean", ("guine-bissau", "guine bissau", "guinea bissau")),
    Country("Honduras", "hn", "Honduran", ()),
    Country("Hungary", "hu", "Hungarian", ("hungria",)),
    Country("India", "in", "Indian", ("india",)),
    Country("Indonesia", "id", "Indonesian", ("indonesia",)),
    Country("Iran", "ir", "Iranian", ("irao", "iran")),
    Country("Ireland", "ie", "Irish", ("irlanda",)),
    Country("Israel", "il", "Israeli", ()),
    Country("Italy", "it", "Italian", ("italia",)),
    Country("Japan", "jp", "Japanese", ("japao", "japon")),
    Country("Kenya", "ke", "Kenyan", ("quenia",)),
    Country("South Korea", "kr", "South Korean", ("korea", "coreia do sul", "corea del sur", "coreia", "corea")),
    Country("Luxembourg", "lu", "Luxembourgish", ("luxemburgo",)),
    Country("Morocco", "ma", "Moroccan", ("marrocos", "marruecos")),
    Country("Mexico", "mx", "Mexican", ("mexico",)),
    Country("Mozambique", "mz", "Mozambican", ("mocambique",)),
    Country("the Netherlands", "nl", "Dutch", ("netherlands", "holland", "holanda", "paises baixos", "paises bajos")),
    Country("New Zealand", "nz", "New Zealander", ("nova zelandia", "nueva zelanda")),
    Country("Nicaragua", "ni", "Nicaraguan", ()),
    Country("Nigeria", "ng", "Nigerian", ("nigeria",)),
    Country("Norway", "no", "Norwegian", ("noruega",)),
    Country("Pakistan", "pk", "Pakistani", ("paquistao", "pakistan")),
    Country("Panama", "pa", "Panamanian", ("panama",)),
    Country("Paraguay", "py", "Paraguayan", ("paraguai",)),
    Country("Peru", "pe", "Peruvian", ()),
    Country("the Philippines", "ph", "Filipino", ("philippines", "filipinas")),
    Country("Poland", "pl", "Polish", ("polonia",)),
    Country("Portugal", "pt", "Portuguese", ()),
    Country("Puerto Rico", "pr", "Puerto Rican", ("porto rico",)),
    Country("Romania", "ro", "Romanian", ("romenia", "rumania")),
    Country("Russia", "ru", "Russian", ("russia", "rusia")),
    Country("São Tomé and Príncipe", "st", "Santomean", ("sao tome e principe", "sao tome", "santo tome")),
    Country("Saudi Arabia", "sa", "Saudi", ("arabia saudita",)),
    Country("Scotland", "gb-sct", "Scottish", ("escocia",)),
    Country("Senegal", "sn", "Senegalese", ()),
    Country("South Africa", "za", "South African", ("africa do sul", "sudafrica")),
    Country("Spain", "es", "Spanish", ("espanha", "espana")),
    Country("Sweden", "se", "Swedish", ("suecia",)),
    Country("Switzerland", "ch", "Swiss", ("suica", "suiza")),
    Country("Thailand", "th", "Thai", ("tailandia",)),
    Country("Turkey", "tr", "Turkish", ("turkiye", "turquia")),
    Country("Ukraine", "ua", "Ukrainian", ("ucrania",)),
    Country("the United Kingdom", "gb", "British", (
        "united kingdom", "the uk", "uk", "u k", "britain", "great britain", "reino unido", "gra-bretanha",
        "gra bretanha", "gran bretana",
    )),
    Country("the United States", "us", "American", (
        "united states", "united states of america", "the united states of america", "the usa", "usa", "u s a",
        "the us", "us", "u s", "america", "estados unidos", "eua", "eeuu", "estados unidos da america",
    )),
    Country("England", "gb-eng", "English", ("inglaterra",)),
    Country("Wales", "gb-wls", "Welsh", ("pais de gales", "gales")),
    Country("Uruguay", "uy", "Uruguayan", ("uruguai",)),
    Country("Venezuela", "ve", "Venezuelan", ()),
    Country("Vietnam", "vn", "Vietnamese", ("vietna", "viet nam")),
)


def normalize(text: str) -> str:
    """Minúsculas, sem acentos, sem pontuação (o hífen passa a espaço), espaços simples."""
    decomposed = unicodedata.normalize("NFKD", text)
    no_accents = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    cleaned = re.sub(r"[^a-z0-9 ]+", " ", no_accents.lower().replace("-", " "))
    return " ".join(cleaned.split())


def _names(country: Country) -> list[tuple[str, bool]]:
    """(forma normalizada, é inglês) de cada nome por que o país pode ser escrito."""
    english = {normalize(country.name)}
    if country.name.startswith("the "):
        english.add(normalize(country.name[4:]))
    names = [(name, True) for name in english]
    for alias in country.aliases:
        normalized = normalize(alias)
        # Um alias em inglês ("uk", "usa", "united states") conta como inglês.
        is_english = normalized in _ENGLISH_ALIASES
        names.append((normalized, is_english))
    return names


# Aliases que são formas inglesas aceites (não traduções).
_ENGLISH_ALIASES = {
    normalize(value) for value in (
        "united kingdom", "the uk", "uk", "u k", "britain", "great britain", "united states",
        "united states of america", "the united states of america", "the usa", "usa", "u s a", "the us", "us",
        "u s", "america", "netherlands", "holland", "philippines", "czech republic", "czechia",
        "dominican republic", "korea", "turkiye", "viet nam",
    )
}

# Índice: nome normalizado → (país, é inglês). Nomes mais longos primeiro, para
# "the united states of america" ganhar a "america".
_INDEX: list[tuple[str, Country, bool]] = sorted(
    ((name, country, is_english) for country in COUNTRIES for name, is_english in _names(country)),
    key=lambda entry: -len(entry[0]),
)

# Palavras que também são nomes de país e só contam sozinhas ou com "from":
# "us" é um pronome ("tell us").
_AMBIGUOUS = {"us", "u s", "chile", "turkey"}


@dataclass(frozen=True)
class CountryMatch:
    """Um país encontrado no texto do aluno."""

    # O país reconhecido.
    country: Country
    # True se o aluno escreveu o nome em inglês, e não numa das outras grafias.
    written_in_english: bool


def find_country(text: str) -> CountryMatch | None:
    """
    Primeiro país mencionado em `text` (resposta livre do aluno).

    Returns:
        O país e se foi escrito com o nome inglês; None se não houver nenhum.
    """
    normalized = f" {normalize(text)} "
    for name, country, is_english in _INDEX:
        if f" {name} " not in normalized:
            continue
        if name in _AMBIGUOUS and normalized.strip() != name and f" from {name} " not in normalized \
                and f" in {name} " not in normalized:
            continue
        return CountryMatch(country=country, written_in_english=is_english)
    return None


# As nacionalidades indexadas pela forma normalizada, para a procura no texto.
NATIONALITIES: dict[str, Country] = {normalize(country.nationality): country for country in COUNTRIES}


def find_nationality(text: str) -> Country | None:
    """País da primeira nacionalidade (em inglês) mencionada em `text`, ou None."""
    normalized = f" {normalize(text)} "
    for nationality in sorted(NATIONALITIES, key=len, reverse=True):
        if f" {nationality} " in normalized:
            return NATIONALITIES[nationality]
    return None


def country_by_name(name: str) -> Country | None:
    """País pelo nome inglês exacto (como gravado nos factos da sessão)."""
    return next((country for country in COUNTRIES if country.name == name), None)


def find_countries(text: str) -> list[CountryMatch]:
    """
    Todos os países de uma lista escrita pelo aluno ("Germany, France and
    Canada", \"Alemanha e França\"), pela ordem em que aparecem e sem repetidos.

    Cada pedaço entre vírgulas, \"and\", \"e\", \"y\" ou quebras de linha é
    procurado sozinho — assim um nome ambíguo (\"Turkey\") sozinho num pedaço
    conta, como em find_country.
    """
    pieces = re.split(r",|;|/|\n|\band\b|\be\b|\by\b", text, flags=re.IGNORECASE)
    found: list[CountryMatch] = []
    seen: set[str] = set()
    for piece in pieces:
        rest = piece
        while rest.strip():
            match = find_country(rest)
            if match is None:
                break
            if match.country.code not in seen:
                seen.add(match.country.code)
                found.append(match)
            # Tira o nome encontrado e procura outro no mesmo pedaço
            # ("I know Japan China" sem vírgulas).
            normalized = f" {normalize(rest)} "
            removed = False
            for name, is_english in _names(match.country):
                if f" {name} " in normalized:
                    normalized = normalized.replace(f" {name} ", " ", 1)
                    removed = True
                    break
            if not removed:
                break
            rest = normalized
    return found
