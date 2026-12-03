"""api/views/curriculum/roadmap.py — roadmap do currículo, detalhe da unidade e conteúdo de cada step"""
from __future__ import annotations
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from ...core.exception_handlers import error_payload
from ...selectors.curriculum.curriculum import roadmap_get, unit_get_detail, units_with_progress_check
from ...selectors.exam.exam import exam_levels_available
from ...selectors.user.progress import active_variant_get
from ...serializers.curriculum.roadmap import CurriculumLevelSerializer, CurriculumUnitSerializer
from ...services.lesson.lesson_content import UNIT_METADATA_KEYS, lesson_context_get
from ...services.lesson.script.script_format import ENGINE_VERSION, is_script


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def get_roadmap(request):
    """
    Roadmap do aluno (GET /api/roadmap/): os níveis até ao desbloqueado, com as
    unidades, o estado de cada uma e a posição actual do aluno.

    Sem `variant` no pedido, usa a variante activa da conta — e não "UK". É o
    que permite ao browser pedir o roadmap de imediato: ter de ir buscar o
    perfil só para saber a variante põe duas idas e voltas em série antes de o
    ecrã ter o que desenhar. A resposta diz sempre qual a variante que serviu,
    por isso quem pede sem a indicar fica a sabê-la por ela.

    Um nível inexistente dá 404 com o código "level_not_found".
    """
    variant = request.query_params.get("variant") or active_variant_get(user=request.user)
    current_roadmap_level = request.query_params.get("current_roadmap_level", "A1")

    result = roadmap_get(user=request.user, variant=variant, current_roadmap_level=current_roadmap_level)
    if result is None:
        return Response(
            error_payload(f"Curriculum level {current_roadmap_level.upper()} not found.", "level_not_found"),
            status=404,
        )

    levels_data = CurriculumLevelSerializer(
        result["levels"], many=True, context={
            "lock_statuses": result["lock_statuses"],
            "variant": result["variant"],
            "progress_check_units": units_with_progress_check(variant=result["variant"]),
            "exam_levels": exam_levels_available(variant=result["variant"]),
            "passed_exam_levels": result["passed_exam_levels"],
        },
    ).data

    return Response({
        "variant": result["variant"],
        "current_roadmap_level": result["current_roadmap_level"],
        "current_unit_id": result["current_unit_id"],
        "current_step_id": result["current_step_id"],
        "completed_steps": result["completed_steps"],
        "viewed_step_resources": result["viewed_step_resources"],
        "levels": levels_data,
    })


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def get_unit_detail(request, unit_id):
    """
    Detalhe de uma unidade (GET /api/roadmap/unit/<unit_id>/).

    Uma unidade inexistente dá 404 com o código "unit_not_found".
    """
    variant = request.query_params.get("variant", "UK")
    unit = unit_get_detail(unit_code=unit_id)
    if not unit:
        return Response(error_payload("Unit not found", "unit_not_found"), status=404)

    data = unit.data or {}
    unit_data = CurriculumUnitSerializer(
        unit, context={"lock_statuses": {unit.code: "current"}, "variant": variant.upper()},
    ).data

    # get_unit_detail expõe campos adicionais não presentes no roadmap
    return Response({
        **unit_data,
        "cefr": unit.level.code,
        "variant": variant,
        "strands": {
            "communication": data.get("communication", {}),
            "reading": data.get("reading", {}),
            "listening": data.get("listening", {}),
            "writing": data.get("writing", {}),
            "language_systems": data.get("language_systems", {}),
        },
    })


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def get_lesson_step_content(request, unit_id, step):
    """
    O que o browser precisa para abrir um step da lição: a versão do motor, o
    objectivo e os metadados da unidade. O guião (LessonStepContent) tem as
    respostas dos exercícios e nunca vai para o browser; a conversa chega por
    POST /api/lesson/script/. 404 quando o step não tem guião.
    get_unit_detail lê outra fonte, CurriculumUnit.data.
    """
    variant = request.query_params.get("variant", "UK")
    ctx = lesson_context_get(unit_code=unit_id, step=step, variant=variant)
    if not is_script(ctx):
        return Response(
            error_payload(
                f"No content found for unit={unit_id} step={step} variant={variant}",
                "lesson_content_not_found",
            ),
            status=404,
        )
    return Response({
        "engine": ENGINE_VERSION,
        "objective": ctx.get("objective", ""),
        **{key: ctx[key] for key in UNIT_METADATA_KEYS if key in ctx},
    })
