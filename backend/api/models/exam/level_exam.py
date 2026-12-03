"""
api/models/exam/level_exam.py

Banco de exercícios do exame de nível (A1 a C2, formato adaptado do Cambridge)
e conjunto de exercícios sorteado para cada módulo de uma sessão.

    ExamExercise — exercício individual, importado dos ficheiros editoriais por
                   load_exam_exercises; não é alterado depois de criado.
    ExamManager  — sorteia uma opção por parte, evitando as já vistas.
    Exam         — o conjunto sorteado, ligado a um ExamSession por chave
                   estrangeira.

A pontuação e o resultado do exame vivem em ExamSession (models/exam/session.py)
e em services/exam/exam.py.
"""
from __future__ import annotations

from django.db import models

from ...core.option_rotation import pick_option
from ..base import BaseModel, CreatedAtModel


# ─── EXERCISE ─────────────────────────────────────────────────────────────────

class ExamExercise(BaseModel):
    """
    Exercício do banco do exame de nível.

    Correspondência de nomes com o formato Cambridge:
        "Part N" → campo `part` (na app, "Exercise N")
        "Test N" → campo `number` (na app, "Option N"; são as alternativas
        sorteadas por sessão)

    Ficheiros de origem, todos dentro da pasta da opção
    (api/fixtures/dashboard/roadmap/level_exam/, o EXAM_MEDIA_ROOT):
        <nível>/<variante>/<módulo>/exercise_<part>/option_<number>/option_<number>.txt
        a media da opção (mp3 e imagens) fica na mesma pasta que o .txt
    """

    # Módulos do exame aceites no campo `module`.
    MODULE_CHOICES = [
        ("listening",             "Listening"),
        ("reading_use_of_english", "Reading & Use of English"),
        ("writing",               "Writing"),
        ("speaking",              "Speaking"),
    ]

    # Forma do exercício (não o tema): decide o parser em
    # load_exam_exercises.py e o componente do frontend que o desenha.
    EXERCISE_TYPE_CHOICES = [
        # Listening
        ("multiple_choice_extracts", "Multiple Choice — Short Extracts"),
        ("picture_multiple_choice",  "Multiple Choice — Pictures (A1/A2/B1)"),
        ("sentence_completion",      "Sentence Completion"),
        ("note_completion",          "Note Completion (A1/A2)"),
        ("multiple_choice_long",     "Multiple Choice — Long Text"),
        ("multiple_matching",        "Multiple Matching"),
        ("multiple_choice_short_extracts", "Multiple Choice — Short Extracts (A1/A2, 1 item = 1 gravação)"),
        ("simple_matching",          "Matching — Tarefa única (A1/A2)"),
        # Correspondência com a mesma lista de pessoas partilhada por todas as
        # perguntas e repetição permitida. Conteúdo diferente de
        # "multiple_matching" e de "simple_matching".
        ("multiple_matching_simple", "Multiple Matching — Simple (A1, pessoas partilhadas)"),
        # Escolha de N opções entre M por pergunta (mais do que uma resposta
        # certa por item).
        ("multiple_select",          "Multiple Select (A1, N de M opções por pergunta)"),
        # Itens independentes com contexto, pergunta, três opções de texto e
        # áudio próprio por item.
        ("multiple_choice_context_items", "Multiple Choice — Context Items (B1, áudio por item)"),
        # Monólogo único com lacunas [[N]], título e contexto partilhados e
        # lista de respostas aceites por lacuna.
        ("listening_gap_fill", "Listening Gap Fill (B1, TITLE/CONTEXT + ACCEPTED por item)"),
        # Reading / Use of English
        ("reading_short_texts",      "Reading — Short Texts (A1/A2)"),
        ("reading_multiple_matching","Reading — Multiple Matching (A1/A2)"),
        # Correspondência inversa da de "reading_multiple_matching": os itens
        # numerados têm fotografia e as opções com letra são texto.
        ("reading_multiple_matching_options", "Reading — Multiple Matching Options (B1)"),
        # Frases retiradas do texto, a repor a partir de uma lista com letras
        # que inclui distractores. Conteúdo com "options"; não confundir com
        # "gapped_text", que usa "removed_paragraphs".
        ("reading_gapped_text_options", "Reading — Gapped Text with Options (B1)"),
        ("multiple_choice_cloze",    "Multiple Choice Cloze"),
        ("open_cloze",               "Open Cloze"),
        ("word_formation",           "Word Formation"),
        ("key_word_transformation",  "Key Word Transformation"),
        ("multiple_choice_reading",  "Multiple Choice Reading"),
        ("gapped_text",              "Gapped Text"),
        # Frases soltas, cada uma com uma lacuna e três opções, sem texto
        # corrido (ao contrário de "multiple_choice_cloze").
        ("grammar_multiple_choice",  "Grammar — Multiple Choice, frases soltas (A1)"),
        # Writing
        ("guided_email",             "Guided Email (A1/A2)"),
        ("picture_story",            "Picture Story (A1/A2)"),
        ("essay",                    "Essay"),
        # Ensaio com rubrica, notas de apoio e opiniões dadas
        # (notes_title/notes/opinions_title/opinions), ao contrário do "essay",
        # que só tem rubrica e enunciado.
        ("essay_notes_opinions",     "Essay — with Notes & Opinions (C1)"),
        # Ensaio com rubrica e notas de apoio, sem as opiniões dadas do
        # "essay_notes_opinions".
        ("essay_notes",             "Essay — with Notes (B2)"),
        # Email com anotações "[[NOTE: ...]]" no meio do corpo, em vez da lista
        # de notas separada do "guided_email".
        ("email_with_notes",         "Email — with Inline Notes (B1)"),
        ("writing_task_choice",      "Writing Task — Candidate Choice"),
        # Os quatro seguintes são géneros de texto, e não formatos de
        # exercício: nenhum sai de DEFAULT_EXERCISE_TYPES nem de
        # LEVEL_EXERCISE_TYPES (load_exam_exercises.py), por isso nenhuma linha
        # os leva em exercise_type e nenhum tem entrada em PARSERS. O género do
        # texto pedido vive no GENRE: de cada opção do "writing_task_choice",
        # gravado em content.options[].type, e as fixtures usam sete — article,
        # email, essay, letter, report, review e story. Ficam aqui reservados
        # para o dia em que um deles seja um exercício por si. O
        # "gapped_text" acima está na mesma situação, sem ser um género:
        # declarado, sem entrada nos dois mapas e sem parser.
        ("article",                  "Article"),
        ("letter",                   "Letter"),
        ("report",                   "Report"),
        ("review",                   "Review"),
        # Texto livre guiado por tópicos (TASK/NOTES), sem texto-modelo.
        ("guided_personal_writing",  "Guided Personal Writing (A1, sem texto-modelo)"),
        # Speaking
        ("interview",                "Interview"),
        ("collaborative_task",       "Collaborative Task"),
        # Tarefa colaborativa em que as opções são imagens à volta de uma
        # imagem central de contexto, em vez de tópicos de texto.
        ("illustrated_collaborative_task", "Collaborative Task — Illustrated Options (B1)"),
        ("long_turn",                "Long Turn"),
        ("picture_discussion",       "Picture Discussion (A1/A2)"),
        # Descrição de duas pessoas a partir de duas fotografias separadas
        # (nome, profissão, personalidade); "picture_discussion" só tem uma
        # imagem.
        ("picture_discussion_description", "Picture Discussion — Description (A1, 2 imagens, nome/profissão/personalidade)"),
    ]

    # Nível CEFR do exercício.
    level = models.CharField(
        max_length=10,
        db_index=True,
        help_text="CEFR level code (A1, A2, B1, B2, C1, C2)",
    )
    # Variante de inglês a que o exercício pertence.
    variant = models.CharField(
        max_length=10,
        default="UK",
        db_index=True,
        help_text="English variant (UK / US)",
    )
    # Módulo do exame (MODULE_CHOICES).
    module = models.CharField(
        max_length=30,
        choices=MODULE_CHOICES,
        db_index=True,
    )
    # Número do exercício dentro do módulo.
    part = models.PositiveSmallIntegerField(
        help_text="Exercise number (Cambridge 'Part N' → AngloBot 'Exercise N')",
    )
    # Número da opção dentro do exercício: as alternativas entre as quais o
    # ExamManager sorteia.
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
        help_text="Invigilator instructions adapted for chat (not Cambridge original)",
    )
    # Conteúdo do exercício, incluindo as respostas: a forma depende de
    # exercise_type e está descrita no help_text e no parser respectivo.
    content = models.JSONField(
        default=dict,
        help_text=(
            "Exercise content. Structure varies by exercise_type.\n"
            "For multiple_choice_extracts: "
            "{'audio_file': str, 'plays_allowed': int, 'extracts': [...]}\n"
            "For picture_multiple_choice (A1/A2/B1 Listening Ex.1): "
            "{'audio_file': str, 'plays_allowed': int, 'items': "
            "[{'number': int, 'stem': str, 'answer': str, 'audio_file': str, "
            "'options': [{'letter': str, 'description': str, "
            "'image': str (caminho relativo COMPLETO a partir de "
            "EXAM_MEDIA_ROOT, já incluindo option_N/ — nunca só o nome "
            "do ficheiro, para nunca colidir entre options)}]}]}\n"
            "For essay: {'word_count': str, 'input_texts': [{'title': str, 'text': str}]}\n"
            "For writing_task_choice: {'word_count': str, 'options': [{'key': str, 'type': str, 'rubric': str, 'set_text': str|null, 'group_instructions': str|null}]}\n"
            "For picture_discussion (A1/A2 Speaking Part 2): "
            "{'image': str (caminho relativo completo, ver picture_multiple_choice), "
            "'prompt': str, 'opinions': list[str], 'final_questions': list[str]}\n"
            "For note_completion (A1/A2 Listening Ex.2): {'audio_file': str, "
            "'plays_allowed': int, 'context': str, 'title': str, 'notes': "
            "[{'label': str, 'segments': [{'type': 'given'|'gap', 'text': str|None, "
            "'number': int|None, 'answer': str|None, 'accepted': list[str]|None}]}]}\n"
            "For multiple_choice_short_extracts (A1/A2 Listening Ex.4): "
            "{'plays_allowed': int, 'items': [{'number': int, 'context': str, "
            "'stem': str, 'options': dict, 'answer': str, 'audio_file': str}]}\n"
            "For simple_matching (A1/A2 Listening Ex.5): {'audio_file': str, "
            "'plays_allowed': int, 'context': str, 'allow_repeats': bool, "
            "'items_label': str, 'options_label': str, "
            "'items': [{'number': int, 'text': str, 'answer': str}], "
            "'options': [{'letter': str, 'text': str}]}\n"
            "For reading_short_texts (A1/A2 Reading Ex.1): {'items': "
            "[{'number': int, 'source_type': str, 'source_heading': str|None, "
            "'source_style': str|None, 'source_to': str|None, 'source_from': str|None, "
            "'source_text': str, 'source_align': str, 'stem': str, 'options': dict, "
            "'answer': str}]}\n"
            "For reading_multiple_matching (A1/A2 Reading Ex.2): {'title': str, "
            "'allow_repeats': bool, 'people': [{'letter': str, 'name': str, "
            "'image': str, 'bio': str}], 'questions': [{'number': int, 'stem': str, "
            "'answer': str}]}\n"
            "For guided_email (A1/A2 Writing Ex.1): {'context': str, 'task': str, "
            "'notes': list[str]|None, 'source': {'type': str, 'from': str, 'to': str, "
            "'text': str}|None, 'word_count': str}\n"
            "For picture_story (A1/A2 Writing Ex.2): {'image': str, 'word_count': str}"
        ),
    )
    # False retira o exercício do sorteio sem apagar a linha.
    active = models.BooleanField(default=True, db_index=True)

    class Meta:
        """Uma linha por (nível, variante, módulo, parte, opção), com índices de sorteio."""

        unique_together = ("level", "variant", "module", "part", "number")
        ordering = ["level", "variant", "module", "part", "number"]
        indexes = [
            models.Index(fields=["level", "variant", "module"]),
            models.Index(fields=["level", "variant", "module", "part"]),
        ]
        verbose_name = "Exam Exercise"
        verbose_name_plural = "Exam Exercises"

    def __str__(self):
        """Identificação da linha no admin: nível, variante, módulo, exercício e opção."""
        return (
            f"{self.level} {self.variant} — {self.get_module_display()} "
            f"Exercise {self.part} Option {self.number}"
        )


