"""
Comando de gestão: load_practice_exercises

Importa o banco de exercícios do Practice (PracticeExercise) a partir de
ficheiros de texto em api/fixtures/dashboard/practice/, organizados pelos
cartões do Practice.

Estrutura de pastas:

    practice/<cartão>/<NÍVEL>/<variante>/unit_<N>/<nome>.txt

    - <cartão>  pasta do cartão (CARD_SKILLS): my_vocabulary, my_grammar,
                my_reading, my_listening, my_writing ou my_speaking. Define o
                skill do exercício. Pastas de outros cartões sem exercícios
                (NON_EXERCISE_CARDS, ex: word_of_the_day) são ignoradas.
    - unit_<N>  N é CurriculumUnit.order dentro do nível; a unidade tem de
                existir (criada por load_lessons).
    - <nome>    livre. Cada ficheiro é um exercício.

Um exercício com ficheiros de apoio (o áudio de um listening) fica numa pasta
própria, com o mesmo nome do .txt, e os ficheiros de apoio ao lado:

    practice/<cartão>/<NÍVEL>/<variante>/unit_<N>/<nome>/<nome>.txt
    practice/<cartão>/<NÍVEL>/<variante>/unit_<N>/<nome>/<nome>.mp3

Numa subpasta da unidade só é lido <nome>.txt; uma subpasta sem ele, ou com
outros .txt, é erro. Os tipos que precisam de ficheiros de apoio
(FOLDER_EXERCISE_TYPES) só são aceites numa pasta própria, e os ficheiros que
indicam (AUDIO_FILE:) têm de existir nela.

Cada ficheiro começa por três linhas de cabeçalho, por esta ordem:

    TYPE: gap_multiple_choice          escolhe o parser (PARSERS)
    TOPIC: Common adjectives           tema, igual ao da lição quando existe
    INSTRUCTIONS: Select the word that completes each sentence.

O resto do ficheiro depende do TYPE (ver o docstring de cada parser). Os
ficheiros nunca indicam a fonte (manual, página ou número do exercício).

INSTRUCTIONS diz ao aluno como responder no bloco da app, não no livro: em vez
de "Underline" ou "Complete with the words in the box", descreve a acção na
interface (ex: "Select a gap, then select the adjective from the box that
completes the sentence. Use each adjective once.").

Estes parsers são só do Practice: não partilham código com
load_exam_exercises nem com load_progress_check_exercises, embora sigam as
mesmas convenções de escrita (INSTRUCTIONS/QUESTIONS/ANSWERS, lacunas [[N]]).

A validação é estrita: um ficheiro com qualquer desvio ao formato não é
importado, e o erro indica o ficheiro e, quando possível, a linha. Um
ficheiro .json nesta pasta (formato anterior do banco) também é reportado
como erro.

O exercício é identificado entre importações por PracticeExercise.fixture_key,
o caminho do ficheiro relativo a PRACTICE_DIR (ex:
"my_vocabulary/B1/uk/unit_1/common_adjectives_01.txt" ou
"my_listening/B1/uk/unit_1/listening_01/listening_01.txt"). Reimportar o mesmo ficheiro
actualiza o mesmo registo; renomear ou mover um ficheiro cria um registo
novo (o antigo fica e pode ser apagado com flush_practice_exercises).

Sem nenhuma pasta de cartão com exercícios, o comando termina com um aviso e
sem erro: não há conteúdo para importar.

Uso:
    python manage.py load_practice_exercises
    python manage.py load_practice_exercises --level B1 --variant uk
    python manage.py load_practice_exercises --level B1 --unit unit_1 --skill vocabulary --dry-run
    python manage.py load_practice_exercises --overwrite
    python manage.py load_practice_exercises --level B1 --unit unit_1 --flush

Por omissão, exercícios já importados são saltados; --overwrite
actualiza-os. --flush apaga primeiro, sem confirmação, os PracticeExercise
abrangidos por --level/--variant/--unit/--skill.
"""
from __future__ import annotations

import json
import re
from collections.abc import Callable
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from ...services.practice.bank_grading import answer_letters, normalize_exact_answer, normalize_typed_answer

# Raiz das fixtures do Practice: uma pasta por cartão.
PRACTICE_DIR = Path(settings.BASE_DIR) / "api" / "fixtures" / "dashboard" / "practice"

# Pasta do cartão → PracticeExercise.skill.
CARD_SKILLS: dict[str, str] = {
    "my_vocabulary": "vocabulary",
    "my_grammar": "grammar",
    "my_reading": "reading",
    "my_listening": "listening",
    "my_writing": "writing",
    "my_speaking": "speaking",
}

# Pastas de cartões que não guardam exercícios do banco.
NON_EXERCISE_CARDS = {"word_of_the_day"}

# Skills em que os tipos com GLOSSES: (gap_multiple_choice, gap_word_box) têm de
# as trazer: o feedback de vocabulário explica o significado das palavras.
GLOSSES_REQUIRED_SKILLS = {"vocabulary"}

# As três linhas de cabeçalho de qualquer ficheiro de exercício, por esta ordem.
HEADER_FIELDS = ("TYPE:", "TOPIC:", "INSTRUCTIONS:")
# Item numerado ("3: ..."): o número e o que vem a seguir aos dois pontos.
NUMBERED_LINE = re.compile(r"^(\d+):\s*(.*)$")
# Linha de diálogo num item: o falante (uma letra maiúscula, como "A", ou um nome
# em maiúsculas, como "CARLA"), dois pontos e o texto. Os nomes dos campos do
# formato (CLUE:, ANSWERS:, …) nunca são falantes (_dialogue_line).
DIALOGUE_LINE = re.compile(r"^([A-Z]|[A-ZÀ-ÖØ-Þ][A-ZÀ-ÖØ-Þ'-]+(?: [A-ZÀ-ÖØ-Þ][A-ZÀ-ÖØ-Þ'-]+)*):\s*(.*)$")
# Todos os nomes de campo do formato. Servem para distinguir um campo de uma
# linha de diálogo, que tem a mesma forma "PALAVRA-EM-MAIÚSCULAS: texto".
FIELD_NAMES = frozenset({
    "ACCEPTED",
    "ANSWERS",
    "AUDIO_FILE",
    "BOX",
    "CLUE",
    "EXAMPLE",
    "EXAMPLE_ANSWER",
    "EXCERPTS",
    "EXTRA",
    "GIVEN",
    "GLOSSES",
    "HEADING",
    "INSTRUCTIONS",
    "ITEMS",
    "LETTERS",
    "MODEL",
    "OPTIONS",
    "PART",
    "PHASES",
    "PLAYS_ALLOWED",
    "POSSIBLE_ANSWER",
    "QUESTIONS",
    "ROLE_BOT",
    "ROLE_STUDENT",
    "SITUATION",
    "SOURCE_FROM",
    "SOURCE_TEXT",
    "SOURCE_TITLE",
    "SOURCE_TO",
    "SOURCE_TYPE",
    "TARGET",
    "TARGETS",
    "TASK",
    "TEXT",
    "TOPIC",
    "TRANSCRIPT",
    "TYPE",
    "VERBS",
    "WORD",
    "WORD_COUNT",
})


def _dialogue_line(line: str) -> re.Match | None:
    """Linha de diálogo de um item (DIALOGUE_LINE), ou None se não for, ou se o "falante" for um campo."""
    match = DIALOGUE_LINE.match(line)
    if match is None or match.group(1) in FIELD_NAMES:
        return None
    return match


# Nome de falante sozinho (o SPEAKER: do excerpt_order): uma letra maiúscula ou
# um nome em maiúsculas, como nos diálogos.
SPEAKER_NAME = re.compile(r"[A-ZÀ-ÖØ-Þ][A-ZÀ-ÖØ-Þ'-]*(?: [A-ZÀ-ÖØ-Þ][A-ZÀ-ÖØ-Þ'-]*)*")
# Fala dentro de um TEXT: (gap_verb_form, dialogue_multiple_choice): nome do
# falante em maiúsculas (uma ou mais palavras), dois pontos, um espaço e o texto.
SPEAKER_LINE = re.compile(r"^([A-ZÀ-ÖØ-Þ][A-ZÀ-ÖØ-Þ'-]*(?: [A-ZÀ-ÖØ-Þ][A-ZÀ-ÖØ-Þ'-]*)*): (\S.*)$")
# Marca de lacuna numerada no texto de um item ("[[1]]").
GAP_MARKER = re.compile(r"\[\[(\d+)\]\]")
# Tipos de texto aceites em SOURCE_TYPE: no reading_multiple_choice.
READING_SOURCE_TYPES = {"email", "article", "letter"}
# Número de parágrafo de uma carta no reading ("[1] Here is a photo…"), como o
# livro imprime quando as perguntas se referem aos parágrafos.
LETTER_PARAGRAPH_NUMBER = re.compile(r"^\[(\d+)\]\s+(\S.*)$")
# Título de uma secção de um SOURCE_TEXT: a linha inteira a negrito.
SECTION_HEADING = re.compile(r"^\*\*([^*]+)\*\*$")
# Tipos de exercício que têm ficheiros de apoio e por isso vivem numa pasta
# própria (<nome>/<nome>.txt).
FOLDER_EXERCISE_TYPES = {"listening_multiple_choice"}
# Extensões aceites em AUDIO_FILE:.
AUDIO_EXTENSIONS = (".mp3",)
# Tipos de texto de apoio aceites em SOURCE_TYPE: no guided_writing.
WRITING_SOURCE_TYPES = {"article", "letter", "profile", "comment"}
# Campos de uma ficha pessoal (FACT FILE do livro), por esta ordem: o ecrã põe
# em cada um o ícone do livro (components/dashboard/practice/bank/FactFile.tsx).
FACT_FILE_LABELS = ("Name", "Age", "Nationality", "Lives in", "Hometown", "Job/Occupation", "Likes")
# As duas grafias aceites por campo da ficha: o britânico escreve "Home town"
# e o americano "Hometown". O campo é o mesmo; o rótulo guardado é o que está
# no ficheiro.
FACT_FILE_LABEL_SPELLINGS = {"Hometown": ("Hometown", "Home town")}
# Lacuna de gap_verb_form, com o verbo opcional entre parênteses a seguir.
VERB_GAP = re.compile(r"\[\[(\d+)\]\](?: \(([^()]*)\))?")
# Letras das opções de escolha múltipla, por ordem de apresentação.
OPTION_LETTERS = "ABCD"


class PracticeFileError(ValueError):
    """Desvio ao formato de um ficheiro de exercício do Practice."""


def _split_lines(text: str) -> list[str]:
    """Linhas do ficheiro sem fins de linha nem espaços à direita (BOM inicial removido)."""
    return [line.rstrip() for line in text.lstrip("\ufeff").replace("\r\n", "\n").replace("\r", "\n").split("\n")]


def _read_header(lines: list[str]) -> tuple[dict[str, str], int]:
    """
    Lê TYPE, TOPIC e INSTRUCTIONS das três primeiras linhas não vazias.

    Returns:
        ({"TYPE": ..., "TOPIC": ..., "INSTRUCTIONS": ...}, índice da linha a
        seguir ao cabeçalho).

    Raises:
        PracticeFileError: campo em falta, fora de ordem ou vazio.
    """
    header: dict[str, str] = {}
    index = 0
    for field in HEADER_FIELDS:
        while index < len(lines) and not lines[index].strip():
            index += 1
        if index >= len(lines) or not lines[index].startswith(field):
            raise PracticeFileError(f"linha {index + 1}: esperava {field} (cabeçalho TYPE, TOPIC, INSTRUCTIONS por esta ordem)")
        value = lines[index][len(field):].strip()
        if not value:
            raise PracticeFileError(f"linha {index + 1}: {field} está vazio")
        header[field[:-1]] = value
        index += 1
    return header, index


def _split_pairs(raw: str, line_number: int) -> list[tuple[str, str]]:
    """
    Lê "chave=valor | chave=valor". Chaves e valores vêm sem espaços à volta.

    Raises:
        PracticeFileError: segmento sem "=", ou chave ou valor vazios.
    """
    pairs = []
    for segment in raw.split("|"):
        segment = segment.strip()
        if "=" not in segment:
            raise PracticeFileError(f"linha {line_number}: segmento sem '=': {segment!r}")
        key, value = (part.strip() for part in segment.split("=", 1))
        if not key or not value:
            raise PracticeFileError(f"linha {line_number}: chave ou valor vazio em {segment!r}")
        pairs.append((key, value))
    return pairs


def _read_glosses(raw: str, line_number: int) -> dict[str, str]:
    """
    Lê a linha GLOSSES: ("palavra=definição | ...").

    Raises:
        PracticeFileError: par inválido, palavra repetida ou definição que
        contém a própria palavra.
    """
    glosses: dict[str, str] = {}
    for word, definition in _split_pairs(raw, line_number):
        if word in glosses:
            raise PracticeFileError(f"linha {line_number}: definição repetida para {word!r}")
        if re.search(rf"\b{re.escape(word)}\b", definition, re.IGNORECASE):
            raise PracticeFileError(f"linha {line_number}: a definição de {word!r} contém a própria palavra")
        glosses[word] = definition
    return glosses


def _read_options(line: str, line_number: int, item: str) -> dict[str, str]:
    """
    Lê a linha de opções "A=texto | B=texto | ..." de um item.

    Args:
        item: nome do item nas mensagens de erro (ex: "a pergunta 2", "o EXAMPLE:").

    Raises:
        PracticeFileError: menos de 2 ou mais de 4 opções, letras fora de
        ordem ou textos repetidos.
    """
    options = _split_pairs(line, line_number)
    letters = [letter for letter, _ in options]
    texts = [option for _, option in options]
    if not 2 <= len(options) <= len(OPTION_LETTERS) or letters != list(OPTION_LETTERS[: len(options)]):
        raise PracticeFileError(f"linha {line_number}: {item} precisa de 2 a 4 opções A, B, C, D por ordem")
    if len(set(texts)) != len(texts):
        raise PracticeFileError(f"linha {line_number}: opções repetidas ({item})")
    return dict(options)


def _required_feedback_error(skill: str, content: dict) -> str | None:
    """
    Verifica os campos de feedback obrigatórios no skill do cartão.

    GLOSSES: é obrigatório em GLOSSES_REQUIRED_SKILLS, só nos tipos que o têm
    (a chave existe em `content`).

    Returns:
        Mensagem de erro, ou None se não falta nada.
    """
    if skill in GLOSSES_REQUIRED_SKILLS and "glosses" in content and content["glosses"] is None:
        return "falta GLOSSES:"
    return None


def _read_text_line(line: str, line_number: int, text_lines: list[dict]) -> dict:
    """
    Lê uma linha do bloco TEXT: (fala com falante em maiúsculas, SPEAKER_LINE,
    ou linha de texto sem falante).

    Args:
        text_lines: linhas já lidas do mesmo TEXT:, para recusar a mistura de
                    linhas com e sem falante.

    Returns:
        {"speaker": str | None, "text": str}.

    Raises:
        PracticeFileError: mistura de linhas com e sem falante, ou lacuna mal
        escrita (um "[[" que não forma [[N]]).
    """
    speaker_match = SPEAKER_LINE.match(line)
    speaker, content_text = (speaker_match.group(1), speaker_match.group(2)) if speaker_match else (None, line)
    if text_lines and (speaker is None) != (text_lines[0]["speaker"] is None):
        raise PracticeFileError(f"linha {line_number}: o TEXT: mistura linhas com e sem falante")
    if content_text.count("[[") != len(GAP_MARKER.findall(content_text)):
        raise PracticeFileError(f"linha {line_number}: lacuna mal escrita (use [[N]])")
    return {"speaker": speaker, "text": content_text}


def _parse_gap_multiple_choice(text: str) -> dict:
    """
    Frases com uma lacuna e 2 a 4 opções, das quais uma é a certa.

    Formato (depois do cabeçalho):

        EXAMPLE: The new building opposite the university is [[0]]. I hate it!
        A=rude | B=ugly | C=all right

        QUESTIONS:
        1: Our new teacher is always very [[1]]. We work very hard in her lessons, ...
        A=serious | B=silly | C=rude
        CLUE: "she never smiles or laughs" describes a teacher who is not relaxed or funny.

        2:
        A: Are you OK?
        B: No, [[2]].
        A=I not am | B=I'm not
        CLUE: ...

        ANSWERS: 0=B | 1=A | ...
        GLOSSES: rude=not polite | ugly=not nice to look at | ...

    Regras:
    - EXAMPLE: opcional, logo a seguir ao cabeçalho, com exactamente uma lacuna
      [[0]] e, na linha seguinte, as suas opções; é mostrado resolvido, não tem
      CLUE: e não conta como pergunta;
    - perguntas numeradas a partir de 1, sem saltos. Uma pergunta é uma frase
      ("N: texto") ou um diálogo, como no livro ("N:" sem texto, seguido de 2
      ou mais linhas "<FALANTE>: texto", com o falante numa letra maiúscula ou num nome em
      maiúsculas).
      Cada pergunta tem exactamente uma lacuna [[N]], com o número da
      pergunta, na frase ou numa das linhas do diálogo;
    - a seguir à frase ou ao diálogo, as opções A, B, C (e D), por ordem, sem
      textos repetidos; o texto não pode conter "|" nem "=";
    - a seguir às opções, CLUE: com a pista que aponta a parte da frase que
      decide a resposta;
    - ANSWERS: uma resposta por pergunta e, havendo exemplo, a resposta 0, com
      uma letra das opções desse item;
    - GLOSSES: opcional (obrigatório em my_vocabulary, ver
      GLOSSES_REQUIRED_SKILLS); uma definição por palavra, para todas as opções
      (exemplo incluído) e só para elas; a definição não contém a própria
      palavra.

    Returns:
        content = {"topic", "instructions",
                   "example": {"stem", "options": {letra: texto}, "answer"} | None,
                   "questions": [{"number", "stem" | "dialogue": [{"speaker", "text"}],
                                  "options": {letra: texto}, "answer", "clue",}],
                   "glosses": {palavra: definição} | None}

    Raises:
        PracticeFileError: qualquer desvio a estas regras.
    """
    lines = _split_lines(text)
    header, index = _read_header(lines)

    def check_question_text(question: dict, line_number: int) -> None:
        """Frase ou diálogo completo, com exactamente a lacuna da pergunta."""
        if "dialogue" in question and len(question["dialogue"]) < 2:
            raise PracticeFileError(f"linha {line_number}: o diálogo da pergunta {question['number']} precisa de 2 ou mais linhas")
        texts = [question["stem"]] if "stem" in question else [entry["text"] for entry in question["dialogue"]]
        gaps = [gap for part in texts for gap in GAP_MARKER.findall(part)]
        if gaps != [str(question["number"])]:
            raise PracticeFileError(
                f"linha {line_number}: a pergunta {question['number']} tem de ter exactamente uma lacuna [[{question['number']}]]"
            )

    example: dict | None = None
    questions: list[dict] = []
    answers: dict[int, str] | None = None
    glosses: dict[str, str] | None = None
    section: str | None = None

    for position in range(index, len(lines)):
        line = lines[position].strip()
        line_number = position + 1
        if not line:
            continue

        if line.startswith("EXAMPLE:"):
            if section is not None:
                raise PracticeFileError(f"linha {line_number}: EXAMPLE: repetido ou fora do sítio (logo a seguir ao cabeçalho)")
            stem = line[len("EXAMPLE:"):].strip()
            if GAP_MARKER.findall(stem) != ["0"]:
                raise PracticeFileError(f"linha {line_number}: EXAMPLE: tem de ter exactamente uma lacuna [[0]]")
            example = {"stem": stem, "options": None, "answer": None}
            section = "example"
            continue

        if line == "QUESTIONS:":
            if section not in (None, "example"):
                raise PracticeFileError(f"linha {line_number}: QUESTIONS: repetido ou fora de ordem")
            if example is not None and example["options"] is None:
                raise PracticeFileError(f"linha {line_number}: EXAMPLE: não tem opções")
            section = "questions"
            continue

        if section == "example":
            if example["options"] is not None:
                raise PracticeFileError(f"linha {line_number}: linha inesperada no EXAMPLE: {line!r}")
            example["options"] = _read_options(line, line_number, "o EXAMPLE:")
            continue

        if line.startswith("ANSWERS:"):
            if section != "questions" or answers is not None:
                raise PracticeFileError(f"linha {line_number}: ANSWERS: repetido ou antes de QUESTIONS:")
            answers = {}
            for key, value in _split_pairs(line[len("ANSWERS:"):], line_number):
                if not key.isdigit() or int(key) in answers:
                    raise PracticeFileError(f"linha {line_number}: número de pergunta inválido ou repetido em ANSWERS: {key!r}")
                answers[int(key)] = value
            section = "answers"
            continue

        if line.startswith("GLOSSES:"):
            if section != "answers" or glosses is not None:
                raise PracticeFileError(f"linha {line_number}: GLOSSES: repetido ou antes de ANSWERS:")
            glosses = _read_glosses(line[len("GLOSSES:"):], line_number)
            section = "glosses"
            continue

        if section != "questions":
            raise PracticeFileError(f"linha {line_number}: linha inesperada: {line!r}")

        match = NUMBERED_LINE.match(line)
        if match:
            if questions and (questions[-1]["options"] is None or questions[-1]["clue"] is None):
                raise PracticeFileError(f"linha {line_number}: a pergunta {questions[-1]['number']} não tem opções ou CLUE:")
            number, stem = int(match.group(1)), match.group(2).strip()
            if number != len(questions) + 1:
                raise PracticeFileError(f"linha {line_number}: pergunta {number} fora de sequência (esperava {len(questions) + 1})")
            question: dict = {"number": number}
            if stem:
                question["stem"] = stem
                check_question_text(question, line_number)
            else:
                question["dialogue"] = []
            question.update({"options": None, "answer": None, "clue": None})
            questions.append(question)
            continue

        if not questions:
            raise PracticeFileError(f"linha {line_number}: linha antes da primeira pergunta: {line!r}")
        current = questions[-1]

        if line.startswith("CLUE:"):
            clue = line[len("CLUE:"):].strip()
            if current["options"] is None or current["clue"] is not None or not clue:
                raise PracticeFileError(f"linha {line_number}: CLUE: vazio, repetido ou antes das opções na pergunta {current['number']}")
            current["clue"] = clue
            continue


        if current["options"] is not None:
            raise PracticeFileError(f"linha {line_number}: linha inesperada na pergunta {current['number']}: {line!r}")
        dialogue_match = _dialogue_line(line)
        if dialogue_match and "dialogue" in current:
            speech = dialogue_match.group(2).strip()
            if not speech:
                raise PracticeFileError(f"linha {line_number}: linha de diálogo sem texto na pergunta {current['number']}")
            current["dialogue"].append({"speaker": dialogue_match.group(1), "text": speech})
            continue
        if "dialogue" in current:
            check_question_text(current, line_number)
        current["options"] = _read_options(line, line_number, f"a pergunta {current['number']}")

    if section in (None, "example") or not questions:
        raise PracticeFileError("sem QUESTIONS: ou sem perguntas")
    last = questions[-1]
    if last["options"] is None or last["clue"] is None:
        raise PracticeFileError(f"a pergunta {last['number']} não tem opções ou CLUE:")
    if answers is None:
        raise PracticeFileError("falta ANSWERS:")

    items = ([example] if example else []) + questions
    numbers = {question["number"] for question in questions} | ({0} if example else set())
    unknown = sorted(set(answers) - numbers)
    if unknown:
        raise PracticeFileError(f"ANSWERS: refere perguntas que não existem: {unknown}")
    used_words: set[str] = set()
    for item in items:
        number = item.get("number", 0)
        label = "do EXAMPLE:" if number == 0 else f"da pergunta {number}"
        answer = answers.get(number)
        if answer is None:
            raise PracticeFileError(f"falta a resposta {label} em ANSWERS:")
        if answer not in item["options"]:
            raise PracticeFileError(f"a resposta {label} ({answer}) não é uma das suas opções")
        item["answer"] = answer
        used_words.update(item["options"].values())

    if glosses is not None:
        missing = sorted(used_words - set(glosses))
        if missing:
            raise PracticeFileError(f"opções sem definição em GLOSSES: {missing}")
        extra = sorted(set(glosses) - used_words)
        if extra:
            raise PracticeFileError(f"definições em GLOSSES: que não são opções: {extra}")

    return {
        "topic": header["TOPIC"],
        "instructions": header["INSTRUCTIONS"],
        "example": example,
        "questions": questions,
        "glosses": glosses,
    }


# Nome de ficheiro de imagem aceite numa linha IMAGE:, sem caminho.
IMAGE_FILE = re.compile(r"^[\w.-]+\.(png|jpe?g|webp)$", re.IGNORECASE)


def _read_image(line: str, line_number: int) -> tuple[str, str]:
    """
    Ficheiro e texto alternativo de uma linha IMAGE: ("IMAGE: foto.png | Two
    people: …"). A imagem fica na pasta do exercício; o texto alternativo é
    obrigatório (leitor de ecrã).
    """
    file_name, _, alt = line[len("IMAGE:"):].partition("|")
    file_name, alt = file_name.strip(), alt.strip()
    if not IMAGE_FILE.match(file_name):
        raise PracticeFileError(f"linha {line_number}: IMAGE: tem de ser um ficheiro .png, .jpg ou .webp (sem pastas)")
    if not alt:
        raise PracticeFileError(f"linha {line_number}: IMAGE: sem texto alternativo (\"IMAGE: ficheiro | descrição\")")
    return file_name, alt


def _read_bubble(line: str, line_number: int) -> str:
    """Texto de uma linha BUBBLE: (a fala de um balão do livro), sem lacunas."""
    bubble = line[len("BUBBLE:"):].strip()
    if not bubble:
        raise PracticeFileError(f"linha {line_number}: BUBBLE: vazio")
    if "[[" in bubble:
        raise PracticeFileError(f"linha {line_number}: BUBBLE: não pode ter lacunas")
    return bubble


def _hint_matches(hint: str, answer: str) -> bool:
    """
    As letras de HINT: (\"b…t\", \"w…l-k…n\") são as da resposta, pela ordem, com
    \"…\" no lugar de uma ou mais letras em falta: o primeiro pedaço começa a
    resposta, o último acaba-a e os do meio aparecem por ordem entre eles. Sem
    contar maiúsculas. Uma pista sem \"…\" (a palavra inteira) não serve.
    """
    pieces = hint.lower().split("\u2026")
    word = answer.lower()
    if len(pieces) < 2 or not word.startswith(pieces[0]) or not word.endswith(pieces[-1]):
        return False
    position = len(pieces[0])
    end = len(word) - len(pieces[-1])
    for piece in pieces[1:-1]:
        found = word.find(piece, position + 1, end)
        if not piece or found < 0:
            return False
        position = found + len(piece)
    # Cada "…" esconde pelo menos uma letra.
    return end - position >= 1 and len(word) > sum(len(piece) for piece in pieces)


