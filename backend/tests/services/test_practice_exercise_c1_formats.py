"""
tests/services/test_practice_exercise_c1_formats.py

Testes dos formatos do banco do Practice acrescentados para o C1
(management/commands/load_practice_exercises.py e
services/practice/bank_grading.py), sem BD:
1. TEXT: no gap_word_box (texto ou diálogo com as lacunas no sítio);
2. texto de apoio e HINT: (letras fixas antes da caixa) no gap_verb_form;
3. lacuna sem verbo no gap_verb_form (resposta curta);
4. tipo matching (opções A–K uma vez, cada uma usada no máximo uma vez);
5. post de fórum na tarefa do guided_writing e modelo como comentário;
6. parágrafos numerados [N] num artigo do reading;
7. parte de correspondência do reading com OPTIONS: (até 6, cada uma uma vez).
Cada formato tem a lista de desvios que o loader recusa.
"""
import pytest

from api.management.commands.load_practice_exercises import (
    PracticeFileError,
    _parse_gap_verb_form,
    _parse_gap_word_box,
    _parse_guided_writing,
    _parse_matching,
    _parse_reading_multiple_choice,
)
from api.selectors.practice.practice_bank import content_for_learner
from api.services.practice.bank_grading import grade_exercise


def _rejects(parser, broken: dict[str, str]) -> None:
    """Confirma que o parser recusa cada um dos textos dados com `PracticeFileError`."""
    for label, text in broken.items():
        with pytest.raises(PracticeFileError):
            parser(text)
            raise AssertionError(f"não recusou: {label}")


# Exercício de caixa de palavras com TEXT:, um exemplo e glosas.
WORD_BOX_TEXT = """TYPE: gap_word_box
TOPIC: Adverbs
INSTRUCTIONS: Select a gap, then select the word from the box that completes the text.

BOX: simply | extremely | clearly

TEXT:
Whether you are a student or [[0]] a tourist, English has become a(n) [[1]] important skill.
[[2]], not all students can afford it.

QUESTIONS:
1:
CLUE: The gap comes before an adjective.

2:
CLUE: The gap starts the sentence.

ANSWERS: 0=simply | 1=extremely | 2=clearly
GLOSSES: simply=only | extremely=very | clearly=in a way that is easy to see
"""

# O mesmo formato com o TEXT: em diálogo e uma pergunta com HINT:.
WORD_BOX_DIALOGUE = """TYPE: gap_word_box
TOPIC: Expressing yourself in an inexact way
INSTRUCTIONS: Select a gap, then select the expression from the box that completes the conversation.

BOX: sort of | loads of | give or take

TEXT:
TIM: This is [[0]] my first report.
TIM: You've done [[1]] them since then.
HARRY: Twenty years. [[2]] a couple.

QUESTIONS:
1:
CLUE: A large number.

2:
HINT: g…e
CLUE: Approximately.

ANSWERS: 0=sort of | 1=loads of | 2=give or take
"""


