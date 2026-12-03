"""
api/admin.py

Regista modelos no Django Admin.

Princípios:
- Modelos editoriais (curriculum, placement, interests) — edição completa.
- Modelos de avaliação/progresso — editáveis para fins de teste.
- Dados privados de utilizadores (conversas das lições, vocabulary, recordings) — NÃO registados.
- WordBankEntry — gerido via management commands (load_word_bank, audit_word_bank).
"""
import types

from django.conf import settings
from django.contrib import admin
from django.urls import NoReverseMatch, reverse
from django.utils import timezone
from django.utils.html import format_html
from django.utils.safestring import mark_safe

from .admin_confirmation import confirmation_page
from .core.exceptions import ApplicationError
from .models import (
    CurriculumLevel,
    CurriculumUnit,
    EmailVerificationToken,
    Exam,
    ExamExercise,
    ExamSession,
    FeatureFlag,
    Interest,
    LessonStepContent,
    PasswordResetToken,
    PlacementQuestion,
    PracticeExercise,
    ReferenceSheet,
    ProgressCheckExam,
    ProgressCheckExercise,
    ProgressCheckSession,
    UserProfile,
    UserProgress,
    WordOfTheDayEntry,
)
from .services.exam.exam import READING_NO_SEPARATE_USE_OF_ENGLISH_LEVELS
from .services.user.user_progress import progress_update


# ─── EDITORIAL — edição completa ──────────────────────────────────────────────

@admin.register(Interest)
class InterestAdmin(admin.ModelAdmin):
    """Interesses seleccionáveis no onboarding."""

    list_display = ["slug", "label", "icon", "order", "active"]
    list_filter = ["active"]
    search_fields = ["slug", "label"]
    ordering = ["order", "slug"]


@admin.register(CurriculumLevel)
class CurriculumLevelAdmin(admin.ModelAdmin):
    """Níveis do currículo (A1 a C2)."""

    list_display = ["code", "title", "cefr_order", "active", "updated_at"]
    list_filter = ["active"]
    search_fields = ["code", "title", "description"]
    readonly_fields = ["created_at", "updated_at"]
    ordering = ["cefr_order", "code"]


@admin.register(CurriculumUnit)
class CurriculumUnitAdmin(admin.ModelAdmin):
    """Unidades de cada nível, na ordem do roadmap."""

    list_display = ["code", "title", "level", "topic", "order", "active", "updated_at"]
    list_filter = ["level", "active", "topic"]
    search_fields = ["code", "title", "topic"]
    readonly_fields = ["created_at", "updated_at"]
    ordering = ["level__cefr_order", "order"]


@admin.register(LessonStepContent)
class LessonStepContentAdmin(admin.ModelAdmin):
    """Guiões dos steps das lições, importados por load_lessons."""

    list_display = ["id", "unit", "variant", "step", "active", "updated_at"]
    list_filter = ["unit", "variant", "step", "active"]
    search_fields = ["step"]
    readonly_fields = ["created_at", "updated_at"]
    ordering = ["unit", "variant", "step"]
    fieldsets = [
        ("Identification", {"fields": ["unit", "variant", "step", "active"]}),
        ("Content (JSON)", {"fields": ["content"]}),
        ("Audit", {"fields": ["created_at", "updated_at"], "classes": ["collapse"]}),
    ]


@admin.register(ReferenceSheet)
class ReferenceSheetAdmin(admin.ModelAdmin):
    """
    Fichas de consulta das unidades, importadas com o conteúdo das lições.
    É conteúdo do currículo, como o LessonStepContent acima: não tem ligação a
    utilizador nenhum e não guarda dados pessoais.
    """

    list_display = ["id", "unit", "variant", "skill", "active"]
    list_filter = ["unit", "variant", "skill", "active"]
    search_fields = ["skill"]
    ordering = ["unit", "variant", "skill"]
    fieldsets = [
        ("Identification", {"fields": ["unit", "variant", "skill", "active"]}),
        ("Content (JSON)", {"fields": ["content"]}),
    ]


@admin.register(PlacementQuestion)
class PlacementQuestionAdmin(admin.ModelAdmin):
    """Banco de perguntas do teste de nivelamento, com os parâmetros IRT."""

    list_display = [
        "id", "level", "skill", "question_type", "difficulty",
        "discrimination", "guessing", "anchor_item", "overlap_band",
        "active", "updated_at",
    ]
    list_filter = ["level", "skill", "question_type", "anchor_item", "overlap_band", "active"]
    search_fields = ["prompt", "correct_answer", "explanation", "content_group", "topic"]
    readonly_fields = ["created_at", "updated_at"]
    ordering = ["level", "difficulty", "id"]


# ─── BANCO DE EXERCÍCIOS DE EXAME ─────────────────────────────────────────────

@admin.register(ExamExercise)
class ExamExerciseAdmin(admin.ModelAdmin):
    """Banco de exercícios do exame de nível."""

    list_display = [
        "id", "level", "variant", "module", "part", "number",
        "exercise_type", "active", "updated_at",
    ]
    list_filter = ["level", "variant", "module", "part", "exercise_type", "active"]
    search_fields = ["instructions", "exercise_type"]
    readonly_fields = ["created_at", "updated_at"]
    ordering = ["level", "variant", "module", "part", "number"]
    fieldsets = [
        ("Identification", {
            "fields": ["level", "variant", "module", "part", "number", "exercise_type", "active"],
        }),
        ("Instructions", {
            "fields": ["instructions"],
        }),
        ("Content (JSON)", {
            "fields": ["content"],
            "classes": ["collapse"],
            "description": (
                "JSON structure of the exercise. For listening/multiple_choice_extracts: "
                "{'audio_file': str, 'plays_allowed': int, 'extracts': [...]}"
            ),
        }),
        ("Audit", {
            "fields": ["created_at", "updated_at"],
            "classes": ["collapse"],
        }),
    ]


@admin.register(Exam)
class ExamAdmin(admin.ModelAdmin):
    """Conjuntos de exercícios sorteados para um módulo de uma sessão de exame."""

    list_display = ["id", "level", "variant", "module", "exercise_count", "created_at"]
    list_filter = ["level", "variant", "module"]
    readonly_fields = ["level", "variant", "module", "exercises", "created_at"]
    ordering = ["-created_at"]

    def exercise_count(self, obj):
        """Número de exercícios ligados a este conjunto, mostrado na lista."""
        return obj.exercises.count()
    exercise_count.short_description = "Exercises"

    def has_add_permission(self, request):
        """Impede criar linhas deste modelo pelo admin."""
        return False

    def has_change_permission(self, request, obj=None):
        """Impede editar linhas deste modelo pelo admin."""
        return False


