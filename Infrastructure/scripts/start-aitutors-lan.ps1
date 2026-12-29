# Start AITutors LAN entry in dependency order.
# 1) Docker Desktop + aitutor-infra (PostgreSQL / MinIO / Redis / nginx)
# 2) DeepTutor backend (127.0.0.1:18010) + frontend (0.0.0.0:3782)
# 3) Verify the LAN entry (0.0.0.0:8668)
# Intended for Windows logon (DeepTutor is a host process, not a container).
#
# Role split (Owner decision, 2026-12-13):
#   daily use              this script
#                          home D:\Project\AITutors\DeepTutor (formal accounts),
#                          auth enabled, ports 18010 / 3782
#   automated verification scripts\start-aitutors-runtime.ps1
#                          home ...\DeepTutor\data_e2e (test data), auth off,
#                          ports 18010 / 3782
# The two stacks share ports and must never run at the same time. This script
# cannot tell which home is already serving 18010, so if it reports "DeepTutor
# already reachable" you must confirm the test stack is stopped; otherwise the
# LAN would proxy a test-data backend.

$ErrorActionPreference = 'Continue'
$root = 'D:\Project\AITutors'
$infra = Join-Path $root 'Infrastructure'
$deep = Join-Path $root 'DeepTutor'
$logDir = Join-Path $deep 'data\user\runtime'
$log = Join-Path $logDir 'lan-start.log'
New-Item -ItemType Directory -Force -Path $logDir | Out-Null

function Write-Log([string]$msg) {
    $line = "{0} {1}" -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'), $msg
    Add-Content -LiteralPath $log -Value $line -Encoding utf8
}

function Test-Url([string]$url) {
    try {
        $r = Invoke-WebRequest -Uri $url -UseBasicParsing -TimeoutSec 5 -MaximumRedirection 0
        return ($r.StatusCode -ge 200 -and $r.StatusCode -lt 400)
    } catch {
        if ($_.Exception.Response -and [int]$_.Exception.Response.StatusCode -ge 200 -and [int]$_.Exception.Response.StatusCode -lt 400) { return $true }
        return $false
    }
}

function Test-TcpPort([int]$port) {
    $client = New-Object System.Net.Sockets.TcpClient
    try {
        $client.Connect('127.0.0.1', $port)
        return $true
    } catch {
        return $false
    } finally {
        $client.Dispose()
    }
}

Write-Log 'start requested'
$docker = Get-Command docker -ErrorAction SilentlyContinue
if ($docker) {
    for ($i = 0; $i -lt 60; $i++) {
        docker info *> $null
        if ($LASTEXITCODE -eq 0) { break }
        Start-Sleep -Seconds 2
    }
    Push-Location $infra
    try {
        docker compose up -d 2>&1 | ForEach-Object { Write-Log ("compose: " + $_) }
    } finally { Pop-Location }
} else {
    Write-Log 'docker CLI not found; skipping infra'
}

# Shared host Python for QCore, retrieval, TSC and the DeepTutor launcher.
$python = Join-Path $deep '.venv\Scripts\python.exe'

