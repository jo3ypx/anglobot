"""
tests/selectors/test_practice_bank_content.py

Testes de api/selectors/practice/practice_bank.py, sem BD (modelos substituídos
por objectos de teste):
- content_for_learner e practice_bank_next não devolvem respostas, pistas,
  definições nem explicações das opções erradas;
- a rotação escolhe primeiro um exercício nunca concluído e, esgotado o banco, o
  exercício cuja última conclusão é a mais antiga. Concluir é levar até ao fim
  (PracticeCompletion), e não responder: um exercício corrigido e abandonado
  continua a contar como por fazer.
"""
from datetime import datetime
from types import SimpleNamespace

from api.selectors.practice import practice_bank
from api.selectors.practice.practice_bank import content_for_learner

# Conteúdo de um exercício de escolha múltipla com tudo o que o aluno não pode ver:
# resposta, pista, explicações das opções erradas e definições.
CONTENT = {
    "topic": "Common adjectives",
    "instructions": "Choose the correct word to complete the sentence.",
    "questions": [
        {
            "number": 1,
            "stem": "The new building opposite the university is [[1]]. I hate it!",
            "options": {"A": "rude", "B": "ugly", "C": "all right"},
            "answer": "B",
            "clue": "\"I hate it!\" shows a negative opinion about how the building looks.",
        },
    ],
    "glosses": {"rude": "not polite", "ugly": "not nice to look at", "all right": "OK"},
}


