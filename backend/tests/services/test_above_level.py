"""
tests/services/test_above_level.py

A tabela de expressões acima do nível (services/lesson/script/above_level.py) e
o que ela muda num momento aberto (open_checks.py).

Um momento aberto pede uma estrutura ("say why, with *because*"). Quando o
aluno responde com outra melhor, a resposta é aceite e a expressão é elogiada,
em vez de o momento pedir nova tentativa a mandar usar a estrutura pedida.

Corre sem base de dados.
"""
from api.services.lesson.script.above_level import MARKERS, find_above_level, praise_line
from api.services.lesson.script.open_checks import MOVED_ON, check_open, is_not_an_answer

# Os alvos e o momento aberto usados em quase todos os testes: pede a razão com *because*.
BECAUSE = ["because", "cause", "since", "as he", "as she", "as they"]
LAUGH = {
    "kind": "contains",
    "any": BECAUSE,
    "hint": "Say **why**, with *because*.",
    "example": "My brother makes me laugh the most because he tells funny stories.",
    "save_as": "laugh",
}


def _said(result):
    """O que o bot diz ao aluno: o elogio e a resposta juntos, sem espaços a mais."""
    return " ".join(part for part in (result.praise.strip(), result.reply.strip()) if part)


class AboveLevelTableTests:
    """A tabela de expressões acima do nível e a fala de elogio."""
    def test_a_marker_only_fires_above_the_level_of_the_lesson(self):
        """Uma expressão de B2 conta como passo à frente num step de B1 e não num de B2 ou de C1."""
        assert find_above_level("My father, even though he never tries.", "B1") == "even though"
        # A expressão é de B2: num step de B2 ou de C1 já não está acima do nível.
        assert find_above_level("My father, even though he never tries.", "B2") is None
        assert find_above_level("My father, even though he never tries.", "C1") is None

    def test_the_highest_marker_wins(self):
        """Com várias expressões na mesma frase, sai a de nível mais alto."""
        text = "I laugh at him, even though he tries, seeing as he does impressions."
        assert find_above_level(text, "B1") == "seeing as"

    def test_a_marker_only_counts_as_a_whole_expression(self):
        # A expressão só conta inteira: *although* dentro de outra palavra e *despite* dentro
        # de *despiteful* não contam.
        """Uma expressão dentro de outra palavra não conta."""
        assert find_above_level("Thoroughly although-ish answers", "A2") is None
        assert find_above_level("Despiteful words", "A2") is None

    def test_the_ambiguous_connectors_are_not_in_the_table(self):
        # As mesmas letras aparecem em "as a teacher", "I'm so happy", "I thought so" e
        # "since 2010": elogiar uma expressão que o aluno não usou induz em erro.
        """
        *as*, *so*, *though* e *since* sozinhos não estão na tabela, e frases que os contêm noutro
        sentido não são elogiadas.
        """
        for word in ("as", "so", "though", "since"):
            assert word not in MARKERS, word
        assert find_above_level("I'm so happy with my class", "A1") is None
        assert find_above_level("I've lived here since 2010", "A1") is None

    def test_the_two_that_left_in_session_38(self):
        # *due to* é conector em "due to the rain" e horário em "the train is due to leave";
        # *apart from* é conector em "apart from being cheap" e lugar em "we stood apart from
        # the others". Mesma ambiguidade dos quatro de cima.
        """
        *due to* e *apart from* não estão na tabela, e frases que os usam noutro sentido não são
        elogiadas.
        """
        for word in ("due to", "apart from"):
            assert word not in MARKERS, word
        assert find_above_level("The train is due to leave at six.", "B1") is None
        assert find_above_level("We stood apart from the others.", "B1") is None

    def test_a_target_of_the_lesson_is_never_above_the_level(self):
        # O B1 Unit 1 tem *so that* na lista de alvos de um momento e a tabela põe *so that*
        # em B2: o `skip` impede que o bot elogie como passo à frente aquilo que a lição pede.
        """
        Uma expressão que está entre os alvos do momento não conta como passo à frente; o que está
        mesmo acima do nível continua a contar.
        """
        advice = ["because", "cause", "since", "as it", "as they", "so that"]
        assert find_above_level("I'd write it down so that I remember.", "B1") == "so that"
        assert find_above_level("I'd write it down so that I remember.", "B1", skip=advice) is None
        # O que está mesmo acima do nível continua a contar no mesmo momento.
        assert find_above_level("I'd do it, even though it's hard.", "B1", skip=advice) == "even though"

    def test_the_praise_cites_the_expression_in_correct_english(self):
        # A tabela está em minúsculas porque é assim que se compara; o elogio repõe a
        # maiúscula do pronome inglês.
        """O elogio cita a expressão com a maiúscula do pronome inglês."""
        assert "*I'd rather*" in praise_line("i'd rather")
        assert "*i'd rather*" not in praise_line("i'd rather")

    def test_the_praise_quotes_the_learner_and_claims_nothing_else(self):
        """O elogio cita a expressão e não diz para que serve."""
        line = praise_line("even though")
        assert "*even though*" in line
        # Não diz para que serve a expressão: num *which is why* usado noutro sentido, a
        # função indicada seria a errada.
        assert "because" not in line

    def test_an_unknown_level_never_praises(self):
        """Um nível vazio ou desconhecido não dá elogio nenhum."""
        assert find_above_level("even though he tries", "") is None
        assert find_above_level("even though he tries", "X9") is None


