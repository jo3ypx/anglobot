"""
tests/apis/test_personal_data.py

A política de dados pessoais, pelos endpoints: apagar a conta e exportar os
dados.

Apagar a conta tem de remover também os ficheiros em storage, que o apagamento
em cascata da base de dados não apanha: o avatar, as gravações com linha de
modelo própria e as gravações do Speaking, que não têm modelo nenhum a apontar
para elas.

Com base de dados real (Postgres, via pytest-django).
"""
from unittest.mock import patch

import pytest
from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile

from api.models import (
    AudioRecording,
    ExamSession,
    ProgressCheckSession,
    UserProfile,
    UserProgress,
    VocabularyEntry,
)

User = get_user_model()


@pytest.fixture(autouse=True)
def _export_throttle_off():
    """
    Desliga o limite do export (3/hora) nos testes.

    O limite é por utilizador e o contador vive na cache, partilhada por todos
    os testes do ficheiro: ao quarto pedido a resposta passava a ser 429 e os
    testes seguintes liam o corpo errado.
    """
    with patch(
        "api.views.account.auth.ExportDataThrottle.allow_request", return_value=True,
    ):
        yield

# ─── APAGAR A CONTA ───────────────────────────────────────────────────────────

@pytest.mark.django_db
class DeleteAccountTests:
    """O apagamento de uma conta."""
    def test_recusa_com_password_errada(self, auth_client, verified_user):
        """Uma password errada devolve 400 e a conta fica."""
        resp = auth_client.post(
            "/api/auth/delete-account/", {"password": "password-errada"},
        )
        assert resp.status_code == 400
        assert User.objects.filter(pk=verified_user.pk).exists()

    def test_recusa_sem_password_nenhuma(self, auth_client, verified_user):
        """Um pedido sem password devolve 400 e a conta fica."""
        resp = auth_client.post("/api/auth/delete-account/", {})
        assert resp.status_code == 400
        assert User.objects.filter(pk=verified_user.pk).exists()

    def test_apaga_com_password_correcta(self, auth_client, verified_user, user_data):
        """Com a password certa, a conta desaparece."""
        user_id = verified_user.pk
        resp = auth_client.post(
            "/api/auth/delete-account/", {"password": user_data["password"]},
        )
        assert resp.status_code == 200
        assert not User.objects.filter(pk=user_id).exists()

    def test_apagar_utilizador_faz_cascade_ao_perfil_e_progresso(
        self, auth_client, verified_user, user_data,
    ):
        """
        O perfil e o progresso desaparecem pelo apagamento em cascata da base
        de dados, sem limpeza própria.
        """
        UserProgress.objects.create(user=verified_user, variant="UK", current_roadmap_level="A1")
        user_id = verified_user.pk

        resp = auth_client.post(
            "/api/auth/delete-account/", {"password": user_data["password"]},
        )
        assert resp.status_code == 200
        assert not UserProfile.objects.filter(user_id=user_id).exists()
        assert not UserProgress.objects.filter(user_id=user_id).exists()

    def test_apagar_utilizador_faz_cascade_a_exames_e_progress_checks(
        self, auth_client, verified_user, user_data, curriculum_unit,
    ):
        """As sessões de exame e de Progress Check desaparecem pelo apagamento em cascata."""
        ExamSession.objects.create(user=verified_user, level="A1", variant="UK")
        ProgressCheckSession.objects.create(
            user=verified_user, unit=curriculum_unit, variant="UK",
        )
        user_id = verified_user.pk

        resp = auth_client.post(
            "/api/auth/delete-account/", {"password": user_data["password"]},
        )
        assert resp.status_code == 200
        assert not ExamSession.objects.filter(user_id=user_id).exists()
        assert not ProgressCheckSession.objects.filter(user_id=user_id).exists()

    def test_apaga_o_ficheiro_do_avatar(self, auth_client, verified_user, user_data):
        """
        O ficheiro do avatar é apagado de storage.

        O apagamento em cascata remove a linha do perfil mas não o ficheiro a
        que um campo de ficheiro aponta: esse é apagado à mão, antes de a
        conta desaparecer.
        """
        profile = verified_user.profile
        profile.avatar.save("test_avatar.jpg", ContentFile(b"fake image bytes"))
        profile.save()
        avatar_name = profile.avatar.name
        assert avatar_name  # o ficheiro foi mesmo criado

        from django.core.files.storage import default_storage
        assert default_storage.exists(avatar_name)

        resp = auth_client.post(
            "/api/auth/delete-account/", {"password": user_data["password"]},
        )
        assert resp.status_code == 200
        assert not default_storage.exists(avatar_name)

    def test_apaga_gravacoes_de_audio_recordings(
        self, auth_client, verified_user, user_data, curriculum_unit,
    ):
        """
        O ficheiro de uma gravação com linha de modelo própria é apagado de
        storage.
        """
        recording = AudioRecording.objects.create(
            user=verified_user, unit=curriculum_unit, variant="UK",
            recording_type="pronunciation",
        )
        recording.audio_file.save("test.webm", ContentFile(b"fake audio bytes"))
        recording.save()
        audio_name = recording.audio_file.name

        from django.core.files.storage import default_storage
        assert default_storage.exists(audio_name)

        resp = auth_client.post(
            "/api/auth/delete-account/", {"password": user_data["password"]},
        )
        assert resp.status_code == 200
        assert not default_storage.exists(audio_name)

    def test_apaga_gravacoes_do_exame_sem_modelo_proprio(
        self, auth_client, verified_user, user_data,
    ):
        """
        As gravações do Speaking do exame são apagadas de storage.

        Não têm linha de modelo nenhuma a apontar para elas — vivem só em
        storage, sob uma pasta com o id do aluno — por isso nada as apanharia
        sem uma limpeza própria, e ficariam com a voz da pessoa depois de a
        conta desaparecer.
        """
        from django.core.files.storage import default_storage

        path = f"exam_recordings/{verified_user.id}/999/1-1.webm"
        default_storage.save(path, ContentFile(b"fake speaking recording"))
        assert default_storage.exists(path)

        resp = auth_client.post(
            "/api/auth/delete-account/", {"password": user_data["password"]},
        )
        assert resp.status_code == 200
        assert not default_storage.exists(path)

    def test_requer_autenticacao(self, api_client):
        """Sem autenticação, apagar a conta devolve 401."""
        resp = api_client.post("/api/auth/delete-account/", {"password": "x"})
        assert resp.status_code == 401