class ContentForLearnerTests:
    """O que `content_for_learner` esconde e o que mantém, formato a formato."""
    def test_retira_respostas_pistas_definicoes_e_explicacoes(self):
        """
        O conteúdo para o aluno sai sem definições, respostas, pistas e explicações de opção errada.
        """
        visible = content_for_learner(CONTENT)
        assert "glosses" not in visible
        assert "answer" not in visible["questions"][0]
        assert "clue" not in visible["questions"][0]

    def test_mantem_o_que_o_aluno_precisa(self):
        """O tema, o enunciado, os enunciados das perguntas e as opções ficam."""
        visible = content_for_learner(CONTENT)
        assert visible["topic"] == "Common adjectives"
        assert visible["instructions"] == CONTENT["instructions"]
        assert visible["questions"][0]["stem"] == CONTENT["questions"][0]["stem"]
        assert visible["questions"][0]["options"] == CONTENT["questions"][0]["options"]

    def test_nao_altera_o_original(self):
        """O conteúdo original fica intacto."""
        content_for_learner(CONTENT)
        assert CONTENT["questions"][0]["answer"] == "B"
        assert "glosses" in CONTENT

    def test_listening_esconde_a_transcricao_e_mantem_audio_e_exemplos(self):
        """
        A transcrição sai, o áudio e o exemplo resolvido da parte ficam, e o original não é alterado.
        """
        content = {
            "topic": "Making friends",
            "instructions": "Play the podcast, then answer the questions. You can play it twice.",
            "audio": {"file": "listening_01.mp3", "plays_allowed": 2},
            "transcript": [{"speaker": "OLLIE", "text": "I joined the university walking club."}],
            "parts": [{"instructions": "Select the ending.", "example": {"stem": "Sophia …", "options": {"A": "x", "B": "y"}, "answer": "B"}}],
            "questions": [{"number": 1, "part": 0, "stem": "Ollie …", "options": {"A": "x", "B": "y"},
                           "answer": "A", "clue": "\"walking club\""}],
        }
        visible = content_for_learner(content)
        assert "transcript" not in visible
        assert visible["audio"] == {"file": "listening_01.mp3", "plays_allowed": 2}
        assert visible["parts"][0]["example"]["answer"] == "B"
        assert "answer" not in visible["questions"][0] and "clue" not in visible["questions"][0]
        assert "transcript" in content

    def test_mantem_o_exemplo_resolvido_da_escolha_multipla(self):
        """O exemplo mantém a sua resposta, ao contrário das perguntas."""
        content = {**CONTENT, "example": {"stem": "It is [[0]].", "options": {"A": "ugly", "B": "rude"}, "answer": "A"}}
        visible = content_for_learner(content)
        assert visible["example"] == {"stem": "It is [[0]].", "options": {"A": "ugly", "B": "rude"}, "answer": "A"}
        assert "answer" not in visible["questions"][0]

    def test_ordenar_palavras_mantem_blocos_e_exemplo_e_retira_respostas(self):
        """
        Na ordenação de palavras ficam os blocos e a pontuação, sai a resposta de cada pergunta e
        fica a do exemplo.
        """
        content = {
            "topic": "Question forms",
            "instructions": "Select the words in the correct order to make each question.",
            "example": {"words": ["you", "are"], "punctuation": "?", "answer": "Are you?"},
            "questions": [{
                "number": 1, "words": ["he", "does", "work"], "punctuation": "?",
                "answer": "Does he work?", "clue": "does comes before the subject.",
            }],
        }
        visible = content_for_learner(content)
        assert visible["example"]["answer"] == "Are you?"
        assert visible["questions"] == [{"number": 1, "words": ["he", "does", "work"], "punctuation": "?"}]

    def test_leitura_mantem_email_partes_e_opcoes_e_retira_respostas(self):
        """
        Na leitura ficam o texto de apoio, as partes e as opções, e saem as respostas e as pistas.
        """
        content = {
            "topic": "I'm sending you some photos",
            "instructions": "Read Nandeep's email to Hannah, then answer the questions.",
            "source": {"type": "email", "from": "Nandeep", "to": "Hannah", "text": "Hi Hannah,\n\nNandeep"},
            "parts": ["Select True or False for each sentence."],
            "questions": [{
                "number": 1, "part": 0, "stem": "It's cold in Delhi.", "options": {"A": "True", "B": "False"},
                "answer": "B", "clue": "It's really hot here.",
            }],
        }
        visible = content_for_learner(content)
        assert visible["source"] == content["source"]
        assert visible["parts"] == content["parts"]
        assert visible["questions"] == [{"number": 1, "part": 0, "stem": "It's cold in Delhi.", "options": {"A": "True", "B": "False"}}]

    def test_escrita_guiada_mantem_texto_tarefa_e_topicos_e_retira_o_texto_modelo(self):
        """
        Na escrita guiada sai só a resposta modelo; tudo o resto fica e o original não é alterado.
        """
        content = {
            "topic": "Working abroad",
            "instructions": "Read the article, then write your paragraph.",
            "source": {
                "type": "article", "title": "Working abroad: is it for you?",
                "sections": [{"heading": None, "text": "Lots of people work abroad."}],
            },
            "task": "Write a paragraph about living abroad. Think about:",
            "notes": ["family and friends"],
            "possible_answer": "Working abroad has advantages.",
        }
        visible = content_for_learner(content)
        assert "possible_answer" not in visible
        assert visible == {key: value for key, value in content.items() if key != "possible_answer"}
        # O original não é alterado: o feedback da reescrita lê a resposta modelo da base de
        # dados.
        assert content["possible_answer"] == "Working abroad has advantages."

    def test_dialogo_com_escolha_mantem_texto_opcoes_e_exemplo_e_retira_respostas(self):
        """No diálogo com escolha ficam as falas, as opções e o exemplo, e saem as respostas."""
        content = {
            "topic": "Greeting people; Ending conversations",
            "instructions": "Select the words that complete the conversation.",
            "lines": [{"speaker": "SAM", "text": "Hi! [[0]] time no see! [[1]] lovely surprise!"}],
            "example": {"options": {"A": "Much", "B": "Long"}, "answer": "B"},
            "questions": [{
                "number": 1, "options": {"A": "What a", "B": "How"}, "answer": "A",
                "clue": "An adjective and a singular noun.",
            }],
        }
        visible = content_for_learner(content)
        assert visible["lines"] == content["lines"]
        assert visible["example"] == content["example"]
        assert visible["questions"] == [{"number": 1, "options": {"A": "What a", "B": "How"}}]

    def test_forma_do_verbo_mantem_texto_verbos_e_exemplo_e_retira_respostas(self):
        """
        Na forma do verbo ficam as falas, o verbo de cada pergunta e o exemplo, e saem as respostas,
        as alternativas e as pistas.
        """
        content = {
            "topic": "Present simple and present continuous",
            "instructions": "Select each gap and type the correct form of the verb in brackets.",
            "lines": [{"speaker": "MEGAN", "text": "What [[0]] (Andrea, do)? She [[1]] (buy) postcards."}],
            "example": {"verb": "Andrea, do", "answer": "'s Andrea doing"},
            "questions": [{
                "number": 1, "verb": "buy", "answer": "'s buying", "accepted": ["is buying"],
                "clue": "The question asks about an action in progress now.",
            }],
        }
        visible = content_for_learner(content)
        assert visible["lines"] == content["lines"]
        assert visible["example"] == {"verb": "Andrea, do", "answer": "'s Andrea doing"}
        assert visible["questions"] == [{"number": 1, "verb": "buy"}]

    def test_colocar_palavra_retira_resposta_alternativas_e_pista(self):
        """
        Ao colocar a palavra ficam a frase e a palavra, e saem a resposta, as alternativas e a pista.
        """
        content = {
            "topic": "Adverbs",
            "instructions": "Select the place in each sentence where the adverb goes.",
            "example": None,
            "questions": [{
                "number": 1, "sentence": "We go to school.", "word": "usually",
                "answer": "We usually go to school.", "accepted": ["Usually we go to school."],
                "clue": "Frequency adverbs go before the main verb.",
            }],
        }
        visible = content_for_learner(content)
        assert visible["questions"] == [{"number": 1, "sentence": "We go to school.", "word": "usually"}]

    def test_caixa_de_palavras_mantem_caixa_exemplo_e_dialogo(self):
        """
        Na caixa de palavras ficam a caixa, o exemplo e o diálogo da pergunta, e saem as definições
        e as respostas.
        """
        content = {
            "topic": "Common adjectives",
            "instructions": "Complete the sentences with the adjectives in the box.",
            "box": ["boring", "all right"],
            "example": {"stem": "It's so [[0]].", "answer": "boring"},
            "questions": [{
                "number": 1,
                "dialogue": [{"speaker": "A", "text": "How was it?"}, {"speaker": "B", "text": "It was [[1]]."}],
                "answer": "all right",
                "clue": "OK, but not very good.",
            }],
            "glosses": {"boring": "not interesting", "all right": "OK"},
        }
        visible = content_for_learner(content)
        assert visible["box"] == ["boring", "all right"]
        assert visible["example"] == {"stem": "It's so [[0]].", "answer": "boring"}
        assert visible["questions"] == [{
            "number": 1,
            "dialogue": [{"speaker": "A", "text": "How was it?"}, {"speaker": "B", "text": "It was [[1]]."}],
        }]
        assert "glosses" not in visible

    def test_caixa_de_verbos_esconde_o_verbo_de_cada_item_e_mantem_o_do_exemplo(self):
        """
        Na caixa de verbos sai o verbo de cada item, ficam a caixa, os itens e o verbo do exemplo,
        e o original não é alterado.
        """
        content = {
            "topic": "Review of tenses",
            "instructions": "Select a sentence, then select its verb from the box.",
            "box": ["meet", "work"],
            "example": {"stem": "John [[0]] here.", "answer": "is working", "box_verb": "work"},
            "items": [{"number": 1, "gaps": [1, 2], "stem": "[[1]] you ever [[2]] anybody famous?"}],
            "questions": [
                {"number": 1, "answer": "Have", "accepted": [], "clue": "Experience up to now."},
                {"number": 2, "answer": "met", "accepted": [], "clue": "Past participle."},
            ],
            "item_verbs": {"1": "meet"},
        }
        visible = content_for_learner(content)
        assert "item_verbs" not in visible
        assert visible["box"] == ["meet", "work"]
        assert visible["example"] == {"stem": "John [[0]] here.", "answer": "is working", "box_verb": "work"}
        assert visible["items"] == [{"number": 1, "gaps": [1, 2], "stem": "[[1]] you ever [[2]] anybody famous?"}]
        assert visible["questions"] == [{"number": 1}, {"number": 2}]
        assert content["item_verbs"] == {"1": "meet"}

    def test_conteudo_sem_perguntas_ou_invalido(self):
        """Um conteúdo só com tema perde as definições; um conteúdo nulo dá um dicionário vazio."""
        assert content_for_learner({"topic": "x", "glosses": {}}) == {"topic": "x"}
        assert content_for_learner(None) == {}


