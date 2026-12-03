"""
api/serializers/practice/practice_bank.py

Espelha views/practice/practice_bank.py: pedido de correcção das respostas a um
exercício do banco do Practice, os pedidos da parte oral de uma secção de
speaking (turno da conversa e fecho com o resumo) e o turno da aula conduzida
pelo bot à volta de um exercício.
"""
from rest_framework import serializers

from ...models import PracticeExercise


class PracticeBankNextQuerySerializer(serializers.Serializer):
    """Parâmetros do pedido do exercício seguinte do banco do Practice."""

    # Separador do Practice, variante e nível pedidos.
    skill = serializers.ChoiceField(choices=[key for key, _ in PracticeExercise.SKILL_CHOICES])
    variant = serializers.ChoiceField(choices=["UK", "US"], required=False, default="UK")
    level = serializers.CharField(required=False, allow_blank=True, default="")
    # Exercício concreto (sugestão do "Suggested for you").
    exercise_id = serializers.IntegerField(required=False, min_value=1, default=None, allow_null=True)


class PracticeSuggestionsQuerySerializer(serializers.Serializer):
    """Parâmetros do pedido das sugestões do Practice."""

    # Variante e nível sobre os quais sugerir.
    variant = serializers.ChoiceField(choices=["UK", "US"], required=False, default="UK")
    level = serializers.CharField(required=False, allow_blank=True, default="")


class PracticeSpokenTurnSerializer(serializers.Serializer):
    """Corpo de um turno da parte oral: a fase em curso e o que o aluno disse."""

    # Exercício do banco a que o turno pertence.
    exercise_id = serializers.IntegerField(min_value=1)
    variant = serializers.ChoiceField(choices=["UK", "US"], required=False, default="UK")
    # Fase da conversa dentro do exercício.
    phase = serializers.IntegerField(min_value=1, max_value=20)
    # Vazio na abertura da fase (o bot fala primeiro).
    # Até 4000 caracteres: o long turn são cerca de dois minutos de fala.
    transcript = serializers.CharField(required=False, allow_blank=True, default="", max_length=4000)
    # Turnos anteriores da conversa.
    history = serializers.ListField(
        child=serializers.DictField(child=serializers.CharField(allow_blank=True, max_length=2000)),
        required=False, allow_empty=True, default=list, max_length=40,
    )


class PracticeBankLessonTurnSerializer(serializers.Serializer):
    """
    Corpo de um turno da aula conduzida pelo bot à volta de um exercício do
    banco.

    `score` são os números da correcção já feita pelo servidor e já mostrada ao
    aluno; entram na fala de fecho e são validados aqui.
    """

    # Exercício do banco a que a aula pertence.
    exercise_id = serializers.IntegerField(min_value=1)
    variant = serializers.ChoiceField(choices=["UK", "US"], required=False, default="UK")
    # Fase da aula: abertura, mensagem do aluno, ou fecho depois da correcção.
    stage = serializers.ChoiceField(choices=["open", "message", "after_check"], required=False, default="open")
    # Vazio em "open" e em "after_check": nessas fases o bot fala primeiro.
    message = serializers.CharField(required=False, allow_blank=True, default="", max_length=2000)
    history = serializers.ListField(
        child=serializers.DictField(child=serializers.CharField(allow_blank=True, max_length=2000)),
        required=False, allow_empty=True, default=list, max_length=40,
    )
    score = serializers.DictField(
        child=serializers.IntegerField(min_value=0, max_value=200),
        required=False, allow_null=True, default=None,
    )

    def validate_score(self, value):
        """
        Aceita apenas {"correct", "total"}, com "correct" não superior a
        "total"; um valor vazio é convertido em None.
        """
        if value in (None, {}):
            return None
        if set(value) != {"correct", "total"}:
            raise serializers.ValidationError('Score must have exactly "correct" and "total".')
        if value["correct"] > value["total"]:
            raise serializers.ValidationError("Correct cannot be greater than total.")
        return value

    def validate(self, data):
        """Exige uma mensagem não vazia na fase "message"."""
        if data["stage"] == "message" and not data["message"].strip():
            raise serializers.ValidationError({"message": "A message is required in this stage."})
        return data


class PracticeSpokenFinishSerializer(serializers.Serializer):
    """Corpo do fecho da parte oral: a transcrição de cada fase e as gravações feitas."""

    # Exercício do banco a que a parte oral pertence.
    exercise_id = serializers.IntegerField(min_value=1)
    variant = serializers.ChoiceField(choices=["UK", "US"], required=False, default="UK")
    # Transcrição por fase ({"1": "...", "2": "..."}).
    transcripts = serializers.DictField(
        child=serializers.CharField(allow_blank=True, max_length=4000), allow_empty=True,
    )
    # Gravações desta parte oral, para o servidor decidir se a fala foi
    # percebida. O cliente nomeia as suas gravações; o veredicto é do servidor.
    recording_ids = serializers.ListField(
        child=serializers.IntegerField(min_value=1), required=False, allow_empty=True,
        default=list, max_length=20,
    )
    # "first": tentativa registada; "retry": repetição, não registada.
    attempt = serializers.ChoiceField(choices=["first", "retry"], required=False, default="first")
    # Long turn: duração das gravações da fase 1, medida no browser.
    seconds = serializers.FloatField(required=False, allow_null=True, default=None, min_value=0, max_value=1800)

    def validate_transcripts(self, value):
        """Exige chaves numéricas (números de fase) e no máximo 20 fases."""
        if any(not key.isdigit() for key in value):
            raise serializers.ValidationError("Transcript keys must be phase numbers.")
        if len(value) > 20:
            raise serializers.ValidationError("Too many phases.")
        return value


class PracticeBankAnswerSerializer(serializers.Serializer):
    """Corpo da correcção das respostas a um exercício do banco."""

    # Exercício do banco a corrigir.
    exercise_id = serializers.IntegerField(min_value=1)
    # Resposta por número de pergunta ({"1": "B", "2": "'s buying"}).
    answers = serializers.DictField(child=serializers.CharField(allow_blank=True, max_length=500), allow_empty=True)
    variant = serializers.ChoiceField(choices=["UK", "US"], required=False, default="UK")
    # "first": 1.ª correcção (registada); "retry": nova tentativa depois das pistas.
    attempt = serializers.ChoiceField(choices=["first", "retry"], required=False, default="first")

    def validate_answers(self, value):
        """Exige chaves numéricas (números de pergunta) e no máximo 100 respostas."""
        if any(not key.isdigit() for key in value):
            raise serializers.ValidationError("Answer keys must be question numbers.")
        if len(value) > 100:
            raise serializers.ValidationError("Too many answers.")
        return value


class PracticeWritingFeedbackSerializer(serializers.Serializer):
    """Corpo do pedido de feedback a um texto escrito no Practice."""

    # Exercício do banco a que o texto responde.
    exercise_id = serializers.IntegerField(min_value=1)
    # Texto escrito pelo aluno.
    answer = serializers.CharField(allow_blank=True, max_length=5000)
    variant = serializers.ChoiceField(choices=["UK", "US"], required=False, default="UK")
    # "first": entrega inicial (registada); "rewrite": reescrita depois do feedback.
    stage = serializers.ChoiceField(choices=["first", "rewrite"], required=False, default="first")
    # Língua da interface: a dos comentários do feedback.
    ui_language = serializers.ChoiceField(
        choices=["en-GB", "en-US", "pt-PT", "pt-BR", "es"], required=False, default="en-GB",
    )
