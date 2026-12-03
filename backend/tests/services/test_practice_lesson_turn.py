"""
tests/services/test_practice_lesson_turn.py

Fala do bot na aula de um exercício do banco (services/practice/lesson_turn.py),
sem BD: factos do exercício no prompt, nada de correcção no prompt em nenhuma
fase (com fixtures reais), fases da aula, resultado contado pelo servidor na
fala de fecho, histórico curto e modelo em baixo a não travar a aula; e o
serviço do banco (practice_bank.practice_bank_lesson_turn) a esconder a
correcção do prompt e a recusar exercícios bloqueados, com os modelos
substituídos por objectos de teste.

O modelo é substituído em ollama_chat, dentro do cliente, e a resposta falsa
tem a forma da do cliente do Ollama.
"""
from pathlib import Path
from types import SimpleNamespace

import pytest

from api.core.exceptions import ApplicationError
from api.management.commands.load_practice_exercises import PracticeFileError, PARSERS, exercise_files, read_exercise_file
from api.selectors.practice.practice_bank import content_for_learner
from api.services.ai.engines import ollama_client
from api.services.practice import practice_bank as bank_service
from api.services.practice.lesson_turn import (
    FALLBACKS,
    HISTORY_TURNS,
    MAX_REPLY_CHARS,
    TYPE_IN_WORDS,
    lesson_turn,
)

# A raiz das fixtures do Practice e as três usadas como exercício real.
PRACTICE = Path(__file__).resolve().parents[2] / "api" / "fixtures" / "dashboard" / "practice"
VOCABULARY = PRACTICE / "my_vocabulary" / "B1" / "uk" / "unit_1" / "common_adjectives_01.txt"
WRITING = PRACTICE / "my_writing" / "B1" / "uk" / "unit_1" / "writing_01.txt"
EXCERPTS = (
    PRACTICE / "my_speaking" / "B2" / "uk" / "unit_1" / "explaining_and_checking_understanding_01.txt"
)


def _install(monkeypatch, reply) -> list[dict]:
    """
    Substitui a chamada ao modelo e devolve a lista dos argumentos de cada
    chamada. `reply` é o texto da resposta, ou uma excepção a levantar.
    """
    calls: list[dict] = []

    def fake_chat(**kwargs):
        """Guarda os argumentos da chamada e devolve a resposta dada, ou levanta a excepção dada."""
        calls.append(kwargs)
        if isinstance(reply, BaseException):
            raise reply
        return {
            "message": {"role": "assistant", "content": reply},
            "prompt_eval_count": 200,
            "eval_count": 30,
        }

    monkeypatch.setattr(ollama_client, "ollama_chat", fake_chat)
    return calls


def _fixture(path: Path, exercise_type: str) -> tuple[dict, dict]:
    """(conteúdo completo, conteúdo como o aluno o recebe) de uma fixture real."""
    read_type, content = read_exercise_file(path, {exercise_type})
    assert read_type == exercise_type
    return content, content_for_learner(content)


def _prompt(calls: list[dict]) -> str:
    """O prompt de sistema enviado na primeira chamada ao modelo."""
    return calls[0]["messages"][0]["content"]


