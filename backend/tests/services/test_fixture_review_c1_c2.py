"""
tests/services/test_fixture_review_c1_c2.py

Vistoria de conteúdo do C1 e do C2. Lê o Practice com o leitor do banco, e o
Progress Check e o exame com os parsers dos respectivos loaders, sem base de
dados.

As regras verificadas:
- uma pista não cita a opção certa;
- uma instrução de associação anuncia quantas opções sobram;
- uma resposta da chave cabe no limite de palavras do enunciado, e cada parte de
  uma resposta em duas metades tem pelo menos uma parceira que cabe;
- uma forma longa na chave vem acompanhada da sua contracção;
- a pista de letras tem um traço por cada letra em falta;
- nada fora do item entrega a resposta: nem o enunciado, nem a pista de outro
  item, nem a frase de outro item;
- o modelo da parte falada mostra todas as expressões-alvo;
- o limite de palavras do Cambridge na correcção (core/word_limit.py).
"""
import re
from pathlib import Path

from api.core.word_limit import answer_word_count, breaks_word_limit
from api.management.commands import load_exam_exercises as LE
from api.management.commands import load_progress_check_exercises as LP
from api.management.commands.load_practice_exercises import PARSERS, read_exercise_file

# As raízes das fixtures percorridas por este ficheiro.
FIXTURES = Path(__file__).resolve().parents[2] / "api" / "fixtures" / "dashboard"
PRACTICE = FIXTURES / "practice"
PC = FIXTURES / "roadmap" / "progress_check"
EXAM = FIXTURES / "roadmap" / "level_exam"
# As duas edições do curso e os níveis desta vistoria.
VARIANTS = ("uk", "us")
LEVELS = ("C1", "C2")

# Os números escritos por extenso que um enunciado usa para dizer quantas
# opções sobram ("three letters are not needed").
NUMBER_WORD = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6}


def _norm(text) -> str:
    """
    O texto em minúsculas, sem formatação e com um só espaço entre palavras, para comparar textos vindos de sítios diferentes.
    """
    return " ".join(re.sub(r"[*_`]", "", str(text or "")).lower().split())


def _practice_exercises():
    """(caminho, tipo, conteúdo) de cada exercício do Practice do C1 e do C2."""
    for path in sorted(PRACTICE.rglob("*.txt")):
        parts = path.relative_to(PRACTICE).parts
        if len(parts) > 1 and parts[1] in LEVELS:
            exercise_type, content = read_exercise_file(path, set(PARSERS))
            yield path, exercise_type, content


def _items(content: dict) -> list[dict]:
    """Os itens de um conteúdo, venham eles em "questions", "items", "gaps" ou "sentences"."""
    out = []
    for key in ("questions", "items", "gaps", "sentences"):
        value = content.get(key)
        if isinstance(value, list):
            out += [item for item in value if isinstance(item, dict)]
    return out


class _Silent:
    """Os parsers dos loaders escrevem avisos em stdout/stderr; num teste não."""
    def write(self, *args, **kwargs):
        """Descarta o que o parser escrever."""
        pass


class _PlainStyle:
    """Substituto do estilo do comando: devolve o texto sem cor nem marcação."""
    def __getattr__(self, name):
        """Qualquer estilo pedido devolve uma função que deixa o texto como está."""
        return lambda text: text


def _command(mod):
    """
    Um comando do loader com a saída silenciada, para os parsers correrem fora da linha de comandos.
    """
    command = mod.Command()
    command.stdout = command.stderr = _Silent()
    command.style = _PlainStyle()
    return command


