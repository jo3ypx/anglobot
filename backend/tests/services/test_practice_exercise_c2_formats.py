"""
tests/services/test_practice_exercise_c2_formats.py

Testes dos formatos do banco do Practice acrescentados para o C2
(management/commands/load_practice_exercises.py,
services/practice/bank_grading.py e services/practice/spoken_long_turn.py),
sem BD:
1. key_word_transformation (notação do Progress Check, 3 a 8 palavras);
2. word_formation (notação do exame, [[N:BASE]]);
3. gapped_sentences (três frases com a mesma lacuna);
4. spoken_long_turn (cartão, fases e resumo contado pelo código);
5. matching com os diálogos de onde vêm as opções (sublinhado __…__);
6. reading com vários textos (TEXT: N em cada parte);
7. parte de escrita no listening (WRITE: yes, com ACCEPTED:);
8. excerto da tarefa do guided_writing (TASK_TEXT:);
9. sublinhado na formatação (check_markup).
Cada formato tem a lista de desvios que o loader recusa.
"""
import pytest

from api.management.commands.load_practice_exercises import (
    PracticeFileError,
    _parse_gapped_sentences,
    _parse_guided_writing,
    _parse_key_word_transformation,
    _parse_listening_multiple_choice,
    _parse_matching,
    _parse_reading_multiple_choice,
    _parse_spoken_long_turn,
    _parse_word_formation,
    check_markup,
)
from api.selectors.practice.practice_bank import content_for_learner
from api.services.practice.bank_grading import GRADABLE_TYPES, grade_exercise
from api.services.practice.spoken_long_turn import idea_mentioned, spoken_long_turn_summary


def _rejects(parser, broken: dict[str, str]) -> None:
    """Confirma que o parser recusa cada um dos textos dados com `PracticeFileError`."""
    for label, text in broken.items():
        with pytest.raises(PracticeFileError):
            parser(text)
            raise AssertionError(f"não recusou: {label}")


# Transformação por palavra-chave, com duas respostas aceites no primeiro item.
KWT = """TYPE: key_word_transformation
TOPIC: Key word transformations
INSTRUCTIONS: Complete the second sentence.

QUESTIONS:
1: In an emergency, Peter is someone you can always rely on.
KEYWORD: down
TEMPLATE: Peter ........... in an emergency.
CLUE: A phrasal verb with "let".
ACCEPTED:
- will never let you down
- would never let you down

2: I couldn't care less which one of you does the shopping.
KEYWORD: difference
TEMPLATE: It ........... which one of you does the shopping.
CLUE: "make a difference to".
ACCEPTED:
- makes no difference to me
"""


