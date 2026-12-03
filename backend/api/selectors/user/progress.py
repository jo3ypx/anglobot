"""
api/selectors/user/progress.py

Leitura sobre UserProgress e métricas do perfil derivadas do progresso e das
avaliações. Tudo é filtrado pela variante (UK/US): cada variante tem o seu
próprio progresso.
"""
from __future__ import annotations

from ...models import CurriculumUnit, UserProgress
from ...models.lesson.lesson_content import LESSON_STEP_ORDER


def progress_get(*, user, variant: str = "UK") -> UserProgress | None:
    """UserProgress do aluno na variante, ou None."""
    return UserProgress.objects.filter(user=user, variant=variant).first()


def active_variant_get(*, user) -> str:
    """
    Variante activa da conta ("UK" se o perfil ainda não existir).

    Existe para os endpoints que dependem da variante poderem responder a um
    pedido que não a indique. Sem isto, o browser tem de ir buscar o perfil e
    esperar por ele antes de poder pedir o roadmap ou o progresso: duas idas e
    voltas em série antes de haver alguma coisa para desenhar.
    """
    from ...models import UserProfile

    variant = (
        UserProfile.objects.filter(user=user).values_list("active_variant", flat=True).first()
    )
    return variant or "UK"


def completed_lessons_get(*, progress: UserProgress) -> list[dict]:
    """
    Unidades concluídas, pela ordem de completed_units_log (escrito por
    services/user/user_progress.py:progress_update).

    Returns:
        [{"unit_code", "title", "completed_at"}]; sem CurriculumUnit, o título
        é o código.
    """
    log = progress.completed_units_log or []
    codes = [
        entry.get("unit_code")
        for entry in log
        if isinstance(entry, dict) and entry.get("unit_code")
    ]
    units_by_code = {
        u.code: u for u in CurriculumUnit.objects.filter(code__in=codes)
    }

    result = []
    for entry in log:
        if not isinstance(entry, dict):
            continue
        code = entry.get("unit_code")
        unit = units_by_code.get(code)
        result.append({
            "unit_code": code,
            "title": unit.title if unit else (code or ""),
            "completed_at": entry.get("completed_at"),
        })
    return result


# Ordem pedagógica dos steps: a ordem canónica do servidor, importada e não
# copiada (models/lesson/lesson_content.py:LESSON_STEP_ORDER).
CANONICAL_STEP_ORDER = LESSON_STEP_ORDER


# O passo que a aprovação do Progress Check escreve em completed_steps
# (services/user/user_progress.py: progress_update). Não é uma lição.
PROGRESS_CHECK_STEP = "progress_check"


def _order_steps_roadmap(step_ids: set[str]) -> list[str]:
    """
    Os steps pela ordem do roadmap, com os desconhecidos no fim.

    É a **excepção** à regra do perfil, que é a data mais recente em cima: uma
    unidade lê-se na ordem em que se estuda, e invertê-la punha a Escrita antes
    da Introdução. A ordem é a do roadmap — o CANONICAL_STEP_ORDER é cópia do
    LESSON_STEPS de selectors/curriculum/curriculum.py, que é por onde o
    roadmap desenha as tabs de uma unidade.

    Quem ordena por data são as unidades, os níveis e as tentativas de prova.
    """
    return sorted(step_ids, key=lambda s: (
        CANONICAL_STEP_ORDER.index(s) if s in CANONICAL_STEP_ORDER else len(CANONICAL_STEP_ORDER),
        s,
    ))


def _unit_newest_at(linha: dict) -> str:
    """
    A data mais recente da unidade: a maior das datas dos seus steps.

    Os steps vêm pela ordem do roadmap e não pela data, por isso a mais recente
    não é a do primeiro: procura-se em todos. Sem nenhum step com data, devolve
    a cadeia vazia, que fica em último numa ordenação decrescente e deixa o
    desempate por nível e por order valer.
    """
    datas = [s["completed_at"] for s in linha["steps_detail"] if s.get("completed_at")]
    return max(datas) if datas else ""


