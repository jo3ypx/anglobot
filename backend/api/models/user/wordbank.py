"""
api/models/user/wordbank.py

Banco de palavras por nível e variante, importado das listas de referência pelo
comando load_word_bank. É a fonte de onde a palavra do dia é escolhida
(services/curriculum/dictionary.py).
"""
from django.db import models

from ..base import BaseModel


class WordBankEntry(BaseModel):
    """Palavra do banco de referência, com a classe gramatical, o nível e a variante."""

    # Classes gramaticais aceites no campo `word_type`.
    WORD_TYPE_CHOICES = [
        ("noun", "Noun"), ("verb", "Verb"), ("adjective", "Adjective"),
        ("adverb", "Adverb"), ("conjunction", "Conjunction"),
        ("preposition", "Preposition"), ("pronoun", "Pronoun"),
        ("determiner", "Determiner"), ("modal verb", "Modal Verb"),
        ("auxiliary verb", "Auxiliary Verb"), ("phrasal verb", "Phrasal Verb"),
        ("idiom", "Idiom"), ("exclamation", "Exclamation"),
        ("number", "Number"), ("article", "Article"),
    ]
    # Níveis CEFR aceites no campo `level`.
    LEVEL_CHOICES = [
        ("A1", "A1"), ("A2", "A2"), ("B1", "B1"),
        ("B2", "B2"), ("C1", "C1"), ("C2", "C2"),
    ]
    # Variantes de inglês aceites no campo `variant`.
    VARIANT_CHOICES = [("UK", "British English"), ("US", "American English")]
    # Listas de referência de onde as palavras foram importadas.
    SOURCE_LIST_CHOICES = [
        ("oxford_3000", "Oxford 3000"),
        ("oxford_5000", "Oxford 5000"),
        ("c2", "C2"),
    ]

    # A palavra ou expressão.
    word = models.CharField(max_length=100)
    # Classe gramatical (WORD_TYPE_CHOICES).
    word_type = models.CharField(max_length=30, choices=WORD_TYPE_CHOICES)
    # Nível CEFR em que a palavra é introduzida.
    level = models.CharField(max_length=10, choices=LEVEL_CHOICES)
    # Variante de inglês a que a entrada pertence.
    variant = models.CharField(max_length=10, choices=VARIANT_CHOICES)
    # True se a entrada for um phrasal verb.
    is_phrasal_verb = models.BooleanField(default=False)
    # True se a entrada for uma expressão idiomática.
    is_idiom = models.BooleanField(default=False)
    # Lista de referência de onde a palavra foi importada.
    source_list = models.CharField(max_length=20, choices=SOURCE_LIST_CHOICES)

    class Meta:
        """Uma entrada por (palavra, variante), com índices por nível e ordenação alfabética."""
        unique_together = ("word", "variant")
        indexes = [
            models.Index(fields=["level", "variant"]),
            models.Index(fields=["variant"]),
        ]
        ordering = ["word"]
        verbose_name = "Word Bank Entry"
        verbose_name_plural = "Word Bank Entries"

    def __str__(self):
        """Identificação da linha no admin: palavra, variante e nível."""
        return f"{self.word} ({self.variant}/{self.level})"
