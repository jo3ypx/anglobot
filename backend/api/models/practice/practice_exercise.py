"""
api/models/practice/practice_exercise.py — PracticeExercise

Banco de exercícios do Practice, transcritos de manuais por edição humana e
nunca gerados pelo LLM. É a fonte de todos os exercícios do Practice, em todos
os skills.

Segue a organização de ProgressCheckExercise (unit, variant, exercise_type,
content JSON, active), mas é um modelo separado e sem ligação a esse: um banco
serve para avaliar, este para praticar. Não há partes nem opções sorteadas: o
exercício a mostrar é escolhido por selectors/practice/practice_bank.py
(practice_bank_next), que prefere exercícios que o aluno ainda não fez.

O conteúdo é importado de ficheiros .txt por
management/commands/load_practice_exercises.py, onde cada exercise_type tem o
seu parser e o formato documentado.

`content` guarda também o que serve para corrigir e dar feedback (respostas,
respostas aceites, pistas e definições). practice_bank_next retira
essas chaves antes de devolver o exercício; qualquer outro código que sirva
`content` ao browser tem de fazer o mesmo. `source` não é preenchido pela importação e nunca é servido ao browser.
"""
from __future__ import annotations

from django.db import models

from ..base import BaseModel
from ..curriculum.curriculum import CurriculumUnit


