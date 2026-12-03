"""
partir_e_provar.py

Parte o código de propósito e confirma que o teste certo falha.

Um teste que passa à primeira não prova nada: pode estar a afirmar o que não
mede. Esta ferramenta faz a prova sozinha: para cada mutação do `mutacoes.py`
guarda o ficheiro, aplica a alteração, corre **só** o teste que a deve apanhar,
repõe o ficheiro e compara o resultado com o que a mutação declara esperar.

Os estados:

    PROVADA    espera falhar e falhou — o teste prende o comportamento.
    LACUNA     espera falhar e passou — o teste não prova o que diz provar.
    ESPERADA   espera passar e passou — equivalência declarada, com a razão
               escrita no campo `nota` da mutação.
    NOTICIA    espera passar e falhou — o código mudou de forma e a nota ficou
               velha. Não é erro, é motivo para reler a nota.
    ERRO       a mutação não se aplicou, ou o teste não chegou a correr.

Os ficheiros são repostos sempre, num `finally`, mesmo com Ctrl+C. Enquanto um
ficheiro está partido existe ao lado dele um `.partir-e-provar.bak`, que é
apagado na reposição: se a ferramenta for morta à bruta, o .bak fica e a corrida
seguinte recusa arrancar em vez de medir um ficheiro já partido.

Corre as duas baterias: `pytest` no backend e `vitest` no frontend.

    python partir_e_provar.py --simular          # não corre testes, só confere
    python partir_e_provar.py
    python partir_e_provar.py --assunto ferrolho
    python partir_e_provar.py --apenas pronunciation
    python partir_e_provar.py --listar

É o `partir-e-provar.ps1` que a chama com o Python do ambiente virtual; chamada
à mão, usa o Python com que for invocada.
"""
from __future__ import annotations

import argparse
import ast
import importlib.util
import pathlib
import re
import subprocess
import sys

AQUI = pathlib.Path(__file__).resolve().parent

PROVADA, LACUNA, ESPERADA, NOTICIA, ERRO = (
    "PROVADA", "LACUNA", "ESPERADA", "NOTICIA", "ERRO")

# Os estados que fazem a ferramenta sair com 1. A `NOTICIA` entra: uma nota de
# equivalência que deixou de ser verdade tem de ser lida, não arquivada.
MAUS = (LACUNA, NOTICIA, ERRO)

SUFIXO_BACKUP = ".partir-e-provar.bak"


# ─── os dados ────────────────────────────────────────────────────────────────

def carrega_mutacoes(caminho: pathlib.Path) -> list[dict]:
    """Importa o `mutacoes.py` pelo caminho, e não pelo sys.path."""
    if not caminho.exists():
        sys.exit(f"não existe o ficheiro das mutações: {caminho}")
    spec = importlib.util.spec_from_file_location("mutacoes", caminho)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return list(modulo.MUTACOES)


def alvos(m: dict) -> list:
    """Os testes de uma mutação, sempre como lista.

    No backend cada alvo é um node id do pytest. No frontend é um par
    (ficheiro, nome do `it`) — e um par sozinho não é uma lista de pares.
    """
    teste = m["teste"]
    if m["projecto"] == "frontend":
        return [teste] if isinstance(teste, tuple) else list(teste)
    return [teste] if isinstance(teste, str) else list(teste)


def nome_do_alvo(m: dict, alvo) -> str:
    return alvo if m["projecto"] == "backend" else f"{alvo[0]} -t {alvo[1]!r}"


def ficheiro_do_alvo(m: dict, alvo) -> str:
    return alvo.split("::")[0] if m["projecto"] == "backend" else alvo[0]


# ─── os ficheiros ────────────────────────────────────────────────────────────

def ler(caminho: pathlib.Path) -> str:
    """Lê sem traduzir fins de linha: o que sair volta a entrar igual."""
    with open(caminho, encoding="utf-8", newline="") as f:
        return f.read()


def escrever(caminho: pathlib.Path, texto: str) -> None:
    """Escreve UTF-8 sem BOM e sem traduzir fins de linha."""
    with open(caminho, "w", encoding="utf-8", newline="") as f:
        f.write(texto)