def _parse_gap_word_box(text: str) -> dict:
    """
    Frases com uma lacuna cada, a completar com as palavras de uma caixa. Cada
    palavra da caixa é a resposta de exactamente um item (o exemplo incluído).

    Formato (depois do cabeçalho):

        BOX: boring | all right | awful | amazing | ...
        EXTRA: amazing

        EXAMPLE: I'm not interested in football. It's so [[0]].

        QUESTIONS:
        1: Thanks for the chocolates. They were [[1]]!
        CLUE: The sentence is about chocolates, so the word must describe how food tastes.

        4:
        A: How was the restaurant?
        B: Oh, it was [[4]]. There are better Italian restaurants in my town.
        CLUE: ...

        ANSWERS: 0=boring | 1=delicious | ...
        GLOSSES: boring=not interesting | ...

    Regras:
    - BOX: logo a seguir ao cabeçalho, com 2 ou mais palavras sem repetidos; as
      palavras não podem conter "=";
    - EXTRA: opcional, logo depois de BOX:, com as palavras da caixa que não são
      resposta de nenhum item (o livro dá uma a mais de propósito). Não vai para
      o conteúdo: o aluno vê a caixa inteira e não sabe qual sobra;
    - EXAMPLE: opcional, entre BOX: e QUESTIONS:, com exactamente uma lacuna
      [[0]]; é mostrado resolvido e não conta como pergunta;
    - perguntas numeradas a partir de 1, sem saltos. Uma pergunta é uma frase
      ("N: texto") ou um diálogo ("N:" sem texto, seguido de 2 ou mais linhas
      "<FALANTE>: texto", com o falante numa letra maiúscula ou num nome em
      maiúsculas). Cada pergunta tem
      exactamente uma lacuna [[N]], na frase ou numa das linhas do diálogo;
    - um item do livro com duas lacunas escreve-se com a segunda como
      continuação: a frase ou o diálogo da pergunta N leva [[N]] e [[N+1]], e a
      pergunta N+1 é só "N+1:" seguido da CLUE: (fica com part_of = N);
    - BUBBLE: opcional, logo a seguir à frase de uma pergunta ou do EXAMPLE:,
      com o que a pessoa diz num balão de fala do livro (a foto não entra). É
      mostrado num balão por cima da frase e só existe em perguntas com frase;
    - IMAGE: opcional, logo a seguir à frase de uma pergunta ("IMAGE: ficheiro.png |
      texto alternativo"): uma fotografia do livro mostrada por cima dessa
      pergunta (e das seguintes, até à próxima IMAGE:), por exemplo uma linha
      de fotografias com duas pessoas. Não se junta com BUBBLE:;
    - HINT: opcional, antes da CLUE:, com as letras que o livro imprime à
      volta da lacuna e "…" no lugar das que faltam ("b…t", "w…l-k…n").
      O ecrã mostra-as dentro da lacuna vazia; as letras têm de bater com a
      resposta (sem contar maiúsculas) e têm de faltar letras. Vale também
      para as continuações ("N+1:", HINT:, CLUE:);
    - a seguir à frase ou ao diálogo, CLUE: com a pista;
    - ANSWERS: uma resposta por pergunta e, havendo exemplo, a resposta 0;
      cada resposta é uma palavra da caixa e cada palavra da caixa que não está
      em EXTRA: é usada uma única vez;
    - GLOSSES: opcional (obrigatório em my_vocabulary, ver
      GLOSSES_REQUIRED_SKILLS); uma definição por palavra da caixa e só para
      elas; a definição não contém a própria palavra.

    Um texto ou diálogo do livro com as lacunas no sítio ("Complete the text")
    escreve-se com TEXT: em vez de EXAMPLE: e das frases das perguntas:

        BOX: clearly | apparently | simply | ...

        TEXT:
        Whether you are a student ... an engineer or [[0]] a tourist, English has become a(n) [[1]] important skill ...

        QUESTIONS:
        1:
        CLUE: ...

        ANSWERS: 0=simply | 1=extremely | ...

    - TEXT: logo a seguir a BOX: (ou a EXTRA:), com uma linha por parágrafo ou
      por fala ("<FALANTE>: texto", como no gap_verb_form; sem misturar linhas
      com e sem falante). As lacunas [[N]] aparecem por ordem, a começar em 0
      (o exemplo, mostrado resolvido no sítio e riscado na caixa) ou em 1, sem
      saltos nem repetidas, uma por pergunta;
    - com TEXT:, não há EXAMPLE: nem BUBBLE:, e cada pergunta é só "N:" sem
      texto, com HINT: opcional e CLUE:.

    Returns:
        content = {"topic", "instructions", "box": [palavra],
                   "lines": [{"speaker", "text"}] (só com TEXT:),
                   "example": {"stem", "answer", "bubble"?} | {"answer"} (com TEXT:) | None,
                   "questions": [{"number", "stem" | "dialogue": [{"speaker", "text"}] | "part_of",
                                  "bubble"?, "image"?, "image_alt"?, "hint"?, "answer", "clue"}],
                   "glosses": {palavra: definição} | None}

    Raises:
        PracticeFileError: qualquer desvio a estas regras.
    """
    lines = _split_lines(text)
    header, index = _read_header(lines)

    box: list[str] | None = None
    extra: list[str] | None = None
    example: dict | None = None
    questions: list[dict] = []
    answers: dict[int, str] | None = None
    glosses: dict[str, str] | None = None
    section: str | None = None
    # Linhas do TEXT: (texto ou diálogo com as lacunas no sítio); None sem TEXT:.
    text_lines: list[dict] | None = None

    def finish_question(question: dict, line_number: int | None) -> None:
        """
        Confirma que a pergunta tem frase, diálogo ou é a continuação da
        anterior, e que tem CLUE. As lacunas confirmam-se no fim, por item.
        """
        where = f"linha {line_number}: " if line_number else ""
        if text_lines is not None:
            if question["clue"] is None:
                raise PracticeFileError(f"{where}a pergunta {question['number']} não tem CLUE:")
            return
        if question.get("dialogue") == [] and question["clue"] is not None and len(questions) > 1:
            # "N:" sem texto e logo CLUE: a lacuna está na frase ou no diálogo
            # do item anterior (um item do livro com duas lacunas).
            del question["dialogue"]
            previous = questions[-2]
            question["part_of"] = previous.get("part_of", previous["number"])
        if "dialogue" in question and len(question["dialogue"]) < 2:
            raise PracticeFileError(f"{where}o diálogo da pergunta {question['number']} precisa de 2 ou mais linhas")
        if question["clue"] is None:
            raise PracticeFileError(f"{where}a pergunta {question['number']} não tem CLUE:")

    def check_item_gaps(owner: dict) -> None:
        """Um item tem a lacuna da sua pergunta e as das continuações, por ordem."""
        texts = [owner["stem"]] if "stem" in owner else [entry["text"] for entry in owner["dialogue"]]
        gaps = [int(gap) for text_part in texts for gap in GAP_MARKER.findall(text_part)]
        expected = [owner["number"]] + [q["number"] for q in questions if q.get("part_of") == owner["number"]]
        if gaps != expected:
            listed = " ".join(f"[[{number}]]" for number in expected)
            raise PracticeFileError(f"a pergunta {owner['number']} tem de ter exactamente as lacunas {listed}, por esta ordem")

    for position in range(index, len(lines)):
        line = lines[position].strip()
        line_number = position + 1
        if not line:
            continue

        if line.startswith("BOX:"):
            if section is not None:
                raise PracticeFileError(f"linha {line_number}: BOX: repetido ou fora de ordem")
            box = [word.strip() for word in line[len("BOX:"):].split("|")]
            if len(box) < 2 or any(not word or "=" in word for word in box):
                raise PracticeFileError(f"linha {line_number}: BOX: precisa de 2 ou mais palavras, sem vazios nem '='")
            if len(set(box)) != len(box):
                raise PracticeFileError(f"linha {line_number}: palavras repetidas em BOX:")
            section = "box"
            continue

        if section is None and not line.startswith("BOX:"):
            raise PracticeFileError(f"linha {line_number}: falta BOX: logo a seguir ao cabeçalho")

        if line.startswith("EXTRA:"):
            if section != "box" or extra is not None:
                raise PracticeFileError(f"linha {line_number}: EXTRA: repetido ou fora do sítio (logo depois de BOX:)")
            extra = [word.strip() for word in line[len("EXTRA:"):].split("|")]
            if not extra or any(not word for word in extra):
                raise PracticeFileError(f"linha {line_number}: EXTRA: precisa de uma ou mais palavras, sem vazios")
            if len(set(extra)) != len(extra):
                raise PracticeFileError(f"linha {line_number}: palavras repetidas em EXTRA:")
            outside = sorted(set(extra) - set(box or []))
            if outside:
                raise PracticeFileError(f"linha {line_number}: palavras de EXTRA: que não estão em BOX: {outside}")
            if len(extra) >= len(box or []):
                raise PracticeFileError(f"linha {line_number}: EXTRA: não pode levar todas as palavras de BOX:")
            continue

        if line == "TEXT:":
            if section != "box" or text_lines is not None:
                raise PracticeFileError(f"linha {line_number}: TEXT: repetido ou fora do sítio (logo a seguir a BOX:), ou junto com EXAMPLE:")
            text_lines = []
            section = "text"
            continue

        if section == "text" and line != "QUESTIONS:":
            if line.startswith(("EXAMPLE:", "BUBBLE:")):
                raise PracticeFileError(f"linha {line_number}: com TEXT:, o exemplo é a lacuna [[0]] do texto (sem EXAMPLE: nem BUBBLE:)")
            if NUMBERED_LINE.match(line):
                raise PracticeFileError(f"linha {line_number}: falta QUESTIONS: antes da primeira pergunta")
            text_lines.append(_read_text_line(line, line_number, text_lines))
            continue

        if line.startswith("EXAMPLE:"):
            if section != "box":
                raise PracticeFileError(f"linha {line_number}: EXAMPLE: repetido ou fora do sítio (entre BOX: e QUESTIONS:)")
            stem = line[len("EXAMPLE:"):].strip()
            if GAP_MARKER.findall(stem) != ["0"]:
                raise PracticeFileError(f"linha {line_number}: EXAMPLE: tem de ter exactamente uma lacuna [[0]]")
            example = {"stem": stem, "answer": None}
            section = "example"
            continue

        if line.startswith("BUBBLE:") and section == "example":
            if "bubble" in example:
                raise PracticeFileError(f"linha {line_number}: BUBBLE: repetido no EXAMPLE:")
            example["bubble"] = _read_bubble(line, line_number)
            continue

        if line == "QUESTIONS:":
            if section not in ("box", "example", "text"):
                raise PracticeFileError(f"linha {line_number}: QUESTIONS: repetido ou antes de BOX:")
            if section == "text" and not text_lines:
                raise PracticeFileError(f"linha {line_number}: TEXT: vazio")
            section = "questions"
            continue

        if line.startswith("ANSWERS:"):
            if section != "questions" or answers is not None:
                raise PracticeFileError(f"linha {line_number}: ANSWERS: repetido ou antes de QUESTIONS:")
            if questions:
                finish_question(questions[-1], line_number)
            answers = {}
            for key, value in _split_pairs(line[len("ANSWERS:"):], line_number):
                if not key.isdigit() or int(key) in answers:
                    raise PracticeFileError(f"linha {line_number}: número de pergunta inválido ou repetido em ANSWERS: {key!r}")
                answers[int(key)] = value
            section = "answers"
            continue

        if line.startswith("GLOSSES:"):
            if section != "answers" or glosses is not None:
                raise PracticeFileError(f"linha {line_number}: GLOSSES: repetido ou antes de ANSWERS:")
            glosses = _read_glosses(line[len("GLOSSES:"):], line_number)
            section = "glosses"
            continue

        if section in ("box", "example") and NUMBERED_LINE.match(line):
            raise PracticeFileError(f"linha {line_number}: falta QUESTIONS: antes da primeira pergunta")
        if section != "questions":
            raise PracticeFileError(f"linha {line_number}: linha inesperada: {line!r}")

        match = NUMBERED_LINE.match(line)
        if match:
            if questions:
                finish_question(questions[-1], line_number)
            number, stem = int(match.group(1)), match.group(2).strip()
            if number != len(questions) + 1:
                raise PracticeFileError(f"linha {line_number}: pergunta {number} fora de sequência (esperava {len(questions) + 1})")
            question: dict = {"number": number}
            if text_lines is not None:
                if stem:
                    raise PracticeFileError(f"linha {line_number}: com TEXT:, a pergunta {number} não leva texto (a lacuna está no TEXT:)")
            elif stem:
                question["stem"] = stem
            else:
                question["dialogue"] = []
            question.update({"answer": None, "clue": None})
            questions.append(question)
            continue

        if not questions:
            raise PracticeFileError(f"linha {line_number}: linha antes da primeira pergunta: {line!r}")
        current = questions[-1]

        if line.startswith("CLUE:"):
            clue = line[len("CLUE:"):].strip()
            if current["clue"] is not None or not clue:
                raise PracticeFileError(f"linha {line_number}: CLUE: vazio ou repetido na pergunta {current['number']}")
            current["clue"] = clue
            continue

        if line.startswith("IMAGE:"):
            if "stem" not in current or "image" in current or current["clue"] is not None or "bubble" in current:
                raise PracticeFileError(
                    f"linha {line_number}: IMAGE: só logo a seguir à frase de uma pergunta, uma vez "
                    f"(pergunta {current['number']})"
                )
            current["image"], current["image_alt"] = _read_image(line, line_number)
            continue

        if line.startswith("BUBBLE:"):
            if "stem" not in current or "bubble" in current or current["clue"] is not None:
                raise PracticeFileError(
                    f"linha {line_number}: BUBBLE: só logo a seguir à frase de uma pergunta, uma vez "
                    f"(pergunta {current['number']})"
                )
            current["bubble"] = _read_bubble(line, line_number)
            continue

        if line.startswith("HINT:"):
            if "hint" in current or current["clue"] is not None:
                raise PracticeFileError(f"linha {line_number}: HINT: repetido ou depois da CLUE: na pergunta {current['number']}")
            current["hint"] = line[len("HINT:"):].strip()
            if not current["hint"]:
                raise PracticeFileError(f"linha {line_number}: HINT: vazio na pergunta {current['number']}")
            continue

        dialogue_match = _dialogue_line(line)
        if dialogue_match and "dialogue" in current and current["clue"] is None:
            speaker, speech = dialogue_match.group(1), dialogue_match.group(2).strip()
            if not speech:
                raise PracticeFileError(f"linha {line_number}: linha de diálogo sem texto na pergunta {current['number']}")
            current["dialogue"].append({"speaker": speaker, "text": speech})
            continue

        raise PracticeFileError(f"linha {line_number}: linha inesperada na pergunta {current['number']}: {line!r}")

    if box is None:
        raise PracticeFileError("falta BOX:")
    if section in ("box", "example", "text") or not questions:
        raise PracticeFileError("sem QUESTIONS: ou sem perguntas")
    if text_lines is not None:
        gaps = [int(gap) for entry in text_lines for gap in GAP_MARKER.findall(entry["text"])]
        has_example = bool(gaps) and gaps[0] == 0
        expected_gaps = list(range(0 if has_example else 1, len(questions) + 1))
        if gaps != expected_gaps:
            raise PracticeFileError(
                f"as lacunas do TEXT: têm de ser {expected_gaps} por esta ordem "
                f"(uma por pergunta, mais [[0]] se houver exemplo); encontrei {gaps}"
            )
        if has_example:
            example = {"answer": None}
    else:
        for question in questions:
            if "part_of" not in question:
                check_item_gaps(question)
    if answers is None:
        raise PracticeFileError("falta ANSWERS:")

    expected = {question["number"] for question in questions} | ({0} if example else set())
    unknown = sorted(set(answers) - expected)
    if unknown:
        raise PracticeFileError(f"ANSWERS: refere perguntas que não existem: {unknown}")
    missing_answers = sorted(expected - set(answers))
    if missing_answers:
        raise PracticeFileError(f"faltam respostas em ANSWERS: {missing_answers}")
    outside_box = sorted({answer for answer in answers.values() if answer not in box})
    if outside_box:
        raise PracticeFileError(f"respostas que não estão em BOX: {outside_box}")
    used_extra = sorted(set(extra or []) & set(answers.values()))
    if used_extra:
        raise PracticeFileError(f"palavras de EXTRA: usadas como resposta: {used_extra}")
    if sorted(answers.values()) != sorted(word for word in box if word not in (extra or [])):
        raise PracticeFileError(
            "cada palavra de BOX: que não está em EXTRA: tem de ser a resposta de exactamente um item"
        )

    if example:
        example["answer"] = answers[0]
    for question in questions:
        question["answer"] = answers[question["number"]]
        if "hint" in question and not _hint_matches(question["hint"], question["answer"]):
            raise PracticeFileError(
                f"HINT: da pergunta {question['number']} ({question['hint']!r}) não bate com a resposta "
                f"{question['answer']!r} (letras à volta de \"…\", e pelo menos uma letra em falta)"
            )

    if glosses is not None:
        missing = sorted(set(box) - set(glosses))
        if missing:
            raise PracticeFileError(f"palavras da caixa sem definição em GLOSSES: {missing}")
        extra = sorted(set(glosses) - set(box))
        if extra:
            raise PracticeFileError(f"definições em GLOSSES: que não estão em BOX: {extra}")

    content = {
        "topic": header["TOPIC"],
        "instructions": header["INSTRUCTIONS"],
        "box": box,
        "example": example,
        "questions": questions,
        "glosses": glosses,
    }
    if text_lines is not None:
        content["lines"] = text_lines
    return content


def _parse_gap_verb_box(text: str) -> dict:
    """
    Frases (ou diálogos) com lacunas a preencher por escrito com a forma certa
    de um verbo de uma caixa. Cada verbo da caixa é pedido por exactamente um
    item (o exemplo incluído); um item pode ter duas lacunas quando a forma
    verbal se parte ("[[1]] you ever [[2]] anybody famous?").

    Formato (depois do cabeçalho):

        BOX: come | do | not finish | get | not have | meet | work | write

        EXAMPLE: John [[0]] in a small marketing agency at the moment.

        ITEMS:
        1: [[1]] you ever [[2]] anybody famous?
        2:
        A: What [[3]] you [[4]]?
        B: I'm a student.
        3: Shakespeare [[5]] plays and poetry, and thousands of words come from them.

        QUESTIONS:
        1:
        CLUE: "ever" asks about experience at any time up to now.

        2:
        CLUE: After the auxiliary, the present perfect uses the past participle.

        ANSWERS: 0=is working | 1=Have | 2=met | 3=do | 4=do | 5=wrote
        ACCEPTED: 5=did write
        VERBS: 0=work | 1=meet | 2=do | 3=write

    Regras:
    - BOX: logo a seguir ao cabeçalho, com 2 ou mais verbos, sem vazios, sem
      "=" e sem repetidos;
    - EXAMPLE: opcional, entre BOX: e ITEMS:, com exactamente uma lacuna [[0]];
      é mostrado resolvido e não conta como pergunta;
    - ITEMS: itens numerados a partir de 1, sem saltos. Um item é uma frase
      ("N: texto") ou um diálogo ("N:" sem texto, seguido de 2 ou mais linhas
      "<FALANTE>: texto", letra ou nome em maiúsculas). Cada item tem uma ou
      duas lacunas;
    - as lacunas são numeradas pela ordem em que aparecem: [[0]] no exemplo,
      quando existe, e depois 1, 2, 3, …, sem saltos nem repetidas;
    - QUESTIONS: uma pergunta por lacuna a partir de 1, com "N:" sem texto
      seguido de CLUE: (a lacuna está no item, como no gap_verb_form);
    - ANSWERS: a resposta escrita de cada lacuna, exemplo incluído, sem "[[" e
      sem parênteses;
    - ACCEPTED: opcional, depois de ANSWERS:, com outras formas correctas
      ("N=resposta"); o número pode repetir-se, não pode ser o exemplo e
      nenhuma alternativa repete a resposta nem outra do mesmo item
      (comparação de _normalize_typed_answer);
    - VERBS: o verbo da caixa que cada item pede (0 é o exemplo, quando existe);
      cada verbo da caixa é pedido por exactamente um item.

    Returns:
        content = {"topic", "instructions", "box": [verbo],
                   "example": {"stem", "answer", "box_verb"} | None,
                   "items": [{"number", "stem" | "dialogue": [{"speaker", "text"}],
                              "gaps": [número de lacuna]}],
                   "questions": [{"number", "answer", "accepted", "clue"}],
                   "item_verbs": {"<número do item>": verbo}}

        `item_verbs` serve a correcção: diz que verbo da caixa cada item pede.
        É escondido do browser até ao fim do exercício (HIDDEN_CONTENT_KEYS em
        selectors/practice/practice_bank.py), senão daria a resposta. O verbo
        do exemplo fica em `example.box_verb`, que é mostrado de início.

    Raises:
        PracticeFileError: qualquer desvio a estas regras.
    """
    lines = _split_lines(text)
    header, index = _read_header(lines)

    box: list[str] | None = None
    example: dict | None = None
    items: list[dict] = []
    gap_order: list[int] = []
    questions: list[dict] = []
    answers: dict[int, str] | None = None
    accepted: dict[int, list[str]] | None = None
    item_verbs: dict[int, str] | None = None
    section: str | None = None

    def finish_item(item: dict, line_number: int | None) -> None:
        """Confirma que o item tem frase ou diálogo completo e uma ou duas lacunas."""
        where = f"linha {line_number}: " if line_number else ""
        if "dialogue" in item and len(item["dialogue"]) < 2:
            raise PracticeFileError(f"{where}o diálogo do item {item['number']} precisa de 2 ou mais linhas")
        if not 1 <= len(item["gaps"]) <= 2:
            raise PracticeFileError(f"{where}o item {item['number']} tem de ter uma ou duas lacunas")

    def read_gaps(item: dict, item_text: str, line_number: int) -> None:
        """Junta ao item as lacunas do texto, pela ordem, e valida a numeração."""
        if item_text.count("[[") != len(GAP_MARKER.findall(item_text)):
            raise PracticeFileError(f"linha {line_number}: lacuna mal escrita (use [[N]]): {item_text!r}")
        for number in (int(gap) for gap in GAP_MARKER.findall(item_text)):
            if number != len(gap_order) + (0 if example else 1):
                raise PracticeFileError(
                    f"linha {line_number}: lacuna [[{number}]] fora de sequência "
                    f"(esperava [[{len(gap_order) + (0 if example else 1)}]])"
                )
            gap_order.append(number)
            item["gaps"].append(number)

    for position in range(index, len(lines)):
        line = lines[position].strip()
        line_number = position + 1
        if not line:
            continue

        if line.startswith("BOX:"):
            if section is not None:
                raise PracticeFileError(f"linha {line_number}: BOX: repetido ou fora de ordem")
            box = [word.strip() for word in line[len("BOX:"):].split("|")]
            if len(box) < 2 or any(not word or "=" in word for word in box):
                raise PracticeFileError(f"linha {line_number}: BOX: precisa de 2 ou mais verbos, sem vazios nem '='")
            if len(set(box)) != len(box):
                raise PracticeFileError(f"linha {line_number}: verbos repetidos em BOX:")
            section = "box"
            continue

        if section is None:
            raise PracticeFileError(f"linha {line_number}: falta BOX: logo a seguir ao cabeçalho")

        if line.startswith("EXAMPLE:"):
            if section != "box":
                raise PracticeFileError(f"linha {line_number}: EXAMPLE: repetido ou fora do sítio (entre BOX: e ITEMS:)")
            stem = line[len("EXAMPLE:"):].strip()
            if GAP_MARKER.findall(stem) != ["0"]:
                raise PracticeFileError(f"linha {line_number}: EXAMPLE: tem de ter exactamente uma lacuna [[0]]")
            example = {"stem": stem, "answer": None, "box_verb": None}
            gap_order.append(0)
            section = "example"
            continue

        if line == "ITEMS:":
            if section not in ("box", "example"):
                raise PracticeFileError(f"linha {line_number}: ITEMS: repetido ou antes de BOX:")
            section = "items"
            continue

        if line == "QUESTIONS:":
            if section != "items" or not items:
                raise PracticeFileError(f"linha {line_number}: QUESTIONS: repetido, antes de ITEMS: ou sem itens")
            finish_item(items[-1], line_number)
            section = "questions"
            continue

        if line.startswith("ANSWERS:"):
            if section != "questions" or answers is not None:
                raise PracticeFileError(f"linha {line_number}: ANSWERS: repetido ou antes de QUESTIONS:")
            if questions and questions[-1]["clue"] is None:
                raise PracticeFileError(f"linha {line_number}: a pergunta {questions[-1]['number']} não tem CLUE:")
            answers = {}
            for key, value in _split_pairs(line[len("ANSWERS:"):], line_number):
                if not key.isdigit() or int(key) in answers:
                    raise PracticeFileError(f"linha {line_number}: número de lacuna inválido ou repetido em ANSWERS: {key!r}")
                answers[int(key)] = value
            section = "answers"
            continue

        if line.startswith("ACCEPTED:"):
            if section != "answers":
                raise PracticeFileError(f"linha {line_number}: ACCEPTED: repetido ou fora do sítio (depois de ANSWERS:)")
            accepted = {}
            for key, value in _split_pairs(line[len("ACCEPTED:"):], line_number):
                if not key.isdigit():
                    raise PracticeFileError(f"linha {line_number}: número de lacuna inválido em ACCEPTED: {key!r}")
                accepted.setdefault(int(key), []).append(value)
            section = "accepted"
            continue

        if line.startswith("VERBS:"):
            if section not in ("answers", "accepted") or item_verbs is not None:
                raise PracticeFileError(f"linha {line_number}: VERBS: repetido ou antes de ANSWERS:")
            item_verbs = {}
            for key, value in _split_pairs(line[len("VERBS:"):], line_number):
                if not key.isdigit() or int(key) in item_verbs:
                    raise PracticeFileError(f"linha {line_number}: número de item inválido ou repetido em VERBS: {key!r}")
                item_verbs[int(key)] = value
            section = "verbs"
            continue

        if section == "items":
            match = NUMBERED_LINE.match(line)
            if match:
                if items:
                    finish_item(items[-1], line_number)
                number, stem = int(match.group(1)), match.group(2).strip()
                if number != len(items) + 1:
                    raise PracticeFileError(f"linha {line_number}: item {number} fora de sequência (esperava {len(items) + 1})")
                item: dict = {"number": number, "gaps": []}
                if stem:
                    item["stem"] = stem
                    read_gaps(item, stem, line_number)
                else:
                    item["dialogue"] = []
                items.append(item)
                continue

            if not items:
                raise PracticeFileError(f"linha {line_number}: linha antes do primeiro item: {line!r}")
            current_item = items[-1]
            dialogue_match = _dialogue_line(line)
            if dialogue_match and "dialogue" in current_item:
                speaker, speech = dialogue_match.group(1), dialogue_match.group(2).strip()
                if not speech:
                    raise PracticeFileError(f"linha {line_number}: linha de diálogo sem texto no item {current_item['number']}")
                current_item["dialogue"].append({"speaker": speaker, "text": speech})
                read_gaps(current_item, speech, line_number)
                continue
            raise PracticeFileError(f"linha {line_number}: linha inesperada no item {current_item['number']}: {line!r}")

        if section != "questions":
            raise PracticeFileError(f"linha {line_number}: linha inesperada: {line!r}")

        match = NUMBERED_LINE.match(line)
        if match:
            if questions and questions[-1]["clue"] is None:
                raise PracticeFileError(f"linha {line_number}: a pergunta {questions[-1]['number']} não tem CLUE:")
            number = int(match.group(1))
            if number != len(questions) + 1:
                raise PracticeFileError(f"linha {line_number}: pergunta {number} fora de sequência (esperava {len(questions) + 1})")
            if match.group(2).strip():
                raise PracticeFileError(f"linha {line_number}: a pergunta {number} não leva texto (a lacuna está no ITEMS:)")
            questions.append({"number": number, "answer": None, "accepted": [], "clue": None})
            continue

        if not questions:
            raise PracticeFileError(f"linha {line_number}: linha antes da primeira pergunta: {line!r}")
        current = questions[-1]
        if not line.startswith("CLUE:"):
            raise PracticeFileError(f"linha {line_number}: linha inesperada na pergunta {current['number']}: {line!r}")
        clue = line[len("CLUE:"):].strip()
        if current["clue"] is not None or not clue:
            raise PracticeFileError(f"linha {line_number}: CLUE: vazio ou repetido na pergunta {current['number']}")
        current["clue"] = clue

    if box is None:
        raise PracticeFileError("falta BOX:")
    if not items:
        raise PracticeFileError("sem ITEMS: ou sem itens")
    if not questions:
        raise PracticeFileError("sem QUESTIONS: ou sem perguntas")
    if questions[-1]["clue"] is None:
        raise PracticeFileError(f"a pergunta {questions[-1]['number']} não tem CLUE:")
    if answers is None:
        raise PracticeFileError("falta ANSWERS:")
    if item_verbs is None:
        raise PracticeFileError("falta VERBS:")

    expected_gaps = list(range(0 if example else 1, len(questions) + 1))
    if gap_order != expected_gaps:
        raise PracticeFileError(
            f"as lacunas dos itens têm de ser {expected_gaps} por esta ordem "
            f"(uma por pergunta, mais [[0]] se houver exemplo); encontrei {gap_order}"
        )
    unknown = sorted(set(answers) - set(expected_gaps))
    if unknown:
        raise PracticeFileError(f"ANSWERS: refere lacunas que não existem: {unknown}")
    missing_answers = sorted(set(expected_gaps) - set(answers))
    if missing_answers:
        raise PracticeFileError(f"faltam respostas em ANSWERS: {missing_answers}")
    unknown_accepted = sorted(set(accepted or {}) - {question["number"] for question in questions})
    if unknown_accepted:
        raise PracticeFileError(f"ACCEPTED: refere perguntas que não existem: {unknown_accepted}")

    expected_items = {item["number"] for item in items} | ({0} if example else set())
    unknown_verbs = sorted(set(item_verbs) - expected_items)
    if unknown_verbs:
        raise PracticeFileError(f"VERBS: refere itens que não existem: {unknown_verbs}")
    missing_verbs = sorted(expected_items - set(item_verbs))
    if missing_verbs:
        raise PracticeFileError(f"faltam itens em VERBS: {missing_verbs}")
    outside_box = sorted({verb for verb in item_verbs.values() if verb not in box})
    if outside_box:
        raise PracticeFileError(f"verbos de VERBS: que não estão em BOX: {outside_box}")
    if sorted(item_verbs.values()) != sorted(box):
        raise PracticeFileError("cada verbo de BOX: tem de ser pedido por exactamente um item")

    for number, answer in answers.items():
        label = "do exemplo" if number == 0 else f"da pergunta {number}"
        for value in [answer, *(accepted or {}).get(number, [])]:
            if "[[" in value or "(" in value or ")" in value:
                raise PracticeFileError(f"resposta {label} com '[[' ou parênteses: {value!r}")

    if example:
        example["answer"] = answers[0]
        example["box_verb"] = item_verbs[0]
    for question in questions:
        number = question["number"]
        question["answer"] = answers[number]
        seen = {_normalize_typed_answer(answers[number])}
        for alternative in (accepted or {}).get(number, []):
            if _normalize_typed_answer(alternative) in seen:
                raise PracticeFileError(f"alternativa repetida em ACCEPTED: da pergunta {number}: {alternative!r}")
            seen.add(_normalize_typed_answer(alternative))
            question["accepted"].append(alternative)

    return {
        "topic": header["TOPIC"],
        "instructions": header["INSTRUCTIONS"],
        "box": box,
        "example": example,
        "items": items,
        "questions": questions,
        "item_verbs": {str(number): verb for number, verb in item_verbs.items() if number != 0},
    }


def _read_word_order_item(raw: str, line_number: int, item: str) -> dict:
    """
    Lê os blocos de palavras de um item de word_order: "you / Sarah's friend / are ?".

    A pontuação final (?, . ou !) vem separada por um espaço e fica fora dos
    blocos.

    Returns:
        {"words": [bloco], "punctuation": str}

    Raises:
        PracticeFileError: sem pontuação final, menos de 2 blocos, blocos
        vazios ou repetidos.
    """
    raw = raw.strip()
    if len(raw) < 2 or raw[-1] not in "?.!" or raw[-2] != " ":
        raise PracticeFileError(f"linha {line_number}: {item} tem de acabar com ' ?', ' .' ou ' !'")
    words = [word.strip() for word in raw[:-2].split("/")]
    if len(words) < 2 or any(not word for word in words):
        raise PracticeFileError(f"linha {line_number}: {item} precisa de 2 ou mais blocos separados por '/', sem vazios")
    if len(set(words)) != len(words):
        raise PracticeFileError(f"linha {line_number}: blocos repetidos ({item})")
    return {"words": words, "punctuation": raw[-1]}


def _is_word_order_answer(words: list[str], punctuation: str, answer: str) -> bool:
    """
    Indica se `answer` é a frase formada por todos os blocos numa ordem, separados
    por um espaço e seguidos da pontuação. A primeira letra não distingue
    maiúsculas de minúsculas.
    """
    if not answer.endswith(punctuation):
        return False
    body = answer[: -len(punctuation)]

    def fold(sentence: str) -> str:
        """A frase com a primeira letra em minúscula, para comparar sem olhar à capitalização."""
        return sentence[:1].lower() + sentence[1:]

    target = fold(body)

    def search(built: str, remaining: list[str]) -> bool:
        """True se as palavras que faltam se puderem juntar a `built` até dar a resposta."""
        if not remaining:
            return fold(built) == target
        for position, word in enumerate(remaining):
            candidate = f"{built} {word}" if built else word
            if fold(target).startswith(fold(candidate)) and search(candidate, remaining[:position] + remaining[position + 1:]):
                return True
        return False

    return search("", list(words))