class KeyWordTransformationTests:
    """O tipo `key_word_transformation`: frase, palavra-chave, modelo e respostas aceites."""
    def test_le_frase_palavra_chave_modelo_e_respostas(self):
        """
        O limite de palavras é de 3 a 8, a primeira alternativa vira resposta e as outras ficam
        como aceites.
        """
        content = _parse_key_word_transformation(KWT)
        first = content["questions"][0]
        assert content["word_limits"] == [3, 8]
        assert first["keyword"] == "down"
        assert first["template"] == "Peter ........... in an emergency."
        assert first["answer"] == "will never let you down"
        assert first["accepted"] == ["would never let you down"]
        assert content["questions"][1]["accepted"] == []

    def test_o_aluno_ve_a_frase_e_o_modelo_mas_nao_as_respostas(self):
        """
        O aluno vê a frase, a palavra-chave e o modelo, e não vê respostas, alternativas nem pista.
        """
        visible = content_for_learner(_parse_key_word_transformation(KWT))
        question = visible["questions"][0]
        assert question["sentence"] and question["keyword"] and question["template"]
        assert not {"answer", "accepted", "clue"} & set(question)

    def test_correccao_aceita_alternativas_e_ignora_maiusculas(self):
        """
        A correcção aceita as alternativas sem distinguir maiúsculas nem espaços a mais, e uma
        resposta errada permite nova tentativa sem revelar a certa.
        """
        content = _parse_key_word_transformation(KWT)
        assert "key_word_transformation" in GRADABLE_TYPES
        result = grade_exercise(
            "key_word_transformation", content, {"1": "Would never let you  down", "2": "is no difference"}, reveal=False,
        )
        assert [item["correct"] for item in result["results"]] == [True, False]
        assert result["results"][1]["retry_allowed"] and result["results"][1]["correct_answer"] is None

    def test_recusa_desvios(self):
        """
        O leitor recusa a falta de QUESTIONS: ou de KEYWORD:, palavra-chave com espaço, modelo sem
        lacuna ou com duas, falta de CLUE:, respostas sem a palavra-chave, com mais de oito ou menos
        de três palavras, repetidas, ACCEPTED: vazio, e perguntas ou campos fora de ordem.
        """
        _rejects(_parse_key_word_transformation, {
            "sem QUESTIONS": KWT.replace("QUESTIONS:\n", ""),
            "sem KEYWORD": KWT.replace("KEYWORD: down\n", ""),
            "palavra-chave com espaço": KWT.replace("KEYWORD: down", "KEYWORD: let down"),
            "modelo sem lacuna": KWT.replace("Peter ........... in", "Peter in"),
            "modelo com duas lacunas": KWT.replace("in an emergency.\nCLUE", "........... emergency.\nCLUE"),
            "sem CLUE": KWT.replace('CLUE: A phrasal verb with "let".\n', ""),
            "resposta sem a palavra-chave": KWT.replace("- would never let you down", "- would never disappoint you"),
            "resposta com mais de 8 palavras": KWT.replace("- would never let you down", "- would never ever in his life let you down"),
            "resposta com menos de 3 palavras": KWT.replace("- makes no difference to me", "- difference"),
            "resposta repetida": KWT.replace("- would never let you down", "- Will never let you down"),
            "ACCEPTED sem respostas": KWT.replace("- makes no difference to me\n", ""),
            "perguntas fora de ordem": KWT.replace("2: I couldn't", "3: I couldn't"),
            "campos fora de ordem": KWT.replace("KEYWORD: down\nTEMPLATE: Peter ........... in an emergency.",
                                                "TEMPLATE: Peter ........... in an emergency.\nKEYWORD: down"),
        })


# Formação de palavras, com a base de cada lacuna na notação [[N:BASE]].
WORD_FORMATION = """TYPE: word_formation
TOPIC: Word formation
INSTRUCTIONS: Complete each gap with a word formed from the word in capitals.

TITLE: Developments in the Internet Bridal Industry
TEXT:
A healthy [[0:INJECT]] of cash through a new marketing [[1:PARTNER]].

In [[2:ADD]] to the cash, the site lands valuable ties.

QUESTIONS:
1:
CLUE: A noun for a business agreement.

2:
CLUE: "In ... to" means "as well as".

ANSWERS: 0=injection | 1=partnership | 2=addition
ACCEPTED: 1=partnership deal
"""


