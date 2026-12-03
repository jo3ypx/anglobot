"""
tests/services/test_practice_exercise_layouts.py

Testes do formato .txt do banco do Practice
(management/commands/load_practice_exercises.py) para o que reproduz a
apresentação do livro, sem BD: balões de fala (BUBBLE:), fotografias por
cima das perguntas (IMAGE:) e letras dentro da lacuna (HINT:) no gap_word_box, verbo dado pelo enunciado (VERB:) e
mini-diálogos separados no gap_verb_form, ordens alternativas (ACCEPTED:) no
word_order, falantes escondidos (SPEAKER:) no excerpt_order, cartas com
parágrafos numerados no reading e carta e ficha pessoal no guided_writing,
parte de caixa no listening e formatação do texto (itálico e negrito).
Cada formato novo tem a lista de desvios que o loader recusa.
"""
import tempfile
from pathlib import Path

import pytest

from api.management.commands.load_practice_exercises import (
    FACT_FILE_LABELS,
    PARSERS,
    PracticeFileError,
    _hint_matches,
    _parse_excerpt_order,
    _parse_gap_verb_form,
    _parse_gap_word_box,
    _parse_guided_writing,
    _parse_listening_multiple_choice,
    _parse_reading_multiple_choice,
    _parse_word_order,
    check_markup,
    read_exercise_file,
)

# Caixa de palavras com balão de fala no exemplo e em cada pergunta.
WORD_BOX_WITH_BUBBLES = """TYPE: gap_word_box
TOPIC: Countries and nationalities
INSTRUCTIONS: Select a gap, then select the nationality from the box that completes the sentence.

BOX: Italian | Brazilian | Turkish

EXAMPLE: He's [[0]].
BUBBLE: I'm from Italy.

QUESTIONS:
1: She's [[1]].
BUBBLE: I'm from Brazil.
CLUE: People from Brazil are Brazilian.

2: He's [[2]].
BUBBLE: I'm from Turkey.
CLUE: People from Turkey are Turkish.

ANSWERS: 0=Italian | 1=Brazilian | 2=Turkish
GLOSSES: Italian=from Italy | Brazilian=from Brazil | Turkish=from Turkey
"""

# Caixa de palavras com letras fixas (HINT:), palavras a mais (EXTRA:) e uma pergunta que
# continua a frase da anterior.
WORD_BOX_WITH_HINTS = """TYPE: gap_word_box
TOPIC: Adjectives
INSTRUCTIONS: Select a gap, then select the adjective from the box that completes the sentence.

BOX: fantastic | brilliant | well-known | popular | warm
EXTRA: warm

EXAMPLE: New York is a [[0]] city. I love it!

QUESTIONS:
1: My father's a [[1]] doctor.
HINT: b…t
CLUE: A very good doctor.

2: He's a very [[2]] singer in my country. He's really [[3]] with young people.
HINT: w…l-k…n
CLUE: Lots of people know him.

3:
HINT: p…r
CLUE: Young people like him.

ANSWERS: 0=fantastic | 1=brilliant | 2=well-known | 3=popular
GLOSSES: fantastic=very good | brilliant=very good or very clever | well-known=famous | popular=liked by a lot of people | warm=kind and friendly
"""

# Forma verbal com o verbo dado pelo enunciado (VERB:) e três mini-diálogos separados.
VERB_FORM_SHARED_VERB = """TYPE: gap_verb_form
TOPIC: *be*: questions and short answers
INSTRUCTIONS: Type the correct form of *be* in each gap.

VERB: be

TEXT:
A: Are you Brazilian?
B: Yes, [[0]].

A: Is David a good tennis player?
B: No, [[1]].

A: Is Antalya a friendly city?
B: Yes, [[2]].

QUESTIONS:
1:
CLUE: David is he, and the answer starts with No.

2:
CLUE: Antalya is it, and the answer starts with Yes.

ANSWERS: 0=I am | 1=he isn't | 2=it is
ACCEPTED: 1=he's not
"""