def _parse_excerpt_order(text: str) -> dict:
    """
    Excertos de uma explicação, pela ordem impressa, a pôr pela ordem certa.

    Formato (depois do cabeçalho):

        GIVEN: 4

        EXCERPTS:
        1: Always remember to keep still. If the camera moves about, you get a bad photo.
        CLUE: This tip comes after the one about light.

        2: Is that clear? Do you want me to explain any of this again?
        CLUE: It asks whether the whole explanation was clear.

        ...

        ANSWERS: 1=4 | 2=6 | 3=2 | 4=1 | 5=5 | 6=3

    Regras:
    - os excertos ficam pela ordem impressa no livro (nunca embaralhados), a
      numerar de 1 sem saltos, com 3 ou mais excertos e sem texto repetido;
    - GIVEN: opcional, logo a seguir ao cabeçalho, com o número do excerto que
      o livro já dá numerado; esse excerto é mostrado com a sua posição, não
      leva CLUE: e não conta como pergunta;
    - cada excerto que não é o do GIVEN: é seguido de CLUE:;
    - SPEAKER: opcional, a seguir ao excerto (antes da CLUE:), quando os
      excertos são as falas de uma conversa: o falante de cada fala, como no
      audioscript ("A", "B" ou um nome em maiúsculas). Ou todos os excertos
      têm SPEAKER:, ou nenhum. O livro imprime as falas sem falante (a
      alternância diria metade da ordem), por isso os falantes ficam
      escondidos até ao fim, quando a conversa aparece pela ordem certa;
    - ANSWERS: a posição de cada excerto, incluindo o do GIVEN:, e tem de ser
      uma permutação de 1..N (cada posição uma única vez).

    Returns:
        content = {"topic", "instructions",
                   "excerpts": [{"number", "text"}],
                   "given": {"number", "position"} | None,
                   "questions": [{"number", "answer", "clue"}],
                   "speakers": {"<número do excerto>": falante} | None}

        `speakers` é escondido do browser até à correcção final
        (HIDDEN_CONTENT_KEYS, bank_grading.grade_exercise).

        `answer` de cada pergunta é a posição do excerto, como texto ("4"),
        para a correcção escrita de bank_grading.py a comparar como as outras.

    Raises:
        PracticeFileError: qualquer desvio a estas regras.
    """
    lines = _split_lines(text)
    header, index = _read_header(lines)

    given_number: int | None = None
    excerpts: list[dict] = []
    clues: dict[int, str] = {}
    speakers: dict[int, str] = {}
    answers: dict[int, str] | None = None
    section: str | None = None

    for position in range(index, len(lines)):
        line = lines[position].strip()
        line_number = position + 1
        if not line:
            continue

        if line.startswith("GIVEN:"):
            if section is not None:
                raise PracticeFileError(
                    f"linha {line_number}: GIVEN: repetido ou fora do sítio (logo a seguir ao cabeçalho)"
                )
            raw = line[len("GIVEN:"):].strip()
            if not raw.isdigit() or int(raw) < 1:
                raise PracticeFileError(f"linha {line_number}: GIVEN: tem de ser um número de excerto: {raw!r}")
            given_number = int(raw)
            section = "given"
            continue

        if line == "EXCERPTS:":
            if section not in (None, "given"):
                raise PracticeFileError(f"linha {line_number}: EXCERPTS: repetido ou fora de ordem")
            section = "excerpts"
            continue

        if line.startswith("ANSWERS:"):
            if section != "excerpts" or answers is not None:
                raise PracticeFileError(f"linha {line_number}: ANSWERS: repetido ou antes de EXCERPTS:")
            if excerpts and excerpts[-1]["number"] != given_number and excerpts[-1]["number"] not in clues:
                raise PracticeFileError(f"linha {line_number}: o excerto {excerpts[-1]['number']} não tem CLUE:")
            answers = {}
            for key, value in _split_pairs(line[len("ANSWERS:"):], line_number):
                if not key.isdigit() or int(key) in answers:
                    raise PracticeFileError(
                        f"linha {line_number}: número de excerto inválido ou repetido em ANSWERS: {key!r}"
                    )
                answers[int(key)] = value
            section = "answers"
            continue

        if section in (None, "given") and NUMBERED_LINE.match(line):
            raise PracticeFileError(f"linha {line_number}: falta EXCERPTS: antes do primeiro excerto")
        if section != "excerpts":
            raise PracticeFileError(f"linha {line_number}: linha inesperada: {line!r}")

        match = NUMBERED_LINE.match(line)
        if match:
            if excerpts and excerpts[-1]["number"] != given_number and excerpts[-1]["number"] not in clues:
                raise PracticeFileError(f"linha {line_number}: o excerto {excerpts[-1]['number']} não tem CLUE:")
            number = int(match.group(1))
            if number != len(excerpts) + 1:
                raise PracticeFileError(
                    f"linha {line_number}: excerto {number} fora de sequência (esperava {len(excerpts) + 1})"
                )
            excerpt_text = match.group(2).strip()
            if not excerpt_text:
                raise PracticeFileError(f"linha {line_number}: o excerto {number} está vazio")
            if any(excerpt["text"] == excerpt_text for excerpt in excerpts):
                raise PracticeFileError(f"linha {line_number}: o excerto {number} repete o texto de outro")
            excerpts.append({"number": number, "text": excerpt_text})
            continue

        if not excerpts:
            raise PracticeFileError(f"linha {line_number}: linha antes do primeiro excerto: {line!r}")
        current = excerpts[-1]

        if line.startswith("SPEAKER:"):
            speaker = line[len("SPEAKER:"):].strip()
            if current["number"] in speakers or current["number"] in clues:
                raise PracticeFileError(
                    f"linha {line_number}: SPEAKER: repetido ou depois da CLUE: no excerto {current['number']}"
                )
            if not SPEAKER_NAME.fullmatch(speaker):
                raise PracticeFileError(
                    f"linha {line_number}: SPEAKER: tem de ser uma letra ou um nome em maiúsculas: {speaker!r}"
                )
            speakers[current["number"]] = speaker
            continue

        if line.startswith("CLUE:"):
            clue = line[len("CLUE:"):].strip()
            if current["number"] == given_number:
                raise PracticeFileError(
                    f"linha {line_number}: o excerto {current['number']} é o do GIVEN: e não leva CLUE:"
                )
            if current["number"] in clues or not clue:
                raise PracticeFileError(
                    f"linha {line_number}: CLUE: vazio ou repetido no excerto {current['number']}"
                )
            clues[current["number"]] = clue
            continue

        raise PracticeFileError(f"linha {line_number}: linha inesperada no excerto {current['number']}: {line!r}")

    if section in (None, "given") or not excerpts:
        raise PracticeFileError("sem EXCERPTS: ou sem excertos")
    if len(excerpts) < 3:
        raise PracticeFileError(f"um excerpt_order tem de ter 3 ou mais excertos (tem {len(excerpts)})")
    if answers is None:
        raise PracticeFileError("falta ANSWERS:")

    numbers = {excerpt["number"] for excerpt in excerpts}
    if given_number is not None and given_number not in numbers:
        raise PracticeFileError(f"GIVEN: refere um excerto que não existe: {given_number}")

    unknown = sorted(set(answers) - numbers)
    if unknown:
        raise PracticeFileError(f"ANSWERS: refere excertos que não existem: {unknown}")
    missing = sorted(numbers - set(answers))
    if missing:
        raise PracticeFileError(f"faltam respostas em ANSWERS: {missing}")

    positions = []
    for number in sorted(numbers):
        value = answers[number]
        if not value.isdigit():
            raise PracticeFileError(f"a posição do excerto {number} não é um número: {value!r}")
        positions.append(int(value))
    if sorted(positions) != list(range(1, len(excerpts) + 1)):
        raise PracticeFileError(
            f"ANSWERS: tem de usar cada posição de 1 a {len(excerpts)} uma única vez (tem {sorted(positions)})"
        )

    missing_clues = sorted(number for number in numbers if number != given_number and number not in clues)
    if missing_clues:
        raise PracticeFileError(f"faltam CLUE: nos excertos {missing_clues}")
    if speakers and set(speakers) != numbers:
        raise PracticeFileError(f"faltam SPEAKER: nos excertos {sorted(numbers - set(speakers))} (ou todos, ou nenhum)")

    given = None
    if given_number is not None:
        given = {"number": given_number, "position": int(answers[given_number])}

    questions = [
        {"number": excerpt["number"], "answer": answers[excerpt["number"]], "clue": clues[excerpt["number"]]}
        for excerpt in excerpts
        if excerpt["number"] != given_number
    ]
    if not questions:
        raise PracticeFileError("todos os excertos são o do GIVEN:, não sobra nenhuma pergunta")

    return {
        "topic": header["TOPIC"],
        "instructions": header["INSTRUCTIONS"],
        "excerpts": excerpts,
        "given": given,
        "questions": questions,
        "speakers": {str(number): speaker for number, speaker in sorted(speakers.items())} or None,
    }


def _parse_word_order(text: str) -> dict:
    """
    Blocos de palavras desordenados a pôr pela ordem certa para formar uma frase.

    Formato (depois do cabeçalho):

        EXAMPLE: you / Sarah's friend / are ?

        QUESTIONS:
        1: work / a bank / he / does / in ?
        CLUE: In present simple questions, does comes before the subject.

        2: ...

        ANSWERS: 0=Are you Sarah's friend? | 1=Does he work in a bank? | ...

    Regras:
    - cada item é uma lista de 2 ou mais blocos separados por "/", sem vazios
      nem repetidos, pela ordem do livro, com a pontuação final separada por
      um espaço (" ?", " ." ou " !");
    - EXAMPLE: opcional, logo a seguir ao cabeçalho; é mostrado resolvido, não
      tem CLUE: e não conta como pergunta;
    - perguntas numeradas a partir de 1, sem saltos, cada uma seguida de CLUE:;
    - ANSWERS: uma resposta por pergunta e, havendo exemplo, a resposta 0. Cada
      resposta é a frase formada por todos os blocos do item, cada um uma vez,
      separados por um espaço, com a primeira letra em maiúscula ou minúscula
      e a mesma pontuação final. Os blocos e as respostas não podem conter "|"
      nem "=";
    - ACCEPTED: opcional, depois de ANSWERS:, com outras ordens certas: as
      que a chave do livro dá ("It's tomorrow at half past six. / It's at half
      past six tomorrow.") e as que estão certas mas a chave não dá;
      "N=frase", o número pode repetir-se e não pode ser o exemplo; cada frase usa exactamente os
      blocos do item e nenhuma repete a resposta nem outra alternativa.

    Returns:
        content = {"topic", "instructions",
                   "example": {"words": [bloco], "punctuation", "answer"} | None,
                   "questions": [{"number", "words": [bloco], "punctuation", "answer", "accepted": [frase], "clue"}]}

    Raises:
        PracticeFileError: qualquer desvio a estas regras.
    """
    lines = _split_lines(text)
    header, index = _read_header(lines)

    example: dict | None = None
    questions: list[dict] = []
    answers: dict[int, str] | None = None
    accepted: dict[int, list[str]] = {}
    section: str | None = None

    for position in range(index, len(lines)):
        line = lines[position].strip()
        line_number = position + 1
        if not line:
            continue

        if line.startswith("EXAMPLE:"):
            if section is not None:
                raise PracticeFileError(f"linha {line_number}: EXAMPLE: repetido ou fora do sítio (logo a seguir ao cabeçalho)")
            example = {**_read_word_order_item(line[len("EXAMPLE:"):], line_number, "o EXAMPLE:"), "answer": None}
            section = "example"
            continue

        if line == "QUESTIONS:":
            if section not in (None, "example"):
                raise PracticeFileError(f"linha {line_number}: QUESTIONS: repetido ou fora de ordem")
            section = "questions"
            continue

        if line.startswith("ANSWERS:"):
            if section != "questions" or answers is not None:
                raise PracticeFileError(f"linha {line_number}: ANSWERS: repetido ou antes de QUESTIONS:")
            if questions and questions[-1]["clue"] is None:
                raise PracticeFileError(f"linha {line_number}: a pergunta {questions[-1]['number']} não tem CLUE:")
            answers = {}
            for key, value in _split_pairs(line[len("ANSWERS:"):], line_number):
                if not key.isdigit() or int(key) in answers:
                    raise PracticeFileError(f"linha {line_number}: número de pergunta inválido ou repetido em ANSWERS: {key!r}")
                answers[int(key)] = value
            section = "answers"
            continue

        if line.startswith("ACCEPTED:"):
            if section != "answers":
                raise PracticeFileError(f"linha {line_number}: ACCEPTED: repetido ou antes de ANSWERS:")
            for key, value in _split_pairs(line[len("ACCEPTED:"):], line_number):
                if not key.isdigit() or int(key) == 0:
                    raise PracticeFileError(f"linha {line_number}: número de pergunta inválido em ACCEPTED: {key!r}")
                accepted.setdefault(int(key), []).append(value)
            section = "accepted"
            continue

        if section in (None, "example") and NUMBERED_LINE.match(line):
            raise PracticeFileError(f"linha {line_number}: falta QUESTIONS: antes da primeira pergunta")
        if section != "questions":
            raise PracticeFileError(f"linha {line_number}: linha inesperada: {line!r}")

        match = NUMBERED_LINE.match(line)
        if match:
            if questions and questions[-1]["clue"] is None:
                raise PracticeFileError(f"linha {line_number}: a pergunta {questions[-1]['number']} não tem CLUE:")
            number = int(match.group(1))
            if number != len(questions) + 1:
                raise PracticeFileError(f"linha {line_number}: pergunta {number} fora de sequência (esperava {len(questions) + 1})")
            item = _read_word_order_item(match.group(2), line_number, f"a pergunta {number}")
            questions.append({"number": number, **item, "answer": None, "clue": None})
            continue

        if not questions:
            raise PracticeFileError(f"linha {line_number}: linha antes da primeira pergunta: {line!r}")
        current = questions[-1]

        if line.startswith("CLUE:"):
            clue = line[len("CLUE:"):].strip()
            if current["clue"] is not None or not clue:
                raise PracticeFileError(f"linha {line_number}: CLUE: vazio ou repetido na pergunta {current['number']}")
            current["clue"] = clue
            continue

        raise PracticeFileError(f"linha {line_number}: linha inesperada na pergunta {current['number']}: {line!r}")

    if section in (None, "example") or not questions:
        raise PracticeFileError("sem QUESTIONS: ou sem perguntas")
    if answers is None:
        raise PracticeFileError("falta ANSWERS:")

    expected = {question["number"] for question in questions} | ({0} if example else set())
    unknown = sorted(set(answers) - expected)
    if unknown:
        raise PracticeFileError(f"ANSWERS: refere perguntas que não existem: {unknown}")
    missing_answers = sorted(expected - set(answers))
    if missing_answers:
        raise PracticeFileError(f"faltam respostas em ANSWERS: {missing_answers}")

    unknown_accepted = sorted(set(accepted) - {question["number"] for question in questions})
    if unknown_accepted:
        raise PracticeFileError(f"ACCEPTED: refere perguntas que não existem: {unknown_accepted}")

    for item in ([example] if example else []) + questions:
        number = item.get("number", 0)
        answer = answers[number]
        label = "do EXAMPLE:" if number == 0 else f"da pergunta {number}"
        if not _is_word_order_answer(item["words"], item["punctuation"], answer):
            raise PracticeFileError(f"a resposta {label} ({answer!r}) não usa exactamente os blocos do item")
        item["answer"] = answer
        if number == 0:
            continue
        item["accepted"] = []
        seen = {_normalize_typed_answer(answer)}
        for alternative in accepted.get(number, []):
            if not _is_word_order_answer(item["words"], item["punctuation"], alternative):
                raise PracticeFileError(f"a alternativa {label} ({alternative!r}) não usa exactamente os blocos do item")
            if _normalize_typed_answer(alternative) in seen:
                raise PracticeFileError(f"alternativa repetida em ACCEPTED: {label}: {alternative!r}")
            seen.add(_normalize_typed_answer(alternative))
            item["accepted"].append(alternative)

    return {
        "topic": header["TOPIC"],
        "instructions": header["INSTRUCTIONS"],
        "example": example,
        "questions": questions,
    }


def _read_letter_order_letters(raw: str, line_number: int, label: str) -> list[str]:
    """
    Lê a linha LETTERS: de um item ("r a b i l z"): letras soltas, em
    minúsculas, separadas por espaços, pela ordem impressa no livro.

    Raises:
        PracticeFileError: linha vazia, menos de 2 letras, ou um bloco que não
        é uma única letra minúscula.
    """
    letters = raw.split()
    if len(letters) < 2:
        raise PracticeFileError(f"linha {line_number}: LETTERS: de {label} tem de ter pelo menos 2 letras")
    for letter in letters:
        if len(letter) != 1 or not letter.isalpha() or letter != letter.lower():
            raise PracticeFileError(
                f"linha {line_number}: LETTERS: de {label} só pode ter letras minúsculas soltas, "
                f"separadas por espaços (encontrado {letter!r})"
            )
    return letters


def _read_letter_order_stem(raw: str, line_number: int, label: str, number: int) -> str:
    """
    Frase de um item de letter_order: exactamente uma lacuna [[N]], com o
    número do item (0 no exemplo).

    Raises:
        PracticeFileError: frase vazia ou lacunas em falta, a mais ou com outro número.
    """
    stem = raw.strip()
    if not stem:
        raise PracticeFileError(f"linha {line_number}: {label} está vazio")
    gaps = [int(found) for found in GAP_MARKER.findall(stem)]
    if gaps != [number]:
        raise PracticeFileError(f"linha {line_number}: {label} tem de ter exactamente uma lacuna [[{number}]]")
    return stem


def _parse_letter_order(text: str) -> dict:
    """
    Frases com uma lacuna cada, a completar com uma palavra (ou expressão)
    cujas letras vêm trocadas, a pôr pela ordem certa.

    Formato (depois do cabeçalho):

        EXAMPLE: Rio de Janeiro is in [[0]].
        LETTERS: r a b i l z

        QUESTIONS:
        1: Rome and Bologna are in [[1]].
        LETTERS: t i l y a
        CLUE: Rome is the capital city of this country.

        2: ...

        ANSWERS: 0=Brazil | 1=Italy | ... | 3=the UK

    Regras:
    - EXAMPLE: opcional, logo a seguir ao cabeçalho, com a lacuna [[0]] e, na
      linha seguinte, LETTERS:; é mostrado resolvido, não tem CLUE: e não
      conta como pergunta;
    - perguntas numeradas a partir de 1, sem saltos; cada frase tem
      exactamente uma lacuna [[N]], com o número da pergunta, e a seguir
      LETTERS: e CLUE:, por esta ordem;
    - LETTERS: são letras minúsculas soltas, separadas por espaços, pela
      ordem impressa no livro (a app não as volta a baralhar);
    - ANSWERS: uma resposta por pergunta e, havendo exemplo, a resposta 0, na
      forma certa (maiúsculas, espaços e pontos, ex: "the U.S."). As letras da
      resposta (answer_letters) têm de ser exactamente as de LETTERS:, cada
      uma uma vez, e LETTERS: não pode já estar pela ordem da resposta. As
      respostas não podem conter "|" nem "=".

    Returns:
        content = {"topic", "instructions",
                   "example": {"stem", "letters": [letra], "answer"} | None,
                   "questions": [{"number", "stem", "letters": [letra], "answer", "clue"}]}

    Raises:
        PracticeFileError: qualquer desvio a estas regras.
    """
    lines = _split_lines(text)
    header, index = _read_header(lines)

    example: dict | None = None
    questions: list[dict] = []
    answers: dict[int, str] | None = None
    section: str | None = None

    def pending_item() -> dict | None:
        """O item que está a ser lido (o EXAMPLE: ou a última pergunta), ou None."""
        if section == "example":
            return example
        if section == "questions" and questions:
            return questions[-1]
        return None

    def check_complete(item: dict | None, line_number: int) -> None:
        """Recusa um item sem LETTERS: ou, fora do exemplo, sem CLUE:."""
        if item is None:
            return
        label = "o EXAMPLE:" if item is example else f"a pergunta {item['number']}"
        if item["letters"] is None:
            raise PracticeFileError(f"linha {line_number}: {label} não tem LETTERS:")
        if item is not example and item["clue"] is None:
            raise PracticeFileError(f"linha {line_number}: {label} não tem CLUE:")

    for position in range(index, len(lines)):
        line = lines[position].strip()
        line_number = position + 1
        if not line:
            continue

        if line.startswith("EXAMPLE:"):
            if section is not None:
                raise PracticeFileError(f"linha {line_number}: EXAMPLE: repetido ou fora do sítio (logo a seguir ao cabeçalho)")
            stem = _read_letter_order_stem(line[len("EXAMPLE:"):], line_number, "o EXAMPLE:", 0)
            example = {"stem": stem, "letters": None, "answer": None}
            section = "example"
            continue

        if line == "QUESTIONS:":
            if section not in (None, "example"):
                raise PracticeFileError(f"linha {line_number}: QUESTIONS: repetido ou fora de ordem")
            check_complete(pending_item(), line_number)
            section = "questions"
            continue

        if line.startswith("ANSWERS:"):
            if section != "questions" or answers is not None:
                raise PracticeFileError(f"linha {line_number}: ANSWERS: repetido ou antes de QUESTIONS:")
            check_complete(pending_item(), line_number)
            answers = {}
            for key, value in _split_pairs(line[len("ANSWERS:"):], line_number):
                if not key.isdigit() or int(key) in answers:
                    raise PracticeFileError(f"linha {line_number}: número de pergunta inválido ou repetido em ANSWERS: {key!r}")
                answers[int(key)] = value
            section = "answers"
            continue

        if line.startswith("LETTERS:"):
            item = pending_item()
            if item is None or section == "answers":
                raise PracticeFileError(f"linha {line_number}: LETTERS: fora de um item")
            label = "o EXAMPLE:" if item is example else f"a pergunta {item['number']}"
            if item["letters"] is not None:
                raise PracticeFileError(f"linha {line_number}: LETTERS: repetido em {label}")
            if item is not example and item["clue"] is not None:
                raise PracticeFileError(f"linha {line_number}: LETTERS: tem de vir antes de CLUE: em {label}")
            item["letters"] = _read_letter_order_letters(line[len("LETTERS:"):], line_number, label)
            continue

        if section == "example":
            if NUMBERED_LINE.match(line):
                raise PracticeFileError(f"linha {line_number}: falta QUESTIONS: antes da primeira pergunta")
            raise PracticeFileError(f"linha {line_number}: linha inesperada no EXAMPLE: {line!r}")
        if section is None and NUMBERED_LINE.match(line):
            raise PracticeFileError(f"linha {line_number}: falta QUESTIONS: antes da primeira pergunta")
        if section != "questions":
            raise PracticeFileError(f"linha {line_number}: linha inesperada: {line!r}")

        match = NUMBERED_LINE.match(line)
        if match:
            check_complete(pending_item(), line_number)
            number = int(match.group(1))
            if number != len(questions) + 1:
                raise PracticeFileError(f"linha {line_number}: pergunta {number} fora de sequência (esperava {len(questions) + 1})")
            stem = _read_letter_order_stem(match.group(2), line_number, f"a pergunta {number}", number)
            questions.append({"number": number, "stem": stem, "letters": None, "answer": None, "clue": None})
            continue

        if not questions:
            raise PracticeFileError(f"linha {line_number}: linha antes da primeira pergunta: {line!r}")
        current = questions[-1]

        if line.startswith("CLUE:"):
            clue = line[len("CLUE:"):].strip()
            if current["clue"] is not None or not clue:
                raise PracticeFileError(f"linha {line_number}: CLUE: vazio ou repetido na pergunta {current['number']}")
            if current["letters"] is None:
                raise PracticeFileError(f"linha {line_number}: LETTERS: tem de vir antes de CLUE: na pergunta {current['number']}")
            current["clue"] = clue
            continue

        raise PracticeFileError(f"linha {line_number}: linha inesperada na pergunta {current['number']}: {line!r}")

    if section in (None, "example") or not questions:
        raise PracticeFileError("sem QUESTIONS: ou sem perguntas")
    if answers is None:
        raise PracticeFileError("falta ANSWERS:")

    expected = {question["number"] for question in questions} | ({0} if example else set())
    unknown = sorted(set(answers) - expected)
    if unknown:
        raise PracticeFileError(f"ANSWERS: refere perguntas que não existem: {unknown}")
    missing_answers = sorted(expected - set(answers))
    if missing_answers:
        raise PracticeFileError(f"faltam respostas em ANSWERS: {missing_answers}")

    for item in ([example] if example else []) + questions:
        number = item.get("number", 0)
        answer = answers[number]
        label = "do EXAMPLE:" if number == 0 else f"da pergunta {number}"
        letters = answer_letters(answer)
        if sorted(letters) != sorted(item["letters"]):
            raise PracticeFileError(
                f"as letras da resposta {label} ({answer!r}) não são exactamente as de LETTERS: ({' '.join(item['letters'])})"
            )
        if "".join(item["letters"]) == letters:
            raise PracticeFileError(f"LETTERS: {label} já está pela ordem da resposta ({answer!r})")
        item["answer"] = answer
        item["shape"] = _answer_shape(answer)

    return {
        "topic": header["TOPIC"],
        "instructions": header["INSTRUCTIONS"],
        "example": example,
        "questions": questions,
    }


def _answer_shape(answer: str) -> str:
    """
    Forma da resposta do letter_order, sem revelar as letras: "a" por letra
    minúscula, "A" por maiúscula e os outros caracteres tal como estão
    ("the UK" → "aaa AA").

    Serve para o browser mostrar as letras que o aluno escolheu já com as
    maiúsculas e os espaços da resposta ("theuk" aparecia colado e em
    minúsculas dentro da frase). As letras já estão todas no ecrã, por isso a
    forma não dá nada de novo ao aluno além de onde ficam o espaço e a
    maiúscula.
    """
    return "".join(
        ("A" if character.isupper() else "a") if character.isalpha() else character
        for character in answer
    )


def _parse_sentence_correction(text: str) -> dict:
    """
    Frases com erros (maiúsculas, pontuação ou gramática) a corrigir. No ecrã,
    a frase já vem escrita na caixa de resposta e o aluno corrige-a ali.

    Formato (depois do cabeçalho):

        EXAMPLE: He's a student He's in your class.

        QUESTIONS:
        1: This is diana
        CLUE: Names of people start with a capital letter, and a sentence ends with a full stop.

        2: I'm from Mexico.
        UNCHANGED: yes
        CLUE: This sentence has a capital letter and a full stop in the right places.

        ANSWERS: 0=He's a student. He's in your class. | 1=This is Diana. | 2=I'm from Mexico.
        ACCEPTED: 1=This is Diana!

    Regras:
    - EXAMPLE: opcional, logo a seguir ao cabeçalho; é mostrado corrigido, não
      tem CLUE: e não conta como pergunta;
    - perguntas numeradas a partir de 1, sem saltos, cada uma com a frase na
      mesma linha, UNCHANGED: yes opcional (a frase já está certa) e CLUE:,
      por esta ordem;
    - ANSWERS: a frase corrigida de cada pergunta e, havendo exemplo, do
      exemplo. Comparada por normalize_exact_answer (espaços e apóstrofo
      tipográfico; maiúsculas e pontuação contam), a resposta é diferente da
      frase dada, excepto nas perguntas com UNCHANGED: yes, em que é igual;
    - ACCEPTED: opcional, depois de ANSWERS:, com outras correcções certas
      ("N=frase", o número pode repetir-se e não pode ser o exemplo); nenhuma
      repete a resposta nem outra alternativa do mesmo item;
    - frases e respostas não podem conter "|" nem "=".

    Returns:
        content = {"topic", "instructions",
                   "example": {"sentence", "answer"} | None,
                   "questions": [{"number", "sentence", "answer", "accepted": [frase], "clue"}]}

        UNCHANGED: não vai para o conteúdo: diria ao aluno que a frase está certa.

    Raises:
        PracticeFileError: qualquer desvio a estas regras.
    """
    lines = _split_lines(text)
    header, index = _read_header(lines)

    example: dict | None = None
    questions: list[dict] = []
    unchanged: set[int] = set()
    answers: dict[int, str] | None = None
    accepted: dict[int, list[str]] | None = None
    section: str | None = None

    def check_sentence(sentence: str, line_number: int, label: str) -> str:
        """A frase sem espaços à volta; recusa-a se estiver vazia ou tiver '|' ou '='."""
        sentence = sentence.strip()
        if not sentence:
            raise PracticeFileError(f"linha {line_number}: {label} está vazio")
        if "|" in sentence or "=" in sentence:
            raise PracticeFileError(f"linha {line_number}: {label} não pode conter '|' nem '='")
        return sentence

    for position in range(index, len(lines)):
        line = lines[position].strip()
        line_number = position + 1
        if not line:
            continue

        if line.startswith("EXAMPLE:"):
            if section is not None:
                raise PracticeFileError(f"linha {line_number}: EXAMPLE: repetido ou fora do sítio (logo a seguir ao cabeçalho)")
            example = {"sentence": check_sentence(line[len("EXAMPLE:"):], line_number, "o EXAMPLE:"), "answer": None}
            section = "example"
            continue

        if line == "QUESTIONS:":
            if section not in (None, "example"):
                raise PracticeFileError(f"linha {line_number}: QUESTIONS: repetido ou fora de ordem")
            section = "questions"
            continue

        if line.startswith("ANSWERS:"):
            if section != "questions" or answers is not None:
                raise PracticeFileError(f"linha {line_number}: ANSWERS: repetido ou antes de QUESTIONS:")
            if questions and questions[-1]["clue"] is None:
                raise PracticeFileError(f"linha {line_number}: a pergunta {questions[-1]['number']} não tem CLUE:")
            answers = {}
            for key, value in _split_pairs(line[len("ANSWERS:"):], line_number):
                if not key.isdigit() or int(key) in answers:
                    raise PracticeFileError(f"linha {line_number}: número de pergunta inválido ou repetido em ANSWERS: {key!r}")
                answers[int(key)] = value
            section = "answers"
            continue

        if line.startswith("ACCEPTED:"):
            if section != "answers":
                raise PracticeFileError(f"linha {line_number}: ACCEPTED: repetido ou antes de ANSWERS:")
            accepted = {}
            for key, value in _split_pairs(line[len("ACCEPTED:"):], line_number):
                if not key.isdigit():
                    raise PracticeFileError(f"linha {line_number}: número de pergunta inválido em ACCEPTED: {key!r}")
                accepted.setdefault(int(key), []).append(value)
            section = "accepted"
            continue

        if section == "example":
            if NUMBERED_LINE.match(line):
                raise PracticeFileError(f"linha {line_number}: falta QUESTIONS: antes da primeira pergunta")
            raise PracticeFileError(f"linha {line_number}: linha inesperada no EXAMPLE: {line!r}")
        if section is None and NUMBERED_LINE.match(line):
            raise PracticeFileError(f"linha {line_number}: falta QUESTIONS: antes da primeira pergunta")
        if section != "questions":
            raise PracticeFileError(f"linha {line_number}: linha inesperada: {line!r}")

        match = NUMBERED_LINE.match(line)
        if match:
            if questions and questions[-1]["clue"] is None:
                raise PracticeFileError(f"linha {line_number}: a pergunta {questions[-1]['number']} não tem CLUE:")
            number = int(match.group(1))
            if number != len(questions) + 1:
                raise PracticeFileError(f"linha {line_number}: pergunta {number} fora de sequência (esperava {len(questions) + 1})")
            sentence = check_sentence(match.group(2), line_number, f"a pergunta {number}")
            questions.append({"number": number, "sentence": sentence, "answer": None, "accepted": [], "clue": None})
            continue

        if not questions:
            raise PracticeFileError(f"linha {line_number}: linha antes da primeira pergunta: {line!r}")
        current = questions[-1]

        if line.startswith("UNCHANGED:"):
            if line[len("UNCHANGED:"):].strip() != "yes" or current["number"] in unchanged or current["clue"] is not None:
                raise PracticeFileError(
                    f"linha {line_number}: UNCHANGED: só pode ser 'yes', uma vez, antes da CLUE: (pergunta {current['number']})"
                )
            unchanged.add(current["number"])
            continue

        if line.startswith("CLUE:"):
            clue = line[len("CLUE:"):].strip()
            if current["clue"] is not None or not clue:
                raise PracticeFileError(f"linha {line_number}: CLUE: vazio ou repetido na pergunta {current['number']}")
            current["clue"] = clue
            continue

        raise PracticeFileError(f"linha {line_number}: linha inesperada na pergunta {current['number']}: {line!r}")

    if section in (None, "example") or not questions:
        raise PracticeFileError("sem QUESTIONS: ou sem perguntas")
    if answers is None:
        raise PracticeFileError("falta ANSWERS:")

    expected = {question["number"] for question in questions} | ({0} if example else set())
    unknown = sorted(set(answers) - expected)
    if unknown:
        raise PracticeFileError(f"ANSWERS: refere perguntas que não existem: {unknown}")
    missing = sorted(expected - set(answers))
    if missing:
        raise PracticeFileError(f"faltam respostas em ANSWERS: {missing}")

    for item in ([example] if example else []) + questions:
        number = item.get("number", 0)
        label = "do EXAMPLE:" if number == 0 else f"da pergunta {number}"
        answer = answers[number]
        same = normalize_exact_answer(answer) == normalize_exact_answer(item["sentence"])
        if number in unchanged and not same:
            raise PracticeFileError(f"a resposta {label} tem de ser a própria frase (UNCHANGED: yes)")
        if number not in unchanged and same:
            raise PracticeFileError(f"a resposta {label} é igual à frase dada; se a frase já está certa, marca-a com UNCHANGED: yes")
        item["answer"] = answer

    for number, alternatives in (accepted or {}).items():
        if number == 0 or number not in {question["number"] for question in questions}:
            raise PracticeFileError(f"ACCEPTED: refere uma pergunta que não existe ou o exemplo: {number}")
        question = questions[number - 1]
        seen = {normalize_exact_answer(question["answer"])}
        for alternative in alternatives:
            if normalize_exact_answer(alternative) in seen:
                raise PracticeFileError(f"ACCEPTED: repete a resposta ou outra alternativa da pergunta {number}: {alternative!r}")
            seen.add(normalize_exact_answer(alternative))
        question["accepted"] = alternatives

    return {
        "topic": header["TOPIC"],
        "instructions": header["INSTRUCTIONS"],
        "example": example,
        "questions": questions,
    }