class OpenMomentNeverRefusesTests:
    """O momento aberto aceita a resposta em vez de pedir nova tentativa."""
    def test_the_target_is_praised_as_before(self):
        """Uma resposta com o alvo é aceite e o alvo é elogiado."""
        result = check_open(LAUGH, "My brother, because he tells funny stories.", {}, 1, level="B1")
        assert result.status == "ok" and "*because*" in result.praise

    def test_a_right_answer_without_the_target_is_accepted_and_taught(self):
        # Todas estas respondem à pergunta sem usar o alvo.
        """
        Uma resposta certa sem o alvo é aceite, leva a nota de ensino com o exemplo, e não leva a
        dica nem pedido de nova tentativa.
        """
        for answer in (
            "My sister — her jokes are terrible, so I always end up laughing.",
            "My brother makes me laugh the most as his stories are ridiculous.",
            "Definitely my grandmother. She has a way of telling a story that ruins me every time.",
        ):
            result = check_open(LAUGH, answer, {}, 1, level="B1")
            assert result.status == "ok", answer
            said = _said(result)
            # Aceita primeiro e ensina depois; nunca manda tentar outra vez.
            assert said.startswith("Good answer!"), said
            assert LAUGH["example"] in said
            assert LAUGH["hint"] not in said

    def test_an_answer_above_the_level_is_congratulated_and_not_corrected(self):
        """Uma resposta com expressão acima do nível é elogiada e não leva a nota de ensino."""
        result = check_open(LAUGH, "My father, even though he never tries to be funny.", {}, 1, level="B1")
        assert result.status == "ok"
        said = _said(result)
        assert "*even though*" in said
        # A nota de ensino não sai: mandar usar *because* quem escreveu *even though* seria
        # apontar para uma forma pior.
        assert LAUGH["example"] not in said

    def test_the_answer_is_always_saved(self):
        """A resposta do aluno é sempre guardada no facto do momento."""
        for answer in ("because he is funny", "even though he tries", "my grandmother"):
            result = check_open(LAUGH, answer, {}, 1, level="B1")
            assert result.facts.get("laugh") == answer

    def test_a_contains_never_asks_for_another_try(self):
        """Um momento `contains` aceita em qualquer tentativa e nunca diz que se passou à frente."""
        for attempt in (1, 2, 3):
            result = check_open(LAUGH, "My grandmother.", {}, attempt, level="B1")
            assert result.status == "ok", attempt
            assert MOVED_ON not in _said(result)

    def test_required_brings_the_second_chance_back(self):
        """
        Com `required`, a primeira tentativa sem o alvo pede nova tentativa com a dica e a segunda
        passa à frente.
        """
        check = {**LAUGH, "required": True}
        first = check_open(check, "My grandmother.", {}, 1, level="B1")
        assert first.status == "retry" and check["hint"] in first.reply
        second = check_open(check, "My grandmother.", {}, 2, level="B1")
        assert second.status == "moved_on" and second.reply == MOVED_ON

    def test_required_still_praises_an_answer_above_the_level(self):
        """Com `required`, uma expressão acima do nível é aceite e elogiada logo à primeira."""
        check = {**LAUGH, "required": True}
        result = check_open(check, "My father, even though he never tries.", {}, 1, level="B1")
        assert result.status == "ok" and "*even though*" in result.praise

    def test_a_content_moment_uses_its_own_wording(self):
        """
        Um momento de conteúdo abre a nota de ensino com a sua própria fórmula e leva o exemplo.
        """
        check = {
            "kind": "contains", "target": "content", "any": ["symbols", "signs"],
            "hint": "Say what you think it is learning.",
            "example": "I think it's learning to use symbols for words.",
        }
        said = _said(check_open(check, "I reckon it answers with pictures.", {}, 1, level="C1"))
        # Num momento de conteúdo o alvo é o que a resposta menciona, não como se diz: a
        # abertura da nota é outra.
        assert said.startswith("Thanks!") and check["example"] in said

    def test_a_praise_of_its_own_never_erases_the_teaching_note(self):
        # O `praise` do guião troca o elogio de uma resposta que trouxe o alvo. Na resposta
        # aceite sem o alvo, o elogio é a nota de ensino e leva o exemplo dentro: trocá-la
        # apagaria o modelo que o aluno tem a seguir.
        """
        Um `praise` do guião troca o elogio da resposta com o alvo, e não a nota de ensino da
        resposta aceite sem ele.
        """
        check = dict(LAUGH, praise="Good guess!")
        with_target = check_open(check, "My brother, because he tells jokes.", {}, 1, level="B1")
        assert with_target.counts_as_answer and with_target.praise == "Good guess!"
        without = check_open(check, "My brother tells jokes.", {}, 1, level="B1")
        assert not without.counts_as_answer and check["example"] in _said(without)

    def test_without_a_level_the_answer_is_still_accepted(self):
        # Sem nível não há elogio de expressão acima do nível, mas a resposta é aceite na mesma.
        """Sem nível, a resposta continua a ser aceite."""
        result = check_open(LAUGH, "My father, even though he never tries.", {}, 1)
        assert result.status == "ok"


