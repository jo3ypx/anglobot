"""
tests/apis/test_assessment_start.py

Início do exame de nível e do Progress Check (services/exam/exam.py:
exam_start, services/progress_check/progress_check.py: progress_check_start):
- uma falha a meio do início desfaz a sessão criada (transacção);
- um início repetido pouco depois de outro com sucesso reaproveita a sessão
  e o exame, em vez de aplicar o período de espera;
- fora dessa janela, com respostas gravadas ou com a sessão abandonada, o
  período de espera mantém-se;
- a resposta traz os segundos que faltam no módulo (time_remaining);
- o ambiente declarado pelo browser é recusado se não couber no campo.
"""
from datetime import timedelta
from unittest.mock import patch

import pytest
from django.utils import timezone
from freezegun import freeze_time

from api.models import CurriculumLevel, CurriculumUnit, ExamSession, ProgressCheckSession, UserProgress
from api.selectors.exam.exam import MODULE_DURATIONS
from api.selectors.progress_check.progress_check import progress_check_module_durations
from api.serializers.exam.assessment import StartExamSerializer
from api.serializers.progress_check.progress_check import StartProgressCheckSerializer
from api.services.exam.exam import exam_start
from api.services.progress_check.progress_check import progress_check_start

# Os dois pontos de entrada que este ficheiro exercita.
EXAM_START = "/api/exam/start/"
PROGRESS_CHECK_START = "/api/progress-check/start/"


def _start_exam(client, **overrides):
    """Começa o exame de nível com os dados por omissão e as alterações dadas."""
    payload = {"level": "A1", "variant": "UK", "module": "listening"}
    payload.update(overrides)
    return client.post(EXAM_START, payload, format="json")


@pytest.fixture
def unit(db):
    """Uma unidade A1-U1 com o seu nível, para os testes do Progress Check."""
    level = CurriculumLevel.objects.create(code="A1", title="Beginner", cefr_order=1)
    return CurriculumUnit.objects.create(level=level, code="A1-U1", title="Hello", order=1)


def _start_progress_check(client, unit_code, **overrides):
    """Começa o Progress Check da unidade dada, com as alterações dadas."""
    payload = {"unit_code": unit_code, "variant": "UK", "module": "listening"}
    payload.update(overrides)
    return client.post(PROGRESS_CHECK_START, payload, format="json")


