"""
tests/services/test_fixture_review_a1_b2_content.py

Vistoria de conteúdo das lições e do Practice do A1 ao B2: enunciados que dizem
a verdade, pistas que pertencem à sua lacuna, respostas certas aceites pelo
corrector, e nada à volta do item que entregue a resposta.

Lê os ficheiros com o leitor do banco e, onde a prova é a correcção, passa as
respostas pelo corrector real (`grade_exercise`), sem base de dados.
"""
import json
import re
from collections import Counter
from pathlib import Path

from api.management.commands.load_practice_exercises import PARSERS, read_exercise_file
from api.services.practice.bank_grading import grade_exercise

# As raízes das fixtures lidas: as lições e o Practice.
FIXTURES = Path(__file__).resolve().parents[2] / "api" / "fixtures" / "dashboard"
LESSON = FIXTURES / "roadmap" / "lesson"
PRACTICE = FIXTURES / "practice"

# As duas edições do conteúdo e os níveis que esta vistoria cobre.
VARIANTS = ("uk", "us")
LEVELS = ("A1", "A2", "B1", "B2")
# Os seis níveis do curso, para as regras que não dependem do conteúdo de um
# nível. O C1 e o C2 têm o seu próprio ficheiro de vistoria
# (test_fixture_review_c1_c2.py), que lê o Practice, o Progress Check e o exame
# e não as lições — por isso uma regra que valha nas lições dos seis níveis
# tem de ser escrita aqui, com esta lista e não com a LEVELS.
ALL_LEVELS = ("A1", "A2", "B1", "B2", "C1", "C2")
# As regras dos momentos abertos (OpenMomentsAndCluesTests) valem em todos os
# níveis: as fixtures do C1 e do C2 têm os mesmos campos e os mesmos botões.
OPEN_LEVELS = ALL_LEVELS


def _exercise(rel: str):
    """O par (tipo, conteúdo) de um exercício de lição, lido pelo parser do loader."""
    return read_exercise_file(LESSON / rel, set(PARSERS))


def _norm(text: str) -> str:
    """
    O texto em minúsculas, sem asteriscos, underscores nem crases, com os espaços reduzidos a um.
    """
    return " ".join(re.sub(r"[*_`]", "", text or "").lower().split())


def _letters(content: dict) -> str:
    """A chave do exercício: as letras das respostas, pela ordem das perguntas."""
    return "".join(q["answer"] for q in content["questions"] if re.fullmatch(r"[A-H]", q.get("answer") or ""))


def _lesson_exercises(levels=LEVELS):
    """
    Os pares (caminho, (tipo, conteúdo)) dos exercícios das lições dos níveis dados.
    """
    for path in sorted(LESSON.rglob("*.txt")):
        level = path.relative_to(LESSON).parts[0]
        if level in levels:
            yield path, read_exercise_file(path, set(PARSERS))


def _practice_exercises():
    """Os pares (caminho, (tipo, conteúdo)) de todos os exercícios do Practice."""
    for path in sorted(PRACTICE.rglob("*.txt")):
        yield path, read_exercise_file(path, set(PARSERS))


def _answer_positions(content: dict) -> list[int] | None:
    """
    A posição, na lista que o aluno vê, da resposta de cada pergunta.

    A lista é a caixa de palavras (`box`) ou as opções por letra (`options`),
    que são as duas formas de um exercício mostrar as mesmas escolhas a todos
    os itens. None nos tipos que não têm nenhuma das duas, e nos que têm uma
    resposta fora dela.
    """
    if content.get("options"):
        order = {key: index for index, key in enumerate(content["options"])}
    elif content.get("box"):
        order = {word: index for index, word in enumerate(content["box"])}
    else:
        return None
    positions = [order.get(q.get("answer")) for q in content.get("questions") or []]
    return None if any(position is None for position in positions) else positions