# Par equivalente a ExamExerciseAdmin/ExamAdmin, com unidade em vez de nível: o
# Progress Check tem tabelas próprias (models/progress_check/).
@admin.register(ProgressCheckExercise)
class ProgressCheckExerciseAdmin(admin.ModelAdmin):
    """Banco de exercícios do Progress Check."""

    list_display = [
        "id", "unit", "variant", "module", "part", "number",
        "exercise_type", "active", "updated_at",
    ]
    list_filter = ["unit", "variant", "module", "part", "exercise_type", "active"]
    search_fields = ["instructions", "exercise_type"]
    readonly_fields = ["created_at", "updated_at"]
    ordering = ["unit", "variant", "module", "part", "number"]
    fieldsets = [
        ("Identification", {
            "fields": ["unit", "variant", "module", "part", "number", "exercise_type", "active"],
        }),
        ("Instructions", {
            "fields": ["instructions"],
        }),
        ("Content (JSON)", {
            "fields": ["content"],
            "classes": ["collapse"],
        }),
        ("Audit", {
            "fields": ["created_at", "updated_at"],
            "classes": ["collapse"],
        }),
    ]


# Mesmo par (list_display/list_filter/fieldsets) do ProgressCheckExerciseAdmin
# acima, adaptado à forma mais simples deste modelo (sem module/part/number —
# ver docstring de PracticeExercise para a diferença de desenho).
@admin.register(PracticeExercise)
class PracticeExerciseAdmin(admin.ModelAdmin):
    """Banco de exercícios do Practice."""

    list_display = [
        "id", "unit", "variant", "skill", "exercise_type", "active", "updated_at",
    ]
    list_filter = ["unit", "variant", "skill", "exercise_type", "active"]
    search_fields = ["source", "fixture_key", "exercise_type"]
    readonly_fields = ["fixture_key", "created_at", "updated_at"]
    ordering = ["unit", "variant", "skill"]
    fieldsets = [
        ("Identification", {
            "fields": ["unit", "variant", "skill", "exercise_type", "active"],
        }),
        ("Source (internal only — never served to the frontend)", {
            "fields": ["source", "fixture_key"],
        }),
        ("Content (JSON)", {
            "fields": ["content"],
            "classes": ["collapse"],
        }),
        ("Audit", {
            "fields": ["created_at", "updated_at"],
            "classes": ["collapse"],
        }),
    ]


@admin.register(ProgressCheckExam)
class ProgressCheckExamAdmin(admin.ModelAdmin):
    """Conjuntos de exercícios sorteados para um módulo de um Progress Check."""

    list_display = ["id", "unit", "variant", "module", "exercise_count", "created_at"]
    list_filter = ["unit", "variant", "module"]
    readonly_fields = ["unit", "variant", "module", "exercises", "created_at"]
    ordering = ["-created_at"]

    def exercise_count(self, obj):
        """Número de exercícios ligados a este conjunto, mostrado na lista."""
        return obj.exercises.count()
    exercise_count.short_description = "Exercises"

    def has_add_permission(self, request):
        """Impede criar linhas deste modelo pelo admin."""
        return False

    def has_change_permission(self, request, obj=None):
        """Impede editar linhas deste modelo pelo admin."""
        return False


# ─── UTILIZADORES ─────────────────────────────────────────────────────────────

@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    """Perfis das contas: preferências, verificação de email e 2FA."""

    list_display = ["user", "email_verified", "onboarding_completed", "active_variant", "native_language", "ui_language", "two_factor_requested", "two_factor_enabled", "updated_at"]
    list_filter = ["email_verified", "onboarding_completed", "active_variant", "native_language", "ui_language", "two_factor_requested", "two_factor_enabled"]
    search_fields = ["user__username", "user__email"]
    ordering = ["-updated_at"]

    # SECURITY: sem "fields" explícito, o Django mostra todos os campos do
    # modelo, incluindo totp_secret. Quem veja esse valor gera códigos 2FA
    # válidos para a conta, o que contorna a protecção por completo. O campo
    # fica oculto em produção (DEBUG=False) e visível em desenvolvimento.
    _SENSITIVE_FIELDS = ["totp_secret"]

    def get_fields(self, request, obj=None):
        """Campos do formulário, calculados a partir do objecto em edição."""
        # two_factor_requested é a intenção declarada no registo, que o portão
        # do onboarding lê para decidir se mostra o passo de activação. Não é
        # segredo nenhum e é a única forma de verificar, pelo admin, que a
        # caixa do registo teve efeito.
        fields = [
            "user", "avatar", "avatar_url", "interests", "email_verified",
            "onboarding_completed", "active_variant", "native_language",
            "ui_language", "two_factor_requested", "two_factor_enabled", "totp_secret",
            "totp_backup_codes", "created_at", "updated_at",
        ]
        if not settings.DEBUG:
            fields = [f for f in fields if f not in self._SENSITIVE_FIELDS]
        return fields

    def get_readonly_fields(self, request, obj=None):
        # Página de inspecção, não de edição: todos os campos mostrados são
        # só de leitura.
        """Campos só de leitura, calculados a partir do objecto em edição."""
        return self.get_fields(request, obj)

    def has_add_permission(self, request):
        """Impede criar linhas deste modelo pelo admin."""
        return False


