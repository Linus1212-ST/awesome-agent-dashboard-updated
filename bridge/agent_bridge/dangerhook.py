"""The money and delete gate (the owner, 2026-12-15: "như những gì đụng đến tiền, xóa dữ liệu, những data quan trọng
thì phải hỏi tôi trước"; then "có, list hành động tốn tiền tính sau" to "Hook chặn hành động tiền và xoá: hỏi anh qua
inbox, áp cho cả Claude lẫn job_start").

A Claude Code PreToolUse hook (~/.claude/settings.json, matcher Bash|PowerShell|mcp__agent-inbox__job_start). It reads
the tool call on stdin. A command that deletes data (DELETE_RULES) or spends money (MONEY_RULES, the owner's list comes
later) answers permissionDecision "ask", in every permission mode, auto included:
- a dashboard run (claude -p --permission-prompt-tool inbox_approve): the question goes to the owner's inbox, and only
  the owner's Allow runs it; no answer in time is a deny (inbox.approval_reply)
- a session in a terminal or the Claude app: the owner's own permission prompt
Anything else gets no answer from this hook, so the normal permission rules decide. The hook never allows a call by
itself, and a broken input never blocks: it answers nothing and exits 0.

Run: python -m agent_bridge.dangerhook (no package import beyond the standard library, so it starts fast).
"""

from __future__ import annotations

import json
import re
import sys

# (why, pattern). Each pattern is searched in the command with the git commit message taken out.
_W = r"(?<![\w.\-/\\])"  # the start of a word, not inside a path or a longer name
_E = r"(?![\w\-])"
DELETE_RULES: list[tuple[str, re.Pattern]] = [(why, re.compile(p, re.I | re.M)) for why, p in [
    ("deletes files", _W + r"(rm|rmdir|unlink|shred|del|erase|rd|ri|Remove-Item|Clear-Content|Clear-RecycleBin)" + _E),
    ("deletes files (code)", r"shutil\.rmtree|os\.(remove|unlink|rmdir|removedirs)\s*\(|\.unlink\s*\(|\.rmdir\s*\(|rmSync|"
                             r"unlinkSync|rmdirSync|\brimraf\b|fs(\.promises)?\.(rm|unlink|rmdir)\s*\(|"
                             r"\[(System\.)?IO\.(File|Directory)\]::Delete"),
    ("throws away git work", r"\bgit\b[^\n|;&]*?\s(reset\s+--hard|clean\s+-\w*[fdx]|branch\s+-D\b|branch\s+--delete|"
                             r"checkout\s+(-f\b|--\s|\.\s*$)|restore\b|stash\s+(drop|clear)|filter-branch|filter-repo|"
                             r"worktree\s+remove|update-ref\s+-d|tag\s+-d|reflog\s+expire|gc\s+--prune|rm\b)"),
    ("rewrites or deletes on the remote", r"\bgit\b[^\n|;&]*?\spush\b[^\n|;&]*?(\s--force\b|\s-f\b|\s--force-with-lease|"
                                          r"\s--delete\b|\s-d\b|\s\+\S|\s:\S|\s--mirror\b|\s--prune\b)"),
    ("deletes on GitHub", r"\bgh\s+(repo|release|gist|secret|variable|run|cache|label|ruleset|project|issue|pr)\s+"
                          r"(delete|close|lock)\b|\bgh\s+api\b[^\n]*(-X\s*DELETE|--method\s+DELETE)"),
    ("deletes database rows", r"\b(DROP\s+(TABLE|DATABASE|SCHEMA|INDEX|VIEW|COLLECTION)|TRUNCATE(\s+TABLE)?\s+\w|"
                              r"DELETE\s+FROM)\b|\.drop\(\)|\.delete_many\(|deleteMany\("),
    ("deletes in the cloud", r"\bwrangler\b[^\n]*\s(delete|rm)\b|\bfirebase\s+[\w:]*(delete|disable|destroy)|"
                             r"\bgcloud\b[^\n]*\s(delete|remove)\b|\bcft\s+remove\b|\bcloudflared\s+tunnel\s+(delete|cleanup)\b|"
                             r"\bnpm\s+unpublish\b|\baws\b[^\n]*\s(rm|rb|delete-\w+)\b|\bterraform\s+destroy\b"),
    ("an HTTP DELETE", r"(-X|--request)\s*['\"]?DELETE\b|method\s*[:=]\s*['\"]DELETE['\"]|Invoke-RestMethod[^\n]*-Method\s+Delete"),
    ("deletes containers or models", r"\bdocker\s+(rm|rmi|(volume|image|container|network|system|builder)\s+(rm|prune))\b|"
                                     r"\bollama\s+rm\b|\bpodman\s+(rm|rmi)\b"),
    ("wipes a disk", r"\bformat(\.com)?\s+[a-z]:|\bdiskpart\b|\bmkfs\b|\bdd\b[^\n]*\bof=|\bcipher\s+/w\b|Format-Volume|Clear-Disk"),
]]

# The owner gives this list later (2026-12-15: "list hành động tốn tiền tính sau"). Same shape as DELETE_RULES.
MONEY_RULES: list[tuple[str, re.Pattern]] = []

# a git commit message is text, not a command: "remove the rm call" must not ask
_MSG = re.compile(r"""(\bgit\b[^\n]*?\bcommit\b[^\n]*?)\s(-m|--message)(\s+|=)("(?:[^"\\]|\\.)*"|'[^']*'|\$\(cat\s+<<-?'?(\w+)'?.*?^\5\s*\))""",
                  re.S | re.M)
_HEREDOC = re.compile(r"@'\r?\n.*?\r?\n'@", re.S)  # a PowerShell here-string given to git commit -m


def _plain(cmd: str) -> str:
    cmd = _MSG.sub(lambda m: m.group(1), cmd)
    if re.search(r"\bgit\b[^\n]*\bcommit\b", cmd):
        cmd = _HEREDOC.sub("", cmd)
    return cmd


def check(tool: str, tool_input: dict) -> list[str]:
    """The reasons this call must be asked; empty when none."""
    cmd = str((tool_input or {}).get("command") or "")
    if not cmd.strip():
        return []
    text = _plain(cmd)
    out = []
    for kind, rules in (("money", MONEY_RULES), ("delete", DELETE_RULES)):
        for why, rx in rules:
            m = rx.search(text)
            if m:
                out.append(f"{why}: {m.group(0).strip()[:60]}")
    return out


def answer(event: dict) -> dict | None:
    tool = str(event.get("tool_name") or "")
    if tool not in ("Bash", "PowerShell") and not tool.endswith("job_start"):
        return None
    why = check(tool, event.get("tool_input") or {})
    if not why:
        return None
    return {"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": "ask",
        "permissionDecisionReason": ("The owner's rule (2026-12-15): money and deletes are asked first. "
                                     + "; ".join(why))}}


def main() -> int:
    try:
        event = json.loads(sys.stdin.buffer.read().decode("utf-8", "replace") or "{}")
        out = answer(event)
    except Exception:
        return 0  # never block on a broken input; the normal rules decide
    if out:
        sys.stdout.write(json.dumps(out, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
