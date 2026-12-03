"""
tests/apis/test_saved_sections_and_study_time_api.py

As secções guardadas (/api/practice/saved-sections/) e o relógio de estudo
(/api/progress/study-ping/), com a base de dados real (Postgres, via
pytest-django).
"""
import pytest

from api.models import ReferenceSheet, SavedSection, UserProgress

# Uma ficha de vocabulário com duas secções.
SHEET = {
    "title": "Vocabulary",
    "sections": [
        {"id": "countries", "title": "Countries", "blocks": [{"type": "text", "text": "Spain"}]},
        {"id": "numbers", "title": "Numbers", "blocks": [{"type": "text", "text": "one"}]},
    ],
}


@pytest.fixture
def sheet(curriculum_unit):
    """A ficha de vocabulário da unidade, com duas secções."""
    return ReferenceSheet.objects.create(unit=curriculum_unit, variant="UK", skill="vocabulary", content=SHEET)


@pytest.mark.django_db
class SavedSectionsApiTests:
    """Os endpoints das secções guardadas."""
    URL = "/api/practice/saved-sections/"

    def _save(self, client, section="countries"):
        """
        Guarda a secção indicada da ficha de vocabulário da unidade a1-u1, na edição britânica.
        """
        return client.post(self.URL, {"variant": "UK", "unit_code": "a1-u1", "skill": "vocabulary",
                                      "section": section}, format="json")

    def test_guardar_listar_e_retirar(self, auth_client, sheet):
        """
        Guardar devolve 201 com o conteúdo da secção; guardar a mesma outra vez devolve 200 e o mesmo id;
        listar traz a secção; retirar devolve 204 e apaga a linha.
        """
        created = self._save(auth_client)
        assert created.status_code == 201
        assert created.data["section"]["title"] == "Countries"
        again = self._save(auth_client)
        assert again.status_code == 200 and again.data["id"] == created.data["id"]

        listed = auth_client.get(self.URL, {"variant": "UK"})
        assert [item["section_id"] for item in listed.data["sections"]] == ["countries"]

        removed = auth_client.delete(f"{self.URL}{created.data['id']}/")
        assert removed.status_code == 204
        assert not SavedSection.objects.exists()

    def test_lista_pela_ordem_da_ficha_e_le_o_conteudo_no_momento(self, auth_client, sheet):
        """
        A lista sai pela ordem das secções na ficha, e não pela ordem em que foram guardadas; o conteúdo é
        lido da ficha no momento, por isso uma correcção à ficha aparece já corrigida.
        """
        self._save(auth_client, "numbers")
        self._save(auth_client, "countries")
        sheet.content = {**SHEET, "sections": [{**SHEET["sections"][0], "title": "Countries (corrigido)"},
                                               SHEET["sections"][1]]}
        sheet.save()
        items = auth_client.get(self.URL, {"variant": "UK"}).data["sections"]
        assert [i["section_id"] for i in items] == ["countries", "numbers"]
        assert items[0]["section"]["title"] == "Countries (corrigido)"

    def test_seccao_que_deixou_de_existir_nao_aparece(self, auth_client, sheet):
        """Uma secção guardada que saiu da ficha não aparece na lista."""
        self._save(auth_client, "numbers")
        sheet.content = {**SHEET, "sections": SHEET["sections"][:1]}
        sheet.save()
        assert auth_client.get(self.URL, {"variant": "UK"}).data["sections"] == []

    def test_seccao_inexistente_da_404(self, auth_client, sheet):
        """Guardar uma secção que a ficha não tem devolve 404 com o código próprio."""
        response = self._save(auth_client, "nope")
        assert response.status_code == 404
        assert response.data["code"] == "saved_section_not_found"

    def test_nao_retira_a_de_outro_aluno(self, auth_client, sheet, superuser):
        """Retirar uma secção guardada por outro aluno devolve 404 e a linha fica."""
        other = SavedSection.objects.create(user=superuser, unit=sheet.unit, variant="UK", skill="vocabulary",
                                            section_id="countries")
        assert auth_client.delete(f"{self.URL}{other.id}/").status_code == 404
        assert SavedSection.objects.filter(id=other.id).exists()