def ajustar(src: str, velho: str, novo: str):
    """Põe a mutação nos fins de linha do ficheiro e exige ocorrência única.

    As mutações estão escritas com LF; o ficheiro no Windows pode ter CRLF.
    Devolve (velho, novo, erro) com o erro a `None` quando encontrou um só.
    """
    tentativas = [(velho, novo)]
    if "\r\n" in src:
        tentativas.insert(
            0, (velho.replace("\n", "\r\n"), novo.replace("\n", "\r\n")))
    contagens = []
    for v, n in tentativas:
        c = src.count(v)
        contagens.append(c)
        if c == 1:
            return v, n, None
    quantas = max(contagens)
    return None, None, (
        f"o texto a trocar aparece {quantas}x (tem de ser 1); "
        f"procurado: {velho.strip()[:60]!r}")


# ─── a conferência que não corre testes ──────────────────────────────────────

def alvo_existe(raiz: pathlib.Path, m: dict, alvo) -> str | None:
    """Confere que o teste declarado existe mesmo. Devolve o erro ou None."""
    base = raiz / m["projecto"]
    if m["projecto"] == "frontend":
        ficheiro, nome = alvo
        caminho = base / ficheiro
        if not caminho.exists():
            return f"o ficheiro de teste não existe: {ficheiro}"
        # Um `-t` que não casa com nada faz o vitest sair com 1, igual a um
        # teste falhado: sem esta conferência um nome mal escrito passava por
        # mutação provada.
        if nome not in caminho.read_text(encoding="utf-8"):
            return f"não há `it` com este nome em {ficheiro}: {nome!r}"
        return None

    partes = alvo.split("::")
    caminho = base / partes[0]
    if not caminho.exists():
        return f"o ficheiro de teste não existe: {partes[0]}"
    arvore = ast.parse(caminho.read_text(encoding="utf-8"))
    nomes = {n.name for n in ast.walk(arvore)
             if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef,
                               ast.ClassDef))}
    faltam = [p for p in partes[1:] if p not in nomes]
    if faltam:
        return f"no node id não existe: {', '.join(faltam)}"
    return None


# ─── as duas baterias ────────────────────────────────────────────────────────

def corre_pytest(python: str, pasta: pathlib.Path, nodeid: str):
    """Corre um node id. Devolve (falhou, saida, erro).

    Os códigos de saída do pytest distinguem-se: 1 é teste falhado, 5 é "não
    correu teste nenhum" e 2-4 são avarias do próprio pytest. Só o 1 é uma
    mutação apanhada; o resto é ERRO, porque uma mutação que não foi medida não
    é lacuna do teste.
    """
    try:
        p = subprocess.run(
            [python, "-m", "pytest", nodeid, "-q", "--no-header",
             "-p", "no:cacheprovider"],
            cwd=pasta, capture_output=True, text=True, encoding="utf-8",
            errors="replace")
    except OSError as exc:
        # Um python que não existe não é lacuna de teste nenhum.
        return None, str(exc), f"o pytest não arrancou: {exc}"
    saida = (p.stdout or "") + (p.stderr or "")
    if p.returncode == 1:
        return True, saida, None
    if p.returncode == 0:
        return False, saida, None
    razoes = {2: "interrompido", 3: "erro interno do pytest",
              4: "erro de uso (o node id não foi encontrado?)",
              5: "não correu teste nenhum"}
    return None, saida, razoes.get(p.returncode, f"saiu com {p.returncode}")


def corre_vitest(npm: str, pasta: pathlib.Path, alvo):
    """Corre um `it` pelo nome, num ficheiro. Devolve (falhou, saida, erro)."""
    ficheiro, nome = alvo
    try:
        p = subprocess.run(
            [npm, "run", "test:run", "--", ficheiro, "-t", nome],
            cwd=pasta, capture_output=True, text=True, encoding="utf-8",
            errors="replace", shell=False)
    except OSError as exc:
        # No Windows o executável é o `npm.cmd`; passa-se em --npm.
        return None, str(exc), f"o npm não arrancou: {exc}"
    saida = (p.stdout or "") + (p.stderr or "")
    if re.search(r"no test (files|suite)", saida, re.I):
        return None, saida, "o vitest não encontrou o teste"
    return (p.returncode != 0), saida, None


