<#
.SYNOPSIS
    Corre as cinco verificações do AngloBot de uma vez: os testes e o lint do
    backend, e o lint, o build e os testes do frontend.

.DESCRIPTION
    Por omissão correm os cinco ao mesmo tempo, cada um em segundo plano e cada
    um a escrever o seu .txt no Desktop:

        backend-output.txt       os testes do backend
        backend-lint-output.txt  o lint do backend
        lint-output.txt          o lint do frontend
        build-output.txt         o build
        test-output.txt          os testes do frontend

    No fim aparece um quadro com o resultado de cada um e, dos que falharem, as
    últimas linhas do respectivo ficheiro.

    Os cinco são independentes entre si: o backend não toca no frontend, os dois
    lints só lêem, o build escreve em `dist/` e os testes do frontend não
    escrevem nada.

    O `pytest` e o `flake8` precisam do Python do ambiente virtual. O script
    procura-o em `venv\Scripts\python.exe`, `env\Scripts\python.exe` e `.venv\Scripts\python.exe`,
    por essa ordem; não o encontrando, usa o `python` do PATH - o que serve se
    já tiveres o ambiente activo nesta janela.

.PARAMETER Raiz
    A pasta do projecto, a que tem `backend\` e `frontend\` lá dentro.

.PARAMETER Saida
    Onde ficam os ficheiros de saída. Por omissão, o Desktop, com os mesmos
    nomes de sempre: backend-output.txt, backend-lint-output.txt,
    lint-output.txt, build-output.txt e test-output.txt.

.PARAMETER Sequencial
    Corre um de cada vez, pela ordem da lista, em vez de todos ao mesmo tempo.
    Mais lento, mas útil quando a máquina está carregada.

.PARAMETER Apenas
    Corre só alguns. Aceita: backend, backend-lint, lint, build, frontend.

.PARAMETER Cobertura
    Mede a cobertura dos testes, nos dois lados. O relatório de texto fica no
    .txt de cada tarefa, e o navegável em `backend\htmlcov\index.html` e
    `frontend\coverage\index.html`. Mais lento: sem isto, nenhuma das duas
    tarefas mede.

.EXAMPLE
    .\correr-testes.ps1

.EXAMPLE
    .\correr-testes.ps1 -Apenas lint,build

.EXAMPLE
    .\correr-testes.ps1 -Sequencial

.EXAMPLE
    .\correr-testes.ps1 -Cobertura -Apenas backend,frontend
#>

[CmdletBinding()]
param(
    [string] $Raiz = "$env:USERPROFILE\Desktop\anglobot",
    [string] $Saida = "$env:USERPROFILE\Desktop",
    [switch] $Sequencial,
    [ValidateSet("backend", "backend-lint", "lint", "build", "frontend")]
    [string[]] $Apenas,
    [switch] $Cobertura
)

$ErrorActionPreference = "Stop"

# --- AS PASTAS ----------------------------------------------------------------

$backend  = Join-Path $Raiz "backend"
$frontend = Join-Path $Raiz "frontend"

foreach ($pasta in @($Raiz, $backend, $frontend)) {
    if (-not (Test-Path $pasta)) {
        throw "Não existe a pasta '$pasta'. Passa a raiz certa em -Raiz."
    }
}

if (-not (Test-Path $Saida)) { New-Item -ItemType Directory -Path $Saida | Out-Null }

# --- O PYTHON DO AMBIENTE VIRTUAL ---------------------------------------------
# Chamado pelo caminho completo em vez de activar o ambiente: cada tarefa corre
# numa sessão nova do PowerShell, que não herda a activação desta janela.

$python = $null
foreach ($nome in @("venv", "env", ".venv")) {
    $tentativa = Join-Path $Raiz "$nome\Scripts\python.exe"
    if (Test-Path $tentativa) { $python = $tentativa; break }
    $tentativa = Join-Path $backend "$nome\Scripts\python.exe"
    if (Test-Path $tentativa) { $python = $tentativa; break }
}
if (-not $python) {
    $python = "python"
    Write-Host "Ambiente virtual não encontrado; a usar o 'python' do PATH." -ForegroundColor DarkYellow
}

# --- AS CINCO TAREFAS --------------------------------------------------------
# `npm.cmd` e não `npm`: numa sessão sem shell interactiva, o `npm` sozinho pode
# não resolver.

# --saida manda o relatório detalhado do run_tests.py para o mesmo sítio que os
# outros; sem ele iria para o Desktop à mesma, mas deixaria de acompanhar o
# -Saida quando este for outro. O que vier a seguir passa ao pytest tal e qual.
$argumentosBackend = @("run_tests.py", "--saida", (Join-Path $Saida "backend-relatorio.txt"))
# A configuração da medição está em backend\.coveragerc e em
# frontend\vitest.config.ts; aqui só se liga.
$scriptFrontend = "test:run"
if ($Cobertura) {
    $argumentosBackend += @("--cov=api", "--cov-report=term-missing", "--cov-report=html")
    $scriptFrontend = "test:coverage"
}

$tarefas = @(
    [pscustomobject]@{
        Nome     = "backend"
        Titulo   = "Testes do backend (pytest)"
        Pasta    = $backend
        Programa = $python
        Args     = $argumentosBackend
        Log      = Join-Path $Saida "backend-output.txt"
    }
    [pscustomobject]@{
        Nome     = "backend-lint"
        Titulo   = "Lint do backend (flake8)"
        Pasta    = $backend
        Programa = $python
        # Chamado por `-m flake8` e não pelo `flake8.exe`: assim usa o do
        # ambiente virtual, o mesmo que o pytest, sem depender do PATH. A
        # selecção de regras e as exclusões vêm de backend/.flake8.
        Args     = @("-m", "flake8", ".")
        Log      = Join-Path $Saida "backend-lint-output.txt"
    }
    [pscustomobject]@{
        Nome     = "lint"
        Titulo   = "Lint do frontend (eslint)"
        Pasta    = $frontend
        Programa = "npm.cmd"
        Args     = @("run", "lint")
        Log      = Join-Path $Saida "lint-output.txt"
    }
    [pscustomobject]@{
        Nome     = "build"
        Titulo   = "Build do frontend (tsc + vite)"
        Pasta    = $frontend
        Programa = "npm.cmd"
        Args     = @("run", "build")
        Log      = Join-Path $Saida "build-output.txt"
    }
    [pscustomobject]@{
        Nome     = "frontend"
        Titulo   = "Testes do frontend (vitest)"
        Pasta    = $frontend
        Programa = "npm.cmd"
        Args     = @("run", $scriptFrontend)
        Log      = Join-Path $Saida "test-output.txt"
    }
)

if ($Apenas) { $tarefas = $tarefas | Where-Object { $Apenas -contains $_.Nome } }

# O que cada tarefa faz: entra na pasta, corre o programa, manda tudo (incluindo
# os avisos e os erros) para o ficheiro, e devolve o código de saída.
$corpo = {
    param($pasta, $programa, $argumentos, $log)
    Set-Location -LiteralPath $pasta
    & $programa @argumentos *>&1 | Out-File -FilePath $log -Encoding utf8
    [pscustomobject]@{ Codigo = $LASTEXITCODE }
}

# --- A CORRIDA ----------------------------------------------------------------

# Se o script morrer a meio, as tarefas em segundo plano ficariam a ocupar a
# sessao. Este bloco corre sempre no fim, com sucesso ou com erro.
trap {
    Get-Job -ErrorAction SilentlyContinue | Stop-Job -ErrorAction SilentlyContinue
    Get-Job -ErrorAction SilentlyContinue | Remove-Job -Force -ErrorAction SilentlyContinue
    throw
}

$inicio = Get-Date
Write-Host ""
Write-Host "AngloBot - verificação" -ForegroundColor Cyan
Write-Host "  raiz  : $Raiz"
Write-Host "  saída : $Saida"
Write-Host "  modo  : $(if ($Sequencial) { 'um de cada vez' } else { 'todos ao mesmo tempo' })"
Write-Host ""

$resultados = @()

if ($Sequencial) {
    foreach ($t in $tarefas) {
        Write-Host ("  a correr  {0}" -f $t.Titulo)
        $r = & $corpo $t.Pasta $t.Programa $t.Args $t.Log
        $resultados += [pscustomobject]@{ Tarefa = $t; Codigo = $r.Codigo }
    }
}
else {
    $jobs = @{}
    foreach ($t in $tarefas) {
        Write-Host ("  arrancou  {0}" -f $t.Titulo)
        $jobs[$t.Nome] = Start-Job -ScriptBlock $corpo `
            -ArgumentList $t.Pasta, $t.Programa, $t.Args, $t.Log
    }

    Write-Host ""
    Write-Host "  à espera..." -ForegroundColor DarkGray
    # @(...) e obrigatorio: $jobs.Values e uma ValueCollection, e o Wait-Job so
    # aceita um vector de Job.
    $null = Wait-Job -Job @($jobs.Values)
    foreach ($t in $tarefas) {
        $job = $jobs[$t.Nome]
        $r = Receive-Job -Job $job
        # Uma tarefa que rebente antes de chegar ao fim não devolve objecto
        # nenhum: conta como falha, e o ficheiro de saída diz porquê.
        $codigo = if ($r -and $null -ne $r.Codigo) { [int]$r.Codigo } else { 1 }
        $resultados += [pscustomobject]@{ Tarefa = $t; Codigo = $codigo }
        Remove-Job -Job $job | Out-Null
    }
}

