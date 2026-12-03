"""
tests/services/test_image_alts.py

As descrições das imagens das tarefas do exame e do Progress Check
(management/commands/_image_alts.py): o ficheiro image_alt.json de cada pasta
de opção, validado e com a chave no formato do conteúdo; e, para todas as
fixtures, cada imagem das tarefas de Speaking e de Writing tem descrição.
"""
import json
import tempfile
from pathlib import Path

from api.management.commands._image_alts import IMAGE_ALT_FILE, load_image_alts

# A raiz das fixtures do exame e do Progress Check.
FIXTURES = Path(__file__).resolve().parents[2] / "api" / "fixtures" / "dashboard" / "roadmap"
# As extensões que contam como imagem.
IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp"}


def _folder(files: dict) -> Path:
    """Pasta temporária com os ficheiros indicados, para servir de pasta de opção."""
    folder = Path(tempfile.mkdtemp())
    for name, text in files.items():
        (folder / name).write_text(text, encoding="utf-8")
    return folder


class LoadImageAltsTests:
    """A leitura do ficheiro de descrições de uma pasta de opção."""
    def test_sem_ficheiro_nada(self):
        """Uma pasta sem ficheiro de descrições não dá descrição nenhuma."""
        assert load_image_alts(_folder({}), "B1/uk/speaking/exercise_2/option_1") == {}

    def test_chave_no_formato_do_conteudo(self):
        """
        A chave devolvida é o caminho da imagem no conteúdo ("<media_base>/<ficheiro>") e o texto vem sem
        espaços à volta.
        """
        folder = _folder({"1A.png": "x", IMAGE_ALT_FILE: json.dumps({"1A.png": " A woman running. "})})
        assert load_image_alts(folder, "B1/uk/speaking/exercise_2/option_1") == {
            "B1/uk/speaking/exercise_2/option_1/1A.png": "A woman running.",
        }

    def test_recusa_imagem_inexistente_e_descricao_vazia(self):
        """
        Recusa uma descrição de uma imagem que não existe na pasta, e uma descrição só com espaços.
        """
        for data in ({"nope.png": "A photo."}, {"1A.png": "  "}):
            folder = _folder({"1A.png": "x", IMAGE_ALT_FILE: json.dumps(data)})
            try:
                load_image_alts(folder, "base")
            except ValueError:
                continue
            raise AssertionError(f"não recusou: {data}")


class FixtureImagesDescribedTests:
    """As descrições das imagens nas fixtures reais do exame e do Progress Check."""
    def test_cada_imagem_das_tarefas_tem_descricao(self):
        """
        Cada imagem das tarefas de Speaking e de Writing do exame e do Progress Check tem uma descrição não
        vazia no ficheiro de descrições da sua pasta.
        """
        missing = []
        for root in ("level_exam", "progress_check"):
            for image in (FIXTURES / root).rglob("*"):
                if image.suffix.lower() not in IMAGE_SUFFIXES:
                    continue
                if "speaking" not in image.parts and "writing" not in image.parts:
                    continue
                alts_file = image.parent / IMAGE_ALT_FILE
                alts = json.loads(alts_file.read_text(encoding="utf-8")) if alts_file.exists() else {}
                if not alts.get(image.name, "").strip():
                    missing.append(str(image.relative_to(FIXTURES)))
        assert missing == []

    def test_os_ficheiros_de_descricoes_sao_validos(self):
        """
        Todos os ficheiros de descrições das fixtures passam na validação do loader e não ficam vazios.
        """
        for alts_file in FIXTURES.rglob(IMAGE_ALT_FILE):
            assert load_image_alts(alts_file.parent, "base")
