"""The parse check of the money and delete gate (cmdcheck.py; the owner, 2026-12-23: "I need the text gate check and
the AST check build up now"): the same list, read through what hides a word from the text gate. Each ASK case here
is one the text gate alone lets pass (checked below), and no PASS case may ask."""

import base64
import re

import pytest

from agent_bridge import dangerhook
from agent_bridge.dangerhook import DELETE_RULES, check


def text_only(tool, cmd):
    text = dangerhook._plain(cmd)
    return [why for why, rx in DELETE_RULES if rx.search(text)]


ENC = base64.b64encode("Remove-Item K:\\x -Recurse".encode("utf-16-le")).decode()

ASK = [
    ("Bash", 'r""m -rf K:/tmp/x', "deletes files: rm"),
    ("Bash", "\\rm K:/tmp/x", "deletes files: rm"),
    ("Bash", "/bin/rm K:/tmp/x", "deletes files: rm"),
    ("Bash", "X=r; Y=m; $X$Y -rf K:/tmp/x", "deletes files: rm"),
    ("Bash", "sudo env A=1 /usr/bin/rm x", "deletes files: rm"),
    ("Bash", "for f in a b; do /bin/rm $f; done", "deletes files: rm"),
    ("Bash", "bash -c 'r\"\"m x'", "deletes files: rm"),
    ("Bash", "echo $(/bin/rm x)", "deletes files: rm"),
    ("Bash", "ssh linux '/bin/rm -rf /srv/models/x'", "deletes files: rm"),
    ("Bash", 'g""it reset --har""d', "throws away git work"),
    ("Bash", "/usr/bin/git pu''sh --force origin main", "rewrites or deletes on the remote"),
    ("Bash", "$(echo rm) -rf y", "command name built at run time"),
    ("Bash", "$TOOL -rf y", "command name built at run time"),
    ("Bash", 'eval "$CMD"', "runs a command built at run time"),
    ("Bash", "echo cm0gLXJmIHg= | base64 -d | sh", "runs text decoded at run time"),
    ("Bash", "python -c \"import os as o; o.remove('x')\"", "deletes files (code): os.remove()"),
    ("Bash", "python -c \"from os import remove as r; r('x')\"", "deletes files (code): os.remove()"),
    ("Bash", "python -c \"import os; f = os.unlink; f('x')\"", "deletes files (code): os.unlink()"),
    ("Bash", "python -c \"from shutil import rmtree as go; go('x')\"", "deletes files (code): shutil.rmtree()"),
    ("Bash", "python -c \"__import__('shu'+'til').rmtree('p')\"", "deletes files (code): shutil.rmtree()"),
    ("Bash", "python -c \"import os; getattr(os, 'rem' + 'ove')('x')\"", "deletes files (code): os.remove()"),
    ("Bash", "python -c \"import os, sys; getattr(os, sys.argv[1])('x')\" remove", "runs code built at run time: getattr(os"),
    ("Bash", "python -c \"import sys; exec(sys.stdin.read())\"", "runs code built at run time: exec()"),
    ("Bash", "python -c \"exec('import os as o\\\\no.remove(1)')\"", "deletes files (code): os.remove()"),
    ("Bash", "python -c \"import subprocess; subprocess.run(['r' + 'm', '-rf', 'x'])\"", "deletes files: rm"),
    ("Bash", "python -c \"import os; os.system('/bin/r' 'm x')\"", "deletes files: rm"),
    ("Bash", "python - <<'EOF'\nimport os as o\no.removedirs('x')\nEOF", "deletes files (code): os.removedirs()"),
    ("PowerShell", "R`emove-It`em K:\\x", "deletes files: Remove-Item"),
    ("PowerShell", "iex $c", "runs a command built at run time"),
    ("PowerShell", f"powershell -EncodedCommand {ENC}", "deletes files: Remove-Item (encoded)"),
    ("PowerShell", "python -c \"import os as o; o.remove('x')\"", "deletes files (code): os.remove()"),
]

