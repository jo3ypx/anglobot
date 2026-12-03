"""
tests/apis/test_speaking_recording_privacy.py

Testes HTTP da privacidade das gravações de voz do aluno
(api/services/user/audio_recordings.py, api/selectors/user/audio_recordings.py
e api/services/user/assessment_recordings.py).

Cada teste prende uma regra: nenhuma gravação de voz fica em claro no disco,
nenhuma é servida pelo URL do storage, e nenhuma é lida por quem não a gravou.

BD real (Postgres, via pytest-django), com MEDIA_ROOT temporário e uma chave de
encriptação de teste.
"""
import pytest
from cryptography.fernet import Fernet
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.core.files.uploadedfile import SimpleUploadedFile

from api.models import AudioRecording

SAVE_URL = "/api/recordings/save/"


@pytest.fixture
def recording_settings(settings, tmp_path):
    """MEDIA_ROOT temporário e chave Fernet de teste."""
    settings.MEDIA_ROOT = str(tmp_path)
    settings.AUDIO_ENCRYPTION_KEY = Fernet.generate_key().decode()
    return settings


def _save_speaking(client, audio: bytes):
    """Envia uma gravação da parte oral da unidade a1-u1, na edição britânica."""
    upload = SimpleUploadedFile("speaking.webm", audio, content_type="audio/webm")
    return client.post(
        SAVE_URL,
        {
            "audio": upload, "unit_id": "a1-u1", "variant": "UK",
            "recording_type": "speaking", "step": "speaking",
            "exercise_key": "speaking:a1-u1", "duration": "4",
        },
        format="multipart",
    )


@pytest.mark.django_db
class SpeakingRecordingPrivacyTests:
    """As gravações da parte oral, em disco e na resposta da API."""

    def test_o_ficheiro_da_parte_oral_esta_encriptado_em_disco(
        self, auth_client, curriculum_unit, recording_settings,
    ):
        """
        O ficheiro guardado não contém o áudio em claro.

        A transcrição corre sobre o upload do pedido, num ficheiro temporário,
        e nunca sobre o ficheiro guardado: não há caminho de funcionamento que
        precise de voz em claro no disco.
        """
        response = _save_speaking(auth_client, b"audio em claro")
        assert response.status_code == 200

        recording = AudioRecording.objects.get(pk=response.data["id"])
        with recording.audio_file.open("rb") as stored:
            on_disk = stored.read()
        assert b"audio em claro" not in on_disk
        # Prefixo de um token Fernet: a versão 0x80 em base64url.
        assert on_disk.startswith(b"gAAAAA")

    def test_a_listagem_nunca_devolve_o_url_do_storage(
        self, auth_client, curriculum_unit, recording_settings,
    ):
        """
        `audio_file` vem a None e `play_url` aponta para o endpoint autenticado,
        em todos os tipos de gravação.

        Um URL do storage é servido sem autenticação nenhuma e o nome do
        ficheiro é previsível (speaking_<id do aluno>_<unidade>_<variante>_<n>
        .webm): basta adivinhar um para ouvir a voz de outro aluno.
        """
        saved = _save_speaking(auth_client, b"a minha voz")
        assert saved.status_code == 200

        listing = auth_client.get("/api/recordings/?unit_id=a1-u1&variant=UK&step=speaking")
        assert listing.status_code == 200
        assert listing.data, "a gravação devia aparecer na listagem"
        for row in listing.data:
            assert row["audio_file"] is None
            assert row["play_url"] == f"/api/recordings/{row['id']}/play/"

    def test_ouvir_devolve_o_audio_decifrado_e_sem_cache(
        self, auth_client, curriculum_unit, recording_settings,
    ):
        """O endpoint de ouvir decifra, devolve o áudio original e proíbe a cache."""
        saved = _save_speaking(auth_client, b"a minha voz")
        play = auth_client.get(f"/api/recordings/{saved.data['id']}/play/")

        assert play.status_code == 200
        assert play.content == b"a minha voz"
        assert play["Cache-Control"] == "no-store"

    def test_outro_aluno_nao_ouve_a_gravacao(
        self, auth_client, curriculum_unit, recording_settings, django_user_model,
    ):
        """
        Um aluno com sessão iniciada que peça o id de uma gravação de outro
        leva 404 — o mesmo que levaria se ela não existisse.
        """
        from rest_framework.test import APIClient
        from rest_framework_simplejwt.tokens import RefreshToken

        saved = _save_speaking(auth_client, b"a minha voz")

        intruder = django_user_model.objects.create_user(
            username="intruso", email="intruso@exemplo.pt", password="x7!Qw2zP9kLm",
        )
        other_client = APIClient()
        other_client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(intruder).access_token}",
        )

        response = other_client.get(f"/api/recordings/{saved.data['id']}/play/")
        assert response.status_code == 404


