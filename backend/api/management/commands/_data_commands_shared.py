"""
api/management/commands/_data_commands_shared.py

Lógica partilhada pelos comandos flush_*/list_*/simulate_* de
desenvolvimento: normalização de filtros (nível, variante, unidade), prompt de
confirmação, recusa de correr em produção, apagamento de sessões de avaliação
com tudo o que fica pendurado nelas (Exam/ProgressCheckExam gerados +
gravações encriptadas em storage), conclusão de um step de lição como o aluno o
deixa, e impressão de tabelas simples.

Prefixado com "_" para o Django não o registar como subcomando de
manage.py — mesmo padrão de _test_user_shared.py.
"""
from __future__ import annotations

import re
from collections.abc import Iterable

from django.conf import settings
from django.core.management.base import CommandError
from django.db import transaction

# Níveis CEFR válidos, por ordem.
LEVELS = ["A1", "A2", "B1", "B2", "C1", "C2"]

# Variantes válidas, como gravadas na BD.
VARIANTS = ["UK", "US"]

# Raízes de storage das gravações de Speaking. Espelham
# services/exam/exam.py:exam_transcribe_speaking_answer ("exam_recordings")
# e services/progress_check/progress_check.py:PROGRESS_CHECK_RECORDINGS_ROOT.
# Duplicadas aqui de propósito: importar esses serviços num comando de
# gestão arrasta a stack de IA (Whisper, etc.) só para ler uma string.
EXAM_RECORDINGS_ROOT = "exam_recordings"
PROGRESS_CHECK_RECORDINGS_ROOT = "progress_check_recordings"

# FKs de ExamSession e ProgressCheckSession para o exame gerado de cada módulo.
EXAM_FK_FIELDS = (
    "listening_exam", "reading_use_of_english_exam", "writing_exam", "speaking_exam",
)


# ─── FILTROS ──────────────────────────────────────────────────────────────────

def normalize_level(value: str | None) -> str | None:
    """Nível em maiúsculas, ou None se `value` for vazio. CommandError se não for um de LEVELS."""
    if not value:
        return None
    level = value.strip().upper()
    if level not in LEVELS:
        raise CommandError(f"Nível inválido: '{value}'. Válidos: {', '.join(LEVELS)}")
    return level


def normalize_variant(value: str | None) -> str | None:
    """Variante em maiúsculas ("UK"/"US"), ou None se `value` for vazio. CommandError se inválida."""
    if not value:
        return None
    variant = value.strip().upper()
    if variant not in VARIANTS:
        raise CommandError(f"Variante inválida: '{value}'. Válidas: uk, us")
    return variant


def unit_lookup(value: str | None, *, prefix: str = "unit__") -> dict:
    """
    Converte o valor de --unit num filtro ORM. Aceita as duas formas já
    usadas no projecto:
      - "unit_3" ou "3"  -> ordem da unidade (pasta das fixtures,
        CurriculumUnit.order). Combina com --level para ficar inequívoco;
        sem --level, apanha a unidade 3 de TODOS os níveis.
      - "A1_U3"          -> CurriculumUnit.code exacto.
    `prefix` é o caminho até à CurriculumUnit ("unit__" para modelos com
    FK `unit`, "" para filtrar a própria CurriculumUnit).
    """
    if not value:
        return {}
    raw = value.strip()
    m_order = re.fullmatch(r"(?:unit_)?(\d+)", raw, flags=re.IGNORECASE)
    if m_order:
        return {f"{prefix}order": int(m_order.group(1))}
    m_code = re.fullmatch(r"([ABC][12])_U(\d+)", raw, flags=re.IGNORECASE)
    if m_code:
        return {f"{prefix}code": f"{m_code.group(1).upper()}_U{m_code.group(2)}"}
    raise CommandError(
        f"Unidade inválida: '{value}'. Usa 'unit_3', '3' ou um código como 'A1_U3'."
    )


def add_confirm_and_dry_run(parser) -> None:
    """Acrescenta as opções --dry-run e --confirm comuns aos comandos flush_*."""
    parser.add_argument(
        "--dry-run", action="store_true",
        help="Mostra o que seria apagado, sem apagar nada.",
    )
    parser.add_argument(
        "--confirm", action="store_true",
        help="Salta o prompt de confirmação e apaga de imediato.",
    )


def add_production_guard(parser) -> None:
    """Acrescenta a opção que levanta a recusa de correr em produção."""
    parser.add_argument(
        "--allow-in-production", action="store_true",
        help="Corre mesmo com DEBUG=False. Escreve dados fictícios na base de dados real.",
    )


def refuse_in_production(nome: str, options: dict) -> None:
    """
    CommandError se o comando correr com DEBUG=False sem --allow-in-production.

    DEBUG é o sinal de ambiente do projecto (config/django/base.py); não há
    variável que diga "isto é produção" e nenhuma escolha de ficheiro de
    settings o define (ver config/django/production.py). Um comando que cria
    contas fictícias e apaga por prefixo de username não se distingue de um
    ataque quando corre contra dados reais, e o engano custa os dados.

    Args:
        nome:    o nome do comando, para a mensagem.
        options: as opções recebidas pelo handle().
    """
    if settings.DEBUG or options.get("allow_in_production"):
        return
    raise CommandError(
        f"{nome} escreve dados fictícios e DEBUG=False — este ambiente é de "
        f"produção. Corre com DEBUG=True, ou acrescenta --allow-in-production "
        f"se souberes que a base de dados é descartável."
    )