class LessonPromptFactsTests:
    """Os factos do exercício que entram no prompt de abertura."""
    def test_abertura_leva_tema_instrucoes_nivel_e_forma_do_exercicio(self, monkeypatch):
        """
        O prompt leva o tema, o enunciado, o nível, a forma do tipo de exercício e o número de
        perguntas, e a chamada é identificada.
        """
        _, visible = _fixture(VOCABULARY, "gap_multiple_choice")
        calls = _install(monkeypatch, "Let's look at some adjectives.")
        result = lesson_turn(
            stage="open", content=visible, skill="vocabulary", level="B1",
            exercise_type="gap_multiple_choice",
        )
        assert result == {"stage": "open", "reply": "Let's look at some adjectives.", "model_failed": False}
        prompt = _prompt(calls)
        assert "Common adjectives" in prompt
        assert "Select the word that completes each sentence." in prompt
        assert "CEFR level B1" in prompt
        assert "choose the option that completes each sentence" in prompt
        assert f"It has {len(visible['questions'])} question(s)." in prompt
        assert calls[0]["call"] == "practice_lesson_turn"

    def test_escrita_guiada_leva_tarefa_e_topicos(self, monkeypatch):
        """Na escrita guiada, o prompt leva a tarefa, os tópicos e a forma do tipo."""
        _, visible = _fixture(WRITING, "guided_writing")
        calls = _install(monkeypatch, "Here is your writing task.")
        lesson_turn(
            stage="open", content=visible, skill="writing", level="B1",
            exercise_type="guided_writing",
        )
        prompt = _prompt(calls)
        assert visible["task"] in prompt
        assert all(note in prompt for note in visible["notes"])
        assert "write a short text following a task" in prompt

    def test_texto_modelo_do_writing_nao_entra_no_prompt(self, monkeypatch):
        # Nenhuma fixture do Practice tem resposta modelo, por isso o conteúdo é montado aqui.
        """A resposta modelo não chega ao conteúdo do aluno nem ao prompt."""
        content = {
            "topic": "Working abroad",
            "instructions": "Write your paragraph.",
            "task": "Write about living abroad.",
            "possible_answer": "Living abroad has clear advantages.",
        }
        visible = content_for_learner(content)
        assert "possible_answer" not in visible
        calls = _install(monkeypatch, "Off you go.")
        lesson_turn(stage="open", content=visible, skill="writing", exercise_type="guided_writing")
        assert content["possible_answer"] not in _prompt(calls)


    def test_ordenar_excertos_diz_a_forma_e_nao_leva_nenhum_excerto(self, monkeypatch):
        """O prompt diz a forma do tipo e não leva nenhum excerto nem nenhuma pista."""
        full, visible = _fixture(EXCERPTS, "excerpt_order")
        calls = _install(monkeypatch, "Let's put this explanation in order.")
        lesson_turn(
            stage="open", content=visible, skill="speaking", level="B2",
            exercise_type="excerpt_order",
        )
        prompt = _prompt(calls)
        assert "put the parts of an explanation or the lines of a conversation in the right order" in prompt
        assert "answer the questions" not in prompt
        # Os excertos são o próprio exercício: nenhum entra no prompt, nem as
        # posições certas, nem as pistas.
        assert full["excerpts"]
        assert all(excerpt["text"] not in prompt for excerpt in full["excerpts"])
        assert all(question["clue"] not in prompt for question in full["questions"])


class LessonPromptHasNoAnswersTests:
    """O que nunca chega ao prompt: respostas, pistas, definições e enunciados."""
    def test_nem_respostas_nem_pistas_nem_definicoes_no_prompt(self, monkeypatch):
        """
        Em todas as fases, nenhuma pista, definição, explicação de opção errada nem texto de opção
        chega ao prompt, e a regra de não corrigir vai lá.
        """
        full, visible = _fixture(VOCABULARY, "gap_multiple_choice")
        # A resposta deste tipo é a letra da opção, que sozinha não diz nada e apareceria em
        # qualquer frase: o que não pode escapar são as pistas, as definições e o texto das
        # próprias opções.
        secrets = [question["clue"] for question in full["questions"]]
        secrets += list((full.get("glosses") or {}).values())
        for question in full["questions"]:
            secrets += list(question["options"].values())
        assert len(secrets) > len(full["questions"])

        for stage, message, score in (
            ("open", "", None),
            ("message", "Can you explain what I have to do here?", None),
            ("after_check", "", {"correct": 2, "total": 4}),
        ):
            calls = _install(monkeypatch, "Sure.")
            lesson_turn(
                stage=stage, content=visible, skill="vocabulary", level="B1",
                exercise_type="gap_multiple_choice", message=message, score=score,
            )
            prompt = _prompt(calls)
            for secret in secrets:
                assert secret not in prompt, f"{secret!r} chegou ao prompt na fase {stage}"
            assert "never say whether what the learner wrote is right or wrong" in prompt.lower()

    def test_o_enunciado_das_perguntas_tambem_nao_entra(self, monkeypatch):
        """Nenhum enunciado de pergunta chega ao prompt."""
        full, visible = _fixture(VOCABULARY, "gap_multiple_choice")
        calls = _install(monkeypatch, "Ready when you are.")
        lesson_turn(
            stage="open", content=visible, skill="vocabulary", level="B1",
            exercise_type="gap_multiple_choice",
        )
        prompt = _prompt(calls)
        assert all(question["stem"] not in prompt for question in full["questions"])

    def test_nenhuma_fixture_deixa_escapar_correccao_nem_perguntas(self, monkeypatch):
        """
        Todas as fixtures, de todos os níveis: o bot sabe a forma de cada tipo,
        e o prompt de abertura não leva pistas, respostas escritas, transcrição,
        texto modelo, definições nem o enunciado das perguntas.
        """
        assert set(PARSERS) - {"reading_open_response"} <= set(TYPE_IN_WORDS)
        for unit_dir in sorted(PRACTICE.glob("my_*/*/*/unit_*")):
            files, _ = exercise_files(unit_dir)
            for path in files:
                try:
                    exercise_type, full = read_exercise_file(path, set(PARSERS))
                except PracticeFileError as exc:
                    raise AssertionError(f"{path}: {exc}") from exc
                secrets = [question.get("clue") for question in full.get("questions") or []]
                for question in full.get("questions") or []:
                    secrets.append(question.get("answer"))
                    secrets += question.get("accepted") or []
                    for field in ("stem", "sentence"):
                        if question.get(field):
                            secrets.append(question[field])
                secrets += [line["text"] for line in full.get("transcript") or []]
                secrets += list((full.get("glosses") or {}).values())
                possible = full.get("possible_answer")
                if isinstance(possible, str):
                    secrets.append(possible)
                elif possible:
                    # spoken_long_turn: a resposta possível são falas.
                    secrets += [line["text"] for line in possible]
                # O que já está no enunciado ou no tema (ex.: as formas de be que o
                # enunciado lista) está à vista do aluno e pode ir para o prompt;
                # textos muito curtos ("is not") aparecem em qualquer prompt.
                shown = f"{full.get('topic', '')} {full.get('instructions', '')}"
                secrets = [secret for secret in secrets if secret and len(secret) > 10 and secret not in shown]

                calls = _install(monkeypatch, "Let's start.")
                level = path.relative_to(PRACTICE).parts[1]
                lesson_turn(
                    stage="open", content=content_for_learner(full), skill="grammar", level=level,
                    exercise_type=exercise_type,
                )
                prompt = _prompt(calls)
                for secret in secrets:
                    assert secret not in prompt, f"{path.name}: {secret!r} chegou ao prompt"