class MovedOnLineTests:
    """A fala do fim nos momentos que precisam mesmo do facto."""
    def test_the_line_of_the_other_kinds_no_longer_sounds_like_giving_up(self):
        # Nos tipos que precisam mesmo do facto, a nova tentativa mantém-se; o que muda é a
        # fala do fim.
        """Um momento `country` que passa à frente devolve a fala fixa de passagem."""
        result = check_open({"kind": "country", "save_as": "country"}, "I don't know", {}, 2)
        assert result.status == "moved_on"
        assert result.reply == MOVED_ON
        assert "No problem" not in result.reply


class NotAnAnswerTests:
    """
    O que não é uma resposta: um cumprimento ou uma interjeição.

    Um `contains` aceita tudo, por isso sem esta distinção um "Hello there"
    contaria como a resposta do aluno e ia parar ao resumo do fim, debaixo do
    rótulo da pergunta. O motor manda estas mensagens ao bot, que responde, e o
    momento continua à espera da resposta.
    """

    def test_a_greeting_on_its_own_is_not_an_answer(self):
        """Cumprimentos e interjeições sozinhos não contam como resposta."""
        for text in ("Hello", "hello there", "Hi!", "hey there", "Good morning.",
                     "thanks", "ok", "Haha", "  HI  "):
            assert is_not_an_answer(text), text

    def test_a_greeting_with_an_answer_after_it_is_an_answer(self):
        """Um cumprimento seguido de resposta conta como resposta."""
        for text in ("Hello, my brother makes me laugh.", "Hi there — my sister does.",
                     "Thanks! I meet people at work."):
            assert not is_not_an_answer(text), text

    def test_a_real_answer_is_never_taken_for_a_greeting(self):
        """Respostas curtas mas reais não são tomadas por cumprimentos."""
        for text in ("My grandmother.", "No.", "Yes, I would.", "At work.", "I don't know."):
            assert not is_not_an_answer(text), text

    def test_a_country_moment_keeps_its_own_line_for_a_filler(self):
        # Num `country` a nova tentativa do código diz o que falta, que é mais útil do que
        # mandar a mensagem ao modelo: a lista só vale no `contains` e no `free`.
        """Num momento `country`, uma interjeição pede nova tentativa com a fala do próprio tipo."""
        result = check_open({"kind": "country", "save_as": "home"}, "hmm", {}, 1)
        assert result.status == "retry" and "in English" in result.reply

    def test_the_short_answers_that_look_like_fillers_still_count(self):
        # "No" é uma resposta a "Would you take a photo like this?", por isso *yes* e *no*
        # não entram na lista dos cumprimentos.
        """*yes* e *no* contam sempre como resposta."""
        assert not is_not_an_answer("no") and not is_not_an_answer("yes")

    def test_a_target_of_the_moment_is_never_a_greeting(self):
        # O momento de conteúdo do B1 Unit 2 tem *ok* e *okay* entre os alvos, e as duas
        # palavras estão na lista dos cumprimentos: passar o `check` impede que o motor
        # intercepte a resposta certa.
        """
        Uma palavra que é alvo do momento deixa de contar como cumprimento quando o `check` é dado,
        e a resposta é aceite e elogiada.
        """
        feel = {"kind": "contains", "any": ["nervous", "fine", "ok", "okay"],
                "target": "content", "example": "I think she feels nervous."}
        for text in ("ok", "OK", "Okay"):
            assert is_not_an_answer(text), text
            assert not is_not_an_answer(text, feel), text
        result = check_open(feel, "OK", {}, 1, level="B1")
        assert result.status == "ok" and result.counts_as_answer and "*ok*" in result.praise

    def test_a_greeting_stays_a_greeting_in_the_other_moments(self):
        # O mesmo "ok" num momento que não o pede continua a não ser resposta.
        """A mesma palavra continua a ser cumprimento num momento que não a tem entre os alvos."""
        assert is_not_an_answer("ok", LAUGH)