class WordFormationTests:
    """O tipo `word_formation`: título, texto, bases das lacunas e correcção."""
    def test_le_titulo_texto_exemplo_e_bases(self):
        """
        O título e o texto saem, a lacuna 0 vira exemplo, cada pergunta guarda a sua base, e os
        parágrafos do texto ficam separados.
        """
        content = _parse_word_formation(WORD_FORMATION)
        assert content["title"] == "Developments in the Internet Bridal Industry"
        assert content["example"] == {"base": "INJECT", "answer": "injection"}
        assert [(q["number"], q["base"], q["answer"]) for q in content["questions"]] == [
            (1, "PARTNER", "partnership"), (2, "ADD", "addition"),
        ]
        assert content["questions"][0]["accepted"] == ["partnership deal"]
        assert "\n\n" in content["text"]

    def test_o_aluno_nao_ve_respostas_e_o_texto_nao_as_tem(self):
        """
        O texto mostrado ao aluno não contém as respostas, e as perguntas saem sem resposta,
        alternativas nem pista.
        """
        visible = content_for_learner(_parse_word_formation(WORD_FORMATION))
        assert "partnership" not in visible["text"] and "addition" not in visible["text"]
        assert all(not {"answer", "accepted", "clue"} & set(q) for q in visible["questions"])

    def test_correccao(self):
        """A correcção ignora maiúsculas e, com a revelação, devolve a resposta certa."""
        content = _parse_word_formation(WORD_FORMATION)
        result = grade_exercise("word_formation", content, {"1": "Partnership", "2": "adding"}, reveal=True)
        assert [item["correct"] for item in result["results"]] == [True, False]
        assert result["results"][1]["correct_answer"] == "addition"

    def test_recusa_desvios(self):
        """
        O leitor recusa a falta de TITLE: ou de QUESTIONS:, bases em minúsculas, lacunas sem base ou
        com saltos, pistas em falta, texto na linha do número, respostas em falta ou iguais à base,
        e alternativas para o exemplo.
        """
        _rejects(_parse_word_formation, {
            "sem TITLE": WORD_FORMATION.replace("TITLE: Developments in the Internet Bridal Industry\n", ""),
            "base em minúsculas": WORD_FORMATION.replace("[[1:PARTNER]]", "[[1:partner]]"),
            "lacuna sem base": WORD_FORMATION.replace("[[1:PARTNER]]", "[[1]]"),
            "lacunas com salto": WORD_FORMATION.replace("[[2:ADD]]", "[[3:ADD]]"),
            "pista em falta": WORD_FORMATION.replace('CLUE: "In ... to" means "as well as".\n', ""),
            "texto na linha N:": WORD_FORMATION.replace("1:\nCLUE", "1: partner\nCLUE"),
            "resposta em falta": WORD_FORMATION.replace(" | 2=addition", ""),
            "resposta igual à base": WORD_FORMATION.replace("2=addition", "2=add"),
            "exemplo com ACCEPTED": WORD_FORMATION.replace("ACCEPTED: 1=partnership deal", "ACCEPTED: 0=injections"),
            "sem QUESTIONS": WORD_FORMATION.replace("QUESTIONS:\n", ""),
        })


# Uma palavra que serve as três frases de cada item.
GAPPED = """TYPE: gapped_sentences
TOPIC: One word, several meanings
INSTRUCTIONS: Write one word that fits the gap in all three sentences.

QUESTIONS:
1:
- If you need advice, the best person to [[1]] is Mr Gardener.
- I think we should [[1]] the problem with caution.
- As we [[1]] New York harbour, we'll sail past the Statue of Liberty.
CLUE: To speak to, to deal with, to come near.

2:
- I think it's [[2]] to say you could have tried harder.
- Keith has done a [[2]] amount of work.
- Sally gets her [[2]] complexion from her mother.
CLUE: Reasonable, quite large, light in colour.

ANSWERS: 1=approach | 2=fair
"""


class GappedSentencesTests:
    """O tipo `gapped_sentences`: três frases por item e uma só resposta."""
    def test_le_tres_frases_por_item(self):
        """Cada item traz três frases e a sua resposta."""
        content = _parse_gapped_sentences(GAPPED)
        assert [len(q["sentences"]) for q in content["questions"]] == [3, 3]
        assert content["questions"][1]["answer"] == "fair"

    def test_uma_resposta_para_as_tres_lacunas(self):
        """
        A correcção ignora maiúsculas e espaços, e o aluno não vê resposta, alternativas nem pista.
        """
        content = _parse_gapped_sentences(GAPPED)
        result = grade_exercise("gapped_sentences", content, {"1": " Approach ", "2": "fine"}, reveal=False)
        assert [item["correct"] for item in result["results"]] == [True, False]
        visible = content_for_learner(content)
        assert all(not {"answer", "accepted", "clue"} & set(q) for q in visible["questions"])

    def test_recusa_desvios(self):
        """
        O leitor recusa itens com duas ou quatro frases, lacunas com o número errado, frases sem
        lacuna, falta de CLUE: ou de ANSWERS:, e texto na linha do número.
        """
        _rejects(_parse_gapped_sentences, {
            "só duas frases": GAPPED.replace("- Keith has done a [[2]] amount of work.\n", ""),
            "quatro frases": GAPPED.replace("- Keith has", "- Keith [[2]] again.\n- Keith has"),
            "lacuna com o número errado": GAPPED.replace("- I think we should [[1]]", "- I think we should [[2]]"),
            "frase sem lacuna": GAPPED.replace("best person to [[1]] is", "best person is"),
            "sem CLUE": GAPPED.replace("CLUE: To speak to, to deal with, to come near.\n", ""),
            "sem ANSWERS": GAPPED.replace("ANSWERS: 1=approach | 2=fair\n", ""),
            "texto na linha N:": GAPPED.replace("2:\n", "2: fair\n"),
        })