PASS = [
    ("Bash", "ls -la && git status"),
    ("Bash", "cd /k/x && npm run build > out.log 2>&1; grep -c err out.log"),
    ("Bash", "for f in a b; do echo $f; done"),
    ("Bash", "if [ -f x ]; then cat x; fi"),
    ("Bash", 'git commit -m "remove the rm call"'),
    ("Bash", "python -c \"x = [1]; x.remove(1); s = {2}; s.discard(2)\""),
    ("Bash", "python -c \"import os; print(os.path.exists('x'))\""),
    ("Bash", "python -c \"import subprocess; subprocess.run(['git', 'status'])\""),
    ("Bash", "python - <<'EOF'\nimport json\nprint(json.dumps({'a': 1}))\nEOF"),
    ("Bash", "echo $(( $(date +%s) - 5 ))"),
    ("Bash", "sed -n \"$(( 3 + 4 ))p\" a.txt"),
    ("Bash", "X=ls; $X -la"),
    ("Bash", "echo aGk= | base64 -d"),
    ("Bash", "echo 'unbalanced"),
    ("Bash", "bash -n nothing-here.sh"),
    ("PowerShell", "Get-ChildItem K:\\tmp | Select-Object -First 3"),
    ("PowerShell", "python -c \"print(1)\""),
]


@pytest.mark.parametrize("tool,cmd,want", ASK)
def test_the_parse_asks_what_the_text_gate_misses(tool, cmd, want):
    assert text_only(tool, cmd) == [] or not any(want.startswith(w) for w in text_only(tool, cmd)), "the text gate sees it: not a parse case"
    got = check(tool, {"command": cmd})
    assert any(want in w for w in got), got


@pytest.mark.parametrize("tool,cmd", PASS)
def test_the_parse_adds_no_ask(tool, cmd):
    assert check(tool, {"command": cmd}) == []


def test_a_script_file_the_command_runs_is_read(tmp_path):
    (tmp_path / "clean.py").write_text("import shutil as s\ns.rmtree('out')\n", encoding="utf-8")
    (tmp_path / "ok.py").write_text("print('hi')\n", encoding="utf-8")
    (tmp_path / "wipe.sh").write_text("#!/bin/sh\nrm -rf out\n", encoding="utf-8")
    (tmp_path / "tool.mjs").write_text("const rd = 1; const rm = 2;\nfs.rmSync('out')\n", encoding="utf-8")
    cwd = str(tmp_path)
    assert check("Bash", {"command": "python clean.py --fast"}, cwd) == ["deletes files (code): shutil.rmtree() (in clean.py)"]
    assert check("Bash", {"command": "python ok.py"}, cwd) == []
    assert check("Bash", {"command": "python -m pytest clean.py"}, cwd) == []  # a module runs, the file is an argument
    assert check("Bash", {"command": "bash wipe.sh"}, cwd) == ["deletes files: rm (in wipe.sh)"]
    assert check("Bash", {"command": "bash -n wipe.sh"}, cwd) == []
    assert check("Bash", {"command": "./wipe.sh && echo ok"}, cwd) == ["deletes files: rm (in wipe.sh)"]
    assert check("Bash", {"command": "node tool.mjs"}, cwd) == ["deletes files (code): rmSync (in tool.mjs)"]  # rd, rm: names there
    assert check("PowerShell", {"command": "python clean.py"}, cwd) == ["deletes files (code): shutil.rmtree() (in clean.py)"]
    assert check("Bash", {"command": "python missing.py"}, cwd) == []


def test_a_script_written_and_run_in_one_command_is_read():
    cmd = "cat > K:/tmp/never-made-zz.py <<'EOF'\nfrom pathlib import Path as P\nP('x').unlink()\nEOF\npython K:/tmp/never-made-zz.py"
    got = check("Bash", {"command": cmd})
    assert got and all(re.search(r"\.unlink\(", w) for w in got)


def test_a_fault_in_the_parse_keeps_the_text_gate(monkeypatch):
    from agent_bridge import cmdcheck

    monkeypatch.setattr(cmdcheck, "parse_check", lambda *a, **k: 1 / 0)
    assert check("Bash", {"command": "rm -rf x"}) == ["deletes files: rm"]
    assert check("Bash", {"command": "ls"}) == []
