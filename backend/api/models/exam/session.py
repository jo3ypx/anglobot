"""
api/models/exam/session.py

Sessão do exame de nível e a escala de pontuação que lhe corresponde.

Contém:
- LEVEL_ORDER, LEVEL_SCALE_WINDOWS e SCALE_FLOOR_OFFSET: a escala adaptada;
- to_cambridge_scale(): percentagem obtida → pontuação na escala;
- determine_certified_level(): que nível o resultado certifica;
- ExamSession: o registo de uma tentativa, com as notas por componente, o
  feedback, o estado e o resultado final.

A sessão do Progress Check está em models/progress_check/session.py, em tabela
própria e sem código partilhado com esta.
"""
from django.conf import settings
from django.db import models

from ..base import CreatedAtModel
from ..curriculum.curriculum import CurriculumLevel
from .level_exam import Exam


# Ordem dos níveis CEFR, usada para descer um nível na certificação e para
# encontrar o nível seguinte no currículo.
LEVEL_ORDER = ["A1", "A2", "B1", "B2", "C1", "C2"]

# Janela de pontuação de cada nível: (mínimo, máximo). Os valores seguem os
# intervalos publicados da Cambridge English Scale por exame (A2 Key 100-150,
# B1 Preliminary 120-170, B2 First 140-190, C1 Advanced 160-210, C2 Proficiency
# 180-230), com a janela do A1 estendida para baixo pelo mesmo padrão: cada
# nível sobe 20 pontos, com janelas de 50 e sobreposição de 30 com o vizinho.
#
# Dentro da janela do nível tentado, os primeiros 20 pontos correspondem ao
# nível anterior e os restantes ao nível tentado — é daqui que sai o limiar de
# aprovação, que não é definido em nenhum outro sítio.
#
# Esta é a única tabela a alterar para mudar a escala: to_cambridge_scale() e
# determine_certified_level() derivam tudo daqui.
LEVEL_SCALE_WINDOWS: dict[str, tuple[int, int]] = {
    "A1": (80, 130),
    "A2": (100, 150),
    "B1": (120, 170),
    "B2": (140, 190),
    "C1": (160, 210),
    "C2": (180, 230),
}

# Quantos pontos abaixo do início da janela corresponde a 0%: é a margem que
# permite um resultado ficar abaixo da janela e não certificar nível nenhum.
SCALE_FLOOR_OFFSET = 40


def to_cambridge_scale(level: str, percentage: float) -> int:
    """
    Converte a percentagem obtida na pontuação da escala adaptada.

    O mapeamento é linear dentro da janela do nível: 0% corresponde a
    (mínimo da janela - SCALE_FLOOR_OFFSET) e 100% ao máximo da janela.

    Args:
        level: o nível tentado (ExamSession.level), não o certificado — é o
            exame feito que define a janela.
        percentage: a percentagem obtida, de 0 a 100.

    Returns:
        A pontuação na escala, arredondada ao inteiro.
    """
    if level not in LEVEL_SCALE_WINDOWS:
        # Nível fora da tabela: mapeamento linear sobre a escala completa, do
        # mínimo do A1 ao máximo do C2, em vez de KeyError.
        lo, hi = LEVEL_SCALE_WINDOWS["A1"][0], LEVEL_SCALE_WINDOWS["C2"][1]
        return round(lo + (percentage / 100) * (hi - lo))

    # lo, hi: limites da janela do nível tentado.
    lo, hi = LEVEL_SCALE_WINDOWS[level]
    # floor: pontuação correspondente a 0%.
    floor = lo - SCALE_FLOOR_OFFSET
    return round(floor + (percentage / 100) * (hi - floor))


def determine_certified_level(attempted_level: str, percentage: float) -> tuple[str | None, bool]:
    """
    Decide que nível o resultado certifica.

    A decisão usa a pontuação da escala (to_cambridge_scale) e a janela do
    nível tentado:
    - pontuação a partir de (mínimo da janela + 20): certifica o nível tentado;
    - pontuação entre o mínimo da janela e esse valor: certifica o nível
      imediatamente anterior, e só esse — a descida nunca é de mais de um nível;
    - pontuação abaixo da janela: não certifica nenhum nível;
    - no A1, que não tem nível anterior, abaixo do limiar não certifica nada.

    Args:
        attempted_level: o nível do exame realizado.
        percentage: a percentagem final obtida.

    Returns:
        (nível certificado ou None, True se foi atingido o nível tentado).
        Para um nível fora de LEVEL_ORDER, aplica um limiar fixo de 75%.
    """
    if attempted_level not in LEVEL_ORDER:
        return (attempted_level, True) if percentage >= 75.0 else (None, False)

    # lo: início da janela do nível tentado.
    lo, _hi = LEVEL_SCALE_WINDOWS[attempted_level]
    # scale_score: pontuação do resultado na escala adaptada.
    scale_score = to_cambridge_scale(attempted_level, percentage)
    # idx: posição do nível tentado em LEVEL_ORDER.
    idx = LEVEL_ORDER.index(attempted_level)

    if scale_score >= lo + 20:
        return attempted_level, True

    if scale_score >= lo and idx > 0:
        return LEVEL_ORDER[idx - 1], False

    return None, False