class _FakeQuery(list):
    """Consulta falsa de UserProgress e PracticeExercise: devolve sempre os objectos dados."""

    def filter(self, **kwargs):
        """Devolve a própria lista, sem filtrar."""
        return self

    def first(self):
        """O primeiro objecto da lista, ou nulo se estiver vazia."""
        return self[0] if self else None

    def select_related(self, *fields):
        """Guarda os campos pedidos e devolve a própria lista."""
        self.select_related_fields = fields
        return self

    def only(self, *fields):
        """Devolve a própria lista: o `only` do ORM não muda o que o teste vê."""
        return self


class _FakeCompletionQuery:
    """
    Consulta falsa de PracticeCompletion sobre linhas (exercise_id, created_at),
    com a semântica do ORM que a rotação usa:
    - values_list devolve as linhas pela ordenação do modelo (-created_at);
    - values(campo).annotate(nome=Max("created_at")) agrupa por esse campo e
      devolve o created_at mais recente de cada grupo.
    """

    def __init__(self, rows):
        """Guarda as linhas (exercise_id, created_at) e prepara o agrupamento."""
        self.rows = rows
        self.group_by = None
        self.annotations = None

    def filter(self, **kwargs):
        """Devolve a própria consulta, sem filtrar."""
        return self

    def order_by(self, *fields):
        """Devolve a própria consulta: a ordenação é a do modelo."""
        return self

    def values_list(self, *fields, **kwargs):
        """As linhas da mais recente para a mais antiga."""
        return sorted(self.rows, key=lambda row: row[1], reverse=True)

    def values(self, *fields):
        """Guarda o campo de agrupamento e devolve a própria consulta."""
        self.group_by = fields
        return self

    def annotate(self, **annotations):
        """Guarda as anotações pedidas e devolve a própria consulta."""
        self.annotations = annotations
        return self

    def __iter__(self):
        """Uma linha por exercício, com a data da conclusão mais recente desse grupo."""
        assert self.group_by == ("exercise_id",)
        assert self.annotations == {"last_completion": practice_bank.Max("created_at")}
        latest: dict[int, datetime] = {}
        for exercise_id, created_at in self.rows:
            if exercise_id not in latest or created_at > latest[exercise_id]:
                latest[exercise_id] = created_at
        return iter([
            {"exercise_id": key, "last_completion": value} for key, value in latest.items()
        ])