@admin.register(UserProgress)
class UserProgressAdmin(admin.ModelAdmin):
    """Percurso de cada aluno, uma linha por conta e variante."""

    list_display = [
        "user", "variant", "placement_level", "current_roadmap_level", "current_level_code",
        "current_unit_code", "current_step_id", "updated_at",
    ]
    list_filter = ["variant", "placement_level", "current_roadmap_level", "current_step_id"]
    search_fields = ["user__username", "user__email", "current_unit_code"]
    readonly_fields = [
        "user", "variant", "placement_level", "current_unit_code",
        "completed_units", "completed_steps",
        "progress_checks", "level_tests",
        "created_at", "updated_at",
    ]
    fields = [
        "user", "variant",
        "placement_level", "current_roadmap_level", "current_level", "current_unit", "current_unit_code",
        "current_step_id", "bot_voice",
        "completed_units", "completed_steps",
        "progress_checks", "level_tests",
        "created_at", "updated_at",
    ]
    ordering = ["-updated_at"]
    actions = ["reset_to_lesson_intro", "mark_unit_completed"]

    def current_level_code(self, obj):
        """Código do nível actual do aluno, para a listagem."""
        return obj.current_level.code if obj.current_level else "—"
    current_level_code.short_description = "Level"

    def save_model(self, request, obj, form, change):
        # Uma edição manual de "current_unit" aqui no admin tem de manter
        # "current_unit_code" sincronizado; os serviços já definem os dois
        # sempre que mudam a unidade.
        """Grava o objecto depois de sincronizar os campos derivados."""
        obj.sync_unit_code()
        super().save_model(request, obj, form, change)

    # "lesson_intro" é o primeiro step de uma unidade.
    @admin.action(description="⟳ Reset step to 'lesson_intro'")
    def reset_to_lesson_intro(self, request, queryset):
        """
        Repõe o step actual das linhas seleccionadas no primeiro step da
        unidade, depois de o administrador confirmar.
        """
        page = confirmation_page(
            self, request, queryset,
            title="Reset step to 'lesson_intro'",
            warning="Each selected learner is sent back to the first step of the unit they are on.",
            consequences=[
                "The step they were on is replaced by 'lesson_intro'.",
                "Completed units and completed steps are not touched.",
                "Learners with a lesson open lose the place they were at.",
            ],
        )
        if page is not None:
            return page
        updated = queryset.update(current_step_id="lesson_intro")
        self.message_user(request, f"{updated} row(s) reset to lesson_intro.")

    @admin.action(description="✓ Mark current unit as completed")
    def mark_unit_completed(self, request, queryset):
        """
        Marca a unidade actual como concluída, depois de o administrador
        confirmar, delegando em progress_update(..., completed_unit=...), a
        mesma função usada pelo endpoint real
        (views/user/progress.py:update_user_progress) — uma só fonte de verdade
        para esta regra de negócio.
        """
        page = confirmation_page(
            self, request, queryset,
            title="Mark current unit as completed",
            warning="Each selected learner has the unit they are on marked as completed.",
            consequences=[
                "The unit joins their completed units, dated now.",
                "The roadmap moves them forward, and may unlock the next level.",
                "Learners with no current unit are skipped.",
            ],
        )
        if page is not None:
            return page
        count = 0
        for progress in queryset.select_related("current_unit", "current_level"):
            if not progress.current_unit:
                continue
            try:
                progress_update(
                    user=progress.user,
                    variant=progress.variant,
                    completed_unit=progress.current_unit_code,
                )
                count += 1
            except ApplicationError as exc:
                self.message_user(
                    request,
                    f"Failed for {progress.user}: {exc}",
                    level="error",
                )
        self.message_user(request, f"{count} learner(s) updated.")

    def has_add_permission(self, request):
        """Impede criar linhas deste modelo pelo admin."""
        return False

    def has_delete_permission(self, request, obj=None):
        """Impede apagar linhas deste modelo pelo admin."""
        return False


# ─── SESSÕES DE AVALIAÇÃO ─────────────────────────────────────────────────────

def _write_every_component_score(session, value: float) -> None:
    """
    Escreve a mesma nota em todos os componentes que o nível da sessão tem, e
    fecha-a como concluída.

    No A1, no A2 e no B1 o Use of English não é componente à parte: os seus
    tipos contam para a leitura e o campo fica a NULL, que é o que o
    exam_score_module escreve numa prova real
    (READING_NO_SEPARATE_USE_OF_ENGLISH_LEVELS, services/exam/exam.py). Escrever
    lá um número dava à sessão marcada à mão uma forma que nenhuma sessão real
    tem, e o is_fully_scored() e o percentage() desses níveis nem sequer o lêem.

    Não grava: quem chama acrescenta os campos do resultado e chama save().
    """
    session.reading_score = value
    session.writing_score = value
    session.listening_score = value
    session.speaking_score = value
    session.use_of_english_score = (
        None if session.level in READING_NO_SEPARATE_USE_OF_ENGLISH_LEVELS else value
    )
    session.status = "completed"
    session.completed_at = timezone.now()