def _pcexam(exercise_type, levels=LEVELS):
    """(onde, enunciado, perguntas) de cada exercício desse tipo no PC e no exame."""
    for level in levels:
        for variant in VARIANTS:
            pc_dir = PC / level / variant / "unit_1" / "reading_use_of_english"
            exam_dir = EXAM / level / variant / "reading_use_of_english"
            for kind, module_dir in (("PC", pc_dir), ("EXAME", exam_dir)):
                if not module_dir.is_dir():
                    continue
                for ex_dir in sorted(p for p in module_dir.iterdir() if p.is_dir()):
                    part = int(ex_dir.name.split("_")[1])
                    module = "reading_use_of_english"
                    mod = LP if kind == "PC" else LE
                    if mod._exercise_type_for(module, part, level) != exercise_type:
                        continue
                    for path in sorted(ex_dir.rglob("*.txt")):
                        number = int(re.search(r"(\d+)", path.stem).group(1))
                        raw = path.read_text(encoding="utf-8")
                        command = _command(mod)
                        if kind == "PC":
                            ctx = LP.OptionContext(level=level, variant=variant, unit_dir="unit_1",
                                                   module=module, part=part, number=number)
                            content = LP.PARSERS[exercise_type](command, raw, ctx)
                            instructions = content.get("instructions") or raw.splitlines()[0]
                        else:
                            ctx = LE.OptionContext(level=level, variant=variant, module=module,
                                                   part=part, number=number, media_base="")
                            content, instructions = LE.PARSERS[exercise_type](command, raw, ctx)
                            instructions = instructions or content.get("instructions") or raw.splitlines()[0]
                        where = f"{kind} {level} {variant} {ex_dir.name}/{path.stem}"
                        yield where, instructions, content.get("questions") or []


class CluesDoNotGiveTheOptionAwayTests:
    """As pistas não entregam a opção certa."""
    def test_no_clue_quotes_three_words_of_its_own_option(self):
        """
        Nenhuma pista contém três palavras seguidas do texto da sua opção certa:
        bastariam para casar a opção sem perceber o texto. As palavras que já
        estão no enunciado do item não contam.
        """
        seen = 0
        for path, _type, content in _practice_exercises():
            for item in _items(content):
                # Num exercício de associação as opções estão no topo do
                # ficheiro; numa escolha múltipla cada item tem as suas.
                options = item.get("options") or content.get("options")
                clue, answer = item.get("clue"), item.get("answer")
                if not isinstance(options, dict) or not clue or answer not in options:
                    continue
                seen += 1
                words = _norm(options[answer]).split()
                stem = _norm(item.get("stem") or item.get("sentence") or "")
                for i in range(len(words) - 2):
                    fragment = " ".join(words[i:i + 3])
                    if fragment in stem:
                        continue
                    assert fragment not in _norm(clue), (path, item.get("number"), fragment)
        assert seen >= 20

    def test_c1_reading_headings_still_point_at_the_paragraph(self):
        # A pista tem de continuar a apontar para o parágrafo: não basta
        # esvaziá-la para cumprir o teste anterior.
        """
        As duas pistas do exercício de títulos do Reading do C1 têm pelo menos doze palavras: continuam a
        apontar para o parágrafo.
        """
        for variant in VARIANTS:
            _type, content = read_exercise_file(
                PRACTICE / "my_reading" / "C1" / variant / "unit_1" / "reading_01.txt", set(PARSERS))
            for number in (2, 3):
                item = next(q for q in content["questions"] if q.get("number") == number)
                assert len(_norm(item["clue"]).split()) >= 12


class MatchingInstructionsTellTheTruthTests:
    """Os enunciados de associação dizem a verdade sobre as opções."""
    def test_a_matching_announces_the_letters_it_does_not_need(self):
        """
        Quando um exercício de associação tem mais opções do que respostas, o
        enunciado diz quantas sobram. Sem isso, o aluno lê "usa cada letra uma
        vez" e toma as que restam por erro seu.
        """
        pattern = re.compile(r"(\w+)\s+(?:letters?|words?|phrases?|nouns?|adjectives?|expressions?|ones?)"
                             r"\s+(?:are|is)\s+not\s+needed", re.I)
        checked = 0
        for path, exercise_type, content in _practice_exercises():
            options = content.get("options")
            if exercise_type != "matching" or not isinstance(options, dict):
                continue
            used = {item.get("answer") for item in _items(content)}
            example = content.get("example")
            if isinstance(example, dict) and example.get("answer"):
                used.add(example["answer"])
            spare = len(set(options) - {u for u in used if u})
            match = pattern.search(content.get("instructions") or "")
            announced = NUMBER_WORD.get(match.group(1).lower()) if match else 0
            checked += 1
            assert announced == spare, (path, f"anunciadas {announced}, sobram {spare}")
        assert checked >= 4


