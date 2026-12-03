"""
tests/services/test_practice_writing_feedback.py

Testes do feedback do writing do Practice (services/practice/writing_feedback.py),
sem BD e sem o modelo real: contagem de palavras, tópicos referidos, critérios do
nível, citações verificadas contra o texto do aluno (as inventadas são
descartadas), limite de pontos, resposta possível só na reescrita e falha do
modelo a devolver só os factos.

O modelo é substituído em ollama_chat, dentro do cliente, e a resposta falsa
tem a forma da do cliente do Ollama: a leitura do texto em
response["message"]["content"] fica também coberta.
"""
from pathlib import Path

from api.services.ai.config.exam_reference import NO_EXTERNAL_EXAM_RULE
from api.services.ai.engines import ollama_client
from api.services.practice import writing_feedback as module
from api.services.practice.writing_feedback import count_words, fact_file_coverage, notes_coverage, writing_feedback

# A raiz das fixtures das lições, para a vistoria das tarefas reais.
LESSON = Path(__file__).resolve().parents[2] / "api" / "fixtures" / "dashboard" / "roadmap" / "lesson"

# Uma tarefa de escrita com dois tópicos a abordar.
CONTENT = {
    "task": "Write a paragraph about the advantages and disadvantages of living abroad. Think about:",
    "notes": ["family and friends", "possible problems with the new language"],
    "word_count": "About 100 words",
    "possible_answer": "Living abroad has advantages.",
}
# Um texto do aluno que aborda os dois tópicos.
ANSWER = "I think living abroad is good for your career. You miss your family and friends, and the language is hard at first."


def _install(monkeypatch, payload):
    """
    Substitui a chamada ao modelo. `payload` é o texto da resposta (o JSON que
    o modelo escreveria) ou uma excepção a levantar.
    """
    calls = []

    def fake_chat(**kwargs):
        """
        Devolve a resposta preparada com a forma do cliente do Ollama, ou levanta a excepção dada, e regista os
        argumentos da chamada.
        """
        calls.append(kwargs)
        if isinstance(payload, BaseException):
            raise payload
        return {
            "message": {"role": "assistant", "content": payload},
            "prompt_eval_count": 300,
            "eval_count": 90,
        }

    monkeypatch.setattr(ollama_client, "ollama_chat", fake_chat)
    return calls


class WritingFactsTests:
    """Os factos contados pelo código: palavras e tópicos referidos."""
    def test_conta_palavras_como_o_contador_do_ecra(self):
        # Os mesmos casos do contador do ecrã, em
        # frontend/src/tests/practiceBank.test.tsx.
        """
        O contador do servidor dá o mesmo que o do ecrã: apóstrofos, letras acentuadas, travessões, números e
        palavras com hífen contam como o ecrã os conta.
        """
        assert count_words("I don't like it.") == 4
        assert count_words("We met at a café near the station.") == 8
        assert count_words("She's so naïve about her résumé.") == 6
        assert count_words("I spent 20 minutes – maybe 25 – texting.") == 7
        assert count_words("My well-known friend José arrived.") == 5
        assert count_words("") == 0

    def test_conta_palavras_e_topicos_referidos(self):
        """
        Um tópico conta como referido quando o texto do aluno o aborda, e não conta quando o texto nada diz.
        """
        assert count_words("I don't like it.") == 4
        coverage = notes_coverage(ANSWER, CONTENT["notes"])
        assert [item["mentioned"] for item in coverage] == [True, True]
        assert [item["mentioned"] for item in notes_coverage("Nothing to say.", CONTENT["notes"])] == [False, False]


