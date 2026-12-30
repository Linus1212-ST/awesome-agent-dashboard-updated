"""A session's title says its last work (the owner, 2026-12-19: "the continue session title is unusable to trace, make
it like continue to work on which task, and the question answered should change the title of the session due to the
last work").

Before, a session without a custom title took the first line of its first prompt, so every handoff session read
"This is a fresh session that continues session 38ebbf6c-... with a handoff, so each turn stays f". Now the title
follows the newest owner prompt that names work, with the bridge's wrappers taken off:
- a handoff: "Continue: <the owner's message in it>";
- inbox answers: "Answered: <item title> -> <choice>" (several: joined by "; ");
- an ask back: "Asked back: <question title>";
- notices that carry no new work (a background job ended, fork results joining back) keep the title as it was;
- a short go word ("push it", "Do C", under 4 words) keeps the work it goes on: "<work> · push it".
A title the owner set by hand (custom-title) still wins.
"""

from __future__ import annotations

import re

MAX = 120
SHORT_WORDS = 4  # a message under this many words is a go word on the work before, not a new work
_BLOCKS = re.compile(r"<(beside-turn|run-scope|kb-records|usage-window|system-reminder)>.*?</\1>", re.S)
_HANDOFF = "This is a fresh session that continues session"
_NOW = "## The owner's message now\n"
_ANSWER = re.compile(r'The owner answered your (?:question|result|suggestion) "(.*?)" on the dashboard\.'
                     r'(?: Choice: (.*?)\.(?= Note:| No note\.|\s*$|\n))?', re.S)
_REOPEN = re.compile(r'The owner reopened "(.*?)" in plan ')
_ASK_BACK = re.compile(r'The owner asks back on your question "(.*?)"')
_NO_WORK = ("<task-notification>", "While your turn worked, these messages ran in forks")


def _line(text: str) -> str:
    for ln in text.splitlines():
        ln = ln.strip().lstrip("#>-* ").strip()
        if ln:
            return " ".join(ln.split())
    return ""


def _clip(s: str) -> str:
    return s if len(s) <= MAX else s[:MAX].rstrip()


def work_title(text: str) -> str | None:
    """The title one prompt gives its session, or None when the prompt carries no new work."""
    t = (text or "").strip()
    if not t or t.startswith(_NO_WORK):
        return None
    if t.startswith(_HANDOFF):
        i = t.rfind(_NOW)
        inner = work_title(t[i + len(_NOW):]) if i >= 0 else None
        return _clip("Continue: " + inner) if inner else "Continue: " + _line(t[len(_HANDOFF):]).split(" ")[0][:8]
    t = _BLOCKS.sub("", t).strip()
    if not t:
        return None
    answers = [(m.group(1), m.group(2)) for m in _ANSWER.finditer(t)] + [(m.group(1), "reopened") for m in _REOPEN.finditer(t)]
    if answers:
        return _clip("Answered: " + "; ".join(a + (f" -> {c}" if c else "") for a, c in answers))
    m = _ASK_BACK.search(t)
    if m:
        return _clip("Asked back: " + m.group(1))
    return _clip(_line(t)) or None


def next_title(last: str, text: str) -> str:
    """The session's work title after one more prompt: a new work replaces it, a go word is added to it, a notice keeps it."""
    new = work_title(text)
    if new is None:
        return last
    if last and len(new.split()) < SHORT_WORDS and not new.startswith(("Answered:", "Asked back:", "Continue:")):
        base = last.split(" · ")[0][: MAX - len(new) - 3].rstrip()
        return _clip(f"{base} · {new}")
    return new