class AnnouncedWordLimitTests:
    """O limite de palavras anunciado pelo enunciado e o que o corrector aceita."""
    def test_an_indivisible_answer_fits_the_announced_limit(self):
        """
        Toda a resposta aceite numa key word transformation cabe no intervalo de
        palavras que o próprio enunciado anuncia.
        """
        checked = 0
        for where, instructions, questions in _pcexam("key_word_transformation"):
            for question in questions:
                for form in question.get("accepted") or []:
                    checked += 1
                    assert not breaks_word_limit(instructions, form), (
                        where, question.get("number"), form, answer_word_count(form))
        assert checked >= 20

    def test_every_part_can_be_used_inside_the_limit(self):
        """
        Numa resposta em duas metades, o aluno escolhe uma de cada lista. Uma
        parte que estoure o limite com **todas** as parceiras nunca pode ser
        resposta certa, e por isso não fica na chave. Combinações longas que
        ainda tenham uma alternativa curta ficam: quem as recusa é o corrector.
        """
        checked = 0
        for where, instructions, questions in _pcexam("key_word_transformation"):
            for question in questions:
                part1 = question.get("part_1_accepted") or []
                part2 = question.get("part_2_accepted") or []
                if not part1 or not part2:
                    continue
                for first in part1:
                    assert any(not breaks_word_limit(instructions, f"{first} {second}") for second in part2), (
                        where, question.get("number"), first)
                for second in part2:
                    assert any(not breaks_word_limit(instructions, f"{first} {second}") for first in part1), (
                        where, question.get("number"), second)
                    checked += 1
        assert checked >= 20

    def test_the_grader_refuses_an_answer_longer_than_the_rubric(self):
        """
        O corrector recusa uma resposta que ultrapasse o limite do enunciado, e
        aceita as combinações que cabem nele.
        """
        instructions = ("For questions **1-7**, complete the second sentence so that it has a similar "
                        "meaning to the first sentence, using the word given. **Do not change the word "
                        "given. You must use between three and eight words, including the word given.**")
        assert breaks_word_limit(instructions, "was left with no choice other than to accept")
        for answer in ("had no choice but to accept",
                       "had no choice other than to accept",
                       "was left with no choice but to accept"):
            assert not breaks_word_limit(instructions, answer)

    def test_a_contraction_counts_as_two_words(self):
        # Como no Cambridge, uma contracção vale duas palavras ("I'd" é I +
        # would). O apóstrofo de posse continua a valer uma.
        """
        Uma contracção conta duas palavras e o apóstrofo de posse conta uma, como no Cambridge.
        """
        assert answer_word_count("nothing I'd like more than to visit") == 8
        assert answer_word_count("for Stevie's prompt action in putting") == 6
        assert answer_word_count("I still can't") == 4

    def test_the_typographic_apostrophe_counts_the_same_as_the_straight_one(self):
        # O apóstrofo tipográfico é o que um telemóvel e o Word escrevem. O
        # contador do servidor e o do ecrã (countExamWords,
        # lib/practiceBank.ts) têm de o tratar como o apóstrofo recto, senão a
        # nota e o número mostrado ao aluno divergem.
        """
        O apóstrofo tipográfico conta como o recto, na contracção, na posse e na verificação do intervalo do
        enunciado.
        """
        for straight, curly in (("I'd go", "I\u2019d go"),
                                ("I don't think so", "I don\u2019t think so"),
                                ("she hasn't arrived", "she hasn\u2019t arrived"),
                                ("we'll see", "we\u2019ll see"),
                                ("you've won", "you\u2019ve won")):
            assert answer_word_count(curly) == answer_word_count(straight), curly
        # O genitivo continua a valer uma nas duas formas.
        assert answer_word_count("it\u2019s mine") == answer_word_count("it's mine") == 2
        # E o intervalo do enunciado passa a ver as duas do mesmo modo.
        instructions = "You must use between **three** and **eight** words, including the word given."
        assert not breaks_word_limit(instructions, "I\u2019d go there")