class FactFileCoverageTests:
    """A cobertura dos campos de uma ficha pessoal dada na tarefa."""
    FACT_FILE = [
        {"label": "Name", "value": "Sofia Martins"},
        {"label": "Age", "value": "23"},
        {"label": "Likes", "value": "football, cooking, films"},
    ]

    def test_cada_campo_da_ficha_conta_se_o_valor_aparece(self):
        """
        Cada campo conta como usado se o seu valor aparecer no texto; um número dentro de outro número não conta.
        """
        coverage = fact_file_coverage("This is Sofia. She's 23 years old. She likes films.", self.FACT_FILE)
        assert coverage == [
            {"note": "Name: Sofia Martins", "mentioned": True},
            {"note": "Age: 23", "mentioned": True},
            {"note": "Likes: football, cooking, films", "mentioned": True},
        ]
        assert [item["mentioned"] for item in fact_file_coverage("She is 230 km away.", self.FACT_FILE)] == [False, False, False]

    def test_a_ficha_entra_no_prompt_e_nos_factos(self, monkeypatch):
        """
        Os campos da ficha entram no pedido ao modelo e saem no resultado, com o rótulo e o valor, marcados
        conforme o texto do aluno os usou.
        """
        calls = _install(monkeypatch, "{}")
        content = {"task": "Write a profile.", "fact_file": self.FACT_FILE}
        result = writing_feedback(level="A2", content=content, answer="This is Sofia Martins. She's 23.")
        assert [item["note"] for item in result["notes"]] == [f"{e['label']}: {e['value']}" for e in self.FACT_FILE]
        assert [item["mentioned"] for item in result["notes"]] == [True, True, False]
        prompt = str(calls[0])
        assert "FACT FILE THE LEARNER HAD TO USE" in prompt and "- Name: Sofia Martins" in prompt