# Ordenação de palavras com uma ordem alternativa aceite (ACCEPTED:).
WORD_ORDER_ACCEPTED = """TYPE: word_order
TOPIC: Asking for and giving information
INSTRUCTIONS: Select the words in the correct order to make each sentence or question.

EXAMPLE: help / I / can / how ?

QUESTIONS:
1: at / tomorrow / it's / half past six .
CLUE: It's comes first; the time and the day come after it.

ANSWERS: 0=How can I help? | 1=It's tomorrow at half past six.
ACCEPTED: 1=It's at half past six tomorrow.
"""

# Ordenação de falas com o falante de cada excerto escondido (SPEAKER:).
EXCERPTS_WITH_SPEAKERS = """TYPE: excerpt_order
TOPIC: Asking for and giving information
INSTRUCTIONS: Select the position of each line to put the conversation in the correct order.

GIVEN: 2

EXCERPTS:
1: No problem.
SPEAKER: A
CLUE: It answers the student's request.

2: Hello. How can I help?
SPEAKER: A

3: Hi. I'd like to do a German class.
SPEAKER: B
CLUE: It answers the greeting.

ANSWERS: 1=3 | 2=1 | 3=2
"""

# Leitura de uma carta com parágrafos numerados a meio do texto.
LETTER_READING = """TYPE: reading_multiple_choice
TOPIC: A letter to a friend
INSTRUCTIONS: Read the letter, then answer the questions.

SOURCE_TYPE: letter
SOURCE_TEXT:
Dear Laila,

Thanks for your letter.

[1] Here is a photo of my family.

[2] My dad's quite quiet, but he's very kind.

Best wishes,
Elena

PART: Select what each paragraph is about.
1: Paragraph 2 is about …
A=Elena's dogs. | B=Elena's dad.
CLUE: "My dad's quite quiet"

ANSWERS: 1=B
"""

# Escrita de carta, com a carta modelo sem título nem parágrafos numerados.
LETTER_WRITING = """TYPE: guided_writing
TOPIC: A letter to a new friend
INSTRUCTIONS: Read Elena's letter, then write your letter.

SOURCE_TYPE: letter
SOURCE_TEXT:
Dear Laila,

Thanks for your letter.

Best wishes,
Elena

TASK: Write a letter to a new friend in China.
- each person in your family
"""

# Escrita de perfil, com a ficha pessoal do modelo e a ficha pessoal da tarefa.
PROFILE_WRITING = """TYPE: guided_writing
TOPIC: A personal profile
INSTRUCTIONS: Read Andrea's fact file and profile, then write a profile from the new fact file.

SOURCE_TYPE: profile
SOURCE_TITLE: Personal profile
SOURCE_FACT_FILE:
Name: Andrea Rossi
Age: 20
Nationality: Italian
Lives in: Bologna
Hometown: Milan
Job/Occupation: Student, University of Bologna
Likes: languages, music, running
SOURCE_TEXT:
This is Andrea Rossi. He's 20 years old and he's Italian.

TASK: Use the information in the fact file to write a personal profile about this person.
FACT_FILE:
Name: Sofia Martins
Age: 23
Nationality: Portuguese
Lives in: Manchester
Hometown: Porto
Job/Occupation: Nurse, Manchester Royal Infirmary
Likes: football, cooking, films
"""

# Compreensão oral com uma parte de opções e outra de caixa de palavras.
LISTENING_WITH_BOX = """TYPE: listening_multiple_choice
TOPIC: Meeting someone new
INSTRUCTIONS: Play the conversation, then answer the questions.

AUDIO_FILE: listening_01.mp3
PLAYS_ALLOWED: 2
TRANSCRIPT:
KEREM: You're new at this football club, aren't you?
PEDRO: Yes. I'm from Segovia, in Spain.

PART: Select the best ending for each sentence.
1: They go to …
A=the same football club. | B=the same school.
CLUE: "You're new at this football club"

PART: Select a gap, then select the word from the box that completes the sentence.
BOX: football | Spanish | plays
EXAMPLE: Pedro and Kerem meet at a [[0]] club.
EXAMPLE_ANSWER: football
2: Pedro is from Segovia. He's [[2]].
CLUE: "I'm from Segovia, in Spain."

3: Kerem [[3]] football with the club every week.
CLUE: "Do you want to play with the club every week?"

ANSWERS: 1=A | 2=Spanish | 3=plays
"""