@pytest.mark.django_db
class ExamStartTests:
    """
    O início do exame de nível: tempo, reaproveitamento da sessão, período de espera e transacção.
    """
    @pytest.fixture(autouse=True)
    def _level_has_exam(self, monkeypatch):
        """
        Dá o nível A1 como tendo exame em todos os testes da classe: a base de dados de teste não
        tem exercícios de exame e um nível sem exame não deixa começar.
        """
        monkeypatch.setattr("api.services.exam.exam.exam_levels_available", lambda **kwargs: {"A1"})

    @pytest.fixture(autouse=True)
    def _level_units_done(self, monkeypatch):
        """
        Dá as unidades do A1 como concluídas em todos os testes da classe: a base de dados de
        teste não tem unidades, e o exame só abre com as unidades do nível todas feitas. A regra
        em si é exercitada em LevelExamOrderTests.
        """
        monkeypatch.setattr(
            "api.services.exam.exam.level_units_all_completed", lambda **kwargs: True,
        )

    def test_devolve_o_tempo_que_falta_no_modulo(self, auth_client):
        """A resposta traz os segundos que faltam no módulo, até à duração inteira."""
        resp = _start_exam(auth_client)
        assert resp.status_code == 200
        full = MODULE_DURATIONS["listening"]["A1"] * 60
        assert full - 5 <= resp.data["time_remaining"] <= full

    def test_inicio_repetido_reaproveita_a_sessao(self, auth_client, verified_user):
        """
        Um início repetido devolve a mesma sessão, deixa uma só sessão em curso e mantém o exame.
        """
        first = _start_exam(auth_client)
        second = _start_exam(auth_client)
        assert first.status_code == 200 and second.status_code == 200
        assert second.data["session_id"] == first.data["session_id"]
        assert ExamSession.objects.filter(user=verified_user).count() == 1
        session = ExamSession.objects.get(user=verified_user)
        assert session.status == "in_progress"
        assert session.listening_exam_id is not None

    def test_inicio_repetido_mantem_o_tempo_do_inicio_original(self, auth_client):
        """Um início repetido conta o tempo desde o primeiro início."""
        start = timezone.now()
        with freeze_time(start):
            _start_exam(auth_client)
        with freeze_time(start + timedelta(seconds=90)):
            resp = _start_exam(auth_client)
        full = MODULE_DURATIONS["listening"]["A1"] * 60
        assert resp.status_code == 200
        assert resp.data["time_remaining"] == full - 90

    def test_fora_da_janela_com_o_exame_a_decorrer_devolve_exam_in_progress(self, auth_client):
        """
        Passada a janela de reaproveitamento, com o módulo ainda a contar, o
        início devolve 409 `exam_in_progress`: o exame está aberto noutro sítio
        e nenhuma tentativa foi gasta.
        """
        start = timezone.now()
        with freeze_time(start):
            _start_exam(auth_client)
        with freeze_time(start + timedelta(minutes=3)):
            resp = _start_exam(auth_client)
        assert resp.status_code == 409
        assert resp.data["code"] == "exam_in_progress"

    def test_com_respostas_gravadas_devolve_exam_in_progress(self, auth_client):
        """
        Com respostas já gravadas e o módulo a contar, o início devolve 409
        `exam_in_progress`, e não o período de espera.
        """
        session_id = _start_exam(auth_client).data["session_id"]
        auth_client.patch(
            "/api/exam/answers/",
            {"session_id": session_id, "answers": {"1-1": "A"}, "current_module": "listening"},
            format="json",
        )
        resp = _start_exam(auth_client)
        assert resp.status_code == 409
        assert resp.data["code"] == "exam_in_progress"

    def test_exam_in_progress_nao_abandona_a_sessao(self, auth_client, verified_user):
        """O 409 deixa a sessão onde estava: quem a tem aberta continua a fazê-la."""
        start = timezone.now()
        with freeze_time(start):
            session_id = _start_exam(auth_client).data["session_id"]
        with freeze_time(start + timedelta(minutes=3)):
            _start_exam(auth_client)
        session = ExamSession.objects.get(id=session_id)
        assert session.status == "in_progress"
        assert ExamSession.objects.filter(user=verified_user).count() == 1

    def test_com_o_tempo_do_modulo_esgotado_aplica_o_periodo_de_espera(self, auth_client, verified_user):
        """
        Uma sessão presa — o separador fechou, o browser estaladelou — tem o
        tempo do módulo esgotado e volta a contar para o período de espera.

        O tempo esgota-se recuando o `module_started_at` da sessão, e não
        avançando o relógio: a duração do módulo e a validade do access token
        são ambas de trinta minutos, e avançar o relógio para lá do módulo
        expirava também a sessão do cliente de teste, dando 401 em vez do
        período de espera.
        """
        _start_exam(auth_client)
        session = ExamSession.objects.get(user=verified_user)
        esgotado = timezone.now() - timedelta(
            minutes=MODULE_DURATIONS["listening"]["A1"] + 1,
        )
        # Os dois campos: o `module_started_at` esgota o tempo do módulo, e o
        # `created_at` tira a sessão da janela de reaproveitamento — que corre
        # antes disto e devolveria a mesma sessão com 200.
        ExamSession.objects.filter(pk=session.pk).update(
            module_started_at=esgotado, created_at=esgotado,
        )

        resp = _start_exam(auth_client)
        assert resp.status_code == 429
        assert resp.data["code"] == "exam_cooldown"

    def test_sessao_abandonada_aplica_o_periodo_de_espera(self, auth_client):
        """Depois de abandonar a sessão, o início devolve 429 `exam_cooldown`."""
        session_id = _start_exam(auth_client).data["session_id"]
        auth_client.post("/api/exam/abandon/", {"session_id": session_id, "reason": "tab_switch"}, format="json")
        resp = _start_exam(auth_client)
        assert resp.status_code == 429
        assert resp.data["code"] == "exam_cooldown"

    def test_falha_na_geracao_desfaz_a_sessao(self, verified_user):
        """Uma falha ao gerar o exame desfaz a sessão criada."""
        with patch("api.services.exam.exam.Exam.objects.generate", side_effect=RuntimeError("falha")):
            with pytest.raises(RuntimeError):
                exam_start(user=verified_user, level="A1", variant="UK", module="listening")
        assert not ExamSession.objects.filter(user=verified_user).exists()


