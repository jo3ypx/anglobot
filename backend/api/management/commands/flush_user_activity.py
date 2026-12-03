"""
Comando de gestão: flush_user_activity

Apaga a ACTIVIDADE de um ou mais utilizadores sem apagar as contas —
o meio-termo que faltava entre flush_exam_sessions (só sessões) e
flush_users (apaga tudo, contas incluídas).

Porque é preciso: create_test_user_at_step / create_test_user_from_placement
repõem o UserProgress (posição no roadmap), mas não tocam no resto —
um "testuser" reaproveitado continua com a conversa de cada step das
lições, as palavras guardadas, as tentativas que alimentam o Practice e as
sessões recentes que mantêm o cooldown activo.

Categorias (todas por defeito; --only / --except para escolher):
  lesson_sessions          LessonStepSession (a conversa de cada step das lições)
  vocabulary               VocabularyEntry
  attempts                 LearningAttempt (rotação do Practice incluída)
  recordings               AudioRecording + ficheiros (reading/speaking/pronunciation)
  exam_sessions            ExamSession + Exam gerados + exam_recordings/
  progress_check_sessions  ProgressCheckSession + ProgressCheckExam gerados
                           + progress_check_recordings/

NUNCA mexe em: User, UserProfile, UserProgress (para a posição no
roadmap usa create_test_user_at_step), tokens de autenticação.

Uso:
    python manage.py flush_user_activity --user testuser
    python manage.py flush_user_activity --user testuser_a1 testuser_b2
    python manage.py flush_user_activity --user testuser --only lesson_sessions,attempts
    python manage.py flush_user_activity --user testuser --except exam_sessions
    python manage.py flush_user_activity --all-users --only progress_check_sessions
    python manage.py flush_user_activity --user testuser --dry-run
"""
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from api.models import (
    AudioRecording,
    Exam,
    ExamSession,
    LearningAttempt,
    LessonStepSession,
    ProgressCheckExam,
    ProgressCheckSession,
    VocabularyEntry,
)

from ._data_commands_shared import (
    EXAM_RECORDINGS_ROOT,
    PROGRESS_CHECK_RECORDINGS_ROOT,
    add_confirm_and_dry_run,
    ask_confirmation,
    delete_assessment_sessions,
    describe_session_deletion,
)

User = get_user_model()

# Categorias que são só apagar linhas com FK para o utilizador.
SIMPLE_CATEGORIES = {
    "lesson_sessions": LessonStepSession,
    "vocabulary": VocabularyEntry,
    "attempts": LearningAttempt,
}
# Categorias de sessões: (modelo da sessão, modelo do exame gerado, raiz das gravações).
SESSION_CATEGORIES = {
    "exam_sessions": (ExamSession, Exam, EXAM_RECORDINGS_ROOT),
    "progress_check_sessions": (ProgressCheckSession, ProgressCheckExam, PROGRESS_CHECK_RECORDINGS_ROOT),
}
# Todas as categorias, pela ordem de execução.
ALL_CATEGORIES = [*SIMPLE_CATEGORIES, "recordings", *SESSION_CATEGORIES]


def _parse_categories(raw: str | None) -> list[str]:
    """Lista de categorias de um valor "a,b,c". CommandError se alguma não existir em ALL_CATEGORIES."""
    if not raw:
        return []
    names = [c.strip() for c in raw.split(",") if c.strip()]
    unknown = [c for c in names if c not in ALL_CATEGORIES]
    if unknown:
        raise CommandError(
            f"Categoria(s) desconhecida(s): {', '.join(unknown)}. Válidas: {', '.join(ALL_CATEGORIES)}"
        )
    return names