@admin.register(ExamSession)
class ExamSessionAdmin(admin.ModelAdmin):
    """Tentativas de exame de nível, com as notas por componente e o resultado."""

    list_display = [
        "id", "user", "level", "certified_level", "variant", "status",
        "percentage_display", "passed", "unlocks_next_level",
        "client_environment", "created_at",
    ]
    # "client_environment" é o ambiente que o browser declarou no arranque.
    # Filtrar por ele mostra quantas tentativas correram sem a metade do guard
    # que depende do ecrã inteiro (api/models/exam/session.py).
    list_filter = [
        "status", "level", "variant", "passed", "unlocks_next_level",
        "client_environment", "client_fullscreen",
    ]
    search_fields = ["user__username", "user__email", "level"]
    readonly_fields = [
        "user", "variant", "level", "curriculum_level",
        "client_environment", "client_fullscreen",
        "reading_use_of_english_exam", "writing_exam",
        "listening_exam", "speaking_exam",
        "speaking_transcript",
        "created_at", "completed_at",
    ]
    # Reading e Use of English têm campo de nota cada um; "certified_level" é o
    # nível efectivamente certificado, que pode ser mais baixo do que "level",
    # o nível tentado.
    fields = [
        "user", "variant", "level", "certified_level", "curriculum_level", "status",
        "reading_use_of_english_exam", "writing_exam",
        "listening_exam", "speaking_exam",
        "reading_score",
        "use_of_english_score",
        "writing_score",
        "listening_score",
        "speaking_score",
        "passed", "unlocks_next_level", "mic_available",
        "writing_feedback", "speaking_feedback", "speaking_transcript",
        "created_at", "completed_at",
    ]
    ordering = ["-created_at"]
    actions = [
        "mark_passed_full_score",
        "mark_failed_zero_score",
        "complete_and_calculate",
        "abandon_session",
        "mark_technical_failure",
    ]

    # O "speaking_transcript" (o que o candidato disse, transcrito) e os
    # feedbacks de Writing e de Speaking são texto pessoal. Em produção
    # (DEBUG=False) ficam ocultos, porque ninguém da equipa precisa de os ler
    # para fazer o seu trabalho; em dev (DEBUG=True) continuam visíveis, para
    # depurar sessões de exame. É o mesmo padrão dos tokens, mais abaixo.
    _SENSITIVE_EXAM_FIELDS = ["writing_feedback", "speaking_feedback", "speaking_transcript"]

    def get_fields(self, request, obj=None):
        """Campos do formulário, calculados a partir do objecto em edição."""
        fields = list(self.fields)
        if not settings.DEBUG:
            fields = [f for f in fields if f not in self._SENSITIVE_EXAM_FIELDS]
        return fields

    def percentage_display(self, obj):
        # "Ainda sem nota" é verificado pelos componentes: uma percentagem de
        # 0 com todos os componentes a None significa que nada foi pontuado,
        # não que o aluno teve zero.
        """Percentagem final da sessão, a cores; "—" quando nenhum componente foi pontuado."""
        pct = obj.percentage()
        if pct == 0 and all(v is None for v in obj.component_scores().values()):
            return "—"
        color = "green" if pct >= 75 else "orange" if pct >= 50 else "red"
        # O número vem formatado de fora. O format_html passa cada argumento
        # por conditional_escape antes de formatar, e o que sai daí é uma
        # SafeString: um "{:.1f}" aplicado a ela levanta ValueError e a
        # listagem inteira rebenta.
        return format_html(
            '<span style="color: {}; font-weight: bold;">{}</span>', color, f"{pct:.1f}%")
    percentage_display.short_description = "Score %"

    # "%%": o Django formata a descrição com % (model_format_dict); "100% e" dava TypeError.
    #
    # Reescreve a tentativa e **não** mexe no percurso: quem escreve o
    # current_level e a primeira unidade do nível seguinte é o exam_complete
    # (services/exam/exam.py), e o unlocks_next_level da sessão é o registo
    # dessa decisão, não a decisão.
    @admin.action(description="✓ Mark as passed — 100%% in every component")
    def mark_passed_full_score(self, request, queryset):
        # As notas são percentagens de 0 a 100, uma por componente.
        # "certified_level" fica igual a "level": com 100% o nível
        # certificado é o nível tentado.
        """
        Marca as sessões seleccionadas como aprovadas com 100% nos componentes
        que o nível tem, depois de o administrador confirmar. Não avança o
        nível do aluno.
        """
        page = confirmation_page(
            self, request, queryset,
            title="Mark as passed — 100% in every component",
            warning="Every score in the selected sessions is overwritten with 100.",
            consequences=[
                "Every component of the level is set to 100. Use of English is left empty "
                "at A1, A2 and B1, where it is not a component of its own.",
                "Only the attempt is rewritten: it records the level it attempted as "
                "certified, and as unlocking the next one.",
                "The learner does NOT move up a level. Moving the roadmap on is written by "
                "the exam itself when it is sat, and this action does not do it.",
                "Any real marks the learner had are lost.",
                "Sessions that were abandoned or still running become completed.",
            ],
        )
        if page is not None:
            return page
        updated = 0
        for session in queryset:
            _write_every_component_score(session, 100.0)
            session.passed = True
            session.unlocks_next_level = True
            session.certified_level = session.level
            session.save()
            updated += 1
        self.message_user(request, f"{updated} session(s) marked as passed (100%).")

    @admin.action(description="✗ Mark as failed — 0%% in every component")
    def mark_failed_zero_score(self, request, queryset):
        """
        Marca as sessões seleccionadas como reprovadas com 0% nos componentes que
        o nível tem, depois de o administrador confirmar.
        """
        page = confirmation_page(
            self, request, queryset,
            title="Mark as failed — 0% in every component",
            warning="Every score in the selected sessions is overwritten with 0.",
            consequences=[
                "Every component of the level is set to 0. Use of English is left empty "
                "at A1, A2 and B1, where it is not a component of its own.",
                "The session certifies no level at all.",
                "Any real marks the learner had are lost.",
                "Sessions that were abandoned or still running become completed.",
            ],
        )
        if page is not None:
            return page
        # Uma escrita por sessão, e não um update em bloco: o nível de cada uma
        # decide se o Use of English é componente.
        updated = 0
        for session in queryset:
            _write_every_component_score(session, 0.0)
            session.passed = False
            session.unlocks_next_level = False
            session.certified_level = None
            session.status = "completed"
            session.completed_at = timezone.now()
            session.save()
            updated += 1
        self.message_user(request, f"{updated} session(s) marked as failed (0%).")

    @admin.action(description="⟳ Complete and work out the result")
    def complete_and_calculate(self, request, queryset):
        # Usa determine_certified_level, a mesma função de exam_complete, para
        # o resultado calculado aqui ser igual ao do fecho normal do exame,
        # incluindo a possibilidade de certificar o nível anterior.
        """
        Fecha as sessões seleccionadas e calcula o resultado com a mesma
        lógica de exam_complete, depois de o administrador confirmar.
        """
        from .models.exam.session import determine_certified_level

        page = confirmation_page(
            self, request, queryset,
            title="Complete and work out the result",
            warning="The selected sessions are closed and marked from the scores they already hold.",
            consequences=[
                "The result is worked out exactly as the exam itself works it out.",
                "A session may certify the level below the one it attempted.",
                "Components never marked count as zero towards the average.",
                "Scores are not changed; only the result and the status are written.",
            ],
        )
        if page is not None:
            return page
        count = 0
        for session in queryset:
            percentage = session.percentage()
            certified_level, reached_target = determine_certified_level(
                session.level, percentage,
            )
            session.status = "completed"
            session.completed_at = timezone.now()
            session.passed = certified_level is not None
            session.certified_level = certified_level
            session.unlocks_next_level = session.passed and reached_target
            session.save()
            count += 1
        self.message_user(request, f"{count} session(s) completed and marked.")

    @admin.action(description="⊘ Abandon selected sessions")
    def abandon_session(self, request, queryset):
        """
        Marca as sessões seleccionadas como abandonadas, depois de o
        administrador confirmar; conta para o período de espera.
        """
        page = confirmation_page(
            self, request, queryset,
            title="Abandon selected sessions",
            warning="The selected sessions are marked as abandoned.",
            consequences=[
                "Each learner waits out the one-attempt-a-week period before trying again.",
                "A session that was already completed loses that status, and its result "
                "stops counting as an attempt the learner finished.",
                "Use the technical failure action instead when the fault was ours.",
            ],
        )
        if page is not None:
            return page
        updated = queryset.update(status="abandoned")
        self.message_user(request, f"{updated} session(s) marked as abandoned.")

    @admin.action(description="⚠ Mark as technical failure — does not count towards the cooldown")
    def mark_technical_failure(self, request, queryset):
        """
        Marca as sessões seleccionadas como falha técnica, depois de o
        administrador confirmar.

        Distinta de "abandon_session", que marca "abandoned" e conta para o
        período de espera de uma tentativa por semana. O estado
        "technical_failure" mantém o registo da sessão e liberta de imediato
        uma tentativa nova (selectors/exam/exam.py:exam_recent_session_get).
        """
        page = confirmation_page(
            self, request, queryset,
            title="Mark as technical failure",
            warning="The selected sessions are marked as a technical failure on our side.",
            consequences=[
                "Each learner can start a new attempt straight away.",
                "The session and its scores stay on record.",
                "A session that was already completed loses that status.",
            ],
        )
        if page is not None:
            return page
        updated = queryset.update(status="technical_failure")
        self.message_user(
            request,
            f"{updated} session(s) marked as a technical failure — "
            "they do not count towards the one-attempt-a-week cooldown.",
        )

    def has_add_permission(self, request):
        """Impede criar linhas deste modelo pelo admin."""
        return False