# Turno longo falado: cartão com ideias, duas fases e uma conversa modelo.
LONG_TURN = """TYPE: spoken_long_turn
TOPIC: Technology and communication
INSTRUCTIONS: Talk about the question on the card for about two minutes.

CARD:
TITLE: In what ways has technology changed the way people communicate?
BULLETS: mobile phones | e-mail | Internet chat rooms
SPEAKING_SECONDS: 120
ROLE_BOT: another candidate in a speaking exam
PHASES:
1: Talk about the question on the card for about two minutes.
BOT: Say whether you agree and add one idea of your own.
2: Answer the question: To what extent do you rely on technology?
BOT: Close the discussion in one sentence.
POSSIBLE_ANSWER:
NICK: Well, I think mobile phones have changed everything.
JOANNA: I agree with Nick.
"""


class SpokenLongTurnTests:
    """O tipo `spoken_long_turn`: cartão, fases, conversa modelo e o resumo contado pelo código."""
    def test_le_cartao_fases_e_resposta_possivel(self):
        """
        O cartão sai com título e ideias, os segundos e as fases ficam, e a conversa modelo sai por
        falante.
        """
        content = _parse_spoken_long_turn(LONG_TURN)
        assert content["card"] == {
            "title": "In what ways has technology changed the way people communicate?",
            "bullets": ["mobile phones", "e-mail", "Internet chat rooms"],
        }
        assert content["speaking_seconds"] == 120
        assert [phase["number"] for phase in content["phases"]] == [1, 2]
        assert content["possible_answer"][1] == {"speaker": "JOANNA", "text": "I agree with Nick."}

    def test_resposta_possivel_e_opcional_e_escondida(self):
        """
        A conversa modelo é opcional, não vai para o aluno, e o tipo não é corrigido
        automaticamente.
        """
        without = _parse_spoken_long_turn(LONG_TURN.split("POSSIBLE_ANSWER:")[0])
        assert without["possible_answer"] is None
        assert "possible_answer" not in content_for_learner(_parse_spoken_long_turn(LONG_TURN))
        assert "spoken_long_turn" not in GRADABLE_TYPES

    def test_ideias_do_cartao_na_transcricao(self):
        """
        Uma ideia do cartão é reconhecida na transcrição em singular, plural e sem hífen, e não é
        reconhecida quando não aparece.
        """
        assert idea_mentioned("I send emails every day", "e-mail")
        assert idea_mentioned("people meet in chatrooms", "Internet chat rooms")
        assert idea_mentioned("my mobile phone", "mobile phones")
        assert not idea_mentioned("I write letters", "e-mail")

    def test_resumo_contado_pelo_codigo(self):
        """
        O resumo diz que ideias foram e não foram ditas, os segundos falados e alvo, as fases
        feitas e o total, e traz a conversa modelo.
        """
        content = _parse_spoken_long_turn(LONG_TURN)
        summary = spoken_long_turn_summary(
            content=content, transcripts={1: "Mobile phones and e-mail changed everything.", 2: ""}, seconds=95.4,
        )
        assert summary["ideas_mentioned"] == ["mobile phones", "e-mail"]
        assert summary["ideas_missing"] == ["Internet chat rooms"]
        assert (summary["seconds"], summary["target_seconds"]) == (95, 120)
        assert (summary["phases_done"], summary["phases_total"]) == (1, 2)
        assert summary["possible_answer"][0]["speaker"] == "NICK"

    def test_recusa_desvios(self):
        """
        O leitor recusa a falta de CARD:, uma só ideia, ideias vazias, segundos fora do intervalo,
        fases sem BOT:, uma só fase, fases fora de ordem, conversa modelo vazia, falas sem falante
        e campos fora de ordem.
        """
        _rejects(_parse_spoken_long_turn, {
            "sem CARD": LONG_TURN.replace("CARD:\n", ""),
            "uma só ideia": LONG_TURN.replace("BULLETS: mobile phones | e-mail | Internet chat rooms", "BULLETS: mobile phones"),
            "ideia vazia": LONG_TURN.replace("| e-mail |", "| |"),
            "segundos fora do intervalo": LONG_TURN.replace("SPEAKING_SECONDS: 120", "SPEAKING_SECONDS: 10"),
            "fase sem BOT": LONG_TURN.replace("BOT: Say whether you agree and add one idea of your own.\n", ""),
            "uma só fase": LONG_TURN.split("2: Answer")[0],
            "fases fora de ordem": LONG_TURN.replace("2: Answer", "3: Answer"),
            "resposta possível vazia": LONG_TURN.split("NICK:")[0],
            "fala sem falante": LONG_TURN.replace("JOANNA: I agree", "I agree"),
            "campos fora de ordem": LONG_TURN.replace("SPEAKING_SECONDS: 120\nROLE_BOT: another candidate in a speaking exam",
                                                     "ROLE_BOT: another candidate in a speaking exam\nSPEAKING_SECONDS: 120"),
        })


