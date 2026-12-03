"""
api/services/lesson/script/sheets.py

Forma das fichas de conteúdo (ReferenceSheet.content) e a sua validação, feita
por load_lessons ao importar `_sheets/<skill>.json`.

    {
      "title": "Countries and nationalities",
      "sections": [
        {"id": "countries", "title": "Countries", "blocks": [<bloco>, ...]}
      ]
    }

Blocos de uma secção (o texto aceita o markdown do resto da app: *itálico*,
**negrito**, __sublinhado__):
  {"type": "text", "text": "..."}
  {"type": "words", "items": [{"text": "American", "syllables": "A|mer|i|can",
                               "stress": 1, "flag": "us"}]}
      syllables e stress (índice da sílaba acentuada, a contar de 0) são
      opcionais, mas vêm juntos; flag é o código ISO da bandeira (FlagIcon).
  {"type": "table", "columns": ["Country", "Nationality"],
   "rows": [[célula, ...]] | "groups": [{"label": "-ian", "rows": [[...]]}]}
      cada linha tem tantas células como `columns`; uma célula é texto ou
      {"text", "flag", "syllables", "stress"} (como um item de words).
  {"type": "examples", "items": ["He's Japanese.", ...]}
  {"type": "tip", "text": "..."}
  {"type": "not", "items": [{"wrong": "I amn't from Brazil.", "right": "I'm not from Brazil."}]}
  {"type": "dialogue", "lines": [{"speaker": "Kelly", "text": "Are you Berkay?"}]}
      Uma conversa do livro, uma fala por linha.
  {"type": "chat", "title": "Our group", "messages": [{"name": "Vilma", "text": "...",
   "time": "17:02", "flag": "br"}]}
      Mensagens de um chat de grupo, em balões (time e flag opcionais).
  {"type": "posts", "title": "Now Photo!", "posts": [{"name": "Suzi", "text": "This is me in Rio …"}]}
      Perfis ou publicações de uma rede social, como no livro: o nome e o
      texto de cada pessoa, com um ícone de perfil (title opcional). Não são
      mensagens trocadas entre as pessoas — para isso é o `chat`.
  {"type": "image", "image": "balloons.png", "alt": "..."}
      Imagem com texto alternativo; o ficheiro é relativo à pasta da ficha
      (_sheets/) ou, num cartão escrito no guião, à pasta do step.

Um bloco "card" de um guião (script_format.py) mostra uma secção inteira.
"""
from __future__ import annotations

# Os skills a que uma ficha de referência pode pertencer.
SHEET_SKILLS = {"grammar", "vocabulary", "speaking", "writing", "reading", "listening"}
# Os blocos que uma ficha pode conter.
SHEET_BLOCK_TYPES = {"text", "words", "table", "examples", "tip", "not", "dialogue", "chat", "posts", "image"}


class SheetError(ValueError):
    """Ficha que não segue o formato."""


def _check_word(item, where: str) -> None:
    """
    Valida uma entrada de palavra de uma ficha.

    Aceita uma string não vazia, ou um dicionário com "text" preenchido e os
    campos opcionais reconhecidos.

    Raises:
        SheetError: com o sítio onde o problema está, se a entrada não servir.
    """
    if isinstance(item, str):
        if not item.strip():
            raise SheetError(f"{where}: texto vazio")
        return
    if not isinstance(item, dict) or not str(item.get("text", "")).strip():
        raise SheetError(f"{where}: cada item tem de ter 'text'")
    has_syllables = "syllables" in item
    has_stress = "stress" in item
    if has_syllables != has_stress:
        raise SheetError(f"{where}: 'syllables' e 'stress' vêm juntos")
    if has_syllables:
        syllables = str(item["syllables"]).split("|")
        if "".join(syllables).replace(" ", "").lower() != str(item["text"]).replace(" ", "").lower():
            raise SheetError(f"{where}: as sílabas de {item['text']!r} não dão a palavra ({item['syllables']!r})")
        stress = item["stress"]
        if not isinstance(stress, int) or not 0 <= stress < len(syllables):
            raise SheetError(f"{where}: 'stress' fora das sílabas de {item['text']!r}")


