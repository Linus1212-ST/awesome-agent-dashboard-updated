"""The title of an approval in the inbox: what the call is for, never "Allow Bash?".

The owner, 2026-12-16: "I want to see the title as purpose, not Allow Bash or some generic things. Example if remove
temp to clean storage keep it as the title ("remove temp to clean storage"), remove committed data then give the title
"Remove committed data"".

The purpose is the session's own words for the call when it gave them (Bash, PowerShell, Agent: description); else it is
read from the call itself (the file a write touches, the page a fetch reads, the program a local run starts).
"""

from __future__ import annotations

import re
from urllib.parse import urlparse

MAX = 120
_FILE_VERBS = {"Edit": "Edit", "MultiEdit": "Edit", "Write": "Write", "NotebookEdit": "Edit", "Read": "Read",
               "write_file": "Write", "read_file": "Read"}


def _one_line(s: str) -> str:
    s = re.sub(r"\s+", " ", str(s)).strip()
    return s if len(s) <= MAX else s[: MAX - 1].rstrip() + "…"


def _first_up(s: str) -> str:
    return s[:1].upper() + s[1:] if s else s


def _name(path: str) -> str:
    return re.split(r"[\\/]", str(path).rstrip("\\/"))[-1] or str(path)


def _tool_words(tool: str) -> str:
    if tool.startswith("mcp__"):
        parts = tool.split("__")
        server, name = (parts[1] if len(parts) > 1 else ""), (parts[-1] if len(parts) > 2 else "")
        return f"{server}: {name.replace('_', ' ')}".strip(": ")
    return re.sub(r"(?<=[a-z])(?=[A-Z])", " ", tool).replace("_", " ").lower()


def purpose(tool: str, call: dict | None) -> str:
    """The call's purpose in a few words, first letter up, no question mark."""
    c = call if isinstance(call, dict) else {}
    said = c.get("description") or c.get("purpose")
    if isinstance(said, str) and said.strip():
        return _first_up(_one_line(said))
    path = c.get("file_path") or c.get("notebook_path") or c.get("path")
    if tool in _FILE_VERBS and path:
        return _one_line(f"{_FILE_VERBS[tool]} {_name(path)}")
    if tool == "WebFetch" and c.get("url"):
        return _one_line(f"Read the page {urlparse(str(c['url'])).netloc or c['url']}")
    if tool == "WebSearch" and c.get("query"):
        return _one_line(f"Search the web for {c['query']}")
    if c.get("program"):  # a local run's run_command
        args = " ".join(str(a) for a in (c.get("args") or []))
        return _one_line(f"Run {_name(c['program'])} {args}")
    if isinstance(c.get("command"), str) and c["command"].strip():  # a Bash call with no description
        return _one_line(f"Run {c['command'].splitlines()[0]}")
    if isinstance(c.get("prompt"), str) and c["prompt"].strip():
        return _one_line(c["prompt"].splitlines()[0])
    return _first_up(_tool_words(tool)) or "A tool call"
