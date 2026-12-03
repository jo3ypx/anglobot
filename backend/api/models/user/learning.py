"""
api/models/user/learning.py

Registos de aprendizagem por aluno: VocabularyEntry, LearningAttempt,
AudioRecording, SavedSection e StudyDay.

Todos guardam `unit_code` e `variant` em texto, além da FK opcional `unit`
(SET_NULL se a unidade for apagada).
"""
from django.conf import settings
from django.db import models

from ..base import CreatedAtModel
from ..curriculum.curriculum import CurriculumUnit


class VocabularyEntry(CreatedAtModel):
    """
    Palavra guardada pelo aluno no *Guardar* da Word of the Day
    (POST /api/vocabulary/add/), uma por palavra e variante; aparece no cartão
    *Guardados* do Practice e sai com *Retirar* (DELETE /api/vocabulary/<id>/).

    Guarda o que a página mostra da palavra, para o modal *Ver* ser igual:
    as definições e os exemplos (listas, pela mesma ordem) e as marcas em
    `details` ({"phonetic", "type", "plural", "is_phrasal_verb", "is_idiom"},
    cada uma opcional).
    """
    # Aluno que guardou a palavra.
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="vocabulary_entries",
    )
    # A palavra ou expressão guardada.
    word = models.CharField(max_length=255)
    # Definições, pela mesma ordem em que a página as mostrou.
    definitions = models.JSONField(default=list, blank=True)
    # Frases de exemplo, pela mesma ordem em que a página as mostrou.
    examples = models.JSONField(default=list, blank=True)
    # Marcas da palavra: phonetic, type, plural, is_phrasal_verb, is_idiom.
    details = models.JSONField(default=dict, blank=True)
    # Nível CEFR em que a palavra foi mostrada.
    level = models.CharField(max_length=10)
    # Variante de inglês em que foi guardada.
    variant = models.CharField(max_length=10, default="UK")

    class Meta:
        """Uma entrada por (aluno, palavra, variante), da mais recente para a mais antiga."""

        unique_together = ("user", "word", "variant")
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user", "level"]),
            models.Index(fields=["word"]),
        ]
        verbose_name = "Vocabulary Entry"
        verbose_name_plural = "Vocabulary Entries"

    def __str__(self):
        """Identificação da linha no admin: a palavra."""
        return self.word


class LearningAttempt(CreatedAtModel):
    """
    Uma tentativa de resposta do aluno a um exercício do banco do Practice,
    usada pela rotação do banco (selectors/practice/practice_bank.py) e pelas
    sugestões (selectors/practice/suggestions.py).

    Escritor e forma de `item_key`: services/practice/practice_bank.py, com
    "bank:<PracticeExercise.id>" em qualquer skill (lido também pelos comandos
    list_practice_exercises e flush_practice_exercises).
    `item_key` é gravado em minúsculas e sem espaços à volta
    (services/user/learning_attempts.py:attempt_record).
    """
    ITEM_TYPES = [
        ("vocabulary", "Vocabulary"),
        ("grammar", "Grammar"),
        ("reading", "Reading"),
        ("listening", "Listening"),
        ("writing", "Writing"),
        ("speaking", "Speaking"),
    ]

    # Tipos de item aceites em `item_type`: o skill a que a tentativa pertence.
    # Como foi decidido se a resposta estava certa.
    SOURCE_CHOICES = [
        # Comparação em Python com respostas guardadas.
        ("verified", "Compared against a stored answer"),
        # Chamada estruturada ao LLM separada da conversa (o feedback do
        # guided_writing do Practice).
        ("llm_judge", "Structured LLM judgment (separate call)"),
    ]

    # Aluno que respondeu.
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="learning_attempts",
    )
    # Unidade do exercício; SET_NULL para apagar a unidade não apagar o registo.
    unit = models.ForeignKey(
        CurriculumUnit,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name="learning_attempts",
    )
    # Código da unidade em texto, que sobrevive ao SET_NULL acima.
    unit_code = models.CharField(max_length=50, blank=True)
    # Nível CEFR do exercício.
    level = models.CharField(max_length=10, blank=True)
    # Variante de inglês do exercício.
    variant = models.CharField(max_length=10, default="UK")
    # Skill a que a tentativa pertence (ITEM_TYPES).
    item_type = models.CharField(max_length=20, choices=ITEM_TYPES)
    # Identificador do item dentro do item_type (ver docstring da classe).
    item_key = models.CharField(max_length=255)
    # True se a tentativa foi dada como certa.
    correct = models.BooleanField()
    # Pontuação parcial, só nos exercícios do banco do Practice: perguntas certas
    # na 1.ª correcção e total de perguntas. Vazio nos outros registos.
    score = models.PositiveSmallIntegerField(null=True, blank=True)
    max_score = models.PositiveSmallIntegerField(null=True, blank=True)
    # Como a resposta foi avaliada (SOURCE_CHOICES).
    source = models.CharField(max_length=20, choices=SOURCE_CHOICES)

    class Meta:
        """Da mais recente para a mais antiga, com índices para a rotação do banco."""

        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user", "item_type", "item_key"]),
            models.Index(fields=["user", "level"]),
        ]
        verbose_name = "Learning Attempt"
        verbose_name_plural = "Learning Attempts"

    def sync_unit_code(self) -> None:
        """Copia o código da FK `unit` para `unit_code`, se houver unidade."""
        if self.unit:
            self.unit_code = self.unit.code

    def __str__(self):
        """Identificação da linha no admin: aluno, item e se acertou."""
        # mark: símbolo de certo ou errado.
        mark = "✓" if self.correct else "✗"
        return f"{self.user_id} — {self.item_type}:{self.item_key} ({mark})"