class GapWordBoxTextTests:
    """O campo TEXT: do `gap_word_box`: texto corrido, diálogo, exemplo e letras fixas."""
    def test_le_texto_com_lacunas_e_exemplo_no_sitio(self):
        """
        As linhas saem sem falante, a lacuna 0 vira exemplo e as perguntas ficam sem enunciado.
        """
        content = _parse_gap_word_box(WORD_BOX_TEXT)
        assert content["lines"] == [
            {"speaker": None, "text": "Whether you are a student or [[0]] a tourist, English has become a(n) [[1]] important skill."},
            {"speaker": None, "text": "[[2]], not all students can afford it."},
        ]
        assert content["example"] == {"answer": "simply"}
        assert [(q["number"], q["answer"]) for q in content["questions"]] == [(1, "extremely"), (2, "clearly")]
        assert all("stem" not in q and "dialogue" not in q for q in content["questions"])

    def test_le_dialogo_com_hint(self):
        """Um TEXT: em diálogo guarda o falante de cada linha e o HINT: da pergunta."""
        content = _parse_gap_word_box(WORD_BOX_DIALOGUE)
        assert [line["speaker"] for line in content["lines"]] == ["TIM", "TIM", "HARRY"]
        assert content["questions"][1]["hint"] == "g…e"

    def test_sem_exemplo_comeca_em_1(self):
        """Sem lacuna 0, o exemplo fica nulo."""
        text = WORD_BOX_TEXT.replace("or [[0]] a tourist", "or a tourist").replace("0=simply | ", "")
        text = text.replace("BOX: simply | ", "BOX: ").replace("simply=only | ", "")
        content = _parse_gap_word_box(text)
        assert content["example"] is None

    def test_recusa_desvios(self):
        """
        O leitor recusa TEXT: antes de BOX:, EXAMPLE: e BUBBLE: dentro do TEXT:, perguntas com
        enunciado, lacunas fora de ordem, em falta ou mal escritas, mistura de falantes com texto
        corrido, falta de CLUE:, TEXT: vazio e HINT: que não bate com a resposta.
        """
        _rejects(_parse_gap_word_box, {
            "TEXT: antes de BOX:": WORD_BOX_TEXT.replace("BOX: simply | extremely | clearly\n\nTEXT:", "TEXT:"),
            "TEXT: com EXAMPLE:": WORD_BOX_TEXT.replace("TEXT:\n", "EXAMPLE: It's [[0]].\nTEXT:\n"),
            "EXAMPLE: dentro do TEXT:": WORD_BOX_TEXT.replace("QUESTIONS:\n1:", "EXAMPLE: It's [[0]].\n\nQUESTIONS:\n1:"),
            "BUBBLE: dentro do TEXT:": WORD_BOX_TEXT.replace("QUESTIONS:\n1:", "BUBBLE: Hi.\n\nQUESTIONS:\n1:"),
            "pergunta com texto": WORD_BOX_TEXT.replace("1:\nCLUE: The gap comes", "1: It's [[1]].\nCLUE: The gap comes"),
            "lacunas fora de ordem": WORD_BOX_TEXT.replace("a(n) [[1]]", "a(n) [[2]]").replace("[[2]], not", "[[1]], not"),
            "lacuna em falta": WORD_BOX_TEXT.replace("[[2]], not", "Sadly, not"),
            "lacuna mal escrita": WORD_BOX_TEXT.replace("a(n) [[1]]", "a(n) [[1]"),
            "mistura falantes e texto": WORD_BOX_DIALOGUE.replace("HARRY: Twenty", "Twenty"),
            "sem CLUE:": WORD_BOX_TEXT.replace("CLUE: The gap starts the sentence.\n", ""),
            "TEXT: vazio": WORD_BOX_TEXT.split("TEXT:")[0] + "TEXT:\n\nQUESTIONS:\n1:\nCLUE: x\nANSWERS: 1=simply\n",
            "HINT: que não bate": WORD_BOX_DIALOGUE.replace("HINT: g…e", "HINT: s…t"),
        })


# Exercício de forma da palavra com texto de apoio e letras fixas em HINT:.
NOUN_FORMS = """TYPE: gap_verb_form
TOPIC: Noun forms
INSTRUCTIONS: Read the text. Then type the rest of each word to complete the sentences.

SOURCE_TITLE: DEGREE IN MEDICINE
SOURCE_TEXT:
Our very competent and dedicated staff.

Participants must be highly motivated.

TEXT:
An advanced level of English is an absolute [[0]] on this course.

Our teachers show great [[1]] to the course.

[[2]] is never a problem for our students.

QUESTIONS:
1:
HINT: d
CLUE: The text says the staff are "dedicated".

2:
HINT: M
CLUE: The text says participants must be "highly motivated".

ANSWERS: 0=necessity | 1=dedication | 2=Motivation
"""

# O mesmo formato sem texto de apoio, com uma lacuna sem verbo (resposta curta).
SHORT_ANSWER = """TYPE: gap_verb_form
TOPIC: The perfect aspect
INSTRUCTIONS: Type the correct form of the verb in brackets to complete the conversation.

TEXT:
ROBERT: [[1]] (you/ever/have) a job in the hotel industry before?
SONIA: Yes, I [[2]]. I worked in a hotel in Málaga.

QUESTIONS:
1:
CLUE: Life experience up to now.

2:
CLUE: The short answer repeats the auxiliary of the question.

ANSWERS: 1=Have you ever had | 2=have
"""


