"""
api/models/progress_check/progress_check_exam.py — ProgressCheckExercise, ProgressCheckExam

Banco de exercícios do Progress Check (o teste de fim de unidade) e conjunto de
exercícios sorteado para cada módulo de uma sessão.

Segue a organização de level_exam.py (ExamExercise, Exam, ExamManager), mas em
tabelas próprias e sem herança nem imports cruzados: o exercício do Progress
Check pertence a uma CurriculumUnit, enquanto o do exame final pertence a um
nível. Na mesma tabela, as chaves naturais dos dois colidiriam (por exemplo,
A1/us/listening/exercise_1/option_1 existe nos dois bancos) e o sorteio do exame
final não teria forma de excluir os exercícios do Progress Check.

O conteúdo é importado de ficheiros de texto por
management/commands/load_progress_check_exercises.py, que decide o
exercise_type de cada parte e o parser que produz `content`.
"""
from __future__ import annotations

from django.db import models

from ...core.option_rotation import pick_option
from ..base import BaseModel, CreatedAtModel
from ..curriculum.curriculum import CurriculumUnit


# ─── EXERCISE ─────────────────────────────────────────────────────────────────

class ProgressCheckExercise(BaseModel):
    """
    Exercício do banco do Progress Check, importado por
    load_progress_check_exercises.

    Correspondência com os ficheiros de origem:
        "Exercise N" → campo `part`
        "Option N"   → campo `number` (as alternativas sorteadas por sessão)

    Caminho dos ficheiros:
        progress_check/<NÍVEL>/<variante>/unit_<N>/<módulo>/
            exercise_<part>/option_<number>/option_<number>.txt
            (com option_<number>.png ou .mp3 na mesma pasta, quando aplicável)
    """

    # Módulos do Progress Check aceites no campo `module`.
    MODULE_CHOICES = [
        ("listening", "Listening"),
        ("reading_use_of_english", "Reading & Use of English"),
        ("writing", "Writing"),
        ("speaking", "Speaking"),
    ]

    # Forma do exercício (não o tema). Cada tipo tem um parser em
    # load_progress_check_exercises.py (PARSERS), que documenta a forma de
    # `content`, e um componente no frontend (pickProgressCheckExerciseComponent).
    EXERCISE_TYPE_CHOICES = [
        # Speaking
        # Perguntas pessoais (parte A) e descrição de uma imagem (parte B).
        ("interview_and_picture_discussion", "Interview + Picture Discussion (composite, Progress Check)"),
        # C1: discussão aberta (parte A) e conselho a partir de um perfil (parte B), sem imagem.
        ("discussion_and_advice", "Discussion + Advice (composite, Progress Check)"),
        # C2: especular sobre fotografias (parte A) e avaliá-las e sugerir alternativas (parte B).
        ("photo_discussion_task", "Photo Discussion — speculate/evaluate/suggest (Progress Check)"),
        # Listening
        # Escolha múltipla sobre um áudio; mesma forma de conteúdo do tipo homónimo do exame.
        ("multiple_choice_long", "Multiple Choice — Long Text (Progress Check)"),
        # Extractos independentes, cada um com o seu áudio e 3 opções.
        ("multiple_choice_short_extracts", "Multiple Choice — Short Extracts (Progress Check)"),
        # Afirmações verdadeiras a marcar (parte A) e palavra certa por frase (parte B).
        ("checklist_and_word_choice", "Checklist + Word Choice (composite, Progress Check)"),
        # C2: completar frases com uma palavra ou expressão curta a partir do áudio.
        ("sentence_completion", "Sentence Completion (Progress Check)"),
        # Reading & Use of English
        # Associar títulos a parágrafos de um único texto.
        ("paragraph_matching", "Paragraph Matching — legendas a parágrafos (Progress Check)"),
        # Reescrever uma frase mantendo o sentido, com lista de respostas aceites.
        ("key_word_transformation", "Key Word Transformation (Progress Check)"),
        # Perguntas de escolha múltipla sobre um texto.
        ("multiple_choice_reading", "Multiple Choice Reading (Progress Check)"),
        # Frases soltas com uma lacuna e opções A/B/C.
        ("grammar_multiple_choice", "Grammar — Multiple Choice, frases soltas (Progress Check)"),
        # Palavra em falta com a primeira letra dada.
        ("letter_completion", "Letter Completion — vocabulário com 1ª letra dada (Progress Check)"),
        # Writing
        # Corrigir frases (maiúsculas, pontuação, gramática); resposta exacta,
        # com alternativas aceites.
        ("sentence_mechanics", "Sentence Mechanics — capitalização/pontuação (Progress Check)"),
        # Reescrever frases segundo a instrução; resposta livre, avaliada frase a
        # frase pelo LLM.
        ("sentence_rewrite", "Sentence Rewrite — reescrita avaliada pelo LLM (Progress Check)"),
        # Texto livre com os tópicos que tem de incluir.
        ("guided_personal_writing", "Guided Personal Writing (Progress Check)"),
        # Texto livre sem tópicos de conteúdo (C1/C2); mesmo parser que o anterior.
        ("personal_writing", "Personal Writing — sem scaffolding (Progress Check)"),
        # B1: responder a uma mensagem recebida (`source` preenchido).
        ("message_reply", "Message Reply — responder a uma mensagem recebida (Progress Check)"),
    ]

    # Unidade a que o exercício pertence.
    unit = models.ForeignKey(
        CurriculumUnit,
        on_delete=models.CASCADE,
        related_name="progress_check_exercises",
    )
    # Variante de inglês a que o exercício pertence.
    variant = models.CharField(
        max_length=10,
        default="UK",
        db_index=True,
        help_text="English variant (UK / US).",
    )
    # Módulo do Progress Check (MODULE_CHOICES).
    module = models.CharField(
        max_length=30,
        choices=MODULE_CHOICES,
        db_index=True,
    )
    # Número do exercício dentro do módulo.
    part = models.PositiveSmallIntegerField(
        help_text="Exercise number (AngloBot 'Exercise N')",
    )
    # Número da opção dentro do exercício: as alternativas entre as quais o
    # ProgressCheckExamManager sorteia.
    number = models.PositiveSmallIntegerField(
        help_text="Option number within this exercise (1=option_1, 2=option_2, …)",
    )
    # Forma do exercício (EXERCISE_TYPE_CHOICES).
    exercise_type = models.CharField(
        max_length=40,
        choices=EXERCISE_TYPE_CHOICES,
    )
    # Enunciado apresentado ao aluno, adaptado ao formato de conversa.
    instructions = models.TextField(
        blank=True,
        help_text="Instruções adaptadas para chat — não texto de exame em papel.",
    )
    # Conteúdo do exercício, incluindo as respostas; a forma depende de
    # exercise_type e está descrita no parser respectivo.
    content = models.JSONField(
        default=dict,
        help_text=(
            "Conteúdo do exercício. Estrutura por exercise_type — ver "
            "docstring do ExamExercise (level_exam.py) para o padrão "
            "geral. Para 'interview_and_picture_discussion': "
            "{'part_a_instructions': str, 'part_a_questions': list[str], "
            "'part_b_instructions': str, 'image': str, 'context': str, "
            "'part_b_questions': list[str], 'part_b_answers': dict} "
            "— produzido por _parse_interview_and_picture_discussion "
            "(management/commands/load_progress_check_exercises.py)."
        ),
    )
    # False retira o exercício do sorteio sem apagar a linha.
    active = models.BooleanField(default=True, db_index=True)

    class Meta:
        """Uma linha por (unidade, variante, módulo, parte, opção), com índices de sorteio."""

        unique_together = ("unit", "variant", "module", "part", "number")
        ordering = ["unit", "variant", "module", "part", "number"]
        indexes = [
            models.Index(fields=["unit", "variant", "module"]),
            models.Index(fields=["unit", "variant", "module", "part"]),
        ]
        verbose_name = "Progress Check Exercise"
        verbose_name_plural = "Progress Check Exercises"

    def __str__(self):
        """Identificação da linha no admin: unidade, variante, módulo, exercício e opção."""
        return (
            f"{self.unit.code} {self.variant} — {self.get_module_display()} "
            f"Exercise {self.part} Option {self.number}"
        )