@admin.register(ProgressCheckSession)
class ProgressCheckSessionAdmin(admin.ModelAdmin):
    """Tentativas de Progress Check, com as notas por módulo e o resultado."""

    list_display = [
        "id", "user", "unit", "variant", "status",
        "score_display", "passed", "demo", "client_environment", "started_at",
    ]
    # "demo" marca as tentativas abertas fora de ordem pela feature flag, que
    # não contam para o percurso; filtrar por ela separa-as das tentativas a
    # sério.
    list_filter = [
        "status", "variant", "passed", "demo",
        "client_environment", "client_fullscreen",
    ]
    search_fields = ["user__username", "user__email", "unit__code"]
    readonly_fields = [
        "user", "unit", "variant", "started_at",
        "client_environment", "client_fullscreen",
    ]
    # Os quatro exames por módulo ficam visíveis, como em ExamSessionAdmin, para
    # se poder ver a que ProgressCheckExam concreto a sessão ficou ligada.
    fields = [
        "user", "unit", "variant",
        "status",
        "listening_exam", "reading_use_of_english_exam",
        "writing_exam", "speaking_exam",
        "score", "passed", "feedback",
        "started_at", "completed_at",
    ]
    ordering = ["-started_at"]
    actions = ["mark_passed", "mark_failed", "abandon_session", "mark_technical_failure"]

    def score_display(self, obj):
        """Nota da sessão, a cores, para a listagem."""
        color = "green" if obj.passed else "red"
        # Mesmo motivo do percentage_display acima: o número é formatado antes
        # de entrar no format_html.
        return format_html('<span style="color: {};">{}</span>', color, f"{obj.score:.1f}")
    score_display.short_description = "Score"

    # Reescreve a tentativa e **não** mexe no percurso: avançar a unidade é do
    # progress_update, que a aprovação real chama (services/progress_check/
    # progress_check.py) e que esta acção não chama. Quem quer o percurso
    # avançado usa a acção "Mark current unit as completed" do UserProgress,
    # ou o comando unlock_steps --complete-unit.
    @admin.action(description="✓ Mark as passed (score = 100)")
    def mark_passed(self, request, queryset):
        """
        Marca a tentativa como aprovada, depois de o administrador confirmar.
        Não avança o percurso do aluno.
        """
        page = confirmation_page(
            self, request, queryset,
            title="Mark as passed (score = 100)",
            warning="The score of the selected progress checks is overwritten with 100.",
            consequences=[
                "Only the attempt is rewritten: the score becomes 100 and it counts as passed.",
                "The learner does NOT move on. The unit stays unfinished and the next one "
                "stays locked — use 'Mark current unit as completed' on User progress for that.",
                "Any real score is lost.",
                "Sessions that were abandoned or still running become completed.",
            ],
        )
        if page is not None:
            return page
        updated = queryset.update(
            score=100.0,
            passed=True,
            status="completed",
            completed_at=timezone.now(),
        )
        self.message_user(request, f"{updated} progress check(s) marked as passed.")

    @admin.action(description="✗ Mark as failed (score = 0)")
    def mark_failed(self, request, queryset):
        """
        Marca os Progress Checks seleccionados como reprovados, depois de o
        administrador confirmar.
        """
        page = confirmation_page(
            self, request, queryset,
            title="Mark as failed (score = 0)",
            warning="The score of the selected progress checks is overwritten with 0.",
            consequences=[
                "The learner fails the unit, whatever they actually scored.",
                "Any real score is lost.",
                "The session is left in the failed state, not the completed one.",
            ],
        )
        if page is not None:
            return page
        updated = queryset.update(
            score=0.0,
            passed=False,
            status="failed",
            completed_at=timezone.now(),
        )
        self.message_user(request, f"{updated} progress check(s) marked as failed.")

    # Marca "abandoned", que conta para o período de espera de
    # PROGRESS_CHECK_COOLDOWN_DAYS dias. Para uma falha técnica há a acção
    # abaixo, que não conta.
    @admin.action(description="⊘ Abandon selected sessions")
    def abandon_session(self, request, queryset):
        """
        Marca as sessões seleccionadas como abandonadas, depois de o
        administrador confirmar; conta para o período de espera.
        """
        page = confirmation_page(
            self, request, queryset,
            title="Abandon selected sessions",
            warning="The selected progress check sessions are marked as abandoned.",
            consequences=[
                "Each learner waits out the progress check cooldown before trying again.",
                "A session that was already completed loses that status, and its result "
                "stops counting as an attempt the learner finished.",
                "Use the technical failure action instead when the fault was ours.",
            ],
        )
        if page is not None:
            return page
        updated = queryset.update(status="abandoned")
        self.message_user(request, f"{updated} session(s) marked as abandoned.")

    @admin.action(description="⚠ Mark as technical failure — does not count towards the cooldown")
    def mark_technical_failure(self, request, queryset):
        """
        Marca as sessões seleccionadas como falha técnica, depois de o
        administrador confirmar.

        Equivalente a ExamSessionAdmin.mark_technical_failure: mantém o registo
        da sessão e liberta de imediato uma tentativa nova, sem esperar os
        PROGRESS_CHECK_COOLDOWN_DAYS dias
        (selectors/progress_check/progress_check.py:progress_check_recent_session_get).
        """
        page = confirmation_page(
            self, request, queryset,
            title="Mark as technical failure",
            warning="The selected progress check sessions are marked as a technical failure on our side.",
            consequences=[
                "Each learner can start a new attempt straight away.",
                "The session and its score stay on record.",
                "A session that was already completed loses that status.",
            ],
        )
        if page is not None:
            return page
        updated = queryset.update(status="technical_failure")
        self.message_user(
            request,
            f"{updated} session(s) marked as a technical failure — "
            "they do not count towards the progress check cooldown.",
        )

    def has_add_permission(self, request):
        """Impede criar linhas deste modelo pelo admin."""
        return False


# ─── TOKENS ───────────────────────────────────────────────────────────────────

@admin.register(EmailVerificationToken)
class EmailVerificationTokenAdmin(admin.ModelAdmin):
    """Tokens de verificação de email."""

    # O valor bruto do token não entra na listagem em produção
    # (DEBUG=False): quem o visse podia usar o token de verificação de outro
    # utilizador sem passar pelo link enviado por email. Mostra-se só o
    # booleano "used", que é o que a equipa precisa de saber. Em dev
    # (DEBUG=True) o valor continua visível, para depurar a geração.
    list_filter = ["used"]
    search_fields = ["user__username", "user__email"]
    readonly_fields = ["user", "token", "created_at", "used"]
    ordering = ["-created_at"]

    def get_list_display(self, request):
        """Colunas da listagem, calculadas em tempo de execução."""
        if settings.DEBUG:
            return ["user", "token", "used", "created_at"]
        return ["user", "used", "created_at"]

    def get_fields(self, request, obj=None):
        """Campos do formulário, calculados a partir do objecto em edição."""
        if settings.DEBUG:
            return ["user", "token", "created_at", "used"]
        return ["user", "created_at", "used"]

    def has_add_permission(self, request):
        """Impede criar linhas deste modelo pelo admin."""
        return False


