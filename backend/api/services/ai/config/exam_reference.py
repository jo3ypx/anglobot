"""
api/services/ai/config/exam_reference.py

Como o modelo fala de exames ao aluno, numa regra partilhada por todas as
chamadas cujo texto chega ao ecrã: a resposta do bot durante uma lição, o
feedback de escrita e as justificações dos critérios do exame e do Progress
Check.

Os exercícios, os critérios de avaliação e a escala de pontuação são
adaptados dos exames de Cambridge English. O código regista essa origem onde
ela explica uma decisão — a contagem de palavras de uma key word
transformation (core/word_limit.py), a conversão da percentagem em pontuação
(models/exam/level_exam.py), os descritores dos critérios
(engines/writing_scoring.py e engines/speaking_scoring.py) e as durações dos
módulos (frontend lib/examDurations.ts).

Essa origem não é dita ao aluno: a app não certifica nada e o único exame de
que o bot fala é o exame de nível da própria app.
"""
from __future__ import annotations

# A regra vai escrita no prompt: sem ela o modelo nomeia o exame de origem.
NO_EXTERNAL_EXAM_RULE = (
    "Never name an external exam, exam board or scoring scale (Cambridge, IELTS, TOEFL and the like) "
    "to the learner. When a point matters for assessment, say it comes up in the level exam in this app."
)
