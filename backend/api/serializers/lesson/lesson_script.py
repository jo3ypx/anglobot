"""
api/serializers/lesson/lesson_script.py — POST /api/lesson/script/
"""
from __future__ import annotations

from rest_framework import serializers

from ...services.lesson.script.service import ACTIONS


class LessonScriptTurnSerializer(serializers.Serializer):
    """
    Corpo de um turno de lição: identifica o step e a acção pedida, e traz os
    dados de que essa acção precisa.
    """

    # Unidade, step e variante que identificam o guião.
    unit_id = serializers.CharField(max_length=50)
    step = serializers.CharField(max_length=50)
    variant = serializers.ChoiceField(choices=["UK", "US"], required=False, default="UK")
    # Acção pedida ao motor; as aceites estão em services/lesson/script/service.py.
    action = serializers.ChoiceField(choices=list(ACTIONS))
    # Bloco do guião a que a acção se refere; obrigatório fora de begin/start/message.
    block_id = serializers.CharField(max_length=80, required=False, default="", allow_blank=True)
    # Resposta a um momento aberto (answer) ou pergunta livre (message).
    text = serializers.CharField(max_length=4000, required=False, default="", allow_blank=True)
    # Respostas de um exercício (grade), por número de pergunta.
    answers = serializers.DictField(
        child=serializers.CharField(allow_blank=True, max_length=500), required=False, default=dict,
    )
    # "first" regista a tentativa; "retry" é uma repetição não registada.
    attempt = serializers.ChoiceField(choices=["first", "retry"], required=False, default="first")
    # Parte oral (spoken_turn / spoken_finish): a fase, o que o aluno disse e os
    # turnos anteriores; no fecho, a transcrição por fase.
    phase = serializers.IntegerField(min_value=1, max_value=20, required=False, default=1)
    transcript = serializers.CharField(max_length=2000, required=False, default="", allow_blank=True)
    history = serializers.ListField(
        child=serializers.DictField(child=serializers.CharField(max_length=2000, allow_blank=True)),
        required=False, default=list, max_length=40,
    )
    transcripts = serializers.DictField(
        child=serializers.CharField(max_length=2000, allow_blank=True), required=False, default=dict,
    )
    # Texto do aluno (writing): 1.ª entrega ou reescrita.
    stage = serializers.ChoiceField(choices=["first", "rewrite"], required=False, default="first")
    # Língua da interface: as explicações do feedback do texto vêm nela.
    ui_language = serializers.ChoiceField(
        choices=["en-GB", "en-US", "pt-PT", "pt-BR", "es"], required=False, default="en-GB",
    )

    def validate(self, attrs):
        """
        Verifica as regras que dependem da acção pedida.

        Exige `block_id` fora de begin/start/message; exige `text` em answer,
        message e writing; obriga as chaves de `answers` e de `transcripts` a
        serem números (com o máximo de 100 respostas); e obriga cada turno de
        `history` a ter apenas "role" (user ou assistant) e "content".
        """
        # action: a acção pedida, que decide que campos são obrigatórios.
        action = attrs["action"]
        if action not in ("begin", "start", "message") and not attrs["block_id"]:
            raise serializers.ValidationError({"block_id": "Required for this action."})
        if action in ("answer", "message", "writing") and not attrs["text"].strip():
            raise serializers.ValidationError({"text": "Required for this action."})
        if any(not key.isdigit() for key in attrs["answers"]) or len(attrs["answers"]) > 100:
            raise serializers.ValidationError({"answers": "Answer keys must be question numbers."})
        if any(not str(key).isdigit() for key in attrs["transcripts"]):
            raise serializers.ValidationError({"transcripts": "Keys must be numbers."})
        if any(set(turn) - {"role", "content"} or turn.get("role") not in ("user", "assistant")
               for turn in attrs["history"]):
            raise serializers.ValidationError({"history": "Each turn has a role (user/assistant) and content."})
        return attrs