def _rejects(parser, broken: dict[str, str]) -> None:
    """Confirma que o parser recusa cada um dos textos dados com `PracticeFileError`."""
    for label, text in broken.items():
        with pytest.raises(PracticeFileError):
            parser(text)
            raise AssertionError(f"não recusou: {label}")


class SpeechBubbleTests:
    """O campo BUBBLE:, que põe um balão de fala ao lado de uma pergunta."""
    def test_le_o_balao_do_exemplo_e_das_perguntas(self):
        """O balão fica no exemplo e em cada pergunta, ao lado do respectivo enunciado."""
        content = _parse_gap_word_box(WORD_BOX_WITH_BUBBLES)
        assert content["example"] == {"stem": "He's [[0]].", "answer": "Italian", "bubble": "I'm from Italy."}
        assert [q["bubble"] for q in content["questions"]] == ["I'm from Brazil.", "I'm from Turkey."]
        assert content["questions"][0]["stem"] == "She's [[1]]."

    def test_recusa_baloes_fora_do_formato(self):
        """
        O leitor recusa balões vazios, repetidos, depois da CLUE:, com lacunas, e balões em
        perguntas escritas em diálogo.
        """
        _rejects(_parse_gap_word_box, {
            "balão vazio": WORD_BOX_WITH_BUBBLES.replace("BUBBLE: I'm from Brazil.", "BUBBLE:"),
            "balão repetido": WORD_BOX_WITH_BUBBLES.replace(
                "BUBBLE: I'm from Brazil.", "BUBBLE: I'm from Brazil.\nBUBBLE: Hi!",
            ),
            "balão depois da CLUE": WORD_BOX_WITH_BUBBLES.replace(
                "BUBBLE: I'm from Brazil.\nCLUE: People from Brazil are Brazilian.",
                "CLUE: People from Brazil are Brazilian.\nBUBBLE: I'm from Brazil.",
            ),
            "balão com lacuna": WORD_BOX_WITH_BUBBLES.replace("BUBBLE: I'm from Brazil.", "BUBBLE: I'm from [[5]]."),
            "balão numa pergunta em diálogo": WORD_BOX_WITH_BUBBLES.replace(
                "1: She's [[1]].\nBUBBLE: I'm from Brazil.",
                "1:\nA: Where's she from?\nB: She's [[1]].\nBUBBLE: I'm from Brazil.",
            ),
            "balão repetido no exemplo": WORD_BOX_WITH_BUBBLES.replace(
                "BUBBLE: I'm from Italy.", "BUBBLE: I'm from Italy.\nBUBBLE: Ciao!",
            ),
        })


# Caixa de palavras com linhas de fotografias (IMAGE:) por cima de algumas perguntas.
WORD_BOX_WITH_PHOTOS = """TYPE: gap_word_box
TOPIC: Nationalities
INSTRUCTIONS: Look at the photos. What nationality are they?

BOX: Spanish | Brazilian | Japanese

QUESTIONS:
1: Ricky Rubio – basketball player: [[1]]
IMAGE: row_1.png | Ricky Rubio, with the flag of Spain, and Neymar, with the flag of Brazil.
CLUE: Spain has this flag.

2: Neymar – football player: [[2]]
CLUE: Brazil has this flag.

3: Shohei Ohtani – baseball player: [[3]]
IMAGE: row_2.png | Shohei Ohtani, with the flag of Japan.
CLUE: Japan has this flag.

ANSWERS: 1=Spanish | 2=Brazilian | 3=Japanese
"""


