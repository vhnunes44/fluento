<#
.SYNOPSIS
    Comando central do Language Studio.

.DESCRIPTION
    .\language-studio.ps1 setup [-Voice]        Instala dependências (idempotente). -Voice inclui STT/TTS.
    .\language-studio.ps1 doctor                Diagnóstico de hardware, ferramentas e modelos.
    .\language-studio.ps1 start [-Dev] [-NoBrowser]  Inicia o backend (e o frontend em modo -Dev).
    .\language-studio.ps1 stop                  Pára apenas os processos iniciados por este script.
    .\language-studio.ps1 status                Estado dos processos e dos modelos locais.
    .\language-studio.ps1 restart               stop + start.
    .\language-studio.ps1 test [-RealModels]    Testes backend e frontend; -RealModels valida modelos reais.
    .\language-studio.ps1 benchmark [-Models m1,m2] [-Lang es-ES]  Benchmarks reais de LLM e voz.
    .\language-studio.ps1 models [-Download x,y] [-Yes]  Lista/descarrega modelos (explícito).
    .\language-studio.ps1 backup                Cópia consistente da base de dados para data/backups.
    .\language-studio.ps1 restore -File <zip>   Restaura uma cópia (faz backup prévio).

    Compatível com Windows PowerShell 5.1 e PowerShell 7.
