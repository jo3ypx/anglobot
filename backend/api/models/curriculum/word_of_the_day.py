"""
api/models/curriculum/word_of_the_day.py

api/models/curriculum/word_of_the_day.py

Palavra do dia já escolhida, guardada uma vez por (data, nível, variante):
todos os alunos do mesmo nível e da mesma variante veem a mesma palavra no
mesmo dia, e recarregar a página não a muda.

services/curriculum/dictionary.py:get_word_of_the_day consulta esta tabela
primeiro e só escolhe uma palavra nova (gravando-a aqui) se ainda não houver
entrada para o dia.

regenerate_word_of_the_day() substitui a entrada do dia por outra; é o que o
botão de refresh manual do frontend chama, botão esse que só aparece com o
feature flag "word_of_the_day_manual_refresh" ligado (models/system/feature_flag.py).
"""
from __future__ import annotations

from django.db import models

from ..base import BaseModel


class WordOfTheDayEntry(BaseModel):
    """Palavra do dia de uma combinação (data, nível, variante), com tudo o que a página mostra."""

    # Dia a que a entrada pertence (data local do aluno, ver UserProfile.timezone).
    date = models.DateField(db_index=True)
    # Nível CEFR do ALUNO a quem esta entrada se destina, e parte da chave
    # única: é o grupo a que a palavra do dia é servida, não o nível da palavra.
    level = models.CharField(max_length=10)
    # Nível CEFR da PRÓPRIA palavra, como está no WordBankEntry. Pode ser o
    # nível acima do `level`: o LEVEL_POOL de services/curriculum/dictionary.py
    # sorteia entre o nível do aluno e o seguinte, para a palavra do dia puxar
    # um pouco. Sem este campo não havia como distinguir uma coisa da outra.
    # Vazio nas entradas anteriores à migração que o acrescentou.
    word_level = models.CharField(max_length=10, blank=True, default="")
    # Variante de inglês ("UK" ou "US").
    variant = models.CharField(max_length=10, default="UK")

    # A palavra ou expressão escolhida.
    word = models.CharField(max_length=255)
    # Transcrição fonética, quando existe.
    phonetic = models.CharField(max_length=100, blank=True)
    # Classe gramatical ("noun", "verb", ...).
    type = models.CharField(max_length=50, blank=True)
    # Forma de plural, quando aplicável.
    plural = models.CharField(max_length=255, blank=True)
    # Lista de definições, pela ordem em que são mostradas.
    definitions = models.JSONField(default=list, blank=True)
    # Lista de frases de exemplo, pela ordem em que são mostradas.
    examples = models.JSONField(default=list, blank=True)
    # True se a entrada for um phrasal verb.
    is_phrasal_verb = models.BooleanField(default=False)
    # True se a entrada for uma expressão idiomática.
    is_idiom = models.BooleanField(default=False)
    # Lista de origem da palavra ("oxford_3000", "oxford_5000", "c2").
    source_list = models.CharField(max_length=20, blank=True)
    # Origem das definições e exemplos (ver services/curriculum/dictionary.py).
    source = models.CharField(max_length=30, blank=True)
    # Quantas vezes a geração desta entrada acabou sem definição nenhuma — nem
    # dicionário nem modelo. Fica na linha depois de uma tentativa correr bem:
    # `source` diz de onde veio a definição que está cá, e isto diz quantas
    # vezes não veio nenhuma.
    failed_attempts = models.PositiveSmallIntegerField(default=0)

    class Meta:
        """Uma entrada por (data, nível, variante), com índice e ordem da mais recente para a mais antiga."""
        unique_together = ("date", "level", "variant")
        indexes = [
            models.Index(fields=["date", "level", "variant"]),
        ]
        ordering = ["-date"]
        # Sem isto o Django forma o plural com um "s" no fim e a navegação do
        # admin mostra "Word of the day entrys".
        verbose_name = "Word of the Day"
        verbose_name_plural = "Words of the Day"

    def __str__(self) -> str:
        """Identificação da linha no admin: palavra, nível, variante e data."""
        return f"{self.word} ({self.level}/{self.variant}, {self.date})"

    def to_response_dict(self) -> dict:
        """
        Converte a entrada no dicionário devolvido pelo endpoint da palavra do dia.

        Returns:
            Um dicionário com a palavra e as suas marcas. "example" é o primeiro
            elemento de `examples` (ou ""), mantido a par da lista completa.
        """
        return {
            "word": self.word,
            "phonetic": self.phonetic,
            "type": self.type,
            "level": self.level,
            "word_level": self.word_level,
            "variant": self.variant,
            "definitions": self.definitions,
            "examples": self.examples,
            "example": self.examples[0] if self.examples else "",
            "plural": self.plural,
            "is_phrasal_verb": self.is_phrasal_verb,
            "is_idiom": self.is_idiom,
            "source_list": self.source_list,
            "source": self.source,
        }
