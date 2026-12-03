<#
.SYNOPSIS
    Parte o código de propósito e confirma que o teste certo falha.

.DESCRIPTION
    Um teste que passa à primeira não prova nada: pode estar a afirmar o que
    não mede. Esta ferramenta faz a prova: para cada mutação do `mutacoes.py`
    guarda o ficheiro, aplica a alteração, corre **só** o teste que a deve
    apanhar, repõe o ficheiro e compara o resultado com o que a mutação
    declara esperar.

        PROVADA    espera falhar e falhou — o teste prende o comportamento.
        LACUNA     espera falhar e passou — o teste não prova o que diz.
        ESPERADA   espera passar e passou — equivalência declarada, com razão.
        NOTICIA    espera passar e falhou — o código mudou, a nota é velha.
        ERRO       a mutação não se aplicou, ou o teste não chegou a correr.

    O trabalho é todo do `partir_e_provar.py`, ao lado deste guião; este só
    encontra o Python do ambiente virtual — o mesmo que o correr-testes.ps1
    procura — e passa-lhe os argumentos. As mutações estão no `mutacoes.py`,
    que é onde se acrescentam as novas.

    Os ficheiros são repostos sempre, mesmo com Ctrl+C. Se a ferramenta for
    morta à bruta, fica um `.partir-e-provar.bak` ao lado do ficheiro partido e
    a corrida seguinte recusa arrancar até ele ser reposto.

.PARAMETER Raiz
    A pasta do projecto, a que tem `backend\` e `frontend\` lá dentro.

.PARAMETER Saida
    Onde fica o relatório `partir-e-provar.txt`. Por omissão, o Desktop, como
    os ficheiros do correr-testes.ps1.

.PARAMETER Assunto
    Só as mutações de um assunto: ferrolho, bloqueio, nome, falha-tecnica,
    fala.

.PARAMETER Apenas
    Só as mutações com este texto no nome.

.PARAMETER Projecto
    Só um dos lados: backend (pytest) ou frontend (vitest).

.PARAMETER Simular
    Não corre testes: confere que cada mutação pega uma vez só, que o código
    mutado compila e que o teste declarado existe. Rápido, e é o que se corre
    depois de mexer no `mutacoes.py`.

.PARAMETER Listar
    Mostra as mutações e sai.

.EXAMPLE
    .\partir-e-provar.ps1 -Simular

.EXAMPLE
    .\partir-e-provar.ps1 -Assunto ferrolho

.EXAMPLE
    .\partir-e-provar.ps1 -Apenas pronunciation
#>

[CmdletBinding()]
param(
    [string] $Raiz = "$env:USERPROFILE\Desktop\anglobot",
    [string] $Saida = "$env:USERPROFILE\Desktop",
    [string] $Assunto,
    [string] $Apenas,
    [ValidateSet("backend", "frontend")]
    [string] $Projecto,
    [switch] $Simular,
    [switch] $Listar
)

$ErrorActionPreference = "Stop"

$motor = Join-Path $PSScriptRoot "partir_e_provar.py"
if (-not (Test-Path $motor)) {
    throw "Não encontro o $motor. O guião e o partir_e_provar.py andam juntos."
}

foreach ($pasta in @($Raiz, (Join-Path $Raiz "backend"), (Join-Path $Raiz "frontend"))) {
    if (-not (Test-Path $pasta)) {
        throw "Não existe a pasta '$pasta'. Passa a raiz certa em -Raiz."
    }
}

# O Python do ambiente virtual, pela mesma ordem do correr-testes.ps1. É com
# ele que a ferramenta corre, e é por isso que é também com ele que o pytest
# corre: o motor usa o Python que o invocou, sem ter de o adivinhar.
$python = $null
foreach ($nome in @("venv", "env", ".venv")) {
    $tentativa = Join-Path $Raiz "$nome\Scripts\python.exe"
    if (Test-Path $tentativa) { $python = $tentativa; break }
    $tentativa = Join-Path $Raiz "backend\$nome\Scripts\python.exe"
    if (Test-Path $tentativa) { $python = $tentativa; break }
}
if (-not $python) {
    $python = "python"
    Write-Host "Ambiente virtual não encontrado; a usar o 'python' do PATH." -ForegroundColor DarkYellow
}

$argumentos = @($motor, "--raiz", $Raiz)
if ($Assunto)  { $argumentos += @("--assunto", $Assunto) }
if ($Apenas)   { $argumentos += @("--apenas", $Apenas) }
if ($Projecto) { $argumentos += @("--projecto", $Projecto) }
if ($Simular)  { $argumentos += "--simular" }
if ($Listar)   { $argumentos += "--listar" }
if (-not $Listar) {
    if (-not (Test-Path $Saida)) { New-Item -ItemType Directory -Path $Saida | Out-Null }
    $argumentos += @("--relatorio", (Join-Path $Saida "partir-e-provar.txt"))
}

& $python @argumentos
exit $LASTEXITCODE