def validate_sheet(content) -> dict:
    """
    Valida uma ficha e devolve-a.

    Raises:
        SheetError: com o sítio do problema.
    """
    if not isinstance(content, dict) or not str(content.get("title", "")).strip():
        raise SheetError("a ficha tem de ter 'title'")
    sections = content.get("sections")
    if not isinstance(sections, list) or not sections:
        raise SheetError("a ficha tem de ter 'sections'")
    seen = set()
    for section in sections:
        section_id = section.get("id") if isinstance(section, dict) else None
        if not section_id or section_id in seen:
            raise SheetError(f"secção sem 'id' ou com id repetido: {section_id!r}")
        seen.add(section_id)
        if not str(section.get("title", "")).strip():
            raise SheetError(f"secção {section_id}: falta 'title'")
        blocks = section.get("blocks")
        if not isinstance(blocks, list) or not blocks:
            raise SheetError(f"secção {section_id}: falta 'blocks'")
        validate_blocks(blocks, f"secção {section_id}")
    return content


def validate_blocks(blocks, place: str) -> list:
    """
    Valida os blocos de uma secção (ou de um cartão escrito no guião).

    Raises:
        SheetError: com `place` e o número do bloco.
    """
    if not isinstance(blocks, list) or not blocks:
        raise SheetError(f"{place}: falta 'blocks'")
    for index, block in enumerate(blocks, start=1):
        where = f"{place}, bloco {index}"
        kind = block.get("type") if isinstance(block, dict) else None
        if kind not in SHEET_BLOCK_TYPES:
            raise SheetError(f"{where}: tipo desconhecido {kind!r}")
        if kind in ("text", "tip") and not str(block.get("text", "")).strip():
            raise SheetError(f"{where}: falta 'text'")
        if kind in ("words", "examples"):
            items = block.get("items")
            if not isinstance(items, list) or not items:
                raise SheetError(f"{where}: falta 'items'")
            for item in items:
                _check_word(item, where)
        if kind == "not":
            items = block.get("items")
            if not isinstance(items, list) or not items or not all(
                isinstance(i, dict) and i.get("wrong") and i.get("right") for i in items
            ):
                raise SheetError(f"{where}: cada item tem 'wrong' e 'right'")
        if kind == "table":
            columns = block.get("columns")
            if not isinstance(columns, list) or not columns:
                raise SheetError(f"{where}: falta 'columns'")
            groups = block.get("groups")
            row_sets = [g.get("rows") for g in groups] if isinstance(groups, list) else [block.get("rows")]
            if isinstance(groups, list) and not all(str(g.get("label", "")).strip() for g in groups):
                raise SheetError(f"{where}: cada grupo tem 'label'")
            for rows in row_sets:
                if not isinstance(rows, list) or not rows:
                    raise SheetError(f"{where}: tabela sem linhas")
                for row in rows:
                    if not isinstance(row, list) or len(row) != len(columns):
                        raise SheetError(f"{where}: linha com número de células diferente das colunas: {row!r}")
                    for cell in row:
                        _check_word(cell, where)
        if kind == "dialogue":
            lines = block.get("lines")
            if not isinstance(lines, list) or not lines or not all(
                isinstance(line, dict) and str(line.get("speaker", "")).strip() and str(line.get("text", "")).strip()
                for line in lines
            ):
                raise SheetError(f"{where}: cada fala tem 'speaker' e 'text'")
        if kind == "chat":
            messages = block.get("messages")
            if not isinstance(messages, list) or not messages or not all(
                isinstance(m, dict) and str(m.get("name", "")).strip() and str(m.get("text", "")).strip()
                for m in messages
            ):
                raise SheetError(f"{where}: cada mensagem tem 'name' e 'text'")
        if kind == "posts":
            posts = block.get("posts")
            if not isinstance(posts, list) or not posts or not all(
                isinstance(p, dict) and str(p.get("name", "")).strip() and str(p.get("text", "")).strip()
                for p in posts
            ):
                raise SheetError(f"{where}: cada publicação tem 'name' e 'text'")
            if "title" in block and not str(block.get("title") or "").strip():
                raise SheetError(f"{where}: 'title' vazio")
        if kind == "image" and not (str(block.get("image", "")).strip() and str(block.get("alt", "")).strip()):
            raise SheetError(f"{where}: a imagem tem 'image' e 'alt'")
    return blocks


def sheet_section(content: dict, section_id: str) -> dict | None:
    """A secção `section_id` da ficha, ou None."""
    return next((s for s in content.get("sections", []) if s.get("id") == section_id), None)
