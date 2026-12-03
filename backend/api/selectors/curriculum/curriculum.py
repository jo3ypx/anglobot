"""
api/selectors/curriculum/curriculum.py

Leitura pura sobre CurriculumLevel / CurriculumUnit — sem escrita.
"""
from __future__ import annotations

from ...models import CurriculumLevel, CurriculumUnit, ProgressCheckExercise, UserProgress
from ...models.lesson.lesson_content import LESSON_STEP_ORDER

# Os steps de uma unidade construída, pela ordem das lições: a ordem canónica
# do servidor, importada e não copiada
# (models/lesson/lesson_content.py:LESSON_STEP_ORDER). O nome fica, porque é
# por ele que o resto deste ficheiro a lê.
LESSON_STEPS = LESSON_STEP_ORDER


def units_with_progress_check(*, variant: str) -> set[str]:
    """Códigos das unidades com exercícios de Progress Check activos nesta variante."""
    return set(
        ProgressCheckExercise.objects.filter(variant=variant.upper(), active=True)
        .values_list("unit__code", flat=True)
        .distinct()
    )


def unit_is_intro_only(unit: CurriculumUnit) -> bool:
    """
    True se a unidade é só de introdução, marcada com `"intro_only": true` no
    _unit.json: tem apenas o step de introdução, não tem Progress Check e fica
    concluída quando esse step é concluído.

    Sem esta marca, uma unidade assim ficaria sempre em construção e bloquearia
    o exame do nível, que vem a seguir.
    """
    data = unit.data or {}
    return bool(data.get("intro_only")) and "lesson_intro" in (data.get("steps") or [])


def unit_under_construction(*, unit: CurriculumUnit, variant: str, pc_units: set[str] | None = None) -> bool:
    """
    True se a unidade ainda não está construída: falta-lhe algum dos
    LESSON_STEPS (CurriculumUnit.data["steps"], só os guiões do motor das
    lições) ou não tem Progress Check nesta variante. O roadmap tapa com um blur
    o que vem depois dos steps que ela já tem, até ao fim do nível, e o
    Progress Check dela não começa. `pc_units` (units_with_progress_check)
    evita uma consulta por unidade quando se vêem várias.

    Uma unidade **só Introduction** (unit_is_intro_only) não está em
    construção: está completa como foi desenhada.
    """
    if unit_is_intro_only(unit):
        return False
    steps = set((unit.data or {}).get("steps") or [])
    if not set(LESSON_STEPS) <= steps:
        return True
    if pc_units is None:
        pc_units = units_with_progress_check(variant=variant)
    return unit.code not in pc_units


def unit_get_first_for_level(level_code: str) -> CurriculumUnit | None:
    """Primeira unidade activa do nível, pela ordem do roadmap; None se não houver."""
    return (
        CurriculumUnit.objects.filter(level__code=level_code.upper(), active=True)
        .order_by("order")
        .first()
    )


def unit_get_detail(unit_code: str) -> CurriculumUnit | None:
    """Unidade activa com este código; None se não existir ou estiver desactivada."""
    return CurriculumUnit.objects.filter(code=unit_code, active=True).first()


def roadmap_floor_level(*, placement_level: str | None, current_roadmap_level: str) -> str:
    """
    Nível mais baixo que o roadmap mostra.

    O caminho começa onde o teste de nivelamento colocou o aluno e acaba no
    nível actual: os níveis abaixo do placement nunca aparecem, porque o aluno
    não os fez nem os vai fazer: marcá-los como concluídos seria falso e abria
    dezenas de lições por fazer. Os níveis entre o
    placement e o actual são os que ele percorreu de facto e ficam à vista.

    Args:
        placement_level:       UserProgress.placement_level, ou None sem progresso.
        current_roadmap_level: nível actual do roadmap.

    Returns:
        O código do nível mais baixo a mostrar. Sem placement, é o nível
        actual: mostra-se só onde ele está, nunca mais do que isso.
    """
    return (placement_level or current_roadmap_level).upper()


def _build_lock_statuses(
    units,
    completed_units: set[str],
    current_unit_code: str | None,
) -> dict[str, str]:
    """
    Computa o lock_status de cada unidade — devolve {code: status}.
    Injectado no contexto do CurriculumLevelSerializer / CurriculumUnitSerializer.
    """
    statuses = {}
    for unit in units:
        if unit.code in completed_units:
            statuses[unit.code] = "completed"
        elif unit.code == current_unit_code:
            statuses[unit.code] = "current"
        else:
            statuses[unit.code] = "locked"
    return statuses