@pytest.mark.django_db
class StudyPingApiTests:
    """O endpoint do relógio de estudo."""
    URL = "/api/progress/study-ping/"

    def test_soma_o_tempo_confirmado(self, auth_client, progress):
        """Os segundos enviados são creditados e somados ao total de estudo."""
        response = auth_client.post(self.URL, {"seconds": 30, "timezone": "Europe/Lisbon"}, format="json")
        assert response.status_code == 200
        assert response.data["credited"] == 30
        assert UserProgress.objects.get(pk=progress.pk).total_study_seconds == 30

    def test_recusa_segundos_fora_dos_limites(self, auth_client, progress):
        """Segundos negativos ou grandes demais devolvem 400."""
        assert auth_client.post(self.URL, {"seconds": -1}, format="json").status_code == 400
        assert auth_client.post(self.URL, {"seconds": 99999}, format="json").status_code == 400

    def test_exige_autenticacao(self, api_client):
        """Sem autenticação, o envio devolve 401."""
        assert api_client.post(self.URL, {"seconds": 30}, format="json").status_code == 401


@pytest.mark.django_db
class ExportNewDataTests:
    """O que a exportação de dados leva destas funcionalidades."""
    def test_exportacao_inclui_os_dados_novos(self, auth_client, verified_user, sheet, progress):
        """
        A exportação traz as secções guardadas, os dias de estudo, as tentativas de aprendizagem, o estado de
        moderação do free talk, o fuso do perfil e a hora do último estudo.
        """
        import json

        from api.models import FreeTalkModeration, LearningAttempt, StudyDay

        auth_client.post("/api/practice/saved-sections/", {"variant": "UK", "unit_code": "a1-u1",
                                                           "skill": "vocabulary", "section": "countries"},
                         format="json")
        auth_client.post("/api/progress/study-ping/", {"seconds": 30}, format="json")
        LearningAttempt.objects.create(user=verified_user, item_type="grammar", item_key="bank:1",
                                       correct=True, score=4, max_score=4, source="verified")
        FreeTalkModeration.objects.create(user=verified_user, warnings=["2026-09-22T10:00:00+00:00"])

        data = json.loads(auth_client.get("/api/auth/export-data/").content)
        assert data["saved_sections"][0]["section_id"] == "countries"
        assert data["study_days"][0]["seconds"] == 30 and StudyDay.objects.count() == 1
        assert data["learning_attempts"][0]["item_key"] == "bank:1"
        assert data["free_talk_moderation"]["warnings"] == ["2026-09-22T10:00:00+00:00"]
        # O ping sem fuso não o muda; o do perfil vai na exportação.
        assert "timezone" in data["account"]
        assert data["progress"][0]["last_study_at"] is not None


@pytest.mark.django_db
class InterestsMinimumTests:
    """O mínimo de dois interesses no perfil."""
    def test_menos_de_dois_interesses_da_400_com_codigo(self, auth_client):
        """Um só interesse devolve 400 com o código de validação do campo."""
        response = auth_client.patch("/api/auth/me/", {"interests": ["music"]}, format="json")
        assert response.status_code == 400
        assert response.data["extra"]["field_codes"]["interests"] == ["interests_too_few"]

    def test_repetidos_contam_uma_vez(self, auth_client):
        """
        O mesmo interesse repetido, com espaços à volta, conta uma vez só: continuam a faltar interesses.
        """
        response = auth_client.patch("/api/auth/me/", {"interests": ["music", " music "]}, format="json")
        assert response.status_code == 400

    def test_dois_interesses_sao_aceites(self, auth_client):
        """Dois interesses diferentes são aceites."""
        response = auth_client.patch("/api/auth/me/", {"interests": ["music", "travel"]}, format="json")
        assert response.status_code == 200