class PracticeExercise(BaseModel):
    """Exercício do banco do Practice, ligado a uma unidade, variante e skill."""

    # Separador do Practice a que o exercício pertence.
    SKILL_CHOICES = [
        ("vocabulary", "Vocabulary"),
        ("grammar", "Grammar"),
        ("reading", "Reading"),
        ("listening", "Listening"),
        ("writing", "Writing"),
        ("speaking", "Speaking"),
    ]

    # Forma do exercício (não o tema). Só os tipos com parser em
    # load_practice_exercises.py (PARSERS) podem ser importados.
    EXERCISE_TYPE_CHOICES = [
        # Texto de leitura (um email ou um artigo com título) e perguntas de
        # escolha múltipla agrupadas em partes com instrução própria e exemplo
        # opcional já resolvido, com pista por pergunta.
        # content: {"topic", "instructions",
        # "source": {"type": "email", "from", "to", "text"} | {"type": "article", "title", "text"}
        #           | {"type": "articles", "texts": [{"title", "text"}]} (vários textos; cada parte com "text": índice),
        # "parts": [{"instructions", "example": {"stem", "options", "answer"} | None}],
        # "questions": [{"number", "part", "stem" | None, "options": {"A": ..., ...},
        # "answer", "clue"}]}.
        ("reading_multiple_choice", "Reading — Multiple Choice"),
        # Texto de leitura com perguntas de resposta aberta, sem resposta fixa,
        # avaliadas pelo LLM numa chamada própria. Ainda sem formato .txt; a
        # forma de content fica definida com o parser.
        ("reading_open_response", "Reading — Open Response"),
        # Frases (ou diálogos curtos) com uma lacuna [[N]] e 2 a 4 opções, uma
        # certa, com exemplo opcional já resolvido, pista por pergunta e, para o
        # feedback, a definição de cada opção (obrigatória em vocabulary).
        # content: {"topic", "instructions",
        # "example": {"stem", "options": {"A": ..., ...}, "answer"} | None,
        # "questions": [{"number", "stem" | "dialogue": [{"speaker", "text"}],
        # "options": {"A": ..., ...}, "answer", "clue"}],
        # "glosses": {palavra: definição} | None}.
        ("gap_multiple_choice", "Gap Multiple Choice"),
        # Frases (ou diálogos) com uma lacuna [[N]] cada, a completar com as
        # palavras de uma caixa, cada palavra usada uma vez; exemplo opcional
        # já resolvido, pista por pergunta e definição de cada palavra
        # (obrigatória em vocabulary). Um item com duas lacunas tem a segunda
        # como pergunta à parte, com part_of = número da primeira.
        # content: {"topic", "instructions", "box": [palavra],
        # "example": {"stem", "answer"} | None,
        # "questions": [{"number", "stem" | "dialogue": [{"speaker", "text"}] | "part_of", "answer", "clue"}],
        # "glosses": {palavra: definição} | None}.
        ("gap_word_box", "Gap Word Box"),
        # Frases (ou diálogos) com uma ou duas lacunas cada, a preencher por
        # escrito com a forma certa de um verbo de uma caixa, cada verbo pedido
        # por um item; exemplo opcional já resolvido ([[0]]), respostas
        # alternativas aceites e pista por lacuna.
        # content: {"topic", "instructions", "box": [verbo],
        # "example": {"stem", "answer", "box_verb"} | None,
        # "items": [{"number", "stem" | "dialogue": [{"speaker", "text"}], "gaps": [lacuna]}],
        # "questions": [{"number", "answer", "accepted": [resposta], "clue"}],
        # "item_verbs": {"<item>": verbo}}.
        # "item_verbs" é conteúdo de correcção: diz o verbo de cada item e só
        # chega ao aluno no fim (HIDDEN_CONTENT_KEYS).
        ("gap_verb_box", "Gap Verb Box"),
        # Blocos de palavras desordenados a pôr pela ordem certa para formar
        # uma frase, com exemplo opcional já resolvido e pista por pergunta.
        # content: {"topic", "instructions",
        # "example": {"words": [bloco], "punctuation", "answer"} | None,
        # "questions": [{"number", "words": [bloco], "punctuation", "answer", "clue"}]}.
        ("word_order", "Word Order"),
        # Palavras com as letras trocadas, uma por frase, a pôr pela ordem certa
        # para completar a lacuna [[N]]. As letras ficam pela ordem impressa no
        # livro; a resposta pode ter mais de uma palavra ("the UK") e compara-se
        # só pelas letras, sem espaços nem pontos. Exemplo opcional já
        # resolvido e pista por pergunta.
        # content: {"topic", "instructions",
        # "example": {"stem", "letters": [letra], "answer"} | None,
        # "questions": [{"number", "stem", "letters": [letra], "answer", "clue"}]}.
        ("letter_order", "Letter Order"),
        # Frases com erros (maiúsculas, pontuação ou gramática) a corrigir; a
        # frase já vem escrita na caixa de resposta. A correcção compara a
        # frase inteira com maiúsculas e pontuação; uma frase pode já estar
        # certa (a resposta é ela própria). Exemplo opcional já corrigido e
        # pista por pergunta.
        # content: {"topic", "instructions",
        # "example": {"sentence", "answer"} | None,
        # "questions": [{"number", "sentence", "answer", "accepted": [frase], "clue"}]}.
        ("sentence_correction", "Sentence Correction"),
        # Excertos de uma explicação, pela ordem impressa no livro, a pôr pela
        # ordem certa: cada excerto leva a posição que lhe pertence, um deles
        # pode já vir dado (o do GIVEN:) e cada posição é usada uma só vez.
        # content: {"topic", "instructions",
        # "excerpts": [{"number", "text"}],
        # "given": {"number", "position"} | None,
        # "questions": [{"number", "answer": posição como texto, "clue"}]}.
        ("excerpt_order", "Excerpt Order"),
        # Frases soltas com a mesma escolha para todas (por exemplo, se um
        # conselho é bom ou mau), mostradas numa tabela com uma coluna por
        # opção; exemplo opcional já resolvido e pista por frase.
        # content: {"topic", "instructions", "heading", "options": {"A": ..., ...},
        # "example": {"stem", "answer"} | None,
        # "questions": [{"number", "stem", "options", "answer", "clue"}]}.
        ("statement_choice", "Statement Choice"),
        # Correspondência: itens (perguntas, frases, expressões) e opções A–K
        # listadas uma vez; cada opção serve no máximo um item, o exemplo
        # incluído; "exchange" diz se cada par é uma troca de falas (mostrada
        # no fim como diálogo A/B). Pista por item e explicação opcional das
        # letras erradas.
        # content: {"topic", "instructions", "options": {"A": ..., ...}, "exchange": bool,
        # "dialogues": [[{"speaker", "text"}]] | None (os diálogos de onde vêm as
        # opções, com as partes sublinhadas __…__ pela ordem das letras),
        # "example": {"stem", "answer"} | None,
        # "questions": [{"number", "stem", "answer", "clue"}]}.
        ("matching", "Matching"),
        # Frases a que falta uma palavra ou expressão, a colocar no sítio certo,
        # com exemplo opcional já resolvido, posições alternativas aceites e
        # pista por pergunta.
        # content: {"topic", "instructions",
        # "example": {"sentence", "word", "answer"} | None,
        # "questions": [{"number", "sentence", "word", "answer", "accepted": [frase], "clue"}]}.
        ("word_insertion", "Word Insertion"),
        # Texto ou diálogo com lacunas a preencher por escrito com a forma certa
        # do verbo entre parênteses, com exemplo opcional já resolvido ([[0]]),
        # respostas alternativas aceites e pista por pergunta.
        # content: {"topic", "instructions", "lines": [{"speaker": str | None, "text"}],
        # "example": {"verb", "answer"} | None,
        # "questions": [{"number", "verb", "answer", "accepted": [resposta], "clue"}]}.
        ("gap_verb_form", "Gap Verb Form"),
        # Texto ou diálogo com lacunas, cada uma com 2 a 4 opções e uma certa,
        # com exemplo opcional já resolvido ([[0]]) e pista por pergunta.
        # content: {"topic", "instructions", "lines": [{"speaker": str | None, "text"}],
        # "example": {"options": {"A": ..., ...}, "answer"} | None,
        # "questions": [{"number", "options": {"A": ..., ...}, "answer", "clue"}]}.
        ("dialogue_multiple_choice", "Dialogue Multiple Choice"),
        # Tarefa de escrita aberta, sem resposta fixa: enunciado com tópicos
        # opcionais e texto de apoio opcional a que a tarefa se refere.
        # content: {"topic", "instructions",
        # "source": {"type": "article", "title", "sections": [{"heading": str | None, "text"}]} | None,
        # "task", "task_text": [parágrafo] | None (excerto a que a tarefa responde),
        # "notes": [tópico] | None}.
        ("guided_writing", "Guided Writing"),
        # Parte oral de uma secção de speaking: conversa com o bot por fases, em
        # que o aluno diz as expressões da secção. Sem correcção automática: o
        # bot fala pelo endpoint de turno e o resumo do fim (expressões ditas,
        # fases completas) é feito pelo código sobre a transcrição.
        # content: {"topic", "instructions", "situation", "role_bot",
        # "role_student", "targets": [expressão],
        # "model": [{"speaker", "text"}],
        # "phases": [{"number", "task", "targets": [expressão]}]}.
        ("spoken_roleplay", "Spoken Roleplay"),
        # Áudio com transcrição e perguntas de escolha múltipla em partes, cada
        # uma com instrução e exemplo opcional já resolvido. Um áudio para o
        # exercício todo, ou um áudio e uma transcrição por parte (audio.file a
        # None, audio_file em cada parte e part em cada fala). O .txt e os
        # áudios ficam numa pasta própria (<nome>/<nome>.txt).
        # content: {"topic", "instructions", "audio": {"file" | None, "plays_allowed"},
        # "transcript": [{"speaker", "text", "part"?}],
        # "parts": [{"instructions", "example": {"stem", "options", "answer"} | None, "audio_file"?}],
        # "questions": [{"number", "part", "stem", "options", "answer", "clue"}]}.
        # Uma parte de caixa tem "box"; uma parte de escrita tem "write": True e as
        # suas perguntas, sem opções, trazem "accepted".
        ("listening_multiple_choice", "Listening — Multiple Choice"),
        # Key word transformation (formato do exame de Proficiency, notação do
        # Progress Check): frase original, palavra-chave e frase-modelo com a
        # lacuna "..........." a completar com 3 a 8 palavras que incluem a
        # palavra-chave, sem mudar o sentido. Pista por pergunta.
        # content: {"topic", "instructions", "word_limits": [mín, máx],
        # "questions": [{"number", "sentence", "keyword", "template",
        # "answer", "accepted": [resposta], "clue"}]}.
        ("key_word_transformation", "Key Word Transformation"),
        # Formação de palavras (notação do exame): texto com título e lacunas
        # [[N:BASE]]; o aluno escreve a palavra derivada da base. Exemplo
        # opcional [[0:BASE]] resolvido no sítio; pista por lacuna.
        # content: {"topic", "instructions", "title", "text",
        # "example": {"base", "answer"} | None,
        # "questions": [{"number", "base", "answer", "accepted", "clue"}]}.
        ("word_formation", "Word Formation"),
        # Gapped sentences: três frases por item com a mesma lacuna; a mesma
        # palavra completa as três. Pista por item.
        # content: {"topic", "instructions",
        # "questions": [{"number", "sentences": [frase com [[N]]], "answer", "accepted", "clue"}]}.
        ("gapped_sentences", "Gapped Sentences"),
        # Long turn falado (formato do exame de Proficiency): o aluno fala cerca
        # de dois minutos sobre a pergunta de um cartão, o bot responde como o
        # outro candidato e segue-se uma discussão. Sem correcção automática: o
        # resumo do fim é contado pelo código sobre a transcrição.
        # content: {"topic", "instructions", "card": {"title", "bullets": [ideia]},
        # "speaking_seconds", "role_bot", "phases": [{"number", "task"}],
        # "possible_answer": [{"speaker", "text"}] | None}.
        ("spoken_long_turn", "Spoken Long Turn"),
    ]

    # Unidade a que o exercício pertence.
    unit = models.ForeignKey(
        CurriculumUnit,
        on_delete=models.CASCADE,
        related_name="practice_exercises",
    )
    # Variante de inglês do exercício.
    variant = models.CharField(
        max_length=10,
        default="UK",
        db_index=True,
        help_text="English variant (UK / US).",
    )
    # Separador do Practice a que o exercício pertence (SKILL_CHOICES).
    skill = models.CharField(
        max_length=20,
        choices=SKILL_CHOICES,
        db_index=True,
        help_text=(
            "A que separador do Practice pertence (My Reading, My "
            "Listening, ...)."
        ),
    )
    # Forma do exercício (EXERCISE_TYPE_CHOICES).
    exercise_type = models.CharField(
        max_length=40,
        choices=EXERCISE_TYPE_CHOICES,
    )
    # Conteúdo do exercício, incluindo as respostas e o material de feedback.
    content = models.JSONField(
        default=dict,
        help_text="Conteúdo do exercício. Forma exacta por exercise_type — ver EXERCISE_TYPE_CHOICES.",
    )
    # Citação do manual de origem; não é preenchida pela importação nem servida
    # ao frontend.
    source = models.CharField(
        max_length=255,
        blank=True,
        help_text=(
            "Citação editorial (manual + página/exercício), só para uso "
            "interno — nunca servir ao frontend tal como está guardado "
            "aqui (ver docstring do módulo)."
        ),
    )
    # Chave do ficheiro de origem: identifica o exercício entre importações.
    fixture_key = models.CharField(
        max_length=255,
        unique=True,
        help_text=(
            "Caminho do ficheiro de origem relativo à pasta de fixtures do "
            "Practice (ex: 'my_vocabulary/B1/uk/unit_1/common_adjectives_01.txt'). "
            "Identifica o exercício entre importações: reimportar o mesmo "
            "ficheiro actualiza este registo."
        ),
    )
    # False retira o exercício do Practice sem apagar a linha.
    active = models.BooleanField(default=True, db_index=True)

    class Meta:
        """Ordenação por unidade, variante e skill, com o índice da escolha de exercício."""

        ordering = ["unit", "variant", "skill", "id"]
        indexes = [
            models.Index(fields=["unit", "variant", "skill"]),
        ]
        verbose_name = "Practice Exercise"
        verbose_name_plural = "Practice Exercises"

    def __str__(self):
        """Identificação da linha no admin: unidade, variante, skill e forma do exercício."""
        return f"{self.unit.code} {self.variant} — {self.get_skill_display()} ({self.exercise_type})"
