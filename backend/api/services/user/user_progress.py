"""
api/services/user/user_progress.py

Operações de escrita sobre UserProgress: criar a variante (progress_init), a voz
do bot e a aprovação do Progress Check (progress_update, com a regra "avançar
unidade, parar no exame do nível" em _advance_unit), o ponto de notificação do
conteúdo de um step (resource_mark_seen) e a sequência de dias
(record_daily_activity). A conclusão dos steps das lições é do motor
(services/lesson/script/completion.py).

steps_mark_completed escreve a mesma marca de step que o motor escreve, para
quem não passa por ele: o comando unlock_steps. A regra de qual é o step
seguinte é importada de lá, não copiada.
"""
from __future__ import annotations

import logging
from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from ...core.exceptions import ApplicationError
from ...models import CurriculumLevel, CurriculumUnit, UserProfile, UserProgress
from ...selectors.curriculum.curriculum import (
    unit_get_first_for_level,
    unit_is_intro_only,
    unit_under_construction,
)

logger = logging.getLogger("anglobot.streak")


def progress_init(
    *, user, variant: str = "UK", current_roadmap_level: str = "A1", bot_voice: str = "",
) -> UserProgress:
    """
    Cria o progresso de uma variante (UK/US).

    - Durante o onboarding (`onboarding_completed` falso) pode repetir-se: o
      fim do onboarding volta a tentar os pedidos que falharam, e reescreve o
      que o pedido anterior criou.
    - Depois do onboarding só cria uma variante que ainda não existe. Para uma
      variante já começada recusa com 409 `progress_already_exists`: um pedido
      repetido nunca apaga o progresso de quem já estuda.
    - Uma variante nova começa no nível em que o aluno está na outra (o
      `current_roadmap_level` e o `placement_level` dela), seja qual for o
      nível pedido pelo browser. Sem outra variante (o onboarding), vale o nível
      pedido, que é o do placement, e tem de ser um nível activo do currículo —
      senão recusa com 400 `invalid_level`.
    """
    variant = variant.upper()
    existing = UserProgress.objects.filter(user=user, variant=variant).first()
    onboarding_completed = UserProfile.objects.filter(user=user, onboarding_completed=True).exists()
    if existing and onboarding_completed:
        raise ApplicationError(
            f"Progress for {variant} already exists", extra={"status": 409}, code="progress_already_exists",
        )

    other = UserProgress.objects.filter(user=user).exclude(variant=variant).order_by("created_at").first()
    if other is not None:
        current_roadmap_level = other.current_roadmap_level or current_roadmap_level
        placement_level = other.placement_level or current_roadmap_level
    else:
        current_roadmap_level = current_roadmap_level.upper()
        # Sem outra variante, o nível é o que o corpo do pedido traz — é o
        # resultado do teste de nivelamento, que o browser declara. Tem de ser
        # um nível do currículo: sem esta recusa qualquer texto passava, e a
        # única paragem era o 404 de unit_get_first_for_level, que diz que
        # falta importar o currículo e não que o nível pedido não existe.
        if not CurriculumLevel.objects.filter(code=current_roadmap_level, active=True).exists():
            raise ApplicationError(
                f"Unknown level {current_roadmap_level}",
                extra={"status": 400},
                code="invalid_level",
            )
        placement_level = existing.placement_level if existing and existing.placement_level else current_roadmap_level

    first_unit = unit_get_first_for_level(current_roadmap_level)
    if not first_unit:
        raise ApplicationError(
            f"No units available for {current_roadmap_level}. Import curriculum first.",
            extra={"status": 404},
        )

    progress, _ = UserProgress.objects.update_or_create(
        user=user,
        variant=variant,
        defaults={
            "current_roadmap_level": current_roadmap_level,
            "placement_level": placement_level,
            "current_level": first_unit.level,
            "current_unit": first_unit,
            "current_unit_code": first_unit.code,
            "current_step_id": "lesson_intro",
            "bot_voice": bot_voice,
            # Nada fica concluído no arranque: os níveis abaixo do placement não
            # são marcados nem aparecem no roadmap, que começa no nível do
            # placement (selectors/curriculum:roadmap_floor_level).
            "completed_units": [],
            "completed_steps": [],
        },
    )
    return progress


