"""
api/services/practice/bank_grading.py

Correcção determinística das respostas a um exercício do banco do Practice
(PracticeExercise), por tipo. Não usa o LLM: cada resposta é comparada com a
chave do ficheiro .txt (management/commands/load_practice_exercises.py).

Regras por tipo:
- gap_multiple_choice, dialogue_multiple_choice, reading_multiple_choice,
  listening_multiple_choice: a letra da opção; numa parte de caixa de um
  listening (perguntas sem opções), a palavra da caixa, e numa parte de
  escrita, o texto escrito (com `accepted`);
- gap_word_box: a palavra da caixa;
- word_order: a frase montada;
- letter_order: as letras pela ordem escolhida, comparadas com as da resposta
  por answer_letters (minúsculas, sem espaços nem pontos: "theus" vale
  "the U.S.");
- sentence_correction: a frase corrigida, igual a `answer` ou a uma de
  `accepted` por normalize_exact_answer (maiúsculas e pontuação contam);
- excerpt_order: a posição do excerto, como texto ("4");
- word_insertion: a frase com a palavra inserida, igual a `answer` ou a uma de
  `accepted`;
- gap_verb_form e gap_verb_box: o texto escrito, igual a `answer` ou a uma de
  `accepted`. Numa lacuna com `hint` (as letras que o livro dá no início da
  palavra, fixas antes da caixa), conta o resto da palavra escrito a seguir a
  essas letras ou a palavra inteira;
- matching: a letra da opção (as opções estão uma vez no topo do conteúdo);
- key_word_transformation, word_formation e gapped_sentences: o texto escrito
  na lacuna, igual a `answer` ou a uma de `accepted`. Numa parte de escrita de
  um listening (perguntas sem opções, como as de caixa), também.

No key_word_transformation, uma resposta fora do intervalo de
palavras do exercício (`content["word_limits"]`, hoje 3 a 8) vale zero, mesmo
que a transformação esteja certa — é a regra do Cambridge, a mesma que o exame
e o Progress Check aplicam (api/core/word_limit.py), e a mesma que o contador
do KeyWordTransformationItems já mostrava ao aluno. O resultado do item traz
`word_limit` com o intervalo, para o ecrã poder dizer porque é que uma resposta
certa não contou.

As respostas escritas comparam-se com normalize_typed_answer (sem espaços a
mais, minúsculas, apóstrofo tipográfico trocado por ').

Correcção em duas fases:
- 1.ª correcção (`reveal=False`): cada pergunta diz se está certa; nas erradas
  vem a pista (CLUE), mas não a resposta certa quando o aluno ainda pode tentar
  outra vez (`retry_allowed`). Uma pergunta de escolha com só 2 opções não tem nova
  tentativa (sobraria uma opção): a resposta certa vem logo.
- Nova tentativa (`reveal=True`): corrige outra vez e mostra tudo.
As definições (glosses), a transcrição, os verbos de cada item de um
gap_verb_box (item_verbs) e os falantes das falas de um excerpt_order
(speakers) só vêm quando nada fica por tentar.

Tipos sem resposta fixa (guided_writing, reading_open_response) e as partes
orais (spoken_roleplay, spoken_long_turn) não são
corrigidos aqui: GRADABLE_TYPES diz quais são.

item_context fica aqui e não no motor das lições porque os dois o usam: o fim
de um step de lição (lesson/script/engine.py) e o fim de um exercício do banco
(practice/area_feedback.py). Vive ao lado de LETTER_TYPES, de que depende.
"""
from __future__ import annotations

import re

from ...core.word_limit import breaks_limits

# Tipos em que a resposta é uma letra.
LETTER_TYPES = {
    "gap_multiple_choice",
    "dialogue_multiple_choice",
    "reading_multiple_choice",
    "listening_multiple_choice",
    "statement_choice",
    "matching",
}
# Tipos em que a resposta é escrita pelo aluno.
TYPED_TYPES = {
    "gap_word_box", "gap_verb_box", "word_order", "letter_order", "word_insertion", "gap_verb_form", "excerpt_order",
    "sentence_correction", "key_word_transformation", "word_formation", "gapped_sentences",
}
# Todos os tipos que o servidor corrige sozinho.
GRADABLE_TYPES = LETTER_TYPES | TYPED_TYPES

