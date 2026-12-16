"""One handoff format (plan 54825b10 s6; the owner, 2026-12-15: "làm xong thì ghi bàn giao lại cho sesion sau").
A part of a big job (bigjob.py) and a terminal session's state file (cc/tools/session-state/session_state.py, written by
the PreCompact hook) use the same markdown sections, so one reader opens both:

  # <title>
  ## Owner's words      the owner's words in full, as said
  ## Decisions          what was decided, one line each
  ## Files touched      one path per line
  ## Open asks          what still waits for the owner
  ## Next step          what the next session does first

Other sections (a state file's "Last todo list") are kept and read as they are. A handoff with nothing in Decisions,
Files touched and Next step is empty: a part that leaves one is failed, not done (edge case 7).
"""

from __future__ import annotations

import re
from pathlib import Path

SECTIONS = ("Owner's words", "Decisions", "Files touched", "Open asks", "Next step")
KEYS = {"Owner's words": "owner_words", "Decisions": "decisions", "Files touched": "files", "Open asks": "open_asks",
        "Next step": "next_step"}
MUST = ("decisions", "files", "next_step")  # at least one of them holds something
_HEAD = re.compile(r"^## (.+?)(?: \(\d+\))?\s*$", re.M)
NONE = re.compile(r"^-?\s*\((none|none yet)[^)]*\)\s*$", re.I)


def _lines(v) -> str:
    if isinstance(v, (list, tuple)):
        return "\n".join(f"- {str(x).strip()}" for x in v if str(x).strip())
    return str(v or "").strip()


def render(title: str, owner_words="", decisions="", files="", open_asks="", next_step="", extra: dict | None = None) -> str:
    vals = {"owner_words": owner_words, "decisions": decisions, "files": files, "open_asks": open_asks, "next_step": next_step}
    out = [f"# {title.strip() or 'Handoff'}", ""]
    for name in SECTIONS:
        out += [f"## {name}", "", _lines(vals[KEYS[name]]) or "- (none)", ""]
    for name, body in (extra or {}).items():
        out += [f"## {name}", "", _lines(body) or "- (none)", ""]
    return "\n".join(out)


def write(path, title: str, **parts) -> Path:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(render(title, **parts), encoding="utf-8")
    return p


def parse(text: str) -> dict:
    """{"title", "owner_words", "decisions", "files", "open_asks", "next_step", "other": {name: text}}; a section
    holding only "(none)" reads as ""."""
    title = next((ln[2:].strip() for ln in text.splitlines() if ln.startswith("# ")), "")
    out = {"title": title, **{k: "" for k in KEYS.values()}, "other": {}}
    heads = list(_HEAD.finditer(text))
    for i, m in enumerate(heads):
        body = text[m.end(): heads[i + 1].start() if i + 1 < len(heads) else len(text)].strip()
        body = "" if all(NONE.match(ln.strip()) or not ln.strip() for ln in body.splitlines()) else body
        name = m.group(1).strip()
        if name in KEYS:
            out[KEYS[name]] = body
        else:
            out["other"][name] = body
    return out


def read(path) -> dict | None:
    """The handoff at path, or None when it is missing."""
    p = Path(path) if path else None
    if not p or not p.is_file():
        return None
    return parse(p.read_text(encoding="utf-8", errors="replace"))


def empty(h: dict | None) -> bool:
    return not h or not any(h.get(k) for k in MUST)