def _insertion_sentences(sentence: str, word: str) -> list[str]:
    """
    Frases que se obtêm metendo `word` antes de cada palavra de `sentence`
    (posições 0 a n-1; nunca depois da última palavra, que traz a pontuação
    final). Na posição 0, `word` fica com maiúscula inicial e a primeira
    palavra da frase com minúscula, excepto "I" e as suas contracções.
    """
    words = sentence.split(" ")
    results = []
    for position in range(len(words)):
        if position == 0:
            first = words[0]
            if not (first == "I" or first.startswith("I'")):
                first = first[:1].lower() + first[1:]
            results.append(" ".join([word[:1].upper() + word[1:], first, *words[1:]]))
        else:
            results.append(" ".join([*words[:position], word, *words[position:]]))
    return results


def _parse_word_insertion(text: str) -> dict:
    """
    Frases a que falta uma palavra ou expressão (ex: um advérbio), a colocar
    no sítio certo da frase.

    Formato (depois do cabeçalho):

        EXAMPLE: They see their grandchildren now that they live in Australia.
        WORD: hardly ever

        QUESTIONS:
        1: We go to Italian restaurants, but sometimes we go to Turkish ones.
        WORD: usually
        CLUE: Frequency adverbs like usually go before the main verb.

        2: ...

        ANSWERS: 0=They hardly ever see their grandchildren now that they live in Australia. | 1=We usually go to ...
        ACCEPTED: 1=Usually we go to Italian restaurants, but sometimes we go to Turkish ones.

    Regras:
    - cada item é uma frase com 2 ou mais palavras, sem lacunas [[N]] e sem
      "|" nem "=", seguida de WORD: com a palavra ou expressão a colocar;
    - EXAMPLE: opcional, logo a seguir ao cabeçalho, com WORD: na linha
      seguinte; é mostrado resolvido, não tem CLUE: e não conta como pergunta;
    - perguntas numeradas a partir de 1, sem saltos, cada uma com WORD: e
      depois CLUE:;
    - ANSWERS: uma resposta por pergunta e, havendo exemplo, a resposta 0. A
      resposta é a frase com WORD: metida antes de uma das suas palavras
      (ver _insertion_sentences);
    - ACCEPTED: opcional, depois de ANSWERS:, com outras posições
      gramaticalmente correctas ("N=frase", o número pode repetir-se); cada
      uma segue a mesma regra da resposta e não repete a resposta nem outra
      alternativa do mesmo item.

    Returns:
        content = {"topic", "instructions",
                   "example": {"sentence", "word", "answer"} | None,
                   "questions": [{"number", "sentence", "word", "answer", "accepted": [frase], "clue"}]}

    Raises:
        PracticeFileError: qualquer desvio a estas regras.
    """
    lines = _split_lines(text)
    header, index = _read_header(lines)

    example: dict | None = None
    questions: list[dict] = []
    answers: dict[int, str] | None = None
    accepted: dict[int, list[str]] | None = None
    section: str | None = None

    def read_sentence(raw: str, line_number: int, item: str) -> str:
        """Valida a frase de um item."""
        sentence = raw.strip()
        if len(sentence.split(" ")) < 2 or "  " in sentence:
            raise PracticeFileError(f"linha {line_number}: {item} precisa de uma frase com 2 ou mais palavras separadas por um espaço")
        if GAP_MARKER.search(sentence) or "|" in sentence or "=" in sentence:
            raise PracticeFileError(f"linha {line_number}: {item} não pode ter lacunas [[N]], '|' nem '='")
        return sentence

    def read_word(line: str, line_number: int, item: dict, label: str) -> None:
        """Lê a linha WORD: de um item."""
        if item["word"] is not None:
            raise PracticeFileError(f"linha {line_number}: linha inesperada ({label}): {line!r}")
        if not line.startswith("WORD:"):
            raise PracticeFileError(f"linha {line_number}: {label} precisa de WORD: logo a seguir à frase")
        word = line[len("WORD:"):].strip()
        if not word or "|" in word or "=" in word:
            raise PracticeFileError(f"linha {line_number}: WORD: vazio ou com '|' ou '=' ({label})")
        item["word"] = word

    for position in range(index, len(lines)):
        line = lines[position].strip()
        line_number = position + 1
        if not line:
            continue

        if line.startswith("EXAMPLE:"):
            if section is not None:
                raise PracticeFileError(f"linha {line_number}: EXAMPLE: repetido ou fora do sítio (logo a seguir ao cabeçalho)")
            example = {"sentence": read_sentence(line[len("EXAMPLE:"):], line_number, "o EXAMPLE:"), "word": None, "answer": None}
            section = "example"
            continue

        if line == "QUESTIONS:":
            if section not in (None, "example"):
                raise PracticeFileError(f"linha {line_number}: QUESTIONS: repetido ou fora de ordem")
            if example is not None and example["word"] is None:
                raise PracticeFileError(f"linha {line_number}: o EXAMPLE: não tem WORD:")
            section = "questions"
            continue

        if section == "example":
            if NUMBERED_LINE.match(line):
                raise PracticeFileError(f"linha {line_number}: falta QUESTIONS: antes da primeira pergunta")
            read_word(line, line_number, example, "o EXAMPLE:")
            continue

        if line.startswith("ANSWERS:"):
            if section != "questions" or answers is not None:
                raise PracticeFileError(f"linha {line_number}: ANSWERS: repetido ou antes de QUESTIONS:")
            if questions and questions[-1]["clue"] is None:
                raise PracticeFileError(f"linha {line_number}: a pergunta {questions[-1]['number']} não tem WORD: ou CLUE:")
            answers = {}
            for key, value in _split_pairs(line[len("ANSWERS:"):], line_number):
                if not key.isdigit() or int(key) in answers:
                    raise PracticeFileError(f"linha {line_number}: número de pergunta inválido ou repetido em ANSWERS: {key!r}")
                answers[int(key)] = value
            section = "answers"
            continue

        if line.startswith("ACCEPTED:"):
            if section != "answers":
                raise PracticeFileError(f"linha {line_number}: ACCEPTED: repetido ou antes de ANSWERS:")
            accepted = {}
            for key, value in _split_pairs(line[len("ACCEPTED:"):], line_number):
                if not key.isdigit():
                    raise PracticeFileError(f"linha {line_number}: número de pergunta inválido em ACCEPTED: {key!r}")
                accepted.setdefault(int(key), []).append(value)
            section = "accepted"
            continue

        if section in (None, "example") and NUMBERED_LINE.match(line):
            raise PracticeFileError(f"linha {line_number}: falta QUESTIONS: antes da primeira pergunta")
        if section != "questions":
            raise PracticeFileError(f"linha {line_number}: linha inesperada: {line!r}")

        match = NUMBERED_LINE.match(line)
        if match:
            if questions and questions[-1]["clue"] is None:
                raise PracticeFileError(f"linha {line_number}: a pergunta {questions[-1]['number']} não tem WORD: ou CLUE:")
            number = int(match.group(1))
            if number != len(questions) + 1:
                raise PracticeFileError(f"linha {line_number}: pergunta {number} fora de sequência (esperava {len(questions) + 1})")
            sentence = read_sentence(match.group(2), line_number, f"a pergunta {number}")
            questions.append({"number": number, "sentence": sentence, "word": None, "answer": None, "accepted": [], "clue": None})
            continue

        if not questions:
            raise PracticeFileError(f"linha {line_number}: linha antes da primeira pergunta: {line!r}")
        current = questions[-1]

        if line.startswith("CLUE:"):
            clue = line[len("CLUE:"):].strip()
            if current["word"] is None or current["clue"] is not None or not clue:
                raise PracticeFileError(f"linha {line_number}: CLUE: vazio, repetido ou antes de WORD: na pergunta {current['number']}")
            current["clue"] = clue
            continue

        read_word(line, line_number, current, f"a pergunta {current['number']}")

    if section in (None, "example") or not questions:
        raise PracticeFileError("sem QUESTIONS: ou sem perguntas")
    if answers is None:
        raise PracticeFileError("falta ANSWERS:")

    expected = {question["number"] for question in questions} | ({0} if example else set())
    unknown = sorted(set(answers) - expected)
    if unknown:
        raise PracticeFileError(f"ANSWERS: refere perguntas que não existem: {unknown}")
    missing_answers = sorted(expected - set(answers))
    if missing_answers:
        raise PracticeFileError(f"faltam respostas em ANSWERS: {missing_answers}")
    unknown_accepted = sorted(set(accepted or {}) - {question["number"] for question in questions})
    if unknown_accepted:
        raise PracticeFileError(f"ACCEPTED: refere perguntas que não existem: {unknown_accepted}")

    for item in ([example] if example else []) + questions:
        number = item.get("number", 0)
        label = "do EXAMPLE:" if number == 0 else f"da pergunta {number}"
        valid = _insertion_sentences(item["sentence"], item["word"])
        if answers[number] not in valid:
            raise PracticeFileError(f"a resposta {label} não é a frase com {item['word']!r} metido antes de uma das palavras")
        item["answer"] = answers[number]
        if number == 0:
            continue
        for alternative in (accepted or {}).get(number, []):
            if alternative not in valid:
                raise PracticeFileError(f"a alternativa {alternative!r} {label} não é a frase com {item['word']!r} metido antes de uma das palavras")
            if alternative == item["answer"] or alternative in item["accepted"]:
                raise PracticeFileError(f"alternativa repetida em ACCEPTED: {label}: {alternative!r}")
            item["accepted"].append(alternative)

    return {
        "topic": header["TOPIC"],
        "instructions": header["INSTRUCTIONS"],
        "example": example,
        "questions": questions,
    }


# A mesma normalização que a correcção usa (services/practice/bank_grading.py),
# para o loader recusar ACCEPTED: repetidos com a mesma regra.
_normalize_typed_answer = normalize_typed_answer


def _parse_gap_verb_form(text: str) -> dict:
    """
    Texto (ou diálogo) com lacunas a preencher por escrito com a forma certa do
    verbo dado entre parênteses.

    Formato (depois do cabeçalho):

        TEXT:
        MEGAN: What [[0]] (Andrea, do) in that shop?
        NAOMI: She [[1]] (buy) some postcards to send to her family.
        MEGAN: Really? I [[2]] usually [[3]] (not send) postcards.

        QUESTIONS:
        1:
        CLUE: "What's Andrea doing in that shop?" asks about an action in progress now.

        2:
        CLUE: ...

        ANSWERS: 0='s Andrea doing | 1='s buying | 2=don't | 3=send
        ACCEPTED: 1=is buying | 2=do not

    Com o verbo dado pelo enunciado, e não em cada lacuna ("Complete each
    short answer with the correct form of *be*"), VERB: vem antes de TEXT: e
    as lacunas ficam sem parênteses, como no livro. Mini-diálogos separados
    (1 A/B, 2 A/B, …) escrevem-se no mesmo TEXT: com uma linha vazia entre
    eles:

        VERB: be

        TEXT:
        A: Are you Brazilian?
        B: Yes, [[0]].

        A: Is David a good tennis player?
        B: No, [[1]].

    Com um texto de apoio no livro ("Read the text and complete the words in
    the sentences below"), SOURCE_TITLE: e SOURCE_TEXT: vêm antes de TEXT:, e
    as letras que o livro imprime antes de cada lacuna vão em HINT: na
    pergunta; a lacuna fica sem parênteses:

        SOURCE_TITLE: DEGREE IN MEDICINE
        SOURCE_TEXT:
        We run a complete five-year degree course in medicine ...

        TEXT:
        An advanced level of English is an absolute [[0]] on this course.

        Our teachers show great [[1]] to the course and the students.

        QUESTIONS:
        1:
        HINT: d
        CLUE: ...

        ANSWERS: 0=necessity | 1=dedication

    Regras:
    - SOURCE_TITLE: e SOURCE_TEXT: opcionais, logo a seguir ao cabeçalho e por
      esta ordem; o texto continua até à linha TEXT:, com os parágrafos
      separados por linhas vazias, e não pode estar vazio nem ter lacunas;
    - VERB: opcional, logo a seguir ao cabeçalho, com o verbo de todas as
      lacunas; com ele, nenhuma lacuna leva parênteses;
    - TEXT: logo a seguir ao cabeçalho (ou ao VERB:), com uma linha por fala
      ou parágrafo. Num diálogo, todas as linhas começam pelo nome do falante
      em maiúsculas e dois pontos (SPEAKER_LINE); um texto sem falantes não
      pode ter linhas com falante. Uma linha vazia entre linhas do TEXT: começa
      uma conversa nova ("conversation" de cada linha, a contar de 0), que o
      ecrã mostra à parte, com o seu número;
    - as lacunas [[N]] aparecem por ordem no texto, a começar em 0 (o exemplo,
      mostrado resolvido, sem CLUE: e que não conta como pergunta) ou em 1,
      sem saltos nem repetidas;
    - sem VERB:, cada lacuna é seguida de um espaço e do verbo entre
      parênteses, excepto quando o verbo se parte em duas lacunas ("I [[2]] usually [[3]] (not
      send)"): aí a primeira fica sem parênteses e a lacuna seguinte, na
      mesma linha, traz o verbo das duas. Uma lacuna sem parênteses e sem
      outra lacuna depois dela na mesma linha não tem verbo (a resposta curta
      "Yes, I [[4]]." do livro, ou uma palavra com HINT:); a CLUE: diz o que
      falta;
    - QUESTIONS: uma pergunta por lacuna a partir de 1, cada uma com "N:"
      sem texto, HINT: opcional e depois CLUE:;
    - HINT: só numa lacuna sem verbo, com as letras que o livro dá no início da
      palavra (ficam fixas antes da caixa de texto); a resposta e cada
      alternativa começam por essas letras (sem contar maiúsculas) e têm pelo
      menos mais uma;
    - ANSWERS: a resposta de cada lacuna (exemplo incluído), sem "[[" nem
      parênteses;
    - ACCEPTED: opcional, depois de ANSWERS:, com outras formas
      gramaticalmente correctas (ex: sem contracção); "N=resposta", o número
      pode repetir-se e não pode ser o exemplo; nenhuma repete a resposta nem
      outra alternativa do mesmo item (comparação de _normalize_typed_answer).

    Returns:
        content = {"topic", "instructions", "verb": str | None,
                   "source": {"type": "article", "title", "text"} | None,
                   "lines": [{"speaker": str | None, "text": str, "conversation": int}],
                   "example": {"verb", "answer"} | None,
                   "questions": [{"number", "verb": str | None, "hint"?, "answer", "accepted": [resposta], "clue"}]}

        O texto das linhas fica como no ficheiro, com as lacunas e os verbos
        entre parênteses (sem parênteses quando há VERB:).

    Raises:
        PracticeFileError: qualquer desvio a estas regras.
    """
    lines = _split_lines(text)
    header, index = _read_header(lines)

    text_lines: list[dict] = []
    gaps: list[dict] = []
    questions: list[dict] = []
    answers: dict[int, str] | None = None
    accepted: dict[int, list[str]] | None = None
    section: str | None = None
    shared_verb: str | None = None
    conversation = 0
    blank_since_text = False
    source: dict | None = None
    source_lines: list[str] = []

    for position in range(index, len(lines)):
        line = lines[position].strip()
        line_number = position + 1
        if section == "source_text" and line != "TEXT:":
            if NUMBERED_LINE.match(line) or line.startswith(("VERB:", "QUESTIONS:", "CLUE:", "ANSWERS:")):
                raise PracticeFileError(f"linha {line_number}: falta TEXT: (o SOURCE_TEXT: continua até à linha TEXT:)")
            source_lines.append(line)
            continue
        if not line:
            if section == "text" and text_lines:
                blank_since_text = True
            continue

        if line.startswith("SOURCE_TITLE:"):
            if section is not None:
                raise PracticeFileError(f"linha {line_number}: SOURCE_TITLE: repetido ou fora do sítio (logo a seguir ao cabeçalho)")
            source = {"type": "article", "title": line[len("SOURCE_TITLE:"):].strip(), "text": None}
            if not source["title"]:
                raise PracticeFileError(f"linha {line_number}: SOURCE_TITLE: está vazio")
            section = "source_title"
            continue

        if section == "source_title":
            if line != "SOURCE_TEXT:":
                raise PracticeFileError(f"linha {line_number}: esperava SOURCE_TEXT: sozinho na linha, a seguir a SOURCE_TITLE:")
            section = "source_text"
            continue

        if line.startswith("VERB:"):
            if section is not None or shared_verb is not None:
                raise PracticeFileError(f"linha {line_number}: VERB: repetido ou fora do sítio (logo a seguir ao cabeçalho)")
            shared_verb = line[len("VERB:"):].strip()
            if not shared_verb or "(" in shared_verb or ")" in shared_verb:
                raise PracticeFileError(f"linha {line_number}: VERB: vazio ou com parênteses")
            section = "verb"
            continue

        if line == "TEXT:":
            if section not in (None, "verb", "source_text"):
                raise PracticeFileError(f"linha {line_number}: TEXT: repetido ou fora do sítio (logo a seguir ao cabeçalho)")
            section = "text"
            continue

        if line == "QUESTIONS:":
            if section != "text" or not text_lines:
                raise PracticeFileError(f"linha {line_number}: QUESTIONS: repetido, antes de TEXT: ou sem texto")
            section = "questions"
            continue

        if section == "text":
            text_line = _read_text_line(line, line_number, text_lines)
            if blank_since_text:
                conversation += 1
                blank_since_text = False
            text_line["conversation"] = conversation
            content_text = text_line["text"]
            line_gaps = list(VERB_GAP.finditer(content_text))
            for order, gap in enumerate(line_gaps):
                verb = gap.group(2)
                if shared_verb is not None:
                    if verb is not None:
                        raise PracticeFileError(
                            f"linha {line_number}: com VERB:, a lacuna [[{gap.group(1)}]] não leva o verbo entre parênteses"
                        )
                    gaps.append({"number": int(gap.group(1)), "verb": shared_verb, "line_number": line_number})
                    continue
                if verb is None:
                    following = line_gaps[order + 1] if order + 1 < len(line_gaps) else None
                    if following is None:
                        # Lacuna sem verbo (resposta curta, ou palavra com HINT:).
                        gaps.append({"number": int(gap.group(1)), "verb": None, "line_number": line_number})
                        continue
                    if following.group(2) is None:
                        raise PracticeFileError(
                            f"linha {line_number}: a lacuna [[{gap.group(1)}]] não tem o verbo entre parênteses "
                            f"e a lacuna seguinte, na mesma linha, também não"
                        )
                    verb = following.group(2)
                if not verb.strip() or verb != verb.strip():
                    raise PracticeFileError(f"linha {line_number}: verbo vazio ou com espaços à volta na lacuna [[{gap.group(1)}]]")
                gaps.append({"number": int(gap.group(1)), "verb": verb, "line_number": line_number})
            text_lines.append(text_line)
            continue

        if line.startswith("ANSWERS:"):
            if section != "questions" or answers is not None:
                raise PracticeFileError(f"linha {line_number}: ANSWERS: repetido ou antes de QUESTIONS:")
            if questions and questions[-1]["clue"] is None:
                raise PracticeFileError(f"linha {line_number}: a pergunta {questions[-1]['number']} não tem CLUE:")
            answers = {}
            for key, value in _split_pairs(line[len("ANSWERS:"):], line_number):
                if not key.isdigit() or int(key) in answers:
                    raise PracticeFileError(f"linha {line_number}: número de pergunta inválido ou repetido em ANSWERS: {key!r}")
                answers[int(key)] = value
            section = "answers"
            continue

        if line.startswith("ACCEPTED:"):
            if section != "answers":
                raise PracticeFileError(f"linha {line_number}: ACCEPTED: repetido ou antes de ANSWERS:")
            accepted = {}
            for key, value in _split_pairs(line[len("ACCEPTED:"):], line_number):
                if not key.isdigit():
                    raise PracticeFileError(f"linha {line_number}: número de pergunta inválido em ACCEPTED: {key!r}")
                accepted.setdefault(int(key), []).append(value)
            section = "accepted"
            continue

        if section in (None, "verb"):
            raise PracticeFileError(f"linha {line_number}: esperava TEXT: logo a seguir ao cabeçalho")
        if section != "questions":
            raise PracticeFileError(f"linha {line_number}: linha inesperada: {line!r}")

        match = NUMBERED_LINE.match(line)
        if match:
            if questions and questions[-1]["clue"] is None:
                raise PracticeFileError(f"linha {line_number}: a pergunta {questions[-1]['number']} não tem CLUE:")
            number = int(match.group(1))
            if number != len(questions) + 1:
                raise PracticeFileError(f"linha {line_number}: pergunta {number} fora de sequência (esperava {len(questions) + 1})")
            if match.group(2).strip():
                raise PracticeFileError(f"linha {line_number}: a pergunta {number} não leva texto (a lacuna está no TEXT:)")
            questions.append({"number": number, "verb": None, "answer": None, "accepted": [], "clue": None})
            continue

        if not questions:
            raise PracticeFileError(f"linha {line_number}: linha antes da primeira pergunta: {line!r}")
        current = questions[-1]
        if line.startswith("HINT:"):
            hint = line[len("HINT:"):].strip()
            if "hint" in current or current["clue"] is not None or not hint:
                raise PracticeFileError(f"linha {line_number}: HINT: vazio, repetido ou depois da CLUE: na pergunta {current['number']}")
            if not hint.isalpha():
                raise PracticeFileError(f"linha {line_number}: HINT: só com as letras do início da palavra (sem \"…\"): {hint!r}")
            current["hint"] = hint
            continue
        if not line.startswith("CLUE:"):
            raise PracticeFileError(f"linha {line_number}: linha inesperada na pergunta {current['number']}: {line!r}")
        clue = line[len("CLUE:"):].strip()
        if current["clue"] is not None or not clue:
            raise PracticeFileError(f"linha {line_number}: CLUE: vazio ou repetido na pergunta {current['number']}")
        current["clue"] = clue

    if section in (None, "verb", "text", "source_title", "source_text") or not questions:
        raise PracticeFileError("sem TEXT: e QUESTIONS: ou sem perguntas")
    if questions[-1]["clue"] is None:
        raise PracticeFileError(f"a pergunta {questions[-1]['number']} não tem CLUE:")
    if answers is None:
        raise PracticeFileError("falta ANSWERS:")

    if conversation > 0:
        empty = sorted(
            {line["conversation"] for line in text_lines}
            - {line["conversation"] for line in text_lines if GAP_MARKER.search(line["text"])}
        )
        if empty:
            raise PracticeFileError(f"conversas do TEXT: sem nenhuma lacuna (a contar de 0): {empty}")

    has_example = bool(gaps) and gaps[0]["number"] == 0
    expected_gaps = list(range(0 if has_example else 1, len(questions) + 1))
    if [gap["number"] for gap in gaps] != expected_gaps:
        raise PracticeFileError(
            f"as lacunas do TEXT: têm de ser {expected_gaps} por esta ordem "
            f"(uma por pergunta, mais [[0]] se houver exemplo); encontrei {[gap['number'] for gap in gaps]}"
        )
    unknown = sorted(set(answers) - set(expected_gaps))
    if unknown:
        raise PracticeFileError(f"ANSWERS: refere lacunas que não existem: {unknown}")
    missing_answers = sorted(set(expected_gaps) - set(answers))
    if missing_answers:
        raise PracticeFileError(f"faltam respostas em ANSWERS: {missing_answers}")
    unknown_accepted = sorted(set(accepted or {}) - {question["number"] for question in questions})
    if unknown_accepted:
        raise PracticeFileError(f"ACCEPTED: refere perguntas que não existem: {unknown_accepted}")

    example = None
    for gap in gaps:
        number = gap["number"]
        label = "do exemplo" if number == 0 else f"da pergunta {number}"
        for value in [answers[number], *(accepted or {}).get(number, [])]:
            if "[[" in value or "(" in value or ")" in value:
                raise PracticeFileError(f"resposta {label} com '[[' ou parênteses: {value!r}")
        if number == 0:
            example = {"verb": gap["verb"], "answer": answers[0]}
            continue
        question = questions[number - 1]
        question["verb"] = gap["verb"]
        question["answer"] = answers[number]
        if "hint" in question:
            if gap["verb"] is not None:
                raise PracticeFileError(f"HINT: {label}: a lacuna tem verbo entre parênteses (HINT: só numa lacuna sem verbo)")
            for value in [answers[number], *(accepted or {}).get(number, [])]:
                if not value.lower().startswith(question["hint"].lower()) or len(value) <= len(question["hint"]):
                    raise PracticeFileError(
                        f"HINT: {label} ({question['hint']!r}) não é o início de {value!r} (e tem de faltar pelo menos uma letra)"
                    )
        seen = {_normalize_typed_answer(answers[number])}
        for alternative in (accepted or {}).get(number, []):
            if _normalize_typed_answer(alternative) in seen:
                raise PracticeFileError(f"alternativa repetida em ACCEPTED: {label}: {alternative!r}")
            seen.add(_normalize_typed_answer(alternative))
            question["accepted"].append(alternative)

    if source is not None:
        while source_lines and not source_lines[-1]:
            source_lines.pop()
        while source_lines and not source_lines[0]:
            source_lines.pop(0)
        if not source_lines:
            raise PracticeFileError("SOURCE_TEXT: está vazio")
        if any("[[" in source_line for source_line in source_lines):
            raise PracticeFileError("o SOURCE_TEXT: não pode ter lacunas")
        source["text"] = "\n".join(source_lines)

    return {
        "topic": header["TOPIC"],
        "instructions": header["INSTRUCTIONS"],
        "verb": shared_verb,
        "source": source,
        "lines": text_lines,
        "example": example,
        "questions": questions,
    }


def _parse_dialogue_multiple_choice(text: str) -> dict:
    """
    Texto (ou diálogo) com lacunas, cada uma com 2 a 4 opções, das quais uma é
    a certa.

    Formato (depois do cabeçalho):

        TEXT:
        SAM: Hi, James! [[0]] time no see! How are you?
        JAMES: Hi, Sam. I'm fine, thanks. [[1]] lovely surprise!

        EXAMPLE: A=Much | B=Long | C=Very

        QUESTIONS:
        1: A=What a | B=What | C=How
        CLUE: "lovely surprise" is an adjective and a singular noun.

        ANSWERS: 0=B | 1=A

    Regras:
    - TEXT: logo a seguir ao cabeçalho, com as linhas lidas por
      _read_text_line (todas com falante ou todas sem);
    - as lacunas [[N]] aparecem por ordem no texto, a começar em 0 (o exemplo,
      mostrado resolvido) ou em 1, sem saltos nem repetidas; uma linha pode
      ter várias;
    - com [[0]], EXAMPLE: com as opções do exemplo logo a seguir ao TEXT:, sem
      CLUE:; sem [[0]], não há EXAMPLE:;
    - QUESTIONS: uma pergunta por lacuna a partir de 1, "N: A=… | B=…" (opções
      lidas por _read_options), seguida de CLUE:;
    - ANSWERS: a letra certa de cada lacuna, exemplo incluído.

    Returns:
        content = {"topic", "instructions",
                   "lines": [{"speaker": str | None, "text": str}],
                   "example": {"options": {letra: texto}, "answer"} | None,
                   "questions": [{"number", "options": {letra: texto}, "answer", "clue",}]}

    Raises:
        PracticeFileError: qualquer desvio a estas regras.
    """
    lines = _split_lines(text)
    header, index = _read_header(lines)

    text_lines: list[dict] = []
    gap_numbers: list[int] = []
    example: dict | None = None
    questions: list[dict] = []
    answers: dict[int, str] | None = None
    section: str | None = None

    for position in range(index, len(lines)):
        line = lines[position].strip()
        line_number = position + 1
        if not line:
            continue

        if line == "TEXT:":
            if section is not None:
                raise PracticeFileError(f"linha {line_number}: TEXT: repetido ou fora do sítio (logo a seguir ao cabeçalho)")
            section = "text"
            continue

        if line.startswith("EXAMPLE:"):
            if section != "text" or not text_lines:
                raise PracticeFileError(f"linha {line_number}: EXAMPLE: repetido, antes do TEXT: ou sem texto")
            example = {"options": _read_options(line[len("EXAMPLE:"):], line_number, "o EXAMPLE:"), "answer": None}
            section = "example"
            continue

        if line == "QUESTIONS:":
            if section not in ("text", "example") or not text_lines:
                raise PracticeFileError(f"linha {line_number}: QUESTIONS: repetido, antes do TEXT: ou sem texto")
            section = "questions"
            continue

        if section == "text":
            text_line = _read_text_line(line, line_number, text_lines)
            gap_numbers.extend(int(number) for number in GAP_MARKER.findall(text_line["text"]))
            text_lines.append(text_line)
            continue

        if line.startswith("ANSWERS:"):
            if section != "questions" or answers is not None:
                raise PracticeFileError(f"linha {line_number}: ANSWERS: repetido ou antes de QUESTIONS:")
            if questions and questions[-1]["clue"] is None:
                raise PracticeFileError(f"linha {line_number}: a pergunta {questions[-1]['number']} não tem CLUE:")
            answers = {}
            for key, value in _split_pairs(line[len("ANSWERS:"):], line_number):
                if not key.isdigit() or int(key) in answers:
                    raise PracticeFileError(f"linha {line_number}: número de pergunta inválido ou repetido em ANSWERS: {key!r}")
                answers[int(key)] = value
            section = "answers"
            continue

        if section is None:
            raise PracticeFileError(f"linha {line_number}: esperava TEXT: logo a seguir ao cabeçalho")
        if section != "questions":
            raise PracticeFileError(f"linha {line_number}: linha inesperada: {line!r}")

        match = NUMBERED_LINE.match(line)
        if match:
            if questions and questions[-1]["clue"] is None:
                raise PracticeFileError(f"linha {line_number}: a pergunta {questions[-1]['number']} não tem CLUE:")
            number = int(match.group(1))
            if number != len(questions) + 1:
                raise PracticeFileError(f"linha {line_number}: pergunta {number} fora de sequência (esperava {len(questions) + 1})")
            options = _read_options(match.group(2), line_number, f"a pergunta {number}")
            questions.append({"number": number, "options": options, "answer": None, "clue": None})
            continue

        if not questions:
            raise PracticeFileError(f"linha {line_number}: linha antes da primeira pergunta: {line!r}")
        current = questions[-1]

        if line.startswith("CLUE:"):
            clue = line[len("CLUE:"):].strip()
            if current["clue"] is not None or not clue:
                raise PracticeFileError(f"linha {line_number}: CLUE: vazio ou repetido na pergunta {current['number']}")
            current["clue"] = clue
            continue


        raise PracticeFileError(f"linha {line_number}: linha inesperada na pergunta {current['number']}: {line!r}")

    if section in (None, "text", "example") or not questions:
        raise PracticeFileError("sem TEXT: e QUESTIONS: ou sem perguntas")
    if questions[-1]["clue"] is None:
        raise PracticeFileError(f"a pergunta {questions[-1]['number']} não tem CLUE:")
    if answers is None:
        raise PracticeFileError("falta ANSWERS:")

    has_example = bool(gap_numbers) and gap_numbers[0] == 0
    if has_example != (example is not None):
        raise PracticeFileError("EXAMPLE: é obrigatório com a lacuna [[0]] e só com ela")
    expected_gaps = list(range(0 if has_example else 1, len(questions) + 1))
    if gap_numbers != expected_gaps:
        raise PracticeFileError(
            f"as lacunas do TEXT: têm de ser {expected_gaps} por esta ordem "
            f"(uma por pergunta, mais [[0]] se houver exemplo); encontrei {gap_numbers}"
        )
    unknown = sorted(set(answers) - set(expected_gaps))
    if unknown:
        raise PracticeFileError(f"ANSWERS: refere lacunas que não existem: {unknown}")

    for item in ([example] if example else []) + questions:
        number = item.get("number", 0)
        label = "do EXAMPLE:" if number == 0 else f"da pergunta {number}"
        answer = answers.get(number)
        if answer is None:
            raise PracticeFileError(f"falta a resposta {label} em ANSWERS:")
        if answer not in item["options"]:
            raise PracticeFileError(f"a resposta {label} ({answer}) não é uma das suas opções")
        item["answer"] = answer

    return {
        "topic": header["TOPIC"],
        "instructions": header["INSTRUCTIONS"],
        "lines": text_lines,
        "example": example,
        "questions": questions,
    }


