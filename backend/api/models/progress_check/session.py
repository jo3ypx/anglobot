"""
api/models/progress_check/session.py

Sessão de Progress Check: a tentativa de um aluno no teste de fim de unidade,
com os exames gerados por módulo, as notas e o feedback de cada um, o resultado
ponderado e o estado.

Estrutura paralela à de ExamSession (models/exam/session.py), mas em tabela
própria e sem código partilhado: aqui a sessão pertence a uma CurriculumUnit, e
Reading e Use of English são um só módulo, sem a separação em duas notas que o
exame de nível faz.

Os pesos de cada módulo e o limiar de aprovação estão em
selectors/progress_check/progress_check.py (PROGRESS_CHECK_MODULE_WEIGHTS,
PROGRESS_CHECK_MODULE_WEIGHTS_OVERRIDES e PROGRESS_CHECK_PASS_THRESHOLD).
"""
from django.conf import settings
from django.db import models

from ..curriculum.curriculum import CurriculumUnit


class ProgressCheckSession(models.Model):
    """Tentativa de Progress Check de um aluno numa unidade e variante."""

    # Estados possíveis da sessão.
    STATUS_CHOICES = [
        ("in_progress", "In Progress"), ("completed", "Completed"),
        ("abandoned", "Abandoned"), ("failed", "Failed"),
        # Marcado de duas maneiras: pelo próprio serviço, quando a correcção
        # automática não está disponível
        # (services/progress_check/progress_check.py:_assessment_technical_failure),
        # e pela acção de admin "mark_technical_failure". Ao contrário
        # de "abandoned", não conta para o período de espera
        # (selectors/progress_check/progress_check.py:progress_check_recent_session_get).
        ("technical_failure", "Technical Failure"),
    ]

    # Aluno a quem a sessão pertence.
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="progress_check_sessions",
    )
    # Unidade a que o Progress Check pertence.
    unit = models.ForeignKey(
        CurriculumUnit,
        on_delete=models.CASCADE,
        related_name="progress_check_sessions",
    )
    # Variante de inglês da sessão.
    variant = models.CharField(max_length=10, default="UK")

    # Conjuntos de exercícios sorteados para cada módulo, gerados por
    # ProgressCheckExamManager.generate(). SET_NULL para apagar um
    # ProgressCheckExam não apagar o histórico da sessão. Reading e Use of
    # English partilham um único campo, ao contrário do exame de nível.
    listening_exam = models.ForeignKey(
        "ProgressCheckExam", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="listening_sessions",
    )
    reading_use_of_english_exam = models.ForeignKey(
        "ProgressCheckExam", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="reading_use_of_english_sessions",
    )
    writing_exam = models.ForeignKey(
        "ProgressCheckExam", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="writing_sessions",
    )
    speaking_exam = models.ForeignKey(
        "ProgressCheckExam", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="speaking_sessions",
    )

    # Nota e feedback de cada módulo. A nota é uma percentagem em [0, 100]
    # (garantido pelas constraints em Meta) e fica a NULL enquanto o módulo não
    # for avaliado. Os pesos com que estas notas entram em `score` estão em
    # selectors/progress_check/progress_check.py.
    listening_score = models.FloatField(null=True, blank=True)
    listening_feedback = models.JSONField(default=dict, blank=True)
    reading_use_of_english_score = models.FloatField(null=True, blank=True)
    reading_use_of_english_feedback = models.JSONField(default=dict, blank=True)
    writing_score = models.FloatField(null=True, blank=True)
    writing_feedback = models.JSONField(default=dict, blank=True)
    speaking_score = models.FloatField(null=True, blank=True)
    speaking_feedback = models.JSONField(default=dict, blank=True)

    # Nota final ponderada dos quatro módulos, escrita por
    # progress_check_complete (services/progress_check/progress_check.py).
    score = models.FloatField(default=0)
    # True se `score` atingiu PROGRESS_CHECK_PASS_THRESHOLD.
    passed = models.BooleanField(default=False)
    # Feedback global da sessão, montado no fim.
    feedback = models.JSONField(default=dict, blank=True)
    # Estado actual da sessão (STATUS_CHOICES).
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="in_progress")
    # Motivo do abandono, quando o estado é "abandoned".
    abandoned_reason = models.CharField(max_length=50, blank=True, null=True)
    # Data de início, preenchida na criação.
    started_at = models.DateTimeField(auto_now_add=True)
    # Data de conclusão; NULL enquanto a sessão não termina.
    completed_at = models.DateTimeField(null=True, blank=True)

    # True nas sessões abertas por a flag "progress_check_unlocked" ter dado
    # acesso a uma unidade que ainda não estava disponível no percurso do
    # aluno. Uma sessão aberta com a flag ligada numa unidade já disponível não
    # é marcada como demonstração.
    demo = models.BooleanField(default=False)

    # Ambiente do browser declarado pelo cliente no arranque ("desktop",
    # "mobile-pwa", "mobile-browser"), e se ele tinha a Fullscreen API.
    #
    # Registo, não protecção: o cliente escolhe o que envia e o servidor não
    # tem como o verificar — PWA instalada ou separador só se distinguem dentro
    # do browser. Serve para saber que tentativas correram sem a metade do
    # useAssessmentGuard que depende do ecrã inteiro (no iPhone não existe
    # Fullscreen API, com ou sem a app instalada). Vazio nas sessões anteriores
    # a este campo e nas que não o declararem.
    client_environment = models.CharField(max_length=20, blank=True, default="")
    # True se o browser do arranque sabia pôr um elemento em ecrã inteiro.
    client_fullscreen = models.BooleanField(null=True, blank=True, default=None)

    # Estado de progresso dentro da sessão, gravado à medida que o aluno avança.
    current_module = models.CharField(max_length=30, default="listening")
    current_exercise = models.IntegerField(default=0)
    module_started_at = models.DateTimeField(null=True, blank=True)
    partial_answers = models.JSONField(default=dict, blank=True)

    class Meta:
        """Ordenação da mais recente para a mais antiga, limites das notas e índices de consulta."""

        ordering = ["-started_at"]
        constraints = [
            models.CheckConstraint(
                # Nota final e notas por módulo limitadas a [0, 100] ao nível
                # da base de dados, qualquer que seja o caminho que as escreva.
                condition=models.Q(score__gte=0) & models.Q(score__lte=100),
                name="progresscheck_score_between_0_and_100",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(listening_score__isnull=True)
                    | (models.Q(listening_score__gte=0) & models.Q(listening_score__lte=100))
                ),
                name="progresscheck_listening_score_between_0_and_100",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(reading_use_of_english_score__isnull=True)
                    | (models.Q(reading_use_of_english_score__gte=0)
                       & models.Q(reading_use_of_english_score__lte=100))
                ),
                name="progresscheck_reading_score_between_0_and_100",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(writing_score__isnull=True)
                    | (models.Q(writing_score__gte=0) & models.Q(writing_score__lte=100))
                ),
                name="progresscheck_writing_score_between_0_and_100",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(speaking_score__isnull=True)
                    | (models.Q(speaking_score__gte=0) & models.Q(speaking_score__lte=100))
                ),
                name="progresscheck_speaking_score_between_0_and_100",
            ),
        ]
        indexes = [
            models.Index(fields=["user", "unit"]),
            models.Index(fields=["status"]),
        ]
        verbose_name = "Progress Check Session"
        verbose_name_plural = "Progress Check Sessions"

    def __str__(self):
        """Identificação da linha no admin: id do aluno e código da unidade."""
        return f"{self.user_id} — {self.unit.code}"