class GapVerbFormSourceAndHintTests:
    """O texto de apoio e as letras fixas do `gap_verb_form`, e as lacunas sem verbo."""
    def test_le_texto_de_apoio_e_letras_fixas(self):
        """
        O SOURCE_* vira um texto de apoio do tipo artigo, os HINT: ficam nas perguntas e as lacunas
        com letras fixas não têm verbo.
        """
        content = _parse_gap_verb_form(NOUN_FORMS)
        assert content["source"] == {
            "type": "article", "title": "DEGREE IN MEDICINE",
            "text": "Our very competent and dedicated staff.\n\nParticipants must be highly motivated.",
        }
        assert [q["hint"] for q in content["questions"]] == ["d", "M"]
        assert [q["verb"] for q in content["questions"]] == [None, None]
        assert content["example"] == {"verb": None, "answer": "necessity"}
        assert [line["conversation"] for line in content["lines"]] == [0, 1, 2]

    def test_sem_texto_de_apoio_o_source_e_none(self):
        """Sem SOURCE_*, o texto de apoio fica nulo."""
        content = _parse_gap_verb_form(SHORT_ANSWER)
        assert content["source"] is None

    def test_lacuna_sem_verbo_e_resposta_curta(self):
        """Uma lacuna sem verbo entre parênteses aceita a resposta curta e não leva HINT:."""
        content = _parse_gap_verb_form(SHORT_ANSWER)
        assert [(q["verb"], q["answer"]) for q in content["questions"]] == [("you/ever/have", "Have you ever had"), (None, "have")]
        assert "hint" not in content["questions"][1]

    def test_recusa_desvios(self):
        """
        O leitor recusa SOURCE_TITLE: ou SOURCE_TEXT: vazios, falta de SOURCE_TEXT:, lacunas no
        texto de apoio, SOURCE_TEXT: sem TEXT:, HINT: que não é o início da resposta, com a palavra
        toda, com reticências, depois da CLUE: ou numa lacuna com verbo, alternativas que não
        começam pelo HINT:, e duas lacunas sem verbo na mesma linha.
        """
        _rejects(_parse_gap_verb_form, {
            "SOURCE_TITLE: vazio": NOUN_FORMS.replace("SOURCE_TITLE: DEGREE IN MEDICINE", "SOURCE_TITLE:"),
            "sem SOURCE_TEXT:": NOUN_FORMS.replace("SOURCE_TEXT:\n", ""),
            "SOURCE_TEXT: vazio": NOUN_FORMS.split("SOURCE_TEXT:")[0] + "SOURCE_TEXT:\n\nTEXT:" + NOUN_FORMS.split("TEXT:\n", 2)[2],
            "lacuna no SOURCE_TEXT:": NOUN_FORMS.replace("dedicated staff.", "[[9]] staff."),
            "SOURCE_TEXT: sem TEXT:": NOUN_FORMS.replace("TEXT:\nAn advanced", "An advanced"),
            "HINT: que não é o início": NOUN_FORMS.replace("HINT: d\n", "HINT: e\n"),
            "HINT: com a palavra toda": NOUN_FORMS.replace("HINT: d\n", "HINT: dedication\n"),
            "HINT: com reticências": NOUN_FORMS.replace("HINT: d\n", "HINT: d…n\n"),
            "HINT: depois da CLUE:": NOUN_FORMS.replace("HINT: d\nCLUE: The text says the staff are \"dedicated\".", "CLUE: x\nHINT: d"),
            "HINT: numa lacuna com verbo": SHORT_ANSWER.replace("1:\nCLUE:", "1:\nHINT: H\nCLUE:"),
            "alternativa que não começa pelo HINT:": NOUN_FORMS + "ACCEPTED: 1=commitment\n",
            "duas lacunas sem verbo na mesma linha": SHORT_ANSWER.replace("Yes, I [[2]].", "Yes, I [[2]] [[3]].").replace(
                "ANSWERS: 1=Have you ever had | 2=have", "3:\nCLUE: x\n\nANSWERS: 1=Have you ever had | 2=have | 3=had",
            ),
        })