# SQLite temp storage is not the database. A statement whose plan contains
# "USE TEMP B-TREE" needs a temp file; if the process cannot create one, the
# read fails with "unable to open database file" even though the database is
# healthy. That is what broke GET /api/sessions/<id> on 2026-12-12: the service
# inherited a %TEMP% its child processes were denied.
#
# Primary lives inside the project, fallback outside it, so a broken project
# tree cannot disable both. Availability is proven (create/write/read/delete +
# a forced SQLite temp sort), not inferred from the variable being set. The
# same check runs again inside the backend at startup; this preflight is what
# makes a bad environment stop the launch instead of surfacing later to a user.
$sqliteTempPrimary = if ($env:DEEPTUTOR_SQLITE_TEMP_PRIMARY) { $env:DEEPTUTOR_SQLITE_TEMP_PRIMARY } else { Join-Path $deep 'runs\sqlite-temp' }
$sqliteTempFallback = if ($env:DEEPTUTOR_SQLITE_TEMP_FALLBACK) { $env:DEEPTUTOR_SQLITE_TEMP_FALLBACK } else { 'D:\AITutors-runtime\sqlite-temp' }
$env:DEEPTUTOR_SQLITE_TEMP_PRIMARY = $sqliteTempPrimary
$env:DEEPTUTOR_SQLITE_TEMP_FALLBACK = $sqliteTempFallback
Write-Log ("sqlite temp candidates: primary=$sqliteTempPrimary fallback=$sqliteTempFallback")
$tempProbeOutput = & $python -m deeptutor.services.sqlite_runtime ensure 2>&1
$tempProbeExit = $LASTEXITCODE
foreach ($line in $tempProbeOutput) { Write-Log ("sqlite-temp: " + $line) }
if ($tempProbeExit -ne 0) {
    Write-Log 'sqlite temp storage unavailable on both primary and fallback; aborting startup'
    exit 1
}
$sqliteTempActive = $sqliteTempPrimary
try {
    $tempReport = ($tempProbeOutput -join "`n") | ConvertFrom-Json
    if ($tempReport -and $tempReport.active) { $sqliteTempActive = [string]$tempReport.active }
} catch {
    Write-Log 'sqlite-temp: could not parse probe JSON; using primary path'
}
$env:TMP = $sqliteTempActive
$env:TEMP = $sqliteTempActive
$env:SQLITE_TMPDIR = $sqliteTempActive
Write-Log ("sqlite temp active: " + $sqliteTempActive)
# The mastery teaching-material tool reads the isolated LML schema. Build the
# URL from the local Infrastructure .env only into this process environment;
# never print or commit the password.
if (-not $env:LEARNING_MATERIAL_DB_URL) {
    $envFile = Join-Path $infra '.env'
    if (Test-Path $envFile) {
        $pwLine = Get-Content -LiteralPath $envFile |
            Where-Object { $_ -match '^QCORE_APP_PASSWORD=' } |
            Select-Object -First 1
        if ($pwLine) {
            $pw = $pwLine.Substring($pwLine.IndexOf('=') + 1)
            $env:LEARNING_MATERIAL_DB_URL = (
                'postgresql://qcore_app:' + [uri]::EscapeDataString($pw) +
                '@127.0.0.1:55432/qcore_dev_test'
            )
        }
    }
}
# QCore Student API (8811) is the read-only source for the Question Core panel.
# It is a host process because it reuses the QCore repository and DB config.
$qcoreRoot = Join-Path $root 'Question Core'
$qcoreScript = Join-Path $qcoreRoot 'strict_adapter\student_api_server.py'
$qcoreDb = [Environment]::GetEnvironmentVariable('QCORE_DATABASE_URL', 'User')
if (-not $qcoreDb) { $qcoreDb = $env:QCORE_DATABASE_URL }
if ($qcoreDb -and (Test-Path -LiteralPath $qcoreScript)) {
    if (-not (Test-Url 'http://127.0.0.1:8811/student/questions?limit=1&offset=0')) {
        Write-Log 'starting QCore Student API on 8811'
        $env:QCORE_DATABASE_URL = $qcoreDb
        $env:QCORE_STUDENT_API_PORT = '8811'
        Start-Process -FilePath $python `
            -ArgumentList @('-X', 'utf8', 'strict_adapter\student_api_server.py') `
            -WorkingDirectory $qcoreRoot `
            -RedirectStandardOutput (Join-Path $logDir 'qcore-student-8811.log') `
            -RedirectStandardError (Join-Path $logDir 'qcore-student-8811.log.err') `
            -WindowStyle Hidden | Out-Null
        for ($i = 0; $i -lt 90; $i++) {
            if (Test-Url 'http://127.0.0.1:8811/student/questions?limit=1&offset=0') { break }
            Start-Sleep -Seconds 1
        }
    } else {
        Write-Log 'QCore Student API already reachable'
    }
} else {
    Write-Log 'QCore Student API skipped: QCORE_DATABASE_URL or server script missing'
}

# Unified retrieval (8810) serves the FTS index used by ordinary Chat and LML.
$retrievalScript = Join-Path $root 'Knowledge Intelligence\Retrieval\server.py'
if (Test-Path -LiteralPath $retrievalScript) {
    if (-not (Test-Url 'http://127.0.0.1:8810/health')) {
        Write-Log 'starting unified retrieval on 8810'
        Start-Process -FilePath $python `
            -ArgumentList @('-X', 'utf8', ('"' + $retrievalScript + '"')) `
            -WorkingDirectory $root `
            -RedirectStandardOutput (Join-Path $logDir 'retrieval-8810.log') `
            -RedirectStandardError (Join-Path $logDir 'retrieval-8810.log.err') `
            -WindowStyle Hidden | Out-Null
        for ($i = 0; $i -lt 60; $i++) {
            if (Test-Url 'http://127.0.0.1:8810/health') { break }
            Start-Sleep -Seconds 1
        }
    } else {
        Write-Log 'unified retrieval already reachable'
    }
} else {
    Write-Log 'unified retrieval skipped: server script missing'
}