def _read_letter_paragraphs(text: str) -> list[dict]:
    """
    Parágrafos de uma carta (separados por linhas vazias), cada um com o número
    que o livro lhe dá ("[N] " no início) ou None. As linhas de um parágrafo
    ficam juntas com "\n" (o fecho "Best wishes,\nElena" fica em duas linhas).

    Raises:
        PracticeFileError: número fora do início de um parágrafo, ou números
        que não contam de 1 sem saltos.
    """
    paragraphs = []
    for block in re.split(r"\n\s*\n", text):
        block_lines = block.split("\n")
        match = LETTER_PARAGRAPH_NUMBER.match(block_lines[0])
        if any(LETTER_PARAGRAPH_NUMBER.match(block_line) for block_line in block_lines[1:]):
            raise PracticeFileError("o número de parágrafo \"[N] \" só pode estar na primeira linha do parágrafo")
        if match:
            paragraphs.append({"number": int(match.group(1)), "text": "\n".join([match.group(2), *block_lines[1:]])})
        else:
            paragraphs.append({"number": None, "text": block})
    numbers = [paragraph["number"] for paragraph in paragraphs if paragraph["number"] is not None]
    if numbers != list(range(1, len(numbers) + 1)):
        raise PracticeFileError(f"os números dos parágrafos do texto têm de contar de 1 sem saltos (tem {numbers})")
    return paragraphs


def _parse_reading_multiple_choice(text: str) -> dict:
    """
    Texto de leitura (um email ou um artigo) seguido de perguntas de escolha
    múltipla, agrupadas em partes com instrução própria e exemplo opcional já
    resolvido.

    Formato (depois do cabeçalho):

        SOURCE_TYPE: email
        SOURCE_FROM: Nandeep
        SOURCE_TO: Hannah
        SOURCE_TEXT:
        Hi Hannah,

        I hope you're enjoying your stay in Boston.

        Nandeep

        PART: Select the correct answer.
        1:
        A=Nandeep is staying at a hotel. | B=... | C=...
        CLUE: "I'm staying with my aunt and uncle and my two cousins in Delhi."

        PART: Select True or False for each sentence.
        2: Nandeep mainly speaks in Hindi to his cousins.
        A=True | B=False
        CLUE: "I don't speak much Hindi, but they all speak English very well"

        ANSWERS: 1=C | 2=B

    Um artigo tem título em vez de remetente e destinatário:

        SOURCE_TYPE: article
        SOURCE_TITLE: Face-to-face texting
        SOURCE_TEXT:
        A lot of people think that technology brings people closer together ...

    Uma carta (em papel, sem a janela do email) só tem o texto, com a saudação
    e o fecho como parágrafos. Os parágrafos que o livro numera (porque as
    perguntas se referem a eles) começam por "[N] ":

        SOURCE_TYPE: letter
        SOURCE_TEXT:
        Dear Laila,

        Thanks for your letter.

        [1] Here is a photo of my family.

        [2] My dad's quite quiet, but he's very kind.

        Best wishes,
        Elena

    Um artigo também pode numerar os parágrafos com "[N] ", quando as
    perguntas se referem a eles ("Match paragraphs 1–6 with summaries a–f").

    Vários textos ("Read the two passages, then answer the questions"): um
    artigo pode trazer mais do que um par SOURCE_TITLE:/SOURCE_TEXT:, um a
    seguir ao outro; cada PART: diz então a que texto se refere, com TEXT: N
    (a contar de 1) logo a seguir:

        SOURCE_TYPE: article
        SOURCE_TITLE: Sign Language
        SOURCE_TEXT:
        Jonathon Ree's *I See A Voice* explores ...
        SOURCE_TITLE: Making Money on the Net
        SOURCE_TEXT:
        The Internet boom may be over ...

        PART: Select the answer which fits best according to the text.
        TEXT: 1
        1: The text's primary aim is to

    Uma parte de correspondência ("match paragraphs 1–6 with summaries a–f")
    dá as opções uma vez, em OPTIONS: logo a seguir à PART:; as perguntas da
    parte não têm linha de opções, o EXAMPLE: passa logo ao EXAMPLE_ANSWER:, e
    cada letra é a resposta de um só item (o exemplo incluído):

        PART: Select the summary that matches each paragraph. **Use each summary once.**
        OPTIONS: A=Challenges for language teachers | B=... | F=A reason for CLIL
        EXAMPLE: Paragraph 1
        EXAMPLE_ANSWER: C
        1: Paragraph 2
        CLUE: ...

    Regras:
    - SOURCE_TYPE: logo a seguir ao cabeçalho, com um de READING_SOURCE_TYPES;
      num email, SOURCE_FROM:, SOURCE_TO: (opcional) e SOURCE_TEXT:, por esta
      ordem; num artigo, SOURCE_TITLE: e SOURCE_TEXT:; numa carta, só
      SOURCE_TEXT:;
    - numa carta ou num artigo, os números "[N] " só no início de um
      parágrafo, a contar de 1 sem saltos;
    - com vários textos (só artigos), cada PART: tem TEXT: N logo a seguir, com
      o número de um dos textos; com um só texto, a PART: não leva TEXT:;
    - OPTIONS: opcional, logo a seguir à PART:, com 2 a 6 opções A–F por ordem;
      com ela, nem o EXAMPLE: nem as perguntas da parte levam linha de opções
      (ficam com as da parte), e as respostas da parte (e a do exemplo) são
      todas diferentes;
    - SOURCE_TEXT: continua até à primeira linha PART:; as linhas vazias
      separam parágrafos e ficam no texto (sem as do início e do fim); o texto
      não pode estar vazio, ter lacunas nem linhas de pergunta ("N:", CLUE:,
      ANSWERS:), que indicam uma PART: em falta;
    - PART: com a instrução do grupo de perguntas que se segue; cada parte tem
      pelo menos uma pergunta;
    - EXAMPLE: opcional, logo a seguir à PART:, com o enunciado, a linha de
      opções e EXAMPLE_ANSWER: com uma letra das opções; é mostrado resolvido e
      não conta como pergunta;
    - perguntas numeradas a partir de 1, sem saltos, seguidas entre partes;
      "N:" com o enunciado (opcional: numa pergunta só com opções fica vazio),
      a linha de opções (lidas por _read_options), CLUE: com a parte do texto
      que decide a resposta;
    - ANSWERS: a letra certa de cada pergunta.

    Returns:
        content = {"topic", "instructions",
                   "source": {"type": "email", "from", "to", "text"}
                             | {"type": "article", "title", "text", "paragraphs"?: [{"number": int | None, "text"}]}
                             | {"type": "letter", "text", "paragraphs": [{"number": int | None, "text"}]}
                             | {"type": "articles", "texts": [{"title", "text", "paragraphs"?}]},
                   "parts": [{"instructions", "example": {"stem", "options", "answer"} | None,
                              "each_once"?: True, "text"?: índice do texto}],
                   "questions": [{"number", "part", "stem" | None, "options": {letra: texto},
                                  "answer", "clue"}]}

        O email tem a forma do texto de origem dos exercícios de Writing do
        exame e do Progress Check, mostrado pelo mesmo bloco de email; "to"
        fica vazio sem SOURCE_TO:. Nos dois tipos, "text" tem os parágrafos
        separados por linhas vazias. "part" é o índice da parte em "parts".
        Um artigo só tem "paragraphs" quando os numera. Numa parte com
        OPTIONS:, "each_once" diz ao ecrã que uma letra usada fica indisponível
        nos outros itens.

    Raises:
        PracticeFileError: qualquer desvio a estas regras.
    """
    lines = _split_lines(text)
    header, index = _read_header(lines)

    source: dict = {"type": None, "text": None}
    source_lines: list[str] = []
    # Artigos: (título, linhas) de cada texto; source_lines é o do texto em curso.
    texts: list[tuple[str, list[str]]] = []
    parts: list[dict] = []
    questions: list[dict] = []
    answers: dict[int, str] | None = None
    section: str | None = None

    for position in range(index, len(lines)):
        raw_line = lines[position]
        line = raw_line.strip()
        line_number = position + 1

        if section == "source_text" and line.startswith("SOURCE_TITLE:") and source["type"] == "article":
            title = line[len("SOURCE_TITLE:"):].strip()
            if not title:
                raise PracticeFileError(f"linha {line_number}: SOURCE_TITLE: está vazio")
            source_lines = []
            texts.append((title, source_lines))
            section = "source_title"
            continue

        if section == "source_text" and not line.startswith("PART:"):
            if NUMBERED_LINE.match(line) or line.startswith(("CLUE:", "ANSWERS:")):
                raise PracticeFileError(f"linha {line_number}: falta PART: antes das perguntas (o SOURCE_TEXT: continua até à primeira PART:)")
            source_lines.append(line)
            continue

        if not line:
            continue

        if section in (None, "source_type", "source_from", "source_to", "source_title"):
            if section is None:
                if not line.startswith("SOURCE_TYPE:"):
                    raise PracticeFileError(f"linha {line_number}: esperava SOURCE_TYPE: logo a seguir ao cabeçalho")
                value = line[len("SOURCE_TYPE:"):].strip()
                if value not in READING_SOURCE_TYPES:
                    raise PracticeFileError(f"linha {line_number}: SOURCE_TYPE: tem de ser um de {sorted(READING_SOURCE_TYPES)}")
                if value == "email":
                    source = {"type": "email", "from": None, "to": "", "text": None}
                elif value == "article":
                    source = {"type": "article", "title": None, "text": None}
                else:
                    source = {"type": "letter", "text": None, "paragraphs": None}
                section = "source_type"
                continue
            ready_for_text = section in ("source_from", "source_to", "source_title") or (
                section == "source_type" and source["type"] == "letter"
            )
            if ready_for_text and line.startswith("SOURCE_TEXT:"):
                if line[len("SOURCE_TEXT:"):].strip():
                    raise PracticeFileError(f"linha {line_number}: o texto começa na linha a seguir a SOURCE_TEXT:")
                section = "source_text"
                continue
            if section == "source_from" and line.startswith("SOURCE_TO:"):
                source["to"] = line[len("SOURCE_TO:"):].strip()
                if not source["to"]:
                    raise PracticeFileError(f"linha {line_number}: SOURCE_TO: está vazio")
                section = "source_to"
                continue
            if section == "source_type" and source["type"] == "email" and line.startswith("SOURCE_FROM:"):
                source["from"] = line[len("SOURCE_FROM:"):].strip()
                if not source["from"]:
                    raise PracticeFileError(f"linha {line_number}: SOURCE_FROM: está vazio")
                section = "source_from"
                continue
            if section == "source_type" and source["type"] == "article" and line.startswith("SOURCE_TITLE:"):
                source["title"] = line[len("SOURCE_TITLE:"):].strip()
                if not source["title"]:
                    raise PracticeFileError(f"linha {line_number}: SOURCE_TITLE: está vazio")
                texts.append((source["title"], source_lines))
                section = "source_title"
                continue
            order = {
                "email": "SOURCE_TYPE, SOURCE_FROM, SOURCE_TO opcional e SOURCE_TEXT",
                "article": "SOURCE_TYPE, SOURCE_TITLE e SOURCE_TEXT",
                "letter": "SOURCE_TYPE e SOURCE_TEXT",
            }[source["type"]]
            raise PracticeFileError(f"linha {line_number}: linha fora de ordem no texto ({order}, por esta ordem): {line!r}")

        if line.startswith("PART:"):
            if section not in ("source_text", "questions"):
                raise PracticeFileError(f"linha {line_number}: PART: fora do sítio")
            if section == "questions":
                if not questions or questions[-1]["part"] != len(parts) - 1:
                    raise PracticeFileError(f"linha {line_number}: a parte anterior não tem perguntas")
                if questions[-1]["options"] is None or questions[-1]["clue"] is None:
                    raise PracticeFileError(f"linha {line_number}: a pergunta {questions[-1]['number']} não tem opções ou CLUE:")
            instructions = line[len("PART:"):].strip()
            if not instructions:
                raise PracticeFileError(f"linha {line_number}: PART: sem instrução")
            parts.append({"instructions": instructions, "example": None})
            section = "part_start"
            continue

        if line.startswith("TEXT:") and section == "part_start" and "text" not in parts[-1] and "options" not in parts[-1]:
            value = line[len("TEXT:"):].strip()
            if len(texts) < 2 or not value.isdigit() or not 1 <= int(value) <= len(texts):
                raise PracticeFileError(f"linha {line_number}: TEXT: só com vários textos, com o número de um deles (1 a {len(texts)})")
            parts[-1]["text"] = int(value) - 1
            continue

        if line.startswith("OPTIONS:"):
            if section != "part_start" or "options" in parts[-1]:
                raise PracticeFileError(f"linha {line_number}: OPTIONS: repetido ou fora do sítio (logo a seguir à PART:)")
            parts[-1]["options"] = _read_letter_options(line[len("OPTIONS:"):], line_number, "OPTIONS:", "ABCDEF")
            continue

        if line.startswith("EXAMPLE:"):
            if section != "part_start":
                raise PracticeFileError(f"linha {line_number}: EXAMPLE: só pode vir logo a seguir à PART: (ou às OPTIONS:)")
            stem = line[len("EXAMPLE:"):].strip()
            if not stem:
                raise PracticeFileError(f"linha {line_number}: EXAMPLE: está vazio")
            parts[-1]["example"] = {"stem": stem, "options": None, "answer": None}
            section = "example"
            continue

        if section == "example":
            if "options" in parts[-1]:
                parts[-1]["example"]["options"] = dict(parts[-1]["options"])
                section = "example_options"
            else:
                parts[-1]["example"]["options"] = _read_options(line, line_number, "o EXAMPLE:")
                section = "example_options"
                continue

        if section == "example_options":
            if not line.startswith("EXAMPLE_ANSWER:"):
                raise PracticeFileError(f"linha {line_number}: esperava EXAMPLE_ANSWER: a seguir às opções do EXAMPLE:")
            letter = line[len("EXAMPLE_ANSWER:"):].strip()
            if letter not in parts[-1]["example"]["options"]:
                raise PracticeFileError(f"linha {line_number}: EXAMPLE_ANSWER: ({letter}) não é uma das opções do EXAMPLE:")
            parts[-1]["example"]["answer"] = letter
            section = "questions"
            continue

        if section == "part_start":
            section = "questions"

        if line.startswith("ANSWERS:"):
            if section != "questions" or answers is not None:
                raise PracticeFileError(f"linha {line_number}: ANSWERS: repetido ou antes das perguntas")
            answers = {}
            for key, value in _split_pairs(line[len("ANSWERS:"):], line_number):
                if not key.isdigit() or int(key) in answers:
                    raise PracticeFileError(f"linha {line_number}: número de pergunta inválido ou repetido em ANSWERS: {key!r}")
                answers[int(key)] = value
            section = "answers"
            continue

        if section != "questions":
            raise PracticeFileError(f"linha {line_number}: linha inesperada: {line!r}")

        match = NUMBERED_LINE.match(line)
        if match:
            if questions and (questions[-1]["options"] is None or questions[-1]["clue"] is None):
                raise PracticeFileError(f"linha {line_number}: a pergunta {questions[-1]['number']} não tem opções ou CLUE:")
            number = int(match.group(1))
            if number != len(questions) + 1:
                raise PracticeFileError(f"linha {line_number}: pergunta {number} fora de sequência (esperava {len(questions) + 1})")
            stem = match.group(2).strip() or None
            shared = parts[-1].get("options")
            questions.append({
                "number": number, "part": len(parts) - 1, "stem": stem, "options": dict(shared) if shared else None,
                "answer": None, "clue": None,             })
            continue

        if not questions or questions[-1]["part"] != len(parts) - 1:
            raise PracticeFileError(f"linha {line_number}: linha antes da primeira pergunta da parte: {line!r}")
        current = questions[-1]

        if line.startswith("CLUE:"):
            clue = line[len("CLUE:"):].strip()
            if current["options"] is None or current["clue"] is not None or not clue:
                raise PracticeFileError(f"linha {line_number}: CLUE: vazio, repetido ou antes das opções na pergunta {current['number']}")
            current["clue"] = clue
            continue


        if current["options"] is not None:
            raise PracticeFileError(f"linha {line_number}: linha inesperada na pergunta {current['number']}: {line!r}")
        current["options"] = _read_options(line, line_number, f"a pergunta {current['number']}")

    if section in (None, "source_type", "source_from", "source_to", "source_title"):
        raise PracticeFileError("falta o texto (SOURCE_TYPE e SOURCE_TEXT)")
    if section in ("part_start", "example", "example_options"):
        raise PracticeFileError("a última parte não tem perguntas")
    if not parts:
        raise PracticeFileError("sem PART: nem perguntas")
    if not questions or questions[-1]["part"] != len(parts) - 1:
        raise PracticeFileError("a última parte não tem perguntas")
    if questions[-1]["options"] is None or questions[-1]["clue"] is None:
        raise PracticeFileError(f"a pergunta {questions[-1]['number']} não tem opções ou CLUE:")
    if answers is None:
        raise PracticeFileError("falta ANSWERS:")

    def finish_text(text_lines: list[str], text_source: dict) -> dict:
        """Fecha o SOURCE_TEXT: junta as linhas, recusa lacunas e numera os parágrafos quando é caso disso."""
        while text_lines and not text_lines[-1]:
            text_lines.pop()
        while text_lines and not text_lines[0]:
            text_lines.pop(0)
        if not text_lines:
            raise PracticeFileError("SOURCE_TEXT: está vazio")
        text_source["text"] = "\n".join(text_lines)
        if "[[" in text_source["text"]:
            raise PracticeFileError("o SOURCE_TEXT: não pode ter lacunas")
        numbered = any(LETTER_PARAGRAPH_NUMBER.match(source_line) for source_line in text_lines)
        if text_source["type"] == "letter" or (text_source["type"] == "article" and numbered):
            text_source["paragraphs"] = _read_letter_paragraphs(text_source["text"])
            text_source["text"] = "\n\n".join(paragraph["text"] for paragraph in text_source["paragraphs"])
        elif numbered:
            raise PracticeFileError("números de parágrafo \"[N] \" só numa carta ou num artigo")
        return text_source

    if len(texts) > 1:
        source = {
            "type": "articles",
            "texts": [
                {key: value for key, value in finish_text(text_lines, {"type": "article", "title": title, "text": None}).items() if key != "type"}
                for title, text_lines in texts
            ],
        }
        missing_text = [index + 1 for index, part in enumerate(parts) if "text" not in part]
        if missing_text:
            raise PracticeFileError(f"com vários textos, cada PART: diz a que texto se refere (TEXT: N); faltam as partes {missing_text}")
    else:
        source = finish_text(source_lines, source)

    unknown = sorted(set(answers) - {question["number"] for question in questions})
    if unknown:
        raise PracticeFileError(f"ANSWERS: refere perguntas que não existem: {unknown}")
    for question in questions:
        label = f"da pergunta {question['number']}"
        answer = answers.get(question["number"])
        if answer is None:
            raise PracticeFileError(f"falta a resposta {label} em ANSWERS:")
        if answer not in question["options"]:
            raise PracticeFileError(f"a resposta {label} ({answer}) não é uma das suas opções")
        question["answer"] = answer

    for part_index, part in enumerate(parts):
        if "options" not in part:
            continue
        del part["options"]
        part["each_once"] = True
        used = [question["answer"] for question in questions if question["part"] == part_index]
        if part["example"]:
            used.append(part["example"]["answer"])
        if len(set(used)) != len(used):
            raise PracticeFileError(
                f"parte {part_index + 1}: com OPTIONS:, cada letra só pode ser a resposta de um item (o exemplo incluído)"
            )

    return {
        "topic": header["TOPIC"],
        "instructions": header["INSTRUCTIONS"],
        "source": source,
        "parts": parts,
        "questions": questions,
    }


# Letras das opções de um exercício de associação, por ordem.
MATCHING_LETTERS = "ABCDEFGHIJK"


def _read_letter_options(line: str, line_number: int, item: str, letters: str) -> dict[str, str]:
    """
    Lê uma linha de opções "A=texto | B=texto | ..." com letras seguidas de
    `letters` (de 2 até todas).

    Raises:
        PracticeFileError: menos de 2 opções, mais do que as letras dadas,
        letras fora de ordem ou textos repetidos.
    """
    options = _split_pairs(line, line_number)
    given = [letter for letter, _ in options]
    texts = [option for _, option in options]
    if not 2 <= len(options) <= len(letters) or given != list(letters[: len(options)]):
        raise PracticeFileError(
            f"linha {line_number}: {item} precisa de 2 a {len(letters)} opções {', '.join(letters)} por ordem"
        )
    if len(set(texts)) != len(texts):
        raise PracticeFileError(f"linha {line_number}: opções repetidas ({item})")
    return dict(options)


def _parse_matching(text: str) -> dict:
    """
    Correspondência: cada item (pergunta, frase, expressão) liga-se a uma das
    opções A–K, listadas uma vez. Cada opção serve no máximo um item (o
    exemplo incluído); pode haver opções a mais, que não são resposta de
    nenhum.

    Formato (depois do cabeçalho):

        OPTIONS: A=Something to do with our Internet connection. | B=Well, words to that effect. | ...
        EXCHANGE: yes

        EXAMPLE: Who lent you this book?
        EXAMPLE_ANSWER: E

        QUESTIONS:
        1: Can I borrow one of these pencils?
        CLUE: ...

        ANSWERS: 1=D | 2=B | ...

    Com material de referência (os diálogos de onde vêm as opções: "which of
    the underlined parts could each phrase replace?"), DIALOGUES: vem logo a
    seguir a OPTIONS:, com as falas "FALANTE: texto" e uma linha vazia entre
    diálogos; as partes sublinhadas escrevem-se __assim__ e são, pela ordem,
    os textos das opções A, B, C…:

        OPTIONS: A=I'm afraid | B=Oh, I'm awfully sorry | ...
        DIALOGUES:
        A: Hello?
        B: Hello. Can I speak to Barbara, please?
        A: __I'm afraid__ you've got the wrong number.

        A: Accounts department.

    Regras:
    - OPTIONS: logo a seguir ao cabeçalho, com 2 a 11 opções A–K por ordem,
      sem textos repetidos;
    - DIALOGUES: opcional, logo a seguir a OPTIONS: (sem EXCHANGE:), até ao
      EXAMPLE: ou a QUESTIONS:; cada parte sublinhada é, pela ordem, o texto da
      opção seguinte, e todas as opções estão sublinhadas;
    - EXCHANGE: opcional, logo a seguir a OPTIONS:, só com \"yes\": cada item e a
      sua opção são uma troca de falas (pergunta e resposta), mostrada no fim
      como diálogo A/B;
    - EXAMPLE: e EXAMPLE_ANSWER: opcionais, antes de QUESTIONS:; o exemplo é
      mostrado resolvido, a sua letra fica usada e não conta como pergunta;
    - perguntas numeradas a partir de 1, sem saltos, cada uma com texto e
      CLUE:;
    - ANSWERS: uma letra de OPTIONS: por pergunta; nenhuma letra se repete
      nem é a do exemplo.

    Returns:
        content = {"topic", "instructions", "options": {letra: texto},
                   "exchange": bool,
                   "dialogues": [[{"speaker", "text"}]] | None,
                   "example": {"stem", "answer"} | None,
                   "questions": [{"number", "stem", "answer", "clue"}]}

    Raises:
        PracticeFileError: qualquer desvio a estas regras.
    """
    lines = _split_lines(text)
    header, index = _read_header(lines)

    options: dict[str, str] | None = None
    exchange = False
    dialogues: list[list[dict]] | None = None
    example: dict | None = None
    questions: list[dict] = []
    answers: dict[int, str] | None = None
    section: str | None = None

    def close_question(line_number: int | None) -> None:
        """Recusa a pergunta anterior se ficou sem CLUE:."""
        if questions and questions[-1]["clue"] is None:
            where = f"linha {line_number}: " if line_number else ""
            raise PracticeFileError(f"{where}a pergunta {questions[-1]['number']} não tem CLUE:")

    for position in range(index, len(lines)):
        line = lines[position].strip()
        line_number = position + 1
        if section == "dialogues" and not line.startswith(("EXAMPLE:", "QUESTIONS:")):
            if not line:
                if dialogues[-1]:
                    dialogues.append([])
                continue
            match = SPEAKER_LINE.match(line)
            if not match:
                raise PracticeFileError(f"linha {line_number}: fala dos DIALOGUES: sem o formato \"FALANTE: texto\"")
            dialogues[-1].append({"speaker": match.group(1), "text": match.group(2).strip()})
            continue
        if not line:
            continue

        if line == "DIALOGUES:":
            if section != "options" or exchange or dialogues is not None:
                raise PracticeFileError(f"linha {line_number}: DIALOGUES: repetido ou fora do sítio (logo a seguir a OPTIONS:, sem EXCHANGE:)")
            dialogues = [[]]
            section = "dialogues"
            continue

        if section is None:
            if not line.startswith("OPTIONS:"):
                raise PracticeFileError(f"linha {line_number}: esperava OPTIONS: logo a seguir ao cabeçalho")
            options = _read_letter_options(line[len("OPTIONS:"):], line_number, "OPTIONS:", MATCHING_LETTERS)
            section = "options"
            continue

        if line.startswith("EXCHANGE:"):
            if section != "options" or exchange:
                raise PracticeFileError(f"linha {line_number}: EXCHANGE: repetido ou fora do sítio (logo a seguir a OPTIONS:)")
            if line[len("EXCHANGE:"):].strip() != "yes":
                raise PracticeFileError(f"linha {line_number}: EXCHANGE: só aceita \"yes\"")
            exchange = True
            continue

        if line.startswith("EXAMPLE:"):
            if section not in ("options", "dialogues") or example is not None:
                raise PracticeFileError(f"linha {line_number}: EXAMPLE: repetido ou fora do sítio (antes de QUESTIONS:)")
            stem = line[len("EXAMPLE:"):].strip()
            if not stem:
                raise PracticeFileError(f"linha {line_number}: EXAMPLE: está vazio")
            example = {"stem": stem, "answer": None}
            section = "example"
            continue

        if line.startswith("EXAMPLE_ANSWER:"):
            if section != "example":
                raise PracticeFileError(f"linha {line_number}: EXAMPLE_ANSWER: só logo a seguir a EXAMPLE:")
            letter = line[len("EXAMPLE_ANSWER:"):].strip()
            if letter not in options:
                raise PracticeFileError(f"linha {line_number}: EXAMPLE_ANSWER: ({letter}) não é uma letra de OPTIONS:")
            example["answer"] = letter
            section = "options_done"
            continue

        if line == "QUESTIONS:":
            if section not in ("options", "options_done", "dialogues"):
                raise PracticeFileError(f"linha {line_number}: QUESTIONS: repetido ou fora do sítio (o EXAMPLE: precisa de EXAMPLE_ANSWER:)")
            section = "questions"
            continue

        if line.startswith("ANSWERS:"):
            if section != "questions" or answers is not None:
                raise PracticeFileError(f"linha {line_number}: ANSWERS: repetido ou antes de QUESTIONS:")
            close_question(line_number)
            answers = {}
            for key, value in _split_pairs(line[len("ANSWERS:"):], line_number):
                if not key.isdigit() or int(key) in answers:
                    raise PracticeFileError(f"linha {line_number}: número de pergunta inválido ou repetido em ANSWERS: {key!r}")
                answers[int(key)] = value
            section = "answers"
            continue

        if section != "questions":
            raise PracticeFileError(f"linha {line_number}: linha inesperada: {line!r}")

        match = NUMBERED_LINE.match(line)
        if match:
            close_question(line_number)
            number = int(match.group(1))
            if number != len(questions) + 1:
                raise PracticeFileError(f"linha {line_number}: pergunta {number} fora de sequência (esperava {len(questions) + 1})")
            stem = match.group(2).strip()
            if not stem:
                raise PracticeFileError(f"linha {line_number}: a pergunta {number} não tem texto")
            questions.append({"number": number, "stem": stem, "answer": None, "clue": None})
            continue

        if not questions:
            raise PracticeFileError(f"linha {line_number}: linha antes da primeira pergunta: {line!r}")
        current = questions[-1]
        if line.startswith("CLUE:"):
            clue = line[len("CLUE:"):].strip()
            if current["clue"] is not None or not clue:
                raise PracticeFileError(f"linha {line_number}: CLUE: vazio ou repetido na pergunta {current['number']}")
            current["clue"] = clue
            continue
        raise PracticeFileError(f"linha {line_number}: linha inesperada na pergunta {current['number']}: {line!r}")

    if options is None:
        raise PracticeFileError("falta OPTIONS:")
    if section == "example":
        raise PracticeFileError("falta EXAMPLE_ANSWER:")
    if dialogues is not None:
        while dialogues and not dialogues[-1]:
            dialogues.pop()
        if not dialogues:
            raise PracticeFileError("DIALOGUES: está vazio")
        underlined = [part for dialogue in dialogues for line in dialogue for part in UNDERLINE_MARKUP.findall(line["text"])]
        if underlined != list(options.values()):
            raise PracticeFileError(
                f"as partes sublinhadas dos DIALOGUES: têm de ser, pela ordem, os textos das OPTIONS: (tem {underlined})"
            )
    if not questions:
        raise PracticeFileError("sem QUESTIONS: ou sem perguntas")
    if answers is None:
        raise PracticeFileError("falta ANSWERS:")

    numbers = {question["number"] for question in questions}
    unknown = sorted(set(answers) - numbers)
    if unknown:
        raise PracticeFileError(f"ANSWERS: refere perguntas que não existem: {unknown}")
    missing = sorted(numbers - set(answers))
    if missing:
        raise PracticeFileError(f"faltam respostas em ANSWERS: {missing}")
    outside = sorted({letter for letter in answers.values() if letter not in options})
    if outside:
        raise PracticeFileError(f"respostas que não são letras de OPTIONS: {outside}")
    used = list(answers.values()) + ([example["answer"]] if example else [])
    if len(set(used)) != len(used):
        raise PracticeFileError("cada letra de OPTIONS: só pode ser a resposta de um item (o exemplo incluído)")
    if len(questions) + (1 if example else 0) > len(options):
        raise PracticeFileError("há mais itens do que opções")

    for question in questions:
        question["answer"] = answers[question["number"]]

    return {
        "topic": header["TOPIC"],
        "instructions": header["INSTRUCTIONS"],
        "options": options,
        "exchange": exchange,
        "dialogues": dialogues,
        "example": example,
        "questions": questions,
    }


