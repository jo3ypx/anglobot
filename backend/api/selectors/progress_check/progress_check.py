"""
api/selectors/progress_check/progress_check.py

Leitura pura para o Progress Check: a mesma forma de
selectors/exam/exam.py, mas sobre ProgressCheckSession/ProgressCheckExam em
vez de ExamSession/Exam.

DECISÃO DE ARQUITECTURA: ver nota completa em
models/progress_check/progress_check_exam.py. Não há aqui nenhum import de
selectors/exam/exam.py — zero acoplamento entre os dois caminhos, tal como
nos modelos.

O `progress_check_history_get` é a excepção, e vive em
selectors/exam/exam.py: lê só `score`, `passed` e `completed_at`, e é de lá
que views/exam/assessment.py o importa.
"""
from __future__ import annotations

from datetime import timedelta

from django.utils import timezone

from ...models import ProgressCheckSession, CurriculumUnit
from ...models.progress_check.progress_check_exam import ProgressCheckExercise
from ...core.exceptions import ApplicationError


# Mapeia module -> nome do campo FK em ProgressCheckSession que liga
# esse módulo ao ProgressCheckExam gerado para a sessão. Espelha
# MODULE_EXAM_FIELD (selectors/exam/exam.py) — ver nota lá sobre o A1/Unit1
# tratar "Reading & Use of English" como módulo único (sem separação
# reading/use_of_english como no ExamSession).
MODULE_PROGRESS_CHECK_EXAM_FIELD: dict[str, str] = {
    "listening": "listening_exam",
    "reading_use_of_english": "reading_use_of_english_exam",
    "writing": "writing_exam",
    "speaking": "speaking_exam",
}

# Dias de espera entre duas tentativas do mesmo Progress Check (mesma unidade e
# variante). São 2, contra os 7 do exame de nível: o Progress Check não
# certifica nenhum nível.
PROGRESS_CHECK_COOLDOWN_DAYS = 2


def progress_check_session_get(
    *, user, session_id, status: str | None = None,
) -> ProgressCheckSession | None:
    """Lookup comum de ProgressCheckSession por id+user, com filtro
    opcional de status. Espelha exam_session_get (selectors/exam/exam.py)."""
    qs = ProgressCheckSession.objects.filter(id=session_id, user=user)
    if status:
        qs = qs.filter(status=status)
    return qs.first()


def progress_check_recent_session_get(
    *, user, unit, variant: str,
) -> ProgressCheckSession | None:
    """
    Sessão mais recente do utilizador para esta unit+variant, dentro da
    janela de cooldown (PROGRESS_CHECK_COOLDOWN_DAYS). Espelha
    exam_recent_session_get (selectors/exam/exam.py) campo a campo:

    - SEM filtrar por status, de propósito — uma sessão presa em
      "in_progress" tem de contar para o cooldown, tal como qualquer
      outra sessão recente, independentemente do estado em que ficou
      (aba fechada, falha de rede a meio, crash do browser).
    - Excepção única e deliberada: sessões "technical_failure" NÃO
      contam — é a única forma de dar uma nova tentativa sem esperar
      pelo cooldown completo por uma falha que não foi culpa do aluno,
      preservando ao mesmo tempo o registo da sessão falhada.
    """
    cooldown_start = timezone.now() - timedelta(days=PROGRESS_CHECK_COOLDOWN_DAYS)
    return (
        ProgressCheckSession.objects
        .filter(user=user, unit=unit, variant=variant, started_at__gte=cooldown_start)
        .exclude(status="technical_failure")
        .order_by("-started_at")
        .first()
    )