#>
[CmdletBinding()]
param(
    [Parameter(Position = 0)]
    [ValidateSet('setup', 'doctor', 'start', 'stop', 'status', 'restart', 'test', 'benchmark', 'models', 'backup', 'restore', 'help')]
    [string]$Command = 'help',
    [switch]$Voice,
    [switch]$Dev,
    [switch]$NoBrowser,
    [switch]$RealModels,
    [string[]]$Models,
    [string]$Lang = 'es-ES',
    [string[]]$Download,
    [switch]$Yes,
    [string]$File
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

# Com 'powershell -File', "-Download a,b" chega como uma única string "a,b": separar aqui.
function Split-List([string[]]$items) {
    if (-not $items) { return $items }
    return @($items | ForEach-Object { $_ -split ',' } | ForEach-Object { $_.Trim() } | Where-Object { $_ })
}
$Download = Split-List $Download
$Models = Split-List $Models

$Root = $PSScriptRoot
$Backend = Join-Path $Root 'backend'
$Frontend = Join-Path $Root 'frontend'
$RunDir = Join-Path $Root 'data\run'
$PidFile = Join-Path $RunDir 'pids.json'
$LogDir = Join-Path $Root 'data\logs'
$DbFile = Join-Path $Root 'data\database\language_studio.db'
$BackendUrl = 'http://127.0.0.1:8765'
$onWindows = ($PSVersionTable.PSEdition -eq 'Desktop') -or ((Get-Variable -Name IsWindows -ErrorAction SilentlyContinue) -and $IsWindows)
$VenvPython = if ($onWindows) { Join-Path $Backend '.venv\Scripts\python.exe' } else { Join-Path $Backend '.venv/bin/python' }

function Write-Step([string]$m) { Write-Host "==> $m" -ForegroundColor Cyan }
function Write-Ok([string]$m) { Write-Host "  OK  $m" -ForegroundColor Green }
function Write-Warn2([string]$m) { Write-Host "  !!  $m" -ForegroundColor Yellow }
function Write-Fail([string]$m) { Write-Host "  XX  $m" -ForegroundColor Red }

function Test-Cmd([string]$n) { [bool](Get-Command $n -ErrorAction SilentlyContinue) }

function Get-SystemPython {
    foreach ($c in @(@('py', '-3.12'), @('py', '-3.13'), @('py', '-3.11'), @('python'))) {
        if (Test-Cmd $c[0]) {
            $args2 = @(); if ($c.Count -gt 1) { $args2 = $c[1..($c.Count - 1)] }
            # Sem aspas duplas no código: o Windows PowerShell 5.1 remove-as ao passar argumentos a
            # executáveis nativos. Stderr nativo + ErrorActionPreference=Stop seria erro fatal em 5.1.
            $prevEap = $ErrorActionPreference; $ErrorActionPreference = 'Continue'
            try { $v = & $c[0] @args2 -c 'import sys; print(sys.version_info[0], sys.version_info[1], sep=chr(46))' 2>$null }
            finally { $ErrorActionPreference = $prevEap }
            if ($LASTEXITCODE -eq 0 -and $v -match '^3\.(1[1-9])$') { return , $c }
        }
    }
    return $null
}

function Invoke-Checked([string]$exe, [string[]]$arguments, [string]$cwd = $Root) {
    Push-Location $cwd
    try {
        & $exe @arguments
        if ($LASTEXITCODE -ne 0) { throw "Falhou: $exe $($arguments -join ' ') (código $LASTEXITCODE)" }
    } finally { Pop-Location }
}

# ---------------------------------------------------------------- setup
function Invoke-Setup {
    Write-Step 'Verificar pré-requisitos'
    $py = Get-SystemPython
    if (-not $py) { throw 'Python 3.11-3.13 não encontrado. Instale a partir de https://www.python.org/downloads/ (marcar "Add to PATH").' }
    Write-Ok "Python: $($py -join ' ')"
    if (-not (Test-Cmd 'node')) { throw 'Node.js não encontrado. Instale a versão LTS de https://nodejs.org/' }
    Write-Ok "Node.js: $(node --version)"

    Write-Step 'Ambiente virtual Python (backend\.venv)'
    if (-not (Test-Path $VenvPython)) {
        $pyArgs = @(); if ($py.Count -gt 1) { $pyArgs = $py[1..($py.Count - 1)] }
        Invoke-Checked $py[0] ($pyArgs + @('-m', 'venv', (Join-Path $Backend '.venv')))
        Write-Ok 'venv criado'
    } else { Write-Ok 'venv já existe' }
    $extras = 'dev'
    if ($Voice) { $extras = 'dev,voice' }
    Invoke-Checked $VenvPython @('-m', 'pip', 'install', '--disable-pip-version-check', '-q', '--upgrade', 'pip')
    Invoke-Checked $VenvPython @('-m', 'pip', 'install', '--disable-pip-version-check', '-q', '-e', ".[$extras]") $Backend
    Write-Ok "Dependências Python instaladas ($extras)"

    Write-Step 'Frontend (npm)'
    $npmCmd = if ($onWindows) { 'npm.cmd' } else { 'npm' }
    if (Test-Path (Join-Path $Frontend 'package-lock.json')) { Invoke-Checked $npmCmd @('ci', '--no-audit', '--no-fund') $Frontend }
    else { Invoke-Checked $npmCmd @('install', '--no-audit', '--no-fund') $Frontend }
    Invoke-Checked $npmCmd @('run', 'build') $Frontend
    Write-Ok 'Frontend compilado (frontend\dist)'

    Write-Step 'Base de dados (migrações Alembic)'
    Invoke-Checked $VenvPython @('-c', 'from app.config.settings import get_settings; from app.infrastructure.migrate import upgrade_to_head; upgrade_to_head(get_settings().resolved_database_url)') $Backend
    Write-Ok "Base de dados em $DbFile"

    Write-Step 'Modelos'
    Write-Host '  Os modelos NÃO são descarregados automaticamente. Ver: .\language-studio.ps1 models'
    if (-not (Test-Cmd 'ollama')) { Write-Warn2 'Ollama não instalado: https://ollama.com/download/windows (instalação manual, sem privilégios de administrador)' }
}

# ---------------------------------------------------------------- doctor
function Invoke-Doctor {
    Write-Step 'Hardware e ferramentas'
    & (Join-Path $Root 'scripts\hardware-discovery.ps1') -RepoRoot $Root
    Write-Step 'Instalação'
    if (Test-Path $VenvPython) { Write-Ok 'backend\.venv' } else { Write-Fail 'backend\.venv em falta -> .\language-studio.ps1 setup' }
    if (Test-Path (Join-Path $Frontend 'dist\index.html')) { Write-Ok 'frontend compilado' } else { Write-Fail 'frontend não compilado -> .\language-studio.ps1 setup' }
    if (Test-Path $DbFile) { Write-Ok 'base de dados' } else { Write-Warn2 'base de dados ainda não criada (criada no setup/start)' }
    if (Test-Path $VenvPython) {
        Write-Step 'Providers'
        $code = @'
import asyncio, json
from app.config.settings import get_settings
from app.application.container import build_container
async def main():
    c = build_container(get_settings())
    out = {}
    for n, p in (("llm", c.llm), ("stt", c.stt), ("tts", c.tts), ("vad", c.vad)):
        h = await p.health(); out[n] = {"status": h.status.value, "detail": h.detail, "models": h.models}
    out["llm"]["selected"] = c.settings.llm_model
    print(json.dumps(out))
asyncio.run(main())
'@
        # Código passado por stdin: o PowerShell 5.1 corrompe aspas duplas em argumentos nativos.
        Push-Location $Backend
        try { $json = $code | & $VenvPython - } finally { Pop-Location }
        $st = $json | ConvertFrom-Json
        foreach ($n in 'llm', 'stt', 'tts', 'vad') {
            $p = $st.$n
            if ($p.status -eq 'available') { Write-Ok "$n : $($p.detail)" } else { Write-Warn2 "$n : $($p.status) - $($p.detail)" }
        }
        if ($st.llm.status -eq 'available' -and ($st.llm.models -notcontains $st.llm.selected)) {
            Write-Warn2 "Modelo LLM selecionado '$($st.llm.selected)' não instalado. Instalados: $($st.llm.models -join ', ')"
        }
        if ($st.stt.status -ne 'available' -or $st.tts.status -ne 'available') {
            Write-Host '  Para voz: .\language-studio.ps1 setup -Voice  e  .\language-studio.ps1 models'
        }
    }
}

# ---------------------------------------------------------------- start/stop/status
function Get-Pids {
    if (Test-Path $PidFile) { return (Get-Content $PidFile -Raw | ConvertFrom-Json) }
    return $null
}

function Test-OwnedProcess($procId, [string]$expectName) {
    $p = Get-Process -Id $procId -ErrorAction SilentlyContinue
    return ($p -and $p.ProcessName -like "$expectName*")
}

function Start-Bg([string]$exe, [string[]]$arguments, [string]$cwd, [string]$logName) {
    $sp = @{
        FilePath = $exe; ArgumentList = $arguments; WorkingDirectory = $cwd; PassThru = $true
        RedirectStandardOutput = (Join-Path $LogDir "$logName.out.log")
        RedirectStandardError  = (Join-Path $LogDir "$logName.err.log")
    }
    if ($onWindows) { $sp.WindowStyle = 'Hidden' }
    return Start-Process @sp
}

function Test-Backend {
    try { return ((Invoke-RestMethod "$BackendUrl/api/health" -TimeoutSec 2).status -eq 'ok') } catch { return $false }
}

function Invoke-Start {
    if (-not (Test-Path $VenvPython)) { throw 'Instalação em falta. Corra primeiro: .\language-studio.ps1 setup' }
    if (Test-Backend) { Write-Ok "Já a correr em $BackendUrl"; return }
    New-Item -ItemType Directory -Force -Path $RunDir, $LogDir | Out-Null
    $pids = [ordered]@{}

    if ((Test-Cmd 'ollama')) {
        $ollamaUp = $false
        try { Invoke-RestMethod 'http://127.0.0.1:11434/api/version' -TimeoutSec 2 | Out-Null; $ollamaUp = $true } catch { }
        if (-not $ollamaUp) {
            Write-Step 'Iniciar Ollama (localhost)'
            $env:OLLAMA_HOST = '127.0.0.1:11434'
            $o = Start-Bg 'ollama' @('serve') $Root 'ollama'
            $pids.ollama = $o.Id
        }
    } else { Write-Warn2 'Ollama não instalado: a conversa não funcionará até o instalar.' }

    Write-Step 'Iniciar backend'
    $b = Start-Bg $VenvPython @('-m', 'uvicorn', 'app.main:app', '--host', '127.0.0.1', '--port', '8765') $Backend 'backend'
    $pids.backend = $b.Id

    if ($Dev) {
        Write-Step 'Iniciar frontend (Vite, modo desenvolvimento)'
        $npmCmd = if ($onWindows) { 'npm.cmd' } else { 'npm' }
        $f = Start-Bg $npmCmd @('run', 'dev') $Frontend 'frontend'
        $pids.frontend = $f.Id
    }
    $pids | ConvertTo-Json | Set-Content $PidFile -Encoding utf8

    for ($i = 0; $i -lt 30 -and -not (Test-Backend); $i++) { Start-Sleep -Milliseconds 500 }
    if (-not (Test-Backend)) { Write-Fail "Backend não arrancou. Ver $LogDir\backend.err.log"; return }
    $url = if ($Dev) { 'http://127.0.0.1:5173' } else { $BackendUrl }
    Write-Ok "Language Studio em $url"
    if (-not $NoBrowser) { Start-Process $url }
}

function Invoke-Stop {
    $p = Get-Pids
    if (-not $p) { Write-Ok 'Nada a parar (sem registo de processos).'; return }
    $expect = @{ backend = 'python'; frontend = 'node'; ollama = 'ollama' }
    foreach ($prop in $p.PSObject.Properties) {
        $id = [int]$prop.Value
        if ($prop.Name -eq 'frontend') {
            # npm lança node como filho: terminar a árvore deste PID apenas.
            if (Get-Process -Id $id -ErrorAction SilentlyContinue) {
                if ($onWindows) { & taskkill.exe /PID $id /T /F | Out-Null } else { Stop-Process -Id $id -Force }
                Write-Ok "frontend ($id) parado"
            }
            continue
        }
        if (Test-OwnedProcess $id $expect[$prop.Name]) {
            Stop-Process -Id $id -Force
            Write-Ok "$($prop.Name) ($id) parado"
        } else { Write-Warn2 "$($prop.Name) ($id) já não está a correr" }
    }
    Remove-Item $PidFile -Force
}

function Invoke-Status {
    $p = Get-Pids
    if ($p) { foreach ($prop in $p.PSObject.Properties) {
        $alive = [bool](Get-Process -Id ([int]$prop.Value) -ErrorAction SilentlyContinue)
        Write-Host ("  {0,-9} pid {1,-7} {2}" -f $prop.Name, $prop.Value, $(if ($alive) { 'a correr' } else { 'parado' }))
    } } else { Write-Host '  Sem processos registados.' }
    if (Test-Backend) {
        Write-Ok "Backend responde em $BackendUrl"
        $s = Invoke-RestMethod "$BackendUrl/api/system/status" -TimeoutSec 10
        foreach ($n in 'llm', 'stt', 'tts', 'vad') { Write-Host ("  {0,-4} {1,-14} {2}" -f $n, $s.$n.status, $s.$n.detail) }
    } else { Write-Warn2 'Backend não responde.' }
}

# ---------------------------------------------------------------- test / benchmark / models
function Invoke-Test {
    if (-not (Test-Path $VenvPython)) { throw 'Corra primeiro: .\language-studio.ps1 setup' }
    Write-Step 'Testes backend (pytest)'
    $marker = if ($RealModels) { 'real_models' } else { 'not real_models' }
    Invoke-Checked $VenvPython @('-m', 'pytest', '-m', $marker, '-q') $Backend
    if (-not $RealModels) {
        Write-Step 'Testes frontend (vitest)'
        $npmCmd = if ($onWindows) { 'npm.cmd' } else { 'npm' }
        Invoke-Checked $npmCmd @('test') $Frontend
    }
}

function Invoke-Benchmark {
    if (-not $Models) {
        try { $Models = @((Invoke-RestMethod 'http://127.0.0.1:11434/api/tags' -TimeoutSec 5).models | ForEach-Object { $_.name }) }
        catch { throw 'Ollama não responde. Inicie-o (.\language-studio.ps1 start) ou indique -Models.' }
    }
    Write-Step "Benchmark LLM: $($Models -join ', ')"
    Invoke-Checked $VenvPython (@((Join-Path $Root 'benchmarks\llm_multilingual.py'), '--models') + $Models)
    Write-Step "Benchmark voz ($Lang)"
    & $VenvPython (Join-Path $Root 'benchmarks\voice_pipeline.py') --lang $Lang
    if ($LASTEXITCODE -ne 0) { Write-Warn2 'Benchmark de voz não executado (ver mensagem acima).' }
}

function Invoke-Models {
    $args2 = @((Join-Path $Root 'scripts\download_models.py'))
    if ($Download) { $args2 += $Download; if ($Yes) { $args2 += '--yes' } } else { $args2 += '--list' }
    Invoke-Checked $VenvPython $args2
}

# ---------------------------------------------------------------- backup / restore
function Invoke-Backup {
    if (-not (Test-Path $DbFile)) { Write-Warn2 'Sem base de dados para copiar.'; return $null }
    $dir = Join-Path $Root 'data\backups'
    New-Item -ItemType Directory -Force -Path $dir | Out-Null
    $stamp = Get-Date -Format 'yyyyMMdd_HHmmss'
    $tmp = Join-Path $env:TEMP "ls_backup_$stamp"
    if (-not $env:TEMP) { $tmp = Join-Path ([System.IO.Path]::GetTempPath()) "ls_backup_$stamp" }
    New-Item -ItemType Directory -Force -Path $tmp | Out-Null
    $dst = Join-Path $tmp 'language_studio.db'
    # API de backup do SQLite: cópia consistente mesmo com a aplicação a correr (WAL).
    $code = "import sqlite3,sys; s=sqlite3.connect(sys.argv[1]); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()"
    Invoke-Checked $VenvPython @('-c', $code, $DbFile, $dst)
    $zip = Join-Path $dir "language_studio_$stamp.zip"
    Compress-Archive -Path (Join-Path $tmp '*') -DestinationPath $zip
    Remove-Item $tmp -Recurse -Force
    Write-Ok "Backup: $zip"
    return $zip
}

function Invoke-Restore {
    if (-not $File -or -not (Test-Path $File)) { throw 'Indique o ficheiro: .\language-studio.ps1 restore -File data\backups\<ficheiro>.zip' }
    if (Test-Backend) { throw 'Pare a aplicação primeiro: .\language-studio.ps1 stop' }
    if (-not $Yes) {
        $ans = Read-Host "Substituir a base de dados atual por '$File'? (é feito backup prévio) [s/N]"
        if ($ans -notmatch '^[sSyY]') { Write-Host 'Cancelado.'; return }
    }
    $pre = Invoke-Backup
    if ($pre) { Write-Ok "Backup prévio: $pre" }
    $tmp = Join-Path ([System.IO.Path]::GetTempPath()) ("ls_restore_" + [guid]::NewGuid())
    Expand-Archive -Path $File -DestinationPath $tmp
    $src = Join-Path $tmp 'language_studio.db'
    if (-not (Test-Path $src)) { Remove-Item $tmp -Recurse -Force; throw 'Arquivo inválido: language_studio.db em falta' }
    New-Item -ItemType Directory -Force -Path (Split-Path $DbFile) | Out-Null
    foreach ($ext in '-wal', '-shm') { if (Test-Path "$DbFile$ext") { Remove-Item "$DbFile$ext" -Force } }
    Copy-Item $src $DbFile -Force
    Remove-Item $tmp -Recurse -Force
    Write-Ok 'Base de dados restaurada. As migrações pendentes serão aplicadas no próximo start.'
}

switch ($Command) {
    'setup' { Invoke-Setup }
    'doctor' { Invoke-Doctor }
    'start' { Invoke-Start }
    'stop' { Invoke-Stop }
    'status' { Invoke-Status }
    'restart' { Invoke-Stop; Invoke-Start }
    'test' { Invoke-Test }
    'benchmark' { Invoke-Benchmark }
    'models' { Invoke-Models }
    'backup' { Invoke-Backup | Out-Null }
    'restore' { Invoke-Restore }
    default { Get-Help $PSCommandPath -Detailed | Select-Object -ExpandProperty description | Out-String | Write-Host }
}
