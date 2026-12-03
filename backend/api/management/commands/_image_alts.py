"""
api/management/commands/_image_alts.py

As descrições das imagens das tarefas do exame e do Progress Check (o texto
alternativo, FLUXO 2.15 AC-13). Cada pasta de opção pode ter um
`image_alt.json` ao lado do `.txt`:

    {"1A.png": "A woman running across a bridge over a canal in a town."}

Os loaders (load_exam_exercises.py, load_progress_check_exercises.py) juntam-no
ao conteúdo como `content["image_alts"]`, com a chave igual ao caminho da
imagem gravado no conteúdo ("<media_base>/<ficheiro>"), e o browser usa-o como
`alt`. Sem descrição, o browser usa o texto genérico do componente.

Em inglês: as avaliações correm com a interface em inglês.
"""
from __future__ import annotations

import json
from pathlib import Path

# Nome do ficheiro de descrições dentro de cada pasta de opção.
IMAGE_ALT_FILE = "image_alt.json"
# Comprimento máximo de uma descrição.
MAX_ALT_LENGTH = 400


def load_image_alts(option_dir: Path, media_base: str, media_dir: Path | None = None) -> dict[str, str]:
    """
    As descrições da pasta da opção, com a chave no formato do conteúdo.

    Raises:
        ValueError: o ficheiro não é um objecto {ficheiro: texto}, uma
        descrição está vazia ou é longa demais, ou refere uma imagem que não
        existe na pasta da opção nem na pasta de media.
    """
    path = option_dir / IMAGE_ALT_FILE
    if not path.exists():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path}: tem de ser um objecto {{ficheiro: descrição}}")
    alts: dict[str, str] = {}
    for filename, text in data.items():
        if not isinstance(text, str) or not text.strip():
            raise ValueError(f"{path}: descrição vazia para {filename}")
        if len(text) > MAX_ALT_LENGTH:
            raise ValueError(f"{path}: descrição de {filename} com mais de {MAX_ALT_LENGTH} caracteres")
        exists = (option_dir / filename).exists() or (media_dir is not None and (media_dir / filename).exists())
        if not exists:
            raise ValueError(f"{path}: a imagem {filename} não existe")
        alts[f"{media_base}/{filename}"] = text.strip()
    return alts