# Exercício de correspondência com troca de falas, exemplo e explicações de opção errada.
MATCHING = """TYPE: matching
TOPIC: Expressing yourself in an inexact way
INSTRUCTIONS: Select the response that matches each question. **Use each response once.**

OPTIONS: A=Something to do with our Internet connection. | B=Well, words to that effect. | C=Oh, whatshername, the girl with the red hair. | D=Sure! I've got loads of them!
EXCHANGE: yes

EXAMPLE: Who lent you this book?
EXAMPLE_ANSWER: C

QUESTIONS:
1: Can I borrow one of these pencils?
CLUE: A question about having many of something.

2: What was that phone call about?
CLUE: A question about a topic.

ANSWERS: 1=D | 2=A
"""


class MatchingTests:
    """O tipo `matching`: opções, exemplo, correcção por letra e o que o aluno vê."""
    def test_le_opcoes_exemplo_e_perguntas(self):
        """
        As opções saem por letra, a troca de falas fica marcada e as explicações de opção errada
        ficam só nas perguntas que as trazem.
        """
        content = _parse_matching(MATCHING)
        assert list(content["options"]) == ["A", "B", "C", "D"]
        assert content["exchange"] is True
        assert content["example"] == {"stem": "Who lent you this book?", "answer": "C"}
        assert [(q["number"], q["answer"]) for q in content["questions"]] == [(1, "D"), (2, "A")]

    def test_exchange_e_exemplo_sao_opcionais(self):
        """Sem EXCHANGE: e sem EXAMPLE:, a troca fica falsa e o exemplo nulo."""
        text = MATCHING.replace("EXCHANGE: yes\n", "").replace("EXAMPLE: Who lent you this book?\nEXAMPLE_ANSWER: C\n", "")
        content = _parse_matching(text)
        assert content["exchange"] is False
        assert content["example"] is None

    def test_o_aluno_nao_ve_respostas(self):
        """
        O conteúdo para o aluno traz só o número e o enunciado de cada pergunta, mais as opções.
        """
        visible = content_for_learner(_parse_matching(MATCHING))
        assert all(set(q) == {"number", "stem"} for q in visible["questions"])
        assert visible["options"]["A"].startswith("Something")

    def test_correccao_por_letra_com_nova_tentativa(self):
        """
        A correcção ignora maiúsculas, permite nova tentativa sem revelar a resposta e devolve a
        explicação da opção escolhida; a segunda tentativa certa fecha o exercício.
        """
        content = _parse_matching(MATCHING)
        first = grade_exercise("matching", content, {"1": "d", "2": "B"}, reveal=False)
        assert [r["correct"] for r in first["results"]] == [True, False]
        assert first["results"][1]["retry_allowed"] is True
        assert first["results"][1]["correct_answer"] is None
        final = grade_exercise("matching", content, {"1": "D", "2": "A"}, reveal=True)
        assert final["all_correct"] and final["final"]

    def test_recusa_desvios(self):
        """
        O leitor recusa a falta de OPTIONS:, letras fora de ordem, uma só opção, opções repetidas,
        EXCHANGE: com outro valor, EXAMPLE: sem resposta ou com resposta fora das opções, perguntas
        sem texto ou sem CLUE:, letras repetidas ou fora das opções nas respostas, resposta igual à
        do exemplo, falta de uma resposta.
        """
        _rejects(_parse_matching, {
            "sem OPTIONS:": MATCHING.replace("OPTIONS: ", "CHOICES: "),
            "letras fora de ordem": MATCHING.replace("B=Well", "C=Well").replace("| C=Oh", "| B=Oh"),
            "uma só opção": MATCHING.split("OPTIONS:")[0] + "OPTIONS: A=x\nQUESTIONS:\n1: y\nCLUE: z\nANSWERS: 1=A\n",
            "opções repetidas": MATCHING.replace("B=Well, words to that effect.", "B=Something to do with our Internet connection."),
            "EXCHANGE: com outro valor": MATCHING.replace("EXCHANGE: yes", "EXCHANGE: no"),
            "EXAMPLE: sem EXAMPLE_ANSWER:": MATCHING.replace("EXAMPLE_ANSWER: C\n", ""),
            "EXAMPLE_ANSWER: fora das opções": MATCHING.replace("EXAMPLE_ANSWER: C", "EXAMPLE_ANSWER: F"),
            "pergunta sem texto": MATCHING.replace("1: Can I borrow one of these pencils?", "1:"),
            "pergunta sem CLUE:": MATCHING.replace("CLUE: A question about a topic.\n", ""),
            "letra repetida nas respostas": MATCHING.replace("ANSWERS: 1=D | 2=A", "ANSWERS: 1=A | 2=A"),
            "resposta igual à do exemplo": MATCHING.replace("ANSWERS: 1=D | 2=A", "ANSWERS: 1=C | 2=A"),
            "resposta fora das opções": MATCHING.replace("ANSWERS: 1=D | 2=A", "ANSWERS: 1=E | 2=A"),
            "falta uma resposta": MATCHING.replace("ANSWERS: 1=D | 2=A", "ANSWERS: 1=D"),
        })