def completed_steps_by_unit_get(*, progress: UserProgress) -> list[dict]:
    """
    Steps de lição concluídos agrupados por unidade (completed_steps,
    "unit_code:step_id").

    **As unidades vêm da mais recente para a mais antiga**, pela data do step
    mais recente de cada uma: é a ordem da secção "Lições concluídas" do
    perfil, que é o único sítio que lê esta função. Uma unidade sem data
    nenhuma fica no fim, por nível e por order.

    **Os steps dentro de uma unidade vêm pela ordem do roadmap**, e não por
    data: é a excepção, e a razão está em _order_steps_roadmap.

    O "progress_check" **não entra**: não é uma lição, tem a sua própria secção
    no perfil, e o nome dele não tem tradução nenhuma na lista dos steps. A
    chave "<unidade>:progress_check" continua em completed_steps, que é de onde
    o roadmap lê o estado do Progress Check da unidade
    (frontend lib roadmapUtils.ts: getProgressCheckStatus) — o que sai daqui é
    só a vista do perfil.

    A unidade só conta como concluída se estiver em completed_units_log, o que
    acontece quando o Progress Check dela é aprovado
    (services/user/user_progress.py: progress_update).

    Returns:
        [{"unit_code", "unit_title", "unit_order", "level", "unit_completed",
          "completed_at", "steps", "steps_detail"}]
    """
    steps_log = progress.completed_steps or []
    units_log = progress.completed_units_log or []

    completed_at_by_unit = {
        entry.get("unit_code"): entry.get("completed_at")
        for entry in units_log
        if isinstance(entry, dict) and entry.get("unit_code")
    }

    steps_by_unit: dict[str, list[str]] = {}
    for entry in steps_log:
        if not isinstance(entry, str) or ":" not in entry:
            continue
        unit_code, step_id = entry.split(":", 1)
        if step_id == PROGRESS_CHECK_STEP:
            continue
        steps_by_unit.setdefault(unit_code, []).append(step_id)

    if not steps_by_unit:
        return []

    units_by_code = {
        u.code: u
        for u in CurriculumUnit.objects.filter(
            code__in=steps_by_unit.keys()
        ).select_related("level")
    }

    # Data e relatório de cada step concluído (completed_steps_log), por chave
    # "unit_code:step_id": a secção "Lições concluídas" do perfil mostra uma
    # linha por lição, com a data e o relatório do fim (engine.summary_report,
    # gravado pelo servidor ao concluir o step), que o browser escreve na
    # língua da interface (components/chat/lesson/StepReport.tsx).
    detail_by_key: dict[str, dict] = {}
    for entry in progress.completed_steps_log or []:
        if not isinstance(entry, dict) or not entry.get("step_key"):
            continue
        report = entry.get("report")
        detail_by_key[entry["step_key"]] = {
            "completed_at": entry.get("completed_at"),
            "report": report if isinstance(report, dict) else None,
        }

    result = []
    for unit_code, step_ids in steps_by_unit.items():
        unit = units_by_code.get(unit_code)
        ordered_steps = _order_steps_roadmap(set(step_ids))
        result.append({
            "unit_code": unit_code,
            "unit_title": unit.title if unit else unit_code,
            "unit_order": unit.order if unit else 0,
            "level": unit.level.code if unit and unit.level else "",
            "unit_completed": unit_code in completed_at_by_unit,
            "completed_at": completed_at_by_unit.get(unit_code),
            "steps": ordered_steps,
            # `steps` leva só os ids; `steps_detail` leva a data e o resumo
            # de cada step. Os dois são servidos: quem só precisa da ordem lê
            # o primeiro.
            "steps_detail": [
                {
                    "step_id": step_id,
                    **detail_by_key.get(f"{unit_code}:{step_id}", {"completed_at": None, "report": None}),
                }
                for step_id in ordered_steps
            ],
        })

    # Do mais recente para o mais antigo, pela data do step mais recente da
    # unidade: é o primeiro da lista, que já foi ordenada acima. Uma unidade sem
    # data nenhuma vai para o fim, por nível e por order — a ordem alfabética
    # dos códigos A1..C2 coincide com a ordem CEFR.
    result.sort(key=lambda r: (r["level"], r["unit_order"]))
    result.sort(key=_unit_newest_at, reverse=True)
    return result