@admin.register(PasswordResetToken)
class PasswordResetTokenAdmin(admin.ModelAdmin):
    """Tokens de reposição de password."""

    # SECURITY: o valor bruto do token faz a reposição da password de qualquer
    # conta sem passar pelo link enviado por email. Fica fora da listagem em
    # produção (DEBUG=False), como em EmailVerificationTokenAdmin.
    list_filter = ["used"]
    search_fields = ["user__username", "user__email"]
    readonly_fields = ["user", "token", "created_at", "used"]
    ordering = ["-created_at"]

    def get_list_display(self, request):
        """Colunas da listagem, calculadas em tempo de execução."""
        if settings.DEBUG:
            return ["user", "token", "used", "created_at"]
        return ["user", "used", "created_at"]

    def get_fields(self, request, obj=None):
        """Campos do formulário, calculados a partir do objecto em edição."""
        if settings.DEBUG:
            return ["user", "token", "created_at", "used"]
        return ["user", "created_at", "used"]

    def has_add_permission(self, request):
        """Impede criar linhas deste modelo pelo admin."""
        return False


# ─── FEATURE FLAGS ─────────────────────────────────────────────────────────────

from datetime import timedelta  # noqa: E402

from .selectors.system.feature_flags import GUARDED_BY_MASTER_SWITCH  # noqa: E402


@admin.register(FeatureFlag)
class FeatureFlagAdmin(admin.ModelAdmin):
    """
    Ver api/models/system/feature_flag.py e api/selectors/system/
    feature_flags.py para o raciocínio completo. Resumo: "enabled" aqui
    é só metade da equação para as flags protegidas — a outra metade é
    a variável de ambiente EXAM_GUARD_TOGGLE_ALLOWED (nunca definida em
    produção real). As linhas dos flags conhecidos são criadas
    automaticamente (get_or_create) na primeira chamada a
    GET /api/feature-flags/ — não precisas de as criar à mão.
    """
    list_display = ["key", "status_badge", "enabled_until", "updated_at"]
    list_filter = ["enabled"]
    readonly_fields = ["updated_at", "danger_note"]
    fields = ["key", "description", "danger_note", "enabled", "enabled_until", "updated_at"]
    actions = ["enable_for_30_min", "enable_for_1_hour", "disable_now"]

    # Flags que só produzem efeito com settings.EXAM_GUARD_TOGGLE_ALLOWED
    # ligado, por mexerem na integridade das avaliações. A lista vem do
    # selector, que é onde a regra vive: mantê-la aqui também deixava as duas
    # cópias divergirem, e deixou.
    _MASTER_SWITCH_KEYS = GUARDED_BY_MASTER_SWITCH

    def status_badge(self, obj):
        """Estado efectivo do flag (ligado, expirado ou desligado), para a listagem."""
        if not obj.is_active():
            # Texto fixo: mark_safe (o Django 6 recusa format_html sem argumentos).
            return mark_safe('<span style="color:#666;">off</span>')
        danger = obj.key in self._MASTER_SWITCH_KEYS
        color = "#b91c1c" if danger else "#15803d"
        return format_html(
            '<strong style="color:{};">● ON{}</strong>',
            color,
            " — affects EVERY user" if danger else "",
        )
    status_badge.short_description = "Status"

    def danger_note(self, obj):
        """Aviso mostrado no formulário quando o flag exige EXAM_GUARD_TOGGLE_ALLOWED."""
        if obj.key not in self._MASTER_SWITCH_KEYS:
            return ""
        allowed = getattr(settings, "EXAM_GUARD_TOGGLE_ALLOWED", False)
        if allowed:
            return mark_safe(
                '<span style="color:#b91c1c; font-weight:bold;">'
                "⚠️ EXAM_GUARD_TOGGLE_ALLOWED=True in this environment — turning "
                "this flag on affects EVERY learner sitting an exam, a placement "
                "test or a progress check right now."
                "</span>"
            )
        return mark_safe(
            '<span style="color:#666;">'
            "EXAM_GUARD_TOGGLE_ALLOWED is not set in this environment, so "
            "turning this flag on here has no effect at all (production "
            "guard). See config/settings/feature_flags.py."
            "</span>"
        )
    danger_note.short_description = "Warning"

    def _enable_for(self, request, queryset, *, minutes: int, label: str):
        """
        Liga os flags seleccionados durante `minutes` minutos, depois de o
        administrador confirmar.

        Returns:
            A página de confirmação enquanto ela for precisa, e None depois de
            o trabalho estar feito — é o que a acção devolve ao admin.
        """
        page = confirmation_page(
            self, request, queryset,
            title=f"Turn on for {label}",
            warning=f"The selected flags are turned on for every user, for the next {label}.",
            consequences=[
                "The change takes effect on the next request, for everyone at once.",
                f"Each flag turns itself off again after {label}.",
                "Read the warning on each flag's own page before confirming.",
            ],
            irreversible=False,
        )
        if page is not None:
            return page
        updated = queryset.update(
            enabled=True, enabled_until=timezone.now() + timedelta(minutes=minutes),
        )
        self.message_user(request, f"{updated} flag(s) turned on for {label}.")
        return None

    @admin.action(description="Turn on for 30 minutes (turns itself off)")
    def enable_for_30_min(self, request, queryset):
        """Liga os flags seleccionados durante 30 minutos."""
        return self._enable_for(request, queryset, minutes=30, label="30 minutes")

    @admin.action(description="Turn on for 1 hour (turns itself off)")
    def enable_for_1_hour(self, request, queryset):
        """Liga os flags seleccionados durante uma hora."""
        return self._enable_for(request, queryset, minutes=60, label="1 hour")

    @admin.action(description="Turn off now")
    def disable_now(self, request, queryset):
        """
        Desliga imediatamente os flags seleccionados, depois de o
        administrador confirmar.
        """
        page = confirmation_page(
            self, request, queryset,
            title="Turn off now",
            warning="The selected flags are turned off for every user.",
            consequences=[
                "The change takes effect on the next request, for everyone at once.",
                "Whatever each flag was letting through stops being let through.",
            ],
            irreversible=False,
        )
        if page is not None:
            return page
        updated = queryset.update(enabled=False, enabled_until=None)
        self.message_user(request, f"{updated} flag(s) turned off.")


# ─── WORD OF THE DAY (histórico, só leitura) ──────────────────────────────────