class ClientEnvironmentTests:
    """
    O ambiente que o browser declara no arranque é registo e não protecção: o
    cliente escolhe o que envia, por isso o corpo é validado contra o tamanho
    do campo em vez de ir rebentar ao gravar.
    """

    @pytest.mark.parametrize("serializer", [StartExamSerializer, StartProgressCheckSerializer])
    def test_aceita_um_ambiente_que_cabe_no_campo(self, serializer):
        """Os valores que o browser declara passam."""
        form = serializer(data={"environment": "mobile-pwa", "fullscreen": True})

        assert form.is_valid(), form.errors
        assert form.validated_data["environment"] == "mobile-pwa"

    @pytest.mark.parametrize("serializer", [StartExamSerializer, StartProgressCheckSerializer])
    def test_recusa_um_ambiente_maior_do_que_o_campo(self, serializer):
        """O campo tem 20 caracteres: uma string maior é recusada aqui."""
        form = serializer(data={"environment": "x" * 500})

        assert not form.is_valid()
        assert "environment" in form.errors

    @pytest.mark.parametrize("serializer", [StartExamSerializer, StartProgressCheckSerializer])
    def test_sem_ambiente_fica_vazio_e_sem_veredicto(self, serializer):
        """Um cliente que não declare nada não é recusado: fica por registar."""
        form = serializer(data={})

        assert form.is_valid(), form.errors
        assert form.validated_data["environment"] == ""
        assert form.validated_data["fullscreen"] is None


