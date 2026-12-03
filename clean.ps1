<#
.SYNOPSIS
    Limpa artefactos gerados do projecto (backend Django + frontend React).

.DESCRIPTION
    Por omissao remove apenas caches que se regeneram sozinhas e nao custam
    nada a refazer. O que e mais caro de recuperar - builds, node_modules,
    STATIC_ROOT - fica atras de switches explicitos.

    Corre sempre com -WhatIf da primeira vez para veres a lista.

.PARAMETER Root
    Raiz do projecto. Por omissao, a pasta onde o script esta.

.PARAMETER Builds
    Remove tambem o output de build do frontend (dist, build).

.PARAMETER NodeModules
    Remove tambem frontend/node_modules. Obriga a reinstalar (npm ci).

.PARAMETER StaticRoot
    Remove tambem a pasta de staticfiles do Django. Refaz-se com collectstatic.

.PARAMETER StaticRootPath
    Nome da pasta de STATIC_ROOT, relativa a backend/. Por omissao 'staticfiles'.

.EXAMPLE
    .\clean.ps1 -WhatIf
    Mostra o que seria removido, sem apagar nada.

.EXAMPLE
    .\clean.ps1
    Limpa as caches de Python, pytest e frontend.

.EXAMPLE
    .\clean.ps1 -Builds -NodeModules -StaticRoot
    Limpeza completa: deixa o projecto como se fosse acabado de clonar.
#>

#Requires -Version 5.1
[CmdletBinding(SupportsShouldProcess)]
param(
    [string]$Root = $(if ($PSScriptRoot) { $PSScriptRoot } else { $PWD.Path }),
    [switch]$Builds,
    [switch]$NodeModules,
    [switch]$StaticRoot,
    [string]$StaticRootPath = 'staticfiles'
)

$ErrorActionPreference = 'Stop'

$script:TotalBytes = 0
$script:TotalItems = 0

function Get-ItemSize {
    param([System.IO.FileSystemInfo]$Item)

    if ($Item.PSIsContainer) {
        $sum = Get-ChildItem -LiteralPath $Item.FullName -Recurse -File -Force -ErrorAction SilentlyContinue |
               Measure-Object -Property Length -Sum
        return [int64]($sum.Sum)
    }
    return [int64]$Item.Length
}

function Format-Size {
    param([int64]$Bytes)

    if ($Bytes -ge 1GB) { return '{0:N2} GB' -f ($Bytes / 1GB) }
    if ($Bytes -ge 1MB) { return '{0:N1} MB' -f ($Bytes / 1MB) }
    if ($Bytes -ge 1KB) { return '{0:N0} KB' -f ($Bytes / 1KB) }
    return "$Bytes B"
}

function Remove-Junk {
    param(
        [Parameter(Mandatory)][string]$Base,
        [Parameter(Mandatory)][string[]]$Patterns,
        [string[]]$ExcludeSegments = @(),
        [string]$Label = ''
    )

    if (-not (Test-Path -LiteralPath $Base)) {
        Write-Verbose "Pasta inexistente, ignorada: $Base"
        return
    }

    $found = Get-ChildItem -LiteralPath $Base -Include $Patterns -Recurse -Force -ErrorAction SilentlyContinue

    if ($ExcludeSegments.Count -gt 0) {
        $sep = [regex]::Escape([System.IO.Path]::DirectorySeparatorChar)
        $found = $found | Where-Object {
            $path = $_.FullName
            -not ($ExcludeSegments | Where-Object { $path -match "$sep$([regex]::Escape($_))$sep" })
        }
    }

    # Pais primeiro: apagar a pasta leva os filhos atras e evita trabalho repetido.
    $found = $found | Sort-Object { $_.FullName.Length }

    $seen = [System.Collections.Generic.List[string]]::new()

    foreach ($item in $found) {
        $sep = [System.IO.Path]::DirectorySeparatorChar
        $alreadyGone = $seen | Where-Object { $item.FullName.StartsWith("$_$sep", 'OrdinalIgnoreCase') }
        if ($alreadyGone) { continue }
        if (-not (Test-Path -LiteralPath $item.FullName)) { continue }

        $size = Get-ItemSize -Item $item
        $rel  = $item.FullName.Substring($Root.Length).TrimStart([System.IO.Path]::DirectorySeparatorChar)

        if ($PSCmdlet.ShouldProcess($rel, 'Remover')) {
            try {
                Remove-Item -LiteralPath $item.FullName -Recurse -Force -ErrorAction Stop
                Write-Host ('  - {0}  ({1})' -f $rel, (Format-Size $size)) -ForegroundColor DarkGray
                $script:TotalBytes += $size
                $script:TotalItems++
                $seen.Add($item.FullName)
            }
            catch {
                Write-Warning ('Falhou {0}: {1}' -f $rel, $_.Exception.Message)
            }
        }
        else {
            Write-Host ('  ? {0}  ({1})' -f $rel, (Format-Size $size)) -ForegroundColor DarkGray
            $script:TotalBytes += $size
            $script:TotalItems++
            $seen.Add($item.FullName)
        }
    }
}