# Tarefa de escrita com post de fórum e comentário modelo como texto de apoio.
FORUM_WRITING = """TYPE: guided_writing
TOPIC: A web forum comment
INSTRUCTIONS: Read the **model comment**, then write your **comment** on the forum post.

SOURCE_TYPE: comment
SOURCE_TITLE: ONLINE COURSES ARE A WASTE OF MONEY
SOURCE_TEXT:
I have to say, I'm in two minds about this.

TASK: Read the post on a web forum. Write a comment of five or six sentences giving your point of view.
WORD_COUNT: five or six sentences
FORUM_POST_TITLE: IN THE FUTURE, WE WON'T NEED TEACHERS
FORUM_POST_LIKES: 27
FORUM_POST_COMMENTS: 9
FORUM_POST_TEXT:
Over the last 20 years, the Internet
has developed.

We can also access micro-teaching.

POSSIBLE_ANSWER:
I'm in two minds about this.
"""


class ForumPostWritingTests:
    """O post de fórum e o comentário modelo do `guided_writing`."""
    def test_le_post_e_comentario_modelo(self):
        """
        O texto de apoio fica do tipo comentário e o post sai com título, gostos, comentários e
        parágrafos.
        """
        content = _parse_guided_writing(FORUM_WRITING)
        assert content["source"]["type"] == "comment"
        assert content["source"]["title"] == "ONLINE COURSES ARE A WASTE OF MONEY"
        assert content["forum_post"] == {
            "title": "IN THE FUTURE, WE WON'T NEED TEACHERS", "likes": 27, "comments": 9,
            "paragraphs": ["Over the last 20 years, the Internet has developed.", "We can also access micro-teaching."],
        }
        assert content["possible_answer"] == "I'm in two minds about this."
        assert content["word_count"] == "five or six sentences"

    def test_sem_post_o_forum_post_e_none(self):
        """Sem os campos FORUM_POST_*, o post fica nulo."""
        text = FORUM_WRITING.split("FORUM_POST_TITLE:")[0]
        assert _parse_guided_writing(text)["forum_post"] is None

    def test_recusa_desvios(self):
        """
        O leitor recusa campos do post fora de ordem, título vazio, gostos que não são número,
        falta ou vazio do FORUM_POST_TEXT:, texto na própria linha do campo, lacunas no post,
        comentário sem SOURCE_TITLE: e comentário com títulos de secção ou parágrafos numerados.
        """
        _rejects(_parse_guided_writing, {
            "fora de ordem": FORUM_WRITING.replace("FORUM_POST_LIKES: 27\nFORUM_POST_COMMENTS: 9", "FORUM_POST_COMMENTS: 9\nFORUM_POST_LIKES: 27"),
            "título vazio": FORUM_WRITING.replace("FORUM_POST_TITLE: IN THE FUTURE, WE WON'T NEED TEACHERS", "FORUM_POST_TITLE:"),
            "gostos que não são número": FORUM_WRITING.replace("FORUM_POST_LIKES: 27", "FORUM_POST_LIKES: many"),
            "sem FORUM_POST_TEXT:": FORUM_WRITING.split("FORUM_POST_TEXT:")[0],
            "texto na linha de FORUM_POST_TEXT:": FORUM_WRITING.replace("FORUM_POST_TEXT:\n", "FORUM_POST_TEXT: Over\n"),
            "texto do post vazio": FORUM_WRITING.split("FORUM_POST_TEXT:")[0] + "FORUM_POST_TEXT:\n\nPOSSIBLE_ANSWER:\nx\n",
            "lacuna no post": FORUM_WRITING.replace("micro-teaching.", "[[1]]."),
            "comentário sem SOURCE_TITLE:": FORUM_WRITING.replace("SOURCE_TITLE: ONLINE COURSES ARE A WASTE OF MONEY\n", ""),
            "comentário com título de secção": FORUM_WRITING.replace("I have to say", "**Me**\nI have to say"),
            "comentário com números": FORUM_WRITING.replace("I have to say", "[1] I have to say"),
        })