class CountsAsAnswerTellsAQuestionFromAnAnswerTests:
    """
    O campo `counts_as_answer`, que distingue uma resposta de uma pergunta.

    O motor decide por ele e não pelo status: uma pergunta a meio de um momento
    aberto é uma pergunta ao bot, e um `contains` devolve sempre "ok". O campo
    não é o mesmo que "o alvo estava lá": num `free` é verdadeiro mesmo sem alvo
    nenhum, porque o momento aceita tudo.
    """

    def test_a_question_without_the_target_does_not_count_as_an_answer(self):
        """Uma pergunta sem o alvo é aceite mas não conta como resposta."""
        result = check_open(LAUGH, "What does *funny* mean?", {}, 1, level="B1")
        assert result.status == "ok" and result.counts_as_answer is False

    def test_the_target_and_the_expression_above_the_level_both_count(self):
        """Tanto o alvo como uma expressão acima do nível contam como resposta."""
        assert check_open(LAUGH, "Because he is funny.", {}, 1, level="B1").counts_as_answer is True
        assert check_open(LAUGH, "My father, even though he tries.", {}, 1, level="B1").counts_as_answer is True

    def test_an_accepted_answer_without_the_target_does_not_count(self):
        """Uma resposta aceite sem o alvo não conta como resposta."""
        assert check_open(LAUGH, "My grandmother.", {}, 1, level="B1").counts_as_answer is False

    def test_a_free_moment_takes_a_bare_question_to_the_bot(self):
        # Uma pergunta curta e sem conteúdo é uma dúvida para o bot, não a resposta.
        """Num momento `free`, uma pergunta curta não conta como resposta."""
        free = {"kind": "free", "save_as": "memory"}
        for text in ("What do you mean?", "Can I write in Portuguese?",
                     "How long does it need to be?"):
            assert check_open(free, text, {}, 1, level="C2").counts_as_answer is False, text

    def test_a_free_moment_keeps_an_answer_that_happens_to_be_a_question(self):
        """
        Num `free`, uma resposta seguida de pergunta, uma pergunta longa com conteúdo e um texto
        sem pergunta contam todos como resposta.
        """
        free = {"kind": "free", "save_as": "memory"}
        # Duas frases: a pergunta vem depois da resposta.
        assert check_open(free, "A cat. Why do you sleep all day?", {}, 1,
                          level="C1").counts_as_answer is True
        # Uma pergunta longa traz conteúdo: é a resposta, não uma dúvida.
        long_one = ("Isn't it the ability to make yourself understood without "
                    "having to repeat yourself twice?")
        assert check_open(free, long_one, {}, 1, level="C2").counts_as_answer is True
        # E tudo o que não é pergunta continua a contar.
        assert check_open(free, "The morning our teacher read us a story.", {}, 1,
                          level="C2").counts_as_answer is True

    def test_the_moments_whose_answer_is_a_question_say_so(self):
        # O B2 Unit 1 pede o que duas pessoas disseram uma à outra, e o C1 Unit 1 o que se
        # perguntaria a um animal: aí a pergunta sozinha é a resposta, e é o guião que o diz.
        """Com `answer_can_be_a_question`, uma pergunta sozinha conta como resposta."""
        said = {"kind": "free", "answer_can_be_a_question": True}
        for text in ("Can I have a photo?", "Why do you sleep all day?"):
            assert check_open(said, text, {}, 1, level="B2").counts_as_answer is True, text