# ─── EXPORTAR OS DADOS ────────────────────────────────────────────────────────

@pytest.mark.django_db
class ExportDataTests:
    """A exportação dos dados de um aluno."""
    def test_requer_autenticacao(self, api_client):
        """Sem autenticação, exportar os dados devolve 401."""
        resp = api_client.get("/api/auth/export-data/")
        assert resp.status_code == 401

    def test_devolve_ficheiro_descarregavel(self, auth_client):
        """A resposta é um JSON entregue como ficheiro para descarregar."""
        resp = auth_client.get("/api/auth/export-data/")
        assert resp.status_code == 200
        assert resp["Content-Type"] == "application/json"
        assert "attachment" in resp["Content-Disposition"]

    def test_inclui_dados_da_conta(self, auth_client, verified_user):
        """A exportação traz o username e o email da conta."""
        import json

        resp = auth_client.get("/api/auth/export-data/")
        data = json.loads(resp.content)

        assert data["account"]["username"] == verified_user.username
        assert data["account"]["email"] == verified_user.email

    def test_inclui_historico_de_exames_completo(
        self, auth_client, verified_user,
    ):
        """
        O histórico de exames sai com o nível e com todas as notas por
        componente, incluindo o transcrito do Speaking.
        """
        import json

        ExamSession.objects.create(
            user=verified_user, level="B1", variant="UK", status="completed",
            certified_level="B1", passed=True,
            reading_score=80.0, use_of_english_score=75.0, writing_score=70.0,
            listening_score=85.0, speaking_score=78.0,
            speaking_transcript="This is what I said in the exam.",
        )

        resp = auth_client.get("/api/auth/export-data/")
        data = json.loads(resp.content)

        assert len(data["exam_history"]) == 1
        assert data["exam_history"][0]["level"] == "B1"
        assert data["exam_history"][0]["speaking_transcript"] == (
            "This is what I said in the exam."
        )

    def test_inclui_progress_checks_sem_rebentar(
        self, auth_client, verified_user, curriculum_unit,
    ):
        """
        O histórico de Progress Checks sai com a nota e com a data de início,
        que nestas sessões é um campo próprio e não a data de criação.
        """
        import json

        ProgressCheckSession.objects.create(
            user=verified_user, unit=curriculum_unit, variant="UK",
            status="completed", score=88.0, passed=True,
        )

        resp = auth_client.get("/api/auth/export-data/")
        assert resp.status_code == 200
        data = json.loads(resp.content)

        assert len(data["progress_check_history"]) == 1
        assert data["progress_check_history"][0]["score"] == 88.0
        assert "started_at" in data["progress_check_history"][0]

    def test_inclui_vocabulario(self, auth_client, verified_user):
        """A exportação traz as palavras guardadas pelo aluno."""
        import json

        VocabularyEntry.objects.create(
            user=verified_user, word="ubiquitous", level="B2", variant="UK",
        )

        resp = auth_client.get("/api/auth/export-data/")
        data = json.loads(resp.content)

        assert len(data["vocabulary"]) == 1
        assert data["vocabulary"][0]["word"] == "ubiquitous"

    def test_inclui_os_exercicios_do_practice_concluidos(
        self, auth_client, verified_user, curriculum_unit,
    ):
        """
        A conclusão de um exercício do banco sai no export, como a tentativa:
        é um registo de aprendizagem do aluno e não conteúdo do curso.
        """
        import json

        from api.models import PracticeCompletion, PracticeExercise

        exercise = PracticeExercise.objects.create(
            unit=curriculum_unit, variant="UK", skill="grammar",
            exercise_type="gap_multiple_choice", content={"topic": "Present simple"},
            fixture_key="my_grammar/A1/uk/unit_1/present_simple_01.txt",
        )
        PracticeCompletion.objects.create(user=verified_user, exercise=exercise)

        resp = auth_client.get("/api/auth/export-data/")
        data = json.loads(resp.content)

        assert len(data["practice_completions"]) == 1
        linha = data["practice_completions"][0]
        assert linha["exercise_id"] == exercise.id
        assert linha["skill"] == "grammar"
        assert linha["unit_code"] == "a1-u1"
        assert "completed_at" in linha

    def test_o_json_nunca_leva_audio_dentro(self, auth_client, verified_user):
        """
        O JSON do export não leva áudio nenhum: nem o das avaliações, que já
        não é guardado, nem o das lições, que vai no ZIP quando é pedido.
        """
        from django.core.files.storage import default_storage
        import json

        path = f"exam_recordings/{verified_user.id}/123/1-1.webm"
        default_storage.save(path, ContentFile(b"fake binary audio content"))

        resp = auth_client.get("/api/auth/export-data/")
        data = json.loads(resp.content)

        assert b"fake binary audio content" not in resp.content
        # O caminho no storage também não: não diz nada ao aluno e descreve a
        # arrumação do servidor.
        assert path not in resp.content.decode()
        assert isinstance(data["speaking_assessment_recordings"], str)