def _advance_unit(progress: UserProgress) -> None:
    """
    Regra de negócio: ao completar uma unidade, avança para a próxima unidade
    do mesmo nível; se não houver, o aluno fica onde está, no exame do nível
    (current_step_id "level_exam"). Muta `progress` in-place — quem chama é
    responsável por gravar (progress.save()).

    **Não muda de nível, de propósito.** Quem sobe de nível é o exame
    (services/exam/exam.py:exam_complete), e só quando ele é aprovado no nível
    tentado. O Progress Check fecha a unidade; o exame fecha o nível. Antes, a
    aprovação da última unidade saltava já para o nível seguinte, e como o
    roadmap mostra os níveis até `current_roadmap_level` e desenha o cartão do
    exame do último nível mostrado, o exame do nível acabado nunca chegava a
    aparecer — era empurrado para fora pelo nível novo.

    Única fonte de verdade para esta regra: não deve ser reimplementada noutro
    sítio. A acção UserProgressAdmin.mark_unit_completed (api/admin.py) delega
    aqui, através de progress_update(..., completed_unit=...).
    """
    next_unit = None
    if progress.current_level and progress.current_unit:
        next_unit = (
            CurriculumUnit.objects
            .filter(level=progress.current_level, active=True, order__gt=progress.current_unit.order)
            .order_by("order")
            .first()
        )

    if next_unit:
        progress.current_unit = next_unit
        progress.current_unit_code = next_unit.code
        # A unidade seguinte começa na Introduction.
        progress.current_step_id = "lesson_intro"
        return

    # Era a última unidade do nível: o que falta é o exame. O aluno fica na
    # unidade e no nível onde está — o roadmap continua a mostrar este nível e
    # é aí que o cartão do exame aparece, agora com as unidades todas feitas.
    progress.current_step_id = "level_exam"


def progress_update(
    *,
    user,
    variant: str = "UK",
    completed_step: str | None = None,
    completed_unit: str | None = None,
    bot_voice: str | None = None,
) -> UserProgress:
    """
    Mudanças ao progresso que não são a conclusão de um step de lição (essa é
    do motor, services/lesson/script/completion.py): a voz do bot (o PATCH
    /api/progress/update/) e a aprovação do Progress Check, que marca o step
    "progress_check" e conclui a unidade (services/progress_check/
    progress_check.py), avançando a unidade (_advance_unit) ou parando no exame
    do nível quando a unidade concluída era a última.

    Lê a linha com select_for_update, como a conclusão dos steps, e grava só
    os campos que mudou: um pedido nunca apaga o que outro gravou ao mesmo
    tempo. O step marcado é o da unidade concluída (`completed_unit`), e a
    unidade ou o nível só avançam quando a unidade concluída é a actual — o
    início do Progress Check já o exige (services/progress_check/
    eligibility.py); aqui é a segunda barreira.
    """
    with transaction.atomic():
        progress = UserProgress.objects.select_for_update().filter(user=user, variant=variant).first()
        if not progress:
            raise ApplicationError("Progress not found", extra={"status": 404})

        fields: set[str] = set()
        if completed_step:
            # "<unidade>:<step>", como os steps das lições; o completed_steps_log
            # regista a data da primeira vez.
            unit_code = completed_unit or progress.current_unit_code or ""
            step_key = f"{unit_code}:{completed_step}" if unit_code else completed_step
            if step_key not in progress.completed_steps:
                progress.completed_steps = [*progress.completed_steps, step_key]
                progress.completed_steps_log = [
                    *progress.completed_steps_log,
                    {"step_key": step_key, "completed_at": timezone.now().isoformat()},
                ]
                fields |= {"completed_steps", "completed_steps_log"}

        if bot_voice is not None:
            progress.bot_voice = bot_voice
            fields.add("bot_voice")

        if completed_unit and completed_unit not in progress.completed_units:
            progress.completed_units = [*progress.completed_units, completed_unit]
            # O mesmo evento com a data, ao lado de completed_units.
            progress.completed_units_log = [
                *progress.completed_units_log,
                {"unit_code": completed_unit, "completed_at": timezone.now().isoformat()},
            ]
            fields |= {"completed_units", "completed_units_log"}
            if completed_unit == progress.current_unit_code:
                _advance_unit(progress)
                fields |= {"current_unit", "current_unit_code", "current_step_id"}

        if fields:
            progress.save(update_fields=[*sorted(fields), "updated_at"])
    return progress


