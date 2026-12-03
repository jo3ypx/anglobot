"""
Comando de gestão: list_user_activity

Mostra a actividade de um utilizador: posição no roadmap por variante,
contagens por categoria (as mesmas de flush_user_activity) e as sessões de
exame e de Progress Check mais recentes.

Com --detail, mostra também as linhas por trás dessas contagens: tentativas,
sessões de lição, gravações, palavras e secções guardadas, e a moderação da
conversa livre. É a forma de inspeccionar uma conta de teste sem página de
admin: precisa de acesso ao servidor e obriga a nomear a conta.

O texto que o aluno escreveu ou disse — o estado da conversa de uma lição e a
transcrição de uma gravação — fica **de fora** do --detail, que mostra só o
tamanho. Para o ver, --transcripts, que é uma segunda decisão explícita.

Uso:
    python manage.py list_user_activity --user testuser
    python manage.py list_user_activity --user testuser --sessions 10
    python manage.py list_user_activity --user testuser --detail
    python manage.py list_user_activity --user testuser --detail --transcripts
"""
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from ...services.moderation.strikes import warnings_in_force
from ._data_commands_shared import fmt_dt, fmt_score, print_table

User = get_user_model()


class Command(BaseCommand):
    """
    Mostra a posição no roadmap de um utilizador por variante, as
    contagens de actividade por categoria e as sessões de avaliação mais
    recentes.
    """
    help = "Mostra o progresso e a actividade de um utilizador"

    def add_arguments(self, parser):
        """--user (obrigatório), --sessions, --detail e --transcripts."""
        parser.add_argument("--user", required=True, help="Username")
        parser.add_argument("--sessions", type=int, default=5, help="Sessões recentes a mostrar por tipo (default: 5)")
        parser.add_argument(
            "--detail", action="store_true",
            help="Mostra as linhas por trás das contagens, e não só os totais",
        )
        parser.add_argument(
            "--transcripts", action="store_true",
            help="Com --detail, mostra também o texto escrito e as transcrições",
        )

    def handle(self, *args, **options):
        """
        Imprime progresso, contagens por categoria e sessões recentes, e com
        --detail as linhas por trás das contagens.
        """
        from api.models import ExamSession, ProgressCheckSession, UserProgress

        from .flush_user_activity import SIMPLE_CATEGORIES

        user = User.objects.filter(username=options["user"]).first()
        if not user:
            raise CommandError(f"Utilizador não encontrado: {options['user']}")

        self.stdout.write(self.style.MIGRATE_HEADING(f"{user.username} (id {user.id})"))
        progress_rows = [
            [p.variant, p.placement_level, p.current_roadmap_level, p.current_unit_code, p.current_step_id,
             len(p.completed_units or []), len(p.completed_steps or []), p.current_streak]
            for p in UserProgress.objects.filter(user=user).order_by("variant")
        ]
        if progress_rows:
            print_table(self, ["VAR", "PLACEMENT", "NÍVEL", "UNIDADE", "STEP", "UNID. CONCL.", "STEPS CONCL.", "STREAK"], progress_rows)
        else:
            self.stdout.write("Sem UserProgress.")

        from api.models import AudioRecording

        counts = {name: model.objects.filter(user=user).count() for name, model in SIMPLE_CATEGORIES.items()}
        counts["recordings"] = AudioRecording.objects.filter(user=user).count()
        counts["exam_sessions"] = ExamSession.objects.filter(user=user).count()
        counts["progress_check_sessions"] = ProgressCheckSession.objects.filter(user=user).count()
        self.stdout.write("")
        print_table(self, ["CATEGORIA", "REGISTOS"], [[name, count] for name, count in counts.items()])

        limit = options["sessions"]
        exams = ExamSession.objects.filter(user=user).order_by("-created_at")[:limit]
        if exams:
            self.stdout.write("")
            print_table(
                self, ["EXAME", "NÍVEL", "VAR", "STATUS", "%", "CERTIFICADO", "INÍCIO"],
                [[s.id, s.level, s.variant, s.status, f"{s.percentage():.1f}" if s.status == "completed" else "—",
                  s.certified_level or "—", fmt_dt(s.created_at)] for s in exams],
            )
        checks = ProgressCheckSession.objects.filter(user=user).select_related("unit").order_by("-started_at")[:limit]
        if checks:
            self.stdout.write("")
            print_table(
                self, ["PROGRESS CHECK", "UNIDADE", "VAR", "STATUS", "TOTAL", "PASSOU", "INÍCIO"],
                [[s.id, s.unit.code, s.variant, s.status, fmt_score(s.score) if s.status == "completed" else "—",
                  ("sim" if s.passed else "não") if s.status == "completed" else "—", fmt_dt(s.started_at)] for s in checks],
            )

        if options["detail"]:
            self._print_detail(user=user, transcripts=options["transcripts"])

    def _print_detail(self, *, user, transcripts: bool) -> None:
        """
        As linhas por trás das contagens, uma tabela por categoria. Categorias
        sem linhas não são impressas, para a saída não encher de tabelas
        vazias.
        """
        from api.models import (
            AudioRecording, FreeTalkModeration, LearningAttempt,
            LessonStepSession, SavedSection, VocabularyEntry,
        )

        attempts = LearningAttempt.objects.filter(user=user).order_by("unit_code", "item_key")
        if attempts:
            self.stdout.write("")
            self.stdout.write(self.style.MIGRATE_HEADING("tentativas"))
            print_table(
                self, ["ID", "UNIDADE", "VAR", "TIPO", "CHAVE", "CERTO", "PONTOS", "ORIGEM"],
                [[a.id, a.unit_code, a.variant, a.item_type, a.item_key,
                  "sim" if a.correct else "não", f"{a.score}/{a.max_score}", a.source]
                 for a in attempts],
            )

        lessons = LessonStepSession.objects.filter(user=user).select_related("unit").order_by("unit__code", "step")
        if lessons:
            self.stdout.write("")
            self.stdout.write(self.style.MIGRATE_HEADING("sessões de lição"))
            linhas = []
            for s in lessons:
                estado = s.state if isinstance(s.state, dict) else {}
                eventos = estado.get("events") or []
                linha = [s.id, s.unit.code, s.variant, s.step,
                         "sim" if s.completed else "não", len(eventos)]
                if transcripts:
                    linha.append(_one_line(estado))
                linhas.append(linha)
            cabecalho = ["ID", "UNIDADE", "VAR", "STEP", "CONCLUÍDO", "EVENTOS"]
            if transcripts:
                cabecalho.append("ESTADO")
            print_table(self, cabecalho, linhas)

        recordings = AudioRecording.objects.filter(user=user).order_by("unit_code", "recording_type", "order")
        if recordings:
            self.stdout.write("")
            self.stdout.write(self.style.MIGRATE_HEADING("gravações"))
            linhas = []
            for r in recordings:
                linha = [r.id, r.unit_code, r.variant, r.recording_type, r.step or "—",
                         r.exercise_key or "—", r.order,
                         f"{r.duration:.1f}s" if r.duration else "—",
                         r.audio_file.name if r.audio_file else "—"]
                if transcripts:
                    linha.append(_shorten(r.transcript))
                linhas.append(linha)
            cabecalho = ["ID", "UNIDADE", "VAR", "TIPO", "STEP", "EXERCÍCIO", "ORDEM", "DURAÇÃO", "FICHEIRO"]
            if transcripts:
                cabecalho.append("TRANSCRIÇÃO")
            print_table(self, cabecalho, linhas)

        words = VocabularyEntry.objects.filter(user=user).order_by("word")
        if words:
            self.stdout.write("")
            self.stdout.write(self.style.MIGRATE_HEADING("palavras guardadas"))
            print_table(
                self, ["ID", "PALAVRA", "NÍVEL", "VAR"],
                [[w.id, w.word, w.level, w.variant] for w in words],
            )

        sections = SavedSection.objects.filter(user=user).select_related("unit").order_by("unit__code", "skill")
        if sections:
            self.stdout.write("")
            self.stdout.write(self.style.MIGRATE_HEADING("secções guardadas"))
            print_table(
                self, ["ID", "UNIDADE", "VAR", "FICHA", "SECÇÃO"],
                [[s.id, s.unit.code, s.variant, s.skill, s.section_id] for s in sections],
            )

        moderation = FreeTalkModeration.objects.filter(user=user).first()
        if moderation:
            self.stdout.write("")
            self.stdout.write(self.style.MIGRATE_HEADING("moderação das conversas da conta"))
            # A coluna só é podada quando a conta volta a ofender, por isso os
            # avisos em vigor contam-se pela regra e não pelo comprimento da
            # lista (services/moderation/strikes.py:warnings_in_force).
            avisos = warnings_in_force(moderation.warnings, timezone.now())
            print_table(
                self, ["AVISOS EM VIGOR", "ÚLTIMO AVISO", "PERGUNTOU O SIGNIFICADO", "BLOQUEADO ATÉ"],
                [[len(avisos), avisos[-1] if avisos else "—",
                  fmt_dt(moderation.meaning_asked_at) if moderation.meaning_asked_at else "—",
                  fmt_dt(moderation.blocked_until) if moderation.blocked_until else "—"]],
            )


def _shorten(text: str | None, limit: int = 60) -> str:
    """Uma linha de texto cortada a `limit` caracteres, para caber na tabela."""
    one = " ".join((text or "").split())
    if not one:
        return "—"
    return one[:limit] + ("…" if len(one) > limit else "")


def _one_line(state: dict) -> str:
    """O estado de uma sessão de lição em uma linha, cortado."""
    import json
    try:
        return _shorten(json.dumps(state, ensure_ascii=False), 80)
    except (TypeError, ValueError):
        return "—"
