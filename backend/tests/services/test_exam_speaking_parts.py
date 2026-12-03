"""
tests/services/test_exam_speaking_parts.py

As partes do Speaking que o prompt da avaliação nomeia
(services/ai/engines/speaking_scoring.py: SPEAKING_PARTS_BY_LEVEL), contra os
exercise_type que o importador atribui ao módulo de Speaking de cada nível
(management/commands/load_exam_exercises.py).

Porque é que isto precisa de um teste. A lista de nomes não é documentação:
entra no prompt da avaliação holística e no descritor de GLOBAL ACHIEVEMENT
({n_parts} e {parts_list}). Uma linha errada faz o modelo julgar uma prova que o
candidato não fez — e como a contagem de partes continua certa, a nota máxima
não muda e nada falha. Foi o que aconteceu com o B1, que dizia *Long Turn* e
*Collaborative Task* onde as fixtures têm a descrição de duas pessoas e a tarefa
conjunta com imagens.

Sem base de dados: as duas tabelas são constantes.
"""
from api.management.commands.load_exam_exercises import (
    DEFAULT_EXERCISE_TYPES,
    LEVEL_EXERCISE_TYPES,
    _exercise_type_for,
)
from api.services.ai.engines.speaking_scoring import (
    SPEAKING_PARTS_BY_LEVEL,
    TEXT_BASED_SPEAKING_CRITERIA_BY_LEVEL,
    max_speaking_score,
)

# Níveis do exame, pela ordem do currículo.
LEVELS = ["A1", "A2", "B1", "B2", "C1", "C2"]

# O nome que cada exercise_type de Speaking tem na lista das partes. Um tipo
# novo sem entrada aqui faz o teste das partes falhar, que é o que se quer: o
# tipo novo tem de ganhar um nome antes de chegar ao prompt.
PART_NAME_BY_TYPE = {
    "interview": "Interview",
    "picture_discussion": "Picture Discussion",
    "picture_discussion_description": "Describing Two People",
    "long_turn": "Long Turn",
    "collaborative_task": "Collaborative Task",
    "illustrated_collaborative_task": "Collaborative Task with Pictures",
}


# Quantas partes de Speaking cada nível tem de facto: duas no A1 e no A2, três
# do B1 para cima. Vem das fixtures (level_exam/<nível>/<variante>/speaking/),
# e não dos dois mapas do importador, que não a sabem: o
# DEFAULT_EXERCISE_TYPES declara três partes para todos os níveis, e o A1 e o
# A2 só sobrepõem a segunda. Resolver um exercise_type para a parte 3 do A1 não
# significa que ela exista — o importador só cria o que está no disco.
SPEAKING_PART_COUNT = {"A1": 2, "A2": 2, "B1": 3, "B2": 3, "C1": 3, "C2": 3}


def _speaking_types(level: str) -> list[str]:
    """Os exercise_type do módulo de Speaking do nível, pela ordem das partes."""
    return [
        _exercise_type_for("speaking", part, level)
        for part in range(1, SPEAKING_PART_COUNT[level] + 1)
    ]