@pytest.mark.django_db
class ProgressCheckStartTests:
    """O início do Progress Check: reaproveitamento da sessão, período de espera e transacção."""
    @pytest.fixture(autouse=True)
    def _unit_is_built(self, monkeypatch):
        """
        Dá a unidade como construída em todos os testes da classe: a unidade de teste não tem steps
        nem exercícios e uma unidade em construção não deixa começar.
        """
        monkeypatch.setattr(
            "api.services.progress_check.progress_check.unit_under_construction", lambda **kwargs: False,
        )

    @pytest.fixture(autouse=True)
    def _at_the_progress_check(self, verified_user, unit):
        """
        Põe o aluno no Progress Check da unidade em todos os testes da classe; a unidade de teste
        não tem steps, por isso não falta nenhum.
        """
        UserProgress.objects.create(
            user=verified_user, variant="UK", current_roadmap_level="A1", current_level=unit.level,
            current_unit=unit, current_unit_code=unit.code, current_step_id="progress_check",
        )

    def test_inicio_repetido_reaproveita_a_sessao(self, auth_client, verified_user, unit):
        """Um início repetido devolve a mesma sessão, com tempo por gastar."""
        first = _start_progress_check(auth_client, unit.code)
        second = _start_progress_check(auth_client, unit.code)
        assert first.status_code == 200 and second.status_code == 200
        assert second.data["session_id"] == first.data["session_id"]
        assert ProgressCheckSession.objects.filter(user=verified_user).count() == 1
        assert second.data["time_remaining"] > 0

    def test_fora_da_janela_com_o_teste_a_decorrer_devolve_in_progress(self, auth_client, unit):
        """
        Passada a janela de reaproveitamento, com o módulo ainda a contar, o
        início devolve 409 `progress_check_in_progress`: o teste está aberto
        noutro sítio e nenhuma tentativa foi gasta.
        """
        start = timezone.now()
        with freeze_time(start):
            _start_progress_check(auth_client, unit.code)
        with freeze_time(start + timedelta(minutes=3)):
            resp = _start_progress_check(auth_client, unit.code)
        assert resp.status_code == 409
        assert resp.data["code"] == "progress_check_in_progress"

    def test_in_progress_nao_abandona_a_sessao(self, auth_client, verified_user, unit):
        """O 409 deixa a sessão onde estava: quem a tem aberta continua a fazê-la."""
        start = timezone.now()
        with freeze_time(start):
            session_id = _start_progress_check(auth_client, unit.code).data["session_id"]
        with freeze_time(start + timedelta(minutes=3)):
            _start_progress_check(auth_client, unit.code)
        session = ProgressCheckSession.objects.get(id=session_id)
        assert session.status == "in_progress"
        assert ProgressCheckSession.objects.filter(user=verified_user).count() == 1

    def test_com_o_tempo_do_modulo_esgotado_aplica_o_periodo_de_espera(
        self, auth_client, verified_user, unit,
    ):
        """
        Uma sessão presa tem o tempo do módulo esgotado e volta a contar para o
        período de espera.

        O tempo esgota-se recuando o `module_started_at`, e não avançando o
        relógio, para não expirar o access token do cliente de teste.
        """
        _start_progress_check(auth_client, unit.code)
        session = ProgressCheckSession.objects.get(user=verified_user)
        duracao = progress_check_module_durations(unit.level.code).get("listening", 15)
        esgotado = timezone.now() - timedelta(minutes=duracao + 1)
        # Os dois campos: o `module_started_at` esgota o tempo do módulo, e o
        # `started_at` — que aqui faz o papel do `created_at` do exame — tira a
        # sessão da janela de reaproveitamento.
        ProgressCheckSession.objects.filter(pk=session.pk).update(
            module_started_at=esgotado, started_at=esgotado,
        )

        resp = _start_progress_check(auth_client, unit.code)
        assert resp.status_code == 429
        assert resp.data["code"] == "progress_check_cooldown"

    def test_falha_na_geracao_desfaz_a_sessao(self, verified_user, unit):
        """Uma falha ao gerar o teste desfaz a sessão criada."""
        with patch(
            "api.services.progress_check.progress_check.ProgressCheckExam.objects.generate",
            side_effect=RuntimeError("falha"),
        ):
            with pytest.raises(RuntimeError):
                progress_check_start(user=verified_user, unit_code=unit.code, variant="UK", module="listening")
        assert not ProgressCheckSession.objects.filter(user=verified_user).exists()


@pytest.mark.django_db
class ProgressCheckEligibilityTests:
    """O servidor só deixa começar o Progress Check da unidade actual, por concluir e com os steps feitos."""

    @pytest.fixture(autouse=True)
    def _unit_is_built(self, monkeypatch):
        """Dá a unidade como construída em todos os testes da classe."""
        monkeypatch.setattr(
            "api.services.progress_check.progress_check.unit_under_construction", lambda **kwargs: False,
        )

    def _progress(self, user, unit, **fields):
        """Cria o progresso do aluno na unidade dada, com os campos extra dados."""
        return UserProgress.objects.create(
            user=user, variant="UK", current_roadmap_level="A1", current_level=unit.level,
            current_unit=unit, current_unit_code=unit.code, **fields,
        )

    def test_sem_progresso_nao_comeca(self, auth_client, unit):
        """Sem progresso, o início devolve 409 `progress_check_not_current_unit`."""
        response = _start_progress_check(auth_client, unit.code)
        assert response.status_code == 409
        assert response.data["code"] == "progress_check_not_current_unit"

    def test_unidade_ja_concluida_nao_comeca(self, auth_client, verified_user, unit):
        """
        Numa unidade já concluída, o início devolve 409 `progress_check_already_passed` e não cria
        sessão.
        """
        self._progress(verified_user, unit, completed_units=[unit.code])
        response = _start_progress_check(auth_client, unit.code)
        assert response.status_code == 409
        assert response.data["code"] == "progress_check_already_passed"
        assert not ProgressCheckSession.objects.exists()

    def test_com_steps_por_concluir_nao_comeca(self, auth_client, verified_user, unit):
        """Com steps por concluir, o início devolve 409 `progress_check_steps_missing`."""
        unit.data = {"steps": ["lesson_intro", "vocabulary"]}
        unit.save(update_fields=["data"])
        self._progress(verified_user, unit, completed_steps=[f"{unit.code}:lesson_intro"])
        response = _start_progress_check(auth_client, unit.code)
        assert response.status_code == 409
        assert response.data["code"] == "progress_check_steps_missing"