class ContractedFormsAreAcceptedTests:
    """As formas contraídas aceites pela chave."""
    PAIRS = (("it is", "it's"), ("i am", "i'm"), ("do not", "don't"), ("does not", "doesn't"),
             ("is not", "isn't"), ("are not", "aren't"), ("has not", "hasn't"), ("have not", "haven't"),
             ("will not", "won't"), ("cannot", "can't"))

    def test_a_long_form_in_the_key_comes_with_its_contraction(self):
        """
        Sempre que a chave aceita uma forma longa, aceita também a contracção
        correspondente, que é a forma mais natural de a escrever.
        """
        checked = 0
        for where, _instructions, questions in _pcexam("key_word_transformation"):
            for question in questions:
                for key in ("accepted", "part_1_accepted", "part_2_accepted"):
                    forms = {_norm(f) for f in (question.get(key) or [])}
                    for form in sorted(forms):
                        for long, short in self.PAIRS:
                            if not re.search(rf"(?<![a-z']){re.escape(long)}(?![a-z])", form):
                                continue
                            other = re.sub(rf"(?<![a-z']){re.escape(long)}(?![a-z])", short, form)
                            checked += 1
                            assert other in forms, (where, question.get("number"), form, other)
        assert checked >= 2


# Os seis níveis, para as verificações que valem em todo o currículo.
ALL_LEVELS = ("A1", "A2", "B1", "B2", "C1", "C2")
# A pista de letras de um item: a primeira letra, se a houver, seguida dos
# traços das letras em falta ("s_ _ _ _").
HINT_RUN = re.compile(r"([A-Za-z]?(?:\s?_)+)")


class LetterHintsMatchTheAnswerTests:
    """As pistas de letras têm o tamanho da resposta."""
    def test_one_dash_for_each_missing_letter(self):
        """
        A pista de letras tem exactamente um traço por cada letra da resposta: o
        aluno conta-os para saber o tamanho da palavra.

        Respostas de duas palavras ficam de fora, porque a pista delas vem
        partida em dois grupos.
        """
        checked = 0
        for where, _instructions, questions in _pcexam("letter_completion", ALL_LEVELS):
            for question in questions:
                stem, answer = str(question.get("stem") or ""), str(question.get("answer") or "").strip()
                if not answer or " " in answer or "_" not in stem:
                    continue
                match = HINT_RUN.search(stem)
                if not match:
                    continue
                run = match.group(1).replace(" ", "")
                checked += 1
                assert len(run) == len(answer), (where, question.get("number"), run, answer)
        assert checked >= 100


class NothingOutsideTheItemGivesItAwayTests:
    """Nada fora do item entrega a resposta dele."""
    def test_the_instructions_do_not_contain_an_answer(self):
        """O enunciado de um exercício não contém a resposta de nenhum dos seus itens."""
        for path, _type, content in _practice_exercises():
            instructions = _norm(content.get("instructions"))
            for item in _items(content):
                answer = _norm(item.get("answer"))
                if len(answer) < 5 or re.fullmatch(r"[a-z]", answer):
                    continue
                assert answer not in instructions, (path, item.get("number"), answer)

    def test_a_clue_does_not_hold_another_items_answer(self):
        """
        A pista de um item não contém a resposta de outro item do mesmo
        exercício.

        Ficam de fora a palavra que já aparece no enunciado de outro item e a
        que dá nome ao exercício: essas o aluno vê de qualquer maneira.
        """
        for path, _type, content in _practice_exercises():
            items = _items(content)
            topic = _norm(content.get("topic"))
            stems = " | ".join(_norm(q.get("stem") or q.get("sentence") or "") for q in items)
            answers = {q.get("number"): _norm(q.get("answer")) for q in items}
            for item in items:
                clue = _norm(item.get("clue"))
                if not clue:
                    continue
                for number, answer in answers.items():
                    if number == item.get("number") or len(answer) < 6:
                        continue
                    if answer in stems or answer in topic:
                        continue
                    assert not re.search(rf"(?<![a-z]){re.escape(answer)}(?![a-z])", clue), (
                        path, item.get("number"), answer, number)

    def test_the_spoken_model_shows_every_target(self):
        """O modelo de uma parte falada mostra o aluno a dizer cada uma das expressões-alvo."""
        checked = 0
        for path, exercise_type, content in _practice_exercises():
            if exercise_type != "spoken_roleplay":
                continue
            lines = content.get("model") or []
            model = _norm(" ".join(
                line.get("text", "") if isinstance(line, dict) else str(line) for line in lines
            )) or _norm(content.get("model"))
            for target in content.get("targets") or []:
                checked += 1
                assert _norm(target) in model, (path, target)
        assert checked >= 8


# Palavras demasiado comuns para provarem que uma frase entrega a resposta de
# outro item: aparecem em qualquer frase.
STOP_WORDS = {"a", "an", "the", "to", "of", "in", "on", "at", "for", "and", "or", "do",
              "does", "did", "you", "i", "he", "she", "it", "we", "they", "is", "are",
              "was", "were", "be", "been", "have", "has", "had", "that", "this", "not"}


