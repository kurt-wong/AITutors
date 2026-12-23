#requires -Version 5.1
<#
AITutors AUTOMATED-VERIFICATION launcher — not the daily one.

Role split (Owner decision, 2026-12-13):

  daily use              Infrastructure\scripts\start-aitutors-lan.ps1
                         home D:\Project\AITutors\DeepTutor, auth enabled,
                         ports 18010 / 3782
  automated verification this script
                         home D:\Project\AITutors\DeepTutor\data_e2e, auth off,
                         ports 18010 / 3782

The two stacks share ports, so they are mutually exclusive by construction: this
script refuses to start when a port is already in use. Stop the daily stack
before a test run, and stop the test stack (`-Stop`) before daily use; never run
both over the same machine.

It pins the runtime home, ports, Next dist directory, writable SQLite temp
directory and API base so a stale `.next` build or an old `backend_port` cannot
leak into the current process.

Usage:
  powershell -ExecutionPolicy Bypass -File scripts\start-aitutors-runtime.ps1 [-Preflight]
  powershell -ExecutionPolicy Bypass -File scripts\start-aitutors-runtime.ps1 -Stop

Requirements:
  QCORE_DATABASE_URL must already be set in the shell.
#>
[CmdletBinding()]
param(
    [string]$RuntimeHome = 'D:\Project\AITutors\DeepTutor\data_e2e',
    [switch]$Stop,
    # Verify paths, ports and SQLite temp storage, then exit without starting
    # anything. Useful before a scheduled start and for change verification.
    [switch]$Preflight
)

$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $PSScriptRoot
$Python = Join-Path $Root 'DeepTutor\.venv\Scripts\python.exe'
$TscDir = Join-Path $Root 'Teaching Script Compiler'
$DtDir = Join-Path $Root 'DeepTutor'
$WebDir = Join-Path $DtDir 'web'
$LogDir = Join-Path $DtDir 'runs'
# SQLite temp storage is separate from the database: a query that needs a temp
# B-tree fails with "unable to open database file" when the process cannot
# create a temp file. Primary lives in the project, fallback outside it, so a
# broken project tree cannot disable both. Availability is proven by
# deeptutor.services.sqlite_runtime (create/write/read/delete + a forced SQLite
# temp sort), not inferred from these variables being set. This launcher is the
# canonical entry point, so it must gate on the same check as the backend.
#
# An explicit pre-set override wins, so the temp tree can be moved (or a test can
# exercise the fallback / fail-closed paths) without editing this file. The
# pinned project paths remain the default.
$SqliteTempPrimary = if ($env:DEEPTUTOR_SQLITE_TEMP_PRIMARY) { $env:DEEPTUTOR_SQLITE_TEMP_PRIMARY } else { Join-Path $LogDir 'sqlite-temp' }
$SqliteTempFallback = if ($env:DEEPTUTOR_SQLITE_TEMP_FALLBACK) { $env:DEEPTUTOR_SQLITE_TEMP_FALLBACK } else { 'D:\AITutors-runtime\sqlite-temp' }
$TempDir = $SqliteTempPrimary
$Ports = [ordered]@{
    qcore  = 8811
    tsc    = 8820
    dt     = 18010
    web    = 3782
    asset  = 8812
    lesson = 8821
}

# Port inspection uses `netstat` rather than Get-NetTCPConnection: under the
# DSH Windows sandbox the CIM-backed cmdlet is denied, so it reports every port
# as free and -Stop silently does nothing. `netstat -ano` only needs the TCP
# table and works in both confined and normal shells.
function Get-ListeningPids([int]$Port) {
    $pids = @()
    foreach ($line in (& netstat -ano | Select-String 'LISTENING')) {
        $parts = ($line.Line.Trim() -split '\s+')
        if ($parts.Count -ge 5 -and $parts[1] -match ":$Port$" -and $parts[4] -match '^\d+$') {
            $pids += [int]$parts[4]
        }
    }
    return @($pids | Select-Object -Unique)
}

function Test-Port([int]$Port) {
    return (Get-ListeningPids $Port).Count -gt 0
}