# Leitura de artigo com parágrafos numerados, uma parte de correspondência e outra de
# verdadeiro ou falso.
ARTICLE_READING = """TYPE: reading_multiple_choice
TOPIC: Learning through another language
INSTRUCTIONS: Read the **article**, then answer the questions.

SOURCE_TYPE: article
SOURCE_TITLE: Could you learn physics in Japanese?
SOURCE_TEXT:
[1] Learning a language is hard enough.

[2] CLIL was introduced in Europe in the 1990s.

[3] Of course, CLIL brings many challenges.

PART: Select the summary that matches each paragraph. **Use each summary once.**
OPTIONS: A=Challenges for language teachers | B=A reason for CLIL | C=Introducing the subject | D=Whether or not CLIL works
EXAMPLE: Paragraph 1
EXAMPLE_ANSWER: C
1: Paragraph 2
CLUE: "primarily to meet the European Union aims"
2: Paragraph 3
CLUE: "For language teachers, there is a near-complete reversal"

PART: Select True or False.
3: CLIL is used in many places.
A=True | B=False
CLUE: "the now-widespread methodology"

ANSWERS: 1=B | 2=A | 3=A
"""


class ArticleParagraphsAndMatchingPartTests:
    """
    Os parágrafos numerados do artigo e a parte de correspondência do `reading_multiple_choice`.
    """
    def test_artigo_com_paragrafos_numerados(self):
        """Os parágrafos saem numerados e os números deixam de aparecer no texto."""
        source = _parse_reading_multiple_choice(ARTICLE_READING)["source"]
        assert [paragraph["number"] for paragraph in source["paragraphs"]] == [1, 2, 3]
        assert source["paragraphs"][0]["text"] == "Learning a language is hard enough."
        assert "[1]" not in source["text"]

    def test_artigo_sem_numeros_nao_tem_paragraphs(self):
        """Um artigo sem números não traz a lista de parágrafos."""
        text = ARTICLE_READING.replace("[1] ", "").replace("[2] ", "").replace("[3] ", "")
        assert "paragraphs" not in _parse_reading_multiple_choice(text)["source"]

    def test_parte_com_opcoes_uma_vez(self):
        """
        A parte com OPTIONS: fica marcada para usar cada opção uma vez, as opções passam para cada
        pergunta e a parte seguinte guarda as suas próprias.
        """
        content = _parse_reading_multiple_choice(ARTICLE_READING)
        assert content["parts"][0]["each_once"] is True
        assert "options" not in content["parts"][0]
        assert "each_once" not in content["parts"][1]
        assert content["parts"][0]["example"]["answer"] == "C"
        assert list(content["parts"][0]["example"]["options"]) == ["A", "B", "C", "D"]
        assert all(list(q["options"]) == ["A", "B", "C", "D"] for q in content["questions"][:2])
        assert content["questions"][2]["options"] == {"A": "True", "B": "False"}

    def test_ate_seis_opcoes(self):
        """Uma parte de correspondência aceita até seis opções."""
        text = ARTICLE_READING.replace("D=Whether or not CLIL works", "D=Whether or not CLIL works | E=x | F=y")
        assert len(_parse_reading_multiple_choice(text)["questions"][0]["options"]) == 6

    def test_recusa_desvios(self):
        """
        O leitor recusa sete opções, letras repetidas ou iguais à do exemplo nas respostas, OPTIONS:
        fora do sítio ou repetido, e saltos na numeração dos parágrafos.
        """
        _rejects(_parse_reading_multiple_choice, {
            "sete opções": ARTICLE_READING.replace("D=Whether or not CLIL works", "D=Whether or not CLIL works | E=x | F=y | G=z"),
            "letra repetida": ARTICLE_READING.replace("ANSWERS: 1=B | 2=A", "ANSWERS: 1=A | 2=A"),
            "resposta igual à do exemplo": ARTICLE_READING.replace("ANSWERS: 1=B | 2=A", "ANSWERS: 1=C | 2=A"),
            "OPTIONS: fora do sítio": ARTICLE_READING.replace(
                "OPTIONS: A=Challenges", "EXAMPLE: x\nOPTIONS: A=Challenges",
            ),
            "OPTIONS: repetido": ARTICLE_READING.replace("EXAMPLE: Paragraph 1", "OPTIONS: A=x | B=y\nEXAMPLE: Paragraph 1"),
            "números com saltos": ARTICLE_READING.replace("[3] Of course", "[4] Of course"),
        })