class InstructionsTellTheTruthTests:
    """Enunciados que dizem a verdade sobre a caixa de palavras."""
    def test_a_box_only_promises_spare_words_when_it_has_them(self):
        # Um enunciado que promete palavras a mais tem de ter exactamente esse número delas.
        """
        Um enunciado que promete palavras a mais tem exactamente esse número de palavras por usar.
        """
        pattern = re.compile(r"(\w+)\s+\w+\s+(?:are|is)\s+not\s+needed", re.I)
        words = {"one": 1, "two": 2, "three": 3}
        seen = 0
        for path, (exercise_type, content) in _lesson_exercises():
            if not isinstance(content.get("box"), list):
                continue
            match = pattern.search(content["instructions"])
            used = {_norm(q.get("answer") or q.get("box_verb") or "") for q in
                    (content.get("questions") or content.get("items") or [])}
            spare = [w for w in content["box"] if _norm(w) not in used]
            if match:
                seen += 1
                assert words[match.group(1).lower()] == len(spare), (path, spare)
        assert seen >= 6  # definitions, notes e linking do B2, nas duas edições

    def test_b1_meanings_box_is_all_used_and_says_so(self):
        """
        A caixa do `meanings` do B1 tem oito palavras para oito perguntas e não promete sobras.
        """
        for variant in VARIANTS:
            _, content = _exercise(f"B1/{variant}/unit_1/vocabulary/meanings.txt")
            assert "not needed" not in content["instructions"]
            assert len(content["box"]) == len(content["questions"]) == 8


class CluesBelongToTheirGapTests:
    """Pistas que explicam a sua própria lacuna e não a anterior."""
    def test_b1_conversation_clues_are_not_shifted(self):
        """Cada pista do `conversation` do B1 fala do verbo da sua lacuna e não do da anterior."""
        for variant in VARIANTS:
            _, content = _exercise(f"B1/{variant}/unit_1/grammar_in_context/conversation.txt")
            clues = {q["number"]: _norm(q["clue"]) for q in content["questions"]}
            verbs = {q["number"]: q["verb"] for q in content["questions"]}
            assert verbs[3] == "always, meet" and "always" in clues[3] and "wait" not in clues[3]
            assert verbs[4] == "not want" and "want" in clues[4] and "always" not in clues[4]
            assert verbs[5] == "work" and "paolo" in clues[5] and "want" not in clues[5]
            assert verbs[6] == "he, like" and "like" in clues[6] and "works" not in clues[6]

    def test_no_gap_verb_form_has_its_clues_one_item_behind(self):
        # Uma pista que fala do item anterior em vez do seu aparece como muitos cruzamentos
        # com o item de trás e poucos com o próprio.
        """
        Em nenhum exercício de forma verbal as pistas cruzam mais com o item anterior do que com o
        seu.
        """
        stop = set("the a an of to in on at is are was were be it this that and or so for with you your i my "
                   "he she they we not no do does did use present simple continuous form verb because".split())
        for path, (exercise_type, content) in _lesson_exercises():
            questions = content.get("questions") or []
            if exercise_type != "gap_verb_form" or len(questions) < 3:
                continue
            signal = [set(re.findall(r"[a-z']+", _norm(f"{q.get('verb', '')} {q.get('answer', '')}"))) - stop
                      for q in questions]
            clues = [set(re.findall(r"[a-z']+", _norm(q.get("clue") or ""))) - stop for q in questions]
            own = sum(1 for c, s in zip(clues, signal) if c & s)
            behind = sum(1 for i, c in enumerate(clues) if i > 0 and c & signal[i - 1])
            assert not (behind > own and behind >= 3), (path, own, behind)


