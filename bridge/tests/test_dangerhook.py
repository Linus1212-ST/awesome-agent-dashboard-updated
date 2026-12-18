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


def _db(tmp_path, runs):
    import sqlite3
    p = tmp_path / "data.sqlite"
    con = sqlite3.connect(p)
    con.execute("create table docs (path text primary key, coll text, id text, data text, at real)")
    if runs is not None:
        con.execute("insert into docs values ('meta/runs','meta','runs',?,0)", (json.dumps(runs),))
    con.commit()
    con.close()
    return p


def _ev(mode, cmd="rm -rf K:/tmp/x"):
    return {"tool_name": "Bash", "tool_input": {"command": cmd}, **({"permission_mode": mode} if mode else {})}


def test_auto_delete_skips_the_gate_only_in_auto_mode_with_the_toggle_on(tmp_path):
    # the owner, 2026-12-18: "B. Auto mode skips the delete gate", "the auto delete is a toggle I can switch on and off"
    on = _db(tmp_path, {"permissionMode": "auto", "autoDelete": True})
    assert answer(_ev("auto"), on) is None
    assert answer(_ev("auto", "git reset --hard origin/main"), on) is None
    for mode in ("default", "acceptEdits", "plan", None):  # not auto: still asked
        assert answer(_ev(mode), on)["hookSpecificOutput"]["permissionDecision"] == "ask"


@pytest.mark.parametrize("runs", [{"autoDelete": False}, {}, {"autoDelete": "yes"}, None])
def test_auto_delete_off_or_missing_still_asks(tmp_path, runs):
    assert answer(_ev("auto"), _db(tmp_path, runs))["hookSpecificOutput"]["permissionDecision"] == "ask"


def test_auto_delete_with_no_database_still_asks(tmp_path):
    assert answer(_ev("auto"), tmp_path / "missing.sqlite")["hookSpecificOutput"]["permissionDecision"] == "ask"


def test_money_is_still_asked_with_auto_delete_on(tmp_path, monkeypatch):
    import re

    from agent_bridge import dangerhook
    monkeypatch.setattr(dangerhook, "MONEY_RULES", [("spends money", re.compile(r"\bbuy\b"))])
    on = _db(tmp_path, {"autoDelete": True})
    out = answer(_ev("auto", "buy gpu && rm -rf x"), on)
    assert out and "spends money" in out["hookSpecificOutput"]["permissionDecisionReason"]
    assert "deletes files" not in out["hookSpecificOutput"]["permissionDecisionReason"]