class PhotoRowTests:
    """O campo IMAGE:, que põe uma linha de fotografias por cima de uma pergunta."""

    def test_le_a_fotografia_e_o_texto_alternativo(self):
        """A fotografia e o texto alternativo ficam na pergunta que os traz, e só nessa."""
        content = _parse_gap_word_box(WORD_BOX_WITH_PHOTOS)
        first, second, third = content["questions"]
        assert first["image"] == "row_1.png"
        assert first["image_alt"].startswith("Ricky Rubio, with the flag of Spain")
        assert "image" not in second
        assert third["image"] == "row_2.png"

    def test_recusa_fotografias_fora_do_formato(self):
        """
        O leitor recusa fotografias sem texto alternativo, em subpastas, sem extensão de imagem,
        depois da CLUE:, repetidas, ou na mesma pergunta que um balão.
        """
        _rejects(_parse_gap_word_box, {
            "sem texto alternativo": WORD_BOX_WITH_PHOTOS.replace(
                "IMAGE: row_2.png | Shohei Ohtani, with the flag of Japan.", "IMAGE: row_2.png"),
            "numa pasta": WORD_BOX_WITH_PHOTOS.replace("IMAGE: row_2.png", "IMAGE: ../row_2.png"),
            "sem extensão de imagem": WORD_BOX_WITH_PHOTOS.replace("IMAGE: row_2.png", "IMAGE: row_2.txt"),
            "depois da CLUE": WORD_BOX_WITH_PHOTOS.replace(
                "IMAGE: row_2.png | Shohei Ohtani, with the flag of Japan.\nCLUE: Japan has this flag.",
                "CLUE: Japan has this flag.\nIMAGE: row_2.png | Shohei Ohtani, with the flag of Japan.",
            ),
            "repetida": WORD_BOX_WITH_PHOTOS.replace(
                "IMAGE: row_2.png | Shohei Ohtani, with the flag of Japan.",
                "IMAGE: row_2.png | Shohei Ohtani.\nIMAGE: row_3.png | Someone.",
            ),
            "com balão": WORD_BOX_WITH_PHOTOS.replace(
                "IMAGE: row_2.png | Shohei Ohtani, with the flag of Japan.",
                "BUBBLE: I'm from Japan.\nIMAGE: row_2.png | Shohei Ohtani, with the flag of Japan.",
            ),
        })


class GapHintTests:
    """O campo HINT:, que fixa letras dentro da lacuna."""
    def test_le_as_letras_de_cada_lacuna_incluindo_as_continuacoes(self):
        """
        Cada pergunta guarda as suas letras, a pergunta sem enunciado continua a anterior, e o
        exemplo não leva letras.
        """
        content = _parse_gap_word_box(WORD_BOX_WITH_HINTS)
        questions = content["questions"]
        assert [q.get("hint") for q in questions] == ["b…t", "w…l-k…n", "p…r"]
        assert questions[2]["part_of"] == 2
        assert "hint" not in content["example"]

    def test_as_letras_tem_de_bater_com_a_resposta_e_esconder_letras(self):
        """
        As letras batem com a resposta sem distinguir maiúsculas e respeitando hífenes e espaços,
        e são recusadas quando não batem, quando dão a palavra toda ou quando não escondem letras.
        """
        assert _hint_matches("b…t", "brilliant")
        assert _hint_matches("B…T", "brilliant")
        assert _hint_matches("w…l-k…n", "well-known")
        assert _hint_matches("w…l k…n", "well known")
        assert not _hint_matches("b…t", "great")
        assert not _hint_matches("brilliant", "brilliant")
        assert not _hint_matches("bri…lliant", "brilliant")
        assert not _hint_matches("w…l-k…n", "well known")

    def test_recusa_letras_fora_do_formato(self):
        """
        O leitor recusa letras que não batem, sem reticências, vazias, repetidas ou depois da CLUE:.
        """
        _rejects(_parse_gap_word_box, {
            "letras que não batem": WORD_BOX_WITH_HINTS.replace("HINT: b…t", "HINT: g…t"),
            "letras sem reticências": WORD_BOX_WITH_HINTS.replace("HINT: b…t", "HINT: brilliant"),
            "letras vazias": WORD_BOX_WITH_HINTS.replace("HINT: b…t", "HINT:"),
            "letras repetidas": WORD_BOX_WITH_HINTS.replace("HINT: b…t", "HINT: b…t\nHINT: b…t"),
            "letras depois da CLUE": WORD_BOX_WITH_HINTS.replace(
                "HINT: b…t\nCLUE: A very good doctor.", "CLUE: A very good doctor.\nHINT: b…t",
            ),
        })