class AudioRecording(CreatedAtModel):
    """
    Gravação de áudio do aluno numa lição (services/user/audio_recordings.py).

    "reading": uma por unidade e variante (order=1). "speaking": uma por
    tentativa, com `order` a incrementar. "pronunciation": sem função de
    criação. **Todas** são encriptadas em repouso (core/audio_encryption.py) e
    nenhuma é servida pelo URL do storage: ouvir uma passa por
    /api/recordings/<id>/play/, que filtra por utilizador e decifra.

    `step` diz de onde veio: o step da lição, ou vazio se foi do Practice.
    `exercise_key` diz de que exercício oral veio, para o tecto de gravações
    ser por exercício e não por unidade.
    O áudio dos exames e dos Progress Checks nunca é guardado neste modelo.
    """

    # Tipos de gravação aceites em `recording_type`.
    RECORDING_TYPES = [
        ("speaking", "Speaking"),
        ("pronunciation", "Pronunciation"),
        ("reading", "Reading"),
    ]

    # Aluno que gravou.
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="audio_recordings",
    )
    # Unidade da gravação; SET_NULL para apagar a unidade não apagar o registo.
    unit = models.ForeignKey(
        CurriculumUnit,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name="audio_recordings",
    )
    # Código da unidade em texto, que sobrevive ao SET_NULL acima.
    unit_code = models.CharField(max_length=50, blank=True)
    # Variante de inglês da gravação.
    variant = models.CharField(max_length=10, default="UK")
    # Nível da unidade, guardado para agrupar por nível sem fazer join.
    level = models.CharField(max_length=10, blank=True)
    # Tipo de gravação (RECORDING_TYPES).
    recording_type = models.CharField(max_length=50, choices=RECORDING_TYPES)
    # Step da lição que produziu a gravação ("reading", "speaking", ...); vazio
    # quando a gravação veio do Practice. É o que separa as duas origens: o
    # modal de um step só mostra as gravações desse step.
    step = models.CharField(max_length=50, blank=True)
    # Exercício oral a que a gravação pertence: "bank:<id>" no Practice e
    # "<step>:<unidade>" numa lição ("speaking:A1_U1"); vazio nas gravações de
    # leitura, que são por unidade. É a chave por que o limite de gravações é
    # contado, para dois exercícios orais da mesma unidade não se despejarem um
    # ao outro.
    exercise_key = models.CharField(max_length=100, blank=True)
    # Posição da gravação dentro da chave natural; nas de leitura é sempre 1.
    order = models.PositiveIntegerField(default=1)
    # Ficheiro em disco, encriptado nos três tipos de gravação
    # (core/audio_encryption.py).
    audio_file = models.FileField(upload_to="recordings/", null=True, blank=True)
    # Content-Type enviado pelo browser (ex: "audio/webm", "audio/mp4"). É o
    # tipo devolvido ao reproduzir, necessário para as gravações encriptadas.
    mime_type = models.CharField(max_length=100, blank=True)
    # Duração em segundos.
    duration = models.FloatField(default=0)
    # Transcrição da gravação, quando foi transcrita.
    transcript = models.TextField(blank=True, null=True)
    # Feedback associado à gravação.
    feedback = models.JSONField(default=dict, blank=True)

    class Meta:
        """Ordenação por posição, unicidade da chave natural e índices de consulta."""

        ordering = ["order"]
        unique_together = ("user", "unit_code", "variant", "recording_type", "order")
        indexes = [
            models.Index(fields=["user", "unit_code", "variant"]),
            # Nome escrito à mão: sem ele o Django gera um nome com um resumo
            # do modelo, e cada makemigrations a partir de uma árvore diferente
            # pode vê-lo como uma alteração.
            models.Index(fields=["user", "unit_code", "variant", "step"],
                         name="api_audiore_user_id_step_idx"),
            models.Index(fields=["user", "exercise_key"], name="api_audiore_user_id_exkey_idx"),
        ]
        verbose_name = "Audio Recording"
        verbose_name_plural = "Audio Recordings"

    def sync_unit_code(self) -> None:
        """Copia o código da FK `unit` para `unit_code`, se houver unidade."""
        if self.unit:
            self.unit_code = self.unit.code

    def __str__(self):
        """Identificação da linha no admin: id do aluno e tipo de gravação."""
        return f"{self.user_id} — {self.recording_type}"