def progress_check_availability_check(*, user, unit, variant: str) -> dict:
    """Verifica se o utilizador pode fazer este Progress Check agora
    (cooldown de PROGRESS_CHECK_COOLDOWN_DAYS dias). Espelha
    exam_availability_check (selectors/exam/exam.py).

    A feature flag "progress_check_cooldown_bypassed" dispensa o período de
    espera, e é lida aqui pela mesma razão por que
    services/progress_check/progress_check.py:_progress_check_session_create a
    lê: esta função é o que diz ao roadmap se o cartão está disponível. Com a
    flag lida só no arranque, o cartão aparecia bloqueado e o aluno nunca
    chegava a pedir a tentativa que o servidor teria aceitado.
    """
    from ...selectors.system.feature_flags import get_feature_flags
    if get_feature_flags().get("progress_check_cooldown_bypassed", False):
        return {"available": True}

    recent = progress_check_recent_session_get(user=user, unit=unit, variant=variant)
    if recent:
        next_available = recent.started_at + timedelta(days=PROGRESS_CHECK_COOLDOWN_DAYS)
        return {
            "available": False,
            "next_available": next_available.isoformat(),
            "last_attempt": recent.started_at.isoformat(),
            "last_status": recent.status,
        }
    return {"available": True}


def progress_check_exclude_numbers_build(
    *, user, unit, variant: str, module: str,
) -> tuple[dict[int, list[int]], dict[int, int]]:
    """
    Espelha exam_exclude_numbers_build (selectors/exam/exam.py) campo a
    campo, só trocando `level` por `unit` no filtro de sessões
    passadas. Ver lá a explicação completa de `exclude` vs
    `avoid_immediate_repeat`.
    """
    field = MODULE_PROGRESS_CHECK_EXAM_FIELD.get(module)
    if not field:
        return {}, {}

    exclude: dict[int, list[int]] = {}
    avoid_immediate_repeat: dict[int, int] = {}
    past_sessions = (
        ProgressCheckSession.objects
        .filter(user=user, unit=unit, variant=variant)
        .exclude(**{f"{field}__isnull": True})
        .select_related(field)
        .order_by("-started_at")
    )
    for sess in past_sessions:
        exam = getattr(sess, field, None)
        if not exam:
            continue
        for ex in exam.exercises.all():
            exclude.setdefault(ex.part, []).append(ex.number)
            avoid_immediate_repeat.setdefault(ex.part, ex.number)
    return exclude, avoid_immediate_repeat


# ─── PONTUAÇÃO E PONDERAÇÃO ─────────────────────────────────────────────────

# Peso de cada módulo na nota final do Progress Check, aplicado por
# services/progress_check/progress_check.py:progress_check_complete.
#
# A base é a fórmula do exame de nível para A1 e A2 (ExamSession.percentage():
# Reading e Writing juntos 50%, Listening 25%, Speaking 25%). Como aqui Reading
# e Writing são módulos separados, os 50% combinados dividem-se entre os dois
# pela contagem real de itens da unidade; Listening e Speaking ficam sempre em
# 25% cada, porque vêm da ponderação dos papéis e não do número de itens.
#
# Estes valores são a proporção do A1: 22 itens de Reading & Use of English —
# as 4 legendas do paragraph_matching mais 6 em cada um dos outros três
# exercícios — contra 7 de Writing, que são as 6 frases do sentence_mechanics
# mais o texto livre. Um nível cuja unidade tenha uma proporção de itens
# diferente precisa de entrada própria em
# PROGRESS_CHECK_MODULE_WEIGHTS_OVERRIDES — não deve herdar estes números sem
# se verificar a contagem.
PROGRESS_CHECK_MODULE_WEIGHTS: dict[str, float] = {
    "reading_use_of_english": 0.35,
    "listening": 0.25,
    "speaking": 0.25,
    "writing": 0.15,
}