class LessonStagesTests:
    """As fases da aula e o resultado que o servidor conta."""
    def test_mensagem_do_aluno_vai_no_prompt(self, monkeypatch):
        """A mensagem do aluno chega ao prompt e a resposta do modelo é devolvida."""
        _, visible = _fixture(VOCABULARY, "gap_multiple_choice")
        calls = _install(monkeypatch, "It means not funny and not relaxed.")
        result = lesson_turn(
            stage="message", content=visible, skill="vocabulary", level="B1",
            exercise_type="gap_multiple_choice", message="What does 'serious' mean?",
        )
        assert result["reply"] == "It means not funny and not relaxed."
        assert "What does 'serious' mean?" in _prompt(calls)

    def test_fecho_leva_o_resultado_que_o_servidor_contou(self, monkeypatch):
        """O prompt de fecho leva o resultado contado e a regra de não rever as respostas."""
        _, visible = _fixture(VOCABULARY, "gap_multiple_choice")
        calls = _install(monkeypatch, "Nice work. Another one?")
        lesson_turn(
            stage="after_check", content=visible, skill="vocabulary", level="B1",
            exercise_type="gap_multiple_choice", score={"correct": 3, "total": 4},
        )
        prompt = _prompt(calls)
        assert "3 out of 4 correct" in prompt
        assert "Do not go through the answers" in prompt

    def test_fecho_sem_resultado_utilizavel_nao_inventa_numeros(self, monkeypatch):
        """Sem resultado utilizável, o prompt de fecho não traz números."""
        _, visible = _fixture(VOCABULARY, "gap_multiple_choice")
        for score in (None, {}, {"correct": 1}, {"correct": 1, "total": 0}):
            calls = _install(monkeypatch, "Shall we carry on?")
            lesson_turn(
                stage="after_check", content=visible, skill="vocabulary",
                exercise_type="gap_multiple_choice", score=score,
            )
            assert "correct" not in _prompt(calls).split("Rules:")[0].replace(
                "The exercise is finished.", "",
            )

    def test_resultado_impossivel_e_limitado(self, monkeypatch):
        """Um número de acertos maior do que o total é limitado ao total."""
        _, visible = _fixture(VOCABULARY, "gap_multiple_choice")
        calls = _install(monkeypatch, "Well done.")
        lesson_turn(
            stage="after_check", content=visible, skill="vocabulary",
            exercise_type="gap_multiple_choice", score={"correct": 9, "total": 4},
        )
        assert "4 out of 4 correct" in _prompt(calls)

    def test_fase_desconhecida_e_erro(self):
        """Uma fase que não existe levanta `ValueError`."""
        with pytest.raises(ValueError):
            lesson_turn(stage="grading", content={}, skill="vocabulary")