# Correspondência com os diálogos de onde vêm as opções, sublinhadas com __…__.
MATCHING_DIALOGUES = """TYPE: matching
TOPIC: Telephone conversations
INSTRUCTIONS: Which underlined part could each phrase replace? **Use each letter once.**

OPTIONS: A=I'm afraid | B=Oh, I'm awfully sorry | C=Not at all
DIALOGUES:
A: Hello. Can I speak to Barbara, please?
B: __I'm afraid__ you've got the wrong number.
A: __Oh, I'm awfully sorry__.

A: Sorry to have disturbed you.
B: __Not at all__. Bye.

QUESTIONS:
1: I'm sorry, but …
CLUE: Before bad news.

2: It's quite alright.
CLUE: An answer to an apology.

ANSWERS: 1=A | 2=C
"""


class MatchingDialoguesTests:
    """Os diálogos com as opções sublinhadas no tipo `matching`."""
    def test_le_dialogos_com_as_partes_sublinhadas(self):
        """
        Os diálogos saem por falante com os sublinhados, passam a verificação de formatação, e sem
        DIALOGUES: o campo fica nulo.
        """
        content = _parse_matching(MATCHING_DIALOGUES)
        assert len(content["dialogues"]) == 2
        assert content["dialogues"][0][1] == {"speaker": "B", "text": "__I'm afraid__ you've got the wrong number."}
        check_markup(content)
        assert _parse_matching(MATCHING_DIALOGUES.split("DIALOGUES:")[0] + "QUESTIONS:" + MATCHING_DIALOGUES.split("QUESTIONS:")[1])["dialogues"] is None

    def test_recusa_desvios(self):
        """
        O leitor recusa sublinhados que não são a opção, fora de ordem ou em falta, falas sem
        falante, DIALOGUES: vazio, e DIALOGUES: com EXCHANGE:.
        """
        _rejects(_parse_matching, {
            "sublinhado que não é a opção": MATCHING_DIALOGUES.replace("__Not at all__", "__Not at all, really__"),
            "sublinhados fora de ordem": MATCHING_DIALOGUES.replace("A=I'm afraid | B=Oh, I'm awfully sorry", "A=Oh, I'm awfully sorry | B=I'm afraid"),
            "opção sem sublinhado": MATCHING_DIALOGUES.replace("__Not at all__", "Not at all"),
            "fala sem falante": MATCHING_DIALOGUES.replace("A: Sorry to have", "Sorry to have"),
            "DIALOGUES vazio": MATCHING_DIALOGUES.split("DIALOGUES:")[0] + "DIALOGUES:\n\nQUESTIONS:" + MATCHING_DIALOGUES.split("QUESTIONS:")[1],
            "DIALOGUES com EXCHANGE": MATCHING_DIALOGUES.replace("DIALOGUES:", "EXCHANGE: yes\nDIALOGUES:"),
        })


# Leitura de dois textos, com cada parte a apontar para o seu (TEXT: N).
TWO_TEXTS = """TYPE: reading_multiple_choice
TOPIC: Sign language; Making money on the Net
INSTRUCTIONS: Read the two passages, then answer the questions.

SOURCE_TYPE: article
SOURCE_TITLE: Sign Language
SOURCE_TEXT:
Jonathon Ree's *I See A Voice* explores the dilemma of the deaf.

It took a cleric to make the breakthrough.
SOURCE_TITLE: Making Money on the Net
SOURCE_TEXT:
The Internet boom may be over.

PART: Select the answer which fits best according to the text.
TEXT: 1
1: The text's primary aim is to
A=help people. | B=give information about a publication. | C=teach signs.
CLUE: "Jonathon Ree's *I See A Voice* explores"

PART: Select the answer which fits best according to the text.
TEXT: 2
2: The writer thinks the boom
A=is over. | B=may be over. | C=is starting.
CLUE: "may be over"

ANSWERS: 1=B | 2=B
"""