# Enunciado de um item cortado antes de ir para o modelo, em caracteres.
MAX_ITEM_STEM_CHARS = 300


def item_context(exercise_type: str, content: dict, question: dict, result: dict) -> dict:
    """
    Um item corrigido como o feedback por padrão o lê: enunciado, resposta
    certa, resposta do aluno e se acertou. O mesmo formato que
    services/exam/exam.py:_build_module_answer_context produz para o exame.

    SECURITY: leva o enunciado e a resposta certa, e por isso só entra em
    prompts — nunca numa resposta HTTP.
    """
    answer = str(question.get("answer", ""))
    options = question.get("options") or (content.get("options") if exercise_type == "matching" else None) or {}
    if exercise_type in LETTER_TYPES and answer in options:
        answer = str(options[answer])
    marker = f"[[{question.get('number')}]]"
    stem = question.get("stem")
    if not stem:
        # Tipos com o texto à parte (gap_verb_form, …): a linha que tem a lacuna.
        stem = next((line.get("text") for line in content.get("lines") or []
                     if isinstance(line, dict) and marker in str(line.get("text", ""))), None)
    stem = " ".join(str(stem or "").split())[:MAX_ITEM_STEM_CHARS]
    return {
        "exercise_type": exercise_type,
        "stem": stem,
        "correct_answer": answer,
        "user_answer": str(result.get("given", "")),
        "is_correct": bool(result.get("correct")),
        "passage": "",
    }


def normalize_typed_answer(answer: str) -> str:
    """
    Forma de comparação de uma resposta escrita: sem espaços à volta nem
    repetidos, em minúsculas e com o apóstrofo tipográfico (’) trocado por '.
    """
    return " ".join(answer.replace("\u2019", "'").split()).lower()


def normalize_exact_answer(answer: str) -> str:
    """
    Forma de comparação de uma frase corrigida (sentence_correction): sem
    espaços à volta nem repetidos e com o apóstrofo tipográfico (’) trocado por
    ', mas com as maiúsculas e a pontuação como estão, porque são o que o
    exercício avalia.
    """
    return " ".join(answer.replace("\u2019", "'").split())


# Contracções irregulares, que não se desfazem pela regra geral do "n't".
_SPOKEN_IRREGULAR = {"can't": "cannot", "won't": "will not", "shan't": "shall not"}

# Pronomes e interrogativos cujo "'s" é o verbo "is" ("he's late", "when's the
# class"); nos nomes é posse ("Maria's book") e fica como está.
_IS_AFTER = "he|she|it|that|there|what|who|where|when|here"


def normalize_loose_answer(answer: str) -> str:
    """
    Forma de comparação solta, para procurar uma expressão no que o aluno
    disse: sem pontuação e com as contracções desfeitas ("I'm fine, thanks." e
    "I am fine thanks" ficam iguais).

    Serve o resumo da parte oral, onde a transcrição do Whisper não traz a
    pontuação do livro e o aluno diz a forma longa: expressões ditas estavam a
    contar como não ditas.
    """
    base = normalize_typed_answer(answer)
    base = re.sub(r"[^\w\s']", " ", base)
    for short, long in _SPOKEN_IRREGULAR.items():
        base = re.sub(rf"\b{re.escape(short)}\b", long, base)
    base = re.sub(r"\b(\w+)n't\b", r"\1 not", base)
    base = re.sub(r"\bi'm\b", "i am", base)
    base = re.sub(r"\b(\w+)'re\b", r"\1 are", base)
    base = re.sub(r"\b(\w+)'ve\b", r"\1 have", base)
    base = re.sub(r"\b(\w+)'ll\b", r"\1 will", base)
    # O "'d" das expressões-alvo do livro ("I'd like to"), que o aluno diz quase
    # sempre pela forma longa. Desfaz-se para "would" e não para "had" porque é
    # isso que as expressões do banco usam; a expansão vale para os dois lados
    # da comparação, por isso a forma contraída continua a casar consigo.
    base = re.sub(r"\b(\w+)'d\b", r"\1 would", base)
    base = re.sub(rf"\b({_IS_AFTER})'s\b", r"\1 is", base)
    return " ".join(base.split())