function Stop-Port([int]$Port) {
    foreach ($processId in (Get-ListeningPids $Port)) {
        Stop-Process -Id $processId -Force -ErrorAction SilentlyContinue
    }
}

if ($Stop) {
    foreach ($port in $Ports.Values) { Stop-Port $port }
    Start-Sleep -Seconds 2
    $still = @($Ports.Values | Where-Object { Test-Port $_ })
    if ($still.Count -gt 0) {
        throw "Ports still listening after stop: $($still -join ', ')"
    }
    Write-Host 'AITutors runtime stopped.'
    exit 0
}

foreach ($path in @($Python, $TscDir, $DtDir, $WebDir)) {
    if (-not (Test-Path -LiteralPath $path)) { throw "Missing runtime path: $path" }
}
New-Item -ItemType Directory -Force -Path $LogDir | Out-Null

# Local-only infrastructure credentials (gitignored). No secrets in this file.
$paperEnv = Join-Path $DtDir '.env.paper'
if (Test-Path -LiteralPath $paperEnv) {
    foreach ($line in Get-Content -LiteralPath $paperEnv -Encoding utf8) {
        $trimmed = $line.Trim()
        if (-not $trimmed -or $trimmed.StartsWith('#')) { continue }
        $idx = $trimmed.IndexOf('=')
        if ($idx -le 0) { continue }
        $key = $trimmed.Substring(0, $idx).Trim()
        $value = $trimmed.Substring($idx + 1).Trim()
        [Environment]::SetEnvironmentVariable($key, $value, 'Process')
    }
}

$tokenLine = Get-Content -LiteralPath (Join-Path $TscDir '.env.local') -Encoding utf8 |
    Where-Object { $_ -like 'TSC_SERVICE_TOKEN=*' } |
    Select-Object -First 1
if (-not $tokenLine) { throw 'TSC_SERVICE_TOKEN is missing from Teaching Script Compiler/.env.local' }
$tscToken = $tokenLine.Substring('TSC_SERVICE_TOKEN='.Length).Trim()

# One runtime environment: backend, frontend and SQLite all read the same
# home and the same writable temp directory.
$env:DEEPTUTOR_HOME = $RuntimeHome
$env:DEEPTUTOR_SQLITE_TEMP_PRIMARY = $SqliteTempPrimary
$env:DEEPTUTOR_SQLITE_TEMP_FALLBACK = $SqliteTempFallback
# Native command stderr must not abort the launcher: capture the probe's JSON
# and decide from its exit code instead.
$previousEap = $ErrorActionPreference
$ErrorActionPreference = 'Continue'
$tempProbeOutput = & $Python -m deeptutor.services.sqlite_runtime ensure 2>&1
$tempProbeExit = $LASTEXITCODE
$ErrorActionPreference = $previousEap
$tempProbeOutput | ForEach-Object { Write-Host "  sqlite-temp  $_" }
if ($tempProbeExit -ne 0) {
    throw "SQLite temp storage is unavailable on both primary ($SqliteTempPrimary) and fallback ($SqliteTempFallback). Refusing to start."
}
$TempDir = $SqliteTempPrimary
try {
    $tempReport = ($tempProbeOutput -join "`n") | ConvertFrom-Json
    if ($tempReport -and $tempReport.active) { $TempDir = [string]$tempReport.active }
} catch {
    Write-Host '  sqlite-temp  could not parse probe JSON; using primary path'
}
$env:TEMP = $TempDir
$env:TMP = $TempDir
$env:SQLITE_TMPDIR = $TempDir

if ($Preflight) {
    Write-Host 'AITutors runtime preflight OK'
    Write-Host '  Role        automated verification (test data; stop the daily LAN stack first)'
    Write-Host "  Home        $RuntimeHome"
    Write-Host "  Temp        $TempDir"
    exit 0
}

if (-not $env:QCORE_DATABASE_URL) {
    throw 'QCORE_DATABASE_URL is not set. Set it in this shell before starting.'
}