class HintGradingTests:
    """A correcção das respostas com letras fixas e o que o aluno vê delas."""
    def test_conta_o_resto_da_palavra_ou_a_palavra_inteira(self):
        """
        A resposta conta certa quer o aluno escreva só o resto da palavra, quer a palavra inteira.
        """
        content = _parse_gap_verb_form(NOUN_FORMS)
        result = grade_exercise("gap_verb_form", content, {"1": "edication", "2": "Motivation"}, reveal=False)
        assert [r["correct"] for r in result["results"]] == [True, True]
        result = grade_exercise("gap_verb_form", content, {"1": "dedication", "2": "otivation"}, reveal=False)
        assert [r["correct"] for r in result["results"]] == [True, True]

    def test_letras_erradas_continuam_erradas(self):
        """
        Uma palavra errada ou vazia conta errada e, com a revelação, sai a resposta certa inteira.
        """
        content = _parse_gap_verb_form(NOUN_FORMS)
        result = grade_exercise("gap_verb_form", content, {"1": "evotion", "2": ""}, reveal=True)
        assert [r["correct"] for r in result["results"]] == [False, False]
        assert result["results"][0]["correct_answer"] == "dedication"

    def test_o_aluno_ve_as_letras_e_o_texto_de_apoio(self):
        """
        O conteúdo para o aluno traz as letras fixas e o texto de apoio, e não traz as respostas.
        """
        visible = content_for_learner(_parse_gap_verb_form(NOUN_FORMS))
        assert [q["hint"] for q in visible["questions"]] == ["d", "M"]
        assert visible["source"]["title"] == "DEGREE IN MEDICINE"
        assert all("answer" not in q for q in visible["questions"])


class SentenceCountTests:
    """Contador de frases do writing (o ecrã conta da mesma forma, countSentences)."""

    def test_conta_frases_pela_pontuacao_final(self):
        """
        O contador conta pela pontuação final, conta um texto sem ponto como uma frase e devolve
        zero para texto vazio ou só com pontuação.
        """
        from api.services.practice.writing_feedback import count_sentences

        assert count_sentences("I'm in two minds about this. It is interesting! Isn't it?") == 3
        assert count_sentences("No full stop at the end") == 1
        assert count_sentences("Wait... what?!") == 2
        assert count_sentences("") == 0
        assert count_sentences(" . ! ") == 0