# A unidade a que todos os exercícios de teste pertencem.
UNIT = SimpleNamespace(code="B1_U1", level=SimpleNamespace(code="B1"))


def _exercise(exercise_id, content=CONTENT, fixture_name=None):
    """Um exercício de vocabulário do B1 com o identificador e o conteúdo dados."""
    name = fixture_name or f"exercise_{exercise_id}"
    return SimpleNamespace(
        id=exercise_id, unit=UNIT, variant="UK", skill="vocabulary",
        exercise_type="gap_multiple_choice", content=content,
        fixture_key=f"my_vocabulary/B1/uk/unit_1/{name}.txt",
    )


def _install(monkeypatch, *, exercises, completions, sheet_sections=()):
    """
    Substitui os modelos do selector pelas consultas falsas e devolve a dos exercícios.

    `sheet_sections` são os ids das secções da ficha da unidade; vazio quer
    dizer que a unidade não tem ficha, e aí nenhum exercício tem material de
    estudo.
    """
    progress = SimpleNamespace(completed_steps=["B1_U1:vocabulary"])
    exercise_query = _FakeQuery(exercises)
    sheets = (
        [SimpleNamespace(content={"sections": [{"id": section} for section in sheet_sections]})]
        if sheet_sections
        else []
    )
    monkeypatch.setattr(practice_bank, "ReferenceSheet", SimpleNamespace(objects=_FakeQuery(sheets)))
    monkeypatch.setattr(practice_bank, "UserProgress", SimpleNamespace(objects=_FakeQuery([progress])))
    monkeypatch.setattr(practice_bank, "PracticeExercise", SimpleNamespace(objects=exercise_query))
    monkeypatch.setattr(
        practice_bank, "PracticeCompletion", SimpleNamespace(objects=_FakeCompletionQuery(completions)),
    )
    return exercise_query


def _next_id():
    """O identificador do exercício que a rotação escolhe."""
    return practice_bank.practice_bank_next(user=object(), variant="UK", skill="vocabulary")["id"]


