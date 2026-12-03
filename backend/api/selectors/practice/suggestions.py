"""
api/selectors/practice/suggestions.py

Leitura: as sugestões da página "Suggested for you" do Practice.

Só contam os exercícios do banco levados até ao fim (PracticeCompletion): um
exercício corrigido e abandonado não conta como feito em nenhuma das regras
abaixo, nem pela pontuação nem para deixar de ser oferecido.

Ordem:
1. rever (low_score) — exercícios do banco cuja tentativa mais recente ficou
   abaixo do máximo, da pior razão (score/max_score) para a melhor e, em
   empate, os mais antigos primeiro. Sugere-se outro exercício do
   mesmo skill e tema (content.topic) ainda não feito; sem esse, o mesmo
   exercício só REVIEW_SAME_AFTER depois da última tentativa (logo a seguir o
   aluno lembra-se das respostas);
2. custou-te na lição (lesson_miss) — por step concluído com alguma resposta
   errada à 1.ª (LearningAttempt "lesson:<step>:<bloco>", somados por step):
   um exercício do banco do mesmo skill e unidade ainda não feito, preferindo
   o que trate uma das áreas que o relatório do step pôs em "to_work_on".
   Esgotada a unidade, serve um exercício dessa área noutra unidade
   desbloqueada. Deixa de aparecer quando o aluno faz um exercício do banco
   desse skill e unidade depois da lição;
3. material guardado (saved_material) — por unidade e skill com secções
   guardadas (SavedSection): um exercício do banco desse skill e unidade ainda
   não feito, até o aluno fazer um depois de guardar;
4. novo — um exercício nunca feito, pelos skills mais fracos no banco (média
   da 1.ª tentativa abaixo de WEAK_SKILL_RATIO), depois os skills sem
   exercícios do banco, depois os restantes pelos menos praticados. Só contam
   as tentativas de exercícios corrigíveis: nem as das lições, nem as de um
   spoken_roleplay ou de um guided_writing, cujo score mede fases feitas e
   critérios cumpridos e não acertos em itens;
5. se não houver nada, a lista vem vazia e o frontend abre uma conversa livre
   sobre o tema do próximo exercício do banco (selectors/practice/topics.py).

Até `limit` sugestões (SUGGESTION_LIMIT, que é o número de skills elegíveis).
O corte é em duas passagens: a primeira aceita no máximo uma sugestão por
skill, para nenhuma ficar de fora por ordem de prioridade; a segunda, se
sobrarem lugares, enche-os pela mesma ordem já permitindo repetir skill. O writing fica de fora enquanto não tiver
correcção (services/practice/bank_grading.py).
"""
from __future__ import annotations

import re
from collections.abc import Iterable
from datetime import datetime, timedelta

from django.utils import timezone

from ...models import (
    LearningAttempt,
    PracticeCompletion,
    PracticeExercise,
    SavedSection,
    UserProgress,
)
from ...services.practice.bank_grading import GRADABLE_TYPES
from ...services.user.learning_attempts import LESSON_ITEM_PREFIX
from .practice_bank import BANK_ITEM_PREFIX, unlocked_unit_codes

# Quanto tempo tem de passar antes de o mesmo exercício voltar a ser sugerido.
REVIEW_SAME_AFTER = timedelta(days=3)
# Abaixo desta taxa de acerto, o skill conta como fraco e sobe na prioridade.
WEAK_SKILL_RATIO = 0.7
# Os skills que entram nas sugestões, por ordem de apresentação.
SUGGESTION_SKILLS = ("vocabulary", "grammar", "reading", "listening", "speaking")
# Uma sugestão por skill: há tantos lugares quantos os skills de
# SUGGESTION_SKILLS, para nenhum ficar de fora por ordem de prioridade.
SUGGESTION_LIMIT = len(SUGGESTION_SKILLS)


def _area_key(name: str | None) -> str:
    """
    Forma de comparação de um nome de área: minúsculas, sem os asteriscos do
    markdown e com um só espaço entre palavras. O `topic` de um exercício do
    banco e o título de um cartão do guião saem da mesma lista de títulos de
    secção, mas um deles traz o termo em itálico (\"*be*: questions\").
    """
    return re.sub(r"\s+", " ", (name or "").replace("*", "").strip().lower())


def _area_theme(key: str) -> str:
    """
    O tema de uma área, que é a parte antes do travessão.

    Uma ficha parte um tema em secções e põe a divisão depois de um travessão
    — «be: I / you / we — negative», «… — positive and questions» —, e o banco
    do Practice nomeia o tema inteiro, sem a divisão. Comparar os nomes como
    estão deixava essas secções sem par: dos 58 títulos de secção das fichas,
    33 batiam com um `topic` e nenhuma das seis secções com travessão batia,
    apesar de o tema delas existir no banco.
    """
    return re.split(r"\s+[—–]\s+", key)[0].strip()