def _parse_statement_choice(text: str) -> dict:
    """
    Frases soltas, cada uma com a mesma escolha (por exemplo, se um conselho é
    bom ou mau, ou verdadeiro ou falso sem texto de leitura), mostradas numa
    tabela: uma linha por frase e uma coluna por opção.

    Formato (depois do cabeçalho):

        HEADING: When you're writing an article …
        OPTIONS: A=Good | B=Bad
        EXAMPLE: plan the structure of your article before you start writing it.
        EXAMPLE_ANSWER: A
        1: write the article in your own language first, then translate it.
        CLUE: Thinking in English from the start makes the article sound natural.
        2: include questions to engage the reader.
        CLUE: A question makes the reader think about the topic.

        ANSWERS: 1=B | 2=A

    Regras:
    - HEADING: o título da coluna das frases (como no livro), logo a seguir ao
      cabeçalho e não vazio;
    - OPTIONS: as opções comuns a todas as frases, 2 a 4, lidas por
      _read_options; são os títulos das outras colunas;
    - EXAMPLE: opcional, logo a seguir a OPTIONS:, com a frase e
      EXAMPLE_ANSWER: com uma letra das opções; é mostrado resolvido e não conta
      como pergunta;
    - frases numeradas a partir de 1, sem saltos, cada uma com CLUE: (o que a
      decide);
    - ANSWERS: a letra certa de cada frase.

    Returns:
        content = {"topic", "instructions", "heading",
                   "options": {letra: texto},
                   "example": {"stem", "answer"} | None,
                   "questions": [{"number", "stem", "options", "answer", "clue",}]}

        Cada pergunta leva as opções comuns, para ser corrigida e mostrada como
        as outras perguntas de escolha.

    Raises:
        PracticeFileError: qualquer desvio a estas regras.
    """
    lines = _split_lines(text)
    header, index = _read_header(lines)

    heading: str | None = None
    options: dict[str, str] | None = None
    example: dict | None = None
    questions: list[dict] = []
    answers: dict[int, str] | None = None
    # None → heading → options → example → example_answer → questions → answers
    section: str | None = None

    def close_question(line_number: int | None) -> None:
        """Recusa a frase anterior se ficou sem CLUE:."""
        if questions and questions[-1]["clue"] is None:
            where = f"linha {line_number}: " if line_number else ""
            raise PracticeFileError(f"{where}a frase {questions[-1]['number']} não tem CLUE:")

    for position in range(index, len(lines)):
        line = lines[position].strip()
        line_number = position + 1
        if not line:
            continue

        if section is None:
            if not line.startswith("HEADING:"):
                raise PracticeFileError(f"linha {line_number}: esperava HEADING: logo a seguir ao cabeçalho")
            heading = line[len("HEADING:"):].strip()
            if not heading:
                raise PracticeFileError(f"linha {line_number}: HEADING: está vazio")
            section = "heading"
            continue

        if section == "heading":
            if not line.startswith("OPTIONS:"):
                raise PracticeFileError(f"linha {line_number}: esperava OPTIONS: a seguir a HEADING:")
            options = _read_options(line[len("OPTIONS:"):], line_number, "OPTIONS:")
            section = "options"
            continue

        if line.startswith("EXAMPLE:"):
            if section != "options":
                raise PracticeFileError(f"linha {line_number}: EXAMPLE: só pode vir logo a seguir a OPTIONS:")
            stem = line[len("EXAMPLE:"):].strip()
            if not stem:
                raise PracticeFileError(f"linha {line_number}: EXAMPLE: está vazio")
            example = {"stem": stem, "answer": None}
            section = "example"
            continue

        if section == "example":
            if not line.startswith("EXAMPLE_ANSWER:"):
                raise PracticeFileError(f"linha {line_number}: esperava EXAMPLE_ANSWER: a seguir ao EXAMPLE:")
            letter = line[len("EXAMPLE_ANSWER:"):].strip()
            if letter not in options:
                raise PracticeFileError(f"linha {line_number}: EXAMPLE_ANSWER: ({letter}) não é uma das OPTIONS:")
            example["answer"] = letter
            section = "questions"
            continue

        if section == "options":
            section = "questions"

        if line.startswith("ANSWERS:"):
            if section != "questions" or answers is not None or not questions:
                raise PracticeFileError(f"linha {line_number}: ANSWERS: repetido ou antes das frases")
            close_question(line_number)
            answers = {}
            for key, value in _split_pairs(line[len("ANSWERS:"):], line_number):
                if not key.isdigit() or int(key) in answers:
                    raise PracticeFileError(f"linha {line_number}: número de frase inválido ou repetido em ANSWERS: {key!r}")
                answers[int(key)] = value
            section = "answers"
            continue

        if section != "questions":
            raise PracticeFileError(f"linha {line_number}: linha inesperada: {line!r}")

        match = NUMBERED_LINE.match(line)
        if match:
            close_question(line_number)
            number = int(match.group(1))
            if number != len(questions) + 1:
                raise PracticeFileError(f"linha {line_number}: frase {number} fora de sequência (esperava {len(questions) + 1})")
            stem = match.group(2).strip()
            if not stem:
                raise PracticeFileError(f"linha {line_number}: a frase {number} está vazia")
            questions.append({
                "number": number, "stem": stem, "options": dict(options),
                "answer": None, "clue": None,             })
            continue

        if not questions:
            raise PracticeFileError(f"linha {line_number}: linha antes da primeira frase: {line!r}")
        current = questions[-1]

        if line.startswith("CLUE:"):
            clue = line[len("CLUE:"):].strip()
            if current["clue"] is not None or not clue:
                raise PracticeFileError(f"linha {line_number}: CLUE: vazio ou repetido na frase {current['number']}")
            current["clue"] = clue
            continue


        raise PracticeFileError(f"linha {line_number}: linha inesperada na frase {current['number']}: {line!r}")

    if heading is None or options is None:
        raise PracticeFileError("faltam HEADING: e OPTIONS:")
    if section == "example":
        raise PracticeFileError("falta EXAMPLE_ANSWER:")
    if not questions:
        raise PracticeFileError("sem frases")
    if answers is None:
        raise PracticeFileError("falta ANSWERS:")

    unknown = sorted(set(answers) - {question["number"] for question in questions})
    if unknown:
        raise PracticeFileError(f"ANSWERS: refere frases que não existem: {unknown}")
    for question in questions:
        label = f"da frase {question['number']}"
        answer = answers.get(question["number"])
        if answer is None:
            raise PracticeFileError(f"falta a resposta {label} em ANSWERS:")
        if answer not in question["options"]:
            raise PracticeFileError(f"a resposta {label} ({answer}) não é uma das OPTIONS:")
        question["answer"] = answer

    return {
        "topic": header["TOPIC"],
        "instructions": header["INSTRUCTIONS"],
        "heading": heading,
        "options": options,
        "example": example,
        "questions": questions,
    }


def _read_source_sections(source_lines: list[str]) -> list[dict]:
    """
    Divide as linhas de um SOURCE_TEXT em secções, separadas por linhas
    vazias. A primeira linha de uma secção pode ser o título a negrito
    (**...**); as restantes linhas são o texto, juntas com "\n".

    Raises:
        PracticeFileError: texto vazio, lacunas, título vazio, título fora da
        primeira linha de uma secção ou título sem texto.
    """
    if any("[[" in line for line in source_lines):
        raise PracticeFileError("o SOURCE_TEXT: não pode ter lacunas")
    blocks: list[list[str]] = []
    current: list[str] = []
    for line in source_lines:
        if line:
            current.append(line)
        elif current:
            blocks.append(current)
            current = []
    if current:
        blocks.append(current)
    if not blocks:
        raise PracticeFileError("SOURCE_TEXT: está vazio")

    sections: list[dict] = []
    for block in blocks:
        match = SECTION_HEADING.match(block[0])
        heading = match.group(1).strip() if match else None
        body = block[1:] if match else block
        misplaced = next((line for line in body if SECTION_HEADING.match(line)), None)
        if misplaced is not None:
            raise PracticeFileError(f"SOURCE_TEXT: título fora da primeira linha da secção: {misplaced!r}")
        if heading == "":
            raise PracticeFileError(f"SOURCE_TEXT: título vazio: {block[0]!r}")
        if heading is not None and not body:
            raise PracticeFileError(f"SOURCE_TEXT: título sem texto: {block[0]!r}")
        sections.append({"heading": heading, "text": "\n".join(body)})
    return sections


def _read_fact_file_line(line: str, line_number: int, position: int) -> dict:
    """Uma linha \"Campo: valor\" de uma ficha, com o campo de FACT_FILE_LABELS nessa posição."""
    expected = FACT_FILE_LABELS[position]
    label = next((spelling for spelling in FACT_FILE_LABEL_SPELLINGS.get(expected, (expected,))
                  if line.startswith(f"{spelling}:")), None)
    if label is None:
        raise PracticeFileError(f"linha {line_number}: a ficha precisa de \"{expected}: valor\" nesta linha (campos {list(FACT_FILE_LABELS)}, por esta ordem)")
    value = line[len(label) + 1:].strip()
    if not value:
        raise PracticeFileError(f"linha {line_number}: {expected} sem valor na ficha")
    return {"label": label, "value": value}


def _parse_guided_writing(text: str) -> dict:
    """
    Tarefa de escrita aberta (sem resposta fixa), com tópicos opcionais e um
    texto de apoio opcional a que a tarefa se refere.

    Formato (depois do cabeçalho):

        SOURCE_TYPE: article
        SOURCE_TITLE: Working abroad: is it for you?
        SOURCE_TEXT:
        Are you looking for a new challenge at work?

        **Emma, 27, Mexico City**
        I work as an English teacher in Mexico City.

        TASK: Write a paragraph about the advantages and disadvantages of living and working abroad. Think about:
        - family and friends
        - the stories in the article

    Uma carta como modelo (sem título nem números de parágrafo, como uma
    carta normal) e um perfil com a ficha pessoal do livro:

        SOURCE_TYPE: letter
        SOURCE_TEXT:
        Dear Laila,
        ...

        SOURCE_TYPE: profile
        SOURCE_TITLE: Personal profile
        SOURCE_FACT_FILE:
        Name: Andrea Rossi
        Age: 20
        ...
        SOURCE_TEXT:
        This is Andrea Rossi. He's 20 years old ...

    Uma tarefa pode dar uma ficha para o aluno transformar em texto (FACT_FILE:
    a seguir à TASK: e aos tópicos), com os mesmos campos.

    Um comentário num fórum escreve-se como resposta a um post: o post vem na
    tarefa (FORUM_POST_*, depois de WORD_COUNT:) e o aluno escreve no campo de
    comentário desse post; o modelo é outro comentário, com o título do post a
    que responde em SOURCE_TITLE::

        SOURCE_TYPE: comment
        SOURCE_TITLE: ONLINE COURSES ARE A WASTE OF MONEY
        SOURCE_TEXT:
        I have to say, I'm in two minds about this. ...

        TASK: Read the post on a web forum. Write a comment ...
        WORD_COUNT: five or six sentences
        FORUM_POST_TITLE: IN THE FUTURE, WE WON'T NEED TEACHERS
        FORUM_POST_LIKES: 27
        FORUM_POST_COMMENTS: 9
        FORUM_POST_TEXT:
        Over the last 20 years, the Internet has developed ...

        We can also access micro-teaching ...

    Uma tarefa que responde a um excerto ("You have read the following in a
    national newspaper... write a letter to the editor") traz o excerto em
    TASK_TEXT:, logo a seguir à TASK:, com o texto a começar na linha seguinte
    e os parágrafos separados por linhas vazias, até aos tópicos, FACT_FILE:,
    WORD_COUNT: ou POSSIBLE_ANSWER:. O ecrã mostra-o num cartão de citação:

        TASK: You have read the following in a magazine ... Write a letter to the editor.
        TASK_TEXT:
        Online translation tools have made learning foreign languages a waste of time.
        - What do you have to write?

    Regras:
    - o texto de apoio é opcional; quando existe, vem logo a seguir ao
      cabeçalho com SOURCE_TYPE: (um de WRITING_SOURCE_TYPES), SOURCE_TITLE: e
      SOURCE_TEXT:, por esta ordem e sem valores vazios. Uma carta não tem
      SOURCE_TITLE: e não leva números de parágrafo; um perfil leva
      SOURCE_FACT_FILE: entre SOURCE_TITLE: e SOURCE_TEXT:; um comentário
      ("comment") tem SOURCE_TITLE: com o título do post a que responde e não
      leva títulos de secção nem números de parágrafo;
    - uma ficha (SOURCE_FACT_FILE: ou FACT_FILE:) tem uma linha "Campo: valor"
      por cada campo de FACT_FILE_LABELS, por essa ordem, sem valores vazios
      (o "Hometown" pode escrever-se "Home town", como no britânico);
    - SOURCE_TEXT: continua até à linha TASK:; é dividido em secções pelas
      linhas vazias; uma secção pode abrir com o título a negrito numa linha
      própria (**...**), seguido do texto; um título só é aceite na primeira
      linha de uma secção e nunca sem texto; o texto não pode estar vazio nem
      ter lacunas;
    - TASK: obrigatório e não vazio, com o enunciado da tarefa como no livro
      (a instrução da app fica em INSTRUCTIONS);
    - depois de TASK:, linhas "- tópico" (os pontos a incluir ou em que pensar),
      sem tópicos vazios nem repetidos, e, opcionais, FACT_FILE: (a ficha
      dada pela tarefa), WORD_COUNT: (o
      comprimento pedido, como no livro), o post do fórum (FORUM_POST_TITLE:,
      FORUM_POST_LIKES: e FORUM_POST_COMMENTS: com números inteiros, e
      FORUM_POST_TEXT:, por esta ordem, com o texto a começar na linha seguinte
      e os parágrafos separados por linhas vazias, até POSSIBLE_ANSWER: ou ao
      fim do ficheiro) e POSSIBLE_ANSWER: (a resposta possível
      da chave, quando existe; o texto começa na linha seguinte e vai até ao fim
      do ficheiro).

    Returns:
        content = {"topic", "instructions",
                   "source": {"type": "article" | "letter" | "profile", "title": str | None,
                              "fact_file": [{"label", "value"}] (só no perfil),
                              "sections": [{"heading": str | None, "text": str}]} | None,
                   "task", "task_text": [parágrafo] | None, "notes": [tópico] | None,
                   "fact_file": [{"label", "value"}] | None,
                   "word_count": str, "possible_answer": str | None,
                   "forum_post": {"title", "likes": int, "comments": int, "paragraphs": [texto]} | None}

        Cada secção é um parágrafo sem título ({"heading": None}) ou um bloco
        com título (por exemplo, o perfil de uma pessoa num artigo); as linhas
        de uma secção ficam separadas por "\n" no "text". O frontend mostra
        as secções sem ter de interpretar o texto.

        "task" e "notes" têm os nomes do Writing guiado do exame e do Progress
        Check (TASK: seguido de linhas "- ").

    Raises:
        PracticeFileError: qualquer desvio a estas regras.
    """
    lines = _split_lines(text)
    header, index = _read_header(lines)

    source: dict | None = None
    source_lines: list[str] = []
    task: str | None = None
    notes: list[str] = []
    fact_file: list[dict] | None = None
    word_count: str | None = None
    possible_answer: list[str] | None = None
    section: str | None = None
    # Ficha a ser lida (a do perfil ou a da tarefa) e a secção a que se volta.
    reading_fact_file: list[dict] | None = None
    forum_post: dict | None = None
    forum_lines: list[str] = []
    task_text: list[str] | None = None

    for position in range(index, len(lines)):
        line = lines[position].strip()
        line_number = position + 1

        if section == "source_text" and not line.startswith("TASK:"):
            source_lines.append(line)
            continue

        if section == "task_text":
            if line.startswith(("- ", "FACT_FILE:", "WORD_COUNT:", "POSSIBLE_ANSWER:", "FORUM_POST_")):
                section = "task"
            elif line.startswith(("TASK:", "TASK_TEXT:", "SOURCE_")):
                raise PracticeFileError(f"linha {line_number}: linha fora do sítio dentro de TASK_TEXT: {line!r}")
            else:
                task_text.append(line)
                continue

        if section == "forum_text" and not line.startswith("POSSIBLE_ANSWER:"):
            if line.startswith(("TASK:", "WORD_COUNT:", "FORUM_POST_")):
                raise PracticeFileError(f"linha {line_number}: linha fora do sítio dentro de FORUM_POST_TEXT: {line!r}")
            forum_lines.append(line)
            continue

        if section == "possible_answer" and not line.startswith(("TASK:", "WORD_COUNT:")):
            possible_answer.append(lines[position].rstrip())
            continue

        if not line:
            continue

        if section in ("source_fact_file", "task_fact_file") and len(reading_fact_file) < len(FACT_FILE_LABELS):
            reading_fact_file.append(_read_fact_file_line(line, line_number, len(reading_fact_file)))
            continue

        if section is None and line.startswith("SOURCE_TYPE:"):
            value = line[len("SOURCE_TYPE:"):].strip()
            if value not in WRITING_SOURCE_TYPES:
                raise PracticeFileError(f"linha {line_number}: SOURCE_TYPE: tem de ser um de {sorted(WRITING_SOURCE_TYPES)}")
            source = {"type": value, "title": None, "sections": None}
            if value == "profile":
                source["fact_file"] = None
            section = "source_type"
            continue

        if section == "source_type" and source["type"] == "letter":
            if not line.startswith("SOURCE_TEXT:"):
                raise PracticeFileError(f"linha {line_number}: esperava SOURCE_TEXT: (uma carta não tem SOURCE_TITLE:)")
            if line[len("SOURCE_TEXT:"):].strip():
                raise PracticeFileError(f"linha {line_number}: o texto começa na linha a seguir a SOURCE_TEXT:")
            section = "source_text"
            continue

        if section == "source_title" and source["type"] == "profile" and source["fact_file"] is None:
            if not line.startswith("SOURCE_FACT_FILE:") or line[len("SOURCE_FACT_FILE:"):].strip():
                raise PracticeFileError(
                    f"linha {line_number}: esperava SOURCE_FACT_FILE: sozinho na linha (um perfil leva a ficha antes de SOURCE_TEXT:)"
                )
            source["fact_file"] = reading_fact_file = []
            section = "source_fact_file"
            continue

        if section == "source_fact_file":
            section = "source_title"

        if section == "source_type":
            if not line.startswith("SOURCE_TITLE:"):
                raise PracticeFileError(f"linha {line_number}: esperava SOURCE_TITLE: (SOURCE_TYPE, SOURCE_TITLE e SOURCE_TEXT por esta ordem)")
            source["title"] = line[len("SOURCE_TITLE:"):].strip()
            if not source["title"]:
                raise PracticeFileError(f"linha {line_number}: SOURCE_TITLE: está vazio")
            section = "source_title"
            continue

        if section == "source_title":
            if not line.startswith("SOURCE_TEXT:"):
                raise PracticeFileError(f"linha {line_number}: esperava SOURCE_TEXT: (SOURCE_TYPE, SOURCE_TITLE e SOURCE_TEXT por esta ordem)")
            if line[len("SOURCE_TEXT:"):].strip():
                raise PracticeFileError(f"linha {line_number}: o texto começa na linha a seguir a SOURCE_TEXT:")
            section = "source_text"
            continue

        if line.startswith("TASK:"):
            if section not in (None, "source_text"):
                raise PracticeFileError(f"linha {line_number}: TASK: repetido ou fora do sítio")
            task = line[len("TASK:"):].strip()
            if not task:
                raise PracticeFileError(f"linha {line_number}: TASK: está vazio")
            section = "task"
            continue

        if section == "task_fact_file":
            section = "task"

        if line.startswith("TASK_TEXT:"):
            if section != "task" or task_text is not None or notes or fact_file is not None or word_count is not None:
                raise PracticeFileError(f"linha {line_number}: TASK_TEXT: repetido ou fora do sítio (logo a seguir à TASK:)")
            if line[len("TASK_TEXT:"):].strip():
                raise PracticeFileError(f"linha {line_number}: o excerto começa na linha a seguir a TASK_TEXT:")
            task_text = []
            section = "task_text"
            continue

        if section == "task" and line.startswith("FACT_FILE:"):
            if fact_file is not None or word_count is not None or line[len("FACT_FILE:"):].strip():
                raise PracticeFileError(
                    f"linha {line_number}: FACT_FILE: repetido, depois de WORD_COUNT: ou com texto na própria linha"
                )
            fact_file = reading_fact_file = []
            section = "task_fact_file"
            continue

        if section == "task" and line.startswith("WORD_COUNT:"):
            if word_count is not None:
                raise PracticeFileError(f"linha {line_number}: WORD_COUNT: repetido")
            word_count = line[len("WORD_COUNT:"):].strip()
            if not word_count:
                raise PracticeFileError(f"linha {line_number}: WORD_COUNT: está vazio")
            continue

        if section in ("task", "forum_counts") and line.startswith("FORUM_POST_"):
            key, _, value = line.partition(":")
            value = value.strip()
            expected = (
                "FORUM_POST_TITLE" if forum_post is None
                else "FORUM_POST_LIKES" if forum_post["likes"] is None
                else "FORUM_POST_COMMENTS" if forum_post["comments"] is None
                else "FORUM_POST_TEXT"
            )
            if key != expected:
                raise PracticeFileError(
                    f"linha {line_number}: esperava {expected}: (FORUM_POST_TITLE, FORUM_POST_LIKES, "
                    f"FORUM_POST_COMMENTS e FORUM_POST_TEXT, por esta ordem)"
                )
            if key == "FORUM_POST_TITLE":
                if not value:
                    raise PracticeFileError(f"linha {line_number}: FORUM_POST_TITLE: está vazio")
                forum_post = {"title": value, "likes": None, "comments": None, "paragraphs": []}
                section = "forum_counts"
            elif key in ("FORUM_POST_LIKES", "FORUM_POST_COMMENTS"):
                if not value.isdigit():
                    raise PracticeFileError(f"linha {line_number}: {key}: tem de ser um número inteiro")
                forum_post["likes" if key == "FORUM_POST_LIKES" else "comments"] = int(value)
            else:
                if value:
                    raise PracticeFileError(f"linha {line_number}: o texto do post começa na linha a seguir a FORUM_POST_TEXT:")
                section = "forum_text"
            continue

        if section == "forum_counts":
            raise PracticeFileError(f"linha {line_number}: o post do fórum está incompleto (falta FORUM_POST_TEXT:)")

        if section in ("task", "forum_text") and line.startswith("POSSIBLE_ANSWER:"):
            if possible_answer is not None:
                raise PracticeFileError(f"linha {line_number}: POSSIBLE_ANSWER: repetido")
            if line[len("POSSIBLE_ANSWER:"):].strip():
                raise PracticeFileError(f"linha {line_number}: a resposta possível começa na linha a seguir a POSSIBLE_ANSWER:")
            possible_answer = []
            section = "possible_answer"
            continue

        if section == "task" and line.startswith("-"):
            if fact_file is not None or word_count is not None:
                raise PracticeFileError(f"linha {line_number}: os tópicos vêm logo a seguir à TASK:, antes de FACT_FILE: e WORD_COUNT:")
            note = line[1:].strip()
            if not note or note in notes:
                raise PracticeFileError(f"linha {line_number}: tópico vazio ou repetido")
            notes.append(note)
            continue

        where = "depois de TASK: (só linhas \"- tópico\")" if section == "task" else "antes de TASK:"
        raise PracticeFileError(f"linha {line_number}: linha inesperada ({where}): {line!r}")

    if section in ("source_type", "source_title", "source_fact_file"):
        raise PracticeFileError("texto de apoio incompleto (SOURCE_TYPE, SOURCE_TITLE e SOURCE_TEXT)")
    if section == "forum_counts":
        raise PracticeFileError("o post do fórum está incompleto (FORUM_POST_TITLE, FORUM_POST_LIKES, FORUM_POST_COMMENTS e FORUM_POST_TEXT)")
    if forum_post is not None:
        paragraphs = [block.strip() for block in "\n".join(forum_lines).split("\n\n") if block.strip()]
        if not paragraphs:
            raise PracticeFileError("FORUM_POST_TEXT: está vazio")
        if any("[[" in paragraph for paragraph in paragraphs):
            raise PracticeFileError("o texto do post do fórum não pode ter lacunas")
        forum_post["paragraphs"] = [" ".join(paragraph.split("\n")) for paragraph in paragraphs]
    if task is None:
        raise PracticeFileError("falta TASK:")
    if task_text is not None:
        task_text = [block.strip().replace("\n", " ") for block in "\n".join(task_text).split("\n\n") if block.strip()]
        if not task_text:
            raise PracticeFileError("TASK_TEXT: está vazio")
        if any("[[" in paragraph for paragraph in task_text):
            raise PracticeFileError("o TASK_TEXT: não pode ter lacunas")
    for label, entries in (("SOURCE_FACT_FILE:", (source or {}).get("fact_file")), ("FACT_FILE:", fact_file)):
        if entries is not None and len(entries) != len(FACT_FILE_LABELS):
            raise PracticeFileError(f"{label} incompleto: faltam os campos {list(FACT_FILE_LABELS[len(entries):])}")

    if source is not None:
        source["sections"] = _read_source_sections(source_lines)
        if source["type"] in ("letter", "comment"):
            if any(section_entry["heading"] for section_entry in source["sections"]):
                raise PracticeFileError("uma carta ou um comentário não tem títulos de secção (**...**)")
            if source["type"] == "comment" and any(LETTER_PARAGRAPH_NUMBER.match(source_line) for source_line in source_lines):
                raise PracticeFileError("o comentário do writing não leva números de parágrafo \"[N] \"")
            if any(LETTER_PARAGRAPH_NUMBER.match(source_line) for source_line in source_lines):
                raise PracticeFileError("a carta do writing não leva números de parágrafo \"[N] \" (é uma carta normal)")

    if possible_answer is not None:
        while possible_answer and not possible_answer[-1].strip():
            possible_answer.pop()
        while possible_answer and not possible_answer[0].strip():
            possible_answer.pop(0)
        if not possible_answer:
            raise PracticeFileError("POSSIBLE_ANSWER: está vazio")

    return {
        "topic": header["TOPIC"],
        "instructions": header["INSTRUCTIONS"],
        "source": source,
        "task": task,
        "task_text": task_text,
        "notes": notes or None,
        "fact_file": fact_file,
        "word_count": word_count or "",
        "possible_answer": "\n".join(possible_answer) if possible_answer else None,
        "forum_post": forum_post,
    }

def _parse_spoken_roleplay(text: str) -> dict:
    """
    Parte oral de uma secção de speaking: uma conversa com o bot, por fases, em
    que o aluno tem de dizer as expressões da secção.

    Formato (depois do cabeçalho):

        SITUATION: You meet an old friend in the street after a few years.
        ROLE_BOT: The old friend, happy to catch up.
        ROLE_STUDENT: You. Greet your friend, catch up and end the conversation.

        TARGET: Long time no see | What a lovely surprise | We must meet up soon

        MODEL:
        SAM: Hi, James! Long time no see! How are you?
        JAMES: Hi, Sam. I'm fine, thanks. What a lovely surprise!

        PHASES:
        1: Greet your friend and say it is a surprise to see them.
        TARGETS: Long time no see | What a lovely surprise
        2: End the conversation and suggest meeting again.
        TARGETS: We must meet up soon

    Regras:
    - SITUATION:, ROLE_BOT: e ROLE_STUDENT: por esta ordem, logo a seguir ao
      cabeçalho, uma linha cada e nenhuma vazia;
    - TARGET: as expressões da secção, 2 ou mais, sem vazios, sem "=" e sem
      repetidas. São mostradas ao aluno: são a matéria a dizer, não a resposta;
    - MODEL: a conversa modelo do manual, 2 ou mais linhas, todas com o falante
      em maiúsculas (SPEAKER_LINE) e sem lacunas. É o que o botão de ouvir lê;
    - PHASES: fases numeradas a partir de 1, sem saltos, cada uma com a tarefa
      do aluno ("N: texto") e uma linha TARGETS: com as expressões dessa fase,
      todas de TARGET: e nunca repetidas entre fases. Uma expressão de TARGET:
      pode não estar em nenhuma fase (o aluno pode usá-la de qualquer forma).

    O bot fala em cada fase pelo endpoint de turno, a partir de ROLE_BOT e da
    tarefa da fase; o resumo do fim (que expressões o aluno disse) é feito pelo
    código sobre a transcrição. Nada aqui é resposta escondida, por isso o
    conteúdo vai inteiro para o browser.

    Returns:
        content = {"topic", "instructions", "situation", "role_bot",
                   "role_student", "targets": [expressão],
                   "model": [{"speaker", "text"}],
                   "phases": [{"number", "task", "targets": [expressão]}]}

    Raises:
        PracticeFileError: qualquer desvio a estas regras.
    """
    lines = _split_lines(text)
    header, index = _read_header(lines)

    fields: dict[str, str] = {}
    targets: list[str] | None = None
    model: list[dict] = []
    phases: list[dict] = []
    section: str | None = None
    order = ("SITUATION:", "ROLE_BOT:", "ROLE_STUDENT:")

    for position in range(index, len(lines)):
        line = lines[position].strip()
        line_number = position + 1
        if not line:
            continue

        matched = next((name for name in order if line.startswith(name)), None)
        if matched:
            if section is not None or len(fields) != order.index(matched):
                raise PracticeFileError(f"linha {line_number}: {matched} repetido ou fora de ordem")
            value = line[len(matched):].strip()
            if not value:
                raise PracticeFileError(f"linha {line_number}: {matched} vazio")
            fields[matched] = value
            continue

        if line.startswith("TARGET:"):
            if len(fields) != len(order) or targets is not None:
                raise PracticeFileError(f"linha {line_number}: TARGET: repetido ou antes dos papéis")
            targets = [item.strip() for item in line[len("TARGET:"):].split("|")]
            if len(targets) < 2 or any(not item or "=" in item for item in targets):
                raise PracticeFileError(f"linha {line_number}: TARGET: precisa de 2 ou mais expressões, sem vazios nem '='")
            if len(set(targets)) != len(targets):
                raise PracticeFileError(f"linha {line_number}: expressões repetidas em TARGET:")
            section = "target"
            continue

        if line == "MODEL:":
            if section != "target":
                raise PracticeFileError(f"linha {line_number}: MODEL: repetido ou antes de TARGET:")
            section = "model"
            continue

        if line == "PHASES:":
            if section != "model" or len(model) < 2:
                raise PracticeFileError(f"linha {line_number}: PHASES: repetido, antes de MODEL: ou com menos de 2 linhas de modelo")
            section = "phases"
            continue

        if section == "model":
            model_line = _read_text_line(line, line_number, model)
            if model_line["speaker"] is None:
                raise PracticeFileError(f"linha {line_number}: cada linha de MODEL: precisa do falante em maiúsculas")
            if GAP_MARKER.findall(model_line["text"]) or "[[" in model_line["text"]:
                raise PracticeFileError(f"linha {line_number}: MODEL: não pode ter lacunas")
            model.append(model_line)
            continue

        if section != "phases":
            raise PracticeFileError(f"linha {line_number}: linha inesperada: {line!r}")

        match = NUMBERED_LINE.match(line)
        if match:
            if phases and not phases[-1]["targets"]:
                raise PracticeFileError(f"linha {line_number}: a fase {phases[-1]['number']} não tem TARGETS:")
            number, task = int(match.group(1)), match.group(2).strip()
            if number != len(phases) + 1:
                raise PracticeFileError(f"linha {line_number}: fase {number} fora de sequência (esperava {len(phases) + 1})")
            if not task:
                raise PracticeFileError(f"linha {line_number}: a fase {number} não tem tarefa")
            phases.append({"number": number, "task": task, "targets": []})
            continue

        if not phases:
            raise PracticeFileError(f"linha {line_number}: linha antes da primeira fase: {line!r}")
        if not line.startswith("TARGETS:"):
            raise PracticeFileError(f"linha {line_number}: linha inesperada na fase {phases[-1]['number']}: {line!r}")
        current = phases[-1]
        if current["targets"]:
            raise PracticeFileError(f"linha {line_number}: TARGETS: repetido na fase {current['number']}")
        phase_targets = [item.strip() for item in line[len("TARGETS:"):].split("|")]
        if not phase_targets or any(not item for item in phase_targets):
            raise PracticeFileError(f"linha {line_number}: TARGETS: precisa de uma ou mais expressões, sem vazios")
        if len(set(phase_targets)) != len(phase_targets):
            raise PracticeFileError(f"linha {line_number}: expressões repetidas em TARGETS: da fase {current['number']}")
        outside = sorted(set(phase_targets) - set(targets or []))
        if outside:
            raise PracticeFileError(f"linha {line_number}: expressões de TARGETS: que não estão em TARGET: {outside}")
        already = {item for phase in phases[:-1] for item in phase["targets"]}
        repeated = sorted(set(phase_targets) & already)
        if repeated:
            raise PracticeFileError(f"linha {line_number}: expressões já pedidas noutra fase: {repeated}")
        current["targets"] = phase_targets

    if len(fields) != len(order):
        raise PracticeFileError("faltam SITUATION:, ROLE_BOT: ou ROLE_STUDENT:")
    if targets is None:
        raise PracticeFileError("falta TARGET:")
    if len(model) < 2:
        raise PracticeFileError("MODEL: precisa de 2 ou mais linhas")
    if not phases:
        raise PracticeFileError("sem PHASES: ou sem fases")
    if not phases[-1]["targets"]:
        raise PracticeFileError(f"a fase {phases[-1]['number']} não tem TARGETS:")

    return {
        "topic": header["TOPIC"],
        "instructions": header["INSTRUCTIONS"],
        "situation": fields["SITUATION:"],
        "role_bot": fields["ROLE_BOT:"],
        "role_student": fields["ROLE_STUDENT:"],
        "targets": targets,
        "model": model,
        "phases": phases,
    }