def lesson_step_accuracy(state: dict) -> float | None:
    """
    Percentagem de acertos à 1.ª tentativa num step com guião (o que o motor
    guarda em state["scores"]); None sem exercícios corrigidos.
    """
    scores = (state or {}).get("scores") or {}
    correct = sum(int(score.get("correct", 0)) for score in scores.values() if isinstance(score, dict))
    total = sum(int(score.get("total", 0)) for score in scores.values() if isinstance(score, dict))
    return round(100 * correct / total, 1) if total else None


def average_accuracy_get(*, user, variant: str = "UK") -> float | None:
    """
    Média simples, com uma casa decimal, das pontuações das sessões
    concluídas na variante, cada uma com o mesmo peso:
    ProgressCheckSession.score, ExamSession.percentage() e os steps das lições
    com guião concluídos (acertos à 1.ª tentativa nos exercícios do step,
    lesson_step_accuracy). None se não houver nenhuma.
    """
    from ...models import ExamSession, LessonStepSession, ProgressCheckSession

    scores: list[float] = list(
        ProgressCheckSession.objects
        .filter(user=user, variant=variant, status="completed")
        .values_list("score", flat=True)
    )
    scores.extend(
        session.percentage()
        for session in ExamSession.objects.filter(user=user, variant=variant, status="completed")
    )
    for state in LessonStepSession.objects.filter(user=user, variant=variant, completed=True).values_list(
        "state", flat=True,
    ):
        accuracy = lesson_step_accuracy(state)
        if accuracy is not None:
            scores.append(accuracy)

    if not scores:
        return None
    return round(sum(scores) / len(scores), 1)


def sheet_words(sheet: dict) -> set[str]:
    """
    As palavras de uma ficha de vocabulário (as que têm clip, sílabas ou
    bandeira: \"Spain\", \"Spanish\"), em minúsculas e sem repetidas. As
    frases de exemplo e as dicas não contam.
    """
    words: set[str] = set()

    def visit(value) -> None:
        """Percorre a ficha em profundidade e junta a `words` as palavras que encontrar."""
        if isinstance(value, dict):
            text = value.get("text")
            if isinstance(text, str) and text.strip() and any(key in value for key in ("syllables", "audio", "flag")):
                words.add(" ".join(text.lower().split()))
            for child in value.values():
                visit(child)
        elif isinstance(value, list):
            for child in value:
                visit(child)

    visit(sheet)
    return words


def total_words_get(*, progress: UserProgress | None) -> int:
    """
    Palavras aprendidas na variante: as palavras das fichas de vocabulário das
    unidades cujo step de vocabulário está concluído, sem repetidas. As
    palavras guardadas na Word of the Day não entram nesta contagem.
    """
    from ...models import ReferenceSheet

    if progress is None:
        return 0
    units = [
        entry.split(":", 1)[0]
        for entry in progress.completed_steps or []
        if isinstance(entry, str) and entry.endswith(":vocabulary")
    ]
    words: set[str] = set()
    for content in ReferenceSheet.objects.filter(
        unit__code__in=units, variant=progress.variant, skill="vocabulary", active=True,
    ).values_list("content", flat=True):
        words |= sheet_words(content)
    return len(words)


