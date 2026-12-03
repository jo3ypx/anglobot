"""
tests/services/test_practice_exercise_loader.py

O formato .txt do banco de exercícios do Practice
(management/commands/load_practice_exercises.py).

Por tipo de exercício: a leitura de um ficheiro bem escrito e a recusa de cada
desvio ao formato. Mais as pastas próprias dos exercícios com ficheiros de
apoio, a leitura dos ficheiros reais das fixtures, e a correspondência entre as
pastas de cartão e os skills do modelo.

Corre sem base de dados: os textos de exemplo são constantes deste ficheiro e
as fixtures são lidas do disco.
"""
import ast
import tempfile
from pathlib import Path

import pytest

from api.management.commands.load_practice_exercises import (
    CARD_SKILLS,
    GLOSSES_REQUIRED_SKILLS,
    NON_EXERCISE_CARDS,
    PRACTICE_DIR,
    PracticeFileError,
    _normalize_typed_answer,
    _parse_dialogue_multiple_choice,
    _parse_excerpt_order,
    _parse_gap_multiple_choice,
    _parse_gap_verb_box,
    _parse_gap_verb_form,
    _parse_gap_word_box,
    _parse_guided_writing,
    _parse_listening_multiple_choice,
    _parse_spoken_roleplay,
    _parse_statement_choice,
    check_exercise_folder,
    exercise_files,
    _parse_reading_multiple_choice,
    _insertion_sentences,
    _parse_letter_order,
    _parse_sentence_correction,
    _parse_word_insertion,
    _parse_word_order,
    _required_feedback_error,
    read_exercise_file,
)

# ─── TEXTOS DE EXEMPLO, UM POR TIPO ────────────────────────────────────────

# Escolha múltipla numa lacuna, com pista e explicações de opção errada.
VALID = """TYPE: gap_multiple_choice
TOPIC: Adverbs
INSTRUCTIONS: Choose the correct adverb to complete the sentence.

QUESTIONS:
1: He [[1]] calls his mother – maybe once or twice a month.
A=hardly ever | B=never | C=especially
CLUE: "maybe once or twice a month" shows that he does call her, but not often.

2: It's [[2]] cold today, so why don't you take your gloves?
A=pretty | B=usually
CLUE: "today" and "take your gloves" show it is quite cold right now.

ANSWERS: 1=A | 2=A
GLOSSES: hardly ever=almost never; only a few times | never=not at any time | especially=more than the others; in particular | pretty=quite | usually=most of the time; normally
"""

# O mesmo, com um exemplo já resolvido.
VALID_WITH_EXAMPLE = VALID.replace(
    "QUESTIONS:\n",
    "EXAMPLE: She [[0]] eats meat – she's a vegetarian.\nA=never | B=pretty\n\nQUESTIONS:\n",
).replace("ANSWERS: 1=A | 2=A", "ANSWERS: 0=A | 1=A | 2=A")

# Escolha múltipla de gramática, onde as definições não são exigidas.
VALID_GRAMMAR = """TYPE: gap_multiple_choice
TOPIC: Present simple and present continuous
INSTRUCTIONS: Select the verb form that completes each sentence.

QUESTIONS:
1: We usually [[1]] to the café opposite the hotel.
A=are going | B=goes | C=go
CLUE: "usually" describes a routine, so use the present simple.

2: I [[2]] a great book at the moment.
A=read | B='m reading
CLUE: "at the moment" shows an action in progress now.

ANSWERS: 1=C | 2=B
"""

# Caixa de palavras: uma lacuna por frase e as palavras numa caixa.
VALID_WORD_BOX = """TYPE: gap_word_box
TOPIC: Common adjectives
INSTRUCTIONS: Select a gap, then select the adjective from the box that completes the sentence. Use each adjective once.

BOX: boring | all right | awful

EXAMPLE: I'm not interested in football. It's so [[0]].

QUESTIONS:
1: The weather was [[1]]. It rained every day.
CLUE: "It rained every day" shows the weather was very bad.

2:
A: How was the restaurant?
B: Oh, it was [[2]]. There are better restaurants in my town.
CLUE: "There are better restaurants" shows it was OK, but not very good.

ANSWERS: 0=boring | 1=awful | 2=all right
GLOSSES: boring=not interesting | all right=OK; not very good and not very bad | awful=very bad
"""

# Caixa de verbos: o verbo sai da caixa e a forma é escrita pelo aluno.
VALID_VERB_BOX = """TYPE: gap_verb_box
TOPIC: Review of tenses
INSTRUCTIONS: Select a sentence, then select its verb from the box and type the correct form in each gap. Use each verb once.

BOX: meet | produce | work

EXAMPLE: John [[0]] in a small marketing agency at the moment.

ITEMS:
1: [[1]] you ever [[2]] anybody famous?
2:
A: What [[3]] the factory in Porto?
B: Design samples.

QUESTIONS:
1:
CLUE: "ever" asks about experience at any time up to now, so use the present perfect.

2:
CLUE: After the auxiliary, the present perfect uses the past participle of meet.

3:
CLUE: The question asks about the factory's job in general, so use the present simple.

ANSWERS: 0=is working | 1=Have | 2=met | 3=does
ACCEPTED: 2=have met
VERBS: 0=work | 1=meet | 2=produce
"""

# Parte falada: situação, expressões-alvo, fases e conversa modelo.
VALID_SPOKEN = """TYPE: spoken_roleplay
TOPIC: Ending conversations
INSTRUCTIONS: Listen to the model lines, then end a conversation with AngloBot out loud.

SITUATION: You are talking to a friend, but you have to leave.
ROLE_BOT: The friend, in no hurry.
ROLE_STUDENT: You. Say you have to leave and close the conversation.

TARGET: We really must go | It was great to see you again | We must meet up soon

MODEL:
SAM: We really must go. We're late.
JAMES: It was great to see you again.

PHASES:
1: Say that you have to leave and why.
TARGETS: We really must go
2: Close the conversation and arrange to meet again.
TARGETS: It was great to see you again | We must meet up soon
"""

# Caixa de palavras com duas lacunas na mesma frase.
VALID_WORD_BOX_TWO_GAPS = """TYPE: gap_word_box
TOPIC: be: he / she / they
INSTRUCTIONS: Select a gap, then select the words from the box that complete it. Use each option in the box once.

BOX: is she | they aren't | are | is

QUESTIONS:
1:
A: [[1]] they Italian?
B: No, [[2]]. They're Spanish.
CLUE: This is a question, so be comes before they.

2:
CLUE: A short answer with No has the subject and the negative form of be.

3: [[3]] from Australia? Yes, she [[4]].
CLUE: The question starts with be and then she.

4:
CLUE: The short answer ends with the full form of be.

ANSWERS: 1=are | 2=they aren't | 3=is she | 4=is
"""

# Ordenação de palavras para formar a frase.
VALID_WORD_ORDER = """TYPE: word_order
TOPIC: Question forms
INSTRUCTIONS: Select the words in the correct order to make each question.

EXAMPLE: you / Sarah's friend / are ?

QUESTIONS:
1: work / a bank / he / does / in ?
CLUE: In present simple questions, does comes before the subject.

2: go to / did / which university / you ?
CLUE: Which + noun goes first, and to stays at the end.

ANSWERS: 0=Are you Sarah's friend? | 1=Does he work in a bank? | 2=Which university did you go to?
"""

# Ordenação de letras para formar a palavra.
VALID_LETTER_ORDER = """TYPE: letter_order
TOPIC: Countries
INSTRUCTIONS: Select the letters in the correct order to spell the country that completes each sentence.

EXAMPLE: Rio de Janeiro is in [[0]].
LETTERS: r a b i l z

QUESTIONS:
1: Rome and Bologna are in [[1]].
LETTERS: t i l y a
CLUE: Rome is the capital city of this country.

2: Manchester and London are in [[2]].
LETTERS: u t e h k
CLUE: This country has two words and starts with the.

ANSWERS: 0=Brazil | 1=Italy | 2=the UK
"""

# Correcção de uma frase, reescrita por inteiro pelo aluno.
VALID_SENTENCE_CORRECTION = """TYPE: sentence_correction
TOPIC: Capital letters and full stops
INSTRUCTIONS: Correct each sentence: add capital letters and full stops where they are missing.

EXAMPLE: He's a student He's in your class.

QUESTIONS:
1: This is diana
CLUE: Names of people start with a capital letter, and a sentence ends with a full stop.

2: I'm from Mexico.
UNCHANGED: yes
CLUE: Look at the first letter, the country and the end of the sentence.

3: We're japanese We're from Tokyo.
CLUE: Nationalities start with a capital letter, and each sentence ends with a full stop.

ANSWERS: 0=He's a student. He's in your class. | 1=This is Diana. | 2=I'm from Mexico. | 3=We're Japanese. We're from Tokyo.
ACCEPTED: 1=This is Diana!
"""

# Colocação de uma palavra no sítio certo da frase.
VALID_WORD_INSERTION = """TYPE: word_insertion
TOPIC: Adverbs
INSTRUCTIONS: Select the place in each sentence where the adverb goes.

EXAMPLE: They see their grandchildren now.
WORD: hardly ever

QUESTIONS:
1: We go to Italian restaurants.
WORD: usually
CLUE: Frequency adverbs go before the main verb.

2: I hope he comes!
WORD: really
CLUE: really goes before the verb it makes stronger.

ANSWERS: 0=They hardly ever see their grandchildren now. | 1=We usually go to Italian restaurants. | 2=I really hope he comes!
ACCEPTED: 1=Usually we go to Italian restaurants. | 2=I hope he really comes!
"""

# Forma do verbo dado entre parênteses.
VALID_VERB_FORM = """TYPE: gap_verb_form
TOPIC: Present simple and present continuous
INSTRUCTIONS: Select each gap and type the correct form of the verb in brackets.

TEXT:
MEGAN: What [[0]] (Andrea, do) in that shop?
NAOMI: She [[1]] (buy) some postcards.
MEGAN: Really? I [[2]] usually [[3]] (not send) postcards.

QUESTIONS:
1:
CLUE: The question asks about an action in progress now.

2:
CLUE: "usually" shows a habit.

3:
CLUE: After the negative auxiliary, the main verb goes in its base form.

ANSWERS: 0='s Andrea doing | 1='s buying | 2=don't | 3=send
ACCEPTED: 1=is buying | 2=do not
"""

# Escolha múltipla dentro de um diálogo.
VALID_DIALOGUE_MC = """TYPE: dialogue_multiple_choice
TOPIC: Greeting people; Ending conversations
INSTRUCTIONS: Select the words that complete the conversation.

TEXT:
SAM: Hi, James! [[0]] time no see! How are you?
JAMES: Hi, Sam. [[1]] lovely surprise! Nice to [[2]] you.

EXAMPLE: A=Much | B=Long | C=Very

QUESTIONS:
1: A=What a | B=How
CLUE: "lovely surprise" is an adjective and a singular noun.

2: A=meet | B=meat | C=meeting
CLUE: "Nice to" is followed by the base form.

ANSWERS: 0=B | 1=A | 2=A
"""

# Leitura de um email seguida de perguntas, em partes.
VALID_READING = """TYPE: reading_multiple_choice
TOPIC: I'm sending you some photos
INSTRUCTIONS: Read Nandeep's email to Hannah, then answer the questions.

SOURCE_TYPE: email
SOURCE_FROM: Nandeep
SOURCE_TO: Hannah
SOURCE_TEXT:

Hi Hannah,

I'm staying with my aunt and uncle in Delhi.
It's really hot here.

Nandeep

PART: Select the correct answer.
1:
A=Nandeep is in a hotel. | B=Nandeep is at his aunt and uncle's house.
CLUE: "I'm staying with my aunt and uncle in Delhi."

PART: Select True or False for each sentence.
2: It's cold in Delhi.
A=True | B=False
CLUE: "It's really hot here."

ANSWERS: 1=B | 2=B
"""

# Leitura de um artigo com título e secções.
VALID_READING_ARTICLE = """TYPE: reading_multiple_choice
TOPIC: I really missed my phone all day
INSTRUCTIONS: Read the article, then answer the questions.

SOURCE_TYPE: article
SOURCE_TITLE: Face-to-face texting
SOURCE_TEXT:
A lot of people think that technology brings people closer together.

One day my husband and I decided not to speak.

PART: Select True or False for each sentence.
1: The woman has the same opinion as most other people.
A=True | B=False
CLUE: "A lot of people think that technology brings people closer together"

PART: Select the best ending for each sentence.
EXAMPLE: The purpose of the first paragraph is …
A=to explain the writer's motivation | B=to compare types of communication
EXAMPLE_ANSWER: A
2: The main rule of the experiment was that they …
A=had to communicate as little as possible | B=couldn't say anything to each other
CLUE: "not to speak"

ANSWERS: 1=B | 2=B
"""

# Escrita guiada: texto de apoio, tarefa e tópicos.
VALID_WRITING = """TYPE: guided_writing
TOPIC: Working abroad
INSTRUCTIONS: Read the article, then write your paragraph.

SOURCE_TYPE: article
SOURCE_TITLE: Working abroad: is it for you?
SOURCE_TEXT:

Lots of people work abroad.

**Emma, 27, Mexico City**
It's an amazing city!

TASK: Write a paragraph about living abroad. Think about:
- family and friends
- your own experience.
"""

# Os tipos que o leitor aceita nestes testes.
VALID_TYPES = {
    "gap_multiple_choice", "gap_word_box", "gap_verb_box", "word_order", "word_insertion",
    "letter_order",
    "sentence_correction",
    "excerpt_order",
    "statement_choice",
    "spoken_roleplay",
    "gap_verb_form",
    "dialogue_multiple_choice",
    "reading_multiple_choice", "reading_open_response", "guided_writing",
    "listening_multiple_choice",
}

# Escolha entre duas afirmações, com cabeçalho comum.
VALID_STATEMENT_CHOICE = """TYPE: statement_choice
TOPIC: Organising an article
INSTRUCTIONS: Read the tips for writing an article. Select **Good** or **Bad** for each tip.

HEADING: When you're writing an article …
OPTIONS: A=Good | B=Bad
EXAMPLE: plan the structure of your article before you start writing it.
EXAMPLE_ANSWER: A
1: write the article in your own language first, then translate it.
CLUE: A translated article rarely sounds natural in English.
2: include questions to engage the reader.
CLUE: A question makes the reader think about the topic.

ANSWERS: 1=B | 2=A
"""

# ─── FICHEIROS REAIS DAS FIXTURES ──────────────────────────────────────────

# A raiz do backend, de onde saem todos os caminhos abaixo.
BACKEND_DIR = Path(__file__).resolve().parents[2]

# Escolha múltipla real, nas duas edições.
REAL_FIXTURES = [
    BACKEND_DIR / "api" / "fixtures" / "dashboard" / "practice" / "my_vocabulary"
    / "B1" / variant / "unit_1" / "common_adjectives_01.txt"
    for variant in ("uk", "us")
]
# A pasta da gramática do B1.
GRAMMAR_DIR = BACKEND_DIR / "api" / "fixtures" / "dashboard" / "practice" / "my_grammar" / "B1"

# Caixas de palavras reais do B1, nas duas edições.
REAL_WORD_BOX_FIXTURES = [
    BACKEND_DIR / "api" / "fixtures" / "dashboard" / "practice" / "my_vocabulary"
    / "B1" / variant / "unit_1" / "common_adjectives_02.txt"
    for variant in ("uk", "us")
]
# Caixas de palavras reais do B2, nas duas edições.
REAL_B2_BOX_FIXTURES = [
    BACKEND_DIR / "api" / "fixtures" / "dashboard" / "practice" / "my_vocabulary"
    / "B2" / variant / "unit_1" / name
    for variant in ("uk", "us")
    for name in ("trying_and_succeeding_01.txt", "trying_and_succeeding_02.txt")
]
# Caixas de verbos reais do B2, nas duas edições.
REAL_VERB_BOX_FIXTURES = [
    BACKEND_DIR / "api" / "fixtures" / "dashboard" / "practice" / "my_grammar"
    / "B2" / variant / "unit_1" / "review_of_tenses_02.txt"
    for variant in ("uk", "us")
]
# Ordenação de excertos, com um deles já dado numerado.
VALID_EXCERPT_ORDER = """TYPE: excerpt_order
TOPIC: Explaining and checking understanding
INSTRUCTIONS: Put the excerpts in the correct order to explain how to take a good photo.

GIVEN: 2

EXCERPTS:
1: Is that clear? Do you want me to explain any of this again?
CLUE: It checks the whole explanation at once.

2: You don't need to get a very expensive camera.

3: But whatever camera you buy, read the instructions carefully.
CLUE: It replies to the excerpt about not needing an expensive one.

ANSWERS: 1=3 | 2=1 | 3=2
"""

# Ordenações de excertos reais do B2, nas duas edições.
REAL_EXCERPT_ORDER_FIXTURES = [
    BACKEND_DIR / "api" / "fixtures" / "dashboard" / "practice" / "my_speaking"
    / "B2" / variant / "unit_1" / "explaining_and_checking_understanding_01.txt"
    for variant in ("uk", "us")
]

# Partes faladas reais do B1 e do B2, nas duas edições.
REAL_SPOKEN_FIXTURES = [
    BACKEND_DIR / "api" / "fixtures" / "dashboard" / "practice" / "my_speaking"
    / level / variant / "unit_1" / name
    for level, name in (
        ("B1", "greeting_people_spoken.txt"),
        ("B1", "ending_conversations_spoken.txt"),
        ("B2", "breaking_off_a_conversation_spoken.txt"),
        ("B2", "explaining_and_checking_understanding_spoken.txt"),
    )
    for variant in ("uk", "us")
]
# O ficheiro do modelo, de onde se lêem os skills aceites.
MODEL_FILE = BACKEND_DIR / "api" / "models" / "practice" / "practice_exercise.py"