@pytest.mark.django_db
class ProgressCheckDemoMarkTests:
    """
    A marca de demonstração (`ProgressCheckSession.demo`).

    Com a feature flag `progress_check_unlocked` ligada, o Progress Check de
    qualquer unidade abre e passar nele não avança o percurso. A sessão nasce
    marcada só quando a tentativa existe por causa da flag: com a flag ligada
    numa unidade que já estava disponível, é um Progress Check normal e conta.
    """

    @pytest.fixture
    def _unlocked(self, monkeypatch):
        """Liga a feature flag `progress_check_unlocked`."""
        monkeypatch.setattr(
            "api.selectors.system.feature_flags.get_feature_flags",
            lambda: {"progress_check_unlocked": True},
        )

    @staticmethod
    def _built(monkeypatch, under_construction: bool = False):
        """Dá a unidade como construída ou em construção, conforme pedido."""
        monkeypatch.setattr(
            "api.services.progress_check.progress_check.unit_under_construction",
            lambda **kwargs: under_construction,
        )

    def _at_the_progress_check(self, user, unit):
        """Põe o aluno no Progress Check da unidade."""
        return UserProgress.objects.create(
            user=user, variant="UK", current_roadmap_level="A1", current_level=unit.level,
            current_unit=unit, current_unit_code=unit.code, current_step_id="progress_check",
        )

    def test_fora_de_ordem_com_a_flag_a_sessao_fica_marcada(self, auth_client, verified_user, unit,
                                                            monkeypatch, _unlocked):
        """
        Sem progresso e com a flag ligada, o início corre e a sessão fica marcada como demonstração.
        """
        self._built(monkeypatch)
        response = _start_progress_check(auth_client, unit.code)
        assert response.status_code == 200
        session = ProgressCheckSession.objects.get(user=verified_user)
        assert session.demo is True

    def test_unidade_em_construcao_com_a_flag_tambem_fica_marcada(self, auth_client, verified_user,
                                                                  unit, monkeypatch, _unlocked):
        """
        Numa unidade em construção e com a flag ligada, a sessão fica marcada como demonstração.
        """
        self._built(monkeypatch, under_construction=True)
        self._at_the_progress_check(verified_user, unit)
        assert _start_progress_check(auth_client, unit.code).status_code == 200
        assert ProgressCheckSession.objects.get(user=verified_user).demo is True

    def test_com_a_flag_ligada_mas_a_unidade_disponivel_nao_e_demonstracao(self, auth_client,
                                                                          verified_user, unit,
                                                                          monkeypatch, _unlocked):
        """
        Com o aluno no Progress Check da unidade, a flag ligada não marca a sessão como demonstração.
        """
        self._built(monkeypatch)
        self._at_the_progress_check(verified_user, unit)
        assert _start_progress_check(auth_client, unit.code).status_code == 200
        assert ProgressCheckSession.objects.get(user=verified_user).demo is False

    def test_sem_a_flag_uma_tentativa_normal_nao_fica_marcada(self, auth_client, verified_user,
                                                              unit, monkeypatch):
        """Sem a flag, uma tentativa normal não fica marcada."""
        self._built(monkeypatch)
        self._at_the_progress_check(verified_user, unit)
        assert _start_progress_check(auth_client, unit.code).status_code == 200
        assert ProgressCheckSession.objects.get(user=verified_user).demo is False

    def test_a_marca_vai_no_historico_do_perfil(self, verified_user, unit, monkeypatch, _unlocked):
        """O histórico do perfil traz a marca de demonstração da sessão."""
        from api.selectors.exam.exam import progress_check_history_get

        self._built(monkeypatch)
        session = ProgressCheckSession.objects.create(
            user=verified_user, unit=unit, variant="UK", status="completed",
            score=80, passed=True, completed_at=timezone.now(), demo=True,
        )
        entry = next(e for e in progress_check_history_get(user=verified_user)
                     if e["session_id"] == session.id)
        assert entry["demo"] is True

    def test_uma_demonstracao_nao_avanca_o_percurso_mesmo_com_a_flag_ja_desligada(
            self, verified_user, unit, monkeypatch):
        """
        Quem decide no fim é a marca que a sessão trouxe, não a flag do momento:
        uma sessão marcada não avança o percurso mesmo com a flag desligada, e a
        mesma tentativa sem a marca avança.
        """
        from api.services.progress_check import progress_check as service

        monkeypatch.setattr(
            "api.selectors.system.feature_flags.get_feature_flags", lambda: {},
        )
        called = []
        monkeypatch.setattr(service, "progress_update", lambda **kwargs: called.append(kwargs))

        scores = dict(listening_score=90, reading_use_of_english_score=90,
                      writing_score=90, speaking_score=90)
        demo_session = ProgressCheckSession.objects.create(
            user=verified_user, unit=unit, variant="UK", status="in_progress", demo=True, **scores,
        )
        result = service.progress_check_complete(user=verified_user, session_id=demo_session.id)
        assert result["passed"] is True
        assert called == []

        # A mesma tentativa sem a marca avança o percurso.
        real_session = ProgressCheckSession.objects.create(
            user=verified_user, unit=unit, variant="UK", status="in_progress", **scores,
        )
        service.progress_check_complete(user=verified_user, session_id=real_session.id)
        assert len(called) == 1 and called[0]["completed_unit"] == unit.code

    def test_com_a_flag_ligada_um_progress_check_normal_avanca_o_percurso(
            self, verified_user, unit, monkeypatch, _unlocked):
        """
        Uma sessão sem a marca avança o percurso mesmo com a flag ligada: a flag
        não é um interruptor geral, e uma unidade disponível dá um Progress
        Check normal, que conta.
        """
        from api.services.progress_check import progress_check as service

        called = []
        monkeypatch.setattr(service, "progress_update", lambda **kwargs: called.append(kwargs))

        scores = dict(listening_score=90, reading_use_of_english_score=90,
                      writing_score=90, speaking_score=90)
        session = ProgressCheckSession.objects.create(
            user=verified_user, unit=unit, variant="UK", status="in_progress",
            demo=False, **scores,
        )
        result = service.progress_check_complete(user=verified_user, session_id=session.id)
        assert result["passed"] is True
        assert len(called) == 1 and called[0]["completed_unit"] == unit.code