def _pcexam_items(levels=ALL_LEVELS):
    """(tipo, nível, onde, itens) de cada exercício do PC e do exame."""
    for level in levels:
        for variant in VARIANTS:
            for kind, mod, root in (("PC", LP, PC / level / variant / "unit_1"),
                                    ("EXAME", LE, EXAM / level / variant)):
                if not root.is_dir():
                    continue
                command = _command(mod)
                for module_dir in sorted(p for p in root.iterdir() if p.is_dir()):
                    for ex_dir in sorted(p for p in module_dir.iterdir()
                                         if p.is_dir() and p.name.startswith("exercise_")):
                        part = int(ex_dir.name.split("_")[1])
                        exercise_type = mod._exercise_type_for(module_dir.name, part, level)
                        if not exercise_type:
                            continue
                        for path in sorted(ex_dir.rglob("*.txt")):
                            found = re.search(r"(\d+)", path.stem)
                            number = int(found.group(1)) if found else 1
                            raw = path.read_text(encoding="utf-8")
                            if kind == "PC":
                                ctx = LP.OptionContext(level=level, variant=variant, unit_dir="unit_1",
                                                       module=module_dir.name, part=part, number=number)
                                content = LP.PARSERS[exercise_type](command, raw, ctx)
                            else:
                                ctx = LE.OptionContext(level=level, variant=variant, module=module_dir.name,
                                                       part=part, number=number, media_base="")
                                content, _instructions = LE.PARSERS[exercise_type](command, raw, ctx)
                            items = []
                            for key in ("questions", "items", "gaps", "sentences", "part_b_questions"):
                                value = content.get(key)
                                if isinstance(value, list):
                                    items += [q for q in value if isinstance(q, dict)]
                            yield kind, level, f"{kind} {level} {variant} {module_dir.name}/{ex_dir.name}/{path.stem}", items


class OneItemDoesNotAnswerAnotherTests:
    """Um item não responde a outro."""
    def test_a_sentence_does_not_print_another_items_answer(self):
        """
        A frase de um item não imprime a resposta de outro item do mesmo
        exercício, o que acontece quando dois itens são a mesma frase com
        lacunas diferentes.

        Palavras vazias não contam: aparecem em qualquer frase.
        """
        checked = 0
        for _kind, _level, where, items in _pcexam_items():
            keys = {}
            for item in items:
                forms = [item.get("answer")] + list(item.get("accepted") or [])
                keys[item.get("number")] = [_norm(f) for f in forms if isinstance(f, str) and f]
            for item in items:
                stem = _norm(item.get("stem") or item.get("sentence") or "")
                if not stem:
                    continue
                checked += 1
                for other, forms in keys.items():
                    if other == item.get("number"):
                        continue
                    for form in forms:
                        if len(form) < 6 or all(w in STOP_WORDS for w in form.split()):
                            continue
                        assert not re.search(rf"(?<![a-z]){re.escape(form)}(?![a-z])", stem), (
                            where, item.get("number"), form, other)
        assert checked >= 200


class PrepositionKeysAreTheRightOnesTests:
    """As chaves de preposição são as únicas formas certas."""
    def test_the_premises_item_takes_only_one_preposition(self):
        """
        O item das preposições do exercício 4 do Progress Check do C2 está
        escrito numa frase onde só uma preposição serve, e os cinco itens do
        exercício pedem cinco preposições diferentes.

        A frase tem de ser *"not allowed [[5]] any area of the premises"*: numa
        frase que acabe em *"the premises"*, a locução fixa é *on the premises*
        e a chave *in* dava o ponto por errado a quem escrevesse a forma certa.
        """
        for variant in VARIANTS:
            path = (PC / "C2" / variant / "unit_1" / "reading_use_of_english"
                    / "exercise_4" / "option_1" / "option_1.txt")
            raw = path.read_text(encoding="utf-8")
            assert "not allowed [[5]] any area of the premises" in raw, path
            assert "not allowed [[5]] the premises." not in raw, path
            answers = [pair.split("=", 1)[1].strip()
                       for pair in raw.split("ANSWERS:")[1].strip().split("|")]
            assert len(set(answers)) == len(answers), (path, answers)