def _parse_listening_multiple_choice(text: str) -> dict:
    """
    Áudio com transcrição e perguntas de escolha múltipla agrupadas em partes,
    cada parte com instrução própria e exemplo opcional já resolvido.

    Formato (depois do cabeçalho):

        AUDIO_FILE: listening_01.mp3
        PLAYS_ALLOWED: 3
        TRANSCRIPT:
        PRESENTER: When you move to a new school or town ...
        OLLIE: I don't particularly like going to parties ...

        PART: Select the ending that makes each sentence true. Use each ending once.
        EXAMPLE: Sophia …
        A=goes to a club every week. | B=is friends with ... | C=meets people in a café every week.
        EXAMPLE_ANSWER: C

        1: Ollie …
        A=goes to a club every week. | B=is friends with ... | C=meets people in a café every week.
        CLUE: "I joined the university walking club. We meet every Sunday"

        PART: Play the podcast again, then select the best ending for each sentence.
        2: Ollie doesn't …
        A=... | B=... | C=...
        CLUE: "I hardly ever go to bars"

        ANSWERS: 1=A | 2=A

    Regras:
    - AUDIO_FILE:, PLAYS_ALLOWED: e TRANSCRIPT: logo a seguir ao cabeçalho, por
      esta ordem;
    - AUDIO_FILE: só o nome do ficheiro (sem pastas), com uma extensão de
      AUDIO_EXTENSIONS; o ficheiro fica ao lado do .txt (verificado por
      check_exercise_folder);
    - PLAYS_ALLOWED: número inteiro de 1 a 9;
    - TRANSCRIPT: sem texto na própria linha; continua até à primeira PART:,
      uma fala por linha no formato "NOME: texto" (nome em maiúsculas); as
      linhas vazias são ignoradas; tem de ter pelo menos uma fala;
    - PART: com a instrução do grupo de perguntas que se segue; cada parte tem
      pelo menos uma pergunta;
    - EXAMPLE: opcional, logo a seguir à PART:, com o enunciado, a linha de
      opções e EXAMPLE_ANSWER: com uma letra das opções; é mostrado resolvido e
      não conta como pergunta;
    - perguntas numeradas a partir de 1, sem saltos, seguidas entre partes;
      "N:" com o enunciado, a linha de opções (lidas por _read_options), CLUE:
      com a parte do áudio que decide a resposta;
    - ANSWERS: a letra certa de cada pergunta.

    Um áudio por parte (quando o livro tem várias faixas, uma por parte): em
    vez de AUDIO_FILE: e TRANSCRIPT: no início, o ficheiro começa por
    PLAYS_ALLOWED: (vale para cada áudio) e cada PART: traz logo a seguir o seu
    AUDIO_FILE: e o seu TRANSCRIPT:, que continua até ao EXAMPLE: ou à primeira
    pergunta da parte:

        PLAYS_ALLOWED: 3

        PART: Listen to Part 1, then select the correct answer.
        AUDIO_FILE: listening_01_part_1.mp3
        TRANSCRIPT:
        RECEPTIONIST: Good morning.
        SOPHIA: Hi, my name's Sophia Taylor.
        1: ...

    Os ficheiros das partes são diferentes entre si. Nas duas formas, a
    transcrição tem de ter pelo menos uma fala (em cada parte).

    Uma parte pode ser de caixa em vez de escolha ("Complete the sentences with
    the words in the box"): BOX: logo a seguir à PART: (ou à transcrição da
    parte), EXAMPLE: opcional com uma lacuna [[0]] e EXAMPLE_ANSWER: com a
    palavra, e perguntas "N: frase com [[N]]" sem linha de opções, só com
    CLUE:. As respostas são palavras da caixa, cada uma usada uma única vez
    (o exemplo incluído), como no gap_word_box. EXTRA: opcional, logo a seguir
    à BOX:, com palavras da caixa que não são resposta de nada (para a caixa não
    se resolver por eliminação); não vai para o conteúdo, como no gap_word_box:

        PART: Select a gap, then select the word from the box that completes the sentence.
        BOX: doesn't have | plays | football | Spanish
        EXAMPLE: Pedro and Kerem meet at a [[0]] club.
        EXAMPLE_ANSWER: football
        3: Pedro is from Segovia. He's [[3]].
        CLUE: "I'm from Segovia, in Spain."

        ANSWERS: ... | 3=Spanish

    Uma parte também pode ser de escrita ("complete the sentences with a word
    or short phrase"): WRITE: yes logo a seguir à PART: (ou à transcrição da
    parte), EXAMPLE: opcional com [[0]] e EXAMPLE_ANSWER: com o texto, e
    perguntas "N: frase com [[N]]" sem opções, só com CLUE:. As respostas são o
    que se ouve, escrito pelo aluno; ACCEPTED: (depois de ANSWERS:) dá outras
    formas certas ("long distance" para "long-distance"):

        PART: Play the interview again, then complete each sentence with a word or short phrase.
        WRITE: yes
        4: The Romans relied upon a [[4]] of messengers for speed of delivery.
        CLUE: ...

        ANSWERS: ... | 4=relay
        ACCEPTED: 4=relay system

    Returns:
        content = {"topic", "instructions",
                   "audio": {"file" | None, "plays_allowed"},
                   "transcript": [{"speaker", "text"} (+ "part" com um áudio por parte)],
                   "parts": [{"instructions", "example": {"stem", "options", "answer"} | None}
                             (+ "audio_file" com um áudio por parte; + "box": [palavra] numa
                             parte de caixa, com "example": {"stem", "answer"} | None;
                             + "write": True numa parte de escrita)],
                   "questions": [{"number", "part", "stem", "options": {letra: texto} | None,
                                  "answer", "clue"}]}

        Numa parte de caixa, "options" é None e "answer" é a
        palavra (bank_grading compara-a como texto). Numa parte de escrita
        também, e a pergunta traz "accepted": [forma].

        "part" é o índice da parte em "parts". A transcrição só vai para o aluno
        depois da correcção (selectors/practice/practice_bank.py:
        HIDDEN_CONTENT_KEYS).

    Raises:
        PracticeFileError: qualquer desvio a estas regras.
    """
    lines = _split_lines(text)
    header, index = _read_header(lines)

    audio = {"file": None, "plays_allowed": None}
    per_part = False
    transcript: list[dict] = []
    parts: list[dict] = []
    questions: list[dict] = []
    answers: dict[int, str] | None = None
    # None → audio_file → plays_allowed → transcript → part_start → example →
    # example_options → questions → answers
    section: str | None = None

    def read_audio_name(line: str, line_number: int) -> str:
        """O nome do ficheiro de áudio de uma linha AUDIO_FILE:, recusando caminhos e extensões que não sejam de áudio."""
        name = line[len("AUDIO_FILE:"):].strip()
        if not name or "/" in name or "\\" in name or not name.lower().endswith(AUDIO_EXTENSIONS):
            raise PracticeFileError(f"linha {line_number}: AUDIO_FILE: tem de ser só o nome de um ficheiro {AUDIO_EXTENSIONS}")
        return name

    def in_box_part(question: dict) -> bool:
        """Parte de caixa ou de escrita: perguntas sem opções, a resposta é texto."""
        return "box" in parts[question["part"]] or "write" in parts[question["part"]]

    accepted: dict[int, list[str]] = {}
    part_extra: dict[int, list[str]] = {}

    def close_question(line_number: int | None) -> None:
        """Recusa a pergunta anterior se ficou sem CLUE: ou, fora das partes de caixa e de escrita, sem opções."""
        if not questions:
            return
        last = questions[-1]
        where = f"linha {line_number}: " if line_number else ""
        if last["clue"] is None or (last["options"] is None and not in_box_part(last)):
            raise PracticeFileError(f"{where}a pergunta {last['number']} não tem opções ou CLUE:")

    for position in range(index, len(lines)):
        line = lines[position].strip()
        line_number = position + 1
        if not line:
            continue

        if section is None and line.startswith("PLAYS_ALLOWED:"):
            # Um áudio por parte: o AUDIO_FILE: e o TRANSCRIPT: vêm em cada PART:.
            per_part = True
            section = "audio_file"

        if section is None:
            if not line.startswith("AUDIO_FILE:"):
                raise PracticeFileError(
                    f"linha {line_number}: esperava AUDIO_FILE: (AUDIO_FILE, PLAYS_ALLOWED e TRANSCRIPT por esta ordem) "
                    "ou PLAYS_ALLOWED: (um áudio por parte)"
                )
            audio["file"] = read_audio_name(line, line_number)
            section = "audio_file"
            continue

        if section == "part_audio":
            if not line.startswith("AUDIO_FILE:"):
                raise PracticeFileError(f"linha {line_number}: esperava AUDIO_FILE: logo a seguir à PART: (um áudio por parte)")
            name = read_audio_name(line, line_number)
            if any(part.get("audio_file") == name for part in parts):
                raise PracticeFileError(f"linha {line_number}: AUDIO_FILE: {name} já é o áudio de outra parte")
            parts[-1]["audio_file"] = name
            section = "part_transcript_head"
            continue

        if section == "part_transcript_head":
            if not line.startswith("TRANSCRIPT:"):
                raise PracticeFileError(f"linha {line_number}: esperava TRANSCRIPT: a seguir ao AUDIO_FILE: da parte")
            if line[len("TRANSCRIPT:"):].strip():
                raise PracticeFileError(f"linha {line_number}: a transcrição começa na linha a seguir a TRANSCRIPT:")
            section = "part_transcript"
            continue

        if section == "part_transcript":
            if line.startswith(("EXAMPLE:", "BOX:")) or NUMBERED_LINE.match(line):
                if not any(entry.get("part") == len(parts) - 1 for entry in transcript):
                    raise PracticeFileError(f"linha {line_number}: a TRANSCRIPT: da parte {len(parts)} está vazia")
                section = "part_start"
            elif line.startswith(("PART:", "CLUE:", "ANSWERS:")):
                raise PracticeFileError(f"linha {line_number}: a parte {len(parts)} não tem perguntas")
            else:
                match = SPEAKER_LINE.match(line)
                if not match:
                    raise PracticeFileError(f"linha {line_number}: fala da transcrição sem o formato \"NOME: texto\"")
                transcript.append({"speaker": match.group(1), "text": match.group(2).strip(), "part": len(parts) - 1})
                continue

        if section == "audio_file":
            if not line.startswith("PLAYS_ALLOWED:"):
                raise PracticeFileError(f"linha {line_number}: esperava PLAYS_ALLOWED:")
            value = line[len("PLAYS_ALLOWED:"):].strip()
            if not re.fullmatch(r"[1-9]", value):
                raise PracticeFileError(f"linha {line_number}: PLAYS_ALLOWED: tem de ser um número de 1 a 9")
            audio["plays_allowed"] = int(value)
            section = "plays_allowed"
            continue

        if section == "plays_allowed" and per_part and not line.startswith("PART:"):
            raise PracticeFileError(f"linha {line_number}: esperava PART: a seguir a PLAYS_ALLOWED: (um áudio por parte)")

        if section == "plays_allowed" and not per_part:
            if not line.startswith("TRANSCRIPT:"):
                raise PracticeFileError(f"linha {line_number}: esperava TRANSCRIPT:")
            if line[len("TRANSCRIPT:"):].strip():
                raise PracticeFileError(f"linha {line_number}: a transcrição começa na linha a seguir a TRANSCRIPT:")
            section = "transcript"
            continue

        if section == "transcript" and not line.startswith("PART:"):
            if NUMBERED_LINE.match(line) or line.startswith(("EXAMPLE", "CLUE:", "ANSWERS:")):
                raise PracticeFileError(f"linha {line_number}: falta PART: antes das perguntas (a TRANSCRIPT: continua até à primeira PART:)")
            match = SPEAKER_LINE.match(line)
            if not match:
                raise PracticeFileError(f"linha {line_number}: fala da transcrição sem o formato \"NOME: texto\"")
            transcript.append({"speaker": match.group(1), "text": match.group(2).strip()})
            continue

        if line.startswith("PART:"):
            if section == "transcript":
                if not transcript:
                    raise PracticeFileError(f"linha {line_number}: TRANSCRIPT: está vazia")
            elif section == "plays_allowed" and per_part:
                pass
            elif section == "questions":
                if not questions or questions[-1]["part"] != len(parts) - 1:
                    raise PracticeFileError(f"linha {line_number}: a parte anterior não tem perguntas")
                close_question(line_number)
            else:
                raise PracticeFileError(f"linha {line_number}: PART: fora do sítio")
            instructions = line[len("PART:"):].strip()
            if not instructions:
                raise PracticeFileError(f"linha {line_number}: PART: sem instrução")
            parts.append({"instructions": instructions, "example": None})
            section = "part_audio" if per_part else "part_start"
            continue

        if line.startswith("WRITE:"):
            if section != "part_start" or "box" in parts[-1] or "write" in parts[-1] or parts[-1]["example"]:
                raise PracticeFileError(f"linha {line_number}: WRITE: só pode vir logo a seguir à PART: (ou à transcrição da parte)")
            if line[len("WRITE:"):].strip() != "yes":
                raise PracticeFileError(f"linha {line_number}: WRITE: só aceita \"yes\"")
            parts[-1]["write"] = True
            continue

        if line.startswith("BOX:"):
            if section != "part_start" or "box" in parts[-1] or "write" in parts[-1]:
                raise PracticeFileError(f"linha {line_number}: BOX: só pode vir logo a seguir à PART: (ou à transcrição da parte)")
            box = [word.strip() for word in line[len("BOX:"):].split("|")]
            if len(box) < 2 or any(not word or "=" in word for word in box) or len(set(box)) != len(box):
                raise PracticeFileError(f"linha {line_number}: BOX: precisa de 2 ou mais palavras, sem vazios, '=' nem repetidos")
            parts[-1]["box"] = box
            continue

        if line.startswith("EXTRA:"):
            index_part = len(parts) - 1
            if (section != "part_start" or not parts or "box" not in parts[-1] or parts[-1]["example"]
                    or index_part in part_extra):
                raise PracticeFileError(f"linha {line_number}: EXTRA: só pode vir logo a seguir à BOX: de uma parte")
            extra = [word.strip() for word in line[len("EXTRA:"):].split("|")]
            if not extra or any(not word for word in extra):
                raise PracticeFileError(f"linha {line_number}: EXTRA: precisa de uma ou mais palavras, sem vazios")
            if len(set(extra)) != len(extra):
                raise PracticeFileError(f"linha {line_number}: palavras repetidas em EXTRA:")
            outside = sorted(set(extra) - set(parts[-1]["box"]))
            if outside:
                raise PracticeFileError(f"linha {line_number}: palavras de EXTRA: que não estão em BOX: {outside}")
            if len(extra) >= len(parts[-1]["box"]):
                raise PracticeFileError(f"linha {line_number}: EXTRA: não pode levar todas as palavras de BOX:")
            part_extra[index_part] = extra
            continue

        if line.startswith("EXAMPLE:"):
            if section != "part_start":
                raise PracticeFileError(f"linha {line_number}: EXAMPLE: só pode vir logo a seguir à PART:")
            stem = line[len("EXAMPLE:"):].strip()
            if not stem:
                raise PracticeFileError(f"linha {line_number}: EXAMPLE: está vazio")
            if "box" in parts[-1] or "write" in parts[-1]:
                if GAP_MARKER.findall(stem) != ["0"]:
                    raise PracticeFileError(f"linha {line_number}: o EXAMPLE: de uma parte de caixa ou de escrita tem de ter exactamente uma lacuna [[0]]")
                parts[-1]["example"] = {"stem": stem, "answer": None}
                section = "example_options"
                continue
            parts[-1]["example"] = {"stem": stem, "options": None, "answer": None}
            section = "example"
            continue

        if section == "example":
            parts[-1]["example"]["options"] = _read_options(line, line_number, "o EXAMPLE:")
            section = "example_options"
            continue

        if section == "example_options":
            if not line.startswith("EXAMPLE_ANSWER:"):
                raise PracticeFileError(f"linha {line_number}: esperava EXAMPLE_ANSWER: a seguir às opções do EXAMPLE:")
            letter = line[len("EXAMPLE_ANSWER:"):].strip()
            allowed = parts[-1]["box"] if "box" in parts[-1] else parts[-1]["example"].get("options")
            if "write" in parts[-1]:
                if not letter:
                    raise PracticeFileError(f"linha {line_number}: EXAMPLE_ANSWER: está vazio")
            elif letter not in allowed:
                raise PracticeFileError(
                    f"linha {line_number}: EXAMPLE_ANSWER: ({letter}) não é uma das "
                    + ("palavras da BOX:" if "box" in parts[-1] else "opções do EXAMPLE:")
                )
            parts[-1]["example"]["answer"] = letter
            section = "questions"
            continue

        if line.startswith("ANSWERS:"):
            if section != "questions" or answers is not None:
                raise PracticeFileError(f"linha {line_number}: ANSWERS: repetido ou antes das perguntas")
            answers = {}
            for key, value in _split_pairs(line[len("ANSWERS:"):], line_number):
                if not key.isdigit() or int(key) in answers:
                    raise PracticeFileError(f"linha {line_number}: número de pergunta inválido ou repetido em ANSWERS: {key!r}")
                answers[int(key)] = value
            section = "answers"
            continue

        if line.startswith("ACCEPTED:"):
            if section != "answers" or accepted:
                raise PracticeFileError(f"linha {line_number}: ACCEPTED: repetido ou fora do sítio (depois de ANSWERS:)")
            for key, value in _split_pairs(line[len("ACCEPTED:"):], line_number):
                if not key.isdigit():
                    raise PracticeFileError(f"linha {line_number}: número de pergunta inválido em ACCEPTED: {key!r}")
                accepted.setdefault(int(key), []).append(value)
            section = "accepted"
            continue

        if section not in ("part_start", "questions"):
            raise PracticeFileError(f"linha {line_number}: linha inesperada: {line!r}")

        match = NUMBERED_LINE.match(line)
        if match:
            close_question(line_number)
            number = int(match.group(1))
            if number != len(questions) + 1:
                raise PracticeFileError(f"linha {line_number}: pergunta {number} fora de sequência (esperava {len(questions) + 1})")
            stem = match.group(2).strip()
            if not stem:
                raise PracticeFileError(f"linha {line_number}: a pergunta {number} não tem enunciado")
            if ("box" in parts[-1] or "write" in parts[-1]) and GAP_MARKER.findall(stem) != [str(number)]:
                raise PracticeFileError(f"linha {line_number}: a pergunta {number} de uma parte de caixa ou de escrita tem de ter exactamente a lacuna [[{number}]]")
            questions.append({
                "number": number, "part": len(parts) - 1, "stem": stem, "options": None,
                "answer": None, "clue": None,             })
            section = "questions"
            continue

        if not questions or questions[-1]["part"] != len(parts) - 1:
            raise PracticeFileError(f"linha {line_number}: linha antes da primeira pergunta da parte: {line!r}")
        current = questions[-1]

        if line.startswith("CLUE:"):
            clue = line[len("CLUE:"):].strip()
            needs_options = not in_box_part(current)
            if (needs_options and current["options"] is None) or current["clue"] is not None or not clue:
                raise PracticeFileError(f"linha {line_number}: CLUE: vazio, repetido ou antes das opções na pergunta {current['number']}")
            current["clue"] = clue
            continue


        if current["options"] is not None or in_box_part(current):
            raise PracticeFileError(f"linha {line_number}: linha inesperada na pergunta {current['number']}: {line!r}")
        current["options"] = _read_options(line, line_number, f"a pergunta {current['number']}")

    if section in (None, "audio_file") or (section == "plays_allowed" and not per_part):
        raise PracticeFileError("falta o áudio (AUDIO_FILE, PLAYS_ALLOWED e TRANSCRIPT)")
    if section in ("part_audio", "part_transcript_head", "part_transcript"):
        raise PracticeFileError("a última parte não tem áudio, transcrição ou perguntas")
    if section == "transcript" or not parts:
        raise PracticeFileError("sem PART: nem perguntas")
    if section in ("example", "example_options"):
        raise PracticeFileError("o EXAMPLE: da última parte está incompleto")
    if not questions or questions[-1]["part"] != len(parts) - 1:
        raise PracticeFileError("a última parte não tem perguntas")
    close_question(None)
    if answers is None:
        raise PracticeFileError("falta ANSWERS:")

    unknown = sorted(set(answers) - {question["number"] for question in questions})
    if unknown:
        raise PracticeFileError(f"ANSWERS: refere perguntas que não existem: {unknown}")
    written = {question["number"] for question in questions if "write" in parts[question["part"]]}
    outside = sorted(set(accepted) - written)
    if outside:
        raise PracticeFileError(f"ACCEPTED: só para perguntas de uma parte de escrita (tem {outside})")
    for question in questions:
        label = f"da pergunta {question['number']}"
        answer = answers.get(question["number"])
        if answer is None:
            raise PracticeFileError(f"falta a resposta {label} em ANSWERS:")
        if question["number"] in written:
            forms = [normalize_typed_answer(form) for form in [answer, *accepted.get(question["number"], [])]]
            if len(set(forms)) != len(forms):
                raise PracticeFileError(f"alternativa repetida ou igual à resposta em ACCEPTED: {label}")
            question["answer"] = answer
            question["accepted"] = accepted.get(question["number"], [])
            continue
        if in_box_part(question):
            if answer not in parts[question["part"]]["box"]:
                raise PracticeFileError(f"a resposta {label} ({answer}) não é uma palavra da BOX: da sua parte")
            question["answer"] = answer
            continue
        if answer not in question["options"]:
            raise PracticeFileError(f"a resposta {label} ({answer}) não é uma das suas opções")
        question["answer"] = answer

    for part_index, part in enumerate(parts):
        if "box" not in part:
            continue
        used = [question["answer"] for question in questions if question["part"] == part_index]
        if part["example"]:
            used.append(part["example"]["answer"])
        extra = part_extra.get(part_index, [])
        used_extra = sorted(set(extra) & set(used))
        if used_extra:
            raise PracticeFileError(f"na parte {part_index + 1}, palavras de EXTRA: usadas como resposta: {used_extra}")
        if sorted(used) != sorted(word for word in part["box"] if word not in extra):
            raise PracticeFileError(
                f"na parte {part_index + 1}, cada palavra da BOX: que não está em EXTRA: tem de ser a resposta "
                f"de exactamente uma pergunta (ou do exemplo)"
            )

    return {
        "topic": header["TOPIC"],
        "instructions": header["INSTRUCTIONS"],
        "audio": audio,
        "transcript": transcript,
        "parts": parts,
        "questions": questions,
    }


# ---------------------------------------------------------------------------
# Formatos do C2 (Upstream Proficiency): key word transformation, formação de
# palavras e gapped sentences. Seguem a notação do Progress Check e do exame,
# com o que é próprio do banco: pista por pergunta e formas alternativas
# aceites.
# ---------------------------------------------------------------------------

# A lacuna desenhada no enunciado de uma key word transformation.
KWT_TEMPLATE_GAP = "..........."
# Mínimo e máximo de palavras que a resposta pode ter.
KWT_WORD_LIMITS = (3, 8)
# A lacuna com a palavra de uso obrigatório ("[[1:MUST]]").
BASE_GAP = re.compile(r"\[\[(\d+):([A-Z]+)\]\]")


def _kwt_word_count(answer: str) -> int:
    """Palavras de uma resposta de key word transformation, contadas por espaços (como o ecrã)."""
    return len(answer.split())


def _read_answer_lines(lines: list[str], start: int, numbers: list[int]) -> tuple[dict[int, str], dict[int, list[str]]]:
    """
    Lê ANSWERS: (obrigatório) e ACCEPTED: (opcional, com repetições do mesmo
    número para várias formas) a partir de `start`, até ao fim do ficheiro.

    Raises:
        PracticeFileError: linha fora do formato, número que não é pergunta,
        resposta em falta ou alternativa repetida.
    """
    answers: dict[int, str] | None = None
    accepted: dict[int, list[str]] = {}
    for position in range(start, len(lines)):
        line = lines[position].strip()
        line_number = position + 1
        if not line:
            continue
        if line.startswith("ANSWERS:") and answers is None:
            answers = {}
            for key, value in _split_pairs(line[len("ANSWERS:"):], line_number):
                if not key.isdigit() or int(key) in answers or int(key) not in numbers:
                    raise PracticeFileError(f"linha {line_number}: número inválido, repetido ou sem pergunta em ANSWERS: {key!r}")
                answers[int(key)] = value
            continue
        if line.startswith("ACCEPTED:") and answers is not None and not accepted:
            for key, value in _split_pairs(line[len("ACCEPTED:"):], line_number):
                if not key.isdigit() or int(key) not in numbers:
                    raise PracticeFileError(f"linha {line_number}: número inválido ou sem pergunta em ACCEPTED: {key!r}")
                forms = accepted.setdefault(int(key), [])
                known = {normalize_typed_answer(form) for form in forms} | {normalize_typed_answer(answers.get(int(key), ""))}
                if normalize_typed_answer(value) in known:
                    raise PracticeFileError(f"linha {line_number}: alternativa repetida ou igual à resposta em ACCEPTED: {value!r}")
                forms.append(value)
            continue
        raise PracticeFileError(f"linha {line_number}: esperava ANSWERS: e depois ACCEPTED: opcional: {line!r}")
    if answers is None:
        raise PracticeFileError("falta ANSWERS:")
    missing = sorted(set(numbers) - set(answers))
    if missing:
        raise PracticeFileError(f"faltam respostas em ANSWERS: {missing}")
    return answers, accepted


def _parse_key_word_transformation(text: str) -> dict:
    """
    Key word transformation (formato do exame de Proficiency, notação do
    Progress Check): cada pergunta tem a frase original, a palavra-chave e a
    frase-modelo com a lacuna, que o aluno completa com 3 a 8 palavras, a
    palavra-chave incluída, sem mudar o sentido.

    Formato (depois do cabeçalho):

        QUESTIONS:
        1: In an emergency, Peter is someone you can always rely on.
        KEYWORD: down
        TEMPLATE: Peter ........... in an emergency.
        CLUE: Which phrasal verb with "let" means to disappoint someone who relies on you?
        ACCEPTED:
        - will never let you down
        - would never let you down

    Regras:
    - QUESTIONS: logo a seguir ao cabeçalho;
    - perguntas numeradas a partir de 1, sem saltos; cada uma com o texto na
      linha \"N:\", KEYWORD: (uma palavra, sem espaços), TEMPLATE: com
      exactamente uma lacuna \"...........\", CLUE: e ACCEPTED:, por esta ordem;
    - ACCEPTED: seguido de linhas \"- resposta\": a primeira é a da chave (a
      que o aluno vê no fim), as outras são formas também certas; todas têm
      entre 3 e 8 palavras, contêm a palavra-chave e não se repetem.

    Returns:
        content = {\"topic\", \"instructions\", \"word_limits\": [3, 8],
                   \"questions\": [{\"number\", \"sentence\", \"keyword\", \"template\",
                                  \"answer\", \"accepted\": [resposta], \"clue\"}]}

    Raises:
        PracticeFileError: qualquer desvio a estas regras.
    """
    lines = _split_lines(text)
    header, index = _read_header(lines)
    questions: list[dict] = []
    section: str | None = None
    order = ("sentence", "keyword", "template", "clue", "accepted")

    def close_question(line_number: int | None) -> None:
        """Recusa a pergunta anterior se lhe faltar algum campo ou se alguma resposta aceite violar o limite de palavras ou não usar a palavra-chave."""
        if not questions:
            return
        current = questions[-1]
        where = f"linha {line_number}: " if line_number else ""
        if not current["accepted_raw"]:
            raise PracticeFileError(f"{where}a pergunta {current['number']} precisa de KEYWORD:, TEMPLATE:, CLUE: e ACCEPTED: com pelo menos uma resposta")
        low, high = KWT_WORD_LIMITS
        for form in current["accepted_raw"]:
            words = [word.strip(".,;:!?").lower() for word in form.replace("\u2019", "'").split()]
            if not low <= len(words) <= high:
                raise PracticeFileError(f"{where}a resposta {form!r} da pergunta {current['number']} tem {len(words)} palavras (tem de ter {low} a {high})")
            if current["keyword"].lower() not in words:
                raise PracticeFileError(f"{where}a resposta {form!r} da pergunta {current['number']} não tem a palavra-chave {current['keyword']!r}")
        normalized = [normalize_typed_answer(form) for form in current["accepted_raw"]]
        if len(set(normalized)) != len(normalized):
            raise PracticeFileError(f"{where}resposta repetida em ACCEPTED: da pergunta {current['number']}")
        current["answer"] = current["accepted_raw"][0]
        current["accepted"] = current["accepted_raw"][1:]
        del current["accepted_raw"]
        current["_step"] = None

    for position in range(index, len(lines)):
        line = lines[position].strip()
        line_number = position + 1
        if not line:
            continue
        if section is None:
            if line != "QUESTIONS:":
                raise PracticeFileError(f"linha {line_number}: esperava QUESTIONS: logo a seguir ao cabeçalho")
            section = "questions"
            continue
        match = NUMBERED_LINE.match(line)
        if match and (not questions or questions[-1]["_step"] in ("accepted", None)):
            close_question(line_number)
            number = int(match.group(1))
            if number != len(questions) + 1:
                raise PracticeFileError(f"linha {line_number}: pergunta {number} fora de sequência (esperava {len(questions) + 1})")
            sentence = match.group(2).strip()
            if not sentence:
                raise PracticeFileError(f"linha {line_number}: a pergunta {number} não tem a frase original")
            questions.append({
                "number": number, "sentence": sentence, "keyword": None, "template": None,
                "answer": None, "accepted_raw": [], "clue": None, "_step": "sentence",
            })
            continue
        if not questions:
            raise PracticeFileError(f"linha {line_number}: linha antes da primeira pergunta: {line!r}")
        current = questions[-1]
        step = current["_step"]
        if step == "accepted" and line.startswith("- "):
            form = line[2:].strip()
            if not form or "[[" in form or KWT_TEMPLATE_GAP in form:
                raise PracticeFileError(f"linha {line_number}: resposta vazia ou mal escrita em ACCEPTED:")
            current["accepted_raw"].append(form)
            continue
        expected = order[order.index(step) + 1] if step in order[:-1] else None
        field = expected.upper() + ":" if expected else None
        if field is None or not line.startswith(field):
            raise PracticeFileError(
                f"linha {line_number}: na pergunta {current['number']} esperava {field or 'a pergunta seguinte'} "
                f"(KEYWORD, TEMPLATE, CLUE e ACCEPTED por esta ordem): {line!r}"
            )
        value = line[len(field):].strip()
        if expected == "accepted":
            if value:
                raise PracticeFileError(f"linha {line_number}: as respostas vão nas linhas \"- \" a seguir a ACCEPTED:")
        elif not value:
            raise PracticeFileError(f"linha {line_number}: {field} está vazio na pergunta {current['number']}")
        if expected == "keyword" and (" " in value or "*" in value):
            raise PracticeFileError(f"linha {line_number}: KEYWORD: é uma só palavra, sem formatação")
        if expected == "template" and value.count(KWT_TEMPLATE_GAP) != 1:
            raise PracticeFileError(f"linha {line_number}: TEMPLATE: tem de ter exactamente uma lacuna {KWT_TEMPLATE_GAP!r}")
        if expected != "accepted":
            current[expected] = value
        current["_step"] = expected

    if section is None:
        raise PracticeFileError("falta QUESTIONS:")
    if not questions:
        raise PracticeFileError("sem perguntas")
    close_question(None)
    for question in questions:
        del question["_step"]
    return {
        "topic": header["TOPIC"],
        "instructions": header["INSTRUCTIONS"],
        "word_limits": list(KWT_WORD_LIMITS),
        "questions": questions,
    }


