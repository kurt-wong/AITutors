param(
    [string]$Version = "p1",
    [string]$OutputDir = (Join-Path $PSScriptRoot "..\images")
)

$ErrorActionPreference = "Stop"
$images = @(
    "nginx:1.27-alpine",
    "postgres:16.15",
    "quay.io/minio/minio:RELEASE.2025-09-07T16-13-09Z",
    "redis:8.10.1-alpine",
    "aitutor-core:$Version",
    "aitutor-deeptutor:$Version",
    "aitutor-runner:$Version"
)

function Safe-Name([string]$Image) {
    return ($Image -replace '[\\/:]', '_')
}

New-Item -ItemType Directory -Force -Path $OutputDir | Out-Null
$manifest = @()
foreach ($image in $images) {
    $inspect = docker image inspect $image --format '{{.Id}}' 2>$null
    if ($LASTEXITCODE -ne 0 -or -not $inspect) {
        throw "Image not available locally: $image (build/pull it on the PC first)"
    }
    $digest = docker image inspect $image --format '{{json .RepoDigests}}' 2>$null
    $file = Join-Path $OutputDir ((Safe-Name $image) + ".tar")
    Write-Host "saving $image -> $file"
    docker save -o $file $image
    if ($LASTEXITCODE -ne 0) { throw "docker save failed: $image" }
    $hash = (Get-FileHash -Algorithm SHA256 -LiteralPath $file).Hash.ToLowerInvariant()
    Set-Content -LiteralPath ($file + ".sha256") -Value "$hash  $(Split-Path -Leaf $file)" -Encoding ascii
    $manifest += [ordered]@{
        image = $image
        file = (Split-Path -Leaf $file)
        sha256 = $hash
        image_id = $inspect.Trim()
        repo_digests = $digest.Trim()
    }
}
$manifest | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath (Join-Path $OutputDir "images-manifest.json") -Encoding utf8
Write-Host "image bundle exported to $OutputDir"