def _area_keys(names) -> set[str]:
    """
    As formas de comparação de uma lista de nomes de área: cada nome e o tema
    dele. Um `topic` do banco casa com a secção inteira ou com o tema dela.

    O que esta função **não** faz é comparar por semelhança: a comparação
    continua exacta, e o que mudou é sobre o que ela é feita. Um título de
    secção que diga o mesmo noutras palavras — «meeting new people» na ficha,
    «meeting and greeting new people» no banco — continua sem par, e dar-lho
    é decidir um critério de semelhança, que é decisão de conteúdo e não de
    código.
    """
    chaves: set[str] = set()
    for nome in names or []:
        chave = _area_key(nome)
        if not chave:
            continue
        chaves.add(chave)
        chaves.add(_area_theme(chave))
    return chaves


def build_suggestions(
    *,
    candidates: list[dict],
    attempts: list[dict],
    now: datetime,
    limit: int = SUGGESTION_LIMIT,
    lesson_attempts: list[dict] | None = None,
    saved: list[dict] | None = None,
    weak_areas: dict[tuple[str, str], list[str]] | None = None,
) -> list[dict]:
    """
    Regras das sugestões sobre dados simples (sem BD).

    Args:
        candidates: exercícios desbloqueados e corrigíveis, pela ordem do banco:
                    [{"id", "skill", "unit_code", "unit_title", "topic"}].
        attempts:   1.ªs tentativas do banco: [{"exercise_id", "skill", "score",
                    "max_score", "created_at"}].
        lesson_attempts: tentativas das lições: [{"step", "skill", "unit_code",
                    "score", "max_score", "created_at"}].
        saved:      secções guardadas: [{"skill", "unit_code", "created_at"}].
        weak_areas: áreas a trabalhar de cada step concluído, por (unidade,
                    step): os títulos dos cartões que o relatório do fim do
                    step pôs em "to_work_on".

    Returns:
        [{"kind": "review" | "new", "skill", "exercise_id", "unit_code",
          "unit_title", "topic", "reason": {"code", ...dados}}], até `limit`.
    """
    by_id = {candidate["id"]: candidate for candidate in candidates}

    latest: dict[int, dict] = {}
    for attempt in attempts:
        current = latest.get(attempt["exercise_id"])
        if current is None or attempt["created_at"] > current["created_at"]:
            latest[attempt["exercise_id"]] = attempt
    attempted = set(latest)

    chosen_ids: set[int] = set()
    review: list[dict] = []
    wrong = [
        a for a in latest.values()
        if a["exercise_id"] in by_id and a.get("max_score") and a.get("score") is not None and a["score"] < a["max_score"]
    ]
    wrong.sort(key=lambda a: (a["score"] / a["max_score"], a["created_at"]))
    for attempt in wrong:
        original = by_id[attempt["exercise_id"]]
        alternative = next(
            (c for c in candidates
             if c["skill"] == original["skill"] and c["topic"] == original["topic"]
             and c["id"] not in attempted and c["id"] not in chosen_ids),
            None,
        )
        target = alternative
        if target is None and now - attempt["created_at"] >= REVIEW_SAME_AFTER and original["id"] not in chosen_ids:
            target = original
        if target is None:
            continue
        chosen_ids.add(target["id"])
        review.append(_suggestion("review", target, {
            "code": "low_score", "score": attempt["score"], "max_score": attempt["max_score"],
            "topic": original["topic"],
        }))

    # Última tentativa do banco por (skill, unidade): o que responde a uma
    # sugestão da lição ou do material guardado.
    last_bank: dict[tuple[str, str], datetime] = {}
    for attempt in latest.values():
        original = by_id.get(attempt["exercise_id"])
        if original is None:
            continue
        key = (original["skill"], original["unit_code"])
        if key not in last_bank or attempt["created_at"] > last_bank[key]:
            last_bank[key] = attempt["created_at"]

    def fresh_in(skill: str, unit_code: str, areas: Iterable[str] = ()) -> dict | None:
        """
        Exercício deste skill e desta unidade que o aluno ainda não fez e que
        ainda não foi escolhido para outra sugestão; None se não houver.

        Com `areas`, prefere o que trate uma delas e só depois o primeiro da
        unidade: os nomes vêm dos títulos dos cartões do guião e o `topic` de um
        exercício do banco sai da mesma lista de títulos (_area_keys, que casa
        a secção inteira ou o tema dela).
        """
        pool = [
            c for c in candidates
            if c["skill"] == skill and c["unit_code"] == unit_code
            and c["id"] not in attempted and c["id"] not in chosen_ids
        ]
        wanted = _area_keys(areas)
        if wanted:
            on_area = next((c for c in pool if _area_key(c.get("topic")) in wanted), None)
            if on_area is not None:
                return on_area
        return pool[0] if pool else None

    def fresh_on_area(skill: str, areas: Iterable[str]) -> dict | None:
        """
        Exercício deste skill sobre uma das `areas`, em qualquer unidade
        desbloqueada; None se não houver. Serve o step cuja unidade já não tem
        exercícios por fazer e cuja área fica por trabalhar.
        """
        wanted = _area_keys(areas)
        if not wanted:
            return None
        return next(
            (c for c in candidates
             if c["skill"] == skill and _area_key(c.get("topic")) in wanted
             and c["id"] not in attempted and c["id"] not in chosen_ids),
            None,
        )

    lesson: list[dict] = []
    by_step: dict[tuple[str, str], dict] = {}
    for row in lesson_attempts or []:
        if not row.get("max_score"):
            continue
        entry = by_step.setdefault((row["unit_code"], row["step"]), {
            "skill": row["skill"], "unit_code": row["unit_code"], "step": row["step"],
            "score": 0, "max_score": 0, "created_at": row["created_at"],
        })
        entry["score"] += row.get("score") or 0
        entry["max_score"] += row["max_score"]
        entry["created_at"] = max(entry["created_at"], row["created_at"])
    for entry in sorted(by_step.values(), key=lambda e: (e["score"] / e["max_score"], e["created_at"])):
        if entry["score"] >= entry["max_score"]:
            continue
        answered = last_bank.get((entry["skill"], entry["unit_code"]))
        if answered is not None and answered > entry["created_at"]:
            continue
        areas = (weak_areas or {}).get((entry["unit_code"], entry["step"])) or []
        target = fresh_in(entry["skill"], entry["unit_code"], areas)
        if target is None:
            target = fresh_on_area(entry["skill"], areas)
        if target is None:
            continue
        chosen_ids.add(target["id"])
        lesson.append(_suggestion("review", target, {
            "code": "lesson_miss", "score": entry["score"], "max_score": entry["max_score"],
            "step": entry["step"],
        }))

    saved_rows: list[dict] = []
    by_unit_skill: dict[tuple[str, str], datetime] = {}
    for row in saved or []:
        key = (row["skill"], row["unit_code"])
        if key not in by_unit_skill or row["created_at"] > by_unit_skill[key]:
            by_unit_skill[key] = row["created_at"]
    for (skill, unit_code), saved_at in sorted(by_unit_skill.items(), key=lambda item: item[1], reverse=True):
        answered = last_bank.get((skill, unit_code))
        if answered is not None and answered > saved_at:
            continue
        target = fresh_in(skill, unit_code)
        if target is None:
            continue
        chosen_ids.add(target["id"])
        saved_rows.append(_suggestion("review", target, {"code": "saved_material"}))

    # Só as tentativas de exercícios candidatos: um spoken_roleplay grava em
    # score/max_score as fases feitas e um guided_writing os critérios
    # cumpridos, que não são a taxa de acerto em itens com que o
    # WEAK_SKILL_RATIO compara, e nem um nem outro é oferecível (GRADABLE_TYPES).
    skill_scores: dict[str, list[int]] = {}
    for attempt in latest.values():
        if attempt["exercise_id"] in by_id and attempt.get("max_score"):
            totals = skill_scores.setdefault(attempt["skill"], [0, 0, 0])
            totals[0] += attempt["score"] or 0
            totals[1] += attempt["max_score"]
            totals[2] += 1

    def fresh(candidate: dict) -> bool:
        """True se o exercício ainda não foi feito nem já escolhido para outra sugestão."""
        return candidate["id"] not in attempted and candidate["id"] not in chosen_ids

    skills_with_new = [s for s in dict.fromkeys(c["skill"] for c in candidates) if any(
        c["skill"] == s and fresh(c) for c in candidates)]

    def skill_order(skill: str) -> tuple:
        """
        Chave de ordenação dos skills: primeiro aqueles em que o aluno anda
        abaixo de WEAK_SKILL_RATIO, do pior para o melhor; depois os que ainda
        não têm tentativas; e por fim os restantes, do menos praticado para o
        mais praticado.
        """
        totals = skill_scores.get(skill)
        if totals and totals[0] / totals[1] < WEAK_SKILL_RATIO:
            return (0, totals[0] / totals[1])
        if not totals:
            return (1, 0)
        return (2, totals[2])

    new: list[dict] = []
    for skill in sorted(skills_with_new, key=skill_order):
        candidate = next(c for c in candidates if c["skill"] == skill and fresh(c))
        totals = skill_scores.get(skill)
        if totals and totals[0] / totals[1] < WEAK_SKILL_RATIO:
            reason = {"code": "weak_skill", "score": totals[0], "max_score": totals[1]}
        elif not totals:
            reason = {"code": "not_started_skill"}
        else:
            reason = {"code": "less_practised"}
        new.append(_suggestion("new", candidate, reason))

    ordered = review + lesson + saved_rows + new
    result: list[dict] = []
    used_skills: set[str] = set()
    for suggestion in ordered:
        if len(result) < limit and suggestion["skill"] not in used_skills:
            result.append(suggestion)
            used_skills.add(suggestion["skill"])
    for suggestion in ordered:
        if len(result) >= limit:
            break
        if suggestion not in result and suggestion["exercise_id"] not in {r["exercise_id"] for r in result}:
            result.append(suggestion)
    return result


