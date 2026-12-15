"""The money and delete gate (the owner, 2026-12-15: "như những gì đụng đến tiền, xóa dữ liệu, những data quan trọng
thì phải hỏi tôi trước")."""

import json
import subprocess
import sys

import pytest

from agent_bridge.dangerhook import answer, check

ASK = [
    ("Bash", "rm -rf K:/tmp/x"),
    ("Bash", "cd web && rm dist/a.js"),
    ("PowerShell", "Remove-Item -Recurse -Force K:\\tmp\\x"),
    ("PowerShell", "Get-ChildItem *.log | ri"),
    ("PowerShell", "del K:\\a.txt"),
    ("Bash", "python -c \"import shutil; shutil.rmtree('K:/w')\""),
    ("Bash", "node -e \"require('fs').rmSync('x',{recursive:true})\""),
    ("Bash", "git reset --hard origin/main"),
    ("Bash", "git -C K:/r clean -fdx"),
    ("Bash", "git branch -D old"),
    ("Bash", "git checkout -- web/src/a.ts"),
    ("Bash", "git stash drop"),
    ("Bash", "git push --force origin main"),
    ("Bash", "git push origin --delete feature"),
    ("Bash", "git push -f"),
    ("Bash", "gh repo delete hpdkhoa/x --yes"),
    ("Bash", "gh release delete v1"),
    ("Bash", "sqlite3 data.sqlite \"DELETE FROM docs WHERE coll='inbox'\""),
    ("Bash", "psql -c 'DROP TABLE users'"),
    ("Bash", "npx wrangler d1 delete mydb"),
    ("Bash", "firebase firestore:delete --all-collections"),
    ("Bash", "cft remove agent-files"),
    ("Bash", "curl -X DELETE https://api.example.com/items/1"),
    ("Bash", "docker system prune -af"),
    ("Bash", "ollama rm qwen3:8b"),
    ("Bash", "ssh linux 'rm -rf /srv/models/x'"),
    ("mcp__agent-inbox__job_start", "Remove-Item K:\\tmp\\render -Recurse"),
]

PASS = [
    ("Bash", "ls -la K:/tmp"),
    ("Bash", "git status --short"),
    ("Bash", "git push origin safety-gates"),
    ("Bash", "git log --oneline -3"),
    ("Bash", "npm run build"),
    ("Bash", "python -m pytest -q tests/test_files.py"),
    ("Bash", "grep -rn 'remove' src"),
    ("Bash", "cat K:/Projects/a/third.md"),
    ("Bash", "git commit -m \"Remove the rm call and del button\""),
    ("PowerShell", "git commit -m @'\nDrop the old rm -rf step\n'@"),
    ("Bash", "git commit -m \"$(cat <<'EOF'\nrm the temp step, DELETE FROM is gone\nEOF\n)\""),
    ("PowerShell", "Get-ChildItem K:\\Projects | Select-Object Name"),
    ("Bash", "sqlite3 data.sqlite 'SELECT count(*) FROM docs'"),
    ("Read", "rm -rf /"),  # not a command tool: the hook says nothing
]


@pytest.mark.parametrize("tool,cmd", ASK)
def test_deletes_are_asked(tool, cmd):
    out = answer({"tool_name": tool, "tool_input": {"command": cmd}})
    assert out and out["hookSpecificOutput"]["permissionDecision"] == "ask", cmd


@pytest.mark.parametrize("tool,cmd", PASS)
def test_other_calls_pass_untouched(tool, cmd):
    assert answer({"tool_name": tool, "tool_input": {"command": cmd}}) is None, check(tool, {"command": cmd})


def test_the_hook_runs_as_a_program_and_never_blocks_on_bad_input():
    def run(raw: bytes):
        return subprocess.run([sys.executable, "-m", "agent_bridge.dangerhook"], input=raw, capture_output=True, timeout=30)

    p = run(json.dumps({"tool_name": "Bash", "tool_input": {"command": "rm -rf x"}}).encode())
    assert p.returncode == 0 and json.loads(p.stdout)["hookSpecificOutput"]["permissionDecision"] == "ask"
    for bad in (b"", b"not json", b"[1,2]"):
        p = run(bad)
        assert p.returncode == 0 and p.stdout == b""
