"""
tests/selectors/test_practice_suggestions.py

Testes das regras do "Suggested for you" (selectors/practice/suggestions.py:
build_suggestions), sem BD: rever com outro exercício do mesmo tema, o mesmo só
3 dias depois, custou-te na lição, material guardado, novos pelos skills mais
fracos, depois os skills sem tentativas, skills diferentes e limite, a área do
relatório do step a escolher o exercício e as tentativas não corrigíveis fora
da conta do skill fraco.
"""
from datetime import datetime, timedelta, timezone

from api.selectors.practice.suggestions import (
    SUGGESTION_LIMIT,
    SUGGESTION_SKILLS,
    build_suggestions,
)

# O instante fixo a que todas as datas dos testes se referem.
NOW = datetime(2026, 9, 17, 12, 0, tzinfo=timezone.utc)


def _c(exercise_id, skill, topic):
    """Um exercício candidato do banco, com identificador, skill e tema."""
    return {"id": exercise_id, "skill": skill, "unit_code": "B1_U1", "topic": topic}


def _a(exercise_id, skill, score, max_score, days_ago):
    """Uma tentativa no banco, com a pontuação e a data relativa a `NOW`."""
    return {"exercise_id": exercise_id, "skill": skill, "score": score, "max_score": max_score,
            "created_at": NOW - timedelta(days=days_ago)}


def _build(candidates, attempts, limit=3):
    """As sugestões para os candidatos e as tentativas dados, ao instante `NOW`."""
    return build_suggestions(candidates=candidates, attempts=attempts, now=NOW, limit=limit)


class BuildSuggestionsTests:
    """As regras de ordenação e de escolha das sugestões a partir do banco e das tentativas."""
    def test_rever_sugere_outro_exercicio_do_mesmo_tema_ainda_nao_feito(self):
        """Um exercício mal feito sugere outro do mesmo tema, com o motivo `low_score`."""
        candidates = [_c(1, "grammar", "Question forms"), _c(2, "grammar", "Question forms")]
        result = _build(candidates, [_a(1, "grammar", 3, 7, 0)])
        assert result[0]["kind"] == "review" and result[0]["exercise_id"] == 2
        assert result[0]["reason"] == {"code": "low_score", "score": 3, "max_score": 7, "topic": "Question forms"}

    def test_sem_alternativa_o_mesmo_so_tres_dias_depois(self):
        """Sem outro exercício do mesmo tema, o próprio só volta a ser sugerido três dias depois."""
        candidates = [_c(1, "grammar", "Question forms")]
        assert _build(candidates, [_a(1, "grammar", 3, 7, 1)]) == []
        result = _build(candidates, [_a(1, "grammar", 3, 7, 3)])
        assert result[0]["exercise_id"] == 1 and result[0]["kind"] == "review"

    def test_pior_resultado_e_mais_antigo_primeiro_e_so_a_ultima_tentativa_conta(self):
        """
        A ordem segue o pior resultado e, em empate, o mais antigo; de cada exercício só conta a
        última tentativa.
        """
        candidates = [_c(1, "grammar", "A"), _c(2, "reading", "B"), _c(3, "listening", "C")]
        attempts = [_a(1, "grammar", 1, 7, 10), _a(1, "grammar", 7, 7, 5),
                    _a(2, "reading", 2, 4, 9), _a(3, "listening", 2, 4, 12)]
        result = _build(candidates, attempts)
        assert [s["exercise_id"] for s in result] == [3, 2]

    def test_novos_pelos_skills_fracos_depois_os_sem_tentativas(self):
        """
        Os exercícios novos saem primeiro pelos skills mais fracos e depois pelos skills sem
        tentativas, pela ordem dos candidatos.
        """
        candidates = [_c(1, "grammar", "A"), _c(2, "grammar", "A2"), _c(3, "vocabulary", "V"),
                      _c(4, "speaking", "S"), _c(5, "reading", "R"), _c(6, "reading", "R2")]
        attempts = [_a(1, "grammar", 7, 7, 1), _a(5, "reading", 1, 4, 1)]
        result = _build(candidates, attempts, limit=3)
        # reading 1/4 (fraco) → o 6 (R2, outro tema); o 5 com erros há 1 dia, sem alternativa do mesmo
        # tema, fica de fora da revisão; novos: reading (fraco), depois os skills sem tentativas pela
        # ordem dos candidatos (vocabulary, speaking); grammar, bem feito, fica para o fim.
        assert [(s["skill"], s["reason"]["code"]) for s in result] == [
            ("reading", "weak_skill"), ("vocabulary", "not_started_skill"), ("speaking", "not_started_skill"),
        ]
        assert result[0]["exercise_id"] == 6 and result[0]["reason"]["score"] == 1

    def test_skills_diferentes_primeiro_e_depois_completa_ate_ao_limite(self):
        """
        Esgotados os skills diferentes, a lista completa-se com exercícios novos do mesmo skill.
        """
        candidates = [_c(1, "grammar", "A"), _c(2, "grammar", "A"), _c(3, "grammar", "B")]
        attempts = [_a(1, "grammar", 2, 7, 0)]
        result = _build(candidates, attempts, limit=3)
        assert [(s["kind"], s["exercise_id"]) for s in result] == [("review", 2), ("new", 3)]

    def test_sem_candidatos_nao_ha_sugestoes(self):
        """Sem candidatos no banco não há sugestões."""
        assert _build([], [_a(1, "grammar", 1, 7, 9)]) == []

    def test_skill_bem_feito_no_banco_e_o_menos_praticado(self):
        """Um skill sem erros dá o motivo `less_practised`."""
        candidates = [_c(1, "grammar", "A"), _c(2, "grammar", "B")]
        result = _build(candidates, [_a(1, "grammar", 7, 7, 1)])
        assert result[0]["reason"] == {"code": "less_practised"}