def ask_confirmation(command, *, summary_lines: Iterable[str], options: dict) -> bool:
    """Mostra o resumo e pede 'yes'. True = avançar."""
    for line in summary_lines:
        command.stdout.write(command.style.WARNING(line))
    if options.get("confirm"):
        return True
    try:
        answer = input("Escreve 'yes' para confirmar: ").strip().lower()
    except EOFError:
        # stdin não interactivo (CI, pipe) sem --confirm: nunca apagar.
        answer = ""
    if answer != "yes":
        command.stdout.write(command.style.ERROR("Cancelado."))
        return False
    return True


# ─── GRAVAÇÕES EM STORAGE ─────────────────────────────────────────────────────

def _session_recording_files(root: str, user_id: int, session_id: int) -> list[str]:
    """Caminhos em storage dos ficheiros de "<root>/<user_id>/<session_id>/"; [] se a pasta não existir."""
    from django.core.files.storage import default_storage

    folder = f"{root}/{user_id}/{session_id}/"
    try:
        _dirs, files = default_storage.listdir(folder)
    except (FileNotFoundError, NotADirectoryError, OSError):
        return []
    return [f"{folder}{name}" for name in files]


def count_session_recordings(root: str, pairs: Iterable[tuple[int, int]]) -> int:
    """Número de ficheiros de gravação de uma lista de pares (user_id, session_id)."""
    return sum(len(_session_recording_files(root, u, s)) for u, s in pairs)


def delete_session_recordings(root: str, pairs: Iterable[tuple[int, int]]) -> int:
    """
    Apaga os ficheiros de `{root}/{user_id}/{session_id}/` e, quando o
    storage é de sistema de ficheiros local, remove também a pasta da
    sessão se ficar vazia. Devolve o nº de ficheiros apagados.
    """
    import os

    from django.core.files.storage import default_storage

    deleted = 0
    for user_id, session_id in pairs:
        for path in _session_recording_files(root, user_id, session_id):
            try:
                default_storage.delete(path)
                deleted += 1
            except Exception:  # noqa: BLE001 — um ficheiro falhado não bloqueia os restantes
                continue
        try:
            folder = default_storage.path(f"{root}/{user_id}/{session_id}")
            if os.path.isdir(folder) and not os.listdir(folder):
                os.rmdir(folder)
        except (NotImplementedError, OSError):
            pass  # object storage não tem pastas reais
    return deleted


# ─── SESSÕES DE AVALIAÇÃO ─────────────────────────────────────────────────────

def _generated_exam_ids(session_qs) -> set[int]:
    """Ids dos exames gerados ligados às sessões do queryset, pelas FKs de EXAM_FK_FIELDS."""
    ids: set[int] = set()
    for row in session_qs.values_list(*[f"{f}_id" for f in EXAM_FK_FIELDS]):
        ids.update(pk for pk in row if pk)
    return ids


def describe_session_deletion(session_qs, *, recordings_root: str, keep_recordings: bool) -> dict:
    """Contagens do que delete_assessment_sessions apagaria — sem apagar nada."""
    pairs = list(session_qs.values_list("user_id", "id"))
    return {
        "sessions": len(pairs),
        "generated_exams": len(_generated_exam_ids(session_qs)),
        "recordings": 0 if keep_recordings else count_session_recordings(recordings_root, pairs),
    }


def delete_assessment_sessions(
    session_qs, *, exam_model, recordings_root: str, keep_recordings: bool,
) -> dict:
    """
    Apaga sessões de Exame ou Progress Check e o que fica pendurado:

    - os Exam/ProgressCheckExam gerados para essas sessões (as FKs da
      sessão são SET_NULL, por isso apagar a sessão deixava-os órfãos
      para sempre — ver flush_orphan_exams para limpar os antigos);
    - as gravações encriptadas de Speaking em storage (não têm modelo
      próprio, por isso não há CASCADE que as apanhe).

    Os ficheiros só são apagados DEPOIS de a transacção da BD confirmar
    — se o DELETE falhar, as gravações continuam intactas.
    """
    pairs = list(session_qs.values_list("user_id", "id"))
    exam_ids = _generated_exam_ids(session_qs)
    session_ids = [sid for _uid, sid in pairs]
    session_model = session_qs.model

    with transaction.atomic():
        deleted_sessions, _ = session_model.objects.filter(id__in=session_ids).delete()
        # Defensivo: cada Exam gerado pertence a uma única sessão, mas
        # nunca apagar um que ainda esteja ligado a outra sessão.
        still_referenced: set[int] = set()
        for field in EXAM_FK_FIELDS:
            still_referenced.update(
                session_model.objects.filter(**{f"{field}_id__in": exam_ids})
                .values_list(f"{field}_id", flat=True)
            )
        deleted_exams, _ = exam_model.objects.filter(
            id__in=exam_ids - still_referenced,
        ).delete()

    deleted_files = 0 if keep_recordings else delete_session_recordings(recordings_root, pairs)
    return {
        "sessions": len(session_ids),
        "db_rows": deleted_sessions,
        "generated_exams": len(exam_ids - still_referenced),
        "exam_rows": deleted_exams,
        "recordings": deleted_files,
    }