class CorrectAnswersAreAcceptedTests:
    # A correcção de frase compara a frase inteira, por isso tudo o que é igualmente certo tem
    # de estar nas respostas aceites. Por exercício, o número do item e as formas a aceitar.
    """Formas de correcção igualmente certas aceites pelo corrector real."""
    CASES = {
        "B2/{v}/unit_1/grammar_in_context/correct_the_mistakes.txt": {
            1: ["We're looking for new members for our team.", "We are looking for new members for our team."],
            4: ["I've been working here since March.", "I have been working here since March.",
                "I've worked here since March.", "I have worked here since March."],
            5: ["When I got to the office, I saw that I'd forgotten my laptop at home.",
                "When I got to the office, I saw that I had forgotten my laptop at home."],
        },
        "B1/{v}/unit_1/writing/correct_them.txt": {
            1: ["I'm taking a two-month course here and my Spanish is improving slowly.",
                "I am taking a two-month course here, and my Spanish is improving slowly."],
            3: ["My uncle sends me a message every Sunday and I always answer him.",
                "My uncle sends me a message every Sunday, and I always answer him."],
        },
    }

    def test_every_natural_correction_is_marked_right(self):
        """Todas as formas listadas em `CASES` são dadas como certas pelo corrector."""
        for rel, items in self.CASES.items():
            for variant in VARIANTS:
                exercise_type, content = _exercise(rel.format(v=variant))
                for number, answers in items.items():
                    for answer in answers:
                        result = grade_exercise(exercise_type, content, {str(number): answer})
                        got = next(r for r in result["results"] if r["number"] == number)
                        assert got["correct"], (rel, variant, number, answer)

    def test_b1_it_is_is_accepted_in_both_editions(self):
        """
        A forma longa *It is* é aceite no `correct_them` do B1, com o fim de frase de cada edição.
        """
        for variant, ending in (("uk", "in the evenings"), ("us", "at night")):
            exercise_type, content = _exercise(f"B1/{variant}/unit_1/writing/correct_them.txt")
            result = grade_exercise(exercise_type, content, {"2": f"It is nice and cool here {ending}."})
            assert result["results"][1]["correct"], variant


class CardsAndNeighboursDoNotGiveTheAnswerTests:
    """O que está à volta de um exercício não entrega a resposta dele."""
    def _script(self, level, variant, step, unit="unit_1"):
        """O guião de um step, no nível, edição e unidade dados."""
        return json.loads((LESSON / level / variant / unit / f"{step}.json").read_text(encoding="utf-8"))

    def _sheet(self, level, variant, name):
        """A ficha de referência da Unit 1, no nível e edição dados."""
        return json.loads((LESSON / level / variant / "unit_1" / "_sheets" / f"{name}.json").read_text(encoding="utf-8"))

    def test_b2_linking_sentences_are_not_the_card_examples(self):
        # O cartão de organização do artigo é a síntese antes da tarefa de escrita, e vem
        # depois do exercício. Mesmo assim os seus exemplos não repetem os enunciados das
        # perguntas: o aluno veria as mesmas frases duas vezes.
        """
        Nenhum enunciado do `linking` do B2 começa como um exemplo do cartão, a caixa não traz
        *Then*, tem duas palavras a mais, e o cartão vem depois do exercício.
        """
        for variant in VARIANTS:
            _, content = _exercise(f"B2/{variant}/unit_1/writing/linking.txt")
            sheet = self._sheet("B2", variant, "writing")
            examples = " ".join(item for section in sheet["sections"] for block in section["blocks"]
                                if block["type"] == "examples" for item in block["items"])
            for question in content["questions"]:
                stem = _norm(re.sub(r"\[\[\d+\]\]", "", question["stem"]))
                tail = " ".join(stem.split()[:4])
                assert tail not in _norm(examples), (variant, stem)
            assert "Then" not in content["box"]          # trocável com Afterwards
            assert len(content["box"]) == len(content["questions"]) + 2
            order = [b["id"] for b in self._script("B2", variant, "writing")["blocks"]]
            assert order.index("card_organising") > order.index("linking")

    def test_b1_who_says_does_not_answer_why(self):
        # O who_says vem antes do why: nem os enunciados nem as pistas dele podem dar as
        # respostas do why.
        """
        Nenhuma palavra das respostas do `why` aparece nos enunciados ou pistas do `who_says`, que
        vem antes dele.
        """
        for variant in VARIANTS:
            _, who = _exercise(f"B1/{variant}/unit_1/reading/who_says.txt")
            _, why = _exercise(f"B1/{variant}/unit_1/reading/why.txt")
            shown = _norm(" ".join(q["stem"] + " " + q["clue"] for q in who["questions"]))
            for question in why["questions"]:
                right = _norm(question["options"][question["answer"]])
                for word in ("birthday", "shy", "family", "far from"):
                    if word in right:
                        assert word not in shown, (variant, word)
            order = [b["id"] for b in self._script("B1", variant, "reading")["blocks"]]
            assert order.index("who_says") < order.index("why")

    def test_b1_endings_clues_do_not_quote_the_option_and_the_spare_fits_nobody(self):
        """
        A opção que sobra no `endings` do B1 não serve a nenhum item, e nenhuma pista começa pelas
        primeiras palavras da sua opção.
        """
        for variant in VARIANTS:
            _, content = _exercise(f"B1/{variant}/unit_1/grammar_in_context/endings.txt")
            used = {q["answer"] for q in content["questions"]}
            spare = next(letter for letter in content["options"] if letter not in used)
            assert content["options"][spare].startswith("very often")
            assert content["questions"][4]["stem"] == "We aren't eating here"
            for question in content["questions"]:
                option = _norm(content["options"][question["answer"]])
                first = " ".join(option.split()[:2])
                assert first not in _norm(question["clue"]), (variant, question["number"])