class SpeakingPartsTests:
    """A lista de nomes das partes contra os exercise_type de cada nível."""

    def test_cada_nivel_nomeia_as_partes_que_tem(self):
        """
        Para cada nível, a lista de nomes é exactamente a dos exercise_type das
        suas partes, traduzidos por PART_NAME_BY_TYPE e pela mesma ordem.
        """
        for level in LEVELS:
            esperado = [PART_NAME_BY_TYPE[tipo] for tipo in _speaking_types(level)]
            assert SPEAKING_PARTS_BY_LEVEL[level] == esperado, level

    def test_o_b1_nao_tem_as_partes_do_b2(self):
        """
        O caso que motivou o teste, escrito à parte para falhar sozinho: o B1
        não faz o turno longo nem a tarefa conjunta de texto do B2.
        """
        assert "Long Turn" not in SPEAKING_PARTS_BY_LEVEL["B1"]
        assert "Collaborative Task" not in SPEAKING_PARTS_BY_LEVEL["B1"]
        assert SPEAKING_PARTS_BY_LEVEL["B1"] != SPEAKING_PARTS_BY_LEVEL["B2"]

    def test_o_numero_de_partes_bate_certo_com_as_fixtures(self):
        """
        Duas partes no A1 e no A2, três do B1 para cima. O número entra no
        prompt como {n_parts}.
        """
        contagens = {level: len(SPEAKING_PARTS_BY_LEVEL[level]) for level in LEVELS}
        assert contagens == SPEAKING_PART_COUNT

    def test_todos_os_tipos_de_speaking_tem_nome(self):
        """
        Nenhum exercise_type de Speaking dos dois mapas do importador fica sem
        entrada em PART_NAME_BY_TYPE: um tipo novo tem de ganhar um nome antes
        de chegar ao prompt.
        """
        usados = set(DEFAULT_EXERCISE_TYPES["speaking"].values())
        for modules in LEVEL_EXERCISE_TYPES.values():
            usados |= set(modules.get("speaking", {}).values())
        assert usados <= set(PART_NAME_BY_TYPE)

    def test_a_nota_maxima_nao_depende_dos_nomes(self):
        """
        A nota máxima vem do número de critérios, não das partes: o B1 e o B2
        têm as mesmas três partes de nomes diferentes e o mesmo máximo, e o C1
        tem as partes do B2 com mais um critério. 20 no A1/A2, 25 no B1/B2, 30
        no C1/C2.
        """
        assert [max_speaking_score(level) for level in LEVELS] == [20, 20, 25, 25, 30, 30]


class SpeakingCriteriaTests:
    """Os critérios de cada nível contra os do exame da Cambridge correspondente."""

    # Os critérios de texto que cada exame da Cambridge usa, sem o
    # Pronunciation, que aqui é avaliado à parte sobre o áudio. O A1 segue o
    # A2 Key, que é o exame mais baixo da suite geral.
    #
    # A2 Key: Grammar and Vocabulary, Interactive Communication, Global
    # Achievement. B1 Preliminary e B2 First acrescentam Discourse Management e
    # mantêm a gramática e o vocabulário num critério só. C1 Advanced e C2
    # Proficiency separam-no em Grammatical Resource e Lexical Resource.
    CAMBRIDGE_TEXT_CRITERIA = {
        "A1": {"grammar_and_vocabulary", "interactive_communication", "global_achievement"},
        "A2": {"grammar_and_vocabulary", "interactive_communication", "global_achievement"},
        "B1": {"grammar_and_vocabulary", "discourse_management",
               "interactive_communication", "global_achievement"},
        "B2": {"grammar_and_vocabulary", "discourse_management",
               "interactive_communication", "global_achievement"},
        "C1": {"grammatical_resource", "lexical_resource", "discourse_management",
               "interactive_communication", "global_achievement"},
        "C2": {"grammatical_resource", "lexical_resource", "discourse_management",
               "interactive_communication", "global_achievement"},
    }

    def test_cada_nivel_usa_os_criterios_do_exame_que_lhe_corresponde(self):
        """
        Os critérios entram no prompt e decidem o máximo do módulo. Um nível com
        os critérios do exame errado avalia o candidato por um perfil que não é
        o da prova que fez.
        """
        for level in LEVELS:
            assert (
                set(TEXT_BASED_SPEAKING_CRITERIA_BY_LEVEL[level])
                == self.CAMBRIDGE_TEXT_CRITERIA[level]
            ), level

    def test_a_gramatica_e_o_vocabulario_so_se_separam_do_c1_para_cima(self):
        """
        O caso que motivou o teste, escrito à parte para falhar sozinho: o B2
        First avalia a gramática e o vocabulário num critério só.
        """
        for level in ("A1", "A2", "B1", "B2"):
            criterios = TEXT_BASED_SPEAKING_CRITERIA_BY_LEVEL[level]
            assert "grammar_and_vocabulary" in criterios, level
            assert "grammatical_resource" not in criterios, level
            assert "lexical_resource" not in criterios, level

        for level in ("C1", "C2"):
            criterios = TEXT_BASED_SPEAKING_CRITERIA_BY_LEVEL[level]
            assert "grammar_and_vocabulary" not in criterios, level
            assert {"grammatical_resource", "lexical_resource"} <= set(criterios), level