@admin.register(WordOfTheDayEntry)
class WordOfTheDayEntryAdmin(admin.ModelAdmin):
    """Palavra do dia já escolhida, uma por data, nível e variante."""

    list_display = ["date", "level", "variant", "word", "source", "failed_attempts"]
    list_filter = ["level", "variant", "date", "source"]
    search_fields = ["word"]
    ordering = ["-date"]

    def has_add_permission(self, request):
        """Impede criar linhas deste modelo pelo admin."""
        return False

    def has_change_permission(self, request, obj=None):
        """Impede editar linhas deste modelo pelo admin."""
        return False


# ─── NÃO REGISTADOS ────────────────────────────────────────────────────────────
# - LessonStepSession, VocabularyEntry, AudioRecording, LearningAttempt —
#   dados privados (LearningAttempt: log de tentativas por utilizador,
#   ver models/user/learning.py — mesmo raciocínio de VocabularyEntry)
# - WordBankEntry — gerido via management commands


# ─── DESREGISTAR APPS DE TERCEIROS RUIDOSAS ───────────────────────────────────

try:
    from rest_framework_simplejwt.token_blacklist.models import (
        BlacklistedToken,
        OutstandingToken,
    )
    admin.site.unregister(OutstandingToken)
    admin.site.unregister(BlacklistedToken)
except admin.sites.NotRegistered:
    pass

try:
    from axes.models import AccessFailureLog, AccessLog
    admin.site.unregister(AccessFailureLog)
    admin.site.unregister(AccessLog)
except (admin.sites.NotRegistered, ImportError):
    pass

# O `Site` do django.contrib.sites. A app está em INSTALLED_APPS e o SITE_ID
# está posto, mas nenhum ficheiro do projecto lê um Site, chama
# `get_current_site` ou usa o framework de sites para alguma coisa — é
# `grep -rn "SITE_ID\|contrib.sites\|get_current_site\|Site.objects"` e não
# aparece mais nada além da própria declaração. Registado, era uma linha na
# navegação que leva a um formulário que não muda nada em lado nenhum.
#
# Fica desregistado e não desinstalado: tirar a app de INSTALLED_APPS implica
# uma migração, e a tabela existe na base de dados de quem já correu o
# projecto.
try:
    from django.contrib.sites.models import Site
    admin.site.unregister(Site)
except admin.sites.NotRegistered:
    pass

# O `Group` do django.contrib.auth. O projecto não usa grupos de permissões:
# quem entra no admin é staff ou superuser, e nenhuma linha do código atribui
# ou lê um grupo. Registado, era um formulário que não muda nada.
try:
    from django.contrib.auth.models import Group
    admin.site.unregister(Group)
except admin.sites.NotRegistered:
    pass

# A `AccessAttempt` do django-axes **fica** registada, ao contrário dos dois
# registos acima. É a lista dos bloqueios em vigor (5 falhas, 15 minutos, por
# IP — config/settings/security_headers.py), e apagar a linha é a única forma de
# levantar um bloqueio sem ser pela linha de comandos (`axes_reset`). Entra no
# grupo "System" do NAV_GROUPS, para não cair no "Not grouped yet".


# ─── OS GRUPOS DA NAVEGAÇÃO ───────────────────────────────────────────────────
# O admin do Django agrupa os modelos pela app onde a classe está declarada, o
# que põe os níveis do currículo ao lado dos tokens de email só por partilharem
# um models.py. A navegação agrupa-os pelo trabalho que se vai lá fazer.
#
# A divisão que importa é entre "Lesson content" e "Exercise banks": o que o
# aluno lê numa lição não é o mesmo que os itens com que é avaliado.

# (título do grupo, object_name de cada modelo, pela ordem em que aparecem).
# O object_name é o nome da classe, que não muda com um verbose_name.
NAV_GROUPS = [
    ("Learners & progress", ["User", "UserProfile", "UserProgress"]),
    ("Assessment sessions", ["ExamSession", "ProgressCheckSession"]),
    ("Lesson content", [
        "CurriculumLevel", "CurriculumUnit", "LessonStepContent",
        "WordOfTheDayEntry", "Interest",
    ]),
    ("Exercise banks", [
        "PlacementQuestion", "ExamExercise", "Exam",
        "ProgressCheckExercise", "ProgressCheckExam", "PracticeExercise",
    ]),
    ("System", [
        "FeatureFlag", "EmailVerificationToken", "PasswordResetToken",
        "AccessAttempt",
    ]),
]

# ─── OS CABEÇALHOS DAS PÁGINAS ────────────────────────────────────────────────
# Uma linha por modelo, a dizer o que se faz naquela página. Aparece debaixo do
# título, no cabeçalho que o api/templates/admin/anglobot_pagehead.html desenha,
# e é lida pelo templatetag `anglobot_admin`.
#
# É a mesma informação que a barra lateral não tem espaço para dar: a barra diz
# onde se está, o cabeçalho diz o que se pode fazer ali. A chave é o
# `object_name` do modelo — o nome da classe, que não muda com um verbose_name.
DESCRICOES_DAS_PAGINAS = {
    "User": "Accounts that can sign in. Create a staff account, reset a "
            "password, or deactivate an account.",
    "UserProfile": "What each learner chose and the state of their account: "
                   "variant, native language, interests, avatar, email "
                   "verification and two-factor. Read only.",
    "UserProgress": "Where each learner is: level, current unit and the steps "
                    "already completed.",
    "ExamSession": "Every level exam attempt, with the score of each component. "
                   "The actions on this page overwrite results.",
    "ProgressCheckSession": "Every Progress Check attempt, by unit. The actions "
                            "on this page overwrite results.",
    "CurriculumLevel": "The CEFR levels and the order the roadmap follows.",
    "CurriculumUnit": "The units of each level, in the order the roadmap shows "
                      "them.",
    "LessonStepContent": "The content of each lesson step, per unit and variant.",
    "WordOfTheDayEntry": "The words offered as word of the day, with their "
                         "marks and examples.",
    "Interest": "The interests a learner can pick during onboarding.",
    "PlacementQuestion": "The item bank of the adaptive placement test.",
    "ExamExercise": "The exercises of the level exam, by level, variant and "
                    "module.",
    "Exam": "The level exam papers a session draws its exercises from.",
    "ProgressCheckExercise": "The exercises of the Progress Check, by unit and "
                             "module.",
    "ProgressCheckExam": "The Progress Check papers a session draws its "
                         "exercises from.",
    "PracticeExercise": "The Practice bank, by skill, unit and variant.",
    "FeatureFlag": "Switches that change what learners can do. The ones that "
                   "touch assessment integrity only take effect where "
                   "EXAM_GUARD_TOGGLE_ALLOWED is set.",
    "EmailVerificationToken": "A record of the confirmation links sent, and "
                              "whether they were used. Read only.",
    "PasswordResetToken": "A record of the password reset links sent, and "
                          "whether they were used. Read only.",
    "AccessAttempt": "The sign-in lockouts in force — five failures, fifteen "
                     "minutes, by IP. Deleting a row lifts a lockout.",
}