class KeysAreNotSharedTests:
    """Chaves de resposta que não se repetem nem se adivinham."""
    def _intro_keys(self, level):
        """As chaves do `what_you_can_see` das duas unidades e das duas edições do nível dado."""
        keys = {}
        for unit in ("unit_1", "unit_2"):
            for variant in VARIANTS:
                _, content = _exercise(f"{level}/{variant}/{unit}/lesson_intro/what_you_can_see.txt")
                keys[(unit, variant)] = _letters(content)
        return keys

    def test_the_four_b1_b2_introductions_have_four_different_keys(self):
        """
        As quatro introduções de cada edição têm quatro chaves diferentes, e nenhuma é alternada.
        """
        keys = {**{("B1",) + k: v for k, v in self._intro_keys("B1").items()},
                **{("B2",) + k: v for k, v in self._intro_keys("B2").items()}}
        per_edition = {variant: {v for (lvl, unit, var), v in keys.items() if var == variant} for variant in VARIANTS}
        for variant in VARIANTS:
            assert len(per_edition[variant]) == 4, per_edition[variant]
        for key in keys.values():
            assert key not in ("ABABAB", "BABABA")

    def test_b1_vocabulary_statement_choices_have_different_keys(self):
        """Os três exercícios de afirmação do vocabulário do B1 têm chaves diferentes."""
        for variant in VARIANTS:
            keys = [_letters(_exercise(f"B1/{variant}/unit_1/vocabulary/{name}.txt")[1])
                    for name in ("very_good_or_bad", "stronger_or_weaker", "how_often")]
            assert len(set(keys)) == 3, keys

    def test_no_two_letter_exercises_of_the_same_level_share_a_key(self):
        """
        Nenhum par de exercícios de letra do mesmo nível e edição partilha uma chave de cinco ou
        mais letras.
        """
        seen = {}
        for path, (_, content) in _lesson_exercises():
            level, variant = path.relative_to(LESSON).parts[:2]
            key = _letters(content) if content.get("questions") else ""
            if len(key) < 5:
                continue
            assert (level, variant, key) not in seen, (path, seen.get((level, variant, key)))
            seen[(level, variant, key)] = path

    def test_every_option_letter_is_the_answer_somewhere(self):
        # Uma letra que nunca é resposta reduz as opções reais do exercício.
        """Nos dois exercícios listados, as três letras são resposta pelo menos uma vez."""
        for rel in ("B2/{v}/unit_1/vocabulary/in_context.txt", "A2/{v}/unit_1/vocabulary/nationality_groups.txt"):
            for variant in VARIANTS:
                _, content = _exercise(rel.format(v=variant))
                assert set(_letters(content)) == {"A", "B", "C"}, (rel, variant)

    # A lista de décadas do C1 está por ordem cronológica, que é a ordem em que
    # o livro a dá e a única que se lê: baralhá-la troca o defeito por outro.
    # O que ali é guessable é a ordem das perguntas, e mexer nela desacerta o
    # áudio — fica em aberto.
    ORDERED_ON_PURPOSE = ("listening/decades.txt",)

    def test_no_shared_option_list_comes_in_answer_order(self):
        # Com as opções pela ordem das respostas, o exercício deixa de testar
        # o que ensina: lê-se de cima a baixo e acerta-se em todas.
        """
        Em nenhum exercício dos seis níveis — lições e Practice — as respostas saem pela ordem da
        caixa de palavras ou das opções por letra.
        """
        for path, (_, content) in [*_lesson_exercises(ALL_LEVELS), *_practice_exercises()]:
            if any(str(path).replace("\\", "/").endswith(tail) for tail in self.ORDERED_ON_PURPOSE):
                continue
            positions = _answer_positions(content)
            # Menos de quatro respostas, ou opções repetidas entre itens
            # (o Yes/No de um statement_choice): a ordem é acaso e não desenho.
            if positions is None or len(positions) < 4 or len(set(positions)) != len(positions):
                continue
            assert positions != sorted(positions), (path, positions)

    def test_no_key_alternates_or_is_dominated_by_one_letter(self):
        # Uma chave alternada adivinha-se de uma ponta à outra; uma letra em
        # três quartos dos itens só se adivinha quando há por onde escolher,
        # por isso esse limiar vale a partir de três opções.
        """
        Em nenhum exercício dos seis níveis — lições e Practice — a chave alterna entre duas letras,
        nem, havendo três ou mais opções, tem uma letra em três quartos dos itens.
        """
        for path, (_, content) in [*_lesson_exercises(ALL_LEVELS), *_practice_exercises()]:
            questions = content.get("questions") or []
            key = _letters({"questions": questions})
            if len(key) < 5:
                continue
            alternates = len(set(key)) == 2 and all(key[i] != key[i + 1] for i in range(len(key) - 1))
            assert not alternates, (path, key)
            choices = max([len(q.get("options") or content.get("options") or {}) for q in questions] or [0])
            if choices >= 3:
                assert Counter(key).most_common(1)[0][1] < len(key) * 0.75, (path, key)

    # Os oito exercícios do exame cujo enunciado do Cambridge não dizia que
    # cada opção serve uma vez. A regra passou a estar escrita neles: antes
    # vinha da interface, acrescentada ao enunciado em tempo de desenho.
    EXAM_INSTRUCTIONS_WITH_THE_RULE = (
        "level_exam/A2/{v}/listening/exercise_5/option_1/option_1.txt",
        "level_exam/A2/{v}/listening/exercise_5/option_2/option_2.txt",
        "level_exam/B1/{v}/reading_use_of_english/exercise_2/option_1/option_1.txt",
        "level_exam/B1/{v}/reading_use_of_english/exercise_2/option_2/option_2.txt",
    )

    def test_every_excerpt_order_states_the_rule_in_its_own_instructions(self):
        # A regra chega ao aluno pelo enunciado, em inglês e na voz do livro,
        # como as que o próprio livro escreve ("Use each idiom once."). Vinda
        # da interface, era uma frase traduzida colada a meio de uma linha
        # inglesa.
        """
        Todos os exercícios de ordenar excertos — lições e Practice — dizem no enunciado que cada posição
        só serve uma vez.
        """
        seen = 0
        for path, (exercise_type, content) in [*_lesson_exercises(ALL_LEVELS), *_practice_exercises()]:
            if exercise_type != "excerpt_order":
                continue
            seen += 1
            assert "each position can only be used once" in _norm(content["instructions"]), path
        assert seen == 12, seen

    def test_the_exam_instructions_say_each_option_serves_once(self):
        # A linha do INSTRUCTIONS:, e não o ficheiro: os textos de leitura
        # destes exercícios trazem "once" por conta própria.
        """Nos oito exercícios do exame listados, a linha do enunciado diz que cada opção serve uma vez."""
        roadmap = FIXTURES / "roadmap"
        for rel in self.EXAM_INSTRUCTIONS_WITH_THE_RULE:
            for variant in VARIANTS:
                path = roadmap / rel.format(v=variant)
                line = next(row for row in path.read_text(encoding="utf-8").splitlines()
                             if row.startswith("INSTRUCTIONS:"))
                assert "each option can only be used once" in _norm(line), path

    def test_no_perfect_alternation_with_three_options(self):
        # Uma chave alternada, ou com uma letra em três quartos dos itens, adivinha-se.
        """
        Nenhuma das chaves listadas alterna entre duas letras nem tem uma letra em três quartos dos
        itens.
        """
        for rel in ("B2/{v}/unit_1/grammar_in_context/choose_the_question.txt",
                    "B2/{v}/unit_1/grammar_in_context/indirect.txt",
                    "B1/{v}/unit_1/reading/why.txt", "B1/{v}/unit_1/speaking/showing_interest.txt",
                    "B2/{v}/unit_1/reading/first_text.txt", "B2/{v}/unit_1/reading/second_text.txt"):
            for variant in VARIANTS:
                key = _letters(_exercise(rel.format(v=variant))[1])
                assert not (len(set(key)) == 2 and all(key[i] != key[i + 1] for i in range(len(key) - 1))), (rel, key)
                assert Counter(key).most_common(1)[0][1] < len(key) * 0.75, (rel, key)


