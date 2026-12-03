"""
api/services/practice/saved_sections.py

As secções das fichas que o aluno guarda com o *Guardar* (na lição, no modal
do step e no *Material de estudo*) e vê no cartão *Guardados* do Practice.

Guarda-se a referência (SavedSection: unidade, variante, ficha, secção), nunca
uma cópia: a lista lê o conteúdo da ReferenceSheet no momento, por isso uma
ficha corrigida aparece corrigida e uma secção removida da ficha não
aparece.
"""
from __future__ import annotations

from django.db import IntegrityError, transaction

from ...core.exceptions import ApplicationError
from ...models import CurriculumUnit, ReferenceSheet, SavedSection
from ..lesson.script.sheets import sheet_section


def _item(row: SavedSection, section: dict) -> dict:
    """
    Uma secção guardada no formato devolvido pela API: a referência da linha
    guardada mais o conteúdo lido da ficha no momento.
    """
    return {
        "id": row.id,
        "unit_code": row.unit.code,
        "unit_title": row.unit.title,
        # Número da unidade dentro do nível: é por ele que o aluno a conhece no
        # roadmap ("Unidade 2 — Going to extremes").
        "unit_order": row.unit.order,
        "level": row.unit.level.code if row.unit.level else "",
        "skill": row.skill,
        "section_id": row.section_id,
        "section": {"title": section.get("title", ""), "blocks": section.get("blocks", [])},
        "saved_at": row.created_at.isoformat(),
    }


def saved_sections_list(*, user, variant: str, skill: str | None = None) -> list[dict]:
    """
    As secções guardadas na variante, por nível, unidade e ordem da secção na
    ficha. As que já não existem na ficha ficam de fora.
    """
    rows = SavedSection.objects.filter(user=user, variant=variant).select_related("unit__level")
    if skill:
        rows = rows.filter(skill=skill)
    rows = list(rows)
    sheets = {
        (sheet.unit_id, sheet.skill): sheet.content or {}
        for sheet in ReferenceSheet.objects.filter(
            unit_id__in={row.unit_id for row in rows}, variant=variant, active=True,
        )
    }
    items = []
    for row in rows:
        content = sheets.get((row.unit_id, row.skill))
        section = sheet_section(content, row.section_id) if content else None
        if section is None:
            continue
        order = [s.get("id") for s in content.get("sections", [])].index(row.section_id)
        level = row.unit.level
        items.append(((level.cefr_order if level else 0, row.unit.order, row.skill, order), _item(row, section)))
    return [item for _key, item in sorted(items, key=lambda pair: pair[0])]


def saved_section_add(*, user, variant: str, unit_code: str, skill: str, section: str) -> tuple[dict, bool]:
    """
    Guarda uma secção. Idempotente: guardar uma já guardada devolve a que
    existe.

    Returns:
        (item, criado agora?)

    Raises:
        ApplicationError 404 (saved_section_not_found): a unidade, a ficha ou a
        secção não existe.
    """
    unit = CurriculumUnit.objects.select_related("level").filter(code=unit_code, active=True).first()
    sheet = (
        ReferenceSheet.objects.filter(unit=unit, variant=variant, skill=skill, active=True).first()
        if unit else None
    )
    found = sheet_section(sheet.content or {}, section) if sheet else None
    if found is None:
        raise ApplicationError("Section not found", code="saved_section_not_found", extra={"status": 404})
    try:
        with transaction.atomic():
            row, created = SavedSection.objects.get_or_create(
                user=user, unit=unit, variant=variant, skill=skill, section_id=section,
            )
    except IntegrityError:
        row, created = SavedSection.objects.get(
            user=user, unit=unit, variant=variant, skill=skill, section_id=section,
        ), False
    return _item(row, found), created


def saved_section_remove(*, user, saved_id: int) -> None:
    """Retira uma secção guardada do aluno; 404 se não for dele."""
    deleted, _ = SavedSection.objects.filter(user=user, id=saved_id).delete()
    if not deleted:
        raise ApplicationError("Saved section not found", code="saved_section_not_found", extra={"status": 404})
