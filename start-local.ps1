# Local boot (Windows): from a fresh clone to the dashboard on http://localhost, in one run.
#   powershell -ExecutionPolicy Bypass -File start-local.ps1
#   -Rebuild   build the page again first        -Yes   ask nothing (turns the login on; needs an account already set)
#
# Local mode is this machine only: the bridge serves the page and its data on 127.0.0.1 and signs in one account from
# .env. No Google sign-in, no Firestore, no Cloudflare Tunnel.
#
# Steps (each one is skipped when already done, so it is safe to run again):
#   1 Python 3.11+ and Node   2 the bridge's Python packages   3 .env   4 Claude Code   5 the local database
#   6 the local account (name + password; a one-way scrypt hash goes into .env)   7 the page (npm ci, build)
#   8 the login toggle LOCAL_LOGIN   9 start the bridge
#
# Claude Code: the bridge runs the `claude` CLI of THIS machine's user, with the account that user signed in with
# (kept by Claude Code in that user's own folder). This repo holds no Claude account, this script copies none, and
# nothing here sends one anywhere. Every person signs in with their own account on their own machine: run `claude` once.
# Never copy another person's ~/.claude folder, .credentials.json or the bridge's data folder.
#
# One bridge runs per machine: stop a normal bridge first (Stop-ScheduledTask AgentDashboardBridge, and
# Disable-ScheduledTask AgentDashboardBridge so its watchdog does not start it again).
param([switch]$Rebuild, [switch]$Yes)

$ErrorActionPreference = "Stop"
$Repo = $PSScriptRoot
$EnvFile = Join-Path $Repo ".env"
$Bridge = Join-Path $Repo "bridge"
$env:AAD_LOCAL = "1"   # the bridge's commands below need no Firebase project

function Step($m) { Write-Output ""; Write-Output "== $m" }
function Fail($m) { Write-Output "STOP: $m"; exit 1 }
function EnvValue([string]$Key) {
    $fromEnv = [Environment]::GetEnvironmentVariable($Key)
    if ($fromEnv) { return $fromEnv }
    if (-not (Test-Path $EnvFile)) { return "" }
    $m = Select-String -Path $EnvFile -Pattern "^\s*$Key=(.*)$" | Select-Object -Last 1
    if ($m) { return $m.Matches[0].Groups[1].Value.Trim() } else { return "" }
}
function SetEnvLine([string]$Key, [string]$Value) {
    $lines = @()
    if (Test-Path $EnvFile) { $lines = @(Get-Content $EnvFile -Encoding UTF8 | Where-Object { $_ -notmatch "^\s*$Key=" }) }
    $lines += "$Key=$Value"
    [System.IO.File]::WriteAllLines($EnvFile, [string[]]$lines, (New-Object System.Text.UTF8Encoding $false))
}
function InBridge([scriptblock]$Do) { Push-Location $Bridge; try { & $Do } finally { Pop-Location } }

Step "1. Python and Node"
$py = Get-Command python -ErrorAction SilentlyContinue
if (-not $py) { Fail "no python found: install Python 3.11 or newer (python.org), then run this again" }
$Python = $py.Source
& $Python -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)"
if ($LASTEXITCODE -ne 0) { Fail "Python 3.11 or newer is needed ($(& $Python --version))" }
if (-not (Get-Command npm -ErrorAction SilentlyContinue)) { Fail "no npm found: install Node.js 20 or newer (nodejs.org), then run this again" }
Write-Output "$(& $Python --version), node $(& node --version)"

Step "2. The bridge's Python packages"
# find_spec writes nothing: a redirected error line of a program stops Windows PowerShell 5.1 under "Stop"
& $Python -c "import importlib.util as u, sys; sys.exit(0 if all(u.find_spec(m) for m in ('keyring', 'mcp', 'psutil', 'jwt', 'pywebpush')) else 1)"
if ($LASTEXITCODE -eq 0) { Write-Output "already installed" }
else {
    & $Python -c "import sys; raise SystemExit(0 if sys.prefix != sys.base_prefix else 1)"   # a virtual environment takes no --user
    if ($LASTEXITCODE -eq 0) { & $Python -m pip install -e $Bridge } else { & $Python -m pip install --user -e $Bridge }
    if ($LASTEXITCODE -ne 0) { Fail "pip could not install the bridge's packages" }
}

