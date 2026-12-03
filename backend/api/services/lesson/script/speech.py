"""
api/services/lesson/script/speech.py

A única fala livre do modelo num step com guião, com um prompt curto (um
modelo de 8B segue-o sem se perder e sem encher o contexto):

- answer: resposta a uma pergunta que o aluno escreveu a meio do step, com o
  contexto do bloco actual (sem respostas de exercícios) e o que o step já
  ensinou (os cartões) como única fonte. O código corta as perguntas que o
  modelo faça (não pode inventar exercícios) e o motor junta a frase que leva
  de volta à tarefa. A regra de não inventar é dita **sempre**, e não só
  quando há cartões: presa ao bloco do `reference`, faltaria num step sem
  cartões, que é justamente onde o modelo tem menos onde se apoiar. Em A1 e A2,
  uma linha a mais prende o exemplo ao que o aluno já viu.

As reacções às respostas dos momentos abertos não são do modelo, que as dá
sem sentido: são frases fixas do código (open_checks.py). É também aqui que o
aluno vai parar quando responde ao bot depois de uma dessas falas — por isso o
prompt do `answer` leva a regra de dar razão ao aluno
quando ele mostra que o bot se enganou, e a de reconhecer inglês correcto que
não seja o da lição.

Tudo o resto que o bot diz é texto fixo do guião. Se o modelo falhar, answer
devolve uma frase fixa; o step nunca depende do modelo.

A parte oral e o texto do aluno (blocos "spoken" e "writing") usam os
serviços do Practice tal como estão: spoken_roleplay (a fala do bot em cada
fase, ao nível da unidade; o resumo é contado pelo código) e writing_feedback
(critérios com as citações verificadas). Passam por aqui para o motor continuar
sem chamar o modelo directamente. to_english traduz a mensagem de um aluno que
escreveu em português ou espanhol (a pista de voltar ao inglês).
"""
from __future__ import annotations

import logging
import re

from ...ai.config.exam_reference import NO_EXTERNAL_EXAM_RULE
from ...ai.engines.ollama_client import ollama_text

logger = logging.getLogger("anglobot.lesson_script")

# A resposta usada quando o modelo não responde a uma pergunta do aluno.
ANSWER_FALLBACK = "Good question! Let's look at it again after this part of the lesson."

# Um limite curto evita que o modelo continue a aula por conta própria.
MAX_ANSWER_CHARS = 600

# Níveis em que o exemplo dado pelo modelo tem de ficar dentro do que o aluno
# já viu: um exemplo acima do nível confunde tanto como um inventado.
BEGINNER_LEVELS = {"A1", "A2"}


def _without_questions(text: str) -> str:
    """Tira as frases que acabam em \"?\" — o modelo não pode fazer perguntas ao aluno."""
    sentences = re.split(r"(?<=[.!?])\s+", text.strip())
    return " ".join(sentence for sentence in sentences if not sentence.rstrip().endswith("?"))


# Marcadores de lacuna dos exercícios ("[[2]]"). O modelo às vezes copia-os
# para a resposta e, como o _clean troca os parêntesis rectos por curvos,
# chegariam ao aluno como "((2))". Saem da resposta e do que o modelo vê.
GAP_MARKER = re.compile(r"\[\[\s*\d+\s*\]\]|\(\(\s*\d+\s*\)\)")


def without_gap_markers(text: str, replacement: str = "___") -> str:
    """O texto com os marcadores de lacuna trocados por um espaço em branco."""
    return GAP_MARKER.sub(replacement, text or "")


# Frases por mensagem quando a resposta é dividida: um parágrafo comprido no
# chat é difícil de ler, sobretudo na conversa estreita ao lado da tarefa.
SENTENCES_PER_MESSAGE = 2


def split_reply(text: str) -> list[str]:
    """
    A resposta do bot em mensagens curtas, de duas frases cada: cinco ou seis
    frases numa mensagem só chegam ao chat como um bloco.

    Devolve [] quando não há nada para dizer.
    """
    clean = (text or "").strip()
    if not clean:
        return []
    sentences = [part.strip() for part in re.split(r"(?<=[.!?])\s+", clean) if part.strip()]
    return [
        " ".join(sentences[index : index + SENTENCES_PER_MESSAGE])
        for index in range(0, len(sentences), SENTENCES_PER_MESSAGE)
    ]


def _clean(text: str, limit: int) -> str:
    """
    Prepara texto do guião para ser dito: tira as marcas de lacuna, troca os
    parêntesis rectos por curvos e corta ao limite de caracteres, na última
    frase completa que couber. Devolve "" se nem uma frase couber.
    """
    # Primeiro os marcadores, depois os parêntesis rectos: ao contrário,
    # "[[2]]" já teria virado "((2))" e passava.
    text = without_gap_markers(text)
    text = " ".join(text.replace("[", "(").replace("]", ")").split())
    if len(text) <= limit:
        return text
    cut = text[:limit]
    end = max(cut.rfind("."), cut.rfind("!"))
    return cut[: end + 1] if end > 0 else ""