class SheetsAndTextTests:
    """As fichas de referência e o texto dos exercícios e dos guiões."""
    def test_b1_sheet_lists_each_adjective_once(self):
        """A tabela de adjectivos do B1 não repete palavras, e a britânica traz *gorgeous*."""
        for variant in VARIANTS:
            sheet = json.loads((LESSON / "B1" / variant / "unit_1" / "_sheets" / "vocabulary.json").read_text())
            # A secção abre com a lista de palavras e a tabela vem a seguir: procura-se pelo tipo.
            table = next(b for b in sheet["sections"][0]["blocks"] if b["type"] == "table")
            words = [row[0] for group in table["groups"] for row in group["rows"]]
            assert len(words) == len(set(words)), words
        uk = json.loads((LESSON / "B1" / "uk" / "unit_1" / "_sheets" / "vocabulary.json").read_text())
        assert "gorgeous" in json.dumps(uk)

    def test_no_stem_reads_in_after(self):
        """Nenhum exercício das lições contém a sequência *in after*."""
        for path, (_, content) in _lesson_exercises():
            assert " in after " not in json.dumps(content), path

    def test_b2_explaining_puts_a_comma_after_is(self):
        """A resposta do primeiro item do `explaining` do B2 leva vírgula depois de *is*."""
        for variant in VARIANTS:
            _, content = _exercise(f"B2/{variant}/unit_1/speaking/explaining.txt")
            assert content["questions"][0]["answer"].startswith("The most important thing is, ")

    def test_unit_2_summaries_keep_the_exclamation_mark_outside_the_bold(self):
        """
        O fecho da Introduction da Unit 2 segue a fórmula com o ponto de exclamação fora do negrito.
        """
        for level in LEVELS:
            for variant in VARIANTS:
                script = json.loads((LESSON / level / variant / "unit_2" / "lesson_intro.json").read_text())
                end = script["blocks"][-1]["text"]
                # O ponto de exclamação fica fora do negrito.
                assert re.match(r"(Great start to|Well done! That's) \*\*Unit 2: [^*!]+\*\*", end), (level, variant, end)