@pytest.mark.django_db
class LevelExamOrderTests:
    """
    A ordem do percurso no exame de nível: só abre com as unidades do nível todas concluídas,
    e a feature flag "level_exam_unlocked" dispensa a regra.
    """
    @pytest.fixture(autouse=True)
    def _level_has_exam(self, monkeypatch):
        """Dá o nível A1 como tendo exame, para o pedido chegar à verificação da ordem."""
        monkeypatch.setattr("api.services.exam.exam.exam_levels_available", lambda **kwargs: {"A1"})

    def test_com_unidades_por_fazer_nao_comeca(self, auth_client, unit):
        """Sem as unidades do nível concluídas, 409 level_units_incomplete."""
        resp = _start_exam(auth_client)
        assert resp.status_code == 409
        assert resp.data["code"] == "level_units_incomplete"

    def test_com_as_unidades_feitas_comeca(self, auth_client, verified_user, unit):
        """Com a unidade do nível em completed_units, o exame abre."""
        from api.models import UserProgress

        UserProgress.objects.update_or_create(
            user=verified_user, variant="UK",
            defaults={"completed_units": [unit.code]},
        )
        assert _start_exam(auth_client).status_code == 200

    def test_a_flag_dispensa_a_ordem(self, auth_client, unit, monkeypatch):
        """Com "level_exam_unlocked" ligada, o exame abre com as unidades por fazer."""
        monkeypatch.setattr(
            "api.selectors.system.feature_flags.get_feature_flags",
            lambda: {"level_exam_unlocked": True},
        )
        assert _start_exam(auth_client).status_code == 200