# --- inicio ---

$Root = (Resolve-Path -LiteralPath $Root).Path
$backend  = Join-Path $Root 'backend'
$frontend = Join-Path $Root 'frontend'

Write-Host ''
Write-Host "Projecto: $Root" -ForegroundColor Cyan
if ($WhatIfPreference) {
    Write-Host 'Modo simulacao (-WhatIf): nada sera apagado.' -ForegroundColor Yellow
}
Write-Host ''

# backend -----------------------------------------------------------------

Write-Host 'backend/ - caches de Python e testes' -ForegroundColor Green
Remove-Junk -Base $backend -ExcludeSegments '.venv', 'venv', 'node_modules' -Patterns @(
    '__pycache__'
    '*.pyc'
    '*.pyo'
    '.pytest_cache'
    '.mypy_cache'
    '.ruff_cache'
    '.coverage'
    '.coverage.*'
    'htmlcov'
)

if ($StaticRoot) {
    $static = Join-Path $backend $StaticRootPath
    Write-Host "backend/ - $StaticRootPath (refaz-se com collectstatic)" -ForegroundColor Green
    if (Test-Path -LiteralPath $static) {
        $size = Get-ItemSize -Item (Get-Item -LiteralPath $static)
        if ($PSCmdlet.ShouldProcess("backend/$StaticRootPath", 'Remover')) {
            Remove-Item -LiteralPath $static -Recurse -Force
            Write-Host ('  - backend/{0}  ({1})' -f $StaticRootPath, (Format-Size $size)) -ForegroundColor DarkGray
        }
        else {
            Write-Host ('  ? backend/{0}  ({1})' -f $StaticRootPath, (Format-Size $size)) -ForegroundColor DarkGray
        }
        $script:TotalBytes += $size
        $script:TotalItems++
    }
}

# frontend ----------------------------------------------------------------

Write-Host 'frontend/ - caches de build' -ForegroundColor Green
Remove-Junk -Base $frontend -ExcludeSegments 'node_modules' -Patterns @(
    '.vite'
    '.turbo'
    '.parcel-cache'
    '.eslintcache'
    '.next'
    '.nuxt'
    '.svelte-kit'
)

if ($Builds) {
    Write-Host 'frontend/ - output de build' -ForegroundColor Green
    Remove-Junk -Base $frontend -ExcludeSegments 'node_modules' -Patterns @('dist', 'build')
}

if ($NodeModules) {
    Write-Host 'frontend/ - node_modules (reinstalar com npm ci)' -ForegroundColor Green
    $nm = Join-Path $frontend 'node_modules'
    if (Test-Path -LiteralPath $nm) {
        $size = Get-ItemSize -Item (Get-Item -LiteralPath $nm)
        if ($PSCmdlet.ShouldProcess('frontend/node_modules', 'Remover')) {
            Remove-Item -LiteralPath $nm -Recurse -Force
            Write-Host ('  - frontend/node_modules  ({0})' -f (Format-Size $size)) -ForegroundColor DarkGray
        }
        else {
            Write-Host ('  ? frontend/node_modules  ({0})' -f (Format-Size $size)) -ForegroundColor DarkGray
        }
        $script:TotalBytes += $size
        $script:TotalItems++
    }
}

# resumo ------------------------------------------------------------------

Write-Host ''
if ($script:TotalItems -eq 0) {
    Write-Host 'Nada a limpar.' -ForegroundColor Cyan
}
elseif ($WhatIfPreference) {
    Write-Host ('{0} itens, {1} a libertar.' -f $script:TotalItems, (Format-Size $script:TotalBytes)) -ForegroundColor Cyan
}
else {
    Write-Host ('{0} itens removidos, {1} libertados.' -f $script:TotalItems, (Format-Size $script:TotalBytes)) -ForegroundColor Cyan
}

if ($NodeModules -and -not $WhatIfPreference) {
    Write-Host 'Lembra-te: cd frontend; npm ci' -ForegroundColor Yellow
}
if ($StaticRoot -and -not $WhatIfPreference) {
    Write-Host 'Lembra-te: cd backend; python manage.py collectstatic --noinput' -ForegroundColor Yellow
}
Write-Host ''