class ModelSpeaker:
    """Falas do modelo para um step: nível e variante do aluno."""

    def __init__(self, *, level: str, variant: str, ui_language: str = "en-GB"):
        """Guarda o nível e a variante do aluno, e a língua da interface."""
        self.level = level
        self.variant = variant
        # Língua da interface: as explicações do feedback do texto vêm nela.
        self.ui_language = ui_language

    def _ask(self, call: str, prompt: str) -> str:
        """
        Pede uma fala ao modelo e devolve o texto. Uma falha devolve "" em vez
        de levantar excepção: a lição continua sem a fala.
        """
        try:
            return ollama_text(
                call=call,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.6,
                top_p=0.9,
            )
        except Exception as exc:  # noqa: BLE001 — a lição nunca depende do modelo
            logger.warning("lesson script %s failed: %s", call, exc)
            return ""

    def spoken_turn(self, *, content: dict, phase: int, transcript: str, history: list[dict]) -> dict:
        """Fala do bot na fase `phase` da parte oral (spoken_roleplay_turn)."""
        from ...practice.spoken_roleplay import spoken_roleplay_turn

        return spoken_roleplay_turn(
            content=content, phase_number=phase, transcript=transcript, history=history, level=self.level,
        )

    def spoken_summary(self, *, content: dict, transcripts: dict[int, str]) -> dict:
        """Resumo da parte oral, contado pelo código (sem o modelo)."""
        from ...practice.spoken_roleplay import spoken_roleplay_summary

        return spoken_roleplay_summary(content=content, transcripts=transcripts, clear=None)

    def writing_feedback(self, *, content: dict, answer: str, stage: str) -> dict:
        """Feedback do texto do aluno (writing_feedback do Practice), ao nível da unidade."""
        from ...practice.writing_feedback import writing_feedback

        return writing_feedback(
            level=self.level, content=content, answer=answer, stage=stage, feedback_language=self.ui_language,
        )

    def answer(self, *, question: str, context: str, objective: str, reference: str = "") -> str:
        """
        Resposta do bot a uma pergunta livre do aluno durante a lição.

        Args:
            question: a pergunta do aluno.
            context: o que está no ecrã neste momento.
            objective: o objectivo do step.
            reference: conteúdo da ficha a que a resposta se deve cingir.
        """
        lines = [
            f"You are AngloBot, an English teacher in a lesson for a {self.level} learner "
            f"({'American' if self.variant == 'US' else 'British'} English).",
            f"Lesson goal: {objective}",
        ]
        if reference:
            lines += [
                "What the lesson has taught so far:",
                reference,
            ]
        lines += [
            "What the learner can see right now:",
            context or "(nothing)",
            # Fora do bloco do `reference`, que num step sem cartões (a
            # Introduction de uma unidade) vem vazio: é a única regra que prende
            # o modelo ao material da lição, e a fonte é o que está acima.
            "Use ONLY the lesson material above as your source. Never invent other rules, examples or "
            "facts, and never mention people, places or exercises that are not there.",
            f'The learner asks: "{question}"',
            "Answer in one to three short sentences, in very simple English, even if the learner wrote in "
            "another language. If they ask what to do, say what the task on screen asks of them, in your own "
            "words, in one sentence — do not start a conversation, do not act out a dialogue and do not give "
            "the answer. If they ask about a word or a rule, explain it with a short example built from the "
            "words in the lesson material above.",
            "Rules: do NOT ask any question; do not give a new exercise or a task; no lists, no markdown "
            "headings, no emoji; never write gap numbers or blanks (like [[2]] or ___) — say the words "
            "instead. If the lesson does not cover the question, say so in one sentence.",
            NO_EXTERNAL_EXAM_RULE,
            # Sem estas duas linhas o modelo tanto pode conceder como
            # insistir num erro seu, e tanto pode aceitar como corrigir inglês
            # correcto que não seja o da lição. "Never defend a previous
            # answer", lida solta, manda ceder a quem insiste — e ceder a um
            # aluno que está enganado é ensinar-lhe inglês errado: o "nunca
            # defender" fica preso ao caso em que o bot se enganou, e o ramo
            # seguinte trata o caso contrário.
            "If the learner shows that something you said before was wrong or did not apply to what they "
            "wrote, say so plainly in one sentence, agree with them and give the right version — never "
            "defend that answer and never repeat it unchanged.",
            "If instead the learner is the one who is mistaken, do not change your answer to please them: "
            "say what is right in one sentence, with a short example built from the lesson material above.",
            "If what the learner wrote is correct English, say so, even when it is not the wording the "
            "lesson teaches.",
        ]
        if self.level in BEGINNER_LEVELS:
            # Um exemplo acima do nível é tão inútil como um exemplo inventado.
            # Uma linha, não um parágrafo: o prompt é curto de propósito.
            lines.append(
                "This learner is a beginner: write short sentences in the present simple, and use only "
                "words that appear in the lesson material above."
            )
        reply = _without_questions(self._ask("lesson_script_answer", "\n".join(lines)))
        return _clean(reply, MAX_ANSWER_CHARS) or ANSWER_FALLBACK

    def to_english(self, *, text: str, language: str) -> str:
        """Como dizer em inglês a mensagem do aluno (\"\" quando não há tradução).

        A variante vai com o pedido: "de férias" é *on holiday* no UK e *on
        vacation* no US, e a pista na variante errada ensina o aluno a escrever
        fora do curso que está a fazer.
        """
        from ...translation.translation import translate_to_english

        return translate_to_english(text, language, self.variant)