# Pesos próprios dos níveis cuja proporção de itens difere da do A1. Em todos
# eles Listening e Speaking ficam em 25% cada; os 50% restantes dividem-se
# entre Reading & Use of English e Writing.
#
# Regra usada em cada nível:
#
# | Nível | Divisão dos 50% | Critério |
# |---|---|---|
# | A2 | 40 / 10 | Contagem de itens: 32 de R&UoE contra 7 de Writing. |
# | B1 | 42 / 8  | Contagem de itens: 32 de R&UoE contra 6 de Writing. |
# | B2 | 33 / 17 | Rácio 2:1 do exame de nível (ver abaixo). |
# | C1 | 40 / 10 | Contagem de itens: 32 de R&UoE contra 7 de Writing. |
# | C2 | 33 / 17 | Rácio 2:1 do exame de nível (ver abaixo). |
#
# No B2 e no C2 a contagem de itens não serve: o Writing desses níveis são uma
# ou duas redacções completas, não itens curtos comparáveis aos do R&UoE, e a
# contagem daria ao Writing um peso quase nulo. Nesses dois níveis a divisão
# segue o rácio do próprio exame de nível, onde Reading e Use of English somam
# 40% contra 20% do Writing — dois para um.
PROGRESS_CHECK_MODULE_WEIGHTS_OVERRIDES: dict[str, dict[str, float]] = {
    "B1": {
        "reading_use_of_english": 0.42,
        "listening": 0.25,
        "speaking": 0.25,
        "writing": 0.08,
    },
    "C1": {
        "reading_use_of_english": 0.40,
        "listening": 0.25,
        "speaking": 0.25,
        "writing": 0.10,
    },
    "C2": {
        "reading_use_of_english": 0.33,
        "listening": 0.25,
        "speaking": 0.25,
        "writing": 0.17,
    },
    "B2": {
        "reading_use_of_english": 0.33,
        "listening": 0.25,
        "speaking": 0.25,
        "writing": 0.17,
    },
    "A2": {
        "reading_use_of_english": 0.40,
        "listening": 0.25,
        "speaking": 0.25,
        "writing": 0.10,
    },
}


def progress_check_module_weights(level: str) -> dict[str, float]:
    """
    Os pesos por módulo deste nível.

    Devolve a entrada de PROGRESS_CHECK_MODULE_WEIGHTS_OVERRIDES quando existe
    (A2, B1, B2, C1 e C2) e PROGRESS_CHECK_MODULE_WEIGHTS em todos os outros
    casos, incluindo o A1 e um nível desconhecido.
    """
    return PROGRESS_CHECK_MODULE_WEIGHTS_OVERRIDES.get(level, PROGRESS_CHECK_MODULE_WEIGHTS)

# Nota mínima de aprovação no Progress Check, em percentagem.
#
# É igual em todos os níveis, ao contrário dos pesos por módulo e ao contrário
# do limiar do exame de nível, que é derivado da janela de cada nível: o
# conteúdo do Progress Check já sobe de dificuldade com o nível.
PROGRESS_CHECK_PASS_THRESHOLD = 55.0

# Duração por módulo, em minutos — a mesma lógica de calibração de
# MODULE_DURATIONS (frontend/src/lib/examDurations.ts): proporcional ao
# volume real de conteúdo de cada módulo, e não copiada do exame. O
# Progress Check A1/Unit1 tem bastante menos itens do que o exame final
# (PROGRESS_CHECK_MODULE_WEIGHTS acima dá os números exactos), por isso a
# duração total, de 44 minutos, fica a pouco mais de metade da do exame A1
# completo, que é de 90 (MODULE_DURATIONS em selectors/exam/exam.py: 30 + 30 +
# 20 + 10).
#
# IMPORTANTE: esta tabela TEM de ficar idêntica a
# PROGRESS_CHECK_MODULE_DURATIONS em frontend/src/lib/
# progressCheckDurations.ts (mesmo princípio já documentado em
# examDurations.ts) — qualquer alteração aqui exige a alteração
# espelhada no frontend.
PROGRESS_CHECK_MODULE_DURATIONS: dict[str, int] = {
    "listening": 6,
    "reading_use_of_english": 20,
    "writing": 10,
    "speaking": 8,
}

