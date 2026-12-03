"""
mutacoes.py

As mutações que provam os testes do projecto, como dados.

Um teste que passa à primeira não prova nada: pode estar a afirmar o que não
mede. Quem o prova é o contrário — partir o código de produção de propósito e
confirmar que é aquele teste a falhar. Este ficheiro guarda cada mutação
escrita; o `partir_e_provar.py` aplica-as uma a uma, corre só o teste que a deve
apanhar, repõe o ficheiro e compara o resultado com o que a mutação declara
esperar.

## Como se acrescenta uma

Uma entrada por mutação, no fim do grupo do assunto a que pertence. Os campos:

  assunto    o que a mutação prende, em uma palavra: `ferrolho`, `bloqueio`,
             `nome`, `falha-tecnica`, `fala`. Agrupa as mutações no relatório e
             é o que se passa ao `--assunto` para correr só umas.
  nome       uma linha, do ponto de vista de quem lê o relatório.
  projecto   "backend" (pytest) ou "frontend" (vitest).
  ficheiro   caminho dentro de `backend/` ou de `frontend/`.
  velho      o texto a trocar. **Tem de ocorrer exactamente uma vez** no
             ficheiro; onde se repetir, leva as linhas vizinhas que o tornam
             único.
  novo       o que fica no lugar.
  teste      o teste que tem de falhar. No backend é um node id do pytest; no
             frontend é (ficheiro, nome do `it`). Uma lista quando são vários.
  espera     "falha" (o normal) ou "passa".
  nota       o que não se vê na mutação: porque é que ela é equivalente (nas
             que esperam "passa", onde é obrigatória), ou porque é que é aquele
             teste e não o vizinho a apanhá-la.

## Por que existe o `espera="passa"`

A diferença entre uma lacuna do teste e uma alteração que não muda
comportamento nenhum tem de ser **demonstrada**, e não suposta. Uma mutação que
sobrevive de propósito fica aqui com a razão escrita: no relatório sai como
esperada, e se um dia passar a falhar isso é notícia — significa que o código
mudou de forma.
"""
from __future__ import annotations