def level_units_all_completed(*, user, level_code: str, variant: str) -> bool:
    """
    Todas as unidades activas deste nível estão concluídas por este aluno nesta
    variante?

    É a mesma regra que o roadmap desenha: o cartão do exame de nível só fica
    disponível quando todas as unidades do nível têm `lock_status` "completed"
    (components/dashboard/roadmap/RoadmapPath.tsx), e "completed" é pertencer
    ao `completed_units` do UserProgress (_build_lock_statuses, acima).

    Um nível sem unidades activas devolve False: não há percurso feito, logo
    não há percurso concluído.
    """
    codes = set(
        CurriculumUnit.objects
        .filter(level__code=level_code, active=True)
        .values_list("code", flat=True)
    )
    if not codes:
        return False
    progress = UserProgress.objects.filter(user=user, variant=variant).first()
    completed = set(progress.completed_units or []) if progress else set()
    return codes <= completed


def roadmap_get(*, user, variant: str = "UK", current_roadmap_level: str = "A1") -> dict | None:
    """
    Devolve os dados necessários para montar o roadmap do utilizador, ou
    None se o nível inicial não existir (a view traduz isso para 404).

    Só os níveis entre o do placement e o actual entram (roadmap_floor_level):
    o aluno vê o nível onde o teste o colocou, os que percorreu desde então e
    mais nada.
    """
    current_roadmap_level = current_roadmap_level.upper()
    completed_units: set[str] = set()
    completed_steps: list[str] = []
    # viewed_step_resources: os recursos de step já abertos pelo aluno,
    # devolvidos aqui além de em /api/progress/, porque o roadmap já lê o resto
    # do progresso por este caminho e assim evita um segundo pedido.
    viewed_step_resources: list[str] = []
    current_unit_code: str | None = None
    placement_level: str | None = None
    # Níveis cujo exame foi aprovado (UserProgress.level_tests, escrito por
    # services/exam/exam.py). É daqui que sai o visto do separador do nível e o
    # estado concluído do cartão do exame: as unidades todas feitas não
    # certificam o nível, só o exame o faz.
    passed_exam_levels: set[str] = set()
    # current_step_id: o step em que o aluno está. Por omissão é o primeiro da
    # unidade ("lesson_intro"), para um aluno sem UserProgress não aparecer com
    # esse step já concluído. O mesmo valor por omissão existe no frontend, em
    # Lessons.tsx.
    current_step_id = "lesson_intro"

    progress = UserProgress.objects.filter(user=user, variant=variant).first()
    if progress:
        completed_units = set(progress.completed_units or [])
        completed_steps = progress.completed_steps or []
        viewed_step_resources = progress.viewed_step_resources or []
        current_unit_code = progress.current_unit_code
        current_step_id = progress.current_step_id or "lesson_intro"
        current_roadmap_level = progress.current_roadmap_level
        placement_level = progress.placement_level
        # A chave do registo é o nível **tentado**; o visto pertence ao nível
        # **certificado**, que é outro quando a prova ficou pela janela de
        # baixo (models/exam/session.py: determine_certified_level certifica o
        # nível anterior). Sem esta distinção, quem tenta o B2 e certifica o B1
        # fica com o visto no separador do B2. A chave serve de recurso para as
        # entradas gravadas sem o campo.
        passed_exam_levels = {
            (entry.get("certified_level") or code)
            for code, entry in (progress.level_tests or {}).items()
            if isinstance(entry, dict) and entry.get("passed")
        }

    current_roadmap_level_obj = CurriculumLevel.objects.filter(code=current_roadmap_level, active=True).first()
    if not current_roadmap_level_obj:
        return None

    # Janela do roadmap: do nível do placement até ao nível actual. O limite
    # de baixo desconhecido (nível apagado ou inactivo) recolhe a janela ao
    # nível actual, que é o mínimo seguro — nunca mostra níveis a mais.
    floor_code = roadmap_floor_level(
        placement_level=placement_level, current_roadmap_level=current_roadmap_level,
    )
    floor_level_obj = CurriculumLevel.objects.filter(code=floor_code, active=True).first()
    floor_order = min(
        floor_level_obj.cefr_order if floor_level_obj else current_roadmap_level_obj.cefr_order,
        current_roadmap_level_obj.cefr_order,
    )

    levels = CurriculumLevel.objects.filter(
        active=True,
        cefr_order__gte=floor_order,
        cefr_order__lte=current_roadmap_level_obj.cefr_order,
    ).order_by("cefr_order").prefetch_related("units")

    if not current_unit_code:
        first_unit = (
            CurriculumUnit.objects
            .filter(level__in=levels, active=True)
            .order_by("level__cefr_order", "order")
            .first()
        )
        if first_unit:
            current_unit_code = first_unit.code

    all_units = CurriculumUnit.objects.filter(level__in=levels, active=True)
    lock_statuses = _build_lock_statuses(all_units, completed_units, current_unit_code)

    return {
        "variant": variant,
        "current_roadmap_level": current_roadmap_level,
        "current_unit_id": current_unit_code,
        "current_step_id": current_step_id,
        "completed_steps": completed_steps,
        "viewed_step_resources": viewed_step_resources,
        "levels": levels,
        "lock_statuses": lock_statuses,
        "passed_exam_levels": passed_exam_levels,
    }