# As páginas que não pertencem a um modelo. (legenda do grupo, título, linha).
PAGINAS_PROPRIAS = {
    "index": ("AngloBot admin", "Overview",
              "Where to start, and what has been changed recently."),
    "password_change": ("Your account", "Change password",
                        "Change the password of the account you are signed in "
                        "with."),
    "admin-analytics": ("System dashboard", "Analytics",
                        "Aggregated figures for the whole system, staff only. "
                        "Read only, and recomputed each time the page opens."),
}


# Onde vai parar um modelo registado que não esteja em NAV_GROUPS. Existe para
# um modelo novo aparecer na navegação em vez de desaparecer dela em silêncio.
NAV_FALLBACK = "Not grouped yet"


def grouped_app_list(site, request, app_label=None):
    """
    A lista de "apps" que a navegação desenha: os grupos de NAV_GROUPS em vez
    das apps do Django.

    Com `app_label` preenchido devolve o que o Django devolvia: é a página
    /admin/<app>/, que continua a ser por app e não por grupo.

    Cada grupo é um dicionário com a forma de uma app, mas **sem `app_url`**:
    o app_list.html do Django desenha a legenda de cada bloco como
    `<a href="{{ app.app_url }}">`, e um grupo não tem página própria — um URL
    inventado aqui daria 404 no cabeçalho de cada secção. O template da
    navegação desenha a legenda como texto.

    Cada grupo leva também um `has_current`: é o grupo onde está a página que
    se está a ver. A navegação usa-o para abrir esse grupo e deixar os outros
    fechados — com 20 modelos em 5 grupos, a lista aberta de uma vez era mais
    alta do que a janela.

    Returns:
        A lista dos grupos que têm pelo menos um modelo visível a este
        utilizador. Um grupo cujos modelos ele não possa ver não aparece.
    """
    if app_label:
        return admin.AdminSite.get_app_list(site, request, app_label)

    def contem_a_pagina(modelos) -> bool:
        """True quando o caminho pedido está dentro de um dos modelos do grupo."""
        # `startswith` e não igualdade: o caminho de uma página de edição é o
        # do changelist mais o id (…/examsession/3/change/), e é no grupo da
        # ExamSession que essa página está.
        return any(
            modelo["admin_url"] and request.path.startswith(modelo["admin_url"])
            for modelo in modelos
        )

    # Todos os modelos visíveis, de todas as apps, pelo object_name.
    por_nome = {}
    for app in admin.AdminSite.get_app_list(site, request):
        for model in app["models"]:
            por_nome[model["object_name"]] = model

    grupos = []
    arrumados = set()
    for titulo, nomes in NAV_GROUPS:
        modelos = [por_nome[nome] for nome in nomes if nome in por_nome]
        arrumados.update(nomes)
        if modelos:
            grupos.append({
                "name": titulo,
                "app_label": titulo.lower().replace(" ", "-").replace("&", "and"),
                "has_module_perms": True,
                "models": modelos,
                "has_current": contem_a_pagina(modelos),
            })

    sobras = [modelo for nome, modelo in por_nome.items() if nome not in arrumados]
    if sobras:
        grupos.append({
            "name": NAV_FALLBACK,
            "app_label": "not-grouped-yet",
            "has_module_perms": True,
            "models": sobras,
            "has_current": contem_a_pagina(sobras),
        })
    return grupos


# O método é substituído na instância e não por uma subclasse de AdminSite:
# trocar o admin.site obrigava a declarar um default_site no apps.py e a mexer
# em tudo o que importa `admin.site`. Assim, o que muda é uma função.
admin.site.get_app_list = types.MethodType(grouped_app_list, admin.site)


# ─── PAINEL PRINCIPAL ─────────────────────────────────────────────────────────
# Atalhos por cima da lista das apps
# (api/templates/admin/anglobot_index.html).
admin.site.index_template = "admin/anglobot_index.html"


# ─── AS SECÇÕES DO ANALYTICS ──────────────────────────────────────────────────
# O /admin/analytics/ é uma página só, com onze secções ancoradas. Na
# navegação é um grupo como os outros, e cada secção é um destino — a mesma
# forma dos grupos de modelos, em vez do cartão de destaque que estava no
# índice.
#
# A âncora de cada entrada é o `id` da <section> em
# api/templates/analytics/dashboard.html; o rótulo é o nome curto da secção na
# navegação, que em quatro delas é mais curto do que o <h2> da página. Mudar
# uma secção nesse ficheiro obriga a mudar a linha correspondente aqui.
ANALYTICS_SECTIONS = [
    ("users", "Learners"),
    ("funnel", "Funnel"),
    ("study", "Study"),
    ("lessons", "Lessons"),
    ("practice", "Practice"),
    ("exam", "Level exam"),
    ("abandonment", "Drop-offs"),
    ("progress", "Progress Check"),
    ("placement", "Placement"),
    ("content", "Content"),
    ("moderation", "Moderation"),
]


def analytics_sections(request):
    """
    As secções do Analytics para a barra lateral.

    Devolve uma lista vazia se a rota não existir, para a barra lateral não
    rebentar num ambiente onde a view esteja desligada.
    """
    try:
        base = reverse("admin-analytics")
    except NoReverseMatch:
        return []
    return [{"url": f"{base}#{ancora}", "label": rotulo}
            for ancora, rotulo in ANALYTICS_SECTIONS]


def each_context_with_analytics(site, request):
    """
    O contexto que o admin dá a todas as suas páginas, mais o Analytics.

    A barra lateral desenha o Analytics como um grupo com subníveis, ao lado
    dos grupos de modelos, e precisa das secções e do endereço da página em
    qualquer página do admin — não só no índice.

    Substitui-se o método na instância, como o `get_app_list` logo acima e
    pelo mesmo motivo: trocar o `admin.site` por uma subclasse obrigava a
    declarar um `default_site` no apps.py e a mexer em tudo o que importa
    `admin.site`.
    """
    context = admin.AdminSite.each_context(site, request)
    context["analytics_sections"] = analytics_sections(request)
    try:
        context["analytics_url"] = reverse("admin-analytics")
    except NoReverseMatch:
        context["analytics_url"] = ""
    return context


admin.site.each_context = types.MethodType(each_context_with_analytics, admin.site)

# Cabeçalho, separador do browser e título do índice.
admin.site.site_header = "AngloBot admin"
admin.site.site_title = "AngloBot admin"
admin.site.index_title = "Overview"