# ─── SAÍDA ────────────────────────────────────────────────────────────────────

def print_table(command, headers: list[str], rows: list[list]) -> None:
    """Tabela de largura automática, sem dependências externas."""
    str_rows = [["" if v is None else str(v) for v in row] for row in rows]
    widths = [len(h) for h in headers]
    for row in str_rows:
        for i, cell in enumerate(row):
            widths[i] = max(widths[i], len(cell))
    line = "  ".join(h.ljust(widths[i]) for i, h in enumerate(headers))
    command.stdout.write(command.style.MIGRATE_HEADING(line))
    command.stdout.write("─" * len(line))
    for row in str_rows:
        command.stdout.write("  ".join(cell.ljust(widths[i]) for i, cell in enumerate(row)))


def fmt_score(value) -> str:
    """Pontuação arredondada às unidades, ou "—" quando None."""
    return "—" if value is None else f"{value:.0f}"


def fmt_dt(value) -> str:
    """Data/hora local no formato "AAAA-MM-DD HH:MM", ou "—" quando vazia."""
    if not value:
        return "—"
    from django.utils import timezone

    return timezone.localtime(value).strftime("%Y-%m-%d %H:%M")


# ─── STEPS DE LIÇÃO ───────────────────────────────────────────────────────────

def complete_lesson_step(*, user, unit, variant: str, step: str, score: int) -> bool:
    """
    Escreve um step de lição como o aluno o deixa ao concluí-lo, e fecha-o pela
    função do motor. Usado por unlock_steps e por simulate_suggestions.

    O que fica gravado é o mesmo que uma lição a sério deixa, porque é escrito
    pelas mesmas funções: os exercícios corrigidos pelo `grade_exercise` do
    banco sobre o conteúdo real do guião, as frases a rever do
    `engine.correct_sentence`, a LessonStepSession com esse estado, e o fecho
    por `completion.step_completion_record`, que escreve o relatório no
    completed_steps_log, avança o current_step_id e grava as tentativas para o
    Practice.

    A conversa não fica: `state["events"]` vazio, porque correr o guião a sério
    precisa do modelo. O modal de fim e o perfil lêem o relatório, que é contado
    pelo código a partir dos `scores` e não precisa dele.

    Os erros são escolhidos sem sorteio — as últimas perguntas de cada
    exercício —, para o mesmo `score` dar sempre o mesmo resultado.

    Args:
        score: percentagem de itens certos, de 0 a 100.

    Returns:
        True se o step foi concluído; False se não tem guião nesta variante.

    Raises:
        CommandError: `score` fora de 0–100.
    """
    from api.models import LessonStepContent, LessonStepSession
    from api.services.lesson.script import engine
    from api.services.lesson.script.completion import step_completion_record
    from api.services.lesson.script.script_format import is_script
    from api.services.practice.bank_grading import grade_exercise

    if not 0 <= score <= 100:
        raise CommandError(f"A percentagem de acerto está entre 0 e 100; recebeu {score}.")

    linha = LessonStepContent.objects.filter(
        unit=unit, variant=variant, step=step, active=True,
    ).first()
    if linha is None or not is_script(linha.content):
        return False

    script = linha.content
    state = engine.new_state()
    for bloco in script["blocks"]:
        if bloco.get("type") != "exercise":
            continue
        perguntas = (bloco.get("content") or {}).get("questions") or []
        if not perguntas:
            continue
        # As últimas a falhar, tantas quantas o `score` deixar de fora.
        certas = round(len(perguntas) * score / 100)
        falhadas = perguntas[certas:]
        respostas = {
            str(p["number"]): ("" if p in falhadas else str(p.get("answer", "")))
            for p in perguntas
        }
        resultado = grade_exercise(bloco["exercise_type"], bloco["content"], respostas)
        state["scores"][bloco["id"]] = {
            "correct": resultado["correct_count"], "total": resultado["total"],
        }
        state["misses"][bloco["id"]] = [
            engine.correct_sentence(bloco["exercise_type"], bloco["content"], p)
            for p in falhadas
        ]
        state["attempts"][bloco["id"]] = 2 if falhadas else 1
        state["final"][bloco["id"]] = True
    state["position"] = len(script["blocks"])
    state["done"] = True
    state["report"] = engine.summary_report(script, state)

    with transaction.atomic():
        LessonStepSession.objects.update_or_create(
            user=user, unit=unit, variant=variant, step=step,
            defaults={"state": state, "completed": True},
        )
        step_completion_record(
            user=user, unit=unit, variant=variant, step=step, script=script, state=state,
        )
    return True
