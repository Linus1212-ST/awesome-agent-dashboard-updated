# Local mode: the dashboard on this machine only. The bridge serves the page and its data on http://localhost and signs
# in the account from .env. No Google sign-in, no Firestore, no Cloudflare Tunnel.
#   Start:           powershell -ExecutionPolicy Bypass -File scripts\start-local.ps1
#   Build the page again first:   ... -File scripts\start-local.ps1 -Rebuild
# First time: it asks for the account's name and password (a one-way scrypt hash goes into .env), then you set
# LOCAL_LOGIN=on in .env yourself; the login stays off until then.
# One bridge runs per machine: stop the normal bridge first (Stop-ScheduledTask AgentDashboardBridge, and
# Disable-ScheduledTask AgentDashboardBridge so its watchdog does not start it again).
param([switch]$Rebuild)

$ErrorActionPreference = "Stop"
$Repo = Split-Path $PSScriptRoot -Parent
$EnvFile = Join-Path $Repo ".env"
$Bridge = Join-Path $Repo "bridge"

function Test-EnvLine([string]$Pattern) {
    return (Test-Path $EnvFile) -and [bool](Select-String -Path $EnvFile -Pattern $Pattern -Quiet)
}

if (-not (Test-EnvLine '^\s*LOCAL_PASS_HASH=.+')) {
    Write-Output "No local account yet. Set it now:"
    Push-Location $Bridge
    try { python -m agent_bridge local-account } finally { Pop-Location }
    if ($LASTEXITCODE -ne 0) { exit 1 }
}

if ($Rebuild -or -not (Test-Path (Join-Path $Repo "dist\index.html"))) {
    Write-Output "Building the page (dist/)."
    Push-Location $Repo
    try {
        if (-not (Test-Path "node_modules")) { npm ci --no-audit --no-fund; if ($LASTEXITCODE -ne 0) { exit 1 } }
        npm run build
        if ($LASTEXITCODE -ne 0) { exit 1 }
    } finally { Pop-Location }
}

if (-not (Test-EnvLine '^\s*LOCAL_LOGIN=on\s*$')) {
    Write-Output "LOCAL_LOGIN is not on in .env: the page will show the login box disabled. Set LOCAL_LOGIN=on to enable it (no restart needed)."
}

$Port = 8793
if (Test-Path $EnvFile) {
    $m = Select-String -Path $EnvFile -Pattern '^\s*FILES_PORT=(\d+)' | Select-Object -Last 1
    if ($m) { $Port = [int]$m.Matches[0].Groups[1].Value }
}
Write-Output "Local mode: open http://localhost:$Port  (Ctrl + C stops it)"
Push-Location $Bridge
try { python -m agent_bridge watch --local } finally { Pop-Location }
Write-Output "The bridge stopped. If it said 'another bridge is running', stop the normal bridge first (see the top of this script)."