MUTACOES: list[dict] = [

    # ─────────────────────────────────────────────────────────────────────────
    # ferrolho — O ferrolho de actividade de uma conta
    #
    # Os vinte e seis testes de
    # tests/services/test_activity_lock.py (15) e
    # tests/apis/test_activity_lock_api.py (11).
    # ─────────────────────────────────────────────────────────────────────────
    {
        "assunto": "ferrolho",
        "nome": "ferrolho: a recusa passa a dizer que ficou com ele",
        "projecto": "backend",
        "ficheiro": "api/services/system/activity_lock.py",
        "velho": '    return {"held": False, "activity": lock.activity}',
        "novo": '    return {"held": True}',
        "teste": [
            "tests/services/test_activity_lock.py::PedirFerrolhoTests"
            "::test_segundo_separador_e_recusado_e_sabe_qual_a_actividade_aberta",
            "tests/apis/test_activity_lock_api.py::PedirPelaApiTests"
            "::test_segundo_separador_recebe_200_com_held_falso",
        ],
        "espera": "falha",
    },
    {
        "assunto": "ferrolho",
        "nome": "ferrolho: a recusa passa a escrever na linha de quem lá está",
        "projecto": "backend",
        "ficheiro": "api/services/system/activity_lock.py",
        "velho": (
            '    return {"held": False, "activity": lock.activity}'
        ),
        "novo": (
            '    lock.holder = holder\n'
            '    lock.save(update_fields=["holder"])\n'
            '    return {"held": False, "activity": lock.activity}'
        ),
        "teste": "tests/services/test_activity_lock.py::PedirFerrolhoTests"
                 "::test_recusa_nao_toca_na_linha_de_quem_la_esta",
        "espera": "falha",
    },
    {
        "assunto": "ferrolho",
        "nome": "ferrolho: o prazo de expiração fica dez vezes maior",
        "projecto": "backend",
        "ficheiro": "api/services/system/activity_lock.py",
        "velho": "timedelta(seconds=ActivityLock.STALE_SECONDS)",
        "novo": "timedelta(seconds=ActivityLock.STALE_SECONDS * 10)",
        "teste": "tests/services/test_activity_lock.py::PedirFerrolhoTests"
                 "::test_linha_sem_batimento_e_tomada_por_outro",
        "espera": "falha",
    },
    {
        "assunto": "ferrolho",
        "nome": "ferrolho: a expiração passa a contar da criação e não do batimento",
        "projecto": "backend",
        "ficheiro": "api/services/system/activity_lock.py",
        "velho": "    return now - lock.heartbeat_at > timedelta(",
        "novo": "    return now - lock.created_at > timedelta(",
        "teste": "tests/services/test_activity_lock.py::PedirFerrolhoTests"
                 "::test_linha_sem_batimento_e_tomada_por_outro",
        "nota": "O `created_at` fica em `now` nos testes — o `_envelhecer` "
                "só escreve o `heartbeat_at` para trás — e nenhuma linha "
                "chega a expirar. Não é o teste do batimento que a apanha: "
                "o `activity_lock_heartbeat` não lê o `_is_stale`.",
        "espera": "falha",
    },
    {
        "assunto": "ferrolho",
        "nome": "ferrolho: o batimento passa a renovar a linha de qualquer um",
        "projecto": "backend",
        "ficheiro": "api/services/system/activity_lock.py",
        "velho": (
            '        .filter(user=user, holder=holder)\n'
            '        .update(heartbeat_at=now)'
        ),
        "novo": (
            '        .filter(user=user)\n'
            '        .update(heartbeat_at=now)'
        ),
        "teste": "tests/services/test_activity_lock.py::BatimentoTests"
                 "::test_batimento_de_quem_nao_e_dono_nao_renova_a_linha_alheia",
        "espera": "falha",
    },
    {
        "assunto": "ferrolho",
        "nome": "ferrolho: largar passa a apagar a linha de qualquer um",
        "projecto": "backend",
        "ficheiro": "api/services/system/activity_lock.py",
        "velho": "    ActivityLock.objects.filter(user=user, holder=holder).delete()",
        "novo": "    ActivityLock.objects.filter(user=user).delete()",
        "teste": "tests/services/test_activity_lock.py::LargarTests"
                 "::test_largar_o_que_ja_e_de_outro_nao_lho_tira",
        "espera": "falha",
    },
    {
        "assunto": "ferrolho",
        "nome": "ferrolho: o limiar da expiração passa a incluir o próprio segundo",
        "projecto": "backend",
        "ficheiro": "api/services/system/activity_lock.py",
        "velho": "    return now - lock.heartbeat_at > timedelta(",
        "novo": "    return now - lock.heartbeat_at >= timedelta(",
        "teste": "tests/services/test_activity_lock.py::PedirFerrolhoTests",
        "espera": "passa",
        "nota": "Equivalente no limiar inteiro: nenhum teste usa um intervalo "
                "exactamente igual a STALE_SECONDS, e a diferença entre > e >= "
                "só se vê nesse ponto. A mutação que apanha o prazo é a de "
                "STALE_SECONDS * 10, acima.",
    },
    {
        "assunto": "ferrolho",
        "nome": "ferrolho: sai o select_for_update que serializa dois pedidos",
        "projecto": "backend",
        "ficheiro": "api/services/system/activity_lock.py",
        "velho": "    lock = ActivityLock.objects.select_for_update().filter(user=user).first()",
        "novo": "    lock = ActivityLock.objects.filter(user=user).first()",
        "teste": "tests/services/test_activity_lock.py::PedirFerrolhoTests",
        "espera": "passa",
        "nota": "A corrida entre dois pedidos simultâneos não é reproduzível "
                "num teste de uma thread. É lacuna conhecida da cobertura, e "
                "fica escrita em vez de suposta.",
    },

    # ─────────────────────────────────────────────────────────────────────────
    # bloqueio — O bloqueio da moderação nas duas avaliações
    #
    # Os três testes das avaliações em
    # tests/apis/test_chat_block_api.py.
    # ─────────────────────────────────────────────────────────────────────────
    {
        "assunto": "bloqueio",
        "nome": "bloqueio: o exame de nível deixa de o ler",
        "projecto": "backend",
        "ficheiro": "api/services/exam/exam.py",
        "velho": (
            "    # monta o ecrã, e do assert_chat_not_blocked do Practice e das lições.\n"
            "    assert_chat_not_blocked(user=user)"
        ),
        "novo": (
            "    # monta o ecrã, e do assert_chat_not_blocked do Practice e das lições.\n"
            "    pass"
        ),
        "teste": "tests/apis/test_chat_block_api.py"
                 "::OffencesCountAcrossChatsTests"
                 "::test_o_exame_de_nivel_nao_abre",
        "espera": "falha",
    },
    {
        "assunto": "bloqueio",
        "nome": "bloqueio: o Progress Check deixa de o ler",
        "projecto": "backend",
        "ficheiro": "api/services/progress_check/progress_check.py",
        "velho": "    assert_chat_not_blocked(user=user)",
        "novo": "    pass",
        "teste": "tests/apis/test_chat_block_api.py"
                 "::OffencesCountAcrossChatsTests"
                 "::test_o_progress_check_nao_abre",
        "espera": "falha",
    },
    {
        "assunto": "bloqueio",
        "nome": "bloqueio: no exame passa a ser lido depois do nível",
        "projecto": "backend",
        "ficheiro": "api/services/exam/exam.py",
        "velho": (
            "    assert_chat_not_blocked(user=user)\n"
            "\n"
            "    level = level.upper()\n"
            "    curriculum_level = CurriculumLevel.objects.filter(code=level).first()\n"
            "    if level not in exam_levels_available(variant=variant):\n"
            '        # O roadmap mostra "em construção" no lugar do card; aqui '
            "fecha-se o URL.\n"
            "        raise ApplicationError(\n"
            '            "There is no level exam for this level yet", '
            'code="level_exam_not_found", extra={"status": 404},\n'
            "        )"
        ),
        "novo": (
            "    level = level.upper()\n"
            "    curriculum_level = CurriculumLevel.objects.filter(code=level).first()\n"
            "    if level not in exam_levels_available(variant=variant):\n"
            '        # O roadmap mostra "em construção" no lugar do card; aqui '
            "fecha-se o URL.\n"
            "        raise ApplicationError(\n"
            '            "There is no level exam for this level yet", '
            'code="level_exam_not_found", extra={"status": 404},\n'
            "        )\n"
            "\n"
            "    assert_chat_not_blocked(user=user)"
        ),
        "teste": "tests/apis/test_chat_block_api.py"
                 "::OffencesCountAcrossChatsTests"
                 "::test_o_exame_de_nivel_nao_abre",
        "espera": "falha",
        "nota": "Prova que o teste vê a **ordem** e não só a presença: tem de "
                "passar o guarda para depois do 404 do nível, e não só para "
                "depois das duas linhas que o procuram. O A1 não tem exame na "
                "base de dados do teste, por isso o 404 chega primeiro e o 403 "
                "nunca acontece.",
    },
    {
        "assunto": "bloqueio",
        "nome": "bloqueio: no Progress Check passa a ser lido depois da unidade",
        "projecto": "backend",
        "ficheiro": "api/services/progress_check/progress_check.py",
        "velho": (
            "    assert_chat_not_blocked(user=user)\n"
            "\n"
            "    variant = variant.upper()\n"
            "    unit = CurriculumUnit.objects.filter(code=unit_code, active=True).first()\n"
            "    if not unit:\n"
            '        raise ApplicationError("Curriculum unit not found", extra={"status": 404})'
        ),
        "novo": (
            "    variant = variant.upper()\n"
            "    unit = CurriculumUnit.objects.filter(code=unit_code, active=True).first()\n"
            "    if not unit:\n"
            '        raise ApplicationError("Curriculum unit not found", extra={"status": 404})\n'
            "\n"
            "    assert_chat_not_blocked(user=user)"
        ),
        "teste": "tests/apis/test_chat_block_api.py"
                 "::OffencesCountAcrossChatsTests"
                 "::test_o_progress_check_nao_abre",
        "espera": "falha",
        "nota": "A mesma ordem do lado do Progress Check: a unidade `a1-u1` não "
                "existe na base de dados do teste, e o 404 dela tapava o 403.",
    },
    {
        "assunto": "bloqueio",
        "nome": "bloqueio: passa a bloquear sempre, com ou sem castigo",
        "projecto": "backend",
        "ficheiro": "api/services/moderation/strikes.py",
        "velho": (
            "    from ...core.exceptions import ApplicationError\n"
            "\n"
            "    if user is None:\n"
            "        return"
        ),
        "novo": (
            "    from ...core.exceptions import ApplicationError\n"
            "\n"
            "    raise ApplicationError(\n"
            '        "blocked", extra={"status": 403}, code="chat_blocked",\n'
            "    )\n"
            "    if user is None:\n"
            "        return"
        ),
        "teste": "tests/apis/test_chat_block_api.py"
                 "::OffencesCountAcrossChatsTests"
                 "::test_sem_bloqueio_as_duas_avaliacoes_passam_deste_ponto",
        "espera": "falha",
        "nota": "Prova que o teste distingue fechar de fechar demais.",
    },
    {
        "assunto": "bloqueio",
        "nome": "bloqueio: o painel volta a contar os avisos pelo comprimento da lista",
        "projecto": "backend",
        "ficheiro": "api/selectors/analytics.py",
        "velho": (
            "    with_warnings = sum(\n"
            "        1\n"
            '        for stamps in rows.exclude(warnings=[]).values_list("warnings", flat=True)\n'
            "        if warnings_in_force(stamps, now)\n"
            "    )"
        ),
        "novo": "    with_warnings = rows.exclude(warnings=[]).count()",
        "teste": "tests/selectors/test_analytics.py"
                 "::LessonsAndModerationTests"
                 "::test_moderation_stats_get_nao_conta_avisos_expirados",
        "espera": "falha",
        "nota": "A coluna só é podada quando a conta volta a ofender, por isso "
                "o comprimento da lista inclui avisos já expirados. A mutação "
                "repõe a contagem por consulta, que é o que o indicador fazia "
                "antes, e o teste tem de apanhar o aviso de 25 horas.",
    },

    # ─────────────────────────────────────────────────────────────────────────
    # nome — A validação do nome nas definições (frontend)
    #
    # Os cinco testes de src/tests/nameSettings.test.tsx.
    # ─────────────────────────────────────────────────────────────────────────
    {
        "assunto": "nome",
        "nome": "nome: deixa de validar enquanto se escreve",
        "projecto": "frontend",
        "ficheiro": "src/hooks/dashboard/profile/settings/useNameSettings.ts",
        "velho": '      scheduleCheck("firstName", v);',
        "novo": "      // scheduleCheck removido pela mutação",
        "teste": ("src/tests/nameSettings.test.tsx",
                  "um nome demasiado curto acende o erro do campo sem se gravar nada"),
        "espera": "falha",
    },
    {
        "assunto": "nome",
        "nome": "nome: o erro deixa de ser limpo à tecla seguinte",
        "projecto": "frontend",
        "ficheiro": "src/hooks/dashboard/profile/settings/useNameSettings.ts",
        "velho": "      setNameFieldErrors((anteriores) => ({ ...anteriores, firstName: undefined }));",
        "novo": "      // limpeza do erro removida pela mutação",
        "teste": ("src/tests/nameSettings.test.tsx",
                  "o erro sai assim que a tecla seguinte o corrige"),
        "espera": "falha",
    },
    {
        "assunto": "nome",
        "nome": "nome: o padrão passa a aceitar tudo",
        "projecto": "frontend",
        "ficheiro": "src/hooks/dashboard/profile/settings/useNameSettings.ts",
        "velho": "const NAME_PATTERN = /^[\\p{L}][\\p{L}\\s'-]*$/u;",
        "novo": "const NAME_PATTERN = /^.*$/u;",
        "teste": ("src/tests/nameSettings.test.tsx",
                  "um nome com caracteres inválidos acende o erro"),
        "espera": "falha",
    },
    {
        "assunto": "nome",
        "nome": "nome: o apelido em branco passa a ser inválido",
        "projecto": "frontend",
        "ficheiro": "src/hooks/dashboard/profile/settings/useNameSettings.ts",
        "velho": "      value.trim() ? validateFirstName(value) : undefined,",
        "novo": "      validateFirstName(value),",
        "teste": ("src/tests/nameSettings.test.tsx",
                  "o apelido em branco é válido e não acende erro nenhum"),
        "espera": "falha",
    },
    {
        "assunto": "nome",
        "nome": "nome: a guarda da gravação deixa de ver a validade",
        "projecto": "frontend",
        "ficheiro": "src/hooks/dashboard/profile/settings/useNameSettings.ts",
        "velho": "    if (!canSaveName) return;",
        "novo": "    if (!nameDirty) return;",
        "teste": ("src/tests/nameSettings.test.tsx",
                  "com um campo inválido, gravar não chega a pedir nada ao servidor"),
        "espera": "falha",
    },

    # ─────────────────────────────────────────────────────────────────────────
    # falha-tecnica — A avaria da correcção automática
    #
    # Os quatro motores de services/ai/engines/, os dois serviços das
    # avaliações, e o caminho de ponta a ponta entre eles.
    # ─────────────────────────────────────────────────────────────────────────
    {
        "assunto": "falha-tecnica",
        "nome": "sentence_rewrite: a falha do sentido deixa de levantar",
        "projecto": "backend",
        "ficheiro": "api/services/ai/engines/sentence_rewrite_scoring.py",
        "velho": (
            "    if judgment is None:\n"
            '        raise ScoringUnavailable("Sentence rewrite judgment unavailable.")'
        ),
        "novo": (
            "    if judgment is None:\n"
            "        judgment = {}"
        ),
        "teste": "tests/services/test_progress_check_sentence_scoring.py"
                 "::EvaluateSentenceRewritesTests::test_falha_do_llm_nao_da_veredicto_nenhum",
        "espera": "falha",
    },
    {
        "assunto": "falha-tecnica",
        "nome": "sentence_rewrite: a falha da gramática deixa de levantar",
        "projecto": "backend",
        "ficheiro": "api/services/ai/engines/sentence_rewrite_scoring.py",
        "velho": (
            "        if gramatica is None:\n"
            '            raise ScoringUnavailable("Grammar judgment unavailable.")'
        ),
        "novo": (
            "        if gramatica is None:\n"
            "            gramatica = {}"
        ),
        "teste": "tests/services/test_progress_check_sentence_scoring.py"
                 "::EvaluateSentenceRewritesTests"
                 "::test_falha_do_llm_na_gramatica_nao_da_veredicto_nenhum",
        "espera": "falha",
    },
    {
        "assunto": "falha-tecnica",
        "nome": "sentence_rewrite: a resposta mal formada passa a contar como certa",
        "projecto": "backend",
        "ficheiro": "api/services/ai/engines/sentence_rewrite_scoring.py",
        "velho": "        verdicts[number] = grammatical is True",
        "novo": "        verdicts[number] = grammatical is not False",
        "teste": "tests/services/test_progress_check_sentence_scoring.py"
                 "::EvaluateSentenceRewritesTests"
                 "::test_resposta_invalida_na_gramatica_conta_como_errada",
        "espera": "falha",
    },
    {
        "assunto": "falha-tecnica",
        "nome": "pronunciation: sem o pacote volta a banda neutra",
        "projecto": "backend",
        "ficheiro": "api/services/ai/engines/pronunciation.py",
        "velho": (
            '        raise ScoringUnavailable("Pronunciation analysis unavailable.") from exc\n'
            "    except Exception as exc:"
        ),
        "novo": (
            '        return {"score": 3, "justification": "unavailable"}\n'
            "    except Exception as exc:"
        ),
        "teste": "tests/services/test_pronunciation.py::RunAnalysisTests"
                 "::test_sem_o_pacote_do_whisper_nao_ha_nota",
        "espera": "falha",
    },
    {
        "assunto": "falha-tecnica",
        "nome": "pronunciation: a transcrição falhada volta a banda neutra",
        "projecto": "backend",
        "ficheiro": "api/services/ai/engines/pronunciation.py",
        "velho": (
            '        logger.error("[Pronunciation] Analysis failed: %s", exc)\n'
            '        raise ScoringUnavailable("Pronunciation analysis unavailable.") from exc'
        ),
        "novo": (
            '        logger.error("[Pronunciation] Analysis failed: %s", exc)\n'
            '        return {"score": 3, "justification": "unavailable"}'
        ),
        "teste": "tests/services/test_pronunciation.py::RunAnalysisTests"
                 "::test_a_transcricao_falhada_tambem_nao_da_nota",
        "espera": "falha",
    },
    {
        "assunto": "falha-tecnica",
        "nome": "pronunciation: o porteiro do Practice deixa de apanhar a avaria",
        "projecto": "backend",
        "ficheiro": "api/services/ai/engines/pronunciation.py",
        "velho": (
            "    except ScoringUnavailable:\n"
            "        return None\n"
            '    return int(result.get("score") or 0) >= _CLEAR_MIN_BAND'
        ),
        "novo": (
            "    except ScoringUnavailable:\n"
            "        return True\n"
            '    return int(result.get("score") or 0) >= _CLEAR_MIN_BAND'
        ),
        "teste": "tests/services/test_pronunciation.py::AudioIsClearTests"
                 "::test_uma_falha_tecnica_e_nao_sei_e_nao_um_sim",
        "espera": "falha",
    },
    {
        "assunto": "falha-tecnica",
        "nome": "writing: o motor volta a devolver zeros",
        "projecto": "backend",
        "ficheiro": "api/services/ai/engines/writing_scoring.py",
        "velho": '        raise ScoringUnavailable("Writing scoring unavailable.") from exc',
        "novo": '        return {c: {"score": 0, "justification": "x"} for c in criteria}',
        "teste": "tests/services/test_exam_scoring_helpers.py::MotorEmBaixoTests"
                 "::test_writing_sem_modelo_nao_da_zeros",
        "espera": "falha",
    },
    {
        "assunto": "falha-tecnica",
        "nome": "speaking: o motor volta a devolver zeros",
        "projecto": "backend",
        "ficheiro": "api/services/ai/engines/speaking_scoring.py",
        "velho": '        raise ScoringUnavailable("Speaking scoring unavailable.") from exc',
        "novo": '        return {c: {"score": 0, "justification": "x"} for c in criteria}',
        "teste": "tests/services/test_exam_scoring_helpers.py::MotorEmBaixoTests"
                 "::test_speaking_sem_modelo_nao_da_zeros",
        "espera": "falha",
    },
    {
        "assunto": "falha-tecnica",
        "nome": "speaking: sem transcrição deixa de ser zero",
        "projecto": "backend",
        "ficheiro": "api/services/ai/engines/speaking_scoring.py",
        "velho": '            c: {"score": 0, "justification": "No spoken answers were recorded."}',
        "novo": '            c: {"score": 3, "justification": "No spoken answers were recorded."}',
        "teste": "tests/services/test_exam_scoring_helpers.py::MotorEmBaixoTests"
                 "::test_speaking_sem_transcricao_da_zero_e_nao_e_avaria",
        "espera": "falha",
    },
    {
        "assunto": "falha-tecnica",
        "nome": "exame: a sessão deixa de ser marcada",
        "projecto": "backend",
        "ficheiro": "api/services/exam/exam.py",
        "velho": (
            '    session.status = "technical_failure"\n'
            '    session.save(update_fields=["status"])'
        ),
        "novo": "    pass",
        "teste": "tests/services/test_assessment_technical_failure.py::ExameTests",
        "espera": "falha",
    },
    {
        "assunto": "falha-tecnica",
        "nome": "exame: o código do erro deixa de ser o que o frontend lê",
        "projecto": "backend",
        "ficheiro": "api/services/exam/exam.py",
        "velho": (
            '        extra={"status": 503},\n'
            '        code="scoring_unavailable",'
        ),
        "novo": (
            '        extra={"status": 503},\n'
            '        code="error",'
        ),
        "teste": "tests/services/test_assessment_technical_failure.py::ExameTests"
                 "::test_o_erro_traz_o_codigo_que_o_frontend_le",
        "espera": "falha",
    },
    {
        "assunto": "falha-tecnica",
        "nome": "progress check: a sessão deixa de ser marcada",
        "projecto": "backend",
        "ficheiro": "api/services/progress_check/progress_check.py",
        "velho": (
            '    session.status = "technical_failure"\n'
            '    session.save(update_fields=["status"])'
        ),
        "novo": "    pass",
        "teste": "tests/services/test_assessment_technical_failure.py::ProgressCheckTests",
        "espera": "falha",
    },
    {
        "assunto": "falha-tecnica",
        "nome": "progress check: o código do erro deixa de ser o que o frontend lê",
        "projecto": "backend",
        "ficheiro": "api/services/progress_check/progress_check.py",
        "velho": (
            '        extra={"status": 503},\n'
            '        code="scoring_unavailable",'
        ),
        "novo": (
            '        extra={"status": 503},\n'
            '        code="error",'
        ),
        "teste": "tests/services/test_assessment_technical_failure.py"
                 "::ProgressCheckTests::test_o_erro_traz_o_codigo_que_o_frontend_le",
        "espera": "falha",
    },
    {
        "assunto": "falha-tecnica",
        "nome": "exame: o try/except do Writing deixa de apanhar",
        "projecto": "backend",
        "ficheiro": "api/services/exam/exam.py",
        "velho": (
            "                    possible += exercise_max\n"
            "        except ScoringUnavailable as exc:"
        ),
        "novo": (
            "                    possible += exercise_max\n"
            "        except RuntimeError as exc:"
        ),
        "teste": "tests/services/test_assessment_technical_failure.py"
                 "::DePontaAPontaTests::test_writing_do_motor_ate_a_sessao_marcada",
        "espera": "falha",
    },
    {
        "assunto": "falha-tecnica",
        "nome": "exame: o try/except do Speaking deixa de apanhar",
        "projecto": "backend",
        "ficheiro": "api/services/exam/exam.py",
        "velho": (
            "            exam_recordings_purge(user_id=user.id, session_id=session.id)\n"
            "    except ScoringUnavailable as exc:"
        ),
        "novo": (
            "            exam_recordings_purge(user_id=user.id, session_id=session.id)\n"
            "    except RuntimeError as exc:"
        ),
        "teste": "tests/services/test_assessment_technical_failure.py"
                 "::DePontaAPontaTests::test_speaking_do_motor_ate_a_sessao_marcada",
        "espera": "falha",
    },
    {
        "assunto": "falha-tecnica",
        "nome": "progress check: o try/except deixa de apanhar",
        "projecto": "backend",
        "ficheiro": "api/services/progress_check/progress_check.py",
        "velho": (
            "            total += 1\n"
            "    except ScoringUnavailable as exc:"
        ),
        "novo": (
            "            total += 1\n"
            "    except RuntimeError as exc:"
        ),
        "teste": "tests/services/test_assessment_technical_failure.py"
                 "::DePontaAPontaTests::test_progress_check_do_motor_ate_a_sessao_marcada",
        "espera": "falha",
    },

    # ─────────────────────────────────────────────────────────────────────────
    # fala — A sequência de perguntas faladas e o diálogo do bot
    #
    # Os catorze testes de
    # tests/services/test_exam_speaking_dialogue.py (9) e
    # src/tests/spokenQuestionSequence.test.tsx (8).
    # ─────────────────────────────────────────────────────────────────────────
    {
        "assunto": "fala",
        "nome": "fala do bot: a abertura volta a recusar sem transcrição",
        "projecto": "backend",
        "ficheiro": "api/services/exam/exam.py",
        "velho": (
            '    transcript = str(transcript or "").strip()\n'
            "    card_bullets = card_bullets or []"
        ),
        "novo": (
            '    transcript = str(transcript or "").strip()\n'
            "    if not transcript:\n"
            '        raise ApplicationError("Empty transcript", extra={"status": 400})\n'
            "    card_bullets = card_bullets or []"
        ),
        "teste": "tests/services/test_exam_speaking_dialogue.py::OpeningTurnTests"
                 "::test_sem_transcricao_devolve_a_fala_em_vez_de_recusar",
        "espera": "falha",
        "nota": "Repõe o defeito: era o candidato a abrir a tarefa colaborativa, "
                "com o relógio da parte já a correr.",
    },
    {
        "assunto": "fala",
        "nome": "fala do bot: o ramo da reacção serve também para a abertura",
        "projecto": "backend",
        "ficheiro": "api/services/exam/exam.py",
        "velho": (
            "    if transcript:\n"
            "        user_query = (\n"
            "            card_text\n"
            "            + f'\\n\\nThe candidate just said: \"{transcript}\"\\n\\n'"
        ),
        "novo": (
            "    if True:\n"
            "        user_query = (\n"
            "            card_text\n"
            "            + f'\\n\\nThe candidate just said: \"{transcript}\"\\n\\n'"
        ),
        "teste": "tests/services/test_exam_speaking_dialogue.py::OpeningTurnTests"
                 "::test_o_prompt_da_abertura_nao_cita_resposta_nenhuma",
        "espera": "falha",
    },
    {
        "assunto": "fala",
        "nome": "fala do bot: a abertura deixa de ser proibida de responder",
        "projecto": "backend",
        "ficheiro": "api/services/exam/exam.py",
        "velho": (
            '            "short question to start. Do not answer it yourself and do not list "\n'
            '            "the aspects on the card."'
        ),
        "novo": '            "short question to start."',
        "teste": "tests/services/test_exam_speaking_dialogue.py::OpeningTurnTests"
                 "::test_o_prompt_da_abertura_proibe_responder_e_listar_o_cartao",
        "espera": "falha",
    },
    {
        "assunto": "fala",
        "nome": "fala do bot: a resposta do candidato volta a ir duas vezes",
        "projecto": "backend",
        "ficheiro": "api/services/exam/exam.py",
        "velho": (
            '    if safe_history and safe_history[-1]["role"] == "user" '
            'and safe_history[-1]["content"].strip() == transcript:\n'
            "        safe_history = safe_history[:-1]"
        ),
        "novo": "    pass",
        "teste": "tests/services/test_exam_speaking_dialogue.py::DialogueTurnTests"
                 "::test_a_resposta_do_candidato_vai_ao_modelo_uma_so_vez",
        "espera": "falha",
    },
    {
        "assunto": "fala",
        "nome": "fala: a transcrição volta a avançar sozinha",
        "projecto": "frontend",
        "ficheiro": "src/components/chat/assessment/shared/ui/SpokenQuestionSequence.tsx",
        "velho": "            onTranscriptReady={() => setAnswerReady(true)}",
        "novo": "            onTranscriptReady={() => void handleContinue()}",
        "teste": [
            ("src/tests/spokenQuestionSequence.test.tsx",
             "keeps the transcript and the question on screen until the student confirms"),
            ("src/tests/spokenQuestionSequence.test.tsx",
             "only offers the next question once there is a transcript"),
            ("src/tests/spokenQuestionSequence.test.tsx",
             "lets the student record again to replace the answer before confirming"),
        ],
        "espera": "falha",
        "nota": "Repõe o defeito: chegada a transcrição, a pergunta mudava e a "
                "caixa passava a mostrar a resposta da pergunta nova, vazia.",
    },
    {
        "assunto": "fala",
        "nome": "fala: a última pergunta volta a sair sem fechar a parte",
        "projecto": "frontend",
        "ficheiro": "src/components/chat/assessment/shared/ui/SpokenQuestionSequence.tsx",
        "velho": (
            "    if (isLastQuestion) {\n"
            "      // Fecho da parte: a frase fica no ecrã e o exercício segue para onde o\n"
            "      // pai o mandar (a parte seguinte, ou a barra de navegação do módulo).\n"
            '      setTransitionPhrase(t("spokenPartClosing"));\n'
            "      setIsFinished(true);\n"
            "      setIsAdvancing(false);\n"
            "      onComplete?.();\n"
            "      return;\n"
            "    }"
        ),
        "novo": (
            "    if (isLastQuestion) {\n"
            "      setIsAdvancing(false);\n"
            "      return;\n"
            "    }"
        ),
        "teste": ("src/tests/spokenQuestionSequence.test.tsx",
                  "closes the part on the last question and calls onComplete"),
        "espera": "falha",
    },
    {
        "assunto": "fala",
        "nome": "fala: o relógio da parte volta a tirar o microfone",
        "projecto": "frontend",
        "ficheiro": "src/components/chat/assessment/shared/ui/SpokenQuestionSequence.tsx",
        "velho": (
            "            disabled={isAdvancing}\n"
            "            endpoint={transcribeEndpoint}"
        ),
        "novo": (
            "            disabled={isAdvancing || guideExpired}\n"
            "            endpoint={transcribeEndpoint}"
        ),
        "teste": ("src/tests/spokenQuestionSequence.test.tsx",
                  "warns when the part's guide time runs out, without taking the "
                  "microphone away"),
        "espera": "falha",
        "nota": "O campo de voz é substituído por um botão no teste, e o mock "
                "passa o `disabled` ao botão: é por isso que a mutação se vê.",
    },
    {
        "assunto": "fala",
        "nome": "fala: o aviso do relógio deixa de ser o do guia",
        "projecto": "frontend",
        "ficheiro": "src/components/chat/assessment/shared/ui/SpokenQuestionSequence.tsx",
        "velho": "      {guideExpired && !isFinished && <ExerciseTimeUpNotice guide />}",
        "novo": "      {guideExpired && !isFinished && <ExerciseTimeUpNotice />}",
        "teste": ("src/tests/spokenQuestionSequence.test.tsx",
                  "warns when the part's guide time runs out, without taking the "
                  "microphone away"),
        "espera": "falha",
    },
    {
        "assunto": "fala",
        "nome": "fala: a conversa até agora desaparece do ecrã",
        "projecto": "frontend",
        "ficheiro": "src/components/chat/assessment/shared/ui/SpokenQuestionSequence.tsx",
        "velho": "  const answered = questions.slice(0, currentIndex);",
        "novo": "  const answered: string[] = [];",
        "teste": ("src/tests/spokenQuestionSequence.test.tsx",
                  "keeps the conversation so far on screen, question and answer"),
        "espera": "falha",
    },
    {
        "assunto": "acessibilidade",
        "nome": "acessibilidade: o fundo do diálogo deixa de ficar inerte",
        "projecto": "frontend",
        "ficheiro": "src/components/common/Modal.tsx",
        "velho": '    root.setAttribute("inert", "");',
        "novo": "    // setAttribute removido pela mutação",
        "teste": ("src/tests/modalInert.test.tsx",
                  "makes the application root inert while the dialog is open"),
        "espera": "falha",
        "nota": "O prender do foco continua a funcionar com a mutação: é por "
                "isso que o defeito não se via pelo teclado, só por leitor de "
                "ecrã e por ferramenta automática.",
    },
    {
        "assunto": "acessibilidade",
        "nome": "acessibilidade: a raiz fica inerte depois de o diálogo fechar",
        "projecto": "frontend",
        "ficheiro": "src/components/common/Modal.tsx",
        "velho": '      root.removeAttribute("inert");',
        "novo": "      // removeAttribute removido pela mutação",
        "teste": ("src/tests/modalInert.test.tsx",
                  "does not leave the root inert once the dialog is gone"),
        "espera": "falha",
        "nota": "Sem a limpeza, a aplicação ficava inerte para sempre depois "
                "do primeiro diálogo — pior do que o defeito que se corrigiu.",
    },
    {
        "assunto": "falha-tecnica",
        "nome": "escrita do banco: a avaria do modelo volta a registar errada",
        "projecto": "backend",
        "ficheiro": "api/services/practice/practice_bank.py",
        "velho": '    if stage != "rewrite" and feedback["criteria"]:',
        "novo": '    if stage != "rewrite":',
        "teste": "tests/services/test_practice_bank_answer.py::WritingFeedbackAttemptTests"
                 "::test_a_avaria_do_modelo_nao_regista_tentativa",
        "espera": "falha",
        "nota": "Sem critérios, o `all()` de uma lista vazia dá True e a "
                "tentativa ficaria registada como certa; o que o teste prende "
                "é não haver registo nenhum.",
    },
    {
        "assunto": "apagamento",
        "nome": "apagamento: o caminho que falhou deixa de ser devolvido",
        "projecto": "backend",
        "ficheiro": "api/services/account/gdpr.py",
        "velho": "            falhados.append(path)\n",
        "novo": "",
        "teste": "tests/services/test_gdpr_file_deletion.py::ApagamentoDeFicheirosTests"
                 "::test_o_caminho_que_falha_e_devolvido",
        "espera": "falha",
        "nota": "Apanha também o teste que confere que uma falha não trava as "
                "seguintes, porque esse lê a lista inteira.",
    },
    {
        "assunto": "apagamento",
        "nome": "apagamento: a falha do avatar passa a travar o resto",
        "projecto": "backend",
        "ficheiro": "api/services/account/gdpr.py",
        "velho": '            logger.exception("Failed to delete avatar file for user_id=%s", user.id)',
        "novo": '            logger.exception("Failed to delete avatar file for user_id=%s", user.id)\n            return falhados',
        "teste": "tests/services/test_gdpr_file_deletion.py::ApagamentoDeFicheirosTests"
                 "::test_uma_falha_nao_trava_as_seguintes",
        "espera": "falha",
        "nota": "Parar a meio deixava a conta por apagar com ficheiros por "
                "apagar a seguir, que é pior do que seguir e registar.",
    },
    {
        "assunto": "duracoes",
        "nome": "durações: as mensagens voltam a receber o nível da rota",
        "projecto": "frontend",
        "ficheiro": "src/hooks/chat/progress_check/useProgressCheckFlow.ts",
        "velho": "    level: durationLevel,",
        "novo": "    level,",
        "teste": ("src/tests/progressCheckDurationLevel.test.ts",
                  "passes the level resolved from the unit code when the route "
                  "brings none"),
        "espera": "falha",
        "nota": "O cronómetro continua certo com a mutação — lê o "
                "`durationLevel` noutro sítio —, e é por isso que o defeito "
                "sobreviveu: só as mensagens o mostravam.",
    },
    {
        "assunto": "certificacao",
        "nome": "certificação: o visto volta para o nível tentado",
        "projecto": "backend",
        "ficheiro": "api/selectors/curriculum/curriculum.py",
        "velho": '            (entry.get("certified_level") or code)',
        "novo": "            code",
        "teste": "tests/selectors/test_roadmap_levels.py::RoadmapWindowTests"
                 "::test_o_visto_e_do_nivel_certificado_e_nao_do_tentado",
        "espera": "falha",
        "nota": "É a única que distingue o nível tentado do certificado: as "
                "outras entradas do ficheiro têm os dois iguais e sobrevivem "
                "à mutação.",
    },
    {
        "assunto": "certificacao",
        "nome": "certificação: uma entrada sem o campo deixa de contar",
        "projecto": "backend",
        "ficheiro": "api/selectors/curriculum/curriculum.py",
        "velho": '            (entry.get("certified_level") or code)',
        "novo": '            entry.get("certified_level")',
        "teste": "tests/selectors/test_roadmap_levels.py::RoadmapWindowTests"
                 "::test_uma_entrada_sem_o_campo_conta_pelo_nivel_tentado",
        "espera": "falha",
        "nota": "Apanha também o teste vizinho dos níveis aprovados, que usa "
                "a mesma forma antiga de entrada.",
    },
    {
        "assunto": "fala",
        "nome": "fala: a tarefa colaborativa volta a acabar sem fecho",
        "projecto": "frontend",
        "ficheiro": "src/components/chat/assessment/exam/exercises/speaking/CollaborativeTask.tsx",
        "velho": "      ) : isFinished ? (",
        "novo": "      ) : false ? (",
        "teste": ("src/tests/collaborativeTaskClosing.test.tsx",
                  "closes the part with the interlocutor's closing line"),
        "espera": "falha",
        "nota": "Prende a frase de fecho e não o botão: com o ramo morto, o "
                "botão continua lá e só a frase deixa de aparecer.",
    },
    {
        "assunto": "fala",
        "nome": "fala: a tarefa colaborativa ilustrada fecha sem participação",
        "projecto": "frontend",
        "ficheiro": "src/components/chat/assessment/exam/exercises/speaking/IllustratedCollaborativeTask.tsx",
        "velho": "          disabled={discussionAnswerCount === 0 && !isSectionLocked}",
        "novo": "          disabled={false}",
        "teste": ("src/tests/collaborativeTaskClosing.test.tsx",
                  "offers to finish the part on the last section, once there is "
                  "an answer"),
        "espera": "falha",
        "nota": "A discussão final desenha as perguntas todas de uma vez: sem "
                "esta guarda, o botão de fechar abre antes de o candidato "
                "responder a alguma.",
    },
]