def ultimas(saida: str, quantas: int = 3) -> list[str]:
    linhas = [ln.rstrip() for ln in saida.splitlines() if ln.strip()]
    return linhas[-quantas:]


# ─── a corrida ───────────────────────────────────────────────────────────────

def pendura_backup(caminho: pathlib.Path, original: str) -> pathlib.Path:
    bak = caminho.with_name(caminho.name + SUFIXO_BACKUP)
    escrever(bak, original)
    return bak


def repoe(caminho: pathlib.Path, original: str, bak: pathlib.Path) -> None:
    escrever(caminho, original)
    if bak.exists():
        bak.unlink()


def mede(args, m: dict, raiz: pathlib.Path) -> dict:
    """Aplica uma mutação, mede-a e repõe o ficheiro. Nunca levanta."""
    caminho = raiz / m["projecto"] / m["ficheiro"].replace("\\", "/")
    resultado = {"mutacao": m, "estado": ERRO, "nota": "", "detalhe": []}

    if not caminho.exists():
        resultado["nota"] = f"o ficheiro não existe: {m['ficheiro']}"
        return resultado

    src = ler(caminho)
    velho, novo, erro = ajustar(src, m["velho"], m["novo"])
    if erro:
        resultado["nota"] = erro
        return resultado

    mutado = src.replace(velho, novo)
    if caminho.suffix == ".py":
        try:
            ast.parse(mutado)
        except SyntaxError as exc:
            # Um ficheiro que não compila faz falhar tudo, e por motivo
            # nenhum: isso não é prova de teste, é mutação mal escrita.
            resultado["nota"] = f"o código mutado não compila: {exc}"
            return resultado

    for alvo in alvos(m):
        falta = alvo_existe(raiz, m, alvo)
        if falta:
            resultado["nota"] = falta
            return resultado

    if args.simular:
        resultado["estado"] = "CONFERIDA"
        resultado["nota"] = "; ".join(
            nome_do_alvo(m, a) for a in alvos(m))
        return resultado

    pasta = raiz / m["projecto"]
    bak = pendura_backup(caminho, src)
    falhas, erros = [], []
    try:
        escrever(caminho, mutado)
        for alvo in alvos(m):
            if m["projecto"] == "backend":
                falhou, saida, erro_corrida = corre_pytest(
                    args.python, pasta, alvo)
            else:
                falhou, saida, erro_corrida = corre_vitest(
                    args.npm, pasta, alvo)
            marca = {True: "falhou", False: "passou", None: "não correu"}[falhou]
            print(f"      {marca:11} {nome_do_alvo(m, alvo)}")
            if erro_corrida:
                erros.append(f"{nome_do_alvo(m, alvo)}: {erro_corrida}")
                resultado["detalhe"] += ultimas(saida)
            else:
                falhas.append(falhou)
    finally:
        repoe(caminho, src, bak)

    if erros or not falhas:
        resultado["estado"] = ERRO
        resultado["nota"] = "; ".join(erros) or "nenhum teste chegou a correr"
        return resultado

    apanhou = any(falhas)
    espera_falha = m.get("espera", "falha") == "falha"
    if espera_falha:
        resultado["estado"] = PROVADA if apanhou else LACUNA
    else:
        resultado["estado"] = NOTICIA if apanhou else ESPERADA
    if apanhou and not all(falhas):
        resultado["nota"] = (
            f"apanhada por {sum(falhas)} de {len(falhas)} testes")
    elif not apanhou:
        resultado["nota"] = "; ".join(nome_do_alvo(m, a) for a in alvos(m))
    return resultado