$busy = @($Ports.Values | Where-Object { Test-Port $_ })
if ($busy.Count -gt 0) {
    throw "Runtime ports already in use ($($busy -join ', ')). Run with -Stop first."
}
$env:AUTH_ENABLED = 'false'
$env:QCORE_STUDENT_API_HOST = '127.0.0.1'
$env:QCORE_STUDENT_API_PORT = '8811'
$env:QCORE_STUDENT_API_BASE = 'http://127.0.0.1:8811'
$env:TSC_BASE_URL = 'http://127.0.0.1:8820'
$env:TSC_SERVICE_TOKEN = $tscToken
$env:NEXT_PUBLIC_QCORE_ASSET_BASE = 'http://127.0.0.1:8812'
$env:DEEPTUTOR_API_BASE_URL = 'http://127.0.0.1:18010'
$env:BACKEND_PORT = '18010'
$env:NEXT_PUBLIC_API_BASE = 'http://127.0.0.1:18010'
$env:NEXT_PUBLIC_AUTH_ENABLED = 'false'
$env:DEEPTUTOR_NEXT_DIST_DIR = '.next_run'

function Start-RuntimeProcess(
    [string]$Name,
    [string]$Executable,
    [string[]]$Arguments,
    [string]$WorkingDirectory
) {
    Start-Process -FilePath $Executable -ArgumentList $Arguments `
        -WindowStyle Hidden `
        -WorkingDirectory $WorkingDirectory `
        -RedirectStandardOutput (Join-Path $LogDir "start_$Name.log") `
        -RedirectStandardError (Join-Path $LogDir "start_$Name.err") `
        | Out-Null
}

$env:PYTHONPATH = (Join-Path $Root 'Question Core')
Start-RuntimeProcess 'qcore' $Python @('-m', 'strict_adapter.student_api_server') (Join-Path $Root 'Question Core')

$env:PYTHONPATH = $TscDir
Start-RuntimeProcess 'tsc' $Python @('run_tsc_server.py', '--host', '127.0.0.1', '--port', '8820') $TscDir

$env:PYTHONPATH = $DtDir
Start-RuntimeProcess 'dt' $Python @('-m', 'uvicorn', 'deeptutor.api.main:app', '--host', '127.0.0.1', '--port', '18010') $DtDir
Start-RuntimeProcess 'web' 'C:\Program Files\nodejs\node.exe' @('node_modules/next/dist/bin/next', 'dev', '-p', '3782') $WebDir

$env:PYTHONPATH = (Join-Path $Root 'Question Core')
$allowlist = Join-Path $Root 'runs\qcore_six_subject_accept_01\execution\asset_allowlist_175.json'
$assetRoot = Join-Path $Root 'runs\qcore_six_subject_accept_01\production\ocr'
if (-not (Test-Path -LiteralPath $allowlist)) { throw "Missing asset allowlist: $allowlist" }
Start-RuntimeProcess 'asset' $Python @(
    'strict_adapter\asset_whitelist_server.py',
    '--allowlist', $allowlist,
    '--root', $assetRoot,
    '--port', '8812'
) (Join-Path $Root 'Question Core')

Start-RuntimeProcess 'lesson' 'C:\Program Files\nodejs\node.exe' @(
    'node_modules/vite/bin/vite.js', '--host', '127.0.0.1', '--port', '8821'
) (Join-Path $Root 'Interactive Lesson')

for ($i = 0; $i -lt 40; $i++) {
    Start-Sleep -Seconds 1
    $missing = @($Ports.Values | Where-Object { -not (Test-Port $_) })
    if ($missing.Count -eq 0) { break }
}
$missing = @($Ports.Values | Where-Object { -not (Test-Port $_) })
if ($missing.Count -gt 0) {
    throw "Runtime failed to start. Missing ports: $($missing -join ', '). Check $LogDir\start_*.err"
}

Write-Host 'AITutors runtime is up:'
Write-Host '  QCore       http://127.0.0.1:8811'
Write-Host '  TSC         http://127.0.0.1:8820'
Write-Host '  DeepTutor   http://127.0.0.1:18010'
Write-Host '  Web         http://127.0.0.1:3782/learning/practice/qcore'
Write-Host '  Assets      http://127.0.0.1:8812'
Write-Host '  Lesson      http://127.0.0.1:8821'
Write-Host "  Home        $RuntimeHome"
Write-Host "  Temp        $TempDir"