class WritingFeedbackTests:
    """O feedback completo de um texto do aluno."""
    def test_criterios_do_nivel_citacoes_verificadas_e_factos_no_prompt(self, monkeypatch):
        """
        Os critérios do nível saem todos; uma citação que não existe no texto do aluno é descartada, tanto nos
        tópicos como nos pontos a melhorar.
        """
        calls = _install(monkeypatch, """{
          "topics": [
            {"topic": "family and friends", "covered": true, "quote": "You miss your family and friends"},
            {"topic": "possible problems with the new language", "covered": true, "quote": "a quote that is not there"}
          ],
          "criteria": [
            {"name": "content", "met": true, "comment": "Covers both topics."},
            {"name": "communicative_achievement", "met": true, "comment": "Right register."},
            {"name": "organisation", "met": false, "comment": "One long paragraph."},
            {"name": "language", "met": true, "comment": "Clear."}
          ],
          "improvements": [
            {"quote": "the language is hard at first", "advice": "Add an example."},
            {"quote": "I never wrote this sentence", "advice": "Invented quote."}
          ],
          "strength": {"quote": "living abroad is good for your career", "comment": "Clear opinion."}
        }""")

        result = writing_feedback(level="B1", content=CONTENT, answer=ANSWER)

        assert [c["name"] for c in result["criteria"]] == ["content", "communicative_achievement", "organisation", "language"]
        assert [c["met"] for c in result["criteria"]] == [True, True, False, True]
        # a citação inventada é descartada
        assert [i["quote"] for i in result["improvements"]] == ["the language is hard at first"]
        assert result["strength"]["comment"] == "Clear opinion."
        assert result["word_count"] == count_words(ANSWER)
        assert result["possible_answer"] is None and result["model_failed"] is False
        prompt = calls[0]["messages"][0]["content"]
        assert f"WORD COUNT (counted by the app): {count_words(ANSWER)}" in prompt
        # Os tópicos pedidos são avaliados pelo modelo com a citação como prova;
        # sem a citação no texto, o tópico fica por tratar.
        assert result["notes"] == [
            {"note": "family and friends", "mentioned": True},
            {"note": "possible problems with the new language", "mentioned": False},
        ]
        assert "- family and friends" in prompt and '"topics"' in prompt
        assert 'TOPIC "family and friends"' not in prompt  # já não há verificação por palavras-chave
        assert "Write every \"comment\" and \"advice\" in English" in prompt
        assert calls[0]["temperature"] == 0.0 and calls[0]["response_format"] == "json"

    def test_topico_pelo_sentido_e_comentarios_na_lingua_da_interface(self, monkeypatch):
        """
        Um tópico pode contar pelo sentido, e o pedido ao modelo indica a língua em que os comentários saem.
        """
        content = {"task": "Write a message for the group.", "notes": ["your name", "your city and your country"],
                   "word_count": "two to four sentences"}
        answer = "Hi there enveryone, how are you doing?\nI'm José from Portugal"
        calls = _install(monkeypatch, """{
          "topics": [
            {"topic": "your name", "covered": true, "quote": "I'm José from Portugal"},
            {"topic": "your city and your country", "covered": false, "quote": ""}
          ],
          "criteria": [], "improvements": [], "strength": {}
        }""")
        result = writing_feedback(level="A1", content=content, answer=answer, feedback_language="pt-PT")
        assert result["notes"] == [
            {"note": "your name", "mentioned": True},
            {"note": "your city and your country", "mentioned": False},
        ]
        prompt = calls[0]["messages"][0]["content"]
        assert "European Portuguese" in prompt and "Spelling mistakes are Language mistakes" in prompt
        assert "never ask for more formal language unless the task asks for it" in prompt

    def test_topico_escrito_pelo_aluno_conta_mesmo_com_o_modelo_a_dizer_que_nao(self, monkeypatch):
        """
        O que decide se um tópico foi abordado é o texto do aluno: um tópico visivelmente escrito conta mesmo
        que o modelo diga que não.
        """
        content = {
            "task": "Write a profile about you.",
            "notes": ["your name:  *Hi/Hello, my name's …*", "where you're from:  *I'm from … in …*", "your age"],
            "word_count": "two or three sentences",
        }
        answer = "I'm José. I'm 29 years old and I am from Portugal."
        _install(monkeypatch, """{
          "topics": [
            {"topic": "your name", "covered": false, "quote": ""},
            {"topic": "where you're from", "covered": false, "quote": ""},
            {"topic": "your age", "covered": false, "quote": ""}
          ],
          "criteria": [], "improvements": [], "strength": {}
        }""")
        result = writing_feedback(level="A1", content=content, answer=answer, feedback_language="pt-PT")
        assert [note["mentioned"] for note in result["notes"]] == [True, True, True]

    def test_topico_que_falta_continua_a_faltar(self, monkeypatch):
        """Um tópico que o texto do aluno não aborda continua por abordar."""
        content = {"task": "t", "notes": ["your name", "your age"], "word_count": "two"}
        _install(monkeypatch, """{
          "topics": [
            {"topic": "your name", "covered": true, "quote": "I'm Rita."},
            {"topic": "your age", "covered": false, "quote": ""}
          ],
          "criteria": [], "improvements": [], "strength": {}
        }""")
        result = writing_feedback(level="A1", content=content, answer="I'm Rita.", feedback_language="pt-PT")
        assert [note["mentioned"] for note in result["notes"]] == [True, False]

    def test_topico_sem_juizo_do_modelo_fica_por_decidir(self, monkeypatch):
        """
        Sem juízo do modelo e sem sinal no texto, o tópico fica por decidir em vez de ser dado como ausente.
        """
        content = {"task": "t", "notes": ["your favourite film"], "word_count": "two"}
        _install(monkeypatch, '{"criteria": [], "improvements": [], "strength": {}}')
        result = writing_feedback(level="A1", content=content, answer="Hello!", feedback_language="pt-PT")
        assert result["notes"] == [{"note": "your favourite film", "mentioned": None}]

    def test_o_exemplo_do_livro_no_topico_nao_conta_como_resposta(self, monkeypatch):
        """O exemplo escrito dentro do próprio tópico não conta como texto do aluno."""
        content = {"task": "t", "notes": ["your name:  *Hi/Hello, my name's …*"], "word_count": "two"}
        _install(monkeypatch, """{
          "topics": [{"topic": "your name", "covered": false, "quote": ""}],
          "criteria": [], "improvements": [], "strength": {}
        }""")
        result = writing_feedback(level="A1", content=content, answer="Hello!", feedback_language="pt-PT")
        assert result["notes"][0]["mentioned"] is False

    def test_o_prompt_proibe_pedir_traducao_e_inventar_pedidos(self, monkeypatch):
        """
        O pedido ao modelo diz que o texto do aluno é em inglês, que as correcções são em inglês, e que não se
        pede nada que a tarefa não peça.
        """
        content = {"task": "Write a profile about you.", "notes": ["your name"], "word_count": "two or three sentences"}
        calls = _install(monkeypatch, '{"topics": [], "criteria": [], "improvements": [], "strength": {}}')
        writing_feedback(level="A1", content=content, answer="I'm José.", feedback_language="pt-PT")
        prompt = calls[0]["messages"][0]["content"]
        assert "the text MUST be in English" in prompt
        assert "word as a replacement for an English one" in prompt
        assert "Ask only for what the task asks" in prompt
        # As duas regras da língua diziam-se ao contrário: uma mandava escrever
        # o "advice" na língua da interface, a outra dizia que toda a correcção
        # é em inglês — e o "advice" é onde as correcções vão. Nas fotografias
        # de 3 de Outubro os comentários saíram em português e os "advice" em
        # inglês, na mesma resposta.
        assert 'Write every "comment" and "advice" in European Portuguese' in prompt
        assert "the sentence around the proposal is in European Portuguese" in prompt
        assert "every correction you suggest is in English" not in prompt
        # A regra nomeia os exames de fora ao modelo, para ele os reconhecer e
        # não os referir ao aluno.
        assert NO_EXTERNAL_EXAM_RULE in prompt
        assert "the level exam in this app" in prompt

    def test_a1_nao_tem_communicative_achievement_e_limita_os_pontos(self, monkeypatch):
        """
        No A1 o critério de comunicação não é avaliado, os critérios sem juízo do modelo saem por cumprir, os
        pontos a melhorar são limitados e não há ponto forte.
        """
        improvements = ", ".join(
            '{"quote": "You miss your family and friends", "advice": "a%d"}' % i for i in range(5)
        )
        _install(monkeypatch, '{"criteria": [], "improvements": [%s], "strength": {}}' % improvements)
        result = writing_feedback(level="A1", content=CONTENT, answer=ANSWER)
        assert [c["name"] for c in result["criteria"]] == ["content", "organisation", "language"]
        assert all(c["met"] is False for c in result["criteria"])
        assert len(result["improvements"]) == module.MAX_IMPROVEMENTS
        assert result["strength"] is None

    def test_resposta_possivel_so_na_reescrita(self, monkeypatch):
        """A resposta possível só aparece na fase de reescrita."""
        _install(monkeypatch, '{"criteria": [], "improvements": [], "strength": {}}')
        assert writing_feedback(level="B1", content=CONTENT, answer=ANSWER)["possible_answer"] is None
        rewrite = writing_feedback(level="B1", content=CONTENT, answer=ANSWER, stage="rewrite")
        assert rewrite["possible_answer"] == "Living abroad has advantages."
        assert rewrite["stage"] == "rewrite"

    def test_modelo_a_falhar_devolve_so_os_factos(self, monkeypatch):
        """
        Com o modelo em falha, o resultado traz a marca de falha e só os factos contados pelo código: nem
        critérios, nem pontos a melhorar, nem ponto forte, nem veredicto sobre os tópicos.
        """
        _install(monkeypatch, RuntimeError("ollama down"))
        result = writing_feedback(level="B1", content=CONTENT, answer=ANSWER)
        assert result["model_failed"] is True
        assert result["criteria"] == [] and result["improvements"] == [] and result["strength"] is None
        assert result["word_count"] == count_words(ANSWER)
        # Sem o modelo não há veredicto sobre os tópicos.
        assert result["notes"] == []

    def test_json_invalido_nao_rebenta(self, monkeypatch):
        """
        Uma resposta do modelo que não é JSON conta como falha do modelo, sem levantar excepção.
        """
        _install(monkeypatch, "not json at all")
        assert writing_feedback(level="B1", content=CONTENT, answer=ANSWER)["model_failed"] is True