class SharedVerbAndConversationsTests:
    """O campo VERB: e a separação do TEXT: em conversas."""
    def test_le_o_verbo_do_enunciado_e_as_conversas(self):
        """
        O verbo do enunciado passa ao exemplo e a todas as perguntas, as linhas ficam agrupadas por
        conversa, e as ordens alternativas ficam na pergunta.
        """
        content = _parse_gap_verb_form(VERB_FORM_SHARED_VERB)
        assert content["verb"] == "be"
        assert content["example"] == {"verb": "be", "answer": "I am"}
        assert [q["verb"] for q in content["questions"]] == ["be", "be"]
        assert [line["conversation"] for line in content["lines"]] == [0, 0, 1, 1, 2, 2]
        assert content["lines"][3] == {"speaker": "B", "text": "No, [[1]].", "conversation": 1}
        assert content["questions"][0]["accepted"] == ["he's not"]

    def test_texto_seguido_e_uma_so_conversa(self):
        """Linhas sem linha em branco entre elas contam como a mesma conversa."""
        text = VERB_FORM_SHARED_VERB.replace("B: Yes, [[0]].\n\nA:", "B: Yes, [[0]].\nA:")
        content = _parse_gap_verb_form(text)
        assert [line["conversation"] for line in content["lines"]] == [0, 0, 0, 0, 1, 1]

    def test_recusa_desvios(self):
        """
        O leitor recusa verbo entre parênteses quando há VERB:, VERB: vazio, com parênteses, depois
        do TEXT: ou repetido, e conversas sem nenhuma lacuna.
        """
        _rejects(_parse_gap_verb_form, {
            "verbo entre parênteses com VERB": VERB_FORM_SHARED_VERB.replace("No, [[1]].", "No, [[1]] (be)."),
            "VERB vazio": VERB_FORM_SHARED_VERB.replace("VERB: be", "VERB:"),
            "VERB com parênteses": VERB_FORM_SHARED_VERB.replace("VERB: be", "VERB: (be)"),
            "VERB depois do TEXT": VERB_FORM_SHARED_VERB.replace("VERB: be\n\n", "").replace(
                "QUESTIONS:", "VERB: be\nQUESTIONS:",
            ),
            "VERB repetido": VERB_FORM_SHARED_VERB.replace("VERB: be", "VERB: be\nVERB: be"),
            "conversa sem lacuna": VERB_FORM_SHARED_VERB.replace("QUESTIONS:", "A: See you!\nB: Bye!\n\nQUESTIONS:"),
        })


class WordOrderAcceptedTests:
    """O campo ACCEPTED: na ordenação de palavras."""
    def test_le_as_ordens_alternativas(self):
        """A ordem alternativa fica na pergunta e o exemplo não a leva."""
        content = _parse_word_order(WORD_ORDER_ACCEPTED)
        question = content["questions"][0]
        assert question["answer"] == "It's tomorrow at half past six."
        assert question["accepted"] == ["It's at half past six tomorrow."]
        assert "accepted" not in content["example"]

    def test_recusa_alternativas_fora_do_formato(self):
        """
        O leitor recusa alternativas com outros blocos, iguais à resposta, do exemplo, de perguntas
        que não existem, ou escritas antes do ANSWERS:.
        """
        _rejects(_parse_word_order, {
            "alternativa com outros blocos": WORD_ORDER_ACCEPTED.replace(
                "1=It's at half past six tomorrow.", "1=It's at six tomorrow.",
            ),
            "alternativa igual à resposta": WORD_ORDER_ACCEPTED.replace(
                "1=It's at half past six tomorrow.", "1=it's tomorrow at half past six.",
            ),
            "alternativa do exemplo": WORD_ORDER_ACCEPTED.replace("ACCEPTED: 1=", "ACCEPTED: 0=Can I help how? | 1="),
            "alternativa de pergunta que não existe": WORD_ORDER_ACCEPTED.replace(
                "ACCEPTED: 1=", "ACCEPTED: 2=It's at half past six tomorrow. | 1=",
            ),
            "ACCEPTED antes de ANSWERS": WORD_ORDER_ACCEPTED.replace(
                "ANSWERS: 0=How can I help? | 1=It's tomorrow at half past six.\nACCEPTED: 1=It's at half past six tomorrow.",
                "ACCEPTED: 1=It's at half past six tomorrow.\nANSWERS: 0=How can I help? | 1=It's tomorrow at half past six.",
            ),
        })