Step "3. .env"
if (-not (Test-Path $EnvFile)) {
    SetEnvLine "LOCAL_LOGIN" "off"
    Write-Output "made $EnvFile (it is never committed)"
} else { Write-Output "found $EnvFile" }
if (-not (EnvValue "WORK_ROOTS") -and -not $Yes) {
    $folder = Read-Host "A folder where you use Claude Code, so its sessions get a name and runs can start there (Enter to skip)"
    if ($folder) {
        if (-not (Test-Path $folder -PathType Container)) { Fail "no such folder: $folder" }
        $full = (Resolve-Path $folder).Path
        # the bridge's own check: never the user folder (it holds Claude Code's sign-in), a drive root, AppData or .ssh
        $why = InBridge { & $Python -c "import sys; from agent_bridge.config import root_refusal; print(root_refusal('work', sys.argv[1], []) or '')" $full }
        if ($why) { Fail $why }
        SetEnvLine "WORK_ROOTS" "work=$full"
        Write-Output "set WORK_ROOTS"
    }
}

Step "4. Claude Code (your own account, on this machine)"
$claudeBin = EnvValue "CLAUDE_BIN"
$claude = if ($claudeBin) { $claudeBin } else { (Get-Command claude -ErrorAction SilentlyContinue).Source }
if (-not $claude -or -not (Test-Path $claude)) {
    Write-Output "No claude CLI found. The dashboard still opens, but it has no sessions to show and cannot start runs."
    Write-Output "Install Claude Code, run ``claude`` once and sign in with YOUR OWN account, then run this script again."
} else {
    Write-Output "claude CLI: $claude"
    Write-Output "The bridge uses the account this Windows user signed in with in Claude Code. It is not in this repo and is never copied or sent."
    $logs = EnvValue "CLAUDE_LOGS"; if (-not $logs) { $logs = Join-Path $env:USERPROFILE ".claude\projects" }
    if (-not (Test-Path $logs)) { Write-Output "No Claude Code sessions yet on this user ($logs): run ``claude`` once and sign in with your own account." }
    $ErrorActionPreference = "Continue"   # claude may write to its error stream; that is no failure here
    $listed = (& $claude mcp list 2>$null) -join "`n"
    $ErrorActionPreference = "Stop"
    if ($listed -match "(?m)^agent-inbox") { Write-Output "inbox already registered with Claude Code" }
    else {
        & $claude mcp add --scope user agent-inbox -- $Python -m agent_bridge inbox
        if ($LASTEXITCODE -eq 0) { Write-Output "registered the inbox with Claude Code (remove: claude mcp remove agent-inbox)" }
        else { Write-Output "could not register the inbox with Claude Code: questions from sessions will not reach the page" }
    }
}

Step "5. The local database"
InBridge { & $Python -m agent_bridge init-local }
if ($LASTEXITCODE -ne 0) { Fail "the local database was not made" }

Step "6. The local account"
if (EnvValue "LOCAL_PASS_HASH") { Write-Output "already set: $(EnvValue 'LOCAL_USER') (change it: cd bridge; python -m agent_bridge local-account)" }
elseif ($Yes) { Fail "no local account yet: run this once without -Yes, or cd bridge; python -m agent_bridge local-account" }
else {
    InBridge { & $Python -m agent_bridge local-account }
    if ($LASTEXITCODE -ne 0) { Fail "the local account was not set" }
}

Step "7. The page"
if ($Rebuild -or -not (Test-Path (Join-Path $Repo "dist\index.html"))) {
    Push-Location $Repo
    try {
        if (-not (Test-Path "node_modules")) { & npm ci --no-audit --no-fund; if ($LASTEXITCODE -ne 0) { Fail "npm ci failed" } }
        & npm run build
        if ($LASTEXITCODE -ne 0) { Fail "the page did not build" }
    } finally { Pop-Location }
} else { Write-Output "already built (build again: -Rebuild)" }

Step "8. The login toggle"
if ((EnvValue "LOCAL_LOGIN") -eq "on") { Write-Output "LOCAL_LOGIN=on" }
else {
    $answer = if ($Yes) { "y" } else { Read-Host "The local login is off (LOCAL_LOGIN in .env). Turn it on now? (y/n)" }
    if ($answer -match "^[yY]") { SetEnvLine "LOCAL_LOGIN" "on"; Write-Output "set LOCAL_LOGIN=on" }
    else { Write-Output "left off: the page will show the login box disabled until .env says LOCAL_LOGIN=on (no restart needed)" }
}

Step "9. Start"
$Port = EnvValue "FILES_PORT"; if (-not $Port) { $Port = "8793" }
Write-Output "Open http://localhost:$Port and log in with the local account.  (Ctrl + C stops it)"
Write-Output "Only this machine can reach it: the bridge listens on 127.0.0.1."
InBridge { & $Python -m agent_bridge watch --local }
Write-Output "The bridge stopped. If it said 'another bridge is running', stop the normal bridge first (see the top of this script)."