class Command(BaseCommand):
    """
    Apaga a actividade de um ou mais utilizadores — chat, aprendizagem,
    sessões de avaliação e gravações — sem apagar as contas.
    """
    help = "Apaga a actividade (chat, aprendizagem, sessões, gravações) de utilizadores, sem apagar as contas"

    def add_arguments(self, parser):
        """--user ou --all-users, --only/--except, --keep-recordings, --dry-run e --confirm."""
        who = parser.add_mutually_exclusive_group(required=True)
        who.add_argument("--user", nargs="+", default=None, help="Um ou mais usernames")
        who.add_argument(
            "--all-users", action="store_true",
            help="Todos os utilizadores não-superuser",
        )
        parser.add_argument("--only", default=None, help=f"Só estas categorias: {','.join(ALL_CATEGORIES)}")
        parser.add_argument("--except", dest="except_", default=None, help="Todas menos estas categorias")
        parser.add_argument(
            "--keep-recordings", action="store_true",
            help="Não apaga ficheiros de áudio em storage (as linhas da BD são apagadas na mesma)",
        )
        add_confirm_and_dry_run(parser)

    def handle(self, *args, **options):
        """Resolve utilizadores e categorias, mostra o plano, pede confirmação e apaga."""
        only = _parse_categories(options["only"])
        excluded = _parse_categories(options["except_"])
        if only and excluded:
            raise CommandError("Usa --only OU --except, não os dois.")
        categories = only or [c for c in ALL_CATEGORIES if c not in excluded]

        if options["all_users"]:
            users = User.objects.filter(is_superuser=False)
        else:
            usernames = options["user"]
            users = User.objects.filter(username__in=usernames)
            missing = sorted(set(usernames) - set(users.values_list("username", flat=True)))
            if missing:
                raise CommandError(f"Utilizador(es) não encontrado(s): {', '.join(missing)}")

        user_ids = list(users.values_list("id", flat=True))
        if not user_ids:
            self.stdout.write(self.style.WARNING("Nenhum utilizador encontrado."))
            return

        keep_recordings = options["keep_recordings"]
        plan = self._build_plan(user_ids, categories, keep_recordings)
        total = sum(item["count"] for item in plan.values())
        if total == 0:
            self.stdout.write(self.style.WARNING("Nada para apagar nessas categorias."))
            return

        label = "todos os não-superusers" if options["all_users"] else ", ".join(options["user"])
        summary = [f"Actividade a apagar de {len(user_ids)} utilizador(es) ({label}):"]
        summary += [f"  {name:<25} {item['description']}" for name, item in plan.items()]

        if options["dry_run"]:
            for line in summary:
                self.stdout.write(f"[dry-run] {line}")
            return

        if not ask_confirmation(self, summary_lines=summary, options=options):
            return

        self._execute(user_ids, categories, keep_recordings)
        self.stdout.write(self.style.SUCCESS("✓ Actividade apagada. Contas, perfis e UserProgress intactos."))

    # ── plano (contagens) ────────────────────────────────────────────────────

    def _build_plan(self, user_ids, categories, keep_recordings) -> dict:
        """Contagem e descrição do que seria apagado em cada categoria, sem apagar nada: {categoria: {"count", "description"}}."""
        plan: dict[str, dict] = {}
        for name in categories:
            if name in SIMPLE_CATEGORIES:
                count = SIMPLE_CATEGORIES[name].objects.filter(user_id__in=user_ids).count()
                plan[name] = {"count": count, "description": f"{count} registo(s)"}
            elif name == "recordings":
                qs = AudioRecording.objects.filter(user_id__in=user_ids)
                count = qs.count()
                files = 0 if keep_recordings else qs.exclude(audio_file="").exclude(audio_file__isnull=True).count()
                plan[name] = {"count": count, "description": f"{count} registo(s), {files} ficheiro(s)"}
            else:
                session_model, _exam_model, root = SESSION_CATEGORIES[name]
                preview = describe_session_deletion(
                    session_model.objects.filter(user_id__in=user_ids),
                    recordings_root=root, keep_recordings=keep_recordings,
                )
                plan[name] = {
                    "count": preview["sessions"],
                    "description": (
                        f"{preview['sessions']} sessão(ões), {preview['generated_exams']} exame(s) "
                        f"gerado(s), {preview['recordings']} gravação(ões)"
                    ),
                }
        return plan

    # ── execução ─────────────────────────────────────────────────────────────

    def _execute(self, user_ids, categories, keep_recordings) -> None:
        """Apaga as categorias pedidas. As tabelas simples e AudioRecording numa transacção (ficheiros depois do commit); cada tipo de sessão com delete_assessment_sessions."""
        audio_names: list[str] = []

        with transaction.atomic():
            for name in categories:
                if name in SIMPLE_CATEGORIES:
                    SIMPLE_CATEGORIES[name].objects.filter(user_id__in=user_ids).delete()
                elif name == "recordings":
                    qs = AudioRecording.objects.filter(user_id__in=user_ids)
                    audio_names = [n for n in qs.values_list("audio_file", flat=True) if n]
                    qs.delete()

        # Ficheiros só depois de a transacção confirmar.
        if audio_names and not keep_recordings:
            storage = AudioRecording._meta.get_field("audio_file").storage
            for file_name in audio_names:
                try:
                    storage.delete(file_name)
                except Exception:  # noqa: BLE001 — um ficheiro falhado não bloqueia os restantes
                    self.stderr.write(self.style.WARNING(f"Não foi possível apagar {file_name}"))

        # Sessões: cada helper tem a sua própria transacção + limpeza de ficheiros.
        for name in categories:
            if name in SESSION_CATEGORIES:
                session_model, exam_model, root = SESSION_CATEGORIES[name]
                delete_assessment_sessions(
                    session_model.objects.filter(user_id__in=user_ids),
                    exam_model=exam_model, recordings_root=root, keep_recordings=keep_recordings,
                )