class ExcerptSpeakersTests:
    """O campo SPEAKER:, que guarda o falante de cada excerto."""
    def test_le_os_falantes_de_cada_fala(self):
        """Os falantes saem num mapa à parte e não ficam dentro dos excertos."""
        content = _parse_excerpt_order(EXCERPTS_WITH_SPEAKERS)
        assert content["speakers"] == {"1": "A", "2": "A", "3": "B"}
        assert all("speaker" not in excerpt for excerpt in content["excerpts"])

    def test_sem_falantes_fica_none(self):
        """Sem nenhum SPEAKER:, o mapa de falantes fica nulo."""
        text = "\n".join(line for line in EXCERPTS_WITH_SPEAKERS.split("\n") if not line.startswith("SPEAKER:"))
        assert _parse_excerpt_order(text)["speakers"] is None

    def test_recusa_desvios(self):
        """
        O leitor recusa falantes em falta, em minúsculas, vazios, repetidos ou depois da CLUE:.
        """
        _rejects(_parse_excerpt_order, {
            "falta um falante": EXCERPTS_WITH_SPEAKERS.replace("SPEAKER: B\n", ""),
            "falante em minúsculas": EXCERPTS_WITH_SPEAKERS.replace("SPEAKER: B", "SPEAKER: b"),
            "falante vazio": EXCERPTS_WITH_SPEAKERS.replace("SPEAKER: B", "SPEAKER:"),
            "falante repetido": EXCERPTS_WITH_SPEAKERS.replace("SPEAKER: B", "SPEAKER: B\nSPEAKER: A"),
            "falante depois da CLUE": EXCERPTS_WITH_SPEAKERS.replace(
                "SPEAKER: B\nCLUE: It answers the greeting.", "CLUE: It answers the greeting.\nSPEAKER: B",
            ),
        })


class LetterReadingTests:
    """As cartas com parágrafos numerados na leitura."""
    def test_le_a_carta_com_os_paragrafos_numerados(self):
        """
        Os parágrafos saem com o seu número ou sem número, e os números deixam de aparecer no texto.
        """
        source = _parse_reading_multiple_choice(LETTER_READING)["source"]
        assert source["type"] == "letter"
        assert source["paragraphs"] == [
            {"number": None, "text": "Dear Laila,"},
            {"number": None, "text": "Thanks for your letter."},
            {"number": 1, "text": "Here is a photo of my family."},
            {"number": 2, "text": "My dad's quite quiet, but he's very kind."},
            {"number": None, "text": "Best wishes,\nElena"},
        ]
        assert "[1]" not in source["text"] and source["text"].startswith("Dear Laila,\n\nThanks")

    def test_recusa_desvios(self):
        """
        O leitor recusa saltos na numeração, numeração que não começa em 1, números a meio do
        parágrafo, cartas com título e parágrafos numerados num email.
        """
        _rejects(_parse_reading_multiple_choice, {
            "números com saltos": LETTER_READING.replace("[2] My dad's", "[3] My dad's"),
            "número a começar em 2": LETTER_READING.replace("[1] Here", "Here"),
            "número a meio do parágrafo": LETTER_READING.replace(
                "[1] Here is a photo of my family.", "Here is a photo of my family.\n[1] It's new.",
            ),
            "carta com título": LETTER_READING.replace("SOURCE_TYPE: letter\n", "SOURCE_TYPE: letter\nSOURCE_TITLE: A letter\n"),
            "números num email": LETTER_READING.replace(
                "SOURCE_TYPE: letter\n", "SOURCE_TYPE: email\nSOURCE_FROM: Elena\n",
            ),
        })