@pytest.mark.django_db
class CooldownFlagTests:
    """
    As duas flags do período de espera, nos dois sítios onde são lidas: o
    arranque (services) e a disponibilidade que o roadmap mostra (selectors).

    A separação importa: com a flag lida só no arranque, o cartão aparecia
    bloqueado e o aluno nunca chegava a pedir a tentativa que o servidor teria
    aceitado.
    """
    @pytest.fixture(autouse=True)
    def _level_ready(self, monkeypatch):
        """Dá o A1 com exame e com as unidades feitas, para chegar ao período de espera."""
        monkeypatch.setattr("api.services.exam.exam.exam_levels_available", lambda **kwargs: {"A1"})
        monkeypatch.setattr(
            "api.services.exam.exam.level_units_all_completed", lambda **kwargs: True,
        )

    @staticmethod
    def _flags(monkeypatch, **values):
        """Fixa o valor efectivo das flags, sem passar pela base de dados."""
        monkeypatch.setattr(
            "api.selectors.system.feature_flags.get_feature_flags", lambda: values,
        )

    def test_exame_com_a_flag_desligada_fica_em_periodo_de_espera(
        self, auth_client, verified_user, monkeypatch,
    ):
        """Com uma tentativa recente e a flag desligada, o arranque dá 429."""
        from api.models import ExamSession

        self._flags(monkeypatch, exam_cooldown_bypassed=False)
        ExamSession.objects.create(user=verified_user, variant="UK", level="A1", status="abandoned")
        assert _start_exam(auth_client).status_code == 429

    def test_exame_com_a_flag_ligada_comeca(self, auth_client, verified_user, monkeypatch):
        """A mesma tentativa recente, com a flag ligada, deixa começar."""
        from api.models import ExamSession

        self._flags(monkeypatch, exam_cooldown_bypassed=True)
        ExamSession.objects.create(user=verified_user, variant="UK", level="A1", status="abandoned")
        assert _start_exam(auth_client).status_code == 200

    def test_disponibilidade_do_exame_segue_a_flag(self, verified_user, monkeypatch):
        """A disponibilidade que o roadmap lê respeita a flag, como o arranque."""
        from api.models import ExamSession
        from api.selectors.exam.exam import exam_availability_check

        ExamSession.objects.create(user=verified_user, variant="UK", level="A1", status="abandoned")

        self._flags(monkeypatch, exam_cooldown_bypassed=False)
        assert exam_availability_check(user=verified_user, level="A1")["available"] is False

        self._flags(monkeypatch, exam_cooldown_bypassed=True)
        assert exam_availability_check(user=verified_user, level="A1")["available"] is True

    def test_disponibilidade_do_progress_check_segue_a_flag(self, verified_user, unit, monkeypatch):
        """O mesmo no Progress Check: a disponibilidade e o arranque leem a mesma flag."""
        from api.models import ProgressCheckSession
        from api.selectors.progress_check.progress_check import progress_check_availability_check

        ProgressCheckSession.objects.create(
            user=verified_user, unit=unit, variant="UK", status="abandoned",
        )

        self._flags(monkeypatch, progress_check_cooldown_bypassed=False)
        assert progress_check_availability_check(
            user=verified_user, unit=unit, variant="UK",
        )["available"] is False

        self._flags(monkeypatch, progress_check_cooldown_bypassed=True)
        assert progress_check_availability_check(
            user=verified_user, unit=unit, variant="UK",
        )["available"] is True