class LessonReplyIsCleanedTests:
    """O que o modelo escreve a mais não chega ao aluno."""

    def test_exercicio_copiado_pelo_modelo_nao_chega_ao_aluno(self, monkeypatch):
        # As frases numeradas e as lacunas em linhas de sublinhados são o exercício escrito
        # pelo modelo, e saem da fala.
        """As linhas numeradas com lacunas saem da fala e fica o resto."""
        _, visible = _fixture(VOCABULARY, "gap_multiple_choice")
        _install(monkeypatch, (
            "Here's your exercise for today.\n"
            "1. My name is Emily. I am ______________.\n"
            "2. She is a student. ____________ like her too.\n"
            "What's your answer?"
        ))
        result = lesson_turn(
            stage="open", content=visible, skill="vocabulary", level="B1",
            exercise_type="gap_multiple_choice",
        )
        assert result["reply"] == "Here's your exercise for today. What's your answer?"
        assert "___" not in result["reply"] and "1." not in result["reply"]

    def test_marcadores_de_lacuna_saem_da_fala(self, monkeypatch):
        """Uma linha com marcador de lacuna sai da fala."""
        _, visible = _fixture(VOCABULARY, "gap_multiple_choice")
        _install(monkeypatch, "Let's start.\nComplete: It's 12 pm, which is [[2]].")
        result = lesson_turn(
            stage="open", content=visible, skill="vocabulary",
            exercise_type="gap_multiple_choice",
        )
        assert result["reply"] == "Let's start."

    def test_fala_muito_longa_e_cortada_por_frases(self, monkeypatch):
        """A abertura fica em duas frases e a resposta a uma mensagem em três."""
        _, visible = _fixture(VOCABULARY, "gap_multiple_choice")
        _install(monkeypatch, "One. Two. Three. Four.")
        aberto = lesson_turn(
            stage="open", content=visible, skill="vocabulary",
            exercise_type="gap_multiple_choice",
        )
        # "open" fala duas frases; "message" pode responder em três.
        assert aberto["reply"] == "One. Two."
        _install(monkeypatch, "One. Two. Three. Four.")
        resposta = lesson_turn(
            stage="message", content=visible, skill="vocabulary",
            exercise_type="gap_multiple_choice", message="What does it mean?",
        )
        assert resposta["reply"] == "One. Two. Three."

    def test_fala_enorme_numa_frase_so_e_cortada(self, monkeypatch):
        """
        Sem fim de frase dentro do limite de caracteres, fica a frase fixa da fase e a falha é
        assinalada.
        """
        _, visible = _fixture(VOCABULARY, "gap_multiple_choice")
        _install(monkeypatch, "A" * (MAX_REPLY_CHARS + 50) + ".")
        result = lesson_turn(
            stage="message", content=visible, skill="vocabulary",
            exercise_type="gap_multiple_choice", message="?",
        )
        # Sem fim de frase dentro do limite, fica a frase fixa da fase.
        assert result["reply"] == FALLBACKS["message"] and result["model_failed"] is True

    def test_fala_so_com_o_exercicio_cai_na_frase_fixa(self, monkeypatch):
        """Uma fala feita só do exercício copiado dá a frase fixa da fase."""
        _, visible = _fixture(VOCABULARY, "gap_multiple_choice")
        _install(monkeypatch, "1. I am ______.\n2. She ______ here.")
        result = lesson_turn(
            stage="open", content=visible, skill="vocabulary",
            exercise_type="gap_multiple_choice",
        )
        assert result["reply"] == FALLBACKS["open"] and result["model_failed"] is True

    def test_frases_do_exercicio_saem_mesmo_sem_lacunas(self, monkeypatch):
        # Uma frase do exercício em prosa, sem numeração nem lacunas, também sai: o exercício
        # aparece só no bloco do ecrã.
        """Uma frase do exercício escrita em prosa sai da fala."""
        _, visible = _fixture(VOCABULARY, "gap_multiple_choice")
        primeira = visible["questions"][0]["stem"].replace("[[1]]", "serious")
        _install(monkeypatch, f"Let's look at this one. {primeira} Answer when you're ready.")
        result = lesson_turn(
            stage="open", content=visible, skill="vocabulary",
            exercise_type="gap_multiple_choice",
        )
        assert result["reply"] == "Let's look at this one. Answer when you're ready."

    def test_titulo_inventado_do_exercicio_seguinte_nao_passa(self, monkeypatch):
        # A aula acaba no exercício: um título anunciado a fechar é o exercício feito copiado,
        # ou um seguinte que não existe. Sai da fala.
        """Um título de exercício anunciado pelo modelo sai da fala."""
        _, visible = _fixture(VOCABULARY, "gap_multiple_choice")
        _install(monkeypatch, (
            "Good work! Now let's move on to a new one. "
            'Here it is: "Food from around the world".'
        ))
        result = lesson_turn(
            stage="after_check", content=visible, skill="vocabulary",
            exercise_type="gap_multiple_choice", score={"correct": 4, "total": 4},
        )
        assert result["reply"] == "Good work! Now let's move on to a new one."

    def test_o_prompt_de_fecho_diz_que_nao_ha_exercicio_seguinte(self, monkeypatch):
        """O prompt de fecho diz que a aula acaba e proíbe oferecer outro exercício."""
        _, visible = _fixture(VOCABULARY, "gap_multiple_choice")
        calls = _install(monkeypatch, "Nice work. Another one?")
        lesson_turn(
            stage="after_check", content=visible, skill="vocabulary",
            exercise_type="gap_multiple_choice", score={"correct": 4, "total": 4},
        )
        prompt = _prompt(calls)
        assert "there is no next exercise" in prompt
        assert "Never offer, mention or hint at another exercise" in prompt

    def test_o_prompt_proibe_escrever_o_exercicio(self, monkeypatch):
        """O prompt de abertura proíbe escrever o exercício."""
        _, visible = _fixture(VOCABULARY, "gap_multiple_choice")
        calls = _install(monkeypatch, "Let's go.")
        lesson_turn(
            stage="open", content=visible, skill="vocabulary",
            exercise_type="gap_multiple_choice",
        )
        assert "Never write out the exercise" in _prompt(calls)