class LetterAndFactFileWritingTests:
    """As cartas e as fichas pessoais na escrita guiada."""
    def test_carta_sem_titulo_nem_numeros(self):
        """A carta modelo sai em secções sem título e o exercício fica sem ficha pessoal."""
        content = _parse_guided_writing(LETTER_WRITING)
        assert content["source"] == {
            "type": "letter", "title": None,
            "sections": [
                {"heading": None, "text": "Dear Laila,"},
                {"heading": None, "text": "Thanks for your letter."},
                {"heading": None, "text": "Best wishes,\nElena"},
            ],
        }
        assert content["fact_file"] is None

    def test_perfil_com_a_ficha_do_modelo_e_a_ficha_da_tarefa(self):
        """
        O perfil traz a ficha do modelo e a ficha da tarefa, ambas com todos os campos conhecidos
        pela ordem fixa.
        """
        content = _parse_guided_writing(PROFILE_WRITING)
        source = content["source"]
        assert source["type"] == "profile" and source["title"] == "Personal profile"
        assert [entry["label"] for entry in source["fact_file"]] == list(FACT_FILE_LABELS)
        assert source["fact_file"][5] == {"label": "Job/Occupation", "value": "Student, University of Bologna"}
        assert source["sections"] == [{"heading": None, "text": "This is Andrea Rossi. He's 20 years old and he's Italian."}]
        assert content["fact_file"][0] == {"label": "Name", "value": "Sofia Martins"}
        assert len(content["fact_file"]) == len(FACT_FILE_LABELS)

    def test_recusa_desvios(self):
        """
        O leitor recusa cartas com números ou com título, perfis sem ficha, campos fora de ordem,
        vazios ou desconhecidos, ficha da tarefa incompleta ou repetida, texto na linha do campo, e
        tópicos escritos depois da ficha.
        """
        _rejects(_parse_guided_writing, {
            "carta com números": LETTER_WRITING.replace("Thanks for your letter.", "[1] Thanks for your letter."),
            "carta com título": LETTER_WRITING.replace("SOURCE_TYPE: letter\n", "SOURCE_TYPE: letter\nSOURCE_TITLE: Hi\n"),
            "perfil sem ficha": PROFILE_WRITING.replace("SOURCE_FACT_FILE:\n", "").replace(
                "Name: Andrea Rossi\nAge: 20\nNationality: Italian\nLives in: Bologna\nHometown: Milan\n"
                "Job/Occupation: Student, University of Bologna\nLikes: languages, music, running\n", "",
            ),
            "campo fora de ordem": PROFILE_WRITING.replace("Age: 20\nNationality: Italian", "Nationality: Italian\nAge: 20"),
            "campo vazio": PROFILE_WRITING.replace("Hometown: Porto", "Hometown:"),
            "campo desconhecido": PROFILE_WRITING.replace("Likes: football, cooking, films", "Hobbies: football"),
            "ficha da tarefa incompleta": PROFILE_WRITING.replace("\nLikes: football, cooking, films", ""),
            "ficha da tarefa repetida": PROFILE_WRITING + "FACT_FILE:\n",
            "texto na linha FACT_FILE": PROFILE_WRITING.replace("FACT_FILE:\nName: Sofia", "FACT_FILE: yes\nName: Sofia"),
            "tópico depois da ficha": PROFILE_WRITING + "- your family\n",
        })