def verificacao_final(args, executadas: list[dict], raiz: pathlib.Path) -> bool:
    """Corre inteiros os ficheiros de teste tocados, para provar a reposição."""
    por_projecto: dict[str, set] = {}
    for m in executadas:
        for alvo in alvos(m):
            por_projecto.setdefault(m["projecto"], set()).add(
                ficheiro_do_alvo(m, alvo))

    tudo_bem = True
    for projecto, ficheiros in sorted(por_projecto.items()):
        lista = sorted(ficheiros)
        print(f"\n  {projecto}: {len(lista)} "
              f"ficheiro{'s' if len(lista) != 1 else ''} de teste")
        pasta = raiz / projecto
        if projecto == "backend":
            cmd = [args.python, "-m", "pytest", *lista, "-q", "--no-header",
                   "-p", "no:cacheprovider"]
        else:
            cmd = [args.npm, "run", "test:run", "--", *lista]
        try:
            p = subprocess.run(cmd, cwd=pasta, capture_output=True, text=True,
                               encoding="utf-8", errors="replace")
        except OSError as exc:
            print(f"      a bateria não arrancou: {exc}")
            tudo_bem = False
            continue
        saida = (p.stdout or "") + (p.stderr or "")
        for linha in ultimas(saida, 4):
            print(f"      {linha}")
        if p.returncode != 0:
            tudo_bem = False
    return tudo_bem


# ─── o relatório ─────────────────────────────────────────────────────────────

def escreve_relatorio(caminho: pathlib.Path, resultados: list[dict],
                      reposto: bool | None) -> None:
    linhas = ["Partir e provar — relatório", ""]
    for assunto in dict.fromkeys(r["mutacao"]["assunto"] for r in resultados):
        linhas.append(f"## {assunto}")
        for r in [x for x in resultados if x["mutacao"]["assunto"] == assunto]:
            linhas.append(f"  {r['estado']:9} {r['mutacao']['nome']}")
            if r["nota"]:
                linhas.append(f"            {r['nota']}")
            if r["mutacao"].get("nota"):
                linhas.append(f"            nota: {r['mutacao']['nota']}")
            for d in r["detalhe"]:
                linhas.append(f"            | {d}")
        linhas.append("")
    contas = {}
    for r in resultados:
        contas[r["estado"]] = contas.get(r["estado"], 0) + 1
    linhas.append("  ".join(f"{v} {k.lower()}" for k, v in contas.items()))
    if reposto is not None:
        linhas.append(
            "ficheiros repostos e baterias verdes" if reposto
            else "ATENÇÃO: a verificação final não passou — confere com git diff")
    caminho.write_text("\n".join(linhas) + "\n", encoding="utf-8")


