# Start AITutors LAN entry in dependency order.
# 1) Docker Desktop + aitutor-infra (PostgreSQL / MinIO / Redis / nginx)
# 2) DeepTutor backend (127.0.0.1:18010) + frontend (0.0.0.0:3782)
# 3) Verify the LAN entry (0.0.0.0:8668)
# Intended for Windows logon (DeepTutor is a host process, not a container).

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

# DeepTutor launcher (backend + frontend). --detach keeps it outside this console.
$python = Join-Path $deep '.venv\Scripts\python.exe'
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
if (-not (Test-Url 'http://127.0.0.1:3782/') -or -not (Test-Url 'http://127.0.0.1:18010/')) {
    Write-Log 'starting DeepTutor'
    Push-Location $deep
    try {
        & $python -m deeptutor_cli.main start --home $deep --detach --no-browser 2>&1 |
            ForEach-Object { Write-Log ("deeptutor: " + $_) }
    } finally { Pop-Location }
} else {
    Write-Log 'DeepTutor already reachable'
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