class PracticeBankNextTests:
    """O que `practice_bank_next` devolve e a ordem por que escolhe o exercício seguinte."""
    def test_devolve_o_exercicio_sem_respostas_pistas_nem_definicoes(self, monkeypatch):
        """
        O exercício sai com o identificador, o tipo, a unidade, o nível e a pasta de media, sem
        respostas, pistas nem definições, e sem alterar o conteúdo original.
        """
        _install(monkeypatch, exercises=[_exercise(7)], completions=[])

        result = practice_bank.practice_bank_next(user=object(), variant="UK", skill="vocabulary")

        assert result["id"] == 7 and result["exercise_type"] == "gap_multiple_choice"
        assert result["unit_code"] == "B1_U1" and result["level"] == "B1"
        assert "glosses" not in result["content"]
        assert "answer" not in result["content"]["questions"][0]
        assert "clue" not in result["content"]["questions"][0]
        assert "source" not in result
        assert result["media_folder"] == "my_vocabulary/B1/uk/unit_1"
        # Sem ficha na unidade não há material de estudo para este exercício.
        assert result["study_section"] is None
        assert CONTENT["questions"][0]["answer"] == "B"

    def test_o_material_de_estudo_e_a_seccao_do_proprio_exercicio(self, monkeypatch):
        # O nome do ficheiro é o da secção da ficha mais o número de ordem: o exercício
        # aponta a matéria dele, e não a da unidade inteira.
        """Com a secção na ficha, o exercício sai com ela em `study_section`."""
        _install(
            monkeypatch,
            exercises=[_exercise(7, fixture_name="common_adjectives_02")],
            completions=[],
            sheet_sections=["countries", "common_adjectives"],
        )

        result = practice_bank.practice_bank_next(user=object(), variant="UK", skill="vocabulary")

        assert result["study_section"] == "common_adjectives"

    def test_um_exercicio_sem_seccao_na_ficha_nao_tem_material(self, monkeypatch):
        """Um nome de ficheiro que não corresponde a secção nenhuma não inventa material."""
        _install(
            monkeypatch,
            exercises=[_exercise(7, fixture_name="nao_existe_01")],
            completions=[],
            sheet_sections=["countries"],
        )

        result = practice_bank.practice_bank_next(user=object(), variant="UK", skill="vocabulary")

        assert result["study_section"] is None

    def test_carrega_unidade_e_nivel_na_mesma_consulta(self, monkeypatch):
        """A consulta dos exercícios traz a unidade e o nível de uma só vez."""
        exercise_query = _install(monkeypatch, exercises=[_exercise(7)], completions=[])
        _next_id()
        assert exercise_query.select_related_fields == ("unit__level",)

    def test_prefere_o_primeiro_exercicio_nunca_concluido(self, monkeypatch):
        """Com exercícios por concluir, sai o primeiro deles."""
        completions = [(1, datetime(2026, 9, 1))]
        _install(monkeypatch, exercises=[_exercise(1), _exercise(2), _exercise(3)], completions=completions)
        assert _next_id() == 2

    def test_banco_esgotado_volta_ao_exercicio_praticado_ha_mais_tempo(self, monkeypatch):
        # O 1 foi concluído primeiro, mas voltou a ser feito depois; o 2 só foi feito uma vez,
        # antes disso. Sai o 2.
        """Com o banco todo concluído, sai aquele cuja última conclusão é a mais antiga."""
        completions = [
            (1, datetime(2026, 9, 1)),
            (2, datetime(2026, 9, 9)),
            (1, datetime(2026, 9, 15)),
        ]
        _install(monkeypatch, exercises=[_exercise(1), _exercise(2)], completions=completions)
        assert _next_id() == 2

    def test_um_exercicio_so_corrigido_continua_por_fazer(self, monkeypatch):
        """
        A rotação lê conclusões e não tentativas: sem conclusão nenhuma, o
        primeiro exercício volta a sair, por mais vezes que tenha sido
        respondido e corrigido.
        """
        _install(monkeypatch, exercises=[_exercise(4), _exercise(5)], completions=[])
        assert _next_id() == 4

    def test_sem_step_concluido_nao_ha_exercicio(self, monkeypatch):
        """Sem o step do skill concluído, não sai exercício nenhum."""
        _install(monkeypatch, exercises=[_exercise(7)], completions=[])
        monkeypatch.setattr(
            practice_bank, "UserProgress",
            SimpleNamespace(objects=_FakeQuery([SimpleNamespace(completed_steps=["B1_U1:reading"])])),
        )
        assert practice_bank.practice_bank_next(user=object(), variant="UK", skill="vocabulary") is None

    def test_exercicio_concreto_so_se_estiver_desbloqueado(self, monkeypatch):
        """
        Um exercício pedido pelo identificador sai sem respostas; um que não esteja desbloqueado
        não sai.
        """
        _install(monkeypatch, exercises=[_exercise(7), _exercise(8)], completions=[])
        found = practice_bank.practice_bank_next(user=object(), variant="UK", skill="vocabulary", exercise_id=8)
        assert found["id"] == 8 and "answer" not in found["content"]["questions"][0]
        assert practice_bank.practice_bank_next(user=object(), variant="UK", skill="vocabulary", exercise_id=99) is None