class ReadingSeveralTextsTests:
    """A leitura com mais do que um texto e a parte que aponta para cada um."""
    def test_le_os_textos_e_a_parte_de_cada_um(self):
        """
        Com dois textos o tipo passa a artigos, cada texto guarda o seu título e parágrafos, e cada
        parte aponta para o seu índice.
        """
        content = _parse_reading_multiple_choice(TWO_TEXTS)
        source = content["source"]
        assert source["type"] == "articles"
        assert [text["title"] for text in source["texts"]] == ["Sign Language", "Making Money on the Net"]
        assert source["texts"][0]["text"].count("\n\n") == 1
        assert [part["text"] for part in content["parts"]] == [0, 1]

    def test_um_so_texto_continua_igual(self):
        """Com um só texto, o tipo do texto de apoio continua a ser artigo."""
        single = TWO_TEXTS.split("SOURCE_TITLE: Making")[0] + "\nPART:" + TWO_TEXTS.split("PART:", 1)[1]
        single = single.replace("TEXT: 1\n", "").replace("TEXT: 2\n", "")
        assert _parse_reading_multiple_choice(single)["source"]["type"] == "article"

    def test_recusa_desvios(self):
        """
        O leitor recusa partes sem TEXT:, TEXT: para um texto que não existe, segundo título ou
        texto vazios, e TEXT: quando só há um texto.
        """
        _rejects(_parse_reading_multiple_choice, {
            "parte sem TEXT": TWO_TEXTS.replace("TEXT: 2\n", ""),
            "texto que não existe": TWO_TEXTS.replace("TEXT: 2", "TEXT: 3"),
            "segundo título vazio": TWO_TEXTS.replace("SOURCE_TITLE: Making Money on the Net", "SOURCE_TITLE:"),
            "segundo texto vazio": TWO_TEXTS.replace("The Internet boom may be over.\n", ""),
            "TEXT com um só texto": TWO_TEXTS.split("SOURCE_TITLE: Making")[0] + "\nPART:" + TWO_TEXTS.split("PART:", 1)[1],
        })


# Compreensão oral com uma parte de escolha e outra de escrita (WRITE: yes).
LISTENING_WRITE = """TYPE: listening_multiple_choice
TOPIC: Long-distance communication through the ages
INSTRUCTIONS: Play the interview, then answer the questions.

AUDIO_FILE: listening_01.mp3
PLAYS_ALLOWED: 2
TRANSCRIPT:
PRESENTER: Judith, what impresses you?
JUDITH: The Romans used a relay system of messengers.

PART: Select True or False for each statement.
1: The Romans used messengers.
A=True | B=False
CLUE: "a relay system of messengers"

PART: Play the interview again, then complete each sentence with a word or short phrase.
WRITE: yes
2: The Romans relied upon a [[2]] of messengers.
CLUE: "a relay system of messengers"

ANSWERS: 1=A | 2=relay
ACCEPTED: 2=relay system
"""