def _cu(exercise_id, skill, unit_code, topic="t"):
    """Um exercício candidato com o código e o título da unidade."""
    return {"id": exercise_id, "skill": skill, "unit_code": unit_code, "unit_title": f"Unit {unit_code[-1]}",
            "topic": topic}


def _l(step, skill, unit_code, score, max_score, days_ago):
    """Uma tentativa feita dentro de uma lição, com o step, a pontuação e a data."""
    return {"step": step, "skill": skill, "unit_code": unit_code, "score": score, "max_score": max_score,
            "created_at": NOW - timedelta(days=days_ago)}


class LessonAndSavedTests:
    """As sugestões vindas dos erros da lição e do material guardado."""
    def test_licao_com_erros_sugere_exercicio_do_mesmo_skill_e_unidade(self):
        """
        Erros num step sugerem um exercício do mesmo skill e unidade, com o motivo `lesson_miss`,
        a pontuação somada e o título da unidade.
        """
        candidates = [_cu(1, "grammar", "B1_U2"), _cu(2, "grammar", "B1_U1")]
        lesson = [_l("grammar_in_context", "grammar", "B1_U1", 3, 5, 1), _l("grammar_in_context", "grammar", "B1_U1", 4, 4, 1)]
        result = build_suggestions(candidates=candidates, attempts=[], now=NOW, lesson_attempts=lesson)
        assert result[0]["exercise_id"] == 2
        assert result[0]["reason"] == {"code": "lesson_miss", "score": 7, "max_score": 9, "step": "grammar_in_context"}
        assert result[0]["unit_title"] == "Unit 1"

    def test_licao_sem_erros_nao_sugere(self):
        """Um step sem erros não dá o motivo `lesson_miss`."""
        candidates = [_cu(2, "grammar", "B1_U1")]
        lesson = [_l("grammar_in_context", "grammar", "B1_U1", 4, 4, 1)]
        result = build_suggestions(candidates=candidates, attempts=[], now=NOW, lesson_attempts=lesson)
        assert all(r["reason"]["code"] != "lesson_miss" for r in result)

    def test_exercicio_do_banco_depois_da_licao_apaga_o_motivo(self):
        """Um exercício do banco feito depois da lição retira o motivo `lesson_miss`."""
        candidates = [_cu(2, "grammar", "B1_U1"), _cu(3, "grammar", "B1_U1")]
        lesson = [_l("grammar_in_context", "grammar", "B1_U1", 1, 5, 3)]
        attempts = [_a(2, "grammar", 4, 4, 1)]
        result = build_suggestions(candidates=candidates, attempts=attempts, now=NOW, lesson_attempts=lesson)
        assert all(r["reason"]["code"] != "lesson_miss" for r in result)

    def test_material_guardado_vem_depois_da_licao_e_antes_dos_novos(self):
        """A ordem dos motivos é `lesson_miss`, depois `saved_material`, depois os novos."""
        candidates = [_cu(1, "grammar", "B1_U1"), _cu(2, "vocabulary", "B1_U1"), _cu(3, "reading", "B1_U1")]
        lesson = [_l("grammar_in_context", "grammar", "B1_U1", 2, 5, 2)]
        saved = [{"skill": "vocabulary", "unit_code": "B1_U1", "created_at": NOW - timedelta(days=1)}]
        result = build_suggestions(candidates=candidates, attempts=[], now=NOW, lesson_attempts=lesson, saved=saved)
        assert [r["reason"]["code"] for r in result] == ["lesson_miss", "saved_material", "not_started_skill"]

    def test_material_guardado_respondido_depois_nao_volta(self):
        """Material guardado já praticado depois de guardado não volta a ser sugerido."""
        candidates = [_cu(1, "vocabulary", "B1_U1"), _cu(2, "vocabulary", "B1_U1")]
        saved = [{"skill": "vocabulary", "unit_code": "B1_U1", "created_at": NOW - timedelta(days=3)}]
        attempts = [_a(1, "vocabulary", 4, 4, 1)]
        result = build_suggestions(candidates=candidates, attempts=attempts, now=NOW, saved=saved)
        assert all(r["reason"]["code"] != "saved_material" for r in result)

    def test_a_area_a_trabalhar_escolhe_o_exercicio_da_unidade(self):
        """
        Com áreas a trabalhar no relatório do step, sai o exercício da unidade que
        trata uma delas, e não o primeiro da unidade.
        """
        candidates = [_cu(1, "grammar", "B1_U1", topic="Question forms"),
                      _cu(2, "grammar", "B1_U1", topic="*be*: questions and short answers")]
        lesson = [_l("grammar_in_context", "grammar", "B1_U1", 2, 5, 1)]
        result = build_suggestions(
            candidates=candidates, attempts=[], now=NOW, lesson_attempts=lesson,
            weak_areas={("B1_U1", "grammar_in_context"): ["be: Questions and short answers"]},
        )
        assert result[0]["exercise_id"] == 2 and result[0]["reason"]["code"] == "lesson_miss"

    def test_uma_seccao_da_ficha_casa_com_o_tema_do_banco(self):
        """
        Uma ficha parte um tema em secções e põe a divisão depois de um
        travessão; o banco nomeia o tema inteiro. A secção casa com o tema.
        """
        candidates = [_cu(1, "grammar", "B1_U1", topic="Adverbs"),
                      _cu(2, "grammar", "B1_U1", topic="*be*: I / you / we")]
        lesson = [_l("grammar_in_context", "grammar", "B1_U1", 2, 5, 1)]
        result = build_suggestions(
            candidates=candidates, attempts=[], now=NOW, lesson_attempts=lesson,
            weak_areas={("B1_U1", "grammar_in_context"): ["*be*: I / you / we — negative"]},
        )
        assert result[0]["exercise_id"] == 2 and result[0]["reason"]["code"] == "lesson_miss"

    def test_um_nome_de_area_diferente_continua_sem_par(self):
        """
        A comparação continua exacta: um título que diga o mesmo noutras
        palavras não casa, e é decisão de conteúdo e não de código.
        """
        candidates = [_cu(1, "grammar", "B1_U1", topic="Adverbs"),
                      _cu(2, "grammar", "B1_U1", topic="Meeting and greeting new people")]
        lesson = [_l("grammar_in_context", "grammar", "B1_U1", 2, 5, 1)]
        result = build_suggestions(
            candidates=candidates, attempts=[], now=NOW, lesson_attempts=lesson,
            weak_areas={("B1_U1", "grammar_in_context"): ["Meeting new people"]},
        )
        # Sem par pela área, a escolha volta a ser a de sempre: o primeiro da unidade.
        assert result[0]["exercise_id"] == 1 and result[0]["reason"]["code"] == "lesson_miss"

    def test_sem_area_conhecida_sai_o_primeiro_da_unidade(self):
        """Sem relatório com áreas, a escolha é a de sempre: o primeiro da unidade."""
        candidates = [_cu(1, "grammar", "B1_U1", topic="Question forms"),
                      _cu(2, "grammar", "B1_U1", topic="Adverbs")]
        lesson = [_l("grammar_in_context", "grammar", "B1_U1", 2, 5, 1)]
        result = build_suggestions(candidates=candidates, attempts=[], now=NOW, lesson_attempts=lesson)
        assert result[0]["exercise_id"] == 1

    def test_unidade_esgotada_vai_buscar_a_area_a_outra_unidade(self):
        """
        Sem exercícios por fazer na unidade do step, a área a trabalhar vai buscar um
        exercício do mesmo skill noutra unidade desbloqueada.
        """
        candidates = [_cu(1, "grammar", "B1_U2", topic="Adverbs"),
                      _cu(2, "grammar", "B1_U2", topic="Question forms")]
        lesson = [_l("grammar_in_context", "grammar", "B1_U1", 2, 5, 1)]
        result = build_suggestions(
            candidates=candidates, attempts=[], now=NOW, lesson_attempts=lesson,
            weak_areas={("B1_U1", "grammar_in_context"): ["Question forms"]},
        )
        assert result[0]["exercise_id"] == 2 and result[0]["reason"]["code"] == "lesson_miss"

    def test_area_sem_exercicio_no_banco_nao_inventa_sugestao(self):
        """Uma área sem exercício nenhum no banco não produz uma sugestão de outra unidade."""
        candidates = [_cu(1, "grammar", "B1_U2", topic="Adverbs")]
        lesson = [_l("grammar_in_context", "grammar", "B1_U1", 2, 5, 1)]
        result = build_suggestions(
            candidates=candidates, attempts=[], now=NOW, lesson_attempts=lesson,
            weak_areas={("B1_U1", "grammar_in_context"): ["Question forms"]},
        )
        assert all(r["reason"]["code"] != "lesson_miss" for r in result)

    def test_tentativa_de_exercicio_nao_corrigivel_nao_faz_o_skill_fraco(self):
        """
        A tentativa de um exercício fora dos candidatos (um spoken_roleplay, um
        guided_writing) não entra na média que decide o skill fraco.
        """
        candidates = [_cu(1, "speaking", "B1_U1"), _cu(2, "grammar", "B1_U1")]
        # O 99 não é candidato: 1 fase feita em 3 não pode fazer o speaking fraco.
        attempts = [_a(99, "speaking", 1, 3, 1)]
        result = build_suggestions(candidates=candidates, attempts=attempts, now=NOW)
        assert {r["skill"]: r["reason"]["code"] for r in result} == {
            "speaking": "not_started_skill", "grammar": "not_started_skill",
        }

    def test_tentativas_da_licao_nao_contam_para_o_skill_fraco(self):
        """As tentativas dentro da lição não fazem um skill contar como praticado no banco."""
        candidates = [_cu(1, "grammar", "B1_U1")]
        lesson = [_l("grammar_in_context", "grammar", "B1_U1", 5, 5, 1)]
        result = build_suggestions(candidates=candidates, attempts=[], now=NOW, lesson_attempts=lesson)
        assert result[0]["reason"] == {"code": "not_started_skill"}