def main() -> int:
    p = argparse.ArgumentParser(
        description="Parte o código de propósito e prova os testes.")
    p.add_argument("--raiz", default=str(AQUI),
                   help="a raiz do projecto (a pasta com backend/ e frontend/)")
    p.add_argument("--mutacoes", default=None,
                   help="outro ficheiro de mutações (por omissão, "
                        "mutacoes.py ao lado deste)")
    p.add_argument("--assunto", default=None,
                   help="só as mutações de um assunto: ferrolho, bloqueio, "
                        "nome, falha-tecnica, fala")
    p.add_argument("--apenas", default=None,
                   help="só as mutações com este texto no nome")
    p.add_argument("--projecto", choices=("backend", "frontend"), default=None,
                   help="só as de um dos lados")
    p.add_argument("--simular", action="store_true",
                   help="não corre testes: confere que cada mutação pega, "
                        "compila e aponta a um teste que existe")
    p.add_argument("--listar", action="store_true",
                   help="só mostra as mutações e sai")
    p.add_argument("--python", default=sys.executable,
                   help="o Python que corre o pytest")
    p.add_argument("--npm", default=None,
                   help="o npm que corre o vitest (npm.cmd no Windows)")
    p.add_argument("--relatorio", default=None,
                   help="onde escrever o relatório de texto")
    p.add_argument("--sem-verificacao-final", action="store_true",
                   help="não corre os ficheiros de teste inteiros no fim")
    args = p.parse_args()

    if args.npm is None:
        args.npm = "npm.cmd" if sys.platform == "win32" else "npm"

    raiz = pathlib.Path(args.raiz).expanduser().resolve()
    mutacoes = carrega_mutacoes(
        pathlib.Path(args.mutacoes) if args.mutacoes else AQUI / "mutacoes.py")

    if args.assunto:
        mutacoes = [m for m in mutacoes if m["assunto"] == args.assunto]
    if args.apenas:
        mutacoes = [m for m in mutacoes
                    if args.apenas.lower() in m["nome"].lower()]
    if args.projecto:
        mutacoes = [m for m in mutacoes if m["projecto"] == args.projecto]
    if not mutacoes:
        sys.exit("nenhuma mutação com esses filtros.")

    if args.listar:
        for assunto in dict.fromkeys(m["assunto"] for m in mutacoes):
            print(f"\n{assunto}")
            for m in [x for x in mutacoes if x["assunto"] == assunto]:
                espera = m.get("espera", "falha")
                marca = " " if espera == "falha" else "~"
                print(f"  {marca} [{m['projecto'][:4]}] {m['nome']}")
        print(f"\n{len(mutacoes)} mutações  "
              f"(~ = equivalente declarada, espera passar)")
        return 0

    # Um .bak à solta é uma corrida anterior morta à bruta: o ficheiro de
    # produção pode estar partido, e medir sobre ele não mede nada.
    pendentes = []
    for m in mutacoes:
        alvo = raiz / m["projecto"] / m["ficheiro"].replace("\\", "/")
        bak = alvo.with_name(alvo.name + SUFIXO_BACKUP)
        if bak.exists():
            pendentes.append((alvo, bak))
    if pendentes:
        print("Há ficheiros de uma corrida interrompida. Repõe-os antes de "
              "seguir (git checkout, ou copia o .bak por cima):\n")
        for alvo, bak in pendentes:
            print(f"  {alvo}\n    <- {bak}")
        return 1

    for pasta in (raiz / "backend", raiz / "frontend"):
        if not pasta.is_dir():
            sys.exit(f"não existe a pasta '{pasta}'. Passa a raiz em --raiz.")

    print(f"\nPartir e provar — {len(mutacoes)} mutações"
          f"{'  (a simular: não corre testes)' if args.simular else ''}")
    print(f"  raiz: {raiz}\n")

    resultados = []
    executadas = []
    for i, m in enumerate(mutacoes, 1):
        print(f"  [{i}/{len(mutacoes)}] {m['assunto']}  {m['nome']}")
        try:
            r = mede(args, m, raiz)
        except KeyboardInterrupt:
            print("\ninterrompido. Os ficheiros foram repostos.")
            return 1
        resultados.append(r)
        if r["estado"] not in (ERRO, "CONFERIDA"):
            executadas.append(m)
        if r["estado"] == ERRO:
            print(f"      ERRO: {r['nota']}")

    print("\n\n═══ RESUMO ═══")
    for assunto in dict.fromkeys(r["mutacao"]["assunto"] for r in resultados):
        print(f"\n  {assunto}")
        for r in [x for x in resultados if x["mutacao"]["assunto"] == assunto]:
            print(f"    {r['estado']:9} {r['mutacao']['nome']}")
            if r["nota"] and r["estado"] != "CONFERIDA":
                print(f"              {r['nota']}")
            # A razão da equivalência vai ao ecrã: numa `ESPERADA` é o que
            # distingue uma lacuna assumida de uma esquecida, e numa `NOTICIA`
            # é a frase que deixou de ser verdade.
            if r["estado"] in (ESPERADA, NOTICIA) and r["mutacao"].get("nota"):
                print(f"              nota: {r['mutacao']['nota']}")

    contas = {}
    for r in resultados:
        contas[r["estado"]] = contas.get(r["estado"], 0) + 1
    print("\n  " + ",  ".join(f"{v} {k.lower()}" for k, v in sorted(contas.items())))

    reposto = None
    if not args.simular and executadas and not args.sem_verificacao_final:
        print("\nA confirmar que os ficheiros ficaram repostos e verdes...")
        reposto = verificacao_final(args, executadas, raiz)
        print("\n  " + ("repostos e verdes." if reposto else
                        "a verificação final NÃO passou — confere com git diff."))

    if args.relatorio:
        destino = pathlib.Path(args.relatorio).expanduser()
        escreve_relatorio(destino, resultados, reposto)
        print(f"\n  relatório: {destino}")

    maus = sum(contas.get(e, 0) for e in MAUS)
    return 1 if (maus or reposto is False) else 0


if __name__ == "__main__":
    sys.exit(main())