class OpenMomentsAndCluesTests:
    """As sugestões dos momentos abertos e as pistas dos exercícios com segunda tentativa."""
    PERSONAL = re.compile(r"^(i'm|i've|i'd|i |my |the food was|it was|the day was)", re.I)

    # Palavras de estrutura, que não contam como conteúdo partilhado entre uma
    # sugestão e o exemplo do enunciado.
    STOP = frozenset(
        "the a an and or but of to in on at for with it its is are was were be been i im id ive "
        "you your he she they them this that there here so as not no do does did have has had can "
        "could would will what when where who how why".split()
    )

    @classmethod
    def _content_words(cls, text: str) -> set[str]:
        """As palavras de conteúdo de um texto, em minúsculas e sem pontuação."""
        words = {word.strip(".,!?;:\"()[]—–'").lower() for word in (text or "").split()}
        return words - cls.STOP - {""}

    def test_no_suggestion_repeats_the_example_of_its_own_question(self):
        # Um botão que devolve o que o enunciado já mostrou não ensina nada: o
        # aluno toca, lê o exemplo outra vez e o momento fecha. As palavras da
        # própria pergunta não contam — essas têm de se repetir.
        """Nenhuma sugestão repete o conteúdo do `example` do seu momento."""
        checked = 0
        for path in sorted(LESSON.glob("*/*/unit_*/*.json")):
            if path.relative_to(LESSON).parts[0] not in OPEN_LEVELS:
                continue
            for block in json.loads(path.read_text(encoding="utf-8")).get("blocks", []):
                if block.get("type") != "open":
                    continue
                check = block.get("check") or {}
                example = check.get("example")
                suggestions = check.get("suggestions") or []
                if not example or not suggestions:
                    continue
                only_in_example = self._content_words(example) - self._content_words(block.get("text") or "")
                for suggestion in suggestions:
                    checked += 1
                    shared = sorted(self._content_words(suggestion) & only_in_example)
                    assert len(shared) < 2, (path, block["id"], suggestion, shared)
        assert checked >= 20, checked

    def test_no_suggestion_puts_a_claim_about_the_student_in_their_mouth(self):
        # Uma sugestão de resposta não pode afirmar nada sobre a vida do aluno; as aberturas
        # listadas dizem uma opinião ou uma hipótese, não um facto.
        """Nenhuma sugestão de momento aberto afirma um facto sobre a vida do aluno."""
        found = 0
        for path in sorted(LESSON.glob("*/*/unit_*/*.json")):
            level = path.relative_to(LESSON).parts[0]
            if level not in OPEN_LEVELS:
                continue
            for block in json.loads(path.read_text(encoding="utf-8")).get("blocks", []):
                if block.get("type") != "open":
                    continue
                for suggestion in (block.get("check") or {}).get("suggestions") or []:
                    found += 1
                    assert not self.PERSONAL.match(suggestion.strip()) or suggestion.startswith("I see ") \
                        or suggestion.startswith("I'm more like") or suggestion.startswith("I'd ask") \
                        or suggestion.startswith("I'd say") or suggestion.startswith("I'd run") \
                        or suggestion.startswith("I'd cook") or suggestion.startswith("I'd read") \
                        or suggestion.startswith("I wonder"), (path, suggestion)
        assert found >= 20

    def test_no_clue_in_a_retryable_exercise_names_the_answer(self):
        # Só onde há segunda tentativa, ou seja três ou mais opções, ou resposta escrita: a
        # pista não pode nomear a resposta. Por exercício, o item a olhar (ou todos) e a palavra
        # que não pode lá estar.
        """Nenhuma pista dos exercícios listados contém a palavra que é a resposta."""
        cases = {
            "A1/{v}/unit_1/speaking/how_are_you.txt": (1, "very good"),
            "A2/{v}/unit_1/reading/adjective_groups.txt": (None, "very good"),
            "A2/{v}/unit_1/vocabulary/parts_of_the_world.txt": (4, "africa"),
            "A2/{v}/unit_1/vocabulary/world_map.txt": (2, "mexico"),
            "A1/{v}/unit_1/vocabulary/world_map.txt": (5, "mexico"),
            "A2/{v}/unit_1/speaking/complete_conversation.txt": (1, "help"),
            "A2/{v}/unit_1/listening/meeting_gaps.txt": (1, "name"),
            "B2/{v}/unit_1/vocabulary/meanings.txt": (4, "changing it"),
        }
        for rel, (number, word) in cases.items():
            for variant in VARIANTS:
                _, content = _exercise(rel.format(v=variant))
                for question in content["questions"]:
                    if number is None or question["number"] == number:
                        assert word not in _norm(question.get("clue") or ""), (rel, variant, question["number"])

    def test_b2_practice_state_verb_clue_does_not_name_the_verb(self):
        """A pista do item 7 do `review_of_tenses_02` do B2 não começa por nomear o verbo."""
        for variant in VARIANTS:
            _, content = read_exercise_file(PRACTICE / "my_grammar" / "B2" / variant / "unit_1" / "review_of_tenses_02.txt",
                                            set(PARSERS))
            assert not _norm(content["questions"][6]["clue"]).startswith("remember")