class ListeningWritePartTests:
    """As partes de escrita dentro da compreensão oral."""
    def test_le_a_parte_de_escrita(self):
        """
        A parte fica marcada como de escrita e a pergunta sai sem opções, com resposta e
        alternativas.
        """
        content = _parse_listening_multiple_choice(LISTENING_WRITE)
        assert content["parts"][1]["write"] is True
        question = content["questions"][1]
        assert question["options"] is None and question["answer"] == "relay" and question["accepted"] == ["relay system"]

    def test_correccao_escrita_com_nova_tentativa(self):
        """
        A correcção aceita a alternativa sem distinguir maiúsculas, uma resposta errada permite
        nova tentativa, e o aluno não vê as alternativas.
        """
        content = _parse_listening_multiple_choice(LISTENING_WRITE)
        result = grade_exercise("listening_multiple_choice", content, {"1": "A", "2": "Relay System"}, reveal=False)
        assert [item["correct"] for item in result["results"]] == [True, True]
        wrong = grade_exercise("listening_multiple_choice", content, {"1": "A", "2": "chain"}, reveal=False)
        assert wrong["results"][1]["retry_allowed"] and not wrong["final"]
        assert "accepted" not in content_for_learner(content)["questions"][1]

    def test_recusa_desvios(self):
        """
        O leitor recusa perguntas de escrita sem lacuna, WRITE: com outro valor, ACCEPTED: numa pergunta de escolha, alternativas iguais à resposta, e
        WRITE: e BOX: na mesma parte.
        """
        _rejects(_parse_listening_multiple_choice, {
            "pergunta sem lacuna": LISTENING_WRITE.replace("a [[2]] of messengers.", "a relay of messengers."),
            "WRITE com outro valor": LISTENING_WRITE.replace("WRITE: yes", "WRITE: no"),
            "ACCEPTED numa pergunta de escolha": LISTENING_WRITE.replace("ACCEPTED: 2=relay system", "ACCEPTED: 1=True"),
            "alternativa igual à resposta": LISTENING_WRITE.replace("ACCEPTED: 2=relay system", "ACCEPTED: 2=Relay"),
            "WRITE e BOX na mesma parte": LISTENING_WRITE.replace("WRITE: yes", "WRITE: yes\nBOX: relay | chain"),
        })


# Escrita guiada com o excerto que a tarefa manda ler (TASK_TEXT:).
WRITING_TASK_TEXT = """TYPE: guided_writing
TOPIC: A letter to the editor
INSTRUCTIONS: Read the task and the extract, then write your letter.

TASK: You have read the following in a national newspaper. Write a letter to the editor.
TASK_TEXT:
Why spend years struggling with irregular verbs?
Online translation tools have made learning foreign languages a waste of time.

As far as I am concerned, the language classroom belongs in a museum.
- whether translation tools can replace knowing a language
WORD_COUNT: 300–350 words
"""


class TaskTextTests:
    """O excerto que a tarefa manda ler, na escrita guiada."""
    def test_le_o_excerto_da_tarefa(self):
        """O excerto sai por parágrafos, os tópicos e o número de palavras ficam à parte."""
        content = _parse_guided_writing(WRITING_TASK_TEXT)
        assert content["task_text"] == [
            "Why spend years struggling with irregular verbs? Online translation tools have made learning foreign languages a waste of time.",
            "As far as I am concerned, the language classroom belongs in a museum.",
        ]
        assert content["notes"] == ["whether translation tools can replace knowing a language"]
        assert content["word_count"] == "300–350 words"

    def test_recusa_desvios(self):
        """
        O leitor recusa excertos vazios, texto na linha do campo, TASK_TEXT: depois dos tópicos, e
        lacunas dentro do excerto.
        """
        _rejects(_parse_guided_writing, {
            "excerto vazio": WRITING_TASK_TEXT.replace(
                "Why spend years struggling with irregular verbs?\nOnline translation tools have made learning foreign languages a waste of time.\n\nAs far as I am concerned, the language classroom belongs in a museum.\n", ""),
            "texto na linha TASK_TEXT": WRITING_TASK_TEXT.replace("TASK_TEXT:\n", "TASK_TEXT: Why\n"),
            "TASK_TEXT depois dos tópicos": WRITING_TASK_TEXT.replace(
                "- whether translation tools can replace knowing a language\n", "").replace(
                "TASK_TEXT:", "- whether translation tools can replace knowing a language\nTASK_TEXT:"),
            "excerto com lacuna": WRITING_TASK_TEXT.replace("irregular verbs?", "irregular [[1]]?"),
        })


class UnderlineMarkupTests:
    """O sublinhado na verificação da formatação."""
    def test_sublinhado_bem_fechado_passa(self):
        """Um sublinhado bem fechado, ao lado de itálico, passa a verificação."""
        check_markup({"text": "A: __I'm afraid__ you've got the *wrong* number."})

    def test_recusa_sublinhado_mal_escrito(self):
        """
        A verificação recusa sublinhados por fechar, vazios, a atravessar uma lacuna ou com itálico
        lá dentro.
        """
        for text in ("__I'm afraid you've got", "____ empty", "__over [[1]] gap__", "__*mixed*__"):
            with pytest.raises(PracticeFileError):
                check_markup({"text": text})
                raise AssertionError(f"não recusou: {text!r}")