class SavedSection(CreatedAtModel):
    """
    Secção de uma ficha guardada pelo aluno com o *Guardar* (na lição, no modal
    do step e no *Material de estudo*), vista e retirada no cartão *Guardados*
    do Practice (services/practice/saved_sections.py).

    Guarda a referência — unidade, variante, ficha (`skill`) e secção — e não uma
    cópia: o conteúdo é lido da ReferenceSheet no momento, por isso uma ficha
    corrigida aparece corrigida e uma secção removida da ficha não aparece.
    """
    # Aluno que guardou a secção.
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="saved_sections",
    )
    # Unidade da ficha guardada.
    unit = models.ForeignKey(
        CurriculumUnit,
        on_delete=models.CASCADE,
        related_name="saved_sections",
    )
    # Variante de inglês da ficha.
    variant = models.CharField(max_length=10, default="UK")
    # Ficha a que a secção pertence ("grammar", "vocabulary", ...).
    skill = models.CharField(max_length=20)
    # Identificador da secção dentro da ficha.
    section_id = models.CharField(max_length=100)

    class Meta:
        """Uma linha por secção guardada, da mais recente para a mais antiga."""

        unique_together = ("user", "unit", "variant", "skill", "section_id")
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["user", "variant"])]
        verbose_name = "Saved Section"
        verbose_name_plural = "Saved Sections"

    def __str__(self):
        """Identificação da linha no admin: aluno, unidade, ficha e secção."""
        return f"{self.user_id} — {self.unit_id}:{self.skill}:{self.section_id}"


class StudyDay(models.Model):
    """
    Tempo de estudo confirmado de um aluno num dia local, numa variante
    (services/user/study_time.py). É o histórico por dia: a retenção, os
    alunos activos por semana e o tempo por semana do painel Analytics.
    """
    # Aluno a quem o tempo pertence.
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="study_days",
    )
    # Variante de inglês em que o tempo foi contado.
    variant = models.CharField(max_length=10, default="UK")
    # Dia local do aluno (ver UserProfile.timezone).
    date = models.DateField()
    # Segundos de estudo confirmados nesse dia.
    seconds = models.PositiveIntegerField(default=0)

    class Meta:
        """Uma linha por (aluno, variante, dia), do dia mais recente para o mais antigo."""

        unique_together = ("user", "variant", "date")
        ordering = ["-date"]
        indexes = [models.Index(fields=["date"])]
        verbose_name = "Study Day"
        verbose_name_plural = "Study Days"

    def __str__(self):
        """Identificação da linha no admin: aluno, variante, dia e segundos."""
        return f"{self.user_id} — {self.variant} {self.date}: {self.seconds}s"
