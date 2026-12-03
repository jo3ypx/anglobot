"""
api/selectors/practice/reference_sheets.py

Leitura: as fichas de conteúdo (ReferenceSheet) de uma skill que o aluno já
pode ver — as das unidades em que concluiu o step da lição dessa skill, a
mesma regra de desbloqueio do banco do Practice (unlocked_unit_codes).
"""
from __future__ import annotations

from ...models import ReferenceSheet
from .practice_bank import unlocked_unit_codes


def _only_section(content: dict | None, section_id: str) -> dict | None:
    """
    A ficha com a secção `section_id` só, ou None quando ela não existe lá.

    O resto da ficha fica de fora: dentro de um exercício, a matéria que
    interessa é a dele, e a da unidade inteira é mais do que ele trata.
    """
    sections = [
        section
        for section in (content or {}).get("sections") or []
        if isinstance(section, dict) and section.get("id") == section_id
    ]
    return {**(content or {}), "sections": sections} if sections else None


def reference_sheets_for(
    *, user, skill: str, variant: str, unit_id: str | None = None, section_id: str | None = None,
) -> list[dict]:
    """
    Fichas desbloqueadas, pela ordem das unidades (nível e depois unidade).

    `unit_id` limita a uma unidade e `section_id` a uma secção dela — é o que o
    material de estudo dentro de um exercício pede, porque aí a matéria que
    interessa é a **desse** exercício. Uma secção que a ficha não tenha devolve
    lista vazia, e é assim que o botão desaparece em vez de abrir um modal
    vazio. Continua a passar pela mesma porta: uma unidade por desbloquear
    devolve lista vazia, venha o pedido de onde vier.

    Returns:
        [{"unit_id", "unit_title", "unit_order", "level", "sheet": content}]
    """
    codes = unlocked_unit_codes(user=user, variant=variant, level=None, skill=skill)
    if unit_id:
        codes = [code for code in codes if code == unit_id]
    if not codes:
        return []
    rows = (
        ReferenceSheet.objects.select_related("unit__level")
        .filter(unit__code__in=codes, variant=variant, skill=skill, active=True)
        .order_by("unit__level__cefr_order", "unit__order")
    )
    sheets = []
    for row in rows:
        content = _only_section(row.content, section_id) if section_id else row.content
        if content is None:
            continue
        sheets.append({
            "unit_id": row.unit.code, "unit_title": row.unit.title, "unit_order": row.unit.order,
            "level": row.unit.level.code, "sheet": content,
        })
    return sheets