# ─── EXAM ─────────────────────────────────────────────────────────────────────

class ExamManager(models.Manager):
    """
    Manager de Exam com o sorteio dos exercícios de um módulo.

    Exemplo:
        exam = Exam.objects.generate(
            level="C2",
            module="listening",
            variant="UK",
            exclude_numbers={1: [2], 2: [1]},      # {parte: opções já usadas}
            avoid_immediate_repeat={1: 2, 2: 1},   # {parte: opção da tentativa anterior}
        )
    """

    def generate(
        self,
        level: str,
        module: str,
        variant: str = "UK",
        exclude_numbers: dict[int, list[int]] | None = None,
        avoid_immediate_repeat: dict[int, int] | None = None,
    ) -> "Exam":
        """
        Cria um Exam com uma opção sorteada por cada parte do módulo.

        Args:
            level: nível CEFR do exame.
            module: módulo a gerar ("listening", "writing", ...).
            variant: variante de inglês.
            exclude_numbers: por parte, as opções já vistas pelo aluno, da
                mais recente para a mais antiga. A rotação
                (core/option_rotation.py) lê daqui o ciclo actual: cada opção
                sai uma vez antes de qualquer uma sair outra vez.
            avoid_immediate_repeat: aceite por compatibilidade com quem já
                chama isto; a opção da tentativa anterior é a primeira entrada
                de `exclude_numbers[part]` e é a rotação que a descarta.

        Returns:
            O Exam criado, já com os exercícios sorteados associados.
        """
        exclude_numbers = exclude_numbers or {}
        avoid_immediate_repeat = avoid_immediate_repeat or {}

        exercises_qs = ExamExercise.objects.filter(
            level=level, variant=variant, module=module, active=True,
        )

        # parts: candidatos agrupados pelo número do exercício.
        parts: dict[int, list[ExamExercise]] = {}
        for ex in exercises_qs:
            parts.setdefault(ex.part, []).append(ex)

        # selected: uma opção escolhida por cada parte, pela rotação de
        # core/option_rotation.py.
        selected: list[ExamExercise] = []
        for part, candidates in sorted(parts.items()):
            chosen = pick_option(
                numbers=[c.number for c in candidates],
                history=exclude_numbers.get(part, []),
            )
            selected.append(next(c for c in candidates if c.number == chosen))

        exam = self.create(level=level, variant=variant, module=module)
        exam.exercises.set(selected)
        return exam


class Exam(CreatedAtModel):
    """
    Conjunto de exercícios sorteado para um módulo de uma sessão de exame.

    Criado por ExamManager.generate() e ligado a um ExamSession por chave
    estrangeira; não é alterado depois de criado.
    """

    # Nível CEFR do exame gerado.
    level = models.CharField(max_length=10)
    # Variante de inglês do exame gerado.
    variant = models.CharField(max_length=10, default="UK")
    # Módulo a que este conjunto corresponde.
    module = models.CharField(max_length=30)
    # Exercícios sorteados, um por parte do módulo.
    exercises = models.ManyToManyField(
        ExamExercise,
        related_name="exams",
        blank=True,
    )

    # Manager com o método generate() do sorteio.
    objects = ExamManager()

    class Meta:
        """Ordenação do mais recente para o mais antigo e nomes no admin."""

        ordering = ["-created_at"]
        verbose_name = "Exam"
        verbose_name_plural = "Exams"

    def __str__(self):
        """Identificação da linha no admin: nível, variante, módulo e data de criação."""
        return f"{self.level} {self.variant} — {self.module} ({self.created_at:%Y-%m-%d})"