# Teaching Script Compiler (8820) powers photo-to-QCore lesson matching.
$tscRoot = Join-Path $root 'Teaching Script Compiler'
$tscScript = Join-Path $tscRoot 'run_tsc_server.py'
if (Test-Path -LiteralPath $tscScript) {
    if (-not (Test-Url 'http://127.0.0.1:8820/health')) {
        Write-Log 'starting Teaching Script Compiler on 8820'
        Start-Process -FilePath $python `
            -ArgumentList @('-X', 'utf8', 'run_tsc_server.py', '--host', '127.0.0.1', '--port', '8820') `
            -WorkingDirectory $tscRoot `
            -RedirectStandardOutput (Join-Path $logDir 'tsc-8820.log') `
            -RedirectStandardError (Join-Path $logDir 'tsc-8820.log.err') `
            -WindowStyle Hidden | Out-Null
        for ($i = 0; $i -lt 60; $i++) {
            if (Test-Url 'http://127.0.0.1:8820/health') { break }
            Start-Sleep -Seconds 1
        }
    } else {
        Write-Log 'Teaching Script Compiler already reachable'
    }
} else {
    Write-Log 'Teaching Script Compiler skipped: run_tsc_server.py missing'
}

# QCore image asset service (8812) serves only allowlisted published assets.
$assetRoot = Join-Path $root 'runs\qcore_six_subject_accept_01\production\ocr'
$assetAllow = Join-Path $root 'runs\qcore_six_subject_accept_01\execution\asset_allowlist_175.json'
if ($env:QCORE_ASSET_ROOT) { $assetRoot = $env:QCORE_ASSET_ROOT }
if ($env:QCORE_ASSET_ALLOWLIST) { $assetAllow = $env:QCORE_ASSET_ALLOWLIST }
$assetScript = Join-Path $qcoreRoot 'strict_adapter\asset_whitelist_server.py'
if ((Test-Path -LiteralPath $assetRoot) -and (Test-Path -LiteralPath $assetAllow) -and (Test-Path -LiteralPath $assetScript)) {
    if (-not (Test-TcpPort 8812)) {
        Write-Log 'starting QCore image assets on 8812'
        Start-Process -FilePath $python `
            -ArgumentList @('-X', 'utf8', 'strict_adapter\asset_whitelist_server.py', '--allowlist', $assetAllow, '--root', $assetRoot, '--port', '8812') `
            -WorkingDirectory $qcoreRoot `
            -RedirectStandardOutput (Join-Path $logDir 'qcore-assets-8812.log') `
            -RedirectStandardError (Join-Path $logDir 'qcore-assets-8812.log.err') `
            -WindowStyle Hidden | Out-Null
        for ($i = 0; $i -lt 30; $i++) {
            if (Test-TcpPort 8812) { break }
            Start-Sleep -Seconds 1
        }
    } else {
        Write-Log 'QCore image assets already reachable'
    }
} else {
    Write-Log 'QCore image assets skipped: active allowlist/root missing'
}

if (-not (Test-Url 'http://127.0.0.1:3782/') -or -not (Test-Url 'http://127.0.0.1:18010/')) {    Write-Log 'starting DeepTutor'
    Push-Location $deep
    try {
        & $python -m deeptutor_cli.main start --home $deep --detach --no-browser 2>&1 |
            ForEach-Object { Write-Log ("deeptutor: " + $_) }
    } finally { Pop-Location }
} else {
    Write-Log 'DeepTutor already reachable; which home serves it is NOT verified. The automated-verification stack uses the same ports (18010/3782) - stop it first with: powershell -File scripts\start-aitutors-runtime.ps1 -Stop'
}

for ($i = 0; $i -lt 180; $i++) {
    if ((Test-Url 'http://127.0.0.1:3782/') -and (Test-Url 'http://127.0.0.1:18010/')) { break }
    Start-Sleep -Seconds 2
}

if (Test-Url 'http://127.0.0.1:8668/chat') {
    Write-Log 'LAN entry ready: http://192.168.0.88:8668'
} else {
    Write-Log 'LAN entry not ready; check Docker nginx and DeepTutor'
}