def _parse_word_formation(text: str) -> dict:
    """
    Formação de palavras (notação do exame): texto com título e lacunas
    [[N:BASE]]; o aluno escreve a palavra derivada da BASE que completa o texto.

    Formato (depois do cabeçalho):

        TITLE: Developments in the Internet Bridal Industry
        TEXT:
        Wedding site "The Knot" received ... a healthy [[0:INJECT]] of cash ...

        Through the agreement, ... a $5 million [[2:INVEST]] from ...

        QUESTIONS:
        1:
        CLUE: A formal agreement between two companies to work together.

        ANSWERS: 0=injection | 1=partnership | 2=investment
        ACCEPTED: 7=powerful

    Regras:
    - TITLE: e TEXT: logo a seguir ao cabeçalho, por esta ordem;
    - o TEXT: continua até QUESTIONS:; as linhas vazias separam parágrafos;
      as lacunas são [[N:BASE]], com a BASE em maiúsculas, a contar de 1 sem
      saltos (a [[0:BASE]] opcional é o exemplo, resolvido no sítio); não há
      outras lacunas;
    - QUESTIONS: com \"N:\" vazio e CLUE: para cada lacuna 1..N, pela ordem;
    - ANSWERS: uma forma por lacuna (e a do exemplo, 0=); ACCEPTED: opcional
      com outras formas certas (sem o exemplo). Nenhuma resposta é igual à base.

    Returns:
        content = {\"topic\", \"instructions\", \"title\", \"text\",
                   \"example\": {\"base\", \"answer\"} | None,
                   \"questions\": [{\"number\", \"base\", \"answer\", \"accepted\", \"clue\"}]}

    Raises:
        PracticeFileError: qualquer desvio a estas regras.
    """
    lines = _split_lines(text)
    header, index = _read_header(lines)
    title: str | None = None
    text_lines: list[str] = []
    section: str | None = None
    clues: dict[int, str] = {}
    current: int | None = None
    answers_start: int | None = None

    for position in range(index, len(lines)):
        raw = lines[position]
        line = raw.strip()
        line_number = position + 1
        if section == "text" and line != "QUESTIONS:":
            if line.startswith(("CLUE:", "ANSWERS:")) or (NUMBERED_LINE.match(line) and not line.split(":", 1)[1].strip()):
                raise PracticeFileError(f"linha {line_number}: falta QUESTIONS: antes das pistas")
            text_lines.append(line)
            continue
        if not line:
            continue
        if section is None:
            if not line.startswith("TITLE:") or not line[len("TITLE:"):].strip():
                raise PracticeFileError(f"linha {line_number}: esperava TITLE: (com o título) logo a seguir ao cabeçalho")
            title = line[len("TITLE:"):].strip()
            section = "title"
            continue
        if section == "title":
            if line != "TEXT:":
                raise PracticeFileError(f"linha {line_number}: esperava TEXT: (o texto começa na linha seguinte)")
            section = "text"
            continue
        if section == "text":
            section = "questions"
            continue
        if line.startswith("ANSWERS:"):
            answers_start = position
            break
        match = NUMBERED_LINE.match(line)
        if match:
            if match.group(2).strip():
                raise PracticeFileError(f"linha {line_number}: nas perguntas só vai \"N:\" (a lacuna está no texto)")
            number = int(match.group(1))
            if current is not None and current not in clues:
                raise PracticeFileError(f"linha {line_number}: a lacuna {current} não tem CLUE:")
            if number != len(clues) + 1:
                raise PracticeFileError(f"linha {line_number}: lacuna {number} fora de sequência (esperava {len(clues) + 1})")
            current = number
            continue
        if line.startswith("CLUE:") and current is not None and current not in clues and line[len("CLUE:"):].strip():
            clues[current] = line[len("CLUE:"):].strip()
            continue
        raise PracticeFileError(f"linha {line_number}: linha inesperada: {line!r}")

    if section in (None, "title"):
        raise PracticeFileError("falta TITLE: e TEXT:")
    if section == "text":
        raise PracticeFileError("falta QUESTIONS:")
    while text_lines and not text_lines[-1]:
        text_lines.pop()
    while text_lines and not text_lines[0]:
        text_lines.pop(0)
    body = "\n".join(text_lines)
    if not body:
        raise PracticeFileError("TEXT: está vazio")
    gaps = [(int(number), base) for number, base in BASE_GAP.findall(body)]
    if body.count("[[") != len(gaps):
        raise PracticeFileError("lacuna mal escrita no TEXT: (use [[N:BASE]], com a BASE em maiúsculas)")
    numbers = [number for number, _ in gaps if number != 0]
    if numbers != list(range(1, len(numbers) + 1)) or not numbers:
        raise PracticeFileError(f"as lacunas do TEXT: têm de contar de 1 sem saltos (tem {numbers})")
    if [number for number, _ in gaps].count(0) > 1:
        raise PracticeFileError("só pode haver um exemplo [[0:BASE]]")
    if sorted(clues) != numbers:
        raise PracticeFileError(f"cada lacuna precisa de \"N:\" e CLUE: em QUESTIONS: (tem {sorted(clues)})")
    if answers_start is None:
        raise PracticeFileError("falta ANSWERS:")
    bases = dict(gaps)
    answer_numbers = ([0] if 0 in bases else []) + numbers
    answers, accepted = _read_answer_lines(lines, answers_start, answer_numbers)
    if 0 in accepted:
        raise PracticeFileError("o exemplo não leva ACCEPTED:")
    for number, answer in answers.items():
        forms = [answer, *accepted.get(number, [])]
        if any(normalize_typed_answer(form) == bases[number].lower() for form in forms):
            raise PracticeFileError(f"a resposta da lacuna {number} é igual à base ({bases[number]})")

    return {
        "topic": header["TOPIC"],
        "instructions": header["INSTRUCTIONS"],
        "title": title,
        "text": body,
        "example": {"base": bases[0], "answer": answers[0]} if 0 in bases else None,
        "questions": [
            {"number": number, "base": bases[number], "answer": answers[number],
             "accepted": accepted.get(number, []), "clue": clues[number]}
            for number in numbers
        ],
    }


def _parse_gapped_sentences(text: str) -> dict:
    """
    Gapped sentences (formato do exame de Proficiency): cada item tem três
    frases com a mesma lacuna [[N]], e uma só palavra completa as três.

    Formato (depois do cabeçalho):

        QUESTIONS:
        1:
        - If you need advice on this subject, the best person to [[1]] is Mr Gardener.
        - I think we should [[1]] the problem with caution, as there may be repercussions.
        - As we [[1]] New York harbour, we'll sail past the Statue of Liberty.
        CLUE: The same verb means to go to someone, to deal with a problem and to come near a place.

        ANSWERS: 1=approach

    Regras:
    - QUESTIONS: logo a seguir ao cabeçalho;
    - itens numerados a partir de 1, sem saltos; \"N:\" vazio, três linhas
      \"- frase\" com exactamente uma lacuna [[N]] cada (o número do item), e
      CLUE:;
    - ANSWERS: uma palavra por item; ACCEPTED: opcional com outras formas.

    Returns:
        content = {\"topic\", \"instructions\",
                   \"questions\": [{\"number\", \"sentences\": [frase], \"answer\", \"accepted\", \"clue\"}]}

    Raises:
        PracticeFileError: qualquer desvio a estas regras.
    """
    lines = _split_lines(text)
    header, index = _read_header(lines)
    questions: list[dict] = []
    section: str | None = None
    answers_start: int | None = None

    def close(line_number: int | None) -> None:
        """Recusa o item anterior se não tiver três frases e CLUE:."""
        if not questions:
            return
        current = questions[-1]
        where = f"linha {line_number}: " if line_number else ""
        if len(current["sentences"]) != 3 or current["clue"] is None:
            raise PracticeFileError(f"{where}o item {current['number']} precisa de três frases \"- \" e CLUE:")

    for position in range(index, len(lines)):
        line = lines[position].strip()
        line_number = position + 1
        if not line:
            continue
        if section is None:
            if line != "QUESTIONS:":
                raise PracticeFileError(f"linha {line_number}: esperava QUESTIONS: logo a seguir ao cabeçalho")
            section = "questions"
            continue
        if line.startswith("ANSWERS:"):
            close(line_number)
            answers_start = position
            break
        match = NUMBERED_LINE.match(line)
        if match:
            close(line_number)
            number = int(match.group(1))
            if number != len(questions) + 1 or match.group(2).strip():
                raise PracticeFileError(f"linha {line_number}: item {number} fora de sequência ou com texto na linha \"N:\"")
            questions.append({"number": number, "sentences": [], "answer": None, "accepted": [], "clue": None})
            continue
        if not questions:
            raise PracticeFileError(f"linha {line_number}: linha antes do primeiro item: {line!r}")
        current = questions[-1]
        if line.startswith("- ") and current["clue"] is None:
            sentence = line[2:].strip()
            if GAP_MARKER.findall(sentence) != [str(current["number"])] or sentence.count("[[") != 1:
                raise PracticeFileError(f"linha {line_number}: cada frase do item {current['number']} tem exactamente a lacuna [[{current['number']}]]")
            if len(current["sentences"]) == 3:
                raise PracticeFileError(f"linha {line_number}: o item {current['number']} tem mais de três frases")
            current["sentences"].append(sentence)
            continue
        if line.startswith("CLUE:") and current["clue"] is None and line[len("CLUE:"):].strip():
            current["clue"] = line[len("CLUE:"):].strip()
            continue
        raise PracticeFileError(f"linha {line_number}: linha inesperada no item {current['number']}: {line!r}")

    if not questions:
        raise PracticeFileError("sem QUESTIONS: ou sem itens")
    if answers_start is None:
        raise PracticeFileError("falta ANSWERS:")
    answers, accepted = _read_answer_lines(lines, answers_start, [question["number"] for question in questions])
    for question in questions:
        question["answer"] = answers[question["number"]]
        question["accepted"] = accepted.get(question["number"], [])
    return {"topic": header["TOPIC"], "instructions": header["INSTRUCTIONS"], "questions": questions}


# Mínimo e máximo de segundos que um long turn pode pedir ao aluno.
LONG_TURN_SECONDS = (30, 300)


def _parse_spoken_long_turn(text: str) -> dict:
    """
    Long turn falado (formato do exame de Proficiency): o aluno fala cerca de
    dois minutos sobre a pergunta de um cartão; depois o bot, como o outro
    candidato, responde, e segue-se uma discussão por fases. O cartão é o do
    collaborative task do exame (TITLE: e BULLETS:, desenhado pelo
    SpidergramCard).

    Formato (depois do cabeçalho):

        CARD:
        TITLE: In what ways has technology changed the way in which people communicate with one another?
        BULLETS: mobile phones | e-mail | Internet chat rooms
        SPEAKING_SECONDS: 120
        ROLE_BOT: the other candidate in a speaking exam, a friendly student of your age
        PHASES:
        1: Talk about the question on the card for about two minutes.
        BOT: Say whether you agree with what the learner said and add one idea of your own.
        2: ...
        BOT: ...
        POSSIBLE_ANSWER:
        NICK: Well, I think ...
        JOANNA: I agree with Nick ...

    Regras:
    - CARD:, TITLE:, BULLETS: (2 a 5 ideias separadas por \"|\"),
      SPEAKING_SECONDS: (30 a 300, o tempo do long turn, que o ecrã mostra como
      guia), ROLE_BOT: e PHASES:, por esta ordem;
    - fases numeradas a partir de 1, sem saltos, pelo menos duas; cada uma
      com a tarefa do aluno na linha \"N:\" e BOT: com o que o bot faz depois
      de o aluno falar; a fase 1 é o long turn;
    - POSSIBLE_ANSWER: opcional, no fim, com as falas \"NOME: texto\" de uma
      resposta possível (mostrada só no fim).

    Returns:
        content = {\"topic\", \"instructions\", \"card\": {\"title\", \"bullets\": [ideia]},
                   \"speaking_seconds\", \"role_bot\",
                   \"phases\": [{\"number\", \"task\", \"bot\"}],
                   \"possible_answer\": [{\"speaker\", \"text\"}] | None}

    Raises:
        PracticeFileError: qualquer desvio a estas regras.
    """
    lines = _split_lines(text)
    header, index = _read_header(lines)
    fields = ("CARD:", "TITLE:", "BULLETS:", "SPEAKING_SECONDS:", "ROLE_BOT:", "PHASES:")
    values: dict[str, str] = {}
    phases: list[dict] = []
    possible: list[dict] | None = None
    section = 0

    for position in range(index, len(lines)):
        line = lines[position].strip()
        line_number = position + 1
        if not line:
            continue
        if section < len(fields):
            field = fields[section]
            if not line.startswith(field):
                raise PracticeFileError(f"linha {line_number}: esperava {field} (CARD, TITLE, BULLETS, SPEAKING_SECONDS, ROLE_BOT e PHASES por esta ordem)")
            value = line[len(field):].strip()
            if field in ("CARD:", "PHASES:"):
                if value:
                    raise PracticeFileError(f"linha {line_number}: {field} fica sozinho na linha")
            elif not value:
                raise PracticeFileError(f"linha {line_number}: {field} está vazio")
            values[field] = value
            section += 1
            continue
        if possible is not None:
            match = SPEAKER_LINE.match(line)
            if not match:
                raise PracticeFileError(f"linha {line_number}: fala da resposta possível sem o formato \"NOME: texto\"")
            possible.append({"speaker": match.group(1), "text": match.group(2).strip()})
            continue
        if line == "POSSIBLE_ANSWER:":
            if not phases or phases[-1]["bot"] is None:
                raise PracticeFileError(f"linha {line_number}: POSSIBLE_ANSWER: só depois das fases completas")
            possible = []
            continue
        match = NUMBERED_LINE.match(line)
        if match:
            number = int(match.group(1))
            if phases and phases[-1]["bot"] is None:
                raise PracticeFileError(f"linha {line_number}: a fase {phases[-1]['number']} não tem BOT:")
            if number != len(phases) + 1 or not match.group(2).strip():
                raise PracticeFileError(f"linha {line_number}: fase {number} fora de sequência ou sem tarefa")
            phases.append({"number": number, "task": match.group(2).strip(), "bot": None})
            continue
        if line.startswith("BOT:") and phases and phases[-1]["bot"] is None and line[len("BOT:"):].strip():
            phases[-1]["bot"] = line[len("BOT:"):].strip()
            continue
        raise PracticeFileError(f"linha {line_number}: linha inesperada: {line!r}")

    if section < len(fields):
        raise PracticeFileError(f"falta {fields[section]}")
    bullets = [bullet.strip() for bullet in values["BULLETS:"].split("|")]
    if not 2 <= len(bullets) <= 5 or any(not bullet for bullet in bullets) or len(set(bullets)) != len(bullets):
        raise PracticeFileError("BULLETS: precisa de 2 a 5 ideias diferentes, separadas por \"|\"")
    seconds = values["SPEAKING_SECONDS:"]
    if not seconds.isdigit() or not LONG_TURN_SECONDS[0] <= int(seconds) <= LONG_TURN_SECONDS[1]:
        raise PracticeFileError(f"SPEAKING_SECONDS: tem de ser um número de {LONG_TURN_SECONDS[0]} a {LONG_TURN_SECONDS[1]}")
    if len(phases) < 2:
        raise PracticeFileError("o long turn precisa de pelo menos duas fases (o long turn e a resposta)")
    if phases[-1]["bot"] is None:
        raise PracticeFileError(f"a fase {phases[-1]['number']} não tem BOT:")
    if possible is not None and not possible:
        raise PracticeFileError("POSSIBLE_ANSWER: está vazio")
    return {
        "topic": header["TOPIC"],
        "instructions": header["INSTRUCTIONS"],
        "card": {"title": values["TITLE:"], "bullets": bullets},
        "speaking_seconds": int(seconds),
        "role_bot": values["ROLE_BOT:"],
        "phases": phases,
        "possible_answer": possible,
    }


def check_exercise_folder(path: Path, unit_dir: Path, exercise_type: str, content: dict) -> None:
    """
    Verifica a pasta de um exercício já lido.

    - Um exercício numa subpasta da unidade tem de ser <nome>/<nome>.txt.
    - Os tipos de FOLDER_EXERCISE_TYPES têm de estar numa pasta própria.
    - Os áudios indicados em AUDIO_FILE: (o do exercício ou os das partes)
      têm de existir ao lado do .txt.

    Raises:
        PracticeFileError: qualquer uma destas regras falha.
    """
    in_own_folder = path.parent != unit_dir
    if in_own_folder and (path.parent.parent != unit_dir or path.stem != path.parent.name):
        raise PracticeFileError("numa subpasta da unidade, o exercício tem de ser <nome>/<nome>.txt")
    if exercise_type in FOLDER_EXERCISE_TYPES and not in_own_folder:
        raise PracticeFileError(
            f"um {exercise_type} fica numa pasta própria com os ficheiros de apoio: "
            f"{path.stem}/{path.name}"
        )
    audio_files = [(content.get("audio") or {}).get("file")] + [part.get("audio_file") for part in content.get("parts") or []]
    for audio_file in audio_files:
        if audio_file and not (path.parent / audio_file).is_file():
            raise PracticeFileError(f"AUDIO_FILE: {audio_file} não existe ao lado do .txt")


def exercise_files(unit_dir: Path) -> tuple[list[Path], list[str]]:
    """
    Ficheiros de exercício de uma pasta de unidade: <nome>.txt e
    <nome>/<nome>.txt.

    Returns:
        (ficheiros .txt por ordem, erros de subpastas mal formadas).
    """
    files = sorted(unit_dir.glob("*.txt"))
    folder_errors: list[str] = []
    for folder in sorted(p for p in unit_dir.iterdir() if p.is_dir()):
        texts = sorted(folder.glob("*.txt"))
        expected = folder / f"{folder.name}.txt"
        if texts != [expected]:
            folder_errors.append(
                f"{folder}: a pasta de um exercício tem de ter só {expected.name} "
                f"(encontrados: {[p.name for p in texts] or 'nenhum .txt'})"
            )
            continue
        files.append(expected)
    return files, folder_errors


# exercise_type → parser. Cada tipo de PracticeExercise.EXERCISE_TYPE_CHOICES
# só pode ser importado se tiver aqui um parser.
PARSERS: dict[str, Callable[[str], dict]] = {
    "gap_multiple_choice": _parse_gap_multiple_choice,
    "gap_word_box": _parse_gap_word_box,
    "gap_verb_box": _parse_gap_verb_box,
    "word_order": _parse_word_order,
    "letter_order": _parse_letter_order,
    "sentence_correction": _parse_sentence_correction,
    "excerpt_order": _parse_excerpt_order,
    "statement_choice": _parse_statement_choice,
    "matching": _parse_matching,
    "word_insertion": _parse_word_insertion,
    "gap_verb_form": _parse_gap_verb_form,
    "dialogue_multiple_choice": _parse_dialogue_multiple_choice,
    "reading_multiple_choice": _parse_reading_multiple_choice,
    "guided_writing": _parse_guided_writing,
    "spoken_roleplay": _parse_spoken_roleplay,
    "listening_multiple_choice": _parse_listening_multiple_choice,
    "key_word_transformation": _parse_key_word_transformation,
    "word_formation": _parse_word_formation,
    "gapped_sentences": _parse_gapped_sentences,
    "spoken_long_turn": _parse_spoken_long_turn,
}


# Chaves cujo texto nunca leva formatação: respostas e formas aceites (a
# correcção compara-as como texto), palavras e opções que vão para botões,
# a frase que vai para dentro da caixa do sentence_correction, as expressões e
# as falas modelo da parte oral (comparadas com a transcrição e lidas pelo
# TTS) e os nomes de falantes e de campos.
PLAIN_TEXT_KEYS = frozenset({
    "answer", "accepted", "box", "sentence", "letters", "words", "options", "punctuation",
    "speaker", "speakers", "verb", "item_verbs", "label", "hint", "targets", "model", "word",
    "audio_file", "file", "type", "keyword", "base", "bullets", "word_limits", "speaking_seconds",
})
# Negrito e itálico de markdown, como os lê o frontend
# (components/chat/assessment/utils/markdown.tsx: renderBold).
BOLD_MARKUP = re.compile(r"\*\*[^*]+\*\*")
ITALIC_MARKUP = re.compile(r"\*[^*]+\*")
# Sublinhado (__assim__): as partes sublinhadas do livro a que as perguntas se
# referem (os diálogos de um matching). O ecrã desenha-o com <u>.
UNDERLINE_MARKUP = re.compile(r"__([^_]+?)__")


def _markup_error(text: str) -> str | None:
    """
    Problema de formatação num texto que o ecrã formata, ou None: asteriscos
    que não fecham, negrito ou itálico vazios ou a atravessar uma lacuna [[N]]
    (o ecrã parte o texto nas lacunas e não conseguiria desenhá-lo).

    Lê como o renderBold do frontend: primeiro o negrito, depois o itálico no
    que sobra. Procurar o itálico no texto com o negrito lá dentro confundia o
    fim de um negrito e o início do seguinte ("**A.** **B.**") com um
    itálico vazio.
    """
    for match in BOLD_MARKUP.finditer(text):
        if "[[" in match.group(0) or not match.group(0).strip("*").strip():
            return f"negrito a atravessar uma lacuna ou vazio: {match.group(0)!r}"
    for match in UNDERLINE_MARKUP.finditer(text):
        if "[[" in match.group(0) or not match.group(1).strip() or "*" in match.group(1):
            return f"sublinhado a atravessar uma lacuna, vazio ou com outra formatação: {match.group(0)!r}"
    if "__" in UNDERLINE_MARKUP.sub("", text):
        return f"sublinhado sem par (use __sublinhado__): {text!r}"
    without_bold = BOLD_MARKUP.sub(" ", text)
    for match in ITALIC_MARKUP.finditer(without_bold):
        if "[[" in match.group(0) or not match.group(0).strip("*").strip():
            return f"itálico a atravessar uma lacuna ou vazio: {match.group(0)!r}"
    if "*" in ITALIC_MARKUP.sub("", without_bold):
        return f"asterisco sem par (use *itálico* ou **negrito**): {text!r}"
    return None


def check_markup(content, path: str = "") -> None:
    """
    Confirma a formatação de todo o texto de um exercício já lido pelo parser.

    O itálico do livro escreve-se *assim* e o negrito **assim**, em qualquer
    texto que o aluno lê (enunciado, frases, diálogos, textos de apoio,
    transcrição, pistas). Nas chaves de PLAIN_TEXT_KEYS não pode haver
    asteriscos nenhuns.

    Raises:
        PracticeFileError: asterisco num texto sem formatação, ou formatação
        mal fechada.
    """
    if isinstance(content, dict):
        for key, value in content.items():
            where = f"{path}.{key}" if path else str(key)
            if key in PLAIN_TEXT_KEYS:
                if "*" in json.dumps(value, ensure_ascii=False):
                    raise PracticeFileError(f"{where}: este texto não leva formatação (sem asteriscos)")
                continue
            check_markup(value, where)
    elif isinstance(content, list):
        for position, value in enumerate(content):
            check_markup(value, f"{path}[{position}]")
    elif isinstance(content, str):
        problem = _markup_error(content)
        if problem:
            raise PracticeFileError(f"{path}: {problem}")


def read_exercise_file(path: Path, valid_types: set[str]) -> tuple[str, dict]:
    """
    Lê e valida um ficheiro de exercício.

    Args:
        path:        ficheiro .txt a ler.
        valid_types: exercise_type aceites pelo modelo.

    Returns:
        (exercise_type, content).

    Raises:
        PracticeFileError: ficheiro ilegível, TYPE desconhecido ou sem parser,
        ou conteúdo que não segue o formato do tipo.
    """
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise PracticeFileError(f"erro a ler: {exc}") from exc
    header, _ = _read_header(_split_lines(text))
    exercise_type = header["TYPE"]
    if exercise_type not in valid_types:
        raise PracticeFileError(f"TYPE desconhecido: {exercise_type!r}")
    parser = PARSERS.get(exercise_type)
    if parser is None:
        raise PracticeFileError(f"TYPE {exercise_type!r} ainda não tem formato .txt no Practice")
    content = parser(text)
    check_markup(content)
    return exercise_type, content


class Command(BaseCommand):
    """
    Percorre as pastas de fixtures do Practice, interpreta cada ficheiro
    de exercício com o parser do seu tipo e grava os PracticeExercise.
    """
    help = "Importa o banco de exercícios do Practice (PracticeExercise) a partir dos ficheiros .txt por skill"

    def add_arguments(self, parser):
        """Filtros de âmbito (--level/--variant/--unit/--skill) e modos --dry-run/--overwrite/--flush."""
        parser.add_argument("--level", default=None, help="Filtrar por nível (ex: B1)")
        parser.add_argument("--variant", default=None, help="Filtrar por variante (uk/us)")
        parser.add_argument("--unit", default=None, help="Filtrar por pasta de unidade (ex: unit_1)")
        parser.add_argument("--skill", default=None, help="Filtrar por skill (ex: vocabulary, a pasta my_vocabulary)")
        parser.add_argument("--dry-run", action="store_true", help="Valida e mostra o que faria, sem gravar nada")
        parser.add_argument("--overwrite", action="store_true", help="Actualiza exercícios já importados")
        parser.add_argument(
            "--flush", action="store_true",
            help="Apaga, sem confirmação, os exercícios abrangidos pelos filtros antes de importar",
        )

    def handle(self, *args, **options):
        """
        Percorre as pastas de CARD_SKILLS, valida cada ficheiro e grava-o em
        PracticeExercise. Ficheiros inválidos são reportados em stderr,
        contados como erro, e o comando continua. No fim mostra os totais.
        """
        from api.models import CurriculumUnit, PracticeExercise

        dry_run = options["dry_run"]
        overwrite = options["overwrite"]
        do_flush = options["flush"]
        filter_level = options["level"].upper() if options["level"] else None
        filter_variant = options["variant"].lower() if options["variant"] else None
        filter_unit = options["unit"].lower() if options["unit"] else None
        filter_skill = options["skill"].lower() if options["skill"] else None

        valid_skills = {key for key, _ in PracticeExercise.SKILL_CHOICES}
        valid_types = {key for key, _ in PracticeExercise.EXERCISE_TYPE_CHOICES}

        if filter_unit and not re.fullmatch(r"unit_\d+", filter_unit):
            raise CommandError(f"--unit tem de ter a forma unit_<N> (recebido: {options['unit']})")
        if filter_skill and filter_skill not in valid_skills:
            raise CommandError(f"--skill inválido: {filter_skill}. Válidos: {', '.join(sorted(valid_skills))}")

        if do_flush and not dry_run:
            qs = PracticeExercise.objects.all()
            if filter_level:
                qs = qs.filter(unit__level__code=filter_level)
            if filter_variant:
                qs = qs.filter(variant=filter_variant.upper())
            if filter_unit:
                qs = qs.filter(unit__order=int(filter_unit.split("_")[1]))
            if filter_skill:
                qs = qs.filter(skill=filter_skill)
            deleted_count, _ = qs.delete()
            self.stdout.write(self.style.WARNING(f"FLUSH — {deleted_count} exercício(s) eliminado(s)"))

        card_dirs = sorted(p for p in PRACTICE_DIR.iterdir() if p.is_dir()) if PRACTICE_DIR.exists() else []
        for card_dir in card_dirs:
            if card_dir.name not in CARD_SKILLS and card_dir.name not in NON_EXERCISE_CARDS:
                self.stderr.write(self.style.WARNING(f"Pasta '{card_dir}' não é um cartão do Practice — ignorada"))
        exercise_cards = [p for p in card_dirs if p.name in CARD_SKILLS]
        if not exercise_cards:
            self.stdout.write(self.style.WARNING(f"Nenhuma pasta de cartão com exercícios em {PRACTICE_DIR} — nada para importar."))
            return

        created = updated = skipped = errors = 0

        for card_dir in exercise_cards:
            skill = CARD_SKILLS[card_dir.name]
            if filter_skill and skill != filter_skill:
                continue

            for level_dir in sorted(p for p in card_dir.iterdir() if p.is_dir()):
                level = level_dir.name.upper()
                if filter_level and level != filter_level:
                    continue

                for variant_dir in sorted(p for p in level_dir.iterdir() if p.is_dir()):
                    variant = variant_dir.name.lower()
                    if filter_variant and variant != filter_variant:
                        continue

                    for unit_dir in sorted(p for p in variant_dir.iterdir() if p.is_dir()):
                        unit_name = unit_dir.name.lower()
                        if filter_unit and unit_name != filter_unit:
                            continue
                        unit_match = re.match(r"unit_(\d+)$", unit_name)
                        if not unit_match:
                            self.stderr.write(self.style.WARNING(f"Pasta '{unit_dir}' não segue 'unit_<N>' — ignorada"))
                            continue

                        curriculum_unit = CurriculumUnit.objects.filter(
                            level__code=level, order=int(unit_match.group(1)),
                        ).first()
                        if not curriculum_unit:
                            self.stderr.write(self.style.ERROR(
                                f"{unit_dir}: CurriculumUnit {level} order={unit_match.group(1)} não existe "
                                f"— corre load_lessons primeiro. Saltada."
                            ))
                            errors += 1
                            continue

                        for json_file in sorted(unit_dir.glob("*.json")):
                            self.stderr.write(self.style.ERROR(
                                f"{json_file}: formato .json já não é suportado — converte para .txt e apaga este ficheiro"
                            ))
                            errors += 1

                        txt_files, folder_errors = exercise_files(unit_dir)
                        for message in folder_errors:
                            self.stderr.write(self.style.ERROR(message))
                            errors += 1

                        for txt_file in txt_files:
                            fixture_key = txt_file.relative_to(PRACTICE_DIR).as_posix()
                            try:
                                exercise_type, content = read_exercise_file(txt_file, valid_types)
                                check_exercise_folder(txt_file, unit_dir, exercise_type, content)
                                missing_feedback = _required_feedback_error(skill, content)
                                if missing_feedback:
                                    raise PracticeFileError(f"{missing_feedback} (obrigatório em {card_dir.name})")
                            except PracticeFileError as exc:
                                self.stderr.write(self.style.ERROR(f"{txt_file}: {exc}"))
                                errors += 1
                                continue

                            existing = None if do_flush else PracticeExercise.objects.filter(fixture_key=fixture_key).first()
                            if existing and not overwrite:
                                skipped += 1
                                continue

                            if dry_run:
                                self.stdout.write(
                                    f"[dry-run] {'actualizaria' if existing else 'criaria'}: {fixture_key} ({exercise_type})"
                                )
                                updated += existing is not None
                                created += existing is None
                                continue

                            _, was_created = PracticeExercise.objects.update_or_create(
                                fixture_key=fixture_key,
                                defaults={
                                    "unit": curriculum_unit,
                                    "variant": variant.upper(),
                                    "skill": skill,
                                    "exercise_type": exercise_type,
                                    "content": content,
                                    "source": "",
                                    "active": True,
                                },
                            )
                            if was_created:
                                created += 1
                            else:
                                updated += 1

        prefix = "[dry-run] " if dry_run else ""
        self.stdout.write(self.style.SUCCESS(
            f"{prefix}Practice — criados: {created}, actualizados: {updated}, "
            f"saltados (já existiam): {skipped}, erros: {errors}"
        ))