# --- O QUADRO FINAL -----------------------------------------------------------

$duracao = (Get-Date) - $inicio

Write-Host ""
Write-Host ("-" * 64)
foreach ($r in $resultados) {
    $passou = ($r.Codigo -eq 0)
    $marca  = if ($passou) { "PASSOU " } else { "FALHOU " }
    $cor    = if ($passou) { "Green" }   else { "Red" }
    Write-Host ("  {0} {1,-32} {2}" -f $marca, $r.Tarefa.Titulo, $r.Tarefa.Log) -ForegroundColor $cor
}
Write-Host ("-" * 64)
Write-Host ("  tempo: {0:mm\:ss}" -f $duracao)
Write-Host ""

# Dos que falharam, as últimas linhas - chega quase sempre para saber o que foi.
# @(...) e obrigatorio: com uma unica tarefa falhada o Where-Object devolve o
# objecto sozinho, e o .Count da linha do exit nao conta um.
$falhados = @($resultados | Where-Object { $_.Codigo -ne 0 })
foreach ($r in $falhados) {
    Write-Host ("-- {0} - ultimas 25 linhas " -f $r.Tarefa.Titulo) -ForegroundColor Red
    if (Test-Path $r.Tarefa.Log) {
        Get-Content -LiteralPath $r.Tarefa.Log -Tail 25 | ForEach-Object { Write-Host "   $_" }
    } else {
        Write-Host "   (não chegou a escrever ficheiro nenhum)"
    }
    Write-Host ""
}

# O código de saída do script é 0 só quando os cinco passaram, para poder ser
# usado noutro script ou numa tarefa automática.
if ($falhados.Count -gt 0) { exit 1 }
Write-Host "Tudo passou." -ForegroundColor Green
exit 0