class MannerNotesTests:
    """
    Um ponto da tarefa que diz COMO escrever não passa pela conferência da
    citação.

    Os pontos vêm dos livros, e dois deles são de estilo: "choose a style,
    formal or informal, and keep to it" (C1) e "keep to a formal style
    throughout" (C2). Nenhuma frase citada prova um estilo, por isso os dois
    saíam sempre como "não encontrado" — ao lado de um critério de Eficácia
    comunicativa que dizia que a escrita era formal. O levantamento de 3 de
    Outubro apanhou os dois, nas duas variantes.
    """

    # A tarefa do C2, com os dois tópicos de conteúdo e o de estilo.
    CONTENT = {
        "task": "Write a letter responding to the points raised.",
        "notes": [
            "say clearly which points you agree and disagree with",
            "support each opinion with an explanation or an example",
            "keep to a formal style throughout",
        ],
        "word_count": "between 300 and 350 words",
    }
    ANSWER = "I disagree with the writer. The telephone did not kill letters, as my own post shows."

    def test_the_recogniser_only_catches_the_manner_points(self):
        """Reconhece os pontos de estilo e deixa passar os de conteúdo."""
        assert module._is_a_manner_note("keep to a formal style throughout")
        assert module._is_a_manner_note("choose a style, formal or informal, and keep to it")
        assert not module._is_a_manner_note("say clearly which points you agree and disagree with")
        assert not module._is_a_manner_note("support each opinion with an explanation or an example")
        assert not module._is_a_manner_note("your name")
        assert not module._is_a_manner_note("")

    def test_a_manner_point_never_goes_to_the_model_as_a_topic(self, monkeypatch):
        """O ponto de estilo não entra na lista de tópicos do pedido."""
        calls = _install(monkeypatch, """{
          "topics": [
            {"topic": "say clearly which points you agree and disagree with", "covered": true,
             "quote": "I disagree with the writer"}
          ],
          "criteria": [
            {"name": "content", "met": true, "comment": "Both sides are there."},
            {"name": "communicative_achievement", "met": true, "comment": "The writing is formal."},
            {"name": "organisation", "met": true, "comment": "Well ordered."},
            {"name": "language", "met": true, "comment": "Accurate."}
          ],
          "improvements": [],
          "strength": {"quote": "I disagree with the writer", "comment": "Clear position."}
        }""")

        writing_feedback(level="C2", content=self.CONTENT, answer=self.ANSWER)

        prompt = calls[0]["messages"][0]["content"]
        assert "- say clearly which points you agree and disagree with" in prompt
        assert "keep to a formal style throughout" not in prompt.split("LEARNER'S TEXT:")[0]

    def test_a_manner_point_stays_in_the_list_with_no_verdict(self, monkeypatch):
        """
        O ponto de estilo continua à vista, por decidir: a tarefa pediu-o, e
        quem o julga é o critério de Eficácia comunicativa.
        """
        _install(monkeypatch, """{
          "topics": [
            {"topic": "say clearly which points you agree and disagree with", "covered": true,
             "quote": "I disagree with the writer"}
          ],
          "criteria": [
            {"name": "content", "met": true, "comment": "Both sides are there."},
            {"name": "communicative_achievement", "met": true, "comment": "The writing is formal."},
            {"name": "organisation", "met": true, "comment": "Well ordered."},
            {"name": "language", "met": true, "comment": "Accurate."}
          ],
          "improvements": [],
          "strength": {"quote": "I disagree with the writer", "comment": "Clear position."}
        }""")

        result = writing_feedback(level="C2", content=self.CONTENT, answer=self.ANSWER)

        por_nota = {item["note"]: item["mentioned"] for item in result["notes"]}
        assert por_nota["keep to a formal style throughout"] is None
        assert por_nota["say clearly which points you agree and disagree with"] is True
        # A ordem da tarefa mantém-se: o aluno lê os pontos como os leu no enunciado.
        assert [item["note"] for item in result["notes"]][:3] == self.CONTENT["notes"]
        # E o critério que de facto julga o estilo continua a sair.
        assert {c["name"]: c["met"] for c in result["criteria"]}["communicative_achievement"] is True

    def test_the_two_real_tasks_are_the_only_ones_with_a_manner_point(self):
        """
        Nas fixtures reais, só o C1 e o C2 têm um ponto de estilo — e os dois
        nas duas edições. Fixa o alcance da regra.
        """
        found = []
        for level in ("A1", "A2", "B1", "B2", "C1", "C2"):
            for variant in ("uk", "us"):
                for path in sorted((LESSON / level / variant / "unit_1").glob("*/*.txt")):
                    text = path.read_text(encoding="utf-8")
                    if "TYPE: guided_writing" not in text:
                        continue
                    for line in text.splitlines():
                        if line.startswith("- ") and module._is_a_manner_note(line[2:].strip()):
                            found.append((level, variant))
        assert sorted(set(found)) == [("C1", "uk"), ("C1", "us"), ("C2", "uk"), ("C2", "us")], found
        assert len(found) == 4, found


