#!/usr/bin/env bash
# Local mode: the dashboard on this machine only. The bridge serves the page and its data on http://localhost and signs
# in the account from .env. No Google sign-in, no Firestore, no Cloudflare Tunnel.
#   Start:   scripts/start-local.sh            Build the page again first:   scripts/start-local.sh --rebuild
# First time: it asks for the account's name and password (a one-way scrypt hash goes into .env), then you set
# LOCAL_LOGIN=on in .env yourself; the login stays off until then.
# One bridge runs per machine: stop the normal bridge first (systemctl --user stop agent-bridge, or its own service name).
set -euo pipefail
repo="$(cd "$(dirname "$0")/.." && pwd)"
env_file="$repo/.env"
py="$(command -v python3 || command -v python)"

has() { [ -f "$env_file" ] && grep -Eq "$1" "$env_file"; }

if ! has '^[[:space:]]*LOCAL_PASS_HASH=.+'; then
  echo "No local account yet. Set it now:"
  (cd "$repo/bridge" && "$py" -m agent_bridge local-account)
fi

if [ "${1:-}" = "--rebuild" ] || [ ! -f "$repo/dist/index.html" ]; then
  echo "Building the page (dist/)."
  (cd "$repo" && { [ -d node_modules ] || npm ci --no-audit --no-fund; } && npm run build)
fi

has '^[[:space:]]*LOCAL_LOGIN=on[[:space:]]*$' || echo "LOCAL_LOGIN is not on in .env: the page will show the login box disabled. Set LOCAL_LOGIN=on to enable it (no restart needed)."

port="$(grep -E '^[[:space:]]*FILES_PORT=[0-9]+' "$env_file" 2>/dev/null | tail -1 | cut -d= -f2 || true)"
echo "Local mode: open http://localhost:${port:-8793}  (Ctrl + C stops it)"
cd "$repo/bridge" && exec "$py" -m agent_bridge watch --local
