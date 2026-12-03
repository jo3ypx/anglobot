"""
api/models/user/interest.py

Interesses que o aluno escolhe no onboarding e que o perfil deixa alterar.

Esta tabela é um catálogo: não tem ligação ao aluno. O que o aluno escolheu
vive em UserProfile.interests, uma lista de slugs em JSON — a junção é por
texto, e um slug desactivado aqui continua guardado lá.

Servem a mudança de tema do free talk. Cada vez que o aluno abre o painel de
temas, o browser pede GET /api/chat/free-talk/topics/ (frontend:
hooks/chat/free_talk/useFreeTalk.ts:fetchTopics, sem cache), o
views/chat/chat.py:free_talk_topics lê os slugs deste perfil e o
services/chat/chat.py:free_talk_topics_generate pede ao modelo quatro temas a
partir deles. Tocar num tema escreve "Let's talk about: <tema>" na caixa, e a
secção TOPIC CHANGES do prompt de sistema diz ao bot para o abrir.

O tema escolhido assim **não** fica preso: só o `topic_hint` de uma conversa
aberta de fora (Word of the Day, Guardados, Suggested) entra na secção
CONVERSATION TOPIC do prompt, que manda o bot não deixar a conversa fugir dele.

As sugestões do Practice não lêem os interesses (selectors/practice/suggestions.py).
"""
from django.db import models


class Interest(models.Model):
    """Interesse seleccionável pelo aluno ("music", "sports", ...)."""

    # Identificador usado no código e guardado em UserProfile.interests.
    slug = models.SlugField(max_length=50, unique=True)
    # Texto apresentado ao aluno.
    label = models.CharField(max_length=100)
    # Nome do ícone Lucide React desenhado ao lado do texto; vazio não desenha
    # nenhum.
    icon = models.CharField(
        max_length=50, blank=True,
        help_text="Nome do ícone Lucide React (ex: Gamepad2, BookOpen)",
    )
    # Posição na lista apresentada no onboarding.
    order = models.PositiveIntegerField(default=0)
    # False retira o interesse das listas sem apagar a linha.
    active = models.BooleanField(default=True)

    class Meta:
        """Ordenação pela posição e nomes apresentados no admin."""
        ordering = ["order", "slug"]
        verbose_name = "Interest"
        verbose_name_plural = "Interests"

    def __str__(self):
        """Identificação da linha no admin: o texto apresentado."""
        return self.label