class OneSlotPerSkillTests:
    """
    O cartão tem um lugar por skill: tantos lugares quantos os cinco skills, e
    no máximo uma sugestão de cada um.
    """

    # Os cinco skills que o cartão pode sugerir.
    ALL_SKILLS = ("vocabulary", "grammar", "reading", "listening", "speaking")

    def _one_of_each(self):
        """Um candidato de cada um dos cinco skills."""
        return [_c(index, skill, f"{skill} topic") for index, skill in enumerate(self.ALL_SKILLS, start=1)]

    def test_the_limit_is_one_slot_per_skill(self):
        """O limite por omissão é igual ao número de skills sugeríveis: cinco."""
        assert SUGGESTION_LIMIT == len(SUGGESTION_SKILLS) == 5

    def test_every_skill_gets_a_place_when_there_is_one_for_each(self):
        """Com um candidato por skill, saem os cinco skills."""
        result = build_suggestions(candidates=self._one_of_each(), attempts=[], now=NOW)
        assert [s["skill"] for s in result] == list(self.ALL_SKILLS)

    def test_reading_and_listening_no_longer_fall_off_the_end(self):
        # Duas revisões (vocabulary e grammar) ocupam lugares próprios e não tiram o lugar aos
        # outros três skills.
        """
        Com duas revisões pendentes, a leitura, a compreensão oral e a fala continuam a sair, sem
        skills repetidos.
        """
        candidates = self._one_of_each() + [_c(10, "vocabulary", "vocabulary topic"),
                                            _c(11, "grammar", "grammar topic")]
        attempts = [_a(1, "vocabulary", 1, 10, 5), _a(2, "grammar", 2, 10, 4)]
        skills = [s["skill"] for s in build_suggestions(candidates=candidates, attempts=attempts, now=NOW)]
        assert "reading" in skills and "listening" in skills and "speaking" in skills
        assert len(skills) == len(set(skills)) == 5

    def test_with_only_one_skill_available_the_page_shows_one_suggestion(self):
        # Um lugar por skill é mesmo por skill: com só gramática no banco, a página mostra uma
        # sugestão, não cinco de gramática.
        """Com candidatos de um só skill, sai uma única sugestão."""
        candidates = [_c(1, "grammar", "a"), _c(2, "grammar", "b")]
        result = build_suggestions(candidates=candidates, attempts=[], now=NOW)
        assert [s["skill"] for s in result] == ["grammar"]

    def test_an_explicit_limit_still_wins(self):
        """Um limite dado explicitamente manda sobre o limite por omissão."""
        result = build_suggestions(candidates=self._one_of_each(), attempts=[], now=NOW, limit=2)
        assert len(result) == 2