def answer_letters(answer: str) -> str:
    """
    Letras de uma resposta de letter_order, pela ordem, em minúsculas e sem
    espaços, pontos nem outros sinais ("the U.S." → "theus"). É a forma que a
    correcção compara e a que as letras de cada item têm de formar
    (load_practice_exercises).
    """
    return "".join(character for character in answer.lower() if character.isalpha())


def _accepted_forms(question: dict) -> set[str]:
    """
    Respostas aceites de uma pergunta, já normalizadas: a chave e as
    alternativas de "accepted". Formas vazias são descartadas.
    """
    forms = [question.get("answer") or ""] + list(question.get("accepted") or [])
    return {normalize_typed_answer(form) for form in forms if form}


def _is_box_question(exercise_type: str, question: dict) -> bool:
    """Pergunta de uma parte de caixa de um listening: sem opções, a resposta é uma palavra."""
    return exercise_type == "listening_multiple_choice" and not question.get("options")


def _can_retry(exercise_type: str, question: dict) -> bool:
    """Uma pergunta errada pode ser tentada outra vez? Não nas de escolha com 2 opções."""
    if exercise_type in LETTER_TYPES and not _is_box_question(exercise_type, question):
        return len(question.get("options") or {}) >= 3
    return True


# Forma curta ↔ forma longa. Um exercício pode pedir a forma curta ("isn't"),
# mas a longa ("is not") está correcta em inglês e não pode contar como erro: é
# aceite com uma nota que lembra a forma curta.
_SHORT_TO_LONG = {
    "isn't": "is not", "aren't": "are not", "wasn't": "was not", "weren't": "were not",
    "don't": "do not", "doesn't": "does not", "didn't": "did not",
    "can't": "cannot", "won't": "will not", "wouldn't": "would not",
    "shouldn't": "should not", "couldn't": "could not", "mustn't": "must not",
    "haven't": "have not", "hasn't": "has not", "hadn't": "had not",
    "i'm": "i am", "you're": "you are", "he's": "he is", "she's": "she is",
    "it's": "it is", "we're": "we are", "they're": "they are",
    "'m": "am", "'re": "are", "'s": "is", "n't": "not",
}

# O mesmo mapa ao contrário: da forma longa para a contraída.
_LONG_TO_SHORT = {long: short for short, long in _SHORT_TO_LONG.items()}
# "cannot" escreve-se também "can not".
_EXTRA_LONG = {"can not": "can't"}


def equivalent_answer_forms(normalized: str) -> set[str]:
    """
    A resposta escrita e as suas equivalentes em forma curta ou longa, tudo já
    normalizado ("is not" → {"is not", "isn't"}).
    """
    forms = {normalized}
    for table in (_SHORT_TO_LONG, _LONG_TO_SHORT, _EXTRA_LONG):
        for source, target in table.items():
            if source == normalized:
                forms.add(target)
            elif f" {source} " in f" {normalized} ":
                forms.add(f" {normalized} ".replace(f" {source} ", f" {target} ").strip())
    return forms


