"""
backend/run_tests.py

Corre todos os testes do backend de uma vez e escreve o resultado num ficheiro
de texto, separado por ficheiro de teste, para ser lido ou enviado tal como
está.

Uso (a partir da pasta backend/):

    python run_tests.py                     # tudo
    python run_tests.py tests/services      # só uma pasta ou ficheiro
    python run_tests.py -k practice         # qualquer opção do pytest passa à frente
    python run_tests.py --saida C:\\temp\\r.txt   # outro destino

Sem --saida, o relatório vai para o Desktop do utilizador
("anglobot-testes-backend.txt"); se o Desktop não existir, fica na pasta
actual. O ficheiro tem três partes: o resumo com os totais, uma secção por
ficheiro de teste (com os testes que falharam e a mensagem de cada um) e, no
fim, a saída completa do pytest.

O pytest corre uma única vez, com a configuração de backend/pytest.ini
(DJANGO_SETTINGS_MODULE, --reuse-db, -v, --tb=short): a base de dados de
testes é preparada uma vez só, em vez de uma por ficheiro. O código de saída
é o do pytest, para servir em scripts.
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ElementTree
from datetime import datetime
from pathlib import Path

# A pasta onde este ficheiro está, que é a partir de onde o pytest corre.
BACKEND_DIR = Path(__file__).resolve().parent
# O nome do relatório escrito no destino por omissão.
REPORT_NAME = "anglobot-testes-backend.txt"


def report_path(args: list[str]) -> tuple[Path, list[str]]:
    """
    Destino do relatório e os argumentos que sobram para o pytest.

    `--saida <caminho>` escolhe o destino; sem ele, o Desktop do utilizador
    (Windows, Linux ou macOS) e, se não existir, a pasta actual.
    """
    rest = list(args)
    if "--saida" in rest:
        index = rest.index("--saida")
        if index + 1 >= len(rest):
            raise SystemExit("--saida precisa do caminho do ficheiro")
        destination = Path(rest[index + 1]).expanduser()
        del rest[index:index + 2]
        return destination, rest

    home = Path(os.environ.get("USERPROFILE") or Path.home())
    for name in ("Desktop", "Área de Trabalho", "Ambiente de Trabalho"):
        desktop = home / name
        if desktop.is_dir():
            return desktop / REPORT_NAME, rest
    return Path.cwd() / REPORT_NAME, rest


def run_pytest(extra: list[str], junit: Path) -> tuple[int, str]:
    """Corre o pytest uma vez e devolve o código de saída e a saída completa."""
    command = [sys.executable, "-m", "pytest", f"--junitxml={junit}", *extra]
    print("A correr:", " ".join(command))
    process = subprocess.run(
        command, cwd=BACKEND_DIR, capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    return process.returncode, (process.stdout or "") + (process.stderr or "")


def _file_of(case: ElementTree.Element) -> str:
    """Ficheiro de teste de um caso, pelo atributo `file` ou pelo classname."""
    path = case.get("file")
    if path:
        return path.replace("\\", "/")
    classname = case.get("classname", "")
    parts = classname.split(".")
    # tests.services.test_x.ClasseTests → tests/services/test_x.py
    module = [part for part in parts if not part[:1].isupper()]
    return "/".join(module) + ".py" if module else classname or "?"


def read_results(junit: Path) -> dict[str, dict]:
    """
    Resultado por ficheiro de teste, lido do XML do pytest.

    Returns:
        {ficheiro: {"passed", "failed", "skipped", "errors", "time",
                    "problems": [(teste, estado, mensagem)]}}
    """
    if not junit.exists():
        return {}
    root = ElementTree.parse(junit).getroot()
    files: dict[str, dict] = {}
    for case in root.iter("testcase"):
        name = _file_of(case)
        entry = files.setdefault(name, {
            "passed": 0, "failed": 0, "skipped": 0, "errors": 0, "time": 0.0, "problems": [],
        })
        entry["time"] += float(case.get("time") or 0)

        failure = case.find("failure")
        error = case.find("error")
        skipped = case.find("skipped")
        test_name = f"{case.get('classname', '').split('.')[-1]}::{case.get('name', '')}".strip(":")
        if failure is not None or error is not None:
            node = failure if failure is not None else error
            entry["failed" if failure is not None else "errors"] += 1
            message = (node.get("message") or (node.text or "")).strip().splitlines()
            entry["problems"].append((
                test_name,
                "FALHOU" if failure is not None else "ERRO",
                message[0] if message else "",
            ))
        elif skipped is not None:
            entry["skipped"] += 1
            entry["problems"].append((test_name, "SALTADO", (skipped.get("message") or "").strip()))
        else:
            entry["passed"] += 1
    return files


def write_report(*, destination: Path, files: dict[str, dict], output: str, code: int, extra: list[str]) -> None:
    """Escreve o resumo, uma secção por ficheiro de teste e a saída do pytest."""
    total = {key: sum(entry[key] for entry in files.values()) for key in ("passed", "failed", "skipped", "errors")}
    # Primeiro os ficheiros com problemas, depois os restantes por nome.
    order = sorted(files, key=lambda name: (files[name]["failed"] + files[name]["errors"] == 0, name))

    lines = [
        "AngloBot — testes do backend",
        f"Data: {datetime.now():%Y-%m-%d %H:%M}",
        f"Comando: pytest {' '.join(extra) if extra else '(tudo)'}",
        f"Código de saída do pytest: {code}",
        "",
        f"Total: {total['passed']} passaram | {total['failed']} falharam | "
        f"{total['errors']} erros | {total['skipped']} saltados | {len(files)} ficheiros",
        "",
        "─── Resumo por ficheiro " + "─" * 46,
    ]
    for name in order:
        entry = files[name]
        estado = "OK  " if entry["failed"] + entry["errors"] == 0 else "FALHA"
        lines.append(
            f"{estado} {name}: {entry['passed']} passaram, {entry['failed']} falharam, "
            f"{entry['errors']} erros, {entry['skipped']} saltados ({entry['time']:.1f}s)"
        )
    if not files:
        lines.append("Nenhum teste recolhido — ver a saída do pytest no fim.")

    for name in order:
        entry = files[name]
        if not entry["problems"]:
            continue
        lines += ["", f"─── {name} " + "─" * max(4, 60 - len(name))]
        for test_name, estado, message in entry["problems"]:
            lines.append(f"  {estado}  {test_name}")
            if message:
                lines.append(f"          {message}")

    lines += ["", "─── Saída completa do pytest " + "─" * 41, "", output.rstrip(), ""]

    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    """
    Corre o pytest, escreve o relatório e devolve o código de saída do pytest.

    O código de saída é devolvido tal como veio, para o comando servir em
    scripts: zero quando tudo passou.
    """
    destination, extra = report_path(sys.argv[1:])
    with tempfile.TemporaryDirectory() as folder:
        junit = Path(folder) / "resultados.xml"
        code, output = run_pytest(extra, junit)
        files = read_results(junit)
        write_report(destination=destination, files=files, output=output, code=code, extra=extra)

    total_failed = sum(entry["failed"] + entry["errors"] for entry in files.values())
    total_passed = sum(entry["passed"] for entry in files.values())
    print(f"{total_passed} passaram, {total_failed} falharam, em {len(files)} ficheiros")
    print("Relatório:", destination)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
