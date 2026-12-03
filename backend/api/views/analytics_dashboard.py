"""
api/views/analytics_dashboard.py

Dashboard de KPIs agregados/de sistema, só para staff — pedido
explicitamente para NÃO ser visível ao utilizador comum. Vive dentro do
admin do Django (staff_member_required), sem endpoint de API separado:
os dados são recolhidos aqui, no servidor, e passados directamente para
o template via contexto — evita ter de resolver autenticação cruzada
entre a sessão do admin e o JWT usado pelo resto da app.

Os gráficos usam o Chart.js servido pelo próprio Django
(api/static/analytics/chart.umd.min.js): a página não contacta nenhum CDN.
"""
from __future__ import annotations

from django.contrib import admin
from django.contrib.admin.views.decorators import staff_member_required
from django.shortcuts import render
from django.utils import timezone

from ..selectors.analytics import (
    assessment_abandonment_get,
    component_performance_get,
    curriculum_content_coverage_get,
    exam_content_coverage_get,
    exam_pass_rate_get,
    funnel_get,
    lesson_activity_get,
    level_distribution_get,
    moderation_stats_get,
    placement_stats_get,
    practice_activity_get,
    stuck_points_get,
    study_activity_get,
    user_counts_get,
)

# Módulos do exame, pela ordem das colunas da grelha de cobertura.
EXAM_MODULES = [
    ("listening", "Listening"),
    ("reading_use_of_english", "Reading & Use of English"),
    ("writing", "Writing"),
    ("speaking", "Speaking"),
]


# Os nomes dos steps como nas tabs da app.
STEP_LABELS = {
    "lesson_intro": "Introduction", "vocabulary": "Vocabulary", "grammar_in_context": "Grammar",
    "reading": "Reading", "listening": "Listening", "speaking": "Speaking", "writing": "Writing",
}


def _exam_matrix(rows: list[dict]) -> list[dict]:
    """A lista (nível, variante, módulo, nº) em grelha: uma linha por nível e variante."""
    matrix: dict[tuple, dict] = {}
    for row in rows:
        line = matrix.setdefault((row["level"], row["variant"]), {
            "level": row["level"], "variant": row["variant"], "counts": {}})
        line["counts"][row["module"]] = row["exercise_count"]
    return [
        {**line, "cells": [line["counts"].get(module, 0) for module, _label in EXAM_MODULES]}
        for line in matrix.values()
    ]


@staff_member_required
def analytics_dashboard_view(request):
    """
    GET /admin/analytics/

    Junta os KPIs agregados (utilizadores, funil, estudo, lições, Practice,
    exame, desistências, Progress Check, validação técnica do IRT, cobertura
    de conteúdo, moderação das conversas) — cada um calculado por
    api/selectors/analytics.py, sem escrita nenhuma. Só staff/superuser
    consegue aceder (staff_member_required redirecciona para o login do
    admin, tal como qualquer página do admin).
    """
    lesson_activity = lesson_activity_get()
    for row in lesson_activity["by_step"]:
        row["step_label"] = STEP_LABELS.get(row["step"], row["step"])
    funnel = funnel_get()
    abandonment = assessment_abandonment_get()
    context = {
        # O contexto que o admin do Django dá às suas páginas (cabeçalho do
        # site, links do utilizador, tema, barra lateral das apps).
        **admin.site.each_context(request),
        "title": "Analytics",
        "generated_at": timezone.localtime(),
        "user_counts": user_counts_get(),
        "level_distribution": level_distribution_get(),
        "exam_pass_rate": exam_pass_rate_get(),
        "stuck_points": stuck_points_get(),
        "component_performance": component_performance_get(),
        "placement_stats": placement_stats_get(),
        "curriculum_coverage": curriculum_content_coverage_get(),
        "exam_modules": [label for _module, label in EXAM_MODULES],
        "exam_matrix": _exam_matrix(exam_content_coverage_get()),
        "lesson_activity": lesson_activity,
        "moderation": moderation_stats_get(),
        # O template não escreve tuplos: as duas tabelas do funil e das
        # desistências vão já em pares (título, linhas).
        "funnel_tables": [
            ("All time", funnel["all_time"]),
            (f"Accounts created in the last {funnel['days']} days", funnel["recent"]),
        ],
        "study": study_activity_get(),
        "practice": practice_activity_get(),
        "abandonment_tables": [
            ("Level exam", abandonment["exam"]),
            ("Progress Check (by the unit's level)", abandonment["progress_check"]),
        ],
    }
    return render(request, "analytics/dashboard.html", context)