def _typed_is_correct(question: dict, given: str) -> tuple[bool, bool]:
    """
    Resposta escrita certa? Com `hint`, conta também o que o aluno escreveu a
    seguir às letras fixas ("edication" depois de "d").

    Returns:
        (certa, pela forma longa) — o segundo é True quando só bateu certo
        por equivalência de forma curta/longa, para o aluno ver a nota.
    """
    normalized = normalize_typed_answer(given)
    if not normalized:
        return False, False
    forms = _accepted_forms(question)
    if normalized in forms:
        return True, False
    hint = question.get("hint")
    if hint and normalize_typed_answer(hint + given) in forms:
        return True, False
    if equivalent_answer_forms(normalized) & forms:
        return True, True
    return False, False


def grade_exercise(exercise_type: str, content: dict, answers: dict[str, str], *, reveal: bool = True) -> dict:
    """
    Corrige as respostas de um exercício.

    Args:
        exercise_type: PracticeExercise.exercise_type (tem de estar em GRADABLE_TYPES).
        content:       PracticeExercise.content completo (com as respostas).
        answers:       resposta do aluno por número de pergunta, como texto
                       ({"1": "B", "2": "'s buying"}). Uma pergunta sem resposta
                       conta como errada.
        reveal:        False na 1.ª correcção (esconde a resposta certa das
                       perguntas que ainda podem ser tentadas), True na nova
                       tentativa.

    Returns:
        {"results": [{"number", "correct", "given", "retry_allowed",
                      "correct_answer" | None, "clue", "word_limit"}],
         "correct_count", "total", "all_correct", "final", "glosses", "transcript",
         "item_verbs", "speakers"}

        `final` é True quando nada fica por tentar; só então vêm `glosses`,
        `transcript`, `item_verbs` e `speakers` (os que o conteúdo tem).

    Raises:
        ValueError: tipo sem correcção automática.
    """
    if exercise_type not in GRADABLE_TYPES:
        raise ValueError(f"exercise type without automatic grading: {exercise_type}")

    results = []
    limits = content.get("word_limits")
    for question in content.get("questions") or []:
        number = question["number"]
        given = str(answers.get(str(number), "") or "")
        other_form = False
        if exercise_type == "matching":
            question = {**question, "options": content.get("options") or {}}
        if exercise_type in LETTER_TYPES and not _is_box_question(exercise_type, question):
            given = given.strip().upper()
            correct = given == question["answer"]
        elif exercise_type == "sentence_correction":
            written = normalize_exact_answer(given)
            forms = [question.get("answer") or ""] + list(question.get("accepted") or [])
            correct = bool(written) and written in {normalize_exact_answer(form) for form in forms if form}
        elif exercise_type == "letter_order":
            letters = answer_letters(given)
            correct = bool(letters) and letters == answer_letters(question["answer"])
        else:
            correct, other_form = _typed_is_correct(question, given)
        # A transformação pode estar certa e a resposta continuar a valer zero
        # por estourar o limite de palavras do enunciado (regra do Cambridge).
        outside_limit = False
        if exercise_type == "key_word_transformation" and correct and breaks_limits(limits, given):
            correct, other_form, outside_limit = False, False, True
        retry_allowed = not reveal and not correct and _can_retry(exercise_type, question)
        results.append({
            "number": number,
            "correct": correct,
            "given": given,
            "retry_allowed": retry_allowed,
            "correct_answer": None if retry_allowed else question["answer"],
            "clue": question.get("clue"),
            # Certa pela forma longa onde o exercício pede a curta ("is not"
            # por "isn't"): conta como certa, com uma nota.
            "other_form": other_form,
            # Transformação certa mas fora do limite de palavras: o intervalo,
            # para o ecrã explicar o zero.
            "word_limit": list(limits) if outside_limit and limits else None,
        })

    correct_count = sum(1 for result in results if result["correct"])
    final = not any(result["retry_allowed"] for result in results)
    return {
        "results": results,
        "correct_count": correct_count,
        "total": len(results),
        "all_correct": bool(results) and correct_count == len(results),
        "final": final,
        "glosses": content.get("glosses") if final else None,
        "transcript": content.get("transcript") if final else None,
        "item_verbs": content.get("item_verbs") if final else None,
        "speakers": content.get("speakers") if final else None,
    }