# Duração própria dos níveis cujo volume de conteúdo difere do A1. Cada valor é
# calibrado a partir do conteúdo real da unidade: a duração dos áudios, medida
# com ffprobe, multiplicada pelas reproduções permitidas, mais o tempo de
# resposta por item e o tempo de escrita das tarefas.
#
# Não são proporcionais aos pesos de pontuação: os pesos vêm da ponderação dos
# papéis e da contagem de itens, a duração vem do volume de conteúdo.
#
# Um nível sem entrada aqui usa a tabela por omissão acima.
PROGRESS_CHECK_MODULE_DURATIONS_OVERRIDES: dict[str, dict[str, int]] = {
    "B1": {
        "listening": 8,
        "reading_use_of_english": 26,
        "writing": 10,
        "speaking": 8,
    },
    "C1": {
        "listening": 16,
        "reading_use_of_english": 26,
        "writing": 15,
        "speaking": 12,
    },
    "C2": {
        "listening": 12,
        "reading_use_of_english": 18,
        "writing": 30,
        "speaking": 9,
    },
    "B2": {
        "listening": 16,
        "reading_use_of_english": 26,
        "writing": 14,
        "speaking": 8,
    },
    "A2": {
        "listening": 6,
        "reading_use_of_english": 18,
        "writing": 10,
        "speaking": 8,
    },
}


def progress_check_module_durations(level: str) -> dict[str, int]:
    """
    As durações por módulo deste nível, em minutos.

    Devolve a entrada de PROGRESS_CHECK_MODULE_DURATIONS_OVERRIDES quando
    existe (A2, B1, B2, C1 e C2) e PROGRESS_CHECK_MODULE_DURATIONS em todos os
    outros casos, incluindo o A1 e um nível desconhecido. Mesmo padrão de
    progress_check_module_weights, acima.
    """
    return PROGRESS_CHECK_MODULE_DURATIONS_OVERRIDES.get(level, PROGRESS_CHECK_MODULE_DURATIONS)


def progress_check_module_info_get(*, unit_code: str, variant: str, module: str) -> dict:
    """
    Duração e número de exercícios de um módulo, para a mensagem de regras que é
    mostrada antes de o Progress Check começar. Equivalente a
    exam_module_info_get (selectors/exam/exam.py).

    Não cria ProgressCheckSession nem consulta o período de espera: só lê a
    duração
    (progress_check_module_durations, por nível) e conta quantos
    "part" (Exercise N) distintos existem em ProgressCheckExercise
    para esta unit/variant/module, sem gerar nenhum ProgressCheckExam.

    Nº de exercícios aqui é uma contagem estável (todos os
    ProgressCheckExercise activos do módulo, agrupados por "part") — é
    o mesmo valor que len(set(ex.part for ex in exercises)) daria
    depois de gerado o ProgressCheckExam real via progress_check_start,
    porque ProgressCheckExamManager.generate() escolhe sempre
    exactamente 1 exercício por "part" existente (mesmo princípio do
    ExamManager.generate, ver docstring de exam_module_info_get). Não
    depende de nenhuma selecção aleatória.
    """
    variant = variant.upper()
    unit = CurriculumUnit.objects.filter(code=unit_code, active=True).first()
    if not unit:
        raise ApplicationError("Curriculum unit not found", extra={"status": 404})

    level = unit.level.code
    duration_minutes = progress_check_module_durations(level).get(module, 15)
    num_exercises = (
        ProgressCheckExercise.objects.filter(
            unit=unit, variant=variant, module=module, active=True,
        )
        .values_list("part", flat=True)
        .distinct()
        .count()
    )
    return {
        "unit_code": unit.code,
        "level": level,
        "variant": variant,
        "module": module,
        "duration_minutes": duration_minutes,
        "num_exercises": num_exercises,
    }