class ProposedRewriteTests:
    """
    Uma reescrita proposta num conselho tem de ser a frase do aluno corrigida.

    O painel conferia que a citação existia no texto e aceitava o conselho tal
    como o modelo o escrevia. Numa das fotografias de 3 de Outubro, o conselho
    sobre "If I would have to choose, I'd say the threat is real but much
    slower than people imagine" propunha outra frase inteira, com outro estilo,
    quando o erro era só o `would` depois do `if`.

    Os números dos casos são os das fotografias 76 e 77 do C1.
    """

    def test_the_rewrite_comes_out_of_the_quotes(self):
        """A frase proposta extrai-se das aspas, e a plica não se confunde com o apóstrofo."""
        assert module._proposed_rewrite("Add an example.") == ""
        assert module._proposed_rewrite("should be 'If I had to choose'") == "If I had to choose"
        assert module._proposed_rewrite('should be "He doesn\'t know"') == "He doesn't know"
        assert module._proposed_rewrite("deve ser \u2018I go to school\u2019") == "I go to school"
        # Sem a guarda, o apóstrofo de "it's" fechava as aspas e sobrava "but it".
        advice = "should be 'I think the threat is real, but it's happening more slowly.'"
        assert module._proposed_rewrite(advice) == "I think the threat is real, but it's happening more slowly."

    def test_a_correction_of_the_learners_sentence_passes(self):
        """Corrigir a frase toda ou só o fim dela continua a passar."""
        assert module._rewrite_keeps_the_learners_sentence("If I would have to choose", "should be 'If I had to choose'")
        assert module._rewrite_keeps_the_learners_sentence(
            "It's true that languages have always borrowed from each other",
            "should be 'languages have always borrowed from one another'")
        assert module._rewrite_keeps_the_learners_sentence(
            "my own language has absorbed dozens of English words in the last twenty years, and nobody has borrowed anything back.",
            "should be 'my native language has absorbed dozens of English words in the last twenty years, but nothing has been borrowed back.'")

    def test_a_brand_new_sentence_is_refused(self):
        """Uma frase nova, com outro estilo, não é uma correcção."""
        assert not module._rewrite_keeps_the_learners_sentence(
            "If I would have to choose, I'd say the threat is real but much slower than people imagine",
            "should be 'I think the threat is real, but it's happening more slowly than many people expect.'")
        assert not module._rewrite_keeps_the_learners_sentence(
            "I like the city very much because it is quiet",
            "should be 'Perhaps consider relocating to a more vibrant urban environment.'")

    def test_advice_without_a_rewrite_is_left_alone(self):
        """Um conselho que não propõe frase nenhuma não tem nada a conferir."""
        assert module._rewrite_keeps_the_learners_sentence("the language is hard at first", "Add an example.")
        assert module._rewrite_keeps_the_learners_sentence("", "should be 'anything'")

    def test_the_panel_drops_the_improvement_that_replaces_the_sentence(self, monkeypatch):
        """No fluxo completo, a sugestão que troca a frase não chega ao aluno."""
        _install(monkeypatch, """{
          "topics": [],
          "criteria": [
            {"name": "content", "met": true, "comment": "Fine."},
            {"name": "communicative_achievement", "met": true, "comment": "Fine."},
            {"name": "organisation", "met": true, "comment": "Fine."},
            {"name": "language", "met": true, "comment": "Fine."}
          ],
          "improvements": [
            {"quote": "the language is hard at first", "advice": "should be 'the language is hard at the start'"},
            {"quote": "You miss your family and friends", "advice": "should be 'Relocation entails a profound separation from loved ones.'"}
          ],
          "strength": {"quote": "living abroad is good for your career", "comment": "Clear."}
        }""")

        result = writing_feedback(level="B1", content=CONTENT, answer=ANSWER)

        assert [i["quote"] for i in result["improvements"]] == ["the language is hard at first"]
