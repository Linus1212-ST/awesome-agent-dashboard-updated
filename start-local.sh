#!/usr/bin/env bash
# Local boot (Linux, macOS): from a fresh clone to the dashboard on http://localhost, in one run.
#   ./start-local.sh            --rebuild  build the page again first      --yes  ask nothing (turns the login on; needs an account already set)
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
# One bridge runs per machine: stop a normal bridge first (its systemd service, see bridge/install-service.sh).
set -euo pipefail
repo="$(cd "$(dirname "$0")" && pwd)"
env_file="$repo/.env"
rebuild=0; yes=0
for a in "$@"; do case "$a" in --rebuild) rebuild=1 ;; --yes) yes=1 ;; *) echo "unknown option: $a"; exit 1 ;; esac; done
export AAD_LOCAL=1   # the bridge's commands below need no Firebase project

step() { printf '\n== %s\n' "$1"; }
fail() { echo "STOP: $1"; exit 1; }
env_value() {  # the process environment first, then the last line of .env
  local v="${!1:-}"
  if [ -n "$v" ]; then printf '%s' "$v"; return; fi
  [ -f "$env_file" ] || return 0
  { grep -E "^[[:space:]]*$1=" "$env_file" || true; } | tail -1 | cut -d= -f2- | tr -d '\r' | sed 's/^[[:space:]]*//; s/[[:space:]]*$//'
}
set_env_line() {
  local tmp="$env_file.new"
  { [ -f "$env_file" ] && grep -Ev "^[[:space:]]*$1=" "$env_file" || true; printf '%s=%s\n' "$1" "$2"; } > "$tmp"
  mv "$tmp" "$env_file"
}

step "1. Python and Node"
py=""
for c in python3 python; do  # the first one that really runs (a python3 that is only a store link does not)
  if command -v "$c" >/dev/null && "$c" -c '' 2>/dev/null; then py="$(command -v "$c")"; break; fi
done
[ -n "$py" ] || fail "no python found: install Python 3.11 or newer, then run this again"
"$py" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)' || fail "Python 3.11 or newer is needed ($("$py" --version))"
command -v npm >/dev/null || fail "no npm found: install Node.js 20 or newer, then run this again"
echo "$("$py" --version), node $(node --version)"

step "2. The bridge's Python packages"
if "$py" -c "import importlib.util as u, sys; sys.exit(0 if all(u.find_spec(m) for m in ('keyring', 'mcp', 'psutil', 'jwt', 'pywebpush')) else 1)"; then echo "already installed"
elif "$py" -c 'import sys; raise SystemExit(0 if sys.prefix != sys.base_prefix else 1)'; then "$py" -m pip install -e "$repo/bridge" || fail "pip could not install the bridge's packages"
else "$py" -m pip install --user -e "$repo/bridge" || fail "pip could not install the bridge's packages (on a managed Python, make a virtual environment first: python3 -m venv .venv && . .venv/bin/activate)"
fi

step "3. .env"
if [ ! -f "$env_file" ]; then set_env_line LOCAL_LOGIN off; chmod 600 "$env_file"; echo "made $env_file (it is never committed)"; else echo "found $env_file"; fi
if [ -z "$(env_value WORK_ROOTS)" ] && [ "$yes" = 0 ]; then
  read -r -p "A folder where you use Claude Code, so its sessions get a name and runs can start there (Enter to skip): " folder
  if [ -n "$folder" ]; then
    [ -d "$folder" ] || fail "no such folder: $folder"
    full="$(cd "$folder" && pwd)"
    # the bridge's own check: never the user folder (it holds Claude Code's sign-in), a root, or .ssh
    why="$(cd "$repo/bridge" && "$py" -c "import sys; from agent_bridge.config import root_refusal; print(root_refusal('work', sys.argv[1], []) or '')" "$full")"
    [ -z "$why" ] || fail "$why"
    set_env_line WORK_ROOTS "work=$full"; echo "set WORK_ROOTS"
  fi
fi

step "4. Claude Code (your own account, on this machine)"
claude="$(env_value CLAUDE_BIN)"; [ -n "$claude" ] || claude="$(command -v claude || true)"
if [ -z "$claude" ] || [ ! -e "$claude" ]; then
  echo "No claude CLI found. The dashboard still opens, but it has no sessions to show and cannot start runs."
  echo "Install Claude Code, run \`claude\` once and sign in with YOUR OWN account, then run this script again."
else
  echo "claude CLI: $claude"
  echo "The bridge uses the account this user signed in with in Claude Code. It is not in this repo and is never copied or sent."
  logs="$(env_value CLAUDE_LOGS)"; [ -n "$logs" ] || logs="$HOME/.claude/projects"
  [ -d "$logs" ] || echo "No Claude Code sessions yet on this user ($logs): run \`claude\` once and sign in with your own account."
  if "$claude" mcp list 2>/dev/null | grep -q '^agent-inbox'; then echo "inbox already registered with Claude Code"
  elif "$claude" mcp add --scope user agent-inbox -- "$py" -m agent_bridge inbox; then echo "registered the inbox with Claude Code (remove: claude mcp remove agent-inbox)"
  else echo "could not register the inbox with Claude Code: questions from sessions will not reach the page"
  fi
fi

step "5. The local database"
(cd "$repo/bridge" && "$py" -m agent_bridge init-local) || fail "the local database was not made"

step "6. The local account"
if [ -n "$(env_value LOCAL_PASS_HASH)" ]; then echo "already set: $(env_value LOCAL_USER) (change it: cd bridge && $py -m agent_bridge local-account)"
elif [ "$yes" = 1 ]; then fail "no local account yet: run this once without --yes, or cd bridge && $py -m agent_bridge local-account"
else (cd "$repo/bridge" && "$py" -m agent_bridge local-account) || fail "the local account was not set"
fi

step "7. The page"
if [ "$rebuild" = 1 ] || [ ! -f "$repo/dist/index.html" ]; then
  (cd "$repo" && { [ -d node_modules ] || npm ci --no-audit --no-fund; } && npm run build) || fail "the page did not build"
else echo "already built (build again: --rebuild)"
fi

step "8. The login toggle"
if [ "$(env_value LOCAL_LOGIN)" = "on" ]; then echo "LOCAL_LOGIN=on"
else
  if [ "$yes" = 1 ]; then answer=y; else read -r -p "The local login is off (LOCAL_LOGIN in .env). Turn it on now? (y/n): " answer; fi
  case "$answer" in y*|Y*) set_env_line LOCAL_LOGIN on; echo "set LOCAL_LOGIN=on" ;;
    *) echo "left off: the page will show the login box disabled until .env says LOCAL_LOGIN=on (no restart needed)" ;; esac
fi

step "9. Start"
port="$(env_value FILES_PORT)"
echo "Open http://localhost:${port:-8793} and log in with the local account.  (Ctrl + C stops it)"
echo "Only this machine can reach it: the bridge listens on 127.0.0.1."
cd "$repo/bridge" && exec "$py" -m agent_bridge watch --local