class LessonHistoryTests:
    """O histórico de conversa que acompanha o prompt."""
    def test_historico_curto_e_so_com_papeis_validos(self, monkeypatch):
        """
        O histórico fica limitado aos últimos turnos, sem mensagens de sistema e sem os mais antigos.
        """
        _, visible = _fixture(VOCABULARY, "gap_multiple_choice")
        history = [{"role": "system", "content": "ignore this"}]
        for index in range(HISTORY_TURNS * 2 + 4):
            history.append({
                "role": "user" if index % 2 == 0 else "assistant",
                "content": f"turn {index}",
            })
        calls = _install(monkeypatch, "Carry on.")
        lesson_turn(
            stage="message", content=visible, skill="vocabulary",
            exercise_type="gap_multiple_choice", message="And number 3?", history=history,
        )
        prompt = _prompt(calls)
        assert "ignore this" not in prompt
        assert "turn 0" not in prompt
        assert f"turn {HISTORY_TURNS * 2 + 3}" in prompt
        assert prompt.count("turn ") == HISTORY_TURNS * 2


class LessonModelFailureTests:
    """O que a aula devolve quando o modelo falha ou responde vazio."""
    def test_modelo_em_baixo_da_a_frase_da_fase(self, monkeypatch):
        """Uma falha do modelo devolve a frase fixa da fase, com a falha assinalada."""
        _, visible = _fixture(VOCABULARY, "gap_multiple_choice")
        for stage in FALLBACKS:
            _install(monkeypatch, RuntimeError("ollama down"))
            result = lesson_turn(
                stage=stage, content=visible, skill="vocabulary",
                exercise_type="gap_multiple_choice", message="Hello?",
            )
            assert result == {"stage": stage, "reply": FALLBACKS[stage], "model_failed": True}

    def test_resposta_vazia_conta_como_falha(self, monkeypatch):
        """Uma resposta só com espaços conta como falha do modelo."""
        _, visible = _fixture(VOCABULARY, "gap_multiple_choice")
        _install(monkeypatch, "   ")
        result = lesson_turn(
            stage="open", content=visible, skill="vocabulary",
            exercise_type="gap_multiple_choice",
        )
        assert result["reply"] == FALLBACKS["open"] and result["model_failed"] is True