class ListeningBoxPartTests:
    """As partes de caixa de palavras dentro da compreensão oral."""
    def test_le_a_parte_de_caixa(self):
        """
        A parte de caixa guarda a caixa e o seu exemplo, a outra parte não os leva, e uma pergunta
        de caixa fica sem opções.
        """
        content = _parse_listening_multiple_choice(LISTENING_WITH_BOX)
        box_part = content["parts"][1]
        assert box_part["box"] == ["football", "Spanish", "plays"]
        assert box_part["example"] == {"stem": "Pedro and Kerem meet at a [[0]] club.", "answer": "football"}
        assert "box" not in content["parts"][0]
        question = content["questions"][1]
        assert question == {
            "number": 2, "part": 1, "stem": "Pedro is from Segovia. He's [[2]].", "options": None,
            "answer": "Spanish", "clue": "\"I'm from Segovia, in Spain.\"",
        }

    def test_recusa_desvios(self):
        """
        O leitor recusa respostas fora da caixa, palavras usadas duas vezes, exemplo fora da caixa,
        perguntas sem a sua lacuna, perguntas de caixa com opções, caixa depois do
        exemplo, caixa com palavras repetidas e exemplo sem a lacuna 0.
        """
        _rejects(_parse_listening_multiple_choice, {
            "palavra fora da caixa": LISTENING_WITH_BOX.replace("2=Spanish", "2=Mexican"),
            "palavra usada duas vezes": LISTENING_WITH_BOX.replace("3=plays", "3=Spanish"),
            "exemplo fora da caixa": LISTENING_WITH_BOX.replace("EXAMPLE_ANSWER: football", "EXAMPLE_ANSWER: tennis"),
            "pergunta sem a sua lacuna": LISTENING_WITH_BOX.replace("He's [[2]].", "He's Spanish."),
            "pergunta de caixa com opções": LISTENING_WITH_BOX.replace(
                "2: Pedro is from Segovia. He's [[2]].\n", "2: Pedro is from Segovia. He's [[2]].\nA=Spanish | B=Mexican\n",
            ),
            "caixa depois do exemplo": LISTENING_WITH_BOX.replace(
                "BOX: football | Spanish | plays\nEXAMPLE: Pedro and Kerem meet at a [[0]] club.",
                "EXAMPLE: Pedro and Kerem meet at a [[0]] club.\nBOX: football | Spanish | plays",
            ),
            "caixa com palavras repetidas": LISTENING_WITH_BOX.replace("BOX: football | Spanish | plays", "BOX: football | football | plays"),
            "exemplo sem lacuna 0": LISTENING_WITH_BOX.replace("at a [[0]] club", "at a football club"),
        })


class MarkupTests:
    """A verificação do itálico e do negrito no texto dos exercícios."""
    def test_aceita_italico_e_negrito_bem_fechados(self):
        """
        Itálico e negrito bem fechados no tema, no enunciado, nas partes e nos enunciados das
        perguntas passam a verificação.
        """
        check_markup({
            "topic": "*be*: positive and negative",
            "instructions": "Select the form of the verb *be*. **Use contractions.** **Two words are not needed.**",
            "parts": [{"instructions": "**Good** or **Bad**, *really*?"}],
            "questions": [{"stem": "I *really* like [[1]].", "answer": "it", "options": {"A": "is"}}],
        })

    def test_recusa_formatacao_mal_fechada_ou_em_texto_sem_formatacao(self):
        """
        A verificação recusa marcas por fechar, vazias, a atravessar uma lacuna, e asteriscos em
        respostas, opções, caixas, frases a corrigir e expressões da parte oral.
        """
        broken = {
            "itálico por fechar": {"instructions": "The verb *be."},
            "negrito por fechar": {"instructions": "**Use each word once."},
            "itálico a atravessar uma lacuna": {"questions": [{"stem": "*I [[1]] Brazilian*."}]},
            "itálico vazio": {"instructions": "The verb ** be."},
            "negrito vazio": {"instructions": "Select ** ** the answer."},
            "itálico vazio entre negritos": {"instructions": "**Good** * * **Bad**"},
            "asterisco numa resposta": {"questions": [{"answer": "*Italian*"}]},
            "asterisco numa opção": {"questions": [{"options": {"A": "*'s*"}}]},
            "asterisco na caixa": {"box": ["*warm*"]},
            "asterisco na frase a corrigir": {"questions": [{"sentence": "This is *carlos*"}]},
            "asterisco numa expressão da parte oral": {"targets": ["*How can I help?*"]},
        }
        for label, content in broken.items():
            with pytest.raises(PracticeFileError):
                check_markup(content)
                raise AssertionError(f"não recusou: {label}")

    def test_read_exercise_file_confirma_a_formatacao(self):
        """
        A leitura de um ficheiro recusa formatação mal fechada e, corrigida, devolve o tipo e o
        conteúdo.
        """
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "be_01.txt"
            path.write_text(VERB_FORM_SHARED_VERB.replace("*be*: questions", "*be: questions"), encoding="utf-8")
            with pytest.raises(PracticeFileError):
                read_exercise_file(path, set(PARSERS))
            path.write_text(VERB_FORM_SHARED_VERB, encoding="utf-8")
            exercise_type, content = read_exercise_file(path, set(PARSERS))
            assert exercise_type == "gap_verb_form"
            assert content["topic"] == "*be*: questions and short answers"