class AnswerPromptTests:
    """
    As regras do prompt da resposta do bot a uma pergunta do aluno
    (services/lesson/script/speech.py).

    O prompt tem os dois ramos: quando o aluno mostra que o bot se enganou, o
    bot dá-lhe razão e não defende essa resposta; quando é o aluno que se
    engana, o bot não muda a resposta para lhe agradar. A instrução de não
    defender está presa ao primeiro caso, para não mandar ceder a quem insiste
    sem razão.
    """

    def _prompt(self, level="B1"):
        """O prompt que o bot recebe para responder a uma pergunta do aluno, no nível dado."""
        from api.services.lesson.script.speech import ModelSpeaker

        seen = []
        speaker = ModelSpeaker(level=level, variant="UK")
        speaker._ask = lambda call, prompt: seen.append(prompt) or "ok"
        speaker.answer(question="Isn't *since* right here?", context="(nothing)",
                       objective="talk about the weekend")
        return seen[0]

    def test_the_bot_gives_the_learner_credit_when_it_was_wrong(self):
        """O prompt manda concordar e dar a versão certa quando o bot se enganou."""
        prompt = self._prompt()
        assert "agree with them and give the right version" in prompt
        assert "never repeat it unchanged" in prompt

    def test_the_bot_does_not_cave_in_to_a_learner_who_is_mistaken(self):
        """O prompt manda não mudar a resposta quando é o aluno que se engana."""
        prompt = self._prompt()
        assert "If instead the learner is the one who is mistaken" in prompt
        assert "do not change your answer to please them" in prompt

    def test_never_defend_is_tied_to_the_case_where_the_bot_was_wrong(self):
        # A instrução aparece presa à condição ("never defend that answer"), não em absoluto.
        """A instrução de não defender a resposta aparece presa à condição, não em absoluto."""
        prompt = self._prompt()
        assert "Never defend a previous answer" not in prompt
        assert "never defend that answer" in prompt

    def test_correct_english_is_recognised_even_outside_the_lesson(self):
        """
        O prompt manda reconhecer o inglês certo mesmo quando não é a forma que a lição ensina.
        """
        assert "even when it is not the wording the lesson teaches" in self._prompt()