def time_to_level_up_get(*, user, variant: str = "UK") -> list[dict]:
    """
    Dias entre subidas de nível na variante. Conta como subida um exame de
    nível concluído e aprovado em que certified_level == level (ver
    models/exam/session.py:determine_certified_level). O primeiro intervalo
    conta desde a criação do UserProgress da variante; os seguintes, desde a
    subida anterior.

    Um nível conta uma vez. Repetir o exame de um nível já certificado é
    permitido — a porta de entrada só exige as unidades concluídas e o período
    de espera —, e cada tentativa é uma sessão nova: fica a primeira, que é a
    subida. O registo de certificação, UserProgress.level_tests, é um
    dicionário por nível e já tem essa semântica.

    Uma sessão de demonstração não entra: o exame marca-a como aprovada mas
    exam_complete não lhe escreve level_tests nem mexe no percurso, logo não
    subiu ninguém de nível.

    Returns:
        Por ordem cronológica:
        [{"level": "A2", "completed_at": "...", "days_since_previous": 14}, ...]
    """
    from ...models import ExamSession

    level_ups = (
        ExamSession.objects
        .filter(user=user, variant=variant, status="completed", passed=True)
        .exclude(demo=True)
        .exclude(completed_at__isnull=True)
        .order_by("completed_at")
    )

    progress = UserProgress.objects.filter(user=user, variant=variant).order_by("created_at").first()
    previous_date = progress.created_at.date() if progress else None

    result = []
    reached: set[str] = set()
    for session in level_ups:
        if session.certified_level != session.level:
            continue  # não atingiu o nível pedido
        if session.certified_level in reached:
            continue  # nível já subido; esta é uma tentativa repetida
        reached.add(session.certified_level)
        completed_date = session.completed_at.date()
        days_since_previous = (
            (completed_date - previous_date).days
            if previous_date is not None
            else None
        )
        result.append({
            "level": session.certified_level,
            "completed_at": session.completed_at.isoformat(),
            "days_since_previous": days_since_previous,
        })
        previous_date = completed_date

    return result


def milestones_get(*, user, variant: str = "UK") -> list[dict]:
    """
    Marcos do aluno na variante, com data, por ordem cronológica. Só junta
    dados já gravados; não há pontos nem recompensas.

    Tipos: "first_unit_completed" (primeira entrada de completed_units_log),
    "first_lesson_completed" (entrada mais antiga de completed_steps_log),
    "first_exam_passed" e "level_reached" (exames aprovados com
    certified_level == level, com "level"). O texto é traduzido no frontend
    a partir de "type" (Profile.tsx).

    Returns:
        [{"type", "date", "level"?}]
    """
    from ...models import ExamSession

    milestones: list[dict] = []

    progress = UserProgress.objects.filter(user=user, variant=variant).order_by("created_at").first()
    if progress:
        log = progress.completed_units_log or []
        if log and isinstance(log[0], dict) and log[0].get("completed_at"):
            milestones.append({
                "type": "first_unit_completed",
                "date": log[0]["completed_at"],
            })

        # Steps concluídos sem entrada em completed_steps_log não têm data
        # e não contam para este marco.
        steps_log = progress.completed_steps_log or []
        valid_step_entries = [
            e for e in steps_log if isinstance(e, dict) and e.get("completed_at")
        ]
        if valid_step_entries:
            first_step_entry = min(valid_step_entries, key=lambda e: e["completed_at"])
            milestones.append({
                "type": "first_lesson_completed",
                "date": first_step_entry["completed_at"],
            })

    # As mesmas duas regras do time_to_level_up_get: um nível atingido é um
    # marco só da primeira vez, e uma sessão de demonstração não atinge nível
    # nenhum porque não mexe no percurso.
    exam_sessions = (
        ExamSession.objects
        .filter(user=user, variant=variant, status="completed", passed=True)
        .exclude(demo=True)
        .exclude(completed_at__isnull=True)
        .order_by("completed_at")
    )
    first_exam_recorded = False
    reached: set[str] = set()
    for session in exam_sessions:
        if not first_exam_recorded:
            milestones.append({
                "type": "first_exam_passed",
                "date": session.completed_at.isoformat(),
            })
            first_exam_recorded = True
        if session.certified_level == session.level and session.certified_level not in reached:
            reached.add(session.certified_level)
            milestones.append({
                "type": "level_reached",
                "level": session.certified_level,
                "date": session.completed_at.isoformat(),
            })

    milestones.sort(key=lambda m: m["date"])
    return milestones


def effective_streak(*, progress: UserProgress, profile=None) -> int:
    """
    A sequência de dias como o perfil a mostra: a guardada, se o último dia
    activo foi hoje ou ontem (no dia local do aluno); senão 0. O valor
    guardado só se reescreve quando o aluno volta a estudar
    (services/user/user_progress.py:record_daily_activity).
    """
    from ...services.user.study_time import local_today

    last = progress.last_activity_date
    if last is None:
        return 0
    today = local_today(profile)
    return progress.current_streak if (today - last).days <= 1 else 0