class SpokenModelTests:
    """As conversas modelo das partes faladas."""
    def test_a1_practice_model_shows_the_student_saying_every_target(self):
        """
        No modelo do A1, todas as expressões-alvo são ditas pelo aluno e nenhuma pelo bot, e o papel
        do bot di-lo.
        """
        for variant in VARIANTS:
            _, content = read_exercise_file(PRACTICE / "my_speaking" / "A1" / variant / "unit_1" /
                                            "meeting_and_greeting_spoken.txt", set(PARSERS))
            james = " ".join(line["text"] for line in content["model"] if line["speaker"] == "JAMES")
            others = " ".join(line["text"] for line in content["model"] if line["speaker"] != "JAMES")
            for target in content["targets"]:
                assert _norm(target) in _norm(james), (variant, target)
                assert _norm(target) not in _norm(others), (variant, target)
            assert "never says" in content["role_bot"]


class LeftOverFromRoundOneTests:
    """Três itens do conteúdo do B2 e do exame do A1 que se resolvem sem ler."""

    def test_b2_who_did_item_4_fits_only_one_person(self):
        """O item 4 do `who_did` do B2 serve só a uma das pessoas."""
        _, content = _exercise("B2/uk/unit_1/reading/who_did.txt")
        item = content["questions"][3]
        assert "first people" not in item["stem"] and item["answer"] == "A"
        assert "keen diver" in item["stem"]

    def test_b2_structure_does_not_answer_everything_with_a(self):
        """A chave do `structure` do B2 não é toda a mesma letra."""
        for variant in VARIANTS:
            assert _letters(_exercise(f"B2/{variant}/unit_1/writing/structure.txt")[1]) == "AC", variant

    def test_a1_exam_true_false_is_balanced(self):
        # Com seis "False" em oito, responder sempre False daria 75%.
        """O verdadeiro ou falso do reading do A1 tem quatro respostas de cada letra."""
        exam = FIXTURES / "roadmap" / "level_exam" / "A1"
        for variant in VARIANTS:
            text = (exam / variant / "reading_use_of_english" / "exercise_2" / "option_1" / "option_1.txt").read_text(
                encoding="utf-8")
            answers = re.search(r"^ANSWERS:(.*)$", text, re.M).group(1)
            letters = [pair.split("=")[1].strip() for pair in answers.split("|")]
            assert letters.count("A") == letters.count("B") == 4, (variant, letters)