@pytest.mark.django_db
class ClarityVerdictTests:
    """
    O botão "Analisar a minha pronúncia" tem sempre alguma coisa para dizer.

Sem o motivo ao lado do veredicto, um "não sei" chega ao ecrã como um nulo
    indistinguível de "ainda não analisada" e a linha não muda ao clique. O
    guarda da duração mínima só se aplica a uma gravação que traga duração, por
    isso a duração medida e o motivo andam juntos.
    """

    def test_uma_gravacao_curta_diz_que_e_curta(
        self, auth_client, verified_user, curriculum_unit, recording_settings,
    ):
        """Abaixo do mínimo, o veredicto é None **com** o motivo "too_short"."""
        from api.services.user.audio_recordings import recording_clarity, speaking_recording_save

        recording = speaking_recording_save(
            user=verified_user, unit_id="a1-u1", variant="UK", raw_bytes=b"curta",
            mime_type="audio/webm", duration=0.5, exercise_key="speaking:a1-u1",
        )
        result = recording_clarity(user=verified_user, recording_id=recording.id)
        assert result == {"clear": None, "reason": "too_short"}

    def test_o_endpoint_devolve_o_motivo_ao_lado_do_veredicto(
        self, auth_client, curriculum_unit, recording_settings,
    ):
        """A resposta HTTP leva as duas chaves, para a tabela ter o que mostrar."""
        upload = SimpleUploadedFile("speaking.webm", b"curta", content_type="audio/webm")
        saved = auth_client.post(
            SAVE_URL,
            {
                "audio": upload, "unit_id": "a1-u1", "variant": "UK",
                "recording_type": "speaking", "duration": "0.5",
            },
            format="multipart",
        )
        response = auth_client.post(f"/api/recordings/{saved.data['id']}/clarity/")
        assert response.status_code == 200
        assert response.data["clear"] is None
        assert response.data["reason"] == "too_short"


@pytest.mark.django_db
class AssessmentRecordingsArePurgedTests:
    """
    As gravações de Speaking do exame e do Progress Check não se guardam.

    Servem a nota de pronúncia, calculada no momento, e saem do disco a seguir:
    ficheiros de voz a acumular para uma avaliação que já está escrita no
    feedback são risco sem contrapartida. Cada teste tapa um caminho pelo qual
    uma tentativa pode deixar áudio para trás.
    """

    def _write(self, user, session_id: int, name: str = "3-1.webm") -> str:
        """Escreve uma gravação encriptada onde o exame a guardaria."""
        from api.core.audio_encryption import encrypt_audio

        return default_storage.save(
            f"exam_recordings/{user.id}/{session_id}/{name}",
            ContentFile(encrypt_audio(b"resposta do speaking")),
        )

    def _session(self, user, status: str = "in_progress"):
        """Uma sessão de exame do aluno."""
        from api.models import ExamSession

        return ExamSession.objects.create(
            user=user, level="A1", variant="UK", status=status,
        )

    def test_abandonar_a_tentativa_apaga_as_gravacoes(
        self, verified_user, recording_settings,
    ):
        """
        Uma tentativa abandonada a meio do Speaking deixa gravações que já
        ninguém vai avaliar; sem isto ficam em disco para sempre.
        """
        from api.services.exam.exam import exam_abandon

        session = self._session(verified_user)
        name = self._write(verified_user, session.id)
        assert default_storage.exists(name)

        exam_abandon(user=verified_user, session_id=session.id, reason="tab_switch")
        assert not default_storage.exists(name)

    def test_apagar_e_idempotente_e_nao_falha_sem_gravacoes(
        self, verified_user, recording_settings,
    ):
        """
        Chamar duas vezes, ou numa tentativa sem Speaking, devolve zero em vez
        de rebentar: a função é chamada de cinco sítios de propósito.
        """
        from api.services.user.assessment_recordings import exam_recordings_purge

        session = self._session(verified_user)
        self._write(verified_user, session.id)

        assert exam_recordings_purge(user_id=verified_user.id, session_id=session.id) == 1
        assert exam_recordings_purge(user_id=verified_user.id, session_id=session.id) == 0
        assert exam_recordings_purge(user_id=verified_user.id, session_id=999999) == 0

    def test_apagar_so_toca_na_pasta_daquela_sessao(
        self, verified_user, recording_settings,
    ):
        """
        As gravações de outra tentativa do mesmo aluno ficam onde estão — as
        pastas são por sessão e o limpar de uma não pode arrastar a outra.
        """
        from api.services.user.assessment_recordings import exam_recordings_purge

        first, second = self._session(verified_user), self._session(verified_user)
        keep = self._write(verified_user, second.id)
        self._write(verified_user, first.id)

        exam_recordings_purge(user_id=verified_user.id, session_id=first.id)
        assert default_storage.exists(keep)

    def test_as_gravacoes_do_progress_check_usam_a_sua_propria_pasta(
        self, verified_user, recording_settings,
    ):
        """
        Limpar um exame não toca no Progress Check com o mesmo id de sessão.
        As duas tabelas têm chaves primárias independentes, por isso os ids
        coincidem com frequência e as raízes separadas são o que impede uma
        tentativa de apagar o áudio da outra.
        """
        from api.core.audio_encryption import encrypt_audio
        from api.services.user.assessment_recordings import exam_recordings_purge

        session = self._session(verified_user)
        self._write(verified_user, session.id)
        other = default_storage.save(
            f"progress_check_recordings/{verified_user.id}/{session.id}/3-1.webm",
            ContentFile(encrypt_audio(b"outra avaliacao")),
        )

        exam_recordings_purge(user_id=verified_user.id, session_id=session.id)
        assert default_storage.exists(other)