class ExamSession(CreatedAtModel):
    """
    Tentativa de exame de nível de um aluno.

    Os exercícios estão organizados em quatro módulos (Reading & Use of
    English, Writing, Listening, Speaking), cada um gerado como um Exam
    próprio por ExamManager.generate() e ligado por chave estrangeira.

    A pontuação distingue cinco componentes: Reading e Use of English têm nota
    separada, apesar de virem do mesmo módulo e do mesmo Exam.
    """

    # Estados possíveis da sessão.
    STATUS_CHOICES = [
        ("in_progress", "In Progress"),
        ("completed", "Completed"),
        ("abandoned", "Abandoned"),
        # Marcado de duas maneiras: pelo próprio serviço, quando a correcção
        # automática do Writing ou do Speaking não está disponível
        # (services/exam/exam.py:_assessment_technical_failure), e pela acção
        # de admin "mark_technical_failure". Mantém o registo da sessão e é o
        # único estado que não conta para o período de espera de uma tentativa
        # por semana (selectors/exam/exam.py:exam_recent_session_get).
        ("technical_failure", "Technical Failure"),
    ]

    # Aluno a quem a sessão pertence.
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="exam_sessions",
    )
    # Variante de inglês do exame.
    variant = models.CharField(max_length=10, default="UK")
    # Nível do exame realizado; não muda com o resultado.
    level = models.CharField(max_length=10)
    # Nível do currículo correspondente, quando existe.
    curriculum_level = models.ForeignKey(
        CurriculumLevel,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name="exam_sessions",
    )
    # Estado actual da sessão (STATUS_CHOICES).
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="in_progress")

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

    # True nas sessões abertas por a flag "level_exam_unlocked" ter dado acesso
    # ao exame com unidades do nível por fazer. Uma sessão aberta com a flag
    # ligada num nível já completo não é marcada como demonstração. Mesma regra
    # do ProgressCheckSession.demo.
    demo = models.BooleanField(default=False)

    # Exames gerados para cada módulo; SET_NULL para apagar um Exam não apagar
    # o histórico da sessão.
    reading_use_of_english_exam = models.ForeignKey(
        Exam, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="reading_use_of_english_sessions",
    )
    writing_exam = models.ForeignKey(
        Exam, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="writing_sessions",
    )
    listening_exam = models.ForeignKey(
        Exam, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="listening_sessions",
    )
    speaking_exam = models.ForeignKey(
        Exam, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="speaking_sessions",
    )

    # Notas por componente, em percentagem (0 a 100) e a NULL enquanto o
    # componente não for avaliado. Reading e Use of English são notas separadas;
    # que exercício conta para qual está em
    # services/exam/exam.py (READING_EXERCISE_TYPES e
    # USE_OF_ENGLISH_EXERCISE_TYPES).
    reading_score = models.FloatField(null=True, blank=True)
    use_of_english_score = models.FloatField(null=True, blank=True)
    writing_score = models.FloatField(null=True, blank=True)
    listening_score = models.FloatField(null=True, blank=True)
    speaking_score = models.FloatField(null=True, blank=True)

    # Nível efectivamente certificado (determine_certified_level): pode ser o
    # nível tentado, o imediatamente anterior, ou NULL se não foi atingido
    # nenhum.
    certified_level = models.CharField(max_length=10, blank=True, null=True)

    # Feedback por módulo, um dicionário por componente, escrito por
    # evaluate_module_pattern_feedback (services/ai/engines/pattern_feedback.py):
    # padrões temáticos de erro, não a correcção pergunta a pergunta.
    writing_feedback = models.JSONField(default=dict, blank=True)
    speaking_feedback = models.JSONField(default=dict, blank=True)
    listening_feedback = models.JSONField(default=dict, blank=True)
    reading_feedback = models.JSONField(default=dict, blank=True)
    use_of_english_feedback = models.JSONField(default=dict, blank=True)
    # Transcrição das respostas orais do módulo de Speaking.
    speaking_transcript = models.TextField(blank=True, null=True)

    # True se o aluno declarou ter microfone disponível.
    mic_available = models.BooleanField(default=False)
    # True se o exame foi aprovado no nível tentado.
    passed = models.BooleanField(default=False)
    # True se o resultado desbloqueia o nível seguinte do roadmap.
    unlocks_next_level = models.BooleanField(default=False)

    # Motivo do abandono, quando o estado é "abandoned".
    abandoned_reason = models.CharField(max_length=50, blank=True, null=True)

    # Estado de progresso dentro da sessão, gravado à medida que o aluno avança.
    current_module = models.CharField(max_length=30, default="listening")
    current_exercise = models.IntegerField(default=0)
    module_started_at = models.DateTimeField(null=True, blank=True)
    partial_answers = models.JSONField(default=dict, blank=True)

    # Data de conclusão; NULL enquanto a sessão não termina.
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        """Ordenação da mais recente para a mais antiga, limites das notas e índices de consulta."""

        ordering = ["-created_at"]
        constraints = [
            # As cinco notas são calculadas como certas/total × 100 em
            # services/exam/exam.py:exam_score_module e ficam sempre em [0, 100];
            # estas constraints garantem o intervalo ao nível da base de dados.
            # NULL continua permitido, para componentes ainda não avaliados.
            models.CheckConstraint(
                condition=(
                    models.Q(reading_score__isnull=True)
                    | (models.Q(reading_score__gte=0) & models.Q(reading_score__lte=100))
                ),
                name="examsession_reading_score_between_0_and_100",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(use_of_english_score__isnull=True)
                    | (models.Q(use_of_english_score__gte=0) & models.Q(use_of_english_score__lte=100))
                ),
                name="examsession_use_of_english_score_between_0_and_100",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(writing_score__isnull=True)
                    | (models.Q(writing_score__gte=0) & models.Q(writing_score__lte=100))
                ),
                name="examsession_writing_score_between_0_and_100",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(listening_score__isnull=True)
                    | (models.Q(listening_score__gte=0) & models.Q(listening_score__lte=100))
                ),
                name="examsession_listening_score_between_0_and_100",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(speaking_score__isnull=True)
                    | (models.Q(speaking_score__gte=0) & models.Q(speaking_score__lte=100))
                ),
                name="examsession_speaking_score_between_0_and_100",
            ),
        ]
        indexes = [
            models.Index(fields=["user", "level"]),
            models.Index(fields=["status"]),
        ]
        verbose_name = "Exam Session"
        verbose_name_plural = "Exam Sessions"

    def component_scores(self) -> dict:
        """
        Notas dos cinco componentes, por nome.

        Returns:
            {"reading", "use_of_english", "writing", "listening", "speaking"},
            cada um com a percentagem do componente ou None se ainda não tiver
            sido avaliado.
        """
        return {
            "reading": self.reading_score,
            "use_of_english": self.use_of_english_score,
            "writing": self.writing_score,
            "listening": self.listening_score,
            "speaking": self.speaking_score,
        }

    def is_fully_scored(self) -> bool:
        """
        True quando todos os componentes exigidos por este nível já têm nota.

        Nos níveis A1, A2 e B1 são quatro (Reading, Writing, Listening,
        Speaking); de B2 para cima é acrescentado o Use of English. Usado por
        exam_complete antes de calcular o resultado final.

        A lista de níveis de quatro componentes é a mesma de
        READING_NO_SEPARATE_USE_OF_ENGLISH_LEVELS
        (services/exam/exam.py), que decide onde use_of_english_score fica a
        NULL; as duas têm de ser alteradas em conjunto.
        """
        scores = self.component_scores()
        if self.level in ("A1", "A2", "B1"):
            required = ("reading", "writing", "listening", "speaking")
        else:
            required = ("reading", "use_of_english", "writing", "listening", "speaking")
        return all(scores.get(k) is not None for k in required)

    def percentage(self) -> float:
        """
        Percentagem final da sessão, ponderada conforme o nível.

        Pesos:
          - A1 e A2: Reading e Writing contam como um só componente (50%),
            Listening 25%, Speaking 25%;
          - B1: Reading, Writing, Listening e Speaking, 25% cada;
          - B2 a C2 (e níveis fora da lista): os cinco componentes, 20% cada.

        Componentes ainda sem nota são excluídos e os pesos restantes
        redistribuídos; nenhum componente por avaliar conta como zero. Sem
        nenhuma nota, devolve 0.0.

        Os níveis sem Use of English são os mesmos de
        READING_NO_SEPARATE_USE_OF_ENGLISH_LEVELS (services/exam/exam.py); as
        duas listas têm de ser alteradas em conjunto.
        """
        scores = self.component_scores()
        reading = scores.get("reading")
        writing = scores.get("writing")
        listening = scores.get("listening")
        speaking = scores.get("speaking")

        if self.level in ("A1", "A2"):
            # parts: pares (nota, peso) dos componentes já avaliados.
            parts: list[tuple[float, float]] = []
            # rw_scores: as notas de Reading e Writing que existirem; a média
            # das duas é o componente conjunto que vale 50%.
            rw_scores = [s for s in (reading, writing) if s is not None]
            if rw_scores:
                parts.append((sum(rw_scores) / len(rw_scores), 0.5))
            if listening is not None:
                parts.append((listening, 0.25))
            if speaking is not None:
                parts.append((speaking, 0.25))
            if not parts:
                return 0.0
            total_weight = sum(w for _, w in parts)
            return round(sum(s * w for s, w in parts) / total_weight, 1)

        if self.level == "B1":
            vals = [v for v in (reading, writing, listening, speaking) if v is not None]
            if not vals:
                return 0.0
            return round(sum(vals) / len(vals), 1)

        # B2 a C2 e níveis fora da lista: média simples dos componentes com
        # nota, o que equivale a 20% cada quando estão os cinco.
        vals = [v for v in scores.values() if v is not None]
        if not vals:
            return 0.0
        return round(sum(vals) / len(vals), 1)

    def __str__(self):
        """Identificação da linha no admin: id do aluno e nível do exame."""
        return f"{self.user_id} — {self.level}"
