<#
.SYNOPSIS
    Diagnóstico de hardware e ferramentas para o Language Studio (Fase 0).

.DESCRIPTION
    Recolhe SO, CPU, RAM, GPU/VRAM, drivers, CUDA, disco, Python, Node.js, Git,
    Ollama, FFmpeg e dispositivos de áudio. Classifica o equipamento num perfil de
    execução e escreve:
        reports/hardware.json
        docs/HARDWARE_REPORT.md
    Só lê informação local. Não instala nem descarrega nada. Não envia dados para fora.

.EXAMPLE
    .\scripts\hardware-discovery.ps1
    .\scripts\hardware-discovery.ps1 -NoMarkdown
#>
[CmdletBinding()]
param(
    [string]$RepoRoot = (Split-Path -Parent $PSScriptRoot),
    [switch]$NoMarkdown
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$onWindows = ($PSVersionTable.PSEdition -eq 'Desktop') -or ((Get-Variable -Name IsWindows -ErrorAction SilentlyContinue) -and $IsWindows)

function Invoke-Safe([scriptblock]$Block, $Default = $null) {
    try { & $Block } catch { $Default }
}

function Get-ToolVersion([string]$Name, [string[]]$VersionArgs = @('--version')) {
    $cmd = Get-Command $Name -ErrorAction SilentlyContinue | Select-Object -First 1
    if (-not $cmd) { return [ordered]@{ available = $false; version = $null; path = $null } }
    $out = Invoke-Safe { (& $cmd.Source @VersionArgs 2>&1 | Select-Object -First 1) -as [string] } ''
    [ordered]@{ available = $true; version = ($out -replace '\s+$', ''); path = $cmd.Source }
}

function Get-RoundGB([double]$Bytes) { [math]::Round($Bytes / 1GB, 1) }

# ------------------------------------------------------------------ SO, CPU, RAM
$os = [ordered]@{ name = $null; version = $null; build = $null; architecture = $null }
$cpu = [ordered]@{ name = $null; cores = $null; threads = $null; max_clock_mhz = $null; avx2 = $null }
$ram = [ordered]@{ total_gb = $null; available_gb = $null }

if ($onWindows) {
    $w = Get-CimInstance Win32_OperatingSystem
    $os.name = $w.Caption; $os.version = $w.Version; $os.build = $w.BuildNumber; $os.architecture = $w.OSArchitecture
    $ram.total_gb = Get-RoundGB ([double]$w.TotalVisibleMemorySize * 1KB)
    $ram.available_gb = Get-RoundGB ([double]$w.FreePhysicalMemory * 1KB)
    $p = Get-CimInstance Win32_Processor
    $cpu.name = (($p | Select-Object -First 1).Name).Trim()
    $cpu.cores = ($p | Measure-Object NumberOfCores -Sum).Sum
    $cpu.threads = ($p | Measure-Object NumberOfLogicalProcessors -Sum).Sum
    $cpu.max_clock_mhz = ($p | Select-Object -First 1).MaxClockSpeed
    # IsProcessorFeaturePresent(PF_AVX2_INSTRUCTIONS_AVAILABLE = 40)
    $cpu.avx2 = Invoke-Safe {
        Add-Type -Namespace LS -Name K32 -MemberDefinition '[DllImport("kernel32.dll")] public static extern bool IsProcessorFeaturePresent(uint f);' -ErrorAction SilentlyContinue
        [LS.K32]::IsProcessorFeaturePresent(40)
    }
} else {
    # Modo de teste fora do Windows (Linux/macOS). O alvo do projeto é Windows.
    $os.name = [System.Runtime.InteropServices.RuntimeInformation]::OSDescription
    $os.architecture = [System.Runtime.InteropServices.RuntimeInformation]::OSArchitecture.ToString()
    $cpu.threads = [Environment]::ProcessorCount
    if (Test-Path /proc/cpuinfo) {
        $ci = Get-Content /proc/cpuinfo
        $cpu.name = (($ci | Where-Object { $_ -like 'model name*' } | Select-Object -First 1) -split ':', 2)[1].Trim()
        $cpu.avx2 = [bool]($ci | Where-Object { $_ -like 'flags*' -and $_ -match '\bavx2\b' } | Select-Object -First 1)
        $cpu.cores = @($ci | Where-Object { $_ -like 'core id*' } | Sort-Object -Unique).Count
    }
    if (Test-Path /proc/meminfo) {
        $mi = Get-Content /proc/meminfo
        $kb = { param($k) [double](($mi | Where-Object { $_ -like "$k*" }) -replace '[^0-9]', '') * 1KB }
        $ram.total_gb = Get-RoundGB (& $kb 'MemTotal')
        $ram.available_gb = Get-RoundGB (& $kb 'MemAvailable')
    }
}

# ------------------------------------------------------------------ GPU
$gpus = @()
if ($onWindows) {
    # Win32_VideoController.AdapterRAM satura em 4 GB; o registo tem o valor de 64 bits.
    $regVram = @{}
    $classKey = 'HKLM:\SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}'
    Get-ChildItem $classKey -ErrorAction SilentlyContinue | ForEach-Object {
        $props = Get-ItemProperty $_.PSPath -ErrorAction SilentlyContinue
        if ($props -and $props.PSObject.Properties['DriverDesc'] -and $props.PSObject.Properties['HardwareInformation.qwMemorySize']) {
            $regVram[$props.DriverDesc] = [double]$props.'HardwareInformation.qwMemorySize'
        }
    }
    foreach ($vc in Get-CimInstance Win32_VideoController) {
        $bytes = if ($regVram.ContainsKey($vc.Name)) { $regVram[$vc.Name] } else { [double]$vc.AdapterRAM }
        $vendor = switch -Regex ($vc.Name) { 'NVIDIA' { 'nvidia' } 'AMD|Radeon' { 'amd' } 'Intel' { 'intel' } default { 'other' } }
        $gpus += [ordered]@{
            name = $vc.Name; vendor = $vendor; vram_gb = (Get-RoundGB $bytes)
            vram_source = $(if ($regVram.ContainsKey($vc.Name)) { 'registry' } else { 'wmi (pode saturar em 4 GB)' })
            driver_version = $vc.DriverVersion; driver_date = $(if ($vc.DriverDate) { $vc.DriverDate.ToString('yyyy-MM-dd') } else { $null })
        }
    }
}

$nvidia = [ordered]@{ smi_available = $false; driver = $null; cuda_driver_version = $null; gpus = @() }
$smi = Get-Command nvidia-smi -ErrorAction SilentlyContinue
if ($smi) {
    $nvidia.smi_available = $true
    $rows = Invoke-Safe { & $smi.Source --query-gpu=name,memory.total,memory.free,driver_version,compute_cap --format=csv,noheader,nounits 2>$null } @()
    foreach ($r in @($rows)) {
        $f = $r -split ',\s*'
        if ($f.Count -ge 4) {
            $nvidia.driver = $f[3]
            $nvidia.gpus += [ordered]@{ name = $f[0]; vram_total_gb = [math]::Round([double]$f[1] / 1024, 1)
                vram_free_gb = [math]::Round([double]$f[2] / 1024, 1); compute_capability = $(if ($f.Count -ge 5) { $f[4] } else { $null }) }
        }
    }
    $head = Invoke-Safe { (& $smi.Source 2>$null) -join "`n" } ''
    if ($head -match 'CUDA Version:\s*([0-9.]+)') { $nvidia.cuda_driver_version = $Matches[1] }
}

# ------------------------------------------------------------------ Disco
$disks = @()
if ($onWindows) {
    foreach ($d in Get-CimInstance Win32_LogicalDisk -Filter 'DriveType=3') {
        $disks += [ordered]@{ drive = $d.DeviceID; total_gb = (Get-RoundGB $d.Size); free_gb = (Get-RoundGB $d.FreeSpace) }
    }
} else {
    $di = [System.IO.DriveInfo]::new($RepoRoot)
    $disks += [ordered]@{ drive = $di.Name; total_gb = (Get-RoundGB $di.TotalSize); free_gb = (Get-RoundGB $di.AvailableFreeSpace) }
}
$repoDrive = Invoke-Safe { [System.IO.Path]::GetPathRoot((Resolve-Path $RepoRoot).Path) } $null
$repoFree = Invoke-Safe { Get-RoundGB ([System.IO.DriveInfo]::new($RepoRoot).AvailableFreeSpace) } $null

# ------------------------------------------------------------------ Ferramentas
$python = Get-ToolVersion 'python'
if (-not $python.available -or $python.version -match 'Microsoft Store|was not found') {
    $py = Get-ToolVersion 'py' @('-3', '--version')
    if ($py.available) { $python = $py }
}
$tools = [ordered]@{
    python  = $python
    uv      = Get-ToolVersion 'uv'
    node    = Get-ToolVersion 'node'
    npm     = Get-ToolVersion 'npm'
    git     = Get-ToolVersion 'git'
    ollama  = Get-ToolVersion 'ollama'
    ffmpeg  = Get-ToolVersion 'ffmpeg' @('-version')
    nvcc    = Get-ToolVersion 'nvcc'
}
$ollamaServer = [ordered]@{ reachable = $false; version = $null; models = @() }
try {
    $v = Invoke-RestMethod -Uri 'http://127.0.0.1:11434/api/version' -TimeoutSec 3
    $ollamaServer.reachable = $true; $ollamaServer.version = $v.version
    $t = Invoke-RestMethod -Uri 'http://127.0.0.1:11434/api/tags' -TimeoutSec 5
    $ollamaServer.models = @($t.models | ForEach-Object { [ordered]@{ name = $_.name; size_gb = (Get-RoundGB $_.size) } })
} catch { }

# ------------------------------------------------------------------ Áudio
$audio = [ordered]@{ devices = @(); endpoints = @() }
if ($onWindows) {
    $audio.devices = @(Invoke-Safe { Get-CimInstance Win32_SoundDevice | ForEach-Object { [ordered]@{ name = $_.Name; status = $_.Status } } } @())
    $audio.endpoints = @(Invoke-Safe {
        Get-PnpDevice -Class AudioEndpoint -PresentOnly -ErrorAction Stop |
            ForEach-Object { [ordered]@{ name = $_.FriendlyName; status = $_.Status } }
    } @())
}

# ------------------------------------------------------------------ Classificação
$bestNvidiaVram = 0
if ($nvidia.gpus.Count) { $bestNvidiaVram = ($nvidia.gpus | ForEach-Object { $_.vram_total_gb } | Measure-Object -Maximum).Maximum }
elseif ($gpus | Where-Object { $_.vendor -eq 'nvidia' }) {
    $bestNvidiaVram = ($gpus | Where-Object { $_.vendor -eq 'nvidia' } | ForEach-Object { $_.vram_gb } | Measure-Object -Maximum).Maximum
}
$otherGpu = @($gpus | Where-Object { $_.vendor -in @('amd', 'intel') -and $_.vram_gb -ge 4 })
$ramGb = $(if ($ram.total_gb) { [double]$ram.total_gb } else { 0.0 })

$execProfile = 'cpu_only'
$reasons = @()
if ($bestNvidiaVram -ge 16 -and $ramGb -ge 32) { $execProfile = 'high_performance'; $reasons += "GPU NVIDIA com $bestNvidiaVram GB de VRAM e $ramGb GB de RAM" }
elseif ($bestNvidiaVram -ge 8 -and $ramGb -ge 16) { $execProfile = 'balanced'; $reasons += "GPU NVIDIA com $bestNvidiaVram GB de VRAM e $ramGb GB de RAM" }
elseif ($bestNvidiaVram -ge 4) { $execProfile = 'low_resource'; $reasons += "GPU NVIDIA com apenas $bestNvidiaVram GB de VRAM ou RAM < 16 GB" }
elseif ($ramGb -lt 16) { $execProfile = 'low_resource'; $reasons += "Sem GPU NVIDIA utilizável e $ramGb GB de RAM" }
else { $execProfile = 'cpu_only'; $reasons += "Sem GPU NVIDIA utilizável; $ramGb GB de RAM" }
if ($otherGpu.Count -and $bestNvidiaVram -lt 4) {
    $reasons += "GPU $($otherGpu[0].name) detetada: aceleração no Ollama depende do suporte ROCm/Vulkan para este modelo, a verificar no benchmark"
}
if ($cpu.avx2 -eq $false) { $reasons += 'CPU sem AVX2: inferência em CPU será muito lenta' }

$warnings = @()
if ($repoFree -ne $null -and $repoFree -lt 20) { $warnings += "Apenas $repoFree GB livres no disco do repositório; recomenda-se >= 20 GB para modelos" }
foreach ($k in 'python', 'node', 'git') { if (-not $tools[$k].available) { $warnings += "$k não encontrado no PATH" } }
if (-not $tools.ollama.available) { $warnings += 'Ollama não instalado (necessário para a Fase 2)' }
elseif (-not $ollamaServer.reachable) { $warnings += 'Ollama instalado mas o servidor não responde em 127.0.0.1:11434' }

$report = [ordered]@{
    schema_version = 1
    generated_at   = (Get-Date).ToString('yyyy-MM-ddTHH:mm:ssK')
    hostname_hash  = Invoke-Safe { $sha = [System.Security.Cryptography.SHA256]::Create(); ([BitConverter]::ToString($sha.ComputeHash([Text.Encoding]::UTF8.GetBytes([Environment]::MachineName))) -replace '-', '').Substring(0, 12) } $null
    is_windows     = [bool]$onWindows
    os = $os; cpu = $cpu; ram = $ram; gpus = $gpus; nvidia = $nvidia
    disks = $disks; repo_drive = $repoDrive; repo_free_gb = $repoFree
    tools = $tools; ollama_server = $ollamaServer; audio = $audio
    classification = [ordered]@{ profile = $execProfile; reasons = $reasons }
    warnings = $warnings
}

$reportsDir = Join-Path $RepoRoot 'reports'
New-Item -ItemType Directory -Force -Path $reportsDir | Out-Null
$jsonPath = Join-Path $reportsDir 'hardware.json'
$report | ConvertTo-Json -Depth 8 | Set-Content -Path $jsonPath -Encoding utf8

if (-not $NoMarkdown) {
    $md = New-Object System.Collections.Generic.List[string]
    $md.Add('# Relatório de hardware'); $md.Add('')
    $md.Add("Gerado automaticamente por ``scripts/hardware-discovery.ps1`` em $($report.generated_at). Dados brutos: ``reports/hardware.json``.")
    $md.Add('')
    $md.Add("**Perfil de execução:** ``$execProfile``"); $md.Add('')
    foreach ($r in $reasons) { $md.Add("- $r") }
    $md.Add(''); $md.Add('## Sistema'); $md.Add('')
    $md.Add('| Item | Valor |'); $md.Add('|---|---|')
    $md.Add("| Sistema operativo | $($os.name) $($os.version) (build $($os.build), $($os.architecture)) |")
    $md.Add("| CPU | $($cpu.name) |")
    $md.Add("| Núcleos / threads | $($cpu.cores) / $($cpu.threads) |")
    $md.Add("| AVX2 | $($cpu.avx2) |")
    $md.Add("| RAM total / disponível | $($ram.total_gb) GB / $($ram.available_gb) GB |")
    $md.Add("| Espaço livre no disco do repositório | $repoFree GB |")
    $md.Add(''); $md.Add('## GPU'); $md.Add('')
    if ($gpus.Count) {
        $md.Add('| GPU | VRAM | Fonte VRAM | Driver |'); $md.Add('|---|---|---|---|')
        foreach ($g in $gpus) { $md.Add("| $($g.name) | $($g.vram_gb) GB | $($g.vram_source) | $($g.driver_version) ($($g.driver_date)) |") }
    } else { $md.Add('Nenhuma GPU identificada (ou execução fora do Windows).') }
    $md.Add(''); $md.Add("nvidia-smi: $($nvidia.smi_available); driver: $($nvidia.driver); CUDA (driver): $($nvidia.cuda_driver_version)")
    $md.Add(''); $md.Add('## Ferramentas'); $md.Add('')
    $md.Add('| Ferramenta | Disponível | Versão |'); $md.Add('|---|---|---|')
    foreach ($k in $tools.Keys) { $md.Add("| $k | $($tools[$k].available) | $($tools[$k].version) |") }
    $md.Add(''); $md.Add("Servidor Ollama: reachable=$($ollamaServer.reachable), versão=$($ollamaServer.version)")
    foreach ($m in $ollamaServer.models) { $md.Add("- $($m.name) ($($m.size_gb) GB)") }
    $md.Add(''); $md.Add('## Áudio'); $md.Add('')
    foreach ($a in $audio.endpoints) { $md.Add("- $($a.name) [$($a.status)]") }
    if (-not $audio.endpoints.Count) { foreach ($a in $audio.devices) { $md.Add("- $($a.name) [$($a.status)]") } }
    $md.Add(''); $md.Add('## Avisos'); $md.Add('')
    if ($warnings.Count) { foreach ($w in $warnings) { $md.Add("- $w") } } else { $md.Add('Nenhum.') }
    $docs = Join-Path $RepoRoot 'docs'
    New-Item -ItemType Directory -Force -Path $docs | Out-Null
    ($md -join "`n") + "`n" | Set-Content -Path (Join-Path $docs 'HARDWARE_REPORT.md') -Encoding utf8
}

Write-Host "Perfil: $execProfile" -ForegroundColor Cyan
$reasons | ForEach-Object { Write-Host "  - $_" }
$warnings | ForEach-Object { Write-Host "  ! $_" -ForegroundColor Yellow }
Write-Host "Relatório: $jsonPath"