def _model_skills() -> set[str]:
    """Valores de PracticeExercise.SKILL_CHOICES, lidos do ficheiro do modelo."""
    tree = ast.parse(MODEL_FILE.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == "SKILL_CHOICES":
            return {key for key, _ in ast.literal_eval(node.value)}
    raise AssertionError("SKILL_CHOICES não encontrado")


class ParseGapMultipleChoiceTests:
    """
    A escolha múltipla numa lacuna: cabeçalho, perguntas em frase e em diálogo, exemplo,
    explicações de opção errada, definições, e a recusa de cada desvio.
    """
    def test_le_cabecalho_perguntas_respostas_pistas_e_definicoes(self):
        """
        O cabeçalho, as perguntas com as suas opções, as respostas, as pistas e as definições saem
        todos no conteúdo.
        """
        content = _parse_gap_multiple_choice(VALID)
        assert content["topic"] == "Adverbs"
        assert content["instructions"] == "Choose the correct adverb to complete the sentence."
        assert content["questions"][0] == {
            "number": 1,
            "stem": "He [[1]] calls his mother – maybe once or twice a month.",
            "options": {"A": "hardly ever", "B": "never", "C": "especially"},
            "answer": "A",
            "clue": "\"maybe once or twice a month\" shows that he does call her, but not often.",
        }
        assert content["questions"][1]["options"] == {"A": "pretty", "B": "usually"}
        assert content["glosses"]["pretty"] == "quite"
        assert len(content["glosses"]) == 5

    def test_le_uma_pergunta_em_dialogo(self):
        """Uma pergunta escrita em diálogo guarda as falas em vez do enunciado."""
        text = VALID.replace(
            "2: It's [[2]] cold today, so why don't you take your gloves?\n",
            "2:\nA: Is it cold today?\nB: Yes, it's [[2]] cold. Take your gloves.\n",
        )
        question = _parse_gap_multiple_choice(text)["questions"][1]
        assert "stem" not in question
        assert question["dialogue"] == [
            {"speaker": "A", "text": "Is it cold today?"},
            {"speaker": "B", "text": "Yes, it's [[2]] cold. Take your gloves."},
        ]
        assert question["options"] == {"A": "pretty", "B": "usually"}

    def test_dialogo_aceita_falantes_com_nome(self):
        """Um diálogo aceita nomes próprios como falantes, e não só letras."""
        text = VALID.replace(
            "2: It's [[2]] cold today, so why don't you take your gloves?\n",
            "2:\nCARLA: Is it cold today?\nJAMES: Yes, it's [[2]] cold.\n",
        )
        speakers = [line["speaker"] for line in _parse_gap_multiple_choice(text)["questions"][1]["dialogue"]]
        assert speakers == ["CARLA", "JAMES"]

    def test_recusa_dialogos_mal_formados(self):
        """
        O leitor recusa diálogos com uma linha só, sem lacuna, com duas lacunas, com a lacuna de
        outra pergunta, com linhas sem texto, com falante em minúsculas ou que é um campo do
        formato, com falas depois das opções, e diálogos numa pergunta que já tem frase.
        """
        dialogue = "2:\nA: Is it cold today?\nB: Yes, it's [[2]] cold. Take your gloves.\n"
        base = VALID.replace("2: It's [[2]] cold today, so why don't you take your gloves?\n", dialogue)
        broken = {
            "só uma linha": base.replace("A: Is it cold today?\n", ""),
            "sem lacuna": base.replace("it's [[2]] cold", "it's pretty cold"),
            "duas lacunas": base.replace("Is it cold today?", "Is it [[2]] today?"),
            "lacuna com outro número": base.replace("it's [[2]] cold", "it's [[3]] cold"),
            "linha sem texto": base.replace("A: Is it cold today?", "A:"),
            "falante em minúsculas": base.replace("A: Is it cold today?", "a: Is it cold today?"),
            "campo do formato como falante": base.replace("A: Is it cold today?", "TEXT: Is it cold today?"),
            "fala depois das opções": base.replace("A=pretty | B=usually\n", "A=pretty | B=usually\nA: Really?\n"),
            "fala numa pergunta com frase": VALID.replace("A=hardly ever", "A: Really?\nA=hardly ever"),
        }
        for label, text in broken.items():
            with pytest.raises(PracticeFileError):
                _parse_gap_multiple_choice(text)
                raise AssertionError(f"não recusou: {label}")

    def test_aceita_fins_de_linha_windows_e_bom(self):
        """Fins de linha do Windows e marca de ordem de bytes no início não impedem a leitura."""
        content = _parse_gap_multiple_choice("\ufeff" + VALID.replace("\n", "\r\n"))
        assert len(content["questions"]) == 2

    def test_glosses_e_opcional(self):
        """Sem o campo das definições, o conteúdo fica sem elas e as perguntas continuam a sair."""
        content = _parse_gap_multiple_choice(VALID.split("GLOSSES:")[0])
        assert content["glosses"] is None
        assert len(content["questions"]) == 2

    def test_sem_exemplo_example_e_none(self):
        """Sem exemplo, o campo do exemplo fica nulo."""
        assert _parse_gap_multiple_choice(VALID)["example"] is None

    def test_le_o_exemplo_resolvido(self):
        """O exemplo sai com o enunciado, as opções e a resposta."""
        content = _parse_gap_multiple_choice(VALID_WITH_EXAMPLE)
        assert content["example"] == {
            "stem": "She [[0]] eats meat – she's a vegetarian.",
            "options": {"A": "never", "B": "pretty"},
            "answer": "A",
        }
        assert [q["number"] for q in content["questions"]] == [1, 2]

    def test_recusa_uma_linha_why_not(self):
        """
        Uma linha WHY_NOT: é recusada como linha inesperada.

        O campo saiu do formato: o aluno deixou de ver a explicação da opção
        que escolheu, e um ficheiro que a traga é um ficheiro por limpar, não
        um campo opcional a ser ignorado em silêncio.
        """
        text = VALID_GRAMMAR.replace(
            'CLUE: "at the moment" shows an action in progress now.',
            'CLUE: "at the moment" shows an action in progress now.\nWHY_NOT: A=The present simple is not used here.',
        )
        with pytest.raises(PracticeFileError):
            _parse_gap_multiple_choice(text)

    def test_recusa_cada_desvio_ao_exemplo(self):
        """
        O leitor recusa exemplos sem lacuna ou com a lacuna errada, sem opções, com uma opção só,
        com opções repetidas, com pista, escritos depois das perguntas, repetidos, sem resposta, com
        resposta que não é opção, com resposta sem exemplo, e com opção sem definição.
        """
        broken = {
            "exemplo sem lacuna": VALID_WITH_EXAMPLE.replace("She [[0]] eats", "She never eats"),
            "exemplo com lacuna errada": VALID_WITH_EXAMPLE.replace("She [[0]] eats", "She [[1]] eats"),
            "exemplo sem opções": VALID_WITH_EXAMPLE.replace("A=never | B=pretty\n", ""),
            "exemplo com uma opção": VALID_WITH_EXAMPLE.replace("A=never | B=pretty", "A=never"),
            "exemplo com opções repetidas": VALID_WITH_EXAMPLE.replace("A=never | B=pretty", "A=never | B=never"),
            "exemplo com CLUE": VALID_WITH_EXAMPLE.replace("A=never | B=pretty\n", "A=never | B=pretty\nCLUE: a clue\n"),
            "exemplo depois de QUESTIONS": VALID_WITH_EXAMPLE.replace("EXAMPLE: She [[0]] eats meat – she's a vegetarian.\nA=never | B=pretty\n\n", "").replace("QUESTIONS:\n", "QUESTIONS:\nEXAMPLE: She [[0]] eats meat.\nA=never | B=pretty\n"),
            "exemplo repetido": VALID_WITH_EXAMPLE.replace("QUESTIONS:\n", "EXAMPLE: So [[0]].\nA=never | B=pretty\nQUESTIONS:\n"),
            "falta a resposta do exemplo": VALID_WITH_EXAMPLE.replace("0=A | ", ""),
            "resposta do exemplo com letra inexistente": VALID_WITH_EXAMPLE.replace("0=A", "0=C"),
            "resposta 0 sem exemplo": VALID.replace("ANSWERS: 1=A | 2=A", "ANSWERS: 0=A | 1=A | 2=A"),
            "opção do exemplo sem definição": VALID_WITH_EXAMPLE.replace("A=never | B=pretty", "A=never | B=seldom"),
        }
        for label, text in broken.items():
            with pytest.raises(PracticeFileError):
                _parse_gap_multiple_choice(text)
                raise AssertionError(f"não recusou: {label}")

    def test_recusa_cada_desvio_ao_formato(self):
        """
        O leitor recusa cabeçalho fora de ordem, tema vazio, perguntas fora de sequência, lacunas em
        falta ou a mais, opções repetidas ou fora de ordem, pistas em falta ou vazias, campos fora do
        sítio, respostas em falta, repetidas ou para perguntas que não existem, e definições em
        falta, a mais, repetidas, vazias ou que contêm a própria palavra.
        """
        broken = {
            "cabeçalho fora de ordem": VALID.replace("TYPE: gap_multiple_choice\nTOPIC: Adverbs\n", "TOPIC: Adverbs\nTYPE: gap_multiple_choice\n"),
            "TOPIC vazio": VALID.replace("TOPIC: Adverbs", "TOPIC:"),
            "linha de fonte": VALID.replace("QUESTIONS:\n", "SOURCE: book\nQUESTIONS:\n"),
            "pergunta fora de sequência": VALID.replace("2: It's [[2]]", "3: It's [[3]]"),
            "lacuna com número errado": VALID.replace("He [[1]] calls", "He [[2]] calls"),
            "duas lacunas": VALID.replace("He [[1]] calls", "He [[1]] [[1]] calls"),
            "sem lacuna": VALID.replace("He [[1]] calls", "He calls"),
            "uma só opção": VALID.replace("A=pretty | B=usually", "A=pretty"),
            "letras fora de ordem": VALID.replace("A=pretty | B=usually", "A=pretty | C=usually"),
            "opções repetidas": VALID.replace("A=pretty | B=usually", "A=pretty | B=pretty"),
            "sem CLUE": VALID.replace('CLUE: "today" and "take your gloves" show it is quite cold right now.\n', ""),
            "CLUE vazio": VALID.replace('CLUE: "today" and "take your gloves" show it is quite cold right now.', "CLUE:"),
            "CLUE antes das opções": VALID.replace(
                'A=pretty | B=usually\nCLUE: "today" and "take your gloves" show it is quite cold right now.',
                'CLUE: "today" and "take your gloves" show it is quite cold right now.\nA=pretty | B=usually',
            ),
            "linha solta numa pergunta": VALID.replace("ANSWERS:", "texto perdido\nANSWERS:"),
            "falta ANSWERS": VALID.replace("ANSWERS: 1=A | 2=A\n", ""),
            "resposta em falta": VALID.replace("ANSWERS: 1=A | 2=A", "ANSWERS: 1=A"),
            "resposta com letra inexistente": VALID.replace("ANSWERS: 1=A | 2=A", "ANSWERS: 1=A | 2=C"),
            "resposta para pergunta inexistente": VALID.replace("ANSWERS: 1=A | 2=A", "ANSWERS: 1=A | 2=A | 3=B"),
            "resposta repetida": VALID.replace("ANSWERS: 1=A | 2=A", "ANSWERS: 1=A | 1=B | 2=A"),
            "GLOSSES antes de ANSWERS": VALID.replace("ANSWERS: 1=A | 2=A\n", "") + "ANSWERS: 1=A | 2=A\n",
            "opção sem definição": VALID.replace(" | usually=most of the time; normally", ""),
            "definição a mais": VALID.replace("GLOSSES: ", "GLOSSES: extra=something | "),
            "definição repetida": VALID.replace("GLOSSES: ", "GLOSSES: pretty=quite | "),
            "definição com a própria palavra": VALID.replace("never=not at any time", "never=never at any time"),
            "definição vazia": VALID.replace("pretty=quite", "pretty="),
            "QUESTIONS repetido": VALID.replace("ANSWERS:", "QUESTIONS:\nANSWERS:"),
        }
        for label, text in broken.items():
            with pytest.raises(PracticeFileError):
                _parse_gap_multiple_choice(text)
                raise AssertionError(f"não recusou: {label}")


class ParseGapWordBoxTests:
    """
    A caixa de palavras: caixa, palavras a mais, exemplo, frases e diálogos, lacunas de
    continuação, ficheiros reais e a recusa de cada desvio.
    """
    def test_le_caixa_exemplo_frases_dialogos_respostas_e_definicoes(self):
        """
        A caixa, o exemplo, as frases, os diálogos, as respostas e as definições saem no conteúdo.
        """
        content = _parse_gap_word_box(VALID_WORD_BOX)
        assert content["topic"] == "Common adjectives"
        assert content["instructions"] == (
            "Select a gap, then select the adjective from the box that completes the sentence. Use each adjective once."
        )
        assert content["box"] == ["boring", "all right", "awful"]
        assert content["example"] == {"stem": "I'm not interested in football. It's so [[0]].", "answer": "boring"}
        assert content["questions"][0] == {
            "number": 1,
            "stem": "The weather was [[1]]. It rained every day.",
            "answer": "awful",
            "clue": "\"It rained every day\" shows the weather was very bad.",
        }
        assert content["questions"][1] == {
            "number": 2,
            "dialogue": [
                {"speaker": "A", "text": "How was the restaurant?"},
                {"speaker": "B", "text": "Oh, it was [[2]]. There are better restaurants in my town."},
            ],
            "answer": "all right",
            "clue": "\"There are better restaurants\" shows it was OK, but not very good.",
        }
        assert set(content["glosses"]) == {"boring", "all right", "awful"}

    def test_glosses_e_opcional(self):
        """Sem o campo das definições, o conteúdo fica sem elas."""
        content = _parse_gap_word_box(VALID_WORD_BOX.split("GLOSSES:")[0])
        assert content["glosses"] is None

    def test_extra_deixa_uma_palavra_da_caixa_sem_uso_e_nao_vai_no_conteudo(self):
        """
        As palavras a mais ficam na caixa sem serem resposta, e o campo que as declara não vai para
        o conteúdo.
        """
        text = VALID_WORD_BOX.replace(
            "BOX: boring | all right | awful",
            "BOX: boring | all right | awful | amazing\nEXTRA: amazing",
        ).replace("awful=very bad", "awful=very bad | amazing=extremely good")
        content = _parse_gap_word_box(text)
        assert content["box"] == ["boring", "all right", "awful", "amazing"]
        assert "extra" not in content
        assert sorted(question["answer"] for question in content["questions"]) == ["all right", "awful"]

    def test_recusa_cada_desvio_ao_extra(self):
        """
        O leitor recusa palavras a mais que não estão na caixa, repetidas, usadas como resposta, que
        cobrem a caixa inteira, declaradas depois das perguntas, e palavras da caixa que ficam sem
        resposta e sem serem declaradas a mais.
        """
        base = VALID_WORD_BOX.replace(
            "BOX: boring | all right | awful",
            "BOX: boring | all right | awful | amazing\nEXTRA: amazing",
        ).replace("awful=very bad", "awful=very bad | amazing=extremely good")
        broken = {
            "EXTRA fora da caixa": base.replace("EXTRA: amazing", "EXTRA: delicious"),
            "EXTRA repetido": base.replace("EXTRA: amazing", "EXTRA: amazing\nEXTRA: amazing"),
            "EXTRA com palavras repetidas": base.replace("EXTRA: amazing", "EXTRA: amazing | amazing"),
            "EXTRA usado como resposta": base.replace("1=awful", "1=amazing"),
            "EXTRA com toda a caixa": base.replace("EXTRA: amazing", "EXTRA: boring | all right | awful | amazing"),
            "EXTRA depois de QUESTIONS": base.replace("EXTRA: amazing\n", "").replace(
                "QUESTIONS:\n", "QUESTIONS:\nEXTRA: amazing\n",
            ),
            "palavra da caixa sem resposta e sem EXTRA": base.replace("EXTRA: amazing\n", ""),
        }
        for label, text in broken.items():
            with pytest.raises(PracticeFileError):
                _parse_gap_word_box(text)
                raise AssertionError(f"não recusou: {label}")

    def test_le_os_ficheiros_reais_da_caixa_do_b2(self):
        """Os ficheiros reais do B2 são lidos como caixa de palavras."""
        for path in REAL_B2_BOX_FIXTURES:
            exercise_type, content = read_exercise_file(path, VALID_TYPES)
            assert exercise_type == "gap_word_box"
            assert content["topic"] == "Trying and succeeding"
            assert set(content["glosses"]) == set(content["box"])
            answers = [content["example"]["answer"]] + [q["answer"] for q in content["questions"]]
            assert len(set(answers)) == len(answers)
            assert set(answers) <= set(content["box"])

    def test_exemplo_e_opcional(self):
        """Sem exemplo, o campo do exemplo fica nulo."""
        text = (
            VALID_WORD_BOX
            .replace("BOX: boring | all right | awful", "BOX: all right | awful")
            .replace("EXAMPLE: I'm not interested in football. It's so [[0]].\n", "")
            .replace("0=boring | ", "")
            .replace("boring=not interesting | ", "")
        )
        content = _parse_gap_word_box(text)
        assert content["example"] is None
        assert [q["answer"] for q in content["questions"]] == ["awful", "all right"]

    def test_aceita_fins_de_linha_windows_e_bom(self):
        """Fins de linha do Windows e marca de ordem de bytes no início não impedem a leitura."""
        content = _parse_gap_word_box("\ufeff" + VALID_WORD_BOX.replace("\n", "\r\n"))
        assert len(content["questions"]) == 2

    def test_recusa_cada_desvio_ao_formato(self):
        """
        O leitor recusa caixas em falta, fora do sítio, com uma palavra só, com palavras vazias ou
        repetidas; exemplos sem lacuna, com a lacuna errada, fora do sítio ou repetidos; frases e
        diálogos sem lacuna, com duas, com falantes inválidos ou misturados com frases; pistas em
        falta, vazias ou repetidas; e respostas em falta, repetidas, fora da caixa, usadas duas vezes
        ou que deixam palavras da caixa por usar.
        """
        broken = {
            "sem BOX": VALID_WORD_BOX.replace("BOX: boring | all right | awful\n", ""),
            "BOX depois do exemplo": VALID_WORD_BOX.replace("BOX: boring | all right | awful\n\n", "").replace("QUESTIONS:", "BOX: boring | all right | awful\nQUESTIONS:"),
            "BOX com uma palavra": VALID_WORD_BOX.replace("BOX: boring | all right | awful", "BOX: boring"),
            "BOX com palavra vazia": VALID_WORD_BOX.replace("BOX: boring | all right | awful", "BOX: boring | | awful"),
            "BOX com palavras repetidas": VALID_WORD_BOX.replace("BOX: boring | all right | awful", "BOX: boring | boring | awful"),
            "BOX com =": VALID_WORD_BOX.replace("BOX: boring | all right | awful", "BOX: boring | all=right | awful"),
            "BOX repetido": VALID_WORD_BOX.replace("QUESTIONS:", "BOX: boring | all right | awful\nQUESTIONS:"),
            "exemplo sem lacuna": VALID_WORD_BOX.replace("It's so [[0]].", "It's so boring."),
            "exemplo com lacuna errada": VALID_WORD_BOX.replace("It's so [[0]].", "It's so [[1]]."),
            "exemplo depois de QUESTIONS": VALID_WORD_BOX.replace("EXAMPLE: I'm not interested in football. It's so [[0]].\n\nQUESTIONS:\n", "QUESTIONS:\nEXAMPLE: I'm not interested in football. It's so [[0]].\n"),
            "exemplo repetido": VALID_WORD_BOX.replace("QUESTIONS:", "EXAMPLE: So [[0]].\nQUESTIONS:"),
            "linha de fonte": VALID_WORD_BOX.replace("QUESTIONS:\n", "SOURCE: book\nQUESTIONS:\n"),
            "sem QUESTIONS": VALID_WORD_BOX.replace("QUESTIONS:\n", ""),
            "pergunta fora de sequência": VALID_WORD_BOX.replace("2:\nA:", "3:\nA:"),
            "frase sem lacuna": VALID_WORD_BOX.replace("was [[1]]. It rained", "was bad. It rained"),
            "frase com lacuna errada": VALID_WORD_BOX.replace("was [[1]]. It rained", "was [[2]]. It rained"),
            "frase com duas lacunas": VALID_WORD_BOX.replace("was [[1]]. It rained", "was [[1]] [[1]]. It rained"),
            "diálogo sem lacuna": VALID_WORD_BOX.replace("it was [[2]]. There", "it was OK. There"),
            "diálogo com duas lacunas": VALID_WORD_BOX.replace("How was the restaurant?", "How was the [[2]]?"),
            "diálogo com uma linha": VALID_WORD_BOX.replace("A: How was the restaurant?\n", ""),
            "diálogo sem linhas": VALID_WORD_BOX.replace("A: How was the restaurant?\nB: Oh, it was [[2]]. There are better restaurants in my town.\n", ""),
            "linha de diálogo sem texto": VALID_WORD_BOX.replace("A: How was the restaurant?", "A:"),
            "falante inválido": VALID_WORD_BOX.replace("A: How was the restaurant?", "Ann: How was the restaurant?"),
            "diálogo numa pergunta de frase": VALID_WORD_BOX.replace("CLUE: \"It rained every day\"", "A: Really?\nCLUE: \"It rained every day\""),
            "linha de diálogo depois do CLUE": VALID_WORD_BOX.replace("ANSWERS:", "A: More?\nANSWERS:"),
            "sem CLUE numa frase": VALID_WORD_BOX.replace('CLUE: "It rained every day" shows the weather was very bad.\n', ""),
            "sem CLUE no diálogo": VALID_WORD_BOX.replace('CLUE: "There are better restaurants" shows it was OK, but not very good.\n', ""),
            "CLUE vazio": VALID_WORD_BOX.replace('CLUE: "It rained every day" shows the weather was very bad.', "CLUE:"),
            "CLUE repetido": VALID_WORD_BOX.replace('CLUE: "It rained every day" shows the weather was very bad.', 'CLUE: a\nCLUE: b'),
            "falta ANSWERS": VALID_WORD_BOX.replace("ANSWERS: 0=boring | 1=awful | 2=all right\n", ""),
            "falta a resposta do exemplo": VALID_WORD_BOX.replace("0=boring | ", ""),
            "falta a resposta de uma pergunta": VALID_WORD_BOX.replace(" | 2=all right", ""),
            "resposta para pergunta inexistente": VALID_WORD_BOX.replace("2=all right", "2=all right | 3=boring"),
            "resposta 0 sem exemplo": VALID_WORD_BOX.replace("EXAMPLE: I'm not interested in football. It's so [[0]].\n", ""),
            "resposta repetida": VALID_WORD_BOX.replace("0=boring | 1=awful", "0=boring | 0=awful | 1=awful"),
            "resposta fora da caixa": VALID_WORD_BOX.replace("1=awful", "1=terrible"),
            "palavra usada duas vezes": VALID_WORD_BOX.replace("2=all right", "2=awful"),
            "palavra da caixa sem uso": VALID_WORD_BOX.replace("BOX: boring | all right | awful", "BOX: boring | all right | awful | rude").replace("GLOSSES: ", "GLOSSES: rude=not polite | "),
            "GLOSSES antes de ANSWERS": VALID_WORD_BOX.replace("ANSWERS: 0=boring | 1=awful | 2=all right\n", "") + "ANSWERS: 0=boring | 1=awful | 2=all right\n",
            "palavra sem definição": VALID_WORD_BOX.replace(" | awful=very bad", ""),
            "definição a mais": VALID_WORD_BOX.replace("GLOSSES: ", "GLOSSES: rude=not polite | "),
            "definição com a própria palavra": VALID_WORD_BOX.replace("awful=very bad", "awful=very awful"),
            "linha solta depois de GLOSSES": VALID_WORD_BOX + "texto perdido\n",
        }
        for label, text in broken.items():
            with pytest.raises(PracticeFileError):
                _parse_gap_word_box(text)
                raise AssertionError(f"não recusou: {label}")


    def test_item_com_duas_lacunas_tem_a_segunda_como_continuacao(self):
        """
        Num item com duas lacunas, a segunda pergunta fica marcada como continuação da primeira.
        """
        content = _parse_gap_word_box(VALID_WORD_BOX_TWO_GAPS)
        first, second, third, fourth = content["questions"]
        assert first["dialogue"][1] == {"speaker": "B", "text": "No, [[2]]. They're Spanish."}
        assert second == {
            "number": 2, "part_of": 1, "answer": "they aren't",
            "clue": "A short answer with No has the subject and the negative form of be.",
        }
        assert third["stem"] == "[[3]] from Australia? Yes, she [[4]]."
        assert fourth["part_of"] == 3 and "stem" not in fourth and "dialogue" not in fourth

    def test_recusa_continuacoes_mal_formadas(self):
        """
        O leitor recusa itens a que falta a segunda lacuna, lacunas trocadas, continuações sem pista,
        segundas lacunas sem pergunta, e primeiras perguntas marcadas como continuação.
        """
        broken = {
            "falta a segunda lacuna no item": VALID_WORD_BOX_TWO_GAPS.replace("No, [[2]].", "No, they aren't."),
            "lacunas trocadas": VALID_WORD_BOX_TWO_GAPS.replace("[[3]] from Australia? Yes, she [[4]].", "[[4]] from Australia? Yes, she [[3]]."),
            "continuação sem CLUE": VALID_WORD_BOX_TWO_GAPS.replace(
                "4:\nCLUE: The short answer ends with the full form of be.\n", "4:\n"
            ),
            "segunda lacuna sem pergunta": VALID_WORD_BOX_TWO_GAPS.replace(
                "2:\nCLUE: A short answer with No has the subject and the negative form of be.\n\n", ""
            ),
            "primeira pergunta como continuação": VALID_WORD_BOX_TWO_GAPS.replace(
                "1:\nA: [[1]] they Italian?\nB: No, [[2]]. They're Spanish.\n", "1:\n"
            ),
        }
        for label, text in broken.items():
            with pytest.raises(PracticeFileError):
                _parse_gap_word_box(text)
                raise AssertionError(f"não recusou: {label}")

class ParseGapVerbBoxTests:
    """A caixa de verbos: caixa, itens, lacunas, respostas e o verbo de cada item."""
    def test_le_caixa_itens_lacunas_respostas_e_verbos(self):
        """A caixa, os itens, as lacunas, as respostas e o verbo de cada item saem no conteúdo."""
        content = _parse_gap_verb_box(VALID_VERB_BOX)
        assert content["topic"] == "Review of tenses"
        assert content["box"] == ["meet", "produce", "work"]
        assert content["example"] == {
            "stem": "John [[0]] in a small marketing agency at the moment.",
            "answer": "is working",
            "box_verb": "work",
        }
        assert content["items"][0] == {
            "number": 1,
            "gaps": [1, 2],
            "stem": "[[1]] you ever [[2]] anybody famous?",
        }
        assert content["questions"][1] == {
            "number": 2, "answer": "met", "accepted": ["have met"],
            "clue": "After the auxiliary, the present perfect uses the past participle of meet.",
        }
        assert content["item_verbs"] == {"1": "meet", "2": "produce"}

    def test_item_em_dialogo_guarda_as_falas_e_a_lacuna(self):
        """Um item escrito em diálogo guarda as falas e a lacuna."""
        content = _parse_gap_verb_box(VALID_VERB_BOX)
        item = content["items"][1]
        assert item["gaps"] == [3]
        assert item["dialogue"] == [
            {"speaker": "A", "text": "What [[3]] the factory in Porto?"},
            {"speaker": "B", "text": "Design samples."},
        ]

    def test_sem_exemplo_as_lacunas_comecam_em_um(self):
        """Sem exemplo, a numeração das lacunas começa em 1."""
        text = VALID_VERB_BOX.replace(
            "EXAMPLE: John [[0]] in a small marketing agency at the moment.\n\n", "",
        ).replace("0=is working | ", "").replace("VERBS: 0=work | ", "VERBS: ").replace(
            "BOX: meet | produce | work", "BOX: meet | produce",
        )
        content = _parse_gap_verb_box(text)
        assert content["example"] is None
        assert [item["gaps"] for item in content["items"]] == [[1, 2], [3]]

    def test_le_os_ficheiros_reais_do_b2(self):
        """Os ficheiros reais do B2 são lidos como caixa de verbos."""
        for path in REAL_VERB_BOX_FIXTURES:
            content = _parse_gap_verb_box(path.read_text(encoding="utf-8"))
            assert len(content["items"]) == 9
            assert len(content["questions"]) == 12
            assert sorted(content["item_verbs"].values()) + [content["example"]["box_verb"]] == sorted(
                verb for verb in content["box"] if verb != content["example"]["box_verb"]
            ) + [content["example"]["box_verb"]]
            assert [item["gaps"] for item in content["items"]][7] == [10, 11]

    def test_recusa_cada_desvio_ao_formato(self):
        """
        O leitor recusa caixas em falta, com um verbo só ou com verbos repetidos; itens em falta,
        fora de sequência ou com três lacunas; lacunas fora de sequência ou mal escritas; perguntas
        com texto ou sem pista; respostas em falta, de lacunas que não existem ou com parênteses;
        alternativas para o exemplo ou iguais à resposta; e a lista de verbos em falta, incompleta,
        de itens que não existem, com verbos fora da caixa, com o mesmo verbo em dois itens, ou
        escrita fora do sítio.
        """
        broken = {
            "sem BOX": VALID_VERB_BOX.replace("BOX: meet | produce | work\n", ""),
            "BOX com um verbo": VALID_VERB_BOX.replace("BOX: meet | produce | work", "BOX: work"),
            "BOX com repetidos": VALID_VERB_BOX.replace("BOX: meet | produce | work", "BOX: meet | meet | work"),
            "sem ITEMS": VALID_VERB_BOX.replace("ITEMS:\n", ""),
            "item fora de sequência": VALID_VERB_BOX.replace("2:\nA: What", "3:\nA: What"),
            "item com três lacunas": VALID_VERB_BOX.replace(
                "1: [[1]] you ever [[2]] anybody famous?", "1: [[1]] you [[2]] ever [[3]] anybody famous?",
            ),
            "lacuna fora de sequência": VALID_VERB_BOX.replace("[[2]] anybody", "[[3]] anybody"),
            "lacuna mal escrita": VALID_VERB_BOX.replace("[[1]] you ever", "[[1] you ever"),
            "diálogo com uma linha": VALID_VERB_BOX.replace("B: Design samples.\n", ""),
            "pergunta com texto": VALID_VERB_BOX.replace("3:\nCLUE", "3: What does it do?\nCLUE"),
            "pergunta sem CLUE": VALID_VERB_BOX.replace(
                'CLUE: The question asks about the factory\'s job in general, so use the present simple.\n', "",
            ),
            "falta resposta": VALID_VERB_BOX.replace(" | 3=does", ""),
            "resposta de lacuna inexistente": VALID_VERB_BOX.replace("3=does", "3=does | 4=produce"),
            "resposta com parênteses": VALID_VERB_BOX.replace("3=does", "3=does (not)"),
            "ACCEPTED do exemplo": VALID_VERB_BOX.replace("ACCEPTED: 2=have met", "ACCEPTED: 0=works"),
            "ACCEPTED igual à resposta": VALID_VERB_BOX.replace("ACCEPTED: 2=have met", "ACCEPTED: 2=  MET "),
            "sem VERBS": VALID_VERB_BOX.replace("VERBS: 0=work | 1=meet | 2=produce\n", ""),
            "VERBS sem um item": VALID_VERB_BOX.replace("VERBS: 0=work | 1=meet | 2=produce", "VERBS: 0=work | 1=meet"),
            "VERBS de item inexistente": VALID_VERB_BOX.replace(
                "VERBS: 0=work | 1=meet | 2=produce", "VERBS: 0=work | 1=meet | 2=produce | 3=meet",
            ),
            "verbo fora da caixa": VALID_VERB_BOX.replace("2=produce", "2=design"),
            "verbo da caixa em dois itens": VALID_VERB_BOX.replace(
                "VERBS: 0=work | 1=meet | 2=produce", "VERBS: 0=work | 1=meet | 2=meet",
            ),
            "VERBS antes de ANSWERS": VALID_VERB_BOX.replace(
                "ANSWERS: 0=is working | 1=Have | 2=met | 3=does\nACCEPTED: 2=have met\nVERBS: 0=work | 1=meet | 2=produce",
                "VERBS: 0=work | 1=meet | 2=produce\nANSWERS: 0=is working | 1=Have | 2=met | 3=does\nACCEPTED: 2=have met",
            ),
        }
        for label, text in broken.items():
            with pytest.raises(PracticeFileError):
                _parse_gap_verb_box(text)
                raise AssertionError(f"não recusou: {label}")


class ParseSpokenRoleplayTests:
    """A parte falada: situação, papéis, expressões-alvo, conversa modelo e fases."""
    def test_le_situacao_papeis_expressoes_modelo_e_fases(self):
        """
        A situação, os papéis, as expressões-alvo, a conversa modelo e as fases saem no conteúdo.
        """
        content = _parse_spoken_roleplay(VALID_SPOKEN)
        assert content["topic"] == "Ending conversations"
        assert content["situation"] == "You are talking to a friend, but you have to leave."
        assert content["role_bot"] == "The friend, in no hurry."
        assert content["role_student"] == "You. Say you have to leave and close the conversation."
        assert content["targets"] == [
            "We really must go", "It was great to see you again", "We must meet up soon",
        ]
        assert content["model"] == [
            {"speaker": "SAM", "text": "We really must go. We're late."},
            {"speaker": "JAMES", "text": "It was great to see you again."},
        ]
        assert content["phases"] == [
            {"number": 1, "task": "Say that you have to leave and why.", "targets": ["We really must go"]},
            {
                "number": 2,
                "task": "Close the conversation and arrange to meet again.",
                "targets": ["It was great to see you again", "We must meet up soon"],
            },
        ]

    def test_le_os_ficheiros_reais_das_partes_orais(self):
        """Os ficheiros reais do B1 e do B2 são lidos como parte falada."""
        for path in REAL_SPOKEN_FIXTURES:
            exercise_type, content = read_exercise_file(path, VALID_TYPES)
            assert exercise_type == "spoken_roleplay"
            assert len(content["model"]) >= 2
            assert len(content["phases"]) == 3
            pedidas = [item for phase in content["phases"] for item in phase["targets"]]
            assert len(pedidas) == len(set(pedidas))
            assert set(pedidas) <= set(content["targets"])

    def test_recusa_cada_desvio_ao_formato(self):
        """
        O leitor recusa situações em falta, papéis fora de ordem ou vazios, listas de expressões com
        uma só ou repetidas, conversas modelo com uma linha, sem falante ou com lacunas, fases fora
        de sequência, sem tarefa ou sem expressões, expressões pedidas fora da lista ou em duas
        fases, e as fases escritas antes da conversa modelo.
        """
        broken = {
            "sem SITUATION": VALID_SPOKEN.replace("SITUATION: You are talking to a friend, but you have to leave.\n", ""),
            "papéis fora de ordem": VALID_SPOKEN.replace(
                "ROLE_BOT: The friend, in no hurry.\nROLE_STUDENT: You. Say you have to leave and close the conversation.",
                "ROLE_STUDENT: You. Say you have to leave and close the conversation.\nROLE_BOT: The friend, in no hurry.",
            ),
            "papel vazio": VALID_SPOKEN.replace("ROLE_BOT: The friend, in no hurry.", "ROLE_BOT:"),
            "TARGET com uma expressão": VALID_SPOKEN.replace(
                "TARGET: We really must go | It was great to see you again | We must meet up soon",
                "TARGET: We really must go",
            ),
            "TARGET repetido": VALID_SPOKEN.replace(
                "TARGET: We really must go | It was great to see you again | We must meet up soon",
                "TARGET: We really must go | We really must go | We must meet up soon",
            ),
            "MODEL com uma linha": VALID_SPOKEN.replace("JAMES: It was great to see you again.\n", ""),
            "MODEL sem falante": VALID_SPOKEN.replace("SAM: We really must go.", "We really must go."),
            "MODEL com lacuna": VALID_SPOKEN.replace("JAMES: It was great", "JAMES: It was [[1]] great"),
            "fase fora de sequência": VALID_SPOKEN.replace("2: Close the conversation", "3: Close the conversation"),
            "fase sem tarefa": VALID_SPOKEN.replace("1: Say that you have to leave and why.", "1:"),
            "fase sem TARGETS": VALID_SPOKEN.replace("TARGETS: We really must go\n", ""),
            "TARGETS fora de TARGET": VALID_SPOKEN.replace("TARGETS: We really must go", "TARGETS: Got to go"),
            "expressão pedida em duas fases": VALID_SPOKEN.replace(
                "TARGETS: It was great to see you again | We must meet up soon",
                "TARGETS: We really must go | We must meet up soon",
            ),
            "PHASES antes de MODEL": VALID_SPOKEN.replace("MODEL:\n", "").replace("PHASES:\n", "PHASES:\nMODEL:\n"),
        }
        for label, text in broken.items():
            with pytest.raises(PracticeFileError):
                _parse_spoken_roleplay(text)
                raise AssertionError(f"não recusou: {label}")


class ParseExcerptOrderTests:
    """A ordenação de excertos: excertos, o excerto dado e as posições."""
    def test_le_excertos_o_que_o_livro_da_e_as_posicoes(self):
        """Os excertos, o excerto já dado e as posições saem no conteúdo."""
        content = _parse_excerpt_order(VALID_EXCERPT_ORDER)
        assert content["topic"] == "Explaining and checking understanding"
        assert [excerpt["number"] for excerpt in content["excerpts"]] == [1, 2, 3]
        assert content["excerpts"][1]["text"] == "You don't need to get a very expensive camera."
        assert content["given"] == {"number": 2, "position": 1}
        # o excerto do GIVEN: não é pergunta; a posição vai como texto, para a
        # correcção escrita de bank_grading.py
        assert content["questions"] == [
            {"number": 1, "answer": "3", "clue": "It checks the whole explanation at once."},
            {"number": 3, "answer": "2", "clue": "It replies to the excerpt about not needing an expensive one."},
        ]

    def test_given_e_opcional(self):
        """Sem excerto dado, o campo fica nulo."""
        text = VALID_EXCERPT_ORDER.replace("GIVEN: 2\n\n", "").replace(
            "2: You don't need to get a very expensive camera.",
            "2: You don't need to get a very expensive camera.\nCLUE: It opens the explanation.",
        )
        content = _parse_excerpt_order(text)
        assert content["given"] is None
        assert len(content["questions"]) == 3

    def test_aceita_fins_de_linha_windows_e_bom(self):
        """Fins de linha do Windows e marca de ordem de bytes no início não impedem a leitura."""
        content = _parse_excerpt_order("\ufeff" + VALID_EXCERPT_ORDER.replace("\n", "\r\n"))
        assert len(content["excerpts"]) == 3

    def test_le_os_ficheiros_reais(self):
        """Os ficheiros reais do B2 são lidos como ordenação de excertos."""
        for path in REAL_EXCERPT_ORDER_FIXTURES:
            exercise_type, content = read_exercise_file(path, VALID_TYPES)
            assert exercise_type == "excerpt_order"
            assert len(content["excerpts"]) == 6
            assert content["given"] == {"number": 4, "position": 1}
            positions = sorted(int(question["answer"]) for question in content["questions"])
            assert positions == [2, 3, 4, 5, 6]
            assert all(question["clue"] for question in content["questions"])

    def test_recusa_cada_desvio_ao_formato(self):
        """
        O leitor recusa listas de excertos em falta, com menos de três, fora de sequência, vazios ou
        repetidos; pistas em falta ou postas no excerto dado; o excerto dado fora do sítio ou
        inexistente; e posições em falta, repetidas, fora do intervalo, que não são número ou de
        excertos que não existem.
        """
        broken = {
            "sem EXCERPTS": VALID_EXCERPT_ORDER.replace("EXCERPTS:\n", ""),
            "menos de três excertos": VALID_EXCERPT_ORDER.replace(
                "3: But whatever camera you buy, read the instructions carefully.\nCLUE: It replies to the excerpt about not needing an expensive one.\n",
                "",
            ).replace(" | 3=2", ""),
            "excerto fora de sequência": VALID_EXCERPT_ORDER.replace("3: But whatever", "4: But whatever"),
            "excerto vazio": VALID_EXCERPT_ORDER.replace("2: You don't need to get a very expensive camera.", "2:"),
            "excerto repetido": VALID_EXCERPT_ORDER.replace(
                "3: But whatever camera you buy, read the instructions carefully.",
                "3: Is that clear? Do you want me to explain any of this again?",
            ),
            "sem CLUE": VALID_EXCERPT_ORDER.replace("CLUE: It checks the whole explanation at once.\n", ""),
            "CLUE no excerto do GIVEN": VALID_EXCERPT_ORDER.replace(
                "2: You don't need to get a very expensive camera.",
                "2: You don't need to get a very expensive camera.\nCLUE: It opens the explanation.",
            ),
            "GIVEN depois dos excertos": VALID_EXCERPT_ORDER.replace("GIVEN: 2\n\n", "").replace(
                "ANSWERS:", "GIVEN: 2\nANSWERS:",
            ),
            "GIVEN de um excerto que não existe": VALID_EXCERPT_ORDER.replace("GIVEN: 2", "GIVEN: 9"),
            "falta ANSWERS": VALID_EXCERPT_ORDER.split("ANSWERS:")[0],
            "falta a posição de um excerto": VALID_EXCERPT_ORDER.replace(" | 3=2", ""),
            "posição de um excerto que não existe": VALID_EXCERPT_ORDER.replace("3=2", "3=2 | 9=2"),
            "posição repetida": VALID_EXCERPT_ORDER.replace("1=3 | 2=1 | 3=2", "1=2 | 2=1 | 3=2"),
            "posição fora do intervalo": VALID_EXCERPT_ORDER.replace("1=3 |", "1=4 |"),
            "posição que não é número": VALID_EXCERPT_ORDER.replace("1=3 |", "1=last |"),
            "linha solta num excerto": VALID_EXCERPT_ORDER.replace("ANSWERS:", "texto perdido\nANSWERS:"),
            "excerto antes de EXCERPTS": VALID_EXCERPT_ORDER.replace("EXCERPTS:\n1:", "1:"),
        }
        for label, text in broken.items():
            with pytest.raises(PracticeFileError):
                _parse_excerpt_order(text)
                raise AssertionError(f"não recusou: {label}")


class ParseWordOrderTests:
    """A ordenação de palavras: blocos, pontuação, exemplo, respostas e pistas."""
    def test_le_blocos_pontuacao_exemplo_respostas_e_pistas(self):
        """Os blocos, a pontuação final, o exemplo, as respostas e as pistas saem no conteúdo."""
        content = _parse_word_order(VALID_WORD_ORDER)
        assert content["topic"] == "Question forms"
        assert content["example"] == {
            "words": ["you", "Sarah's friend", "are"],
            "punctuation": "?",
            "answer": "Are you Sarah's friend?",
        }
        assert content["questions"][0] == {
            "number": 1,
            "words": ["work", "a bank", "he", "does", "in"],
            "punctuation": "?",
            "answer": "Does he work in a bank?",
            "accepted": [],
            "clue": "In present simple questions, does comes before the subject.",
        }
        assert "glosses" not in content

    def test_exemplo_e_opcional(self):
        """Sem exemplo, o campo do exemplo fica nulo."""
        text = (
            VALID_WORD_ORDER
            .replace("EXAMPLE: you / Sarah's friend / are ?\n", "")
            .replace("0=Are you Sarah's friend? | ", "")
        )
        assert _parse_word_order(text)["example"] is None

    def test_aceita_fins_de_linha_windows_e_bom(self):
        """Fins de linha do Windows e marca de ordem de bytes no início não impedem a leitura."""
        content = _parse_word_order("\ufeff" + VALID_WORD_ORDER.replace("\n", "\r\n"))
        assert len(content["questions"]) == 2

    def test_recusa_cada_desvio_ao_formato(self):
        """
        O leitor recusa exemplos sem pontuação, com pontuação colada, com um bloco só, fora do sítio
        ou com pista; perguntas fora de sequência, sem pontuação, com blocos vazios ou repetidos, ou
        sem pista; e respostas em falta, repetidas, que não usam todos os blocos, que usam um bloco a
        mais, com pontuação diferente, com espaço antes da pontuação ou com maiúscula a meio.
        """
        broken = {
            "exemplo sem pontuação": VALID_WORD_ORDER.replace("are ?", "are"),
            "exemplo com pontuação colada": VALID_WORD_ORDER.replace("are ?", "are?"),
            "exemplo com um bloco": VALID_WORD_ORDER.replace("EXAMPLE: you / Sarah's friend / are ?", "EXAMPLE: you ?"),
            "exemplo depois de QUESTIONS": VALID_WORD_ORDER.replace("EXAMPLE: you / Sarah's friend / are ?\n\nQUESTIONS:\n", "QUESTIONS:\nEXAMPLE: you / Sarah's friend / are ?\n"),
            "exemplo com CLUE": VALID_WORD_ORDER.replace("are ?\n", "are ?\nCLUE: a clue\n"),
            "linha de fonte": VALID_WORD_ORDER.replace("QUESTIONS:\n", "SOURCE: book\nQUESTIONS:\n"),
            "sem QUESTIONS": VALID_WORD_ORDER.replace("QUESTIONS:\n", ""),
            "pergunta fora de sequência": VALID_WORD_ORDER.replace("2: go to", "3: go to"),
            "pergunta sem pontuação": VALID_WORD_ORDER.replace("does / in ?", "does / in"),
            "bloco vazio": VALID_WORD_ORDER.replace("work / a bank /", "work / / a bank /"),
            "blocos repetidos": VALID_WORD_ORDER.replace("work / a bank / he", "work / he / he"),
            "sem CLUE": VALID_WORD_ORDER.replace("CLUE: In present simple questions, does comes before the subject.\n", ""),
            "CLUE vazio": VALID_WORD_ORDER.replace("CLUE: In present simple questions, does comes before the subject.", "CLUE:"),
            "CLUE repetido": VALID_WORD_ORDER.replace("CLUE: Which + noun goes first, and to stays at the end.", "CLUE: a\nCLUE: b"),
            "linha solta numa pergunta": VALID_WORD_ORDER.replace("ANSWERS:", "texto perdido\nANSWERS:"),
            "falta ANSWERS": VALID_WORD_ORDER.split("ANSWERS:")[0],
            "falta a resposta do exemplo": VALID_WORD_ORDER.replace("0=Are you Sarah's friend? | ", ""),
            "falta a resposta de uma pergunta": VALID_WORD_ORDER.replace(" | 2=Which university did you go to?", ""),
            "resposta para pergunta inexistente": VALID_WORD_ORDER.replace("go to?\n", "go to? | 3=Why?\n"),
            "resposta 0 sem exemplo": VALID_WORD_ORDER.replace("EXAMPLE: you / Sarah's friend / are ?\n", ""),
            "resposta com texto depois da pontuação": VALID_WORD_ORDER.replace("Does he work in a bank?", "Does he work in a bank?x"),
            "resposta que não usa um bloco": VALID_WORD_ORDER.replace("Does he work in a bank?", "Does he work in bank?"),
            "resposta com um bloco a mais": VALID_WORD_ORDER.replace("Does he work in a bank?", "Does he really work in a bank?"),
            "resposta com pontuação diferente": VALID_WORD_ORDER.replace("Does he work in a bank?", "Does he work in a bank."),
            "resposta com espaço antes da pontuação": VALID_WORD_ORDER.replace("Does he work in a bank?", "Does he work in a bank ?"),
            "resposta com maiúscula a meio": VALID_WORD_ORDER.replace("Which university did you go to?", "Which University did you go to?"),
            "resposta repetida": VALID_WORD_ORDER.replace("0=Are you Sarah's friend?", "0=Are you Sarah's friend? | 0=Are you Sarah's friend?"),
            "linha solta depois de ANSWERS": VALID_WORD_ORDER + "texto perdido\n",
        }
        for label, text in broken.items():
            with pytest.raises(PracticeFileError):
                _parse_word_order(text)
                raise AssertionError(f"não recusou: {label}")

    def test_primeira_letra_da_resposta_pode_ser_minuscula(self):
        """A resposta pode começar por minúscula quando o bloco também começa."""
        text = VALID_WORD_ORDER.replace("1=Does he work in a bank?", "1=does he work in a bank?")
        assert _parse_word_order(text)["questions"][0]["answer"] == "does he work in a bank?"


class ParseLetterOrderTests:
    """A ordenação de letras: letras, exemplo, respostas e pistas."""
    def test_le_letras_exemplo_respostas_e_pistas(self):
        """As letras, o exemplo, as respostas e as pistas saem no conteúdo."""
        content = _parse_letter_order(VALID_LETTER_ORDER)
        assert content["topic"] == "Countries"
        assert content["example"] == {
            "stem": "Rio de Janeiro is in [[0]].",
            "letters": ["r", "a", "b", "i", "l", "z"],
            "answer": "Brazil",
            "shape": "Aaaaaa",
        }
        # A forma diz ao browser onde ficam a maiúscula e o espaço: sem ela, a
        # resposta aparecia dentro da frase como "theuk".
        assert content["questions"][1] == {
            "number": 2,
            "stem": "Manchester and London are in [[2]].",
            "letters": ["u", "t", "e", "h", "k"],
            "answer": "the UK",
            "shape": "aaa AA",
            "clue": "This country has two words and starts with the.",
        }
        assert "glosses" not in content

    def test_exemplo_e_opcional(self):
        """Sem exemplo, o campo do exemplo fica nulo."""
        text = (
            VALID_LETTER_ORDER
            .replace("EXAMPLE: Rio de Janeiro is in [[0]].\nLETTERS: r a b i l z\n", "")
            .replace("0=Brazil | ", "")
        )
        assert _parse_letter_order(text)["example"] is None

    def test_resposta_com_pontos_usa_so_as_letras(self):
        """Uma resposta com pontos é comparada só pelas letras."""
        text = (
            VALID_LETTER_ORDER
            .replace("LETTERS: u t e h k", "LETTERS: s h u t e")
            .replace("2=the UK", "2=the U.S.")
        )
        assert _parse_letter_order(text)["questions"][1]["answer"] == "the U.S."

    def test_aceita_fins_de_linha_windows_e_bom(self):
        """Fins de linha do Windows e marca de ordem de bytes no início não impedem a leitura."""
        content = _parse_letter_order("\ufeff" + VALID_LETTER_ORDER.replace("\n", "\r\n"))
        assert len(content["questions"]) == 2

    def test_recusa_cada_desvio_ao_formato(self):
        """
        O leitor recusa exemplos sem letras, com pista, sem lacuna ou com a lacuna errada; perguntas
        fora de sequência, com duas lacunas, sem letras, com as letras fora do sítio, repetidas,
        coladas, em maiúscula, com sinais ou com uma letra só, e sem pista; e respostas em falta, de
        perguntas que não existem, com letras a mais, a menos ou diferentes, ou já pela ordem certa.
        """
        broken = {
            "exemplo sem LETTERS": VALID_LETTER_ORDER.replace("LETTERS: r a b i l z\n", ""),
            "exemplo com CLUE": VALID_LETTER_ORDER.replace("LETTERS: r a b i l z\n", "LETTERS: r a b i l z\nCLUE: a clue\n"),
            "exemplo sem lacuna": VALID_LETTER_ORDER.replace("Rio de Janeiro is in [[0]].", "Rio de Janeiro is in Brazil."),
            "exemplo com a lacuna errada": VALID_LETTER_ORDER.replace("is in [[0]].", "is in [[1]]."),
            "sem QUESTIONS": VALID_LETTER_ORDER.replace("QUESTIONS:\n", ""),
            "pergunta fora de sequência": VALID_LETTER_ORDER.replace("2: Manchester", "3: Manchester"),
            "pergunta com duas lacunas": VALID_LETTER_ORDER.replace("Rome and Bologna are in [[1]].", "[[1]] and Bologna are in [[1]]."),
            "pergunta sem LETTERS": VALID_LETTER_ORDER.replace("LETTERS: t i l y a\n", ""),
            "LETTERS depois da CLUE": VALID_LETTER_ORDER.replace(
                "LETTERS: t i l y a\nCLUE: Rome is the capital city of this country.",
                "CLUE: Rome is the capital city of this country.\nLETTERS: t i l y a",
            ),
            "LETTERS repetido": VALID_LETTER_ORDER.replace("LETTERS: t i l y a", "LETTERS: t i l y a\nLETTERS: t i l y a"),
            "LETTERS coladas": VALID_LETTER_ORDER.replace("LETTERS: t i l y a", "LETTERS: tilya"),
            "LETTERS com maiúscula": VALID_LETTER_ORDER.replace("LETTERS: t i l y a", "LETTERS: t I l y a"),
            "LETTERS com um sinal": VALID_LETTER_ORDER.replace("LETTERS: t i l y a", "LETTERS: t i l y a ."),
            "LETTERS com uma letra só": VALID_LETTER_ORDER.replace("LETTERS: t i l y a", "LETTERS: t"),
            "sem CLUE": VALID_LETTER_ORDER.replace("CLUE: Rome is the capital city of this country.\n", ""),
            "CLUE vazio": VALID_LETTER_ORDER.replace("CLUE: Rome is the capital city of this country.", "CLUE:"),
            "linha solta numa pergunta": VALID_LETTER_ORDER.replace("ANSWERS:", "texto perdido\nANSWERS:"),
            "falta ANSWERS": VALID_LETTER_ORDER.split("ANSWERS:")[0],
            "falta a resposta do exemplo": VALID_LETTER_ORDER.replace("0=Brazil | ", ""),
            "falta a resposta de uma pergunta": VALID_LETTER_ORDER.replace(" | 2=the UK", ""),
            "resposta para pergunta inexistente": VALID_LETTER_ORDER.replace("2=the UK", "2=the UK | 3=Spain"),
            "resposta 0 sem exemplo": VALID_LETTER_ORDER.replace("EXAMPLE: Rio de Janeiro is in [[0]].\nLETTERS: r a b i l z\n", ""),
            "resposta com uma letra a mais": VALID_LETTER_ORDER.replace("1=Italy", "1=Itally"),
            "resposta com uma letra a menos": VALID_LETTER_ORDER.replace("2=the UK", "2=UK"),
            "resposta com outras letras": VALID_LETTER_ORDER.replace("1=Italy", "1=Italo"),
            "letras já pela ordem da resposta": VALID_LETTER_ORDER.replace("LETTERS: t i l y a", "LETTERS: i t a l y"),
            "linha solta depois de ANSWERS": VALID_LETTER_ORDER + "texto perdido\n",
        }
        for label, text in broken.items():
            with pytest.raises(PracticeFileError):
                _parse_letter_order(text)
                raise AssertionError(f"não recusou: {label}")

    def test_vocabulario_nao_exige_glosses(self):
        """Um exercício de vocabulário deste tipo não é obrigado a trazer definições."""
        assert _required_feedback_error("vocabulary", _parse_letter_order(VALID_LETTER_ORDER)) is None


class ParseSentenceCorrectionTests:
    """A correcção de frase: frases, exemplo, respostas, alternativas e pistas."""
    def test_le_frases_exemplo_respostas_alternativas_e_pistas(self):
        """As frases, o exemplo, as respostas, as alternativas e as pistas saem no conteúdo."""
        content = _parse_sentence_correction(VALID_SENTENCE_CORRECTION)
        assert content["example"] == {"sentence": "He's a student He's in your class.", "answer": "He's a student. He's in your class."}
        assert content["questions"][0] == {
            "number": 1,
            "sentence": "This is diana",
            "answer": "This is Diana.",
            "accepted": ["This is Diana!"],
            "clue": "Names of people start with a capital letter, and a sentence ends with a full stop.",
        }
        # UNCHANGED: não vai para o conteúdo: diria ao aluno que a frase está certa.
        assert content["questions"][1]["answer"] == "I'm from Mexico."
        assert all("unchanged" not in question for question in content["questions"])

    def test_exemplo_e_opcional(self):
        """Sem exemplo, o campo do exemplo fica nulo."""
        text = (
            VALID_SENTENCE_CORRECTION
            .replace("EXAMPLE: He's a student He's in your class.\n", "")
            .replace("0=He's a student. He's in your class. | ", "")
        )
        assert _parse_sentence_correction(text)["example"] is None

    def test_recusa_cada_desvio_ao_formato(self):
        """
        O leitor recusa respostas iguais à frase sem a marca de frase certa e diferentes com ela,
        frases com barra, marcas com outro valor ou fora do sítio, perguntas sem frase, sem pista ou
        fora de sequência, respostas em falta, alternativas que repetem a resposta, para o exemplo ou
        fora do sítio.
        """
        broken = {
            "resposta igual à frase sem UNCHANGED": VALID_SENTENCE_CORRECTION.replace("UNCHANGED: yes\n", ""),
            "resposta diferente com UNCHANGED": VALID_SENTENCE_CORRECTION.replace("2=I'm from Mexico.", "2=I'm from Mexico!"),
            "igual à frase, só com espaços a mais": VALID_SENTENCE_CORRECTION.replace("1=This is Diana.", "1=This  is diana"),
            "exemplo igual à resposta": VALID_SENTENCE_CORRECTION.replace("0=He's a student. He's in your class.", "0=He's a student He's in your class."),
            "UNCHANGED com outro valor": VALID_SENTENCE_CORRECTION.replace("UNCHANGED: yes", "UNCHANGED: no"),
            "UNCHANGED depois da CLUE": VALID_SENTENCE_CORRECTION.replace(
                "UNCHANGED: yes\nCLUE: Look at the first letter, the country and the end of the sentence.",
                "CLUE: Look at the first letter, the country and the end of the sentence.\nUNCHANGED: yes",
            ),
            "pergunta sem frase": VALID_SENTENCE_CORRECTION.replace("1: This is diana", "1:"),
            "frase com barra": VALID_SENTENCE_CORRECTION.replace("1: This is diana", "1: This is diana | Anna"),
            "sem CLUE": VALID_SENTENCE_CORRECTION.replace("CLUE: Names of people start with a capital letter, and a sentence ends with a full stop.\n", ""),
            "pergunta fora de sequência": VALID_SENTENCE_CORRECTION.replace("3: We're japanese", "4: We're japanese"),
            "falta ANSWERS": VALID_SENTENCE_CORRECTION.split("ANSWERS:")[0],
            "falta uma resposta": VALID_SENTENCE_CORRECTION.replace(" | 3=We're Japanese. We're from Tokyo.", ""),
            "ACCEPTED repete a resposta": VALID_SENTENCE_CORRECTION.replace("1=This is Diana!", "1=This is  Diana."),
            "ACCEPTED para o exemplo": VALID_SENTENCE_CORRECTION.replace("1=This is Diana!", "0=He's a student!"),
            "ACCEPTED antes de ANSWERS": VALID_SENTENCE_CORRECTION.replace("ANSWERS:", "ACCEPTED: 1=This is Diana!\nANSWERS:"),
            "linha solta": VALID_SENTENCE_CORRECTION + "texto perdido\n",
        }
        for label, text in broken.items():
            with pytest.raises(PracticeFileError):
                _parse_sentence_correction(text)
                raise AssertionError(f"não recusou: {label}")


class ParseWordInsertionTests:
    """A colocação de palavra: frases candidatas por posição, palavras, respostas e alternativas."""
    def test_frases_candidatas_por_posicao(self):
        """As frases candidatas são a frase com a palavra em cada posição possível."""
        assert _insertion_sentences("We go to school.", "usually") == [
            "Usually we go to school.",
            "We usually go to school.",
            "We go usually to school.",
            "We go to usually school.",
        ]
        assert _insertion_sentences("I hope so.", "really")[0] == "Really I hope so."
        assert _insertion_sentences("I'm sure.", "pretty")[0] == "Pretty I'm sure."

    def test_le_frases_palavras_respostas_alternativas_e_pistas(self):
        """As frases, as palavras, as respostas, as alternativas e as pistas saem no conteúdo."""
        content = _parse_word_insertion(VALID_WORD_INSERTION)
        assert content["topic"] == "Adverbs"
        assert content["example"] == {
            "sentence": "They see their grandchildren now.",
            "word": "hardly ever",
            "answer": "They hardly ever see their grandchildren now.",
        }
        assert content["questions"][0] == {
            "number": 1,
            "sentence": "We go to Italian restaurants.",
            "word": "usually",
            "answer": "We usually go to Italian restaurants.",
            "accepted": ["Usually we go to Italian restaurants."],
            "clue": "Frequency adverbs go before the main verb.",
        }
        assert content["questions"][1]["accepted"] == ["I hope he really comes!"]

    def test_exemplo_e_accepted_sao_opcionais(self):
        """Sem exemplo e sem alternativas, os campos ficam nulos ou vazios."""
        text = (
            VALID_WORD_INSERTION
            .replace("EXAMPLE: They see their grandchildren now.\nWORD: hardly ever\n", "")
            .replace("0=They hardly ever see their grandchildren now. | ", "")
            .replace("ACCEPTED: 1=Usually we go to Italian restaurants. | 2=I hope he really comes!\n", "")
        )
        content = _parse_word_insertion(text)
        assert content["example"] is None
        assert [q["accepted"] for q in content["questions"]] == [[], []]

    def test_aceita_fins_de_linha_windows_e_bom(self):
        """Fins de linha do Windows e marca de ordem de bytes no início não impedem a leitura."""
        content = _parse_word_insertion("\ufeff" + VALID_WORD_INSERTION.replace("\n", "\r\n"))
        assert len(content["questions"]) == 2

    def test_recusa_cada_desvio_ao_formato(self):
        """
        O leitor recusa exemplos sem palavra, com palavra vazia, com pista, com uma palavra só ou
        fora do sítio; frases com lacuna, com sinal de igual ou com espaço duplo; perguntas sem
        palavra, com a palavra repetida ou sem pista; respostas em falta, com outra palavra, com a
        frase alterada, depois da última palavra ou sem maiúscula inicial; e alternativas inválidas,
        iguais à resposta, repetidas, para o exemplo ou para perguntas que não existem.
        """
        broken = {
            "exemplo sem WORD": VALID_WORD_INSERTION.replace("WORD: hardly ever\n", ""),
            "exemplo com WORD vazio": VALID_WORD_INSERTION.replace("WORD: hardly ever", "WORD:"),
            "exemplo com CLUE": VALID_WORD_INSERTION.replace("WORD: hardly ever\n", "WORD: hardly ever\nCLUE: a clue\n"),
            "exemplo com uma palavra": VALID_WORD_INSERTION.replace("EXAMPLE: They see their grandchildren now.", "EXAMPLE: Now.").replace("0=They hardly ever see their grandchildren now.", "0=Hardly ever now."),
            "exemplo depois de QUESTIONS": VALID_WORD_INSERTION.replace("EXAMPLE: They see their grandchildren now.\nWORD: hardly ever\n\nQUESTIONS:\n", "QUESTIONS:\nEXAMPLE: They see their grandchildren now.\nWORD: hardly ever\n"),
            "linha de fonte": VALID_WORD_INSERTION.replace("QUESTIONS:\n", "SOURCE: book\nQUESTIONS:\n"),
            "sem QUESTIONS": VALID_WORD_INSERTION.replace("QUESTIONS:\n", ""),
            "pergunta fora de sequência": VALID_WORD_INSERTION.replace("2: I hope", "3: I hope"),
            "frase com lacuna": VALID_WORD_INSERTION.replace("We go to Italian restaurants.\nWORD", "We [[1]] go to Italian restaurants.\nWORD"),
            "frase com =": VALID_WORD_INSERTION.replace("I hope he comes!\nWORD", "I hope he = comes!\nWORD"),
            "frase com espaço duplo": VALID_WORD_INSERTION.replace("I hope he comes!\nWORD", "I hope  he comes!\nWORD"),
            "pergunta sem WORD": VALID_WORD_INSERTION.replace("WORD: usually\n", ""),
            "WORD repetido": VALID_WORD_INSERTION.replace("WORD: usually\n", "WORD: usually\nWORD: often\n"),
            "CLUE antes de WORD": VALID_WORD_INSERTION.replace("WORD: usually\nCLUE: Frequency adverbs go before the main verb.", "CLUE: Frequency adverbs go before the main verb.\nWORD: usually"),
            "sem CLUE": VALID_WORD_INSERTION.replace("CLUE: really goes before the verb it makes stronger.\n", ""),
            "CLUE vazio": VALID_WORD_INSERTION.replace("CLUE: Frequency adverbs go before the main verb.", "CLUE:"),
            "falta ANSWERS": VALID_WORD_INSERTION.split("ANSWERS:")[0],
            "falta a resposta do exemplo": VALID_WORD_INSERTION.replace("0=They hardly ever see their grandchildren now. | ", ""),
            "falta a resposta de uma pergunta": VALID_WORD_INSERTION.replace(" | 2=I really hope he comes!", ""),
            "resposta para pergunta inexistente": VALID_WORD_INSERTION.replace("2=I really hope he comes!\n", "2=I really hope he comes! | 3=No.\n"),
            "resposta 0 sem exemplo": VALID_WORD_INSERTION.replace("EXAMPLE: They see their grandchildren now.\nWORD: hardly ever\n", ""),
            "resposta com outra palavra": VALID_WORD_INSERTION.replace("1=We usually go", "1=We often go"),
            "resposta com a frase alterada": VALID_WORD_INSERTION.replace("1=We usually go to Italian restaurants.", "1=We usually go to French restaurants."),
            "resposta depois da última palavra": VALID_WORD_INSERTION.replace("2=I really hope he comes!", "2=I hope he comes! really"),
            "resposta sem maiúscula no início": VALID_WORD_INSERTION.replace("ACCEPTED: 1=Usually we go", "ACCEPTED: 1=usually We go"),
            "ACCEPTED antes de ANSWERS": VALID_WORD_INSERTION.replace("ANSWERS: 0=They hardly ever see their grandchildren now. | 1=We usually go to Italian restaurants. | 2=I really hope he comes!\nACCEPTED: 1=Usually we go to Italian restaurants. | 2=I hope he really comes!\n", "ACCEPTED: 1=Usually we go to Italian restaurants.\nANSWERS: 0=They hardly ever see their grandchildren now. | 1=We usually go to Italian restaurants. | 2=I really hope he comes!\n"),
            "ACCEPTED repetido": VALID_WORD_INSERTION + "ACCEPTED: 2=I hope he really comes!\n",
            "alternativa inválida": VALID_WORD_INSERTION.replace("2=I hope he really comes!", "2=I hope he comes really!"),
            "alternativa igual à resposta": VALID_WORD_INSERTION.replace("2=I hope he really comes!", "2=I really hope he comes!"),
            "alternativa repetida": VALID_WORD_INSERTION.replace("2=I hope he really comes!", "2=I hope he really comes! | 2=I hope he really comes!"),
            "alternativa para pergunta inexistente": VALID_WORD_INSERTION.replace("2=I hope he really comes!", "2=I hope he really comes! | 3=Really no."),
            "alternativa para o exemplo": VALID_WORD_INSERTION.replace("2=I hope he really comes!", "2=I hope he really comes! | 0=Hardly ever they see their grandchildren now."),
            "linha solta depois de ACCEPTED": VALID_WORD_INSERTION + "texto perdido\n",
        }
        for label, text in broken.items():
            with pytest.raises(PracticeFileError):
                _parse_word_insertion(text)
                raise AssertionError(f"não recusou: {label}")


class ReadExerciseFileTests:
    """A leitura pelo tipo declarado no ficheiro, e os ficheiros reais das fixtures."""
    def test_type_desconhecido_e_type_sem_formato_txt_sao_recusados(self):
        """Um tipo desconhecido e um tipo sem formato de texto são recusados."""
        with tempfile.TemporaryDirectory() as folder:
            unknown = Path(folder) / "unknown.txt"
            unknown.write_text(VALID.replace("TYPE: gap_multiple_choice", "TYPE: open_cloze"), encoding="utf-8")
            with pytest.raises(PracticeFileError):
                read_exercise_file(unknown, VALID_TYPES)

            no_parser = Path(folder) / "reading.txt"
            no_parser.write_text(VALID.replace("TYPE: gap_multiple_choice", "TYPE: reading_multiple_choice"), encoding="utf-8")
            with pytest.raises(PracticeFileError):
                read_exercise_file(no_parser, VALID_TYPES)

    def test_ficheiros_reais_de_common_adjectives(self):
        """Os ficheiros reais dos adjectivos comuns são lidos como escolha múltipla."""
        for path in REAL_FIXTURES:
            exercise_type, content = read_exercise_file(path, VALID_TYPES)
            assert exercise_type == "gap_multiple_choice"
            assert content["topic"] == "Common adjectives"
            assert content["instructions"] == "Select the word that completes each sentence."
            assert content["example"]["options"] == {"A": "rude", "B": "ugly", "C": "all right"}
            assert content["example"]["answer"] == "B"
            assert [q["answer"] for q in content["questions"]] == ["A", "C", "B", "A", "C"]
            assert all(q["clue"] for q in content["questions"])
            assert len(content["glosses"]) == 11

    def test_ficheiros_reais_de_adverbs_por_ordem_do_livro(self):
        """Os ficheiros reais dos advérbios são lidos e seguem a ordem do livro."""
        for variant, films in (("uk", "films"), ("us", "movies")):
            path = (
                BACKEND_DIR / "api" / "fixtures" / "dashboard" / "practice" / "my_vocabulary"
                / "B1" / variant / "unit_1" / "adverbs_01.txt"
            )
            exercise_type, content = read_exercise_file(path, VALID_TYPES)
            assert exercise_type == "word_insertion"
            assert content["example"]["answer"] == "They hardly ever see their grandchildren now that they live in Australia."
            assert [q["word"] for q in content["questions"]] == ["particularly", "absolutely", "usually", "pretty", "really"]
            assert content["questions"][0]["answer"] == f"I particularly enjoy watching old Hollywood {films}."
            assert [len(q["accepted"]) for q in content["questions"]] == [1, 0, 1, 0, 2]
            assert all(q["clue"] for q in content["questions"])

        expected = {
            "uk": ["hardly ever", "usually", "fairly", "absolutely", "rarely", "really", "pretty"],
            "us": ["hardly ever", "usually", "fairly", "absolutely", "rarely", "really", "pretty"],
        }
        for variant, answers in expected.items():
            path = (
                BACKEND_DIR / "api" / "fixtures" / "dashboard" / "practice" / "my_vocabulary"
                / "B1" / variant / "unit_1" / "adverbs_02.txt"
            )
            exercise_type, content = read_exercise_file(path, VALID_TYPES)
            assert exercise_type == "gap_multiple_choice"
            assert content["topic"] == "Adverbs"
            assert content["example"]["options"][content["example"]["answer"]] == "especially"
            assert [q["options"][q["answer"]] for q in content["questions"]] == answers
            assert all(q["clue"] for q in content["questions"])
            assert len(content["glosses"]) == 10

    def test_ficheiros_reais_da_caixa_de_adjectivos(self):
        """Os ficheiros reais da caixa de adjectivos são lidos como caixa de palavras."""
        for path in REAL_WORD_BOX_FIXTURES:
            exercise_type, content = read_exercise_file(path, VALID_TYPES)
            assert exercise_type == "gap_word_box"
            assert content["topic"] == "Common adjectives"
            assert content["instructions"] == (
                "Select a gap, then select the **adjective** from the box that completes the sentence. "
                "**Use each adjective once. Two adjectives are not needed.**"
            )
            assert content["example"]["answer"] == "boring"
            # A caixa está por ordem alfabética e tem duas palavras a mais.
            assert content["box"] == sorted(content["box"])
            used = {q["answer"] for q in content["questions"]} | {content["example"]["answer"]}
            assert set(content["box"]) - used == {"serious", "ugly"}
            assert [q["answer"] for q in content["questions"]] == [
                "delicious", "perfect", "strange", "all right", "awful", "amazing", "rude",
            ]
            assert [entry["speaker"] for entry in content["questions"][3]["dialogue"]] == ["A", "B"]
            assert all(q["clue"] for q in content["questions"])
            assert set(content["glosses"]) == set(content["box"])

    def test_ficheiros_reais_de_question_forms(self):
        """Os ficheiros reais das formas interrogativas são lidos e trazem o conteúdo esperado."""
        for variant, type_phrase in (("uk", "What type of TV programmes"), ("us", "What kind of TV shows")):
            exercise_type, content = read_exercise_file(GRAMMAR_DIR / variant / "unit_1" / "question_forms_01.txt", VALID_TYPES)
            assert exercise_type == "gap_multiple_choice"
            assert content["topic"] == "Question forms"
            assert content["example"]["answer"] == "B"
            assert [q["answer"] for q in content["questions"]] == ["A", "A", "B", "C", "C", "B", "A"]
            assert content["glosses"] is None
            assert all(q["clue"] for q in content["questions"])
            assert _required_feedback_error("grammar", content) is None

            exercise_type, content = read_exercise_file(GRAMMAR_DIR / variant / "unit_1" / "question_forms_02.txt", VALID_TYPES)
            assert exercise_type == "word_order"
            assert content["example"]["answer"] == "Are you Sarah's friend?"
            assert len(content["questions"]) == 7
            assert content["questions"][4]["answer"] == f"{type_phrase} do you watch?"
            assert all(q["clue"] for q in content["questions"])

    def test_ficheiros_reais_do_dialogo_de_present_simple_continuous(self):
        """Os ficheiros reais do diálogo dos tempos presentes são lidos e trazem as falas."""
        answers = ["'s buying", "don't", "send", "write", "post", "don't use", "sends", "are Marco and Jack doing", "'re spending", "doesn't like", "'s"]
        accepted = [["is buying"], ["do not"], [], [], [], ["do not use"], [], [], ["are spending"], ["does not like"], ["is"]]
        instructions = {
            "uk": "Select each gap and type the **present simple** or **present continuous** form of the verb in brackets. "
                  "**Use contractions where possible.**",
            "us": "Select each gap and type the **simple present** or **present continuous** form of the verb in parentheses. "
                  "**Use contractions where possible.**",
        }
        for variant, place in (("uk", "sea"), ("us", "ocean")):
            path = GRAMMAR_DIR / variant / "unit_1" / "present_simple_continuous_02.txt"
            exercise_type, content = read_exercise_file(path, VALID_TYPES)
            assert exercise_type == "gap_verb_form"
            assert content["instructions"] == instructions[variant]
            assert content["example"] == {"verb": "Andrea, do", "answer": "'s Andrea doing"}
            assert [q["answer"] for q in content["questions"]] == answers
            assert [q["accepted"] for q in content["questions"]] == accepted
            assert content["questions"][2]["verb"] == content["questions"][1]["verb"] == "not send"
            assert {line["speaker"] for line in content["lines"]} == {"MEGAN", "NAOMI"}
            assert f"swimming in the {place}." in content["lines"][6]["text"]
            assert all(q["clue"] for q in content["questions"])
            assert _required_feedback_error("grammar", content) is None

    def test_ficheiros_reais_do_email_do_nandeep(self):
        """
        Os ficheiros reais da leitura do email são lidos e trazem o texto de apoio e as partes.
        """
        reading_dir = BACKEND_DIR / "api" / "fixtures" / "dashboard" / "practice" / "my_reading" / "B1"
        for variant, holiday, evening in (("uk", "holiday", "In the evening,"), ("us", "vacation", "In the evenings,")):
            exercise_type, content = read_exercise_file(reading_dir / variant / "unit_1" / "reading_01.txt", VALID_TYPES)
            assert exercise_type == "reading_multiple_choice"
            assert content["source"]["from"] == "Nandeep"
            assert content["source"]["text"].startswith("Hi Hannah,\n\nI hope you're enjoying your stay in Boston.")
            assert f"India on {holiday}." in content["source"]["text"]
            assert evening in content["source"]["text"]
            assert content["source"]["text"].endswith("See you soon.\n\nNandeep")
            assert [q["part"] for q in content["questions"]] == [0, 1, 1, 1, 1, 1, 1]
            assert [q["answer"] for q in content["questions"]] == ["C", "B", "A", "B", "B", "A", "B"]
            assert all(q["options"] == {"A": "True", "B": "False"} for q in content["questions"][1:])
            assert content["questions"][6]["stem"] == f"Nandeep isn't enjoying his {holiday}."
            assert all(q["clue"] for q in content["questions"])
            assert _required_feedback_error("reading", content) is None

    def test_ficheiros_reais_do_writing_working_abroad(self):
        """Os ficheiros reais da escrita guiada são lidos e trazem a tarefa e os tópicos."""
        writing_dir = BACKEND_DIR / "api" / "fixtures" / "dashboard" / "practice" / "my_writing" / "B1"
        variants = {
            "uk": ("Tony", "Berlin", "colleagues", "advantages and disadvantages",
                   ["family and friends", "possible problems with the new language and culture",
                    "the stories in the article", "your own experience."]),
            "us": ("Juan", "São Paulo", "coworkers", "good and bad parts",
                   ["family and friends", "some problems with the new language and culture",
                    "the stories on the website", "your own experience."]),
        }
        for variant, (person, city, colleagues, task_words, notes) in variants.items():
            exercise_type, content = read_exercise_file(writing_dir / variant / "unit_1" / "writing_01.txt", VALID_TYPES)
            assert exercise_type == "guided_writing"
            source = content["source"]
            assert source["type"] == "article" and source["title"] == "Working abroad: is it for you?"
            sections = source["sections"]
            assert [section["heading"] for section in sections] == [
                None, "Emma, 27, Mexico City", f"Vanessa, 25, {city}", f"{person}, 24, Paris", None,
            ]
            assert sections[0]["text"].startswith("Are you looking for a new challenge at work?")
            assert sections[-1]["text"].endswith("Why don't you see what opportunities are outside your country?")
            assert all("**" not in section["text"] and "\n" not in section["text"] for section in sections)
            assert f"friends and {colleagues} in many countries" in sections[3]["text"]
            assert content["task"] == f"Write a **paragraph** about the {task_words} of living and working abroad. Think about:"
            assert content["notes"] == notes
            assert _required_feedback_error("writing", content) is None

    def test_ficheiros_reais_de_greeting_people_ending_conversations(self):
        """Os ficheiros reais do speaking são lidos e trazem o conteúdo esperado."""
        speaking_dir = BACKEND_DIR / "api" / "fixtures" / "dashboard" / "practice" / "my_speaking" / "B1"
        answers = {
            # O diálogo não repete nenhum par pergunta/resposta do Progress Check.
            "uk": (["What a", "to see you", "too", "these days", "far from", "how", "this is", "news", "meet"],
                   ["news", "must", "surprise", "hello", "time", "meet", "up", "again", "last"], "PRIYA"),
            "us": (["What a", "to see you", "too", "these days", "far from", "how", "this is", "news", "meet"],
                   ["news", "need", "surprise", "hello", "time", "meet", "call", "again", "last"], "PRIYA"),
        }
        for variant, (dialogue_answers, box_answers, third_speaker) in answers.items():
            unit_dir = speaking_dir / variant / "unit_1"
            exercise_type, content = read_exercise_file(unit_dir / "greeting_people_ending_conversations_01.txt", VALID_TYPES)
            assert exercise_type == "dialogue_multiple_choice"
            assert content["example"]["options"][content["example"]["answer"]] == "Long"
            assert [q["options"][q["answer"]] for q in content["questions"]] == dialogue_answers
            assert [line["speaker"] for line in content["lines"]][-1] == third_speaker
            assert all(q["clue"] for q in content["questions"])
            assert _required_feedback_error("speaking", content) is None

            exercise_type, content = read_exercise_file(unit_dir / "greeting_people_ending_conversations_02.txt", VALID_TYPES)
            assert exercise_type == "gap_word_box"
            assert content["example"]["answer"] == "nice"
            assert [q["answer"] for q in content["questions"]] == box_answers
            assert content["glosses"] is None
            assert all(q["clue"] for q in content["questions"])
            assert _required_feedback_error("speaking", content) is None

    def test_ficheiros_reais_de_present_simple_continuous(self):
        """Os ficheiros reais dos tempos presentes são lidos e trazem as formas verbais."""
        expected = {
            "uk": ("Present simple and present continuous", ["B", "C", "B", "C", "A", "B", "C", "B"]),
            "us": ("Simple present and present continuous", ["B", "C", "A", "C", "A", "B", "C", "B"]),
        }
        forms = ["loves", "go", "'m reading", "wants", "are you waiting", "visit", "'s studying", "'re playing"]
        for variant, (topic, letters) in expected.items():
            path = GRAMMAR_DIR / variant / "unit_1" / "present_simple_continuous_01.txt"
            exercise_type, content = read_exercise_file(path, VALID_TYPES)
            assert exercise_type == "gap_multiple_choice"
            assert content["topic"] == topic
            assert content["instructions"] == "Select the verb form that completes each sentence."
            items = [content["example"], *content["questions"]]
            assert [item["answer"] for item in items] == letters
            assert [item["options"][item["answer"]] for item in items] == forms
            assert content["glosses"] is None
            assert all(q["clue"] for q in content["questions"])
            assert _required_feedback_error("grammar", content) is None


class ParseGapVerbFormTests:
    """A forma do verbo: texto, verbos entre parênteses, respostas e alternativas."""
    def test_le_texto_verbos_respostas_alternativas_e_pistas(self):
        """O texto, os verbos, as respostas, as alternativas e as pistas saem no conteúdo."""
        content = _parse_gap_verb_form(VALID_VERB_FORM)
        assert content["topic"] == "Present simple and present continuous"
        assert content["verb"] is None
        assert content["lines"][0] == {"speaker": "MEGAN", "text": "What [[0]] (Andrea, do) in that shop?", "conversation": 0}
        assert {line["conversation"] for line in content["lines"]} == {0}
        assert [line["speaker"] for line in content["lines"]] == ["MEGAN", "NAOMI", "MEGAN"]
        assert content["example"] == {"verb": "Andrea, do", "answer": "'s Andrea doing"}
        assert content["questions"][0] == {
            "number": 1, "verb": "buy", "answer": "'s buying", "accepted": ["is buying"],
            "clue": "The question asks about an action in progress now.",
        }

    def test_verbo_partido_em_duas_lacunas_fica_nas_duas(self):
        """Um verbo partido por duas lacunas fica nas duas perguntas."""
        content = _parse_gap_verb_form(VALID_VERB_FORM)
        assert [q["verb"] for q in content["questions"][1:]] == ["not send", "not send"]
        assert [q["accepted"] for q in content["questions"][1:]] == [["do not"], []]

    def test_texto_sem_falantes_e_sem_exemplo(self):
        """Um texto sem falantes e sem exemplo é lido na mesma."""
        text = VALID_VERB_FORM.replace("MEGAN: What [[0]] (Andrea, do) in that shop?\n", "").replace(
            "NAOMI: She", "She").replace("MEGAN: Really? I", "Really? I").replace("0='s Andrea doing | ", "")
        content = _parse_gap_verb_form(text)
        assert content["example"] is None
        assert [line["speaker"] for line in content["lines"]] == [None, None]
        assert [q["number"] for q in content["questions"]] == [1, 2, 3]

    def test_normaliza_respostas_escritas(self):
        """As respostas escritas são normalizadas antes da comparação."""
        assert _normalize_typed_answer("  Don\u2019t   use ") == "don't use"

    def test_recusa_cada_desvio_ao_formato(self):
        """
        O leitor recusa textos em falta ou fora do sítio, falantes misturados com texto ou em
        minúsculas, lacunas mal escritas, fora de ordem, repetidas, a mais ou a menos, verbos vazios
        ou partidos sem verbo na segunda lacuna, perguntas com texto ou sem pista, pistas repetidas,
        respostas em falta ou de lacunas que não existem, respostas com parênteses, e alternativas
        para o exemplo, para perguntas que não existem, iguais à resposta, repetidas ou fora do sítio.
        """
        broken = {
            "sem TEXT": VALID_VERB_FORM.replace("TEXT:\n", ""),
            "TEXT depois de QUESTIONS": VALID_VERB_FORM.replace("TEXT:\n", "").replace("QUESTIONS:\n", "QUESTIONS:\nTEXT:\n"),
            "mistura falantes e texto": VALID_VERB_FORM.replace("NAOMI: She", "She"),
            "falante em minúsculas": VALID_VERB_FORM.replace("NAOMI: She", "Naomi: She"),
            "lacuna mal escrita": VALID_VERB_FORM.replace("She [[1]] (buy)", "She [[1] (buy)"),
            "verbo partido sem verbo na segunda": VALID_VERB_FORM.replace("[[3]] (not send)", "[[3]]"),
            "verbo vazio": VALID_VERB_FORM.replace("(buy)", "()"),
            "lacunas fora de ordem": VALID_VERB_FORM.replace("I [[2]] usually [[3]]", "I [[3]] usually [[2]]"),
            "lacuna repetida": VALID_VERB_FORM.replace("She [[1]] (buy)", "She [[2]] (buy)"),
            "lacuna a mais": VALID_VERB_FORM.replace("some postcards.", "some postcards [[4]] (send)."),
            "pergunta a menos": VALID_VERB_FORM.replace("3:\nCLUE: After the negative auxiliary, the main verb goes in its base form.\n\n", ""),
            "pergunta com texto": VALID_VERB_FORM.replace("1:\nCLUE", "1: She buys\nCLUE"),
            "pergunta sem CLUE": VALID_VERB_FORM.replace("CLUE: \"usually\" shows a habit.\n", ""),
            "CLUE repetida": VALID_VERB_FORM.replace("CLUE: \"usually\" shows a habit.\n", "CLUE: \"usually\" shows a habit.\nCLUE: again\n"),
            "falta resposta": VALID_VERB_FORM.replace(" | 3=send", ""),
            "falta a resposta do exemplo": VALID_VERB_FORM.replace("0='s Andrea doing | ", ""),
            "resposta de lacuna inexistente": VALID_VERB_FORM.replace("3=send", "3=send | 4=post"),
            "resposta com parênteses": VALID_VERB_FORM.replace("3=send", "3=send (not)"),
            "ACCEPTED do exemplo": VALID_VERB_FORM.replace("ACCEPTED: 1=is buying", "ACCEPTED: 0=is Andrea doing | 1=is buying"),
            "ACCEPTED de pergunta inexistente": VALID_VERB_FORM.replace("2=do not", "2=do not | 7=do not"),
            "ACCEPTED igual à resposta": VALID_VERB_FORM.replace("1=is buying", "1='S  buying"),
            "ACCEPTED repetido": VALID_VERB_FORM.replace("2=do not", "2=do not | 2=Do not"),
            "ACCEPTED antes de ANSWERS": VALID_VERB_FORM.replace(
                "ANSWERS: 0='s Andrea doing | 1='s buying | 2=don't | 3=send\nACCEPTED: 1=is buying | 2=do not",
                "ACCEPTED: 1=is buying | 2=do not\nANSWERS: 0='s Andrea doing | 1='s buying | 2=don't | 3=send",
            ),
        }
        for label, text in broken.items():
            with pytest.raises(PracticeFileError):
                _parse_gap_verb_form(text)
                raise AssertionError(f"não recusou: {label}")


class ParseDialogueMultipleChoiceTests:
    """A escolha múltipla em diálogo: texto, exemplo, opções, pistas e explicações."""
    def test_le_texto_exemplo_opcoes_pistas_e_explicacoes(self):
        """As falas, o exemplo, as opções, as pistas e as explicações saem no conteúdo."""
        content = _parse_dialogue_multiple_choice(VALID_DIALOGUE_MC)
        assert [line["speaker"] for line in content["lines"]] == ["SAM", "JAMES"]
        assert content["lines"][1]["text"] == "Hi, Sam. [[1]] lovely surprise! Nice to [[2]] you."
        assert content["example"] == {"options": {"A": "Much", "B": "Long", "C": "Very"}, "answer": "B"}
        assert content["questions"][0] == {
            "number": 1, "options": {"A": "What a", "B": "How"}, "answer": "A",
            "clue": '"lovely surprise" is an adjective and a singular noun.',
        }

    def test_sem_exemplo_o_campo_do_exemplo_fica_nulo(self):
        """Sem exemplo, o campo do exemplo fica nulo."""
        text = (
            VALID_DIALOGUE_MC.replace("Hi, James! [[0]] time", "Hi, James! Long time")
            .replace("EXAMPLE: A=Much | B=Long | C=Very\n\n", "")
            .replace("ANSWERS: 0=B | ", "ANSWERS: ")
        )
        content = _parse_dialogue_multiple_choice(text)
        assert content["example"] is None

    def test_recusa_cada_desvio_ao_formato(self):
        """
        O leitor recusa textos em falta, falantes misturados com texto, lacunas mal escritas, fora de
        ordem ou a mais, exemplos sem a sua lacuna ou com uma opção só, lacunas de exemplo sem
        exemplo, exemplos fora do sítio, perguntas sem opções, com opções repetidas, fora de
        sequência ou sem pista, explicações fora do sítio, a explicar a certa ou incompletas, e
        respostas em falta, que não são opção ou de lacunas que não existem.
        """
        broken = {
            "sem TEXT": VALID_DIALOGUE_MC.replace("TEXT:\n", ""),
            "mistura falantes e texto": VALID_DIALOGUE_MC.replace("JAMES: Hi, Sam.", "Hi, Sam."),
            "lacuna mal escrita": VALID_DIALOGUE_MC.replace("[[1]] lovely", "[[1] lovely"),
            "lacunas fora de ordem": VALID_DIALOGUE_MC.replace("[[1]] lovely surprise! Nice to [[2]]", "[[2]] lovely surprise! Nice to [[1]]"),
            "lacuna a mais": VALID_DIALOGUE_MC.replace("How are you?", "How are you [[3]]?"),
            "exemplo sem [[0]]": VALID_DIALOGUE_MC.replace("Hi, James! [[0]] time", "Hi, James! Long time"),
            "[[0]] sem exemplo": VALID_DIALOGUE_MC.replace("EXAMPLE: A=Much | B=Long | C=Very\n\n", ""),
            "exemplo com uma opção": VALID_DIALOGUE_MC.replace("EXAMPLE: A=Much | B=Long | C=Very", "EXAMPLE: A=Long"),
            "exemplo depois de QUESTIONS": VALID_DIALOGUE_MC.replace("EXAMPLE: A=Much | B=Long | C=Very\n\nQUESTIONS:\n", "QUESTIONS:\nEXAMPLE: A=Much | B=Long | C=Very\n"),
            "pergunta sem opções": VALID_DIALOGUE_MC.replace("1: A=What a | B=How", "1:"),
            "opções repetidas": VALID_DIALOGUE_MC.replace("1: A=What a | B=How", "1: A=How | B=How"),
            "pergunta fora de sequência": VALID_DIALOGUE_MC.replace("2: A=meet", "3: A=meet"),
            "pergunta sem CLUE": VALID_DIALOGUE_MC.replace('CLUE: "Nice to" is followed by the base form.\n', ""),
            "resposta que não é opção": VALID_DIALOGUE_MC.replace("1=A | 2=A", "1=C | 2=A"),
            "falta resposta": VALID_DIALOGUE_MC.replace(" | 2=A", ""),
            "falta a resposta do exemplo": VALID_DIALOGUE_MC.replace("0=B | ", ""),
            "resposta de lacuna inexistente": VALID_DIALOGUE_MC.replace("2=A", "2=A | 3=A"),
            "linha estranha": VALID_DIALOGUE_MC.replace("ANSWERS:", "SOURCE: book\nANSWERS:"),
        }
        for label, text in broken.items():
            with pytest.raises(PracticeFileError):
                _parse_dialogue_multiple_choice(text)
                raise AssertionError(f"não recusou: {label}")


class ParseStatementChoiceTests:
    """A escolha entre duas afirmações: cabeçalho, opções, exemplo e frases."""
    def test_le_titulo_opcoes_exemplo_e_frases(self):
        """O cabeçalho, as opções, o exemplo e as frases saem no conteúdo."""
        content = _parse_statement_choice(VALID_STATEMENT_CHOICE)
        assert content["heading"] == "When you're writing an article …"
        assert content["options"] == {"A": "Good", "B": "Bad"}
        assert content["example"] == {"stem": "plan the structure of your article before you start writing it.", "answer": "A"}
        assert content["questions"][0] == {
            "number": 1, "stem": "write the article in your own language first, then translate it.",
            "options": {"A": "Good", "B": "Bad"}, "answer": "B",
            "clue": "A translated article rarely sounds natural in English.",
        }
        assert content["questions"][1]["answer"] == "A"

    def test_as_opcoes_de_cada_frase_sao_copias(self):
        """Cada frase recebe a sua cópia das opções comuns."""
        content = _parse_statement_choice(VALID_STATEMENT_CHOICE)
        content["questions"][0]["options"]["C"] = "x"
        assert "C" not in content["questions"][1]["options"]
        assert "C" not in content["options"]

    def test_sem_exemplo(self):
        """Sem exemplo, o campo do exemplo fica nulo."""
        text = VALID_STATEMENT_CHOICE.replace(
            "EXAMPLE: plan the structure of your article before you start writing it.\nEXAMPLE_ANSWER: A\n", "")
        assert _parse_statement_choice(text)["example"] is None

    def test_recusa_ficheiros_mal_formados(self):
        """
        O leitor recusa cabeçalhos em falta ou vazios, opções em falta ou com uma só, exemplos sem
        resposta ou com resposta fora das opções, frases sem pista, vazias ou fora de sequência,
        explicações da opção certa, e respostas fora das opções, em falta ou de frases que não
        existem.
        """
        broken = {
            "sem HEADING": VALID_STATEMENT_CHOICE.replace("HEADING: When you're writing an article …\n", ""),
            "HEADING vazio": VALID_STATEMENT_CHOICE.replace("HEADING: When you're writing an article …", "HEADING:"),
            "sem OPTIONS": VALID_STATEMENT_CHOICE.replace("OPTIONS: A=Good | B=Bad\n", ""),
            "uma só opção": VALID_STATEMENT_CHOICE.replace("OPTIONS: A=Good | B=Bad", "OPTIONS: A=Good"),
            "exemplo sem resposta": VALID_STATEMENT_CHOICE.replace("EXAMPLE_ANSWER: A\n", ""),
            "resposta do exemplo fora das opções": VALID_STATEMENT_CHOICE.replace("EXAMPLE_ANSWER: A", "EXAMPLE_ANSWER: C"),
            "frase sem CLUE": VALID_STATEMENT_CHOICE.replace("CLUE: A question makes the reader think about the topic.\n", ""),
            "frase vazia": VALID_STATEMENT_CHOICE.replace("2: include questions to engage the reader.", "2:"),
            "frase fora de sequência": VALID_STATEMENT_CHOICE.replace("2: include", "3: include"),
            "resposta fora das opções": VALID_STATEMENT_CHOICE.replace("1=B | 2=A", "1=C | 2=A"),
            "resposta em falta": VALID_STATEMENT_CHOICE.replace("1=B | 2=A", "1=B"),
            "resposta de frase inexistente": VALID_STATEMENT_CHOICE.replace("1=B | 2=A", "1=B | 2=A | 3=A"),
            "sem ANSWERS": VALID_STATEMENT_CHOICE.replace("ANSWERS: 1=B | 2=A\n", ""),
            "sem frases": VALID_STATEMENT_CHOICE.split("1: write")[0] + "ANSWERS: 1=A\n",
        }
        for label, text in broken.items():
            with pytest.raises(PracticeFileError):
                _parse_statement_choice(text)
                raise AssertionError(f"não recusou: {label}")


class ParseReadingMultipleChoiceTests:
    """A leitura com escolha múltipla: o artigo, o email, as partes e as perguntas."""
    def test_le_artigo_com_titulo_e_exemplo_resolvido_numa_parte(self):
        """Um artigo sai com o título e as secções, e o exemplo resolvido fica na sua parte."""
        content = _parse_reading_multiple_choice(VALID_READING_ARTICLE)
        assert content["source"] == {
            "type": "article", "title": "Face-to-face texting",
            "text": "A lot of people think that technology brings people closer together.\n\nOne day my husband and I decided not to speak.",
        }
        assert content["parts"][0] == {"instructions": "Select True or False for each sentence.", "example": None}
        assert content["parts"][1] == {
            "instructions": "Select the best ending for each sentence.",
            "example": {
                "stem": "The purpose of the first paragraph is …",
                "options": {"A": "to explain the writer's motivation", "B": "to compare types of communication"},
                "answer": "A",
            },
        }
        # O exemplo não conta como pergunta: a numeração continua a partir de 1.
        assert [q["number"] for q in content["questions"]] == [1, 2]
        assert [q["part"] for q in content["questions"]] == [0, 1]

    def test_recusa_artigos_e_exemplos_mal_formados(self):
        """
        O leitor recusa artigos sem título ou com título vazio, artigos com remetente, exemplos fora
        do início da parte ou sem resposta, respostas de exemplo fora das opções, e partes só com
        exemplo.
        """
        broken = {
            "artigo sem título": VALID_READING_ARTICLE.replace("SOURCE_TITLE: Face-to-face texting\n", ""),
            "título vazio": VALID_READING_ARTICLE.replace("SOURCE_TITLE: Face-to-face texting", "SOURCE_TITLE:"),
            "artigo com remetente": VALID_READING_ARTICLE.replace("SOURCE_TITLE: Face-to-face texting", "SOURCE_FROM: Anna"),
            "exemplo fora do início da parte": VALID_READING_ARTICLE.replace(
                "EXAMPLE: The purpose of the first paragraph is …\nA=to explain the writer's motivation | B=to compare types of communication\nEXAMPLE_ANSWER: A\n",
                "",
            ).replace("CLUE: \"not to speak\"", "CLUE: \"not to speak\"\nEXAMPLE: Too late …"),
            "exemplo sem resposta": VALID_READING_ARTICLE.replace("EXAMPLE_ANSWER: A\n", ""),
            "resposta do exemplo fora das opções": VALID_READING_ARTICLE.replace("EXAMPLE_ANSWER: A", "EXAMPLE_ANSWER: C"),
            "parte só com exemplo": VALID_READING_ARTICLE.split("2: The main rule")[0].rstrip() + "\n\nANSWERS: 1=B\n",
        }
        for label, text in broken.items():
            with pytest.raises(PracticeFileError):
                _parse_reading_multiple_choice(text)
                raise AssertionError(f"não recusou: {label}")

    def test_le_email_partes_perguntas_e_respostas(self):
        """
        Um email sai com o remetente e o destinatário, e as partes, perguntas e respostas saem no
        conteúdo.
        """
        content = _parse_reading_multiple_choice(VALID_READING)
        assert content["source"] == {
            "type": "email", "from": "Nandeep", "to": "Hannah",
            "text": "Hi Hannah,\n\nI'm staying with my aunt and uncle in Delhi.\nIt's really hot here.\n\nNandeep",
        }
        assert content["parts"] == [
            {"instructions": "Select the correct answer.", "example": None},
            {"instructions": "Select True or False for each sentence.", "example": None},
        ]
        assert content["questions"][0] == {
            "number": 1, "part": 0, "stem": None,
            "options": {"A": "Nandeep is in a hotel.", "B": "Nandeep is at his aunt and uncle's house."},
            "answer": "B", "clue": '"I\'m staying with my aunt and uncle in Delhi."',
        }
        assert content["questions"][1]["part"] == 1
        assert content["questions"][1]["stem"] == "It's cold in Delhi."

    def test_source_to_e_opcional(self):
        """Sem destinatário no email, o campo fica vazio."""
        content = _parse_reading_multiple_choice(VALID_READING.replace("SOURCE_TO: Hannah\n", ""))
        assert content["source"]["to"] == ""

    def test_recusa_cada_desvio_ao_formato(self):
        """
        O leitor recusa textos de apoio sem tipo ou de tipo desconhecido, cartas e artigos com
        remetente, emails sem remetente ou com campos vazios ou fora de ordem, textos vazios, com
        lacunas ou escritos na linha do campo, partes em falta ou vazias, partes sem perguntas, e
        perguntas sem opções, sem pista, fora de sequência, com opções repetidas, com explicação da
        certa, ou com resposta em falta, que não é opção ou de perguntas que não existem.
        """
        broken = {
            "sem SOURCE_TYPE": VALID_READING.replace("SOURCE_TYPE: email\n", ""),
            "tipo de texto desconhecido": VALID_READING.replace("SOURCE_TYPE: email", "SOURCE_TYPE: memo"),
            "carta com remetente": VALID_READING.replace("SOURCE_TYPE: email", "SOURCE_TYPE: letter"),
            "artigo com remetente": VALID_READING.replace("SOURCE_TYPE: email", "SOURCE_TYPE: article"),
            "sem SOURCE_FROM": VALID_READING.replace("SOURCE_FROM: Nandeep\n", ""),
            "SOURCE_FROM vazio": VALID_READING.replace("SOURCE_FROM: Nandeep", "SOURCE_FROM:"),
            "SOURCE_TO antes de SOURCE_FROM": VALID_READING.replace("SOURCE_FROM: Nandeep\nSOURCE_TO: Hannah", "SOURCE_TO: Hannah\nSOURCE_FROM: Nandeep"),
            "SOURCE_TO vazio": VALID_READING.replace("SOURCE_TO: Hannah", "SOURCE_TO:"),
            "texto na linha de SOURCE_TEXT": VALID_READING.replace("SOURCE_TEXT:\n", "SOURCE_TEXT: Hi\n"),
            "texto vazio": VALID_READING.split("SOURCE_TEXT:")[0] + "SOURCE_TEXT:\n\n" + "PART:" + VALID_READING.split("PART:", 1)[1],
            "texto com lacuna": VALID_READING.replace("It's really hot here.", "It's really [[1]] here."),
            "sem PART": VALID_READING.replace("PART: Select the correct answer.\n", ""),
            "PART vazia": VALID_READING.replace("PART: Select the correct answer.", "PART:"),
            "parte sem perguntas": VALID_READING.replace("PART: Select True or False for each sentence.\n", "PART: Select True or False for each sentence.\nPART: Another part.\n"),
            "pergunta sem opções": VALID_READING.replace("A=True | B=False\n", ""),
            "pergunta sem CLUE": VALID_READING.replace('CLUE: "It\'s really hot here."\n', ""),
            "pergunta fora de sequência": VALID_READING.replace("2: It's cold", "3: It's cold"),
            "opções repetidas": VALID_READING.replace("A=True | B=False", "A=True | B=True"),
            "resposta que não é opção": VALID_READING.replace("2=B", "2=C"),
            "falta resposta": VALID_READING.replace(" | 2=B", ""),
            "resposta de pergunta inexistente": VALID_READING.replace("2=B", "2=B | 3=A"),
            "linha estranha": VALID_READING.replace("ANSWERS:", "SOURCE: book\nANSWERS:"),
        }
        for label, text in broken.items():
            with pytest.raises(PracticeFileError):
                _parse_reading_multiple_choice(text)
                raise AssertionError(f"não recusou: {label}")


class ParseGuidedWritingTests:
    """A escrita guiada: texto de apoio, tarefa, tópicos e número de palavras."""
    def test_word_count_e_possible_answer_sao_opcionais(self):
        """O número de palavras e a resposta modelo são opcionais."""
        content = _parse_guided_writing(VALID_WRITING)
        assert content["word_count"] == "" and content["possible_answer"] is None

        with_extras = _parse_guided_writing(
            VALID_WRITING + "WORD_COUNT: About 100 words\nPOSSIBLE_ANSWER:\nHi Paul,\n\nI had a great time.\n"
        )
        assert with_extras["word_count"] == "About 100 words"
        assert with_extras["possible_answer"] == "Hi Paul,\n\nI had a great time."

    def test_le_texto_de_apoio_tarefa_e_topicos(self):
        """O texto de apoio, a tarefa e os tópicos saem no conteúdo."""
        content = _parse_guided_writing(VALID_WRITING)
        assert content == {
            "topic": "Working abroad",
            "instructions": "Read the article, then write your paragraph.",
            "source": {
                "type": "article", "title": "Working abroad: is it for you?",
                "sections": [
                    {"heading": None, "text": "Lots of people work abroad."},
                    {"heading": "Emma, 27, Mexico City", "text": "It's an amazing city!"},
                ],
            },
            "task": "Write a paragraph about living abroad. Think about:",
            "task_text": None,
            "notes": ["family and friends", "your own experience."],
            "fact_file": None,
            "word_count": "",
            "possible_answer": None,
            "forum_post": None,
        }

    def test_texto_de_apoio_e_topicos_sao_opcionais(self):
        """O texto de apoio e os tópicos são opcionais."""
        header, task = VALID_WRITING.split("SOURCE_TYPE:")[0], "TASK: Write a paragraph about your family.\n"
        content = _parse_guided_writing(header + task)
        assert content["source"] is None
        assert content["task"] == "Write a paragraph about your family."
        assert content["notes"] is None

    def test_recusa_cada_desvio_ao_formato(self):
        """
        O leitor recusa textos de apoio de tipo desconhecido, sem título ou com título vazio ou fora
        da primeira linha, sem texto, com texto vazio, com lacunas ou escrito na linha do campo,
        textos de apoio sem tarefa ou escritos depois dela, tarefas em falta, vazias ou repetidas,
        linhas estranhas antes ou depois da tarefa, número de palavras repetido ou vazio, resposta
        modelo na mesma linha ou vazia, e tópicos vazios ou repetidos.
        """
        broken = {
            "tipo de texto desconhecido": VALID_WRITING.replace("SOURCE_TYPE: article", "SOURCE_TYPE: email"),
            "sem SOURCE_TITLE": VALID_WRITING.replace("SOURCE_TITLE: Working abroad: is it for you?\n", ""),
            "SOURCE_TITLE vazio": VALID_WRITING.replace("SOURCE_TITLE: Working abroad: is it for you?", "SOURCE_TITLE:"),
            "sem SOURCE_TEXT": VALID_WRITING.replace("SOURCE_TEXT:\n", ""),
            "texto na linha de SOURCE_TEXT": VALID_WRITING.replace("SOURCE_TEXT:\n", "SOURCE_TEXT: Hi\n"),
            "texto vazio": VALID_WRITING.split("SOURCE_TEXT:")[0] + "SOURCE_TEXT:\n\nTASK:" + VALID_WRITING.split("TASK:")[1],
            "texto com lacuna": VALID_WRITING.replace("It's an amazing city!", "It's an [[1]] city!"),
            "texto de apoio sem TASK": VALID_WRITING.split("TASK:")[0],
            "sem TASK": VALID_WRITING.split("SOURCE_TYPE:")[0],
            "TASK vazio": VALID_WRITING.replace("TASK: Write a paragraph about living abroad. Think about:", "TASK:"),
            "TASK repetido": VALID_WRITING + "TASK: Write another paragraph.\n",
            "linha estranha antes de TASK": VALID_WRITING.split("SOURCE_TYPE:")[0] + "WORD_COUNT: 50\nTASK: Write.\n",
            "linha estranha depois de TASK": VALID_WRITING + "SOURCE: book\n",
            "WORD_COUNT repetido": VALID_WRITING + "WORD_COUNT: 50\nWORD_COUNT: 60\n",
            "WORD_COUNT vazio": VALID_WRITING + "WORD_COUNT:\n",
            "POSSIBLE_ANSWER na mesma linha": VALID_WRITING + "POSSIBLE_ANSWER: Hi Paul\n",
            "POSSIBLE_ANSWER vazio": VALID_WRITING + "POSSIBLE_ANSWER:\n",
            "tópico vazio": VALID_WRITING.replace("- family and friends", "-"),
            "tópico repetido": VALID_WRITING.replace("- your own experience.", "- family and friends"),
            "título sem texto": VALID_WRITING.replace("**Emma, 27, Mexico City**\nIt's an amazing city!", "**Emma, 27, Mexico City**"),
            "título fora da primeira linha": VALID_WRITING.replace("It's an amazing city!", "It's an amazing city!\n**Vanessa, 25, Berlin**"),
            "título vazio": VALID_WRITING.replace("**Emma, 27, Mexico City**", "** **"),
            "texto de apoio depois de TASK": VALID_WRITING.split("SOURCE_TYPE:")[0] + "TASK: Write.\nSOURCE_TYPE: article\n",
        }
        for label, text in broken.items():
            with pytest.raises(PracticeFileError):
                _parse_guided_writing(text)
                raise AssertionError(f"não recusou: {label}")


class CardFoldersTests:
    """As pastas de cartão, os skills do modelo e os campos de feedback obrigatórios."""
    def test_cada_skill_do_modelo_tem_uma_pasta_de_cartao_my_skill(self):
        """Cada skill do modelo tem uma pasta de cartão com o nome do skill prefixado."""
        assert set(CARD_SKILLS.values()) == _model_skills()
        assert all(card == f"my_{skill}" for card, skill in CARD_SKILLS.items())

    def test_glosses_obrigatorio_so_em_vocabulary(self):
        """As definições só são obrigatórias no vocabulário."""
        assert GLOSSES_REQUIRED_SKILLS == {"vocabulary"}

    def test_campos_de_feedback_obrigatorios_por_skill(self):
        """O erro dos campos de feedback em falta é levantado apenas nos skills que os exigem."""
        with_glosses = _parse_gap_multiple_choice(VALID)
        without_glosses = _parse_gap_multiple_choice(VALID.split("GLOSSES:")[0])
        assert _required_feedback_error("vocabulary", without_glosses) == "falta GLOSSES:"
        assert _required_feedback_error("vocabulary", with_glosses) is None
        # Nos outros skills as definições não são exigidas, e não há mais campo
        # de feedback obrigatório nenhum.
        assert _required_feedback_error("grammar", without_glosses) is None
        assert _required_feedback_error("grammar", _parse_word_order(VALID_WORD_ORDER)) is None

    def test_pastas_das_fixtures_sao_todas_cartoes_conhecidos(self):
        """Todas as pastas das fixtures do Practice correspondem a cartões conhecidos."""
        folders = {p.name for p in PRACTICE_DIR.iterdir() if p.is_dir()}
        assert folders <= set(CARD_SKILLS) | NON_EXERCISE_CARDS
        assert "word_of_the_day" in folders


# Compreensão oral com áudio, transcrição e partes com enunciado próprio.
VALID_LISTENING = """TYPE: listening_multiple_choice
TOPIC: Making friends
INSTRUCTIONS: Play the podcast, then answer the questions. You can play it twice.

AUDIO_FILE: listening_01.mp3
PLAYS_ALLOWED: 2
TRANSCRIPT:
PRESENTER: First up is Ollie.

OLLIE: I joined the university walking club. We meet every Sunday.
ETHAN: I'm living in a large student house. Everyone here is friendly.

PART: Select the ending that makes each sentence true. Use each ending once.
EXAMPLE: Sophia …
A=goes to a club every week. | B=is friends with the people he lives with. | C=meets people in a café every week.
EXAMPLE_ANSWER: C

1: Ollie …
A=goes to a club every week. | B=is friends with the people he lives with. | C=meets people in a café every week.
CLUE: "I joined the university walking club. We meet every Sunday."

PART: Play the podcast again, then select the best ending for each sentence.
2: Ethan doesn't …
A=use the Internet to meet people. | B=like the people he lives with.
CLUE: "Everyone here is friendly."

ANSWERS: 1=A | 2=A
"""


class ParseListeningMultipleChoiceTests:
    """A compreensão oral: áudio, transcrição, partes, exemplos e perguntas."""
    def test_le_audio_transcricao_partes_exemplos_e_perguntas(self):
        """O áudio, a transcrição, as partes, os exemplos e as perguntas saem no conteúdo."""
        content = _parse_listening_multiple_choice(VALID_LISTENING)
        assert content["audio"] == {"file": "listening_01.mp3", "plays_allowed": 2}
        assert content["transcript"] == [
            {"speaker": "PRESENTER", "text": "First up is Ollie."},
            {"speaker": "OLLIE", "text": "I joined the university walking club. We meet every Sunday."},
            {"speaker": "ETHAN", "text": "I'm living in a large student house. Everyone here is friendly."},
        ]
        assert content["parts"][0]["instructions"] == "Select the ending that makes each sentence true. Use each ending once."
        assert content["parts"][0]["example"] == {
            "stem": "Sophia …",
            "options": {"A": "goes to a club every week.", "B": "is friends with the people he lives with.",
                        "C": "meets people in a café every week."},
            "answer": "C",
        }
        assert content["parts"][1]["example"] is None
        assert [(q["number"], q["part"], q["answer"]) for q in content["questions"]] == [(1, 0, "A"), (2, 1, "A")]
        assert _required_feedback_error("listening", content) is None

    def test_recusa_cada_desvio_ao_formato(self):
        """
        O leitor recusa ficheiros de áudio em falta, em subpastas ou com extensão não aceite, número
        de audições em falta, zero ou não numérico, transcrições em falta, vazias, escritas na linha
        do campo ou com falas sem nome, partes em falta ou vazias, partes sem perguntas, exemplos
        depois de uma pergunta, sem resposta ou com resposta fora das opções, e perguntas sem
        enunciado, sem opções, sem pista, fora de sequência, com explicação da certa, ou com resposta
        em falta ou que não é opção.
        """
        v = VALID_LISTENING
        broken = {
            "sem AUDIO_FILE": v.replace("AUDIO_FILE: listening_01.mp3\n", ""),
            "AUDIO_FILE com pasta": v.replace("AUDIO_FILE: listening_01.mp3", "AUDIO_FILE: audio/listening_01.mp3"),
            "AUDIO_FILE sem extensão aceite": v.replace("listening_01.mp3", "listening_01.wav"),
            "sem PLAYS_ALLOWED": v.replace("PLAYS_ALLOWED: 2\n", ""),
            "PLAYS_ALLOWED zero": v.replace("PLAYS_ALLOWED: 2", "PLAYS_ALLOWED: 0"),
            "PLAYS_ALLOWED não numérico": v.replace("PLAYS_ALLOWED: 2", "PLAYS_ALLOWED: two"),
            "sem TRANSCRIPT": v.replace("TRANSCRIPT:\n", ""),
            "texto na linha de TRANSCRIPT": v.replace("TRANSCRIPT:\n", "TRANSCRIPT: Hello\n"),
            "fala sem nome": v.replace("PRESENTER: First up is Ollie.", "First up is Ollie."),
            "transcrição vazia": v.split("TRANSCRIPT:")[0] + "TRANSCRIPT:\n\nPART:" + v.split("PART:", 1)[1],
            "sem PART": v.replace("PART: Select the ending that makes each sentence true. Use each ending once.\n", ""),
            "PART vazia": v.replace("PART: Play the podcast again, then select the best ending for each sentence.", "PART:"),
            "EXAMPLE depois de uma pergunta": v.replace("EXAMPLE_ANSWER: C\n\n1: Ollie …", "EXAMPLE_ANSWER: C\n\n1: Ollie …\nEXAMPLE: Again"),
            "EXAMPLE sem EXAMPLE_ANSWER": v.replace("EXAMPLE_ANSWER: C\n", ""),
            "EXAMPLE_ANSWER fora das opções": v.replace("EXAMPLE_ANSWER: C", "EXAMPLE_ANSWER: D"),
            "parte sem perguntas": v.replace("PART: Play the podcast again", "PART: Empty part.\nPART: Play the podcast again"),
            "pergunta sem enunciado": v.replace("2: Ethan doesn't …", "2:"),
            "pergunta sem opções": v.replace("A=use the Internet to meet people. | B=like the people he lives with.\n", ""),
            "pergunta sem CLUE": v.replace('CLUE: "Everyone here is friendly."\n', ""),
            "pergunta fora de sequência": v.replace("2: Ethan", "3: Ethan"),
            "resposta que não é opção": v.replace("2=A", "2=C"),
            "falta resposta": v.replace(" | 2=A", ""),
            "sem ANSWERS": v.replace("ANSWERS: 1=A | 2=A\n", ""),
            "linha estranha": v.replace("ANSWERS:", "SOURCE: book\nANSWERS:"),
        }
        for label, text in broken.items():
            with pytest.raises(PracticeFileError):
                _parse_listening_multiple_choice(text)
                raise AssertionError(f"não recusou: {label}")

    def test_ficheiros_reais_do_listening_making_friends(self):
        """Os ficheiros reais da compreensão oral são lidos e trazem o áudio e a transcrição."""
        listening_dir = BACKEND_DIR / "api" / "fixtures" / "dashboard" / "practice" / "my_listening" / "B1"
        variants = {"uk": ("OLLIE", "ETHAN", "goes to a club every week."),
                    "us": ("CARSON", "LUIS", "sees people from a school club every week.")}
        for variant, (first, second, ending_a) in variants.items():
            unit_dir = listening_dir / variant / "unit_1"
            path = unit_dir / "listening_01" / "listening_01.txt"
            exercise_type, content = read_exercise_file(path, VALID_TYPES)
            assert exercise_type == "listening_multiple_choice"
            check_exercise_folder(path, unit_dir, exercise_type, content)
            assert content["audio"] == {"file": "listening_01.mp3", "plays_allowed": 3}
            assert [line["speaker"] for line in content["transcript"]] == [
                "PRESENTER", first, "PRESENTER", "SOPHIA", "PRESENTER", second,
            ]
            assert [part["example"]["answer"] for part in content["parts"]] == ["C", "C"]
            assert content["parts"][0]["example"]["options"]["A"] == ending_a
            # A parte 1 tem quatro opções próprias por pergunta, em vez de uma lista partilhada.
            assert [q["answer"] for q in content["questions"]] == ["B", "D", "A", "B", "C", "A", "B"]
            assert [q["part"] for q in content["questions"]] == [0, 0, 1, 1, 1, 1, 1]
            assert all(q["clue"] for q in content["questions"])


# Compreensão oral com um ficheiro de áudio por parte.
VALID_LISTENING_PER_PART = """TYPE: listening_multiple_choice
TOPIC: Nice to meet you
INSTRUCTIONS: Listen to the parts of the story and answer the questions. You can play each part twice.

PLAYS_ALLOWED: 2

PART: Listen to Part 1, then select the correct answer.
AUDIO_FILE: listening_01_part_1.mp3
TRANSCRIPT:
RECEPTIONIST: Good morning. Electric Blue Technology.
SOPHIA: Hi, my name's Sophia Taylor. It's my first day.

1: Why is Sophia there?
A=It's her first day. | B=She's a student.
CLUE: "It's my first day."

PART: Listen to Part 2, then select the correct answer.
AUDIO_FILE: listening_01_part_2.mp3
TRANSCRIPT:
DAVID: Welcome, Sophia. I'm David.
EXAMPLE: Who says "Welcome"?
A=David | B=Sophia
EXAMPLE_ANSWER: A
2: What's the manager's name?
A=Daniel | B=David
CLUE: "I'm David."

ANSWERS: 1=A | 2=B
"""


class ListeningPerPartTests:
    """A compreensão oral com um ficheiro de áudio e uma transcrição por parte."""
    def test_um_audio_por_parte_com_a_sua_transcricao(self):
        """
        Com áudio por parte, o áudio comum fica nulo e cada parte traz o seu ficheiro e transcrição.
        """
        content = _parse_listening_multiple_choice(VALID_LISTENING_PER_PART)
        assert content["audio"] == {"file": None, "plays_allowed": 2}
        assert [part["audio_file"] for part in content["parts"]] == ["listening_01_part_1.mp3", "listening_01_part_2.mp3"]
        assert content["parts"][1]["example"]["answer"] == "A"
        assert content["transcript"] == [
            {"speaker": "RECEPTIONIST", "text": "Good morning. Electric Blue Technology.", "part": 0},
            {"speaker": "SOPHIA", "text": "Hi, my name's Sophia Taylor. It's my first day.", "part": 0},
            {"speaker": "DAVID", "text": "Welcome, Sophia. I'm David.", "part": 1},
        ]
        assert [question["part"] for question in content["questions"]] == [0, 1]

    def test_um_audio_por_parte_recusa_cada_desvio(self):
        """
        O leitor recusa partes sem áudio, sem transcrição ou sem perguntas, transcrições vazias, com
        falas sem nome ou escritas na linha do campo, o mesmo ficheiro de áudio em duas partes,
        ficheiros em subpastas, a falta de parte depois do número de audições, e uma última parte só
        com áudio.
        """
        text = VALID_LISTENING_PER_PART
        broken = {
            "parte sem AUDIO_FILE": text.replace("AUDIO_FILE: listening_01_part_2.mp3\n", ""),
            "AUDIO_FILE repetido entre partes": text.replace("listening_01_part_2.mp3", "listening_01_part_1.mp3"),
            "parte sem TRANSCRIPT": text.replace("AUDIO_FILE: listening_01_part_1.mp3\nTRANSCRIPT:\n", "AUDIO_FILE: listening_01_part_1.mp3\n"),
            "TRANSCRIPT vazia": text.replace("DAVID: Welcome, Sophia. I'm David.\n", ""),
            "fala sem nome": text.replace("DAVID: Welcome, Sophia. I'm David.", "Welcome, Sophia. I'm David."),
            "texto na linha TRANSCRIPT": text.replace("TRANSCRIPT:\nDAVID", "TRANSCRIPT: DAVID"),
            "parte sem perguntas": text.replace(
                "\n1: Why is Sophia there?\nA=It's her first day. | B=She's a student.\nCLUE: \"It's my first day.\"\n", "\n"
            ).replace("1=A | 2=B", "2=B"),
            "sem PART depois de PLAYS_ALLOWED": text.replace("PLAYS_ALLOWED: 2\n\nPART:", "PLAYS_ALLOWED: 2\nTRANSCRIPT:\nPART:"),
            "AUDIO_FILE com pasta": text.replace("AUDIO_FILE: listening_01_part_1.mp3", "AUDIO_FILE: audio/listening_01_part_1.mp3"),
            "última parte só com áudio": text.split("\nANSWERS:")[0].replace(
                "PART: Listen to Part 2, then select the correct answer.\nAUDIO_FILE: listening_01_part_2.mp3\nTRANSCRIPT:\n"
                "DAVID: Welcome, Sophia. I'm David.\nEXAMPLE: Who says \"Welcome\"?\nA=David | B=Sophia\nEXAMPLE_ANSWER: A\n"
                "2: What's the manager's name?\nA=Daniel | B=David\nCLUE: \"I'm David.\"\n",
                "PART: Listen to Part 2.\nAUDIO_FILE: listening_01_part_2.mp3\n",
            ),
        }
        for label, broken_text in broken.items():
            with pytest.raises(PracticeFileError):
                _parse_listening_multiple_choice(broken_text)
                raise AssertionError(f"não recusou: {label}")

    def test_os_audios_das_partes_tem_de_existir(self):
        """Os ficheiros de áudio declarados nas partes têm de existir na pasta."""
        content = _parse_listening_multiple_choice(VALID_LISTENING_PER_PART)
        with tempfile.TemporaryDirectory() as tmp:
            unit_dir = Path(tmp) / "unit_1"
            folder = unit_dir / "listening_01"
            folder.mkdir(parents=True)
            path = folder / "listening_01.txt"
            (folder / "listening_01_part_1.mp3").write_bytes(b"")
            with pytest.raises(PracticeFileError, match="listening_01_part_2.mp3"):
                check_exercise_folder(path, unit_dir, "listening_multiple_choice", content)
            (folder / "listening_01_part_2.mp3").write_bytes(b"")
            check_exercise_folder(path, unit_dir, "listening_multiple_choice", content)


class ExerciseFolderTests:
    """As pastas de unidade: ficheiros soltos, pastas próprias e o áudio da compreensão oral."""
    def _unit(self, root: Path) -> Path:
        """Cria uma pasta de unidade dentro da raiz dada."""
        unit_dir = root / "unit_1"
        unit_dir.mkdir()
        return unit_dir

    def test_le_ficheiros_soltos_e_pastas_proprias(self):
        """Os exercícios são encontrados tanto soltos na unidade como em pastas próprias."""
        with tempfile.TemporaryDirectory() as tmp:
            unit_dir = self._unit(Path(tmp))
            (unit_dir / "adverbs_01.txt").write_text("x", encoding="utf-8")
            (unit_dir / "listening_01").mkdir()
            (unit_dir / "listening_01" / "listening_01.txt").write_text("x", encoding="utf-8")
            (unit_dir / "listening_01" / "listening_01.mp3").write_bytes(b"")
            files, errors = exercise_files(unit_dir)
            assert [p.relative_to(unit_dir).as_posix() for p in files] == ["adverbs_01.txt", "listening_01/listening_01.txt"]
            assert errors == []

    def test_pasta_sem_o_txt_do_mesmo_nome_ou_com_outros_txt_e_erro(self):
        """
        Uma pasta própria sem o ficheiro de texto com o mesmo nome, ou com outros ficheiros de texto,
        dá erro.
        """
        with tempfile.TemporaryDirectory() as tmp:
            unit_dir = self._unit(Path(tmp))
            (unit_dir / "listening_01").mkdir()
            (unit_dir / "listening_01" / "other.txt").write_text("x", encoding="utf-8")
            (unit_dir / "listening_02").mkdir()
            (unit_dir / "listening_02" / "listening_02.txt").write_text("x", encoding="utf-8")
            (unit_dir / "listening_02" / "notes.txt").write_text("x", encoding="utf-8")
            (unit_dir / "empty").mkdir()
            files, errors = exercise_files(unit_dir)
            assert files == []
            assert len(errors) == 3

    def test_listening_tem_de_estar_numa_pasta_propria_com_o_audio(self):
        """Um exercício de compreensão oral tem de ficar numa pasta própria, com o áudio."""
        content = _parse_listening_multiple_choice(VALID_LISTENING)
        with tempfile.TemporaryDirectory() as tmp:
            unit_dir = self._unit(Path(tmp))
            loose = unit_dir / "listening_01.txt"
            with pytest.raises(PracticeFileError, match="pasta própria"):
                check_exercise_folder(loose, unit_dir, "listening_multiple_choice", content)

            folder = unit_dir / "listening_01"
            folder.mkdir()
            path = folder / "listening_01.txt"
            with pytest.raises(PracticeFileError, match="não existe"):
                check_exercise_folder(path, unit_dir, "listening_multiple_choice", content)

            (folder / "listening_01.mp3").write_bytes(b"")
            check_exercise_folder(path, unit_dir, "listening_multiple_choice", content)

    def test_outros_tipos_continuam_a_poder_ficar_soltos(self):
        """Os outros tipos podem continuar soltos na pasta da unidade."""
        content = _parse_gap_multiple_choice(VALID)
        with tempfile.TemporaryDirectory() as tmp:
            unit_dir = self._unit(Path(tmp))
            check_exercise_folder(unit_dir / "adverbs_01.txt", unit_dir, "gap_multiple_choice", content)



class FactFileSpellingTests:
    """
    O nome do campo da terra natal na ficha pessoal.

    É o mesmo campo nas duas edições, escrito à maneira de cada uma: a britânica
    escreve "Home town" e a americana "Hometown". Qualquer outro rótulo naquele
    lugar é recusado.
    """

    # A raiz das fixtures de escrita do A2, onde vivem as duas fichas comparadas.
    FIXTURE = Path(__file__).resolve().parents[2] / "api" / "fixtures" / "dashboard" / "practice" / "my_writing" / "A2"

    def _labels(self, variant):
        """Os rótulos da ficha pessoal do ficheiro dado."""
        from api.management.commands.load_practice_exercises import PARSERS, read_exercise_file
        _type, content = read_exercise_file(self.FIXTURE / variant / "unit_1" / "writing_02.txt", set(PARSERS))
        files = [content["source"].get("fact_file"), content.get("fact_file")]
        return [[entry["label"] for entry in entries] for entries in files if entries]

    def test_each_edition_spells_the_home_town_field_its_own_way(self):
        """Cada edição escreve o campo da terra natal à sua maneira."""
        for variant, spelling in (("uk", "Home town"), ("us", "Hometown")):
            labels = self._labels(variant)
            assert labels and all(spelling in fields for fields in labels), (variant, labels)
            other = "Hometown" if spelling == "Home town" else "Home town"
            assert not any(other in fields for fields in labels), variant

    def test_another_label_in_that_place_is_still_refused(self):
        """Outro rótulo naquele lugar continua a ser recusado."""
        from api.management.commands.load_practice_exercises import PracticeFileError, _read_fact_file_line
        assert _read_fact_file_line("Home town: Porto", 12, 4) == {"label": "Home town", "value": "Porto"}
        with pytest.raises(PracticeFileError):
            _read_fact_file_line("Home: Porto", 12, 4)