# ─── EXAM ─────────────────────────────────────────────────────────────────────

class ProgressCheckExamManager(models.Manager):
    """Sorteio dos exercícios de um módulo, como ExamManager.generate() (level_exam.py), por unidade em vez de nível."""

    def generate(
        self,
        unit: CurriculumUnit,
        module: str,
        variant: str = "UK",
        exclude_numbers: dict[int, list[int]] | None = None,
        avoid_immediate_repeat: dict[int, int] | None = None,
    ) -> "ProgressCheckExam":
        """
        Cria um ProgressCheckExam com uma opção por parte do módulo.

        Para cada parte, escolhe ao acaso entre as opções activas da unidade e
        da variante, deixando de fora `exclude_numbers[part]` (se isso esgotar a
        parte, volta a usar todas) e, havendo alternativa,
        `avoid_immediate_repeat[part]` (a opção da tentativa anterior).
        """
        exclude_numbers = exclude_numbers or {}
        avoid_immediate_repeat = avoid_immediate_repeat or {}

        exercises_qs = ProgressCheckExercise.objects.filter(
            unit=unit, variant=variant, module=module, active=True,
        )

        # parts: candidatos agrupados pelo número do exercício.
        parts: dict[int, list[ProgressCheckExercise]] = {}
        for ex in exercises_qs:
            parts.setdefault(ex.part, []).append(ex)

        # selected: uma opção escolhida por cada parte, pela mesma rotação do
        # exame de nível (core/option_rotation.py).
        selected: list[ProgressCheckExercise] = []
        for part, candidates in sorted(parts.items()):
            chosen = pick_option(
                numbers=[c.number for c in candidates],
                history=exclude_numbers.get(part, []),
            )
            selected.append(next(c for c in candidates if c.number == chosen))

        exam = self.create(unit=unit, variant=variant, module=module)
        exam.exercises.set(selected)
        return exam


class ProgressCheckExam(CreatedAtModel):
    """Exercícios sorteados para um módulo de uma ProgressCheckSession (criado por ProgressCheckExamManager.generate)."""

    # Unidade a que o conjunto pertence.
    unit = models.ForeignKey(
        CurriculumUnit,
        on_delete=models.CASCADE,
        related_name="progress_check_exams",
    )
    # Variante de inglês do conjunto gerado.
    variant = models.CharField(max_length=10, default="UK")
    # Módulo a que este conjunto corresponde.
    module = models.CharField(max_length=30)
    # Exercícios sorteados, um por parte do módulo.
    exercises = models.ManyToManyField(
        ProgressCheckExercise,
        related_name="progress_check_exams",
        blank=True,
    )

    # Manager com o método generate() do sorteio.
    objects = ProgressCheckExamManager()

    class Meta:
        """Ordenação do mais recente para o mais antigo e nomes no admin."""

        ordering = ["-created_at"]
        verbose_name = "Progress Check Exam"
        verbose_name_plural = "Progress Check Exams"

    def __str__(self):
        """Identificação da linha no admin: unidade, variante, módulo e número de exercícios."""
        return f"{self.unit.code} {self.variant} — {self.module} ({self.exercises.count()} exercises)"