@pytest.mark.django_db
class ExportArchiveTests:
    """
    O export com as gravações: um ZIP com o `data.json` e o áudio decifrado.

    A encriptação em repouso protege o disco, não o dono dos dados: o export
    corre autenticado como ele e entrega-lhe o áudio legível.
    """

    @pytest.fixture
    def recording_settings(self, settings, tmp_path):
        """MEDIA_ROOT temporário e chave Fernet de teste."""
        from cryptography.fernet import Fernet

        settings.MEDIA_ROOT = str(tmp_path)
        settings.AUDIO_ENCRYPTION_KEY = Fernet.generate_key().decode()
        return settings

    def _recording(self, user):
        """Uma gravação de leitura encriptada, como o save a escreve."""
        from api.core.audio_encryption import encrypt_audio

        recording = AudioRecording.objects.create(
            user=user, unit_code="a1-u1", variant="UK", recording_type="reading",
            step="reading", order=1, mime_type="audio/webm", duration=4.0,
        )
        recording.audio_file.save(
            "reading_1.webm", ContentFile(encrypt_audio(b"a minha leitura")), save=True,
        )
        return recording

    def test_sem_o_parametro_devolve_o_json_de_sempre(self, auth_client):
        """O export sem gravações continua a ser um JSON."""
        response = auth_client.get("/api/auth/export-data/")
        assert response.status_code == 200
        assert response["Content-Type"] == "application/json"

    def test_com_recordings_devolve_um_zip_com_o_audio_decifrado(
        self, auth_client, verified_user, recording_settings,
    ):
        """O ZIP leva o `data.json` e a gravação pronta a ouvir."""
        import io as _io
        import json
        import zipfile

        self._recording(verified_user)
        response = auth_client.get("/api/auth/export-data/?recordings=1")
        assert response.status_code == 200
        assert response["Content-Type"] == "application/zip"

        archive = zipfile.ZipFile(_io.BytesIO(b"".join(response.streaming_content)))
        names = archive.namelist()
        assert "data.json" in names
        [member] = [name for name in names if name.startswith("recordings/")]
        assert archive.read(member) == b"a minha leitura"

        data = json.loads(archive.read("data.json"))
        [metadata] = data["audio_recordings_metadata"]
        assert metadata["file"] == member

    def test_o_json_diz_que_o_audio_das_avaliacoes_nao_existe(self, auth_client):
        """
        A ausência do áudio do exame é dita, não omitida: sem isso lê-se como
        uma falta do export em vez de uma decisão sobre o que se guarda.
        """
        import json

        data = json.loads(auth_client.get("/api/auth/export-data/").content)
        assert "speaking_exam_recordings" not in data
        assert "apagadas" in data["speaking_assessment_recordings"]

    def test_o_export_nao_leva_as_definicoes_do_dicionario(
        self, auth_client, verified_user,
    ):
        """
        Do vocabulário sai a escolha do aluno, não o verbete: as definições e os
        exemplos são conteúdo licenciado de terceiros.
        """
        import json

        VocabularyEntry.objects.create(
            user=verified_user, word="beam", level="C2", variant="UK",
            definitions=["to smile broadly"], examples=["She beamed at me."],
            details={"phonetic": "/biːm/"},
        )
        data = json.loads(auth_client.get("/api/auth/export-data/").content)
        [entry] = data["vocabulary"]
        assert entry["word"] == "beam"
        assert set(entry) == {"word", "level", "variant", "created_at"}
