"""
api/services/curriculum/us_spelling.py

Passa um texto da grafia britânica para a americana, para o Free Dictionary
poder servir de segunda fonte numa conta US (services/curriculum/dictionary.py).

**Por lista, nunca por regras.** As famílias são conhecidas — -our/-or,
-ise/-ize, -re/-er, -ogue/-og — mas as excepções são muitas e correntes:
*glamour*, *flour*, *tour* e *contour* ficam em -our; *advertise*, *surprise*,
*exercise*, *compromise* e *franchise* ficam em -ise; *genre*, *acre*,
*massacre* e *mediocre* ficam em -re. Isto é aplicado ao texto de uma
definição de dicionário, onde um falso positivo escreve uma palavra que não
existe: uma lista finita não consegue produzir nada que não esteja nela.

Só substitui palavras inteiras, e mantém a caixa da original: "Colour" fica
"Color" e "COLOUR" fica "COLOR".
"""
from __future__ import annotations

import re

# Pares britânico → americano. Cada entrada é uma palavra inteira, em
# minúsculas; as formas flexionadas que mudam entram de sua vez, porque a
# substituição não corta sufixos.
UK_TO_US: dict[str, str] = {
    # -our → -or
    "colour": "color", "colours": "colors", "coloured": "colored", "colouring": "coloring",
    "colourful": "colorful", "colourless": "colorless",
    "favour": "favor", "favours": "favors", "favoured": "favored", "favourite": "favorite",
    "favourites": "favorites", "favourable": "favorable",
    "behaviour": "behavior", "behaviours": "behaviors",
    "flavour": "flavor", "flavours": "flavors", "flavoured": "flavored",
    "harbour": "harbor", "harbours": "harbors",
    "honour": "honor", "honours": "honors", "honoured": "honored", "honourable": "honorable",
    "humour": "humor", "humorous": "humorous",
    "labour": "labor", "labours": "labors", "laboured": "labored",
    "neighbour": "neighbor", "neighbours": "neighbors", "neighbourhood": "neighborhood",
    "odour": "odor", "odours": "odors",
    "rumour": "rumor", "rumours": "rumors",
    "savour": "savor", "savoury": "savory",
    "splendour": "splendor",
    "vapour": "vapor", "vapours": "vapors",
    "vigour": "vigor",
    # -re → -er
    "centre": "center", "centres": "centers", "centred": "centered",
    "fibre": "fiber", "fibres": "fibers",
    "litre": "liter", "litres": "liters",
    "metre": "meter", "metres": "meters",
    "theatre": "theater", "theatres": "theaters",
    "calibre": "caliber",
    "sombre": "somber",
    "lustre": "luster",
    "manoeuvre": "maneuver", "manoeuvres": "maneuvers",
    # -ise / -yse → -ize / -yze (só os verbos que mudam mesmo)
    "organise": "organize", "organises": "organizes", "organised": "organized",
    "organising": "organizing", "organisation": "organization", "organisations": "organizations",
    "realise": "realize", "realises": "realizes", "realised": "realized", "realising": "realizing",
    "recognise": "recognize", "recognises": "recognizes", "recognised": "recognized",
    "recognising": "recognizing",
    "apologise": "apologize", "apologised": "apologized",
    "criticise": "criticize", "criticised": "criticized",
    "emphasise": "emphasize", "emphasised": "emphasized",
    "specialise": "specialize", "specialised": "specialized",
    "memorise": "memorize", "memorised": "memorized",
    "summarise": "summarize", "summarised": "summarized",
    "analyse": "analyze", "analyses": "analyzes", "analysed": "analyzed", "analysing": "analyzing",
    "paralyse": "paralyze", "paralysed": "paralyzed",
    "catalyse": "catalyze",
    # -ce → -se (nomes que em americano se escrevem com s)
    "defence": "defense", "defences": "defenses",
    "offence": "offense", "offences": "offenses",
    "pretence": "pretense",
    "licence": "license", "licences": "licenses",
    # -ogue → -og
    "catalogue": "catalog", "catalogues": "catalogs",
    "dialogue": "dialog", "dialogues": "dialogs",
    "analogue": "analog", "analogues": "analogs",
    # consoante dobrada que não dobra em americano
    "travelling": "traveling", "travelled": "traveled", "traveller": "traveler",
    "travellers": "travelers",
    "cancelling": "canceling", "cancelled": "canceled",
    "labelling": "labeling", "labelled": "labeled",
    "modelling": "modeling", "modelled": "modeled",
    "jewellery": "jewelry",
    "woollen": "woolen",
    "marvellous": "marvelous",
    "counsellor": "counselor", "counsellors": "counselors",
    # ae / oe → e
    "anaemia": "anemia", "anaemic": "anemic",
    "encyclopaedia": "encyclopedia",
    "foetus": "fetus",
    "manoeuvring": "maneuvering",
    "oesophagus": "esophagus",
    "paediatric": "pediatric",
    # palavras soltas
    "aeroplane": "airplane", "aeroplanes": "airplanes",
    "aluminium": "aluminum",
    "cheque": "check", "cheques": "checks",
    "grey": "gray", "greyish": "grayish",
    "kerb": "curb", "kerbs": "curbs",
    "moustache": "mustache", "moustaches": "mustaches",
    "plough": "plow", "ploughs": "plows", "ploughed": "plowed",
    "programme": "program", "programmes": "programs",
    "pyjamas": "pajamas",
    "sceptical": "skeptical", "sceptic": "skeptic", "scepticism": "skepticism",
    "storey": "story", "storeys": "stories",
    "sulphur": "sulfur",
    "tyre": "tire", "tyres": "tires",
    "whilst": "while",
}

# Palavras inteiras, com os limites a contar o hífen como separador.
_WORD = re.compile(r"[A-Za-z]+")


def _match_case(original: str, replacement: str) -> str:
    """O substituto com a caixa do original: Colour → Color, COLOUR → COLOR."""
    if original.isupper():
        return replacement.upper()
    if original[:1].isupper():
        return replacement[:1].upper() + replacement[1:]
    return replacement


def to_us_spelling(text: str) -> str:
    """
    O texto com as palavras de UK_TO_US na forma americana.

    Uma palavra que não esteja na lista fica exactamente como estava.
    """
    if not text:
        return text

    def swap(match: re.Match[str]) -> str:
        word = match.group(0)
        replacement = UK_TO_US.get(word.lower())
        return _match_case(word, replacement) if replacement else word

    return _WORD.sub(swap, text)
