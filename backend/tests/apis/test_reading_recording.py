"""
tests/apis/test_reading_recording.py

Testes HTTP da gravação do aluno a ler o texto do Reading
(api/views/user/audio_recordings.py, api/services/user/audio_recordings.py):
gravar, gravar de novo, ouvir e apagar, e a resposta JSON 500 de uma
excepção não tratada (api/core/exception_handlers.py). BD real (Postgres,
via pytest-django), com MEDIA_ROOT temporário e uma chave de encriptação de
teste.
"""
import pytest
from cryptography.fernet import Fernet
from django.core.files.storage import default_storage
from django.core.files.uploadedfile import SimpleUploadedFile

from api.models import AudioRecording

# Os endpoints de gravar e de apagar.
SAVE_URL = "/api/recordings/save/"
DELETE_URL = "/api/recordings/delete/"


@pytest.fixture
def recording_settings(settings, tmp_path):
    """MEDIA_ROOT temporário e chave Fernet de teste."""
    settings.MEDIA_ROOT = str(tmp_path)
    settings.AUDIO_ENCRYPTION_KEY = Fernet.generate_key().decode()
    return settings


def _save(client, audio: bytes, duration: str = "3.5"):
    """
    Envia uma gravação do Reading da unidade a1-u1, na edição britânica, com a duração indicada.
    """
    upload = SimpleUploadedFile("reading.webm", audio, content_type="audio/webm")
    return client.post(
        SAVE_URL,
        {"audio": upload, "unit_id": "a1-u1", "variant": "UK", "duration": duration},
        format="multipart",
    )


@pytest.mark.django_db
class ReadingRecordingTests:
    """Os endpoints da gravação do aluno a ler o texto do Reading."""
    def test_gravar_de_novo_substitui_o_ficheiro_e_mantem_o_id(
        self, auth_client, verified_user, curriculum_unit, recording_settings,
        django_capture_on_commit_callbacks,
    ):
        """
        Gravar de novo mantém a mesma linha e o mesmo id, actualiza a duração, escreve um ficheiro novo e
        apaga o anterior; ouvir devolve o áudio da segunda gravação, sem ficar em cache.
        """
        with django_capture_on_commit_callbacks(execute=True):
            first = _save(auth_client, b"primeira gravacao")
        assert first.status_code == 200
        first_name = AudioRecording.objects.get(pk=first.data["id"]).audio_file.name

        with django_capture_on_commit_callbacks(execute=True):
            second = _save(auth_client, b"segunda gravacao", duration="7")
        assert second.status_code == 200
        assert second.data["id"] == first.data["id"]
        assert second.data["duration"] == 7

        recording = AudioRecording.objects.get(pk=second.data["id"])
        assert AudioRecording.objects.filter(user=verified_user, recording_type="reading").count() == 1
        assert recording.audio_file.name != first_name
        assert not default_storage.exists(first_name)
        assert default_storage.exists(recording.audio_file.name)

        play = auth_client.get(f"/api/recordings/reading/{recording.id}/play/")
        assert play.status_code == 200
        assert play.content == b"segunda gravacao"
        assert play["Cache-Control"] == "no-store"

    def test_o_ficheiro_em_disco_esta_encriptado(
        self, auth_client, curriculum_unit, recording_settings,
    ):
        """O ficheiro guardado em storage não contém o áudio em claro."""
        response = _save(auth_client, b"audio em claro")
        recording = AudioRecording.objects.get(pk=response.data["id"])
        with recording.audio_file.open("rb") as stored:
            assert b"audio em claro" not in stored.read()

    def test_falha_ao_gravar_a_linha_mantem_a_gravacao_anterior_e_responde_json(
        self, auth_client, curriculum_unit, recording_settings, monkeypatch,
        django_capture_on_commit_callbacks,
    ):
        """
        Se a gravação da linha falhar, a resposta é 500 em JSON com o formato de erro da API, a gravação
        anterior fica intacta e nenhum ficheiro novo sobra em storage.
        """
        with django_capture_on_commit_callbacks(execute=True):
            first = _save(auth_client, b"primeira gravacao")
        recording = AudioRecording.objects.get(pk=first.data["id"])
        old_name = recording.audio_file.name
        files_before = set(default_storage.listdir("recordings")[1])

        def failing_save(self, *args, **kwargs):
            """Levanta um erro de escrita em disco no lugar da gravação da linha."""
            raise OSError("disco cheio")

        monkeypatch.setattr(AudioRecording, "save", failing_save)
        response = _save(auth_client, b"segunda gravacao")
        monkeypatch.undo()

        assert response.status_code == 500
        assert response.data == {"message": "Internal server error.", "code": "internal_error", "extra": {}}
        assert response["Content-Type"].startswith("application/json")
        assert AudioRecording.objects.get(pk=recording.pk).audio_file.name == old_name
        assert default_storage.exists(old_name)
        assert set(default_storage.listdir("recordings")[1]) == files_before

    def test_apagar_remove_a_linha_e_o_ficheiro(
        self, auth_client, curriculum_unit, recording_settings,
        django_capture_on_commit_callbacks,
    ):
        """Apagar remove a linha da base de dados e o ficheiro de storage."""
        response = _save(auth_client, b"gravacao")
        recording = AudioRecording.objects.get(pk=response.data["id"])
        name = recording.audio_file.name

        with django_capture_on_commit_callbacks(execute=True):
            deleted = auth_client.post(DELETE_URL, {"recording_id": recording.id}, format="json")
        assert deleted.status_code == 200
        assert not AudioRecording.objects.filter(pk=recording.pk).exists()
        assert not default_storage.exists(name)

    def test_apagar_gravacao_inexistente_responde_404(self, auth_client, recording_settings):
        """Apagar uma gravação que não existe devolve 404 no formato de erro da API."""
        response = auth_client.post(DELETE_URL, {"recording_id": 999999}, format="json")
        assert response.status_code == 404
        assert set(response.data) == {"message", "code", "extra"}

    def test_audio_vazio_devolve_audio_missing(self, auth_client, curriculum_unit, recording_settings):
        """Um envio sem áudio devolve 400 com o código "audio_missing"."""
        response = _save(auth_client, b"")
        assert response.status_code == 400
        assert response.data["code"] == "audio_missing"
