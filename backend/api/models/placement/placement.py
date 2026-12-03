"""
api/models/placement/placement.py

Teste de nivelamento: banco de perguntas (PlacementQuestion) e registo agregado
de cada teste concluído (PlacementAttempt).

As perguntas trazem os parâmetros do modelo de resposta ao item (dificuldade,
discriminação e acerto ao acaso) usados por services/placement/irt_model.py
para estimar a capacidade do aluno e escolher a pergunta seguinte.
"""
from __future__ import annotations

from django.db import models

from ..base import BaseModel


class PlacementQuestion(BaseModel):
    """Pergunta do banco do teste de nivelamento, com os parâmetros do modelo IRT."""

    # Áreas a que uma pergunta pode pertencer.
    SKILL_CHOICES = [
        ("grammar", "Grammar"),
        ("vocabulary", "Vocabulary"),
        ("reading", "Reading"),
    ]

    # Formatos de pergunta aceites em `question_type`.
    #
    # Só o "multiple_choice" está ligado de ponta a ponta: é o único que o
    # banco usa (os seis placement_<nível>.json) e o único que o browser
    # desenha. Os outros quatro não têm componente nem pergunta
    # nenhuma; o score_answer tem para eles uma comparação de texto
    # normalizada, sem fuzzy matching, para a pontuação ficar dicotómica como o
    # 3PL exige — existe e não tem quem a alimente.
    QUESTION_TYPE_CHOICES = [
        ("multiple_choice", "Multiple Choice"),
        ("open_gap_fill", "Open Gap Fill"),
        ("controlled_gap_fill", "Controlled Gap Fill"),
        ("reordering", "Sentence Reordering"),
        ("short_answer", "Short Answer"),
    ]

    # Nível CEFR a que a pergunta pertence.
    level = models.CharField(max_length=10)
    # Área da pergunta (SKILL_CHOICES).
    skill = models.CharField(max_length=30, choices=SKILL_CHOICES)
    # Formato da pergunta (QUESTION_TYPE_CHOICES).
    question_type = models.CharField(max_length=50, choices=QUESTION_TYPE_CHOICES, default="multiple_choice")

    # Enunciado apresentado ao aluno.
    prompt = models.TextField()
    # Opções de resposta: lista de textos ou dicionário letra → texto.
    options = models.JSONField(default=list, blank=True)
    # Resposta certa.
    correct_answer = models.TextField()
    # Explicação da resposta.
    explanation = models.TextField(blank=True)

    # Tema gramatical ou lexical da pergunta.
    topic = models.CharField(max_length=100, blank=True)
    # Grupo de conteúdo, lido pela primeira passagem do choose_next_question
    # (services/placement/placement_engine.py) para não dar duas perguntas
    # seguidas do mesmo ponto.
    #
    # A convenção dos placement_<nível>.json dá a cada pergunta um grupo seu, e
    # um grupo entra em seen_content_groups no mesmo momento em que a pergunta
    # entra em seen_question_ids: enquanto for assim, o filtro não exclui
    # nenhum candidato que o anti-repetição por id já não excluísse. O campo
    # fica para um banco em que as perguntas do mesmo ponto partilhem grupo.
    content_group = models.CharField(max_length=100, blank=True)

    # Parâmetros do modelo IRT de 3 parâmetros (services/placement/irt_model.py):
    # dificuldade (b), discriminação (a) e probabilidade de acerto ao acaso (c).
    difficulty = models.FloatField(default=0.0)
    discrimination = models.FloatField(default=1.0)
    guessing = models.FloatField(default=0.25)

    # True nas perguntas-âncora, usadas para ligar níveis contíguos.
    anchor_item = models.BooleanField(default=False)
    # Faixa de sobreposição entre níveis a que a pergunta pertence.
    overlap_band = models.CharField(max_length=20, blank=True)
    # Versão do ficheiro de origem de onde a pergunta foi importada.
    source_version = models.CharField(max_length=30, default="2.0", blank=True)

    # Identificador da pergunta no ficheiro de origem.
    source_pk = models.PositiveIntegerField(
        null=True,
        blank=True,
        help_text=(
            "Valor de \"pk\" no ficheiro placement_<nível>.json de origem. É único "
            "dentro do nível e, junto com \"level\", identifica a pergunta entre "
            "importações (load_placement_questions). Não é o id da BD."
        ),
    )

    # False retira a pergunta do teste sem apagar a linha.
    active = models.BooleanField(default=True)

    @property
    def question(self):
        """Alias de `prompt`."""
        return self.prompt

    @property
    def cefr_level(self):
        """Alias de `level`."""
        return self.level

    @property
    def question_format(self):
        """Alias de `question_type`."""
        return self.question_type

    def options_as_dict(self):
        """
        As opções como dicionário letra → texto.

        Um `options` já em dicionário é devolvido tal como está; uma lista é
        convertida atribuindo A, B, C, ... pela ordem, até ao máximo de seis
        opções.
        """
        if isinstance(self.options, dict):
            return self.options
        # labels: letras atribuídas às opções de uma lista, por ordem.
        labels = ["A", "B", "C", "D", "E", "F"]
        return {labels[i]: v for i, v in enumerate(self.options or []) if i < len(labels)}

    class Meta:
        """Ordenação por nível e dificuldade, com índices de selecção de perguntas."""

        ordering = ["level", "difficulty", "id"]
        indexes = [
            models.Index(fields=["level"]),
            models.Index(fields=["skill"]),
            models.Index(fields=["question_type"]),
            models.Index(fields=["difficulty"]),
            models.Index(fields=["active"]),
            models.Index(fields=["anchor_item"]),
            models.Index(fields=["level", "source_pk"]),
        ]
        verbose_name = "Placement Question"
        verbose_name_plural = "Placement Questions"

    def __str__(self):
        """Identificação da linha no admin: nível, área e início do enunciado."""
        return f"[{self.level}] {self.skill} — {self.prompt[:70]}"


class PlacementAttempt(models.Model):
    """
    Registo agregado de um teste de nivelamento concluído: capacidade estimada,
    erro-padrão, nível atribuído e contagens.

    Criado uma vez no fim do teste, por
    services/placement/placement_session.py:_record_placement_attempt.

    Não tem campo de utilizador: é lido apenas por
    selectors/analytics.py:placement_stats_get, para estatísticas da população.
    O histórico por aluno não é guardado nesta tabela.
    """

    # Nível atribuído no fim do teste.
    final_level = models.CharField(max_length=10)
    # Capacidade estimada (θ) do modelo IRT.
    theta = models.FloatField()
    # Erro-padrão da estimativa (SEM).
    sem = models.FloatField()
    # Limites do intervalo de confiança, em níveis CEFR.
    ci_low = models.CharField(max_length=10)
    ci_high = models.CharField(max_length=10)
    # Perguntas feitas e perguntas acertadas no teste.
    total_questions = models.PositiveIntegerField()
    correct_count = models.PositiveIntegerField()

    # Data de conclusão, preenchida na criação.
    completed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        """Ordenação do mais recente para o mais antigo, com índices do painel de analytics."""

        ordering = ["-completed_at"]
        indexes = [
            models.Index(fields=["final_level"]),
            models.Index(fields=["completed_at"]),
        ]
        verbose_name = "Placement Attempt"
        verbose_name_plural = "Placement Attempts"

    def __str__(self):
        """Identificação da linha no admin: nível atribuído, θ, erro-padrão e data."""
        return f"{self.final_level} (θ={self.theta:.2f}, SEM={self.sem:.2f}) — {self.completed_at:%Y-%m-%d}"