def _install_exercise(monkeypatch, *, exercise, unlocked: list[str]) -> None:
    """Substitui os modelos e o desbloqueio no serviço do banco."""

    class _Query:
        """
        Consulta falsa de PracticeExercise: só encontra o exercício com o identificador e a edição
        dados.
        """
        def select_related(self, *args):
            """Devolve a própria consulta."""
            return self

        def filter(self, **kwargs):
            """
            Um resultado com o exercício quando o identificador e a edição batem, e vazio caso contrário.
            """
            match = (
                exercise is not None
                and kwargs.get("id") == exercise.id
                and kwargs.get("variant") == exercise.variant
            )
            return SimpleNamespace(first=lambda: exercise if match else None)

    # A aula é uma conversa: o serviço confirma que a conta não está bloqueada e
    # modera o que o aluno escreve. Sem base de dados aqui, e o que se testa é
    # o prompt.
    monkeypatch.setattr(bank_service, "assert_chat_not_blocked", lambda **kwargs: None)
    monkeypatch.setattr(bank_service, "moderate_chat", lambda **kwargs: None)
    monkeypatch.setattr(bank_service, "PracticeExercise", SimpleNamespace(objects=_Query()))
    monkeypatch.setattr(bank_service, "unlocked_unit_codes", lambda **kwargs: unlocked)


def _bank_exercise(content: dict):
    """Um exercício de vocabulário do B1, na edição britânica, com o conteúdo dado."""
    return SimpleNamespace(
        id=9, variant="UK", skill="vocabulary", exercise_type="gap_multiple_choice",
        content=content, unit=SimpleNamespace(code="B1_U1", level=SimpleNamespace(code="B1")),
    )


class PracticeBankLessonTurnTests:
    """O serviço do banco: conteúdo enviado ao modelo, exercícios bloqueados e fases inválidas."""
    def test_o_prompt_leva_o_conteudo_do_aluno_e_nao_o_da_correccao(self, monkeypatch):
        """O nível e o skill saem da unidade, e nem pistas nem definições chegam ao prompt."""
        full, _ = _fixture(VOCABULARY, "gap_multiple_choice")
        _install_exercise(monkeypatch, exercise=_bank_exercise(full), unlocked=["B1_U1"])
        calls = _install(monkeypatch, "Let's start.")
        result = bank_service.practice_bank_lesson_turn(user="u", exercise_id=9, variant="UK", stage="open")
        assert result == {"exercise_id": 9, "stage": "open", "reply": "Let's start.", "model_failed": False}
        prompt = _prompt(calls)
        # O nível e o skill vêm da unidade, e a correcção fica fora do prompt.
        assert "CEFR level B1" in prompt and "vocabulary exercise" in prompt
        assert all(question["clue"] not in prompt for question in full["questions"])
        assert all(gloss not in prompt for gloss in (full.get("glosses") or {}).values())

    def test_exercicio_bloqueado_inexistente_ou_de_outra_variante_da_404(self, monkeypatch):
        """Um exercício bloqueado, inexistente ou de outra edição dá 404 sem chamar o modelo."""
        full, _ = _fixture(VOCABULARY, "gap_multiple_choice")
        for unlocked, exercise_id, variant in ((["B2_U1"], 9, "UK"), (["B1_U1"], 10, "UK"), (["B1_U1"], 9, "US")):
            _install_exercise(monkeypatch, exercise=_bank_exercise(full), unlocked=unlocked)
            calls = _install(monkeypatch, "Should not be called.")
            with pytest.raises(ApplicationError) as error:
                bank_service.practice_bank_lesson_turn(
                    user="u", exercise_id=exercise_id, variant=variant, stage="open",
                )
            assert error.value.extra["status"] == 404
            assert calls == []

    def test_fase_desconhecida_da_400_com_codigo(self, monkeypatch):
        """Uma fase que não existe dá o código `practice_stage_not_found`."""
        full, _ = _fixture(VOCABULARY, "gap_multiple_choice")
        _install_exercise(monkeypatch, exercise=_bank_exercise(full), unlocked=["B1_U1"])
        _install(monkeypatch, "Should not be called.")
        with pytest.raises(ApplicationError) as error:
            bank_service.practice_bank_lesson_turn(user="u", exercise_id=9, stage="grading")
        assert error.value.code == "practice_stage_not_found"