def steps_mark_completed(*, user, variant: str, unit, steps: list[str]) -> list[str]:
    """
    Marca steps de lição de uma unidade como concluídos sem os fazer.

    Escreve o mesmo que o motor escreve no fim de um guião
    (services/lesson/script/completion.py:step_completion_record): a chave
    "<unidade>:<step>" em completed_steps, a data em completed_steps_log e,
    quando a unidade é a actual, o current_step_id no step a seguir ao mais
    avançado dos marcados — a regra de qual é esse vem de next_step_id, a
    mesma que o motor usa.

    O que **não** escreve: o relatório do fim do step, que não existe sem a
    lição ter corrido. A secção de lições concluídas do perfil mostra esses
    steps só com o nome, que é o comportamento dela para um step sem relatório.

    Não serve o "progress_check": esse é da aprovação do Progress Check e
    escreve-se por progress_update(completed_step=..., completed_unit=...).

    Args:
        unit:  o CurriculumUnit a que os steps pertencem.
        steps: ids de steps de lição; os que não existem na unidade são
               ignorados, e os já concluídos também.

    Returns:
        As chaves acrescentadas agora, pela ordem da unidade; lista vazia se
        não havia nada por marcar ou se a variante não tem progresso.
    """
    from ..lesson.script.completion import next_step_id, unit_steps

    order = unit_steps(unit)
    pedidos = [step for step in order if step in steps]
    if not pedidos:
        return []

    with transaction.atomic():
        progress = UserProgress.objects.select_for_update().filter(user=user, variant=variant).first()
        if not progress:
            return []

        feitos = list(progress.completed_steps or [])
        log = list(progress.completed_steps_log or [])
        novos = [f"{unit.code}:{step}" for step in pedidos if f"{unit.code}:{step}" not in feitos]
        agora = timezone.now().isoformat()
        for chave in novos:
            feitos.append(chave)
            log.append({"step_key": chave, "completed_at": agora})

        # O current_step_id acompanha o step mais avançado que a unidade tem
        # concluído, e não o último da lista pedida: marcar um step do meio
        # depois de um do fim não devolve o aluno para trás.
        concluidos = [step for step in order if f"{unit.code}:{step}" in feitos]
        fields: list[str] = []
        if novos:
            progress.completed_steps = feitos
            progress.completed_steps_log = log
            fields += ["completed_steps", "completed_steps_log"]
        if concluidos and progress.current_unit_code == unit.code:
            seguinte = next_step_id(
                steps=order,
                step=concluidos[-1],
                under_construction=unit_under_construction(unit=unit, variant=variant),
                intro_only=unit_is_intro_only(unit),
            )
            if seguinte and seguinte != progress.current_step_id:
                progress.current_step_id = seguinte
                fields.append("current_step_id")
        if fields:
            progress.save(update_fields=[*fields, "updated_at"])
    return novos


def resource_mark_seen(*, user, variant: str, unit_code: str, resource_key: str) -> None:
    """
    Ponto de notificação do botão "Conteúdo da lição" de um step no
    roadmap: chamado quando o utilizador abre esse modal (resource_key
    "content:<step>"). Idempotente — adicionar a mesma combinação
    duas vezes não faz nada da segunda vez em diante.
    """
    progress = UserProgress.objects.filter(user=user, variant=variant).first()
    if not progress:
        return

    key = f"{unit_code}:{resource_key}"
    if key in progress.viewed_step_resources:
        return

    progress.viewed_step_resources = [*progress.viewed_step_resources, key]
    progress.save(update_fields=["viewed_step_resources"])


def record_daily_activity(*, user) -> None:
    """
    Regista que o aluno estudou HOJE — no dia local dele (study_time.local_today,
    o fuso guardado no perfil) — e actualiza a sequência de dias
    (current_streak, longest_streak, last_activity_date) do UserProgress da
    variante activa.

    Chamado pelo relógio de estudo (services/user/study_time.py:study_ping, com
    tempo confirmado) e pelas respostas: cada turno do /api/chat/ e das lições.

    Idempotente no mesmo dia. Se o último dia activo foi ontem, a sequência
    sobe; se não (um dia falhado, ou a primeira vez), recomeça em 1.

    Nunca propaga uma excepção: uma falha aqui não pode rebentar o pedido que
    a chamou.
    """
    from .study_time import local_today

    try:
        profile = UserProfile.objects.filter(user=user).first()
        variant = profile.active_variant if profile else "UK"
        progress = UserProgress.objects.filter(user=user, variant=variant).first()
        if not progress:
            return

        today = local_today(profile)
        if progress.last_activity_date == today:
            return
        if progress.last_activity_date == today - timedelta(days=1):
            progress.current_streak += 1
        else:
            progress.current_streak = 1

        progress.longest_streak = max(progress.longest_streak, progress.current_streak)
        progress.last_activity_date = today
        progress.save(update_fields=[
            "current_streak", "longest_streak", "last_activity_date",
        ])
    except Exception:
        logger.exception("Failed to record daily activity/streak for user_id=%s", getattr(user, "id", None))
