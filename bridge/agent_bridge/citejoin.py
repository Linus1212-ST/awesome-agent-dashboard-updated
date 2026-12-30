"""The KB check's cite line joins the reply it was asked for.

The KB Stop hook (records.kb_stop) sends a reply back once when it misses a record id: "Add one short line per id ...
Change nothing else." The session then answers with the cite lines alone, and that short answer is the turn's last
message: claude's result line, and the last reply in the session's log. So a run's Result and a session's Last reply
showed only the cite lines, and the reply the owner asked for sat one message earlier (the owner, 2026-12-30, run
034d2ae0: "I see no output"; "fix and push with joining the reply solution").

Here the reply before the hook's ask and the answer to it are put together again, for both readers: a run's stream
.out (runs.parse_result) and a session's log (texts.turns_of). Only this hook's ask is joined: it is the one hook
that asks for added lines and nothing else."""
from __future__ import annotations

import json

KB_STOP_ASK = "KB check: your reply does not cite"  # the first words of the hook's ask (records.kb_stop)


def text_of(content) -> str:
    """The text of a message's content: a string, or its text blocks."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(b.get("text", "") for b in content if isinstance(b, dict) and b.get("type") == "text")
    return ""


def join(before: str, after: str) -> str:
    """The reply before the ask, then the answer to it. An answer that already holds the reply stays as it is."""
    b, a = (before or "").strip(), (after or "").strip()
    if not b or b in a:
        return after
    if not a:
        return before
    return b + "\n\n" + a


def stream_before(lines: list[str], at: int) -> str:
    """In a stream .out, the reply the KB check sent back in the turn whose result line is lines[at]: the last text
    the session itself wrote (not a sub agent) before the hook's ask. "" when that turn had no such ask."""
    asked = False
    for i in range(at - 1, -1, -1):
        line = lines[i]
        if not asked and KB_STOP_ASK not in line and "result" not in line:
            continue
        if asked and "assistant" not in line and "result" not in line:
            continue
        try:
            d = json.loads(line)
        except ValueError:
            continue
        if not isinstance(d, dict):
            continue
        kind = d.get("type")
        if kind == "result":
            return ""  # the turn before this one: its texts are not this turn's
        content = (d.get("message") or {}).get("content") if isinstance(d.get("message"), dict) else None
        if not asked:
            asked = kind == "user" and KB_STOP_ASK in text_of(content)
        elif kind == "assistant" and not d.get("parent_tool_use_id"):
            text = text_of(content)
            if text.strip():
                return text
    return ""