def _suggestion(kind: str, candidate: dict, reason: dict) -> dict:
    """
    Uma sugestão no formato devolvido pela API: o tipo, o exercício e o motivo
    que o cartão mostra ao aluno.
    """
    return {
        "kind": kind,
        "skill": candidate["skill"],
        "exercise_id": candidate["id"],
        "unit_code": candidate["unit_code"],
        "unit_title": candidate.get("unit_title", ""),
        "topic": candidate["topic"],
        "reason": reason,
    }


def practice_suggestions(*, user, variant: str = "UK", level: str | None = None,
                         limit: int = SUGGESTION_LIMIT) -> list[dict]:
    """Sugestões do aluno, lidas da BD e ordenadas por build_suggestions."""
    candidates: list[dict] = []
    for skill in SUGGESTION_SKILLS:
        unit_codes = unlocked_unit_codes(user=user, variant=variant, level=level, skill=skill)
        if not unit_codes:
            continue
        rows = PracticeExercise.objects.filter(
            unit__code__in=unit_codes, variant=variant, skill=skill, active=True,
            exercise_type__in=GRADABLE_TYPES,
        ).select_related("unit")
        candidates.extend(
            {"id": row.id, "skill": row.skill, "unit_code": row.unit.code, "unit_title": row.unit.title,
             "topic": (row.content or {}).get("topic", "")}
            for row in rows
        )

    # Só as tentativas de exercícios levados até ao fim. Quem respondeu, viu a
    # correcção e saiu antes de o bot fechar o exercício não o fez: a pontuação
    # dele não manda ninguém rever nada, e o exercício continua a contar como
    # nunca feito (PracticeCompletion).
    completed_ids = set(
        PracticeCompletion.objects.filter(user=user, exercise__variant=variant)
        .values_list("exercise_id", flat=True)
    )
    attempts = []
    for row in LearningAttempt.objects.filter(
        user=user, variant=variant, item_key__startswith=BANK_ITEM_PREFIX,
    ).values("item_key", "item_type", "score", "max_score", "created_at"):
        id_text = row["item_key"][len(BANK_ITEM_PREFIX):]
        if id_text.isdigit() and int(id_text) in completed_ids:
            attempts.append({
                "exercise_id": int(id_text), "skill": row["item_type"], "score": row["score"],
                "max_score": row["max_score"], "created_at": row["created_at"],
            })

    lesson_attempts = [
        {"step": row["item_key"][len(LESSON_ITEM_PREFIX):].split(":", 1)[0], "skill": row["item_type"],
         "unit_code": row["unit_code"], "score": row["score"], "max_score": row["max_score"],
         "created_at": row["created_at"]}
        for row in LearningAttempt.objects.filter(
            user=user, variant=variant, item_key__startswith=LESSON_ITEM_PREFIX,
        ).values("item_key", "item_type", "unit_code", "score", "max_score", "created_at")
    ]
    saved = [
        {"skill": row["skill"], "unit_code": row["unit__code"], "created_at": row["created_at"]}
        for row in SavedSection.objects.filter(user=user, variant=variant).values("skill", "unit__code", "created_at")
    ]

    # Áreas a trabalhar de cada step concluído, do relatório que o servidor
    # gravou ao concluí-lo (completed_steps_log[].report, engine.summary_report):
    # são títulos de cartões do guião, a mesma lista de onde sai o `topic` de um
    # exercício do banco.
    weak_areas: dict[tuple[str, str], list[str]] = {}
    progress = UserProgress.objects.filter(user=user, variant=variant).only("completed_steps_log").first()
    for entry in (progress.completed_steps_log if progress else None) or []:
        if not isinstance(entry, dict) or ":" not in str(entry.get("step_key") or ""):
            continue
        report = entry.get("report")
        feedback = report.get("feedback") if isinstance(report, dict) else None
        names = feedback.get("to_work_on") if isinstance(feedback, dict) else None
        if not names:
            continue
        unit_code, step = str(entry["step_key"]).split(":", 1)
        weak_areas[(unit_code, step)] = [str(name) for name in names]

    return build_suggestions(
        candidates=candidates, attempts=attempts, now=timezone.now(), limit=limit,
        lesson_attempts=lesson_attempts, saved=saved, weak_areas=weak_areas,
    )
