"""A fresh session with a handoff instead of resuming a long one (the owner's words, 2026-11-10: "For the cache reads,
is it affect my performance and downgrade my 5-hour limit? If yes then I need an optimize option in here ... I care
about the performance and the work I can do with agent dashboard first"; the pick: "Both": a size rule on the Runs tab
and a choice on each message).

A resumed run sends the whole conversation as input on every turn. Over the size the owner set, a message starts a new
session whose prompt is a handoff: the last turns of the old session (its prompts and final replies, from the log on
this PC), the plan it carries, and the owner's message. The old log stays; the new session may read it with its tools.
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from .redact import redact

DEFAULT_FRESH_OVER = 300_000  # tokens of context; 0 turns the rule off
IDLE_SECONDS = 3600  # the 1-hour prompt cache: a resume after it writes the whole context again
IDLE_OVER = 200_000  # tokens of context
HANDOFF_TURNS = 6
HANDOFF_CHARS = 24_000
SHOWN = 20_000  # logs.py keeps a session prompt whole up to this many characters (P9); a longer one ends with "…"
TAIL_BYTES = 2 * 1024 * 1024
CHOICES = ("auto", "always", "never")


def last_call(path: Path) -> tuple[int, float]:
    """(context, epoch seconds of that message, 0.0 when the log gives no time). The context the next turn would send: input, cache read and cache write tokens of the log's last assistant
    message that carried usage (what the model was given on the last turn)."""
    try:
        size = path.stat().st_size
        with open(path, "rb") as f:
            f.seek(max(0, size - TAIL_BYTES))
            data = f.read()
    except OSError:
        return 0, 0.0
    best, at = 0, 0.0
    for raw in data.splitlines():
        try:
            d = json.loads(raw)
        except (ValueError, UnicodeDecodeError):
            continue
        if d.get("type") != "assistant":
            continue
        u = (d.get("message") or {}).get("usage") or {}
        if not u:
            continue
        n = int(u.get("input_tokens") or 0) + int(u.get("cache_read_input_tokens") or 0) + int(u.get("cache_creation_input_tokens") or 0)
        if n:
            best = n  # the last one wins
            try:
                at = datetime.fromisoformat(str(d.get("timestamp") or "").replace("Z", "+00:00")).timestamp()
            except ValueError:
                at = 0.0
    return best, at


def last_context(path: Path) -> int:
    """The context of the log's last turn, in tokens (last_call)."""
    return last_call(path)[0]


def should_fresh(choice: str, context: int, over: int) -> bool:
    """always: fresh; never: resume; auto: fresh when the rule is on (over > 0) and the context is over it."""
    if choice == "always":
        return True
    if choice == "never":
        return False
    return over > 0 and context > over


def should_fresh_idle(choice: str, context: int, last_at: float, now: float) -> bool:
    """Handoff on idle (plan 5932c351 o8; the owner, 2026-11-22: "Add step: handoff on idle", "but I want the session >
    200k token will be cut"): a message that would resume a session idle over 1 hour whose context is over 200k tokens
    starts a fresh one. "never" on the message resumes; a log with no time is never called idle."""
    return choice != "never" and last_at > 0 and now - last_at > IDLE_SECONDS and context > IDLE_OVER


def handoff_prompt(old_sid: str, old_log: str, turns: list[dict], message: str, plan_id: str = "", context: int = 0,
                   plan_parts: dict | None = None) -> str:
    """The new session's first prompt: the handoff, then the owner's message. G3 (the owner, 2026-11-18: "all 5 gap,
    fix one by one"): the plan's rules and lessons go in whole (plan_parts, the current version's parts), so a fresh
    session keeps them even when the last turns do not say them; and the owner's feedback log is named to read."""
    head = [f"This is a fresh session that continues session {old_sid} with a handoff, so each turn stays fast: the old "
            f"session's context had grown to about {context:,} tokens. Its log is at {old_log}; read it with your tools "
            f"only when this handoff is not enough. Keep the owner's rules and the work's state as this handoff says."]
    tail: list[str] = []
    if plan_id:
        tail.append(f"## Plan\nPlan {plan_id} now belongs to this session: its tools (plan_version, step_update, the "
                    f"inbox) work with plan_id=\"{plan_id}\" as before. Read the plan's parts with plan_get before "
                    f"changing anything.")
        rules = [r for r in (plan_parts or {}).get("rules") or [] if isinstance(r, dict) and r.get("rule")]
        lessons = [x for x in (plan_parts or {}).get("lessons") or [] if isinstance(x, dict) and x.get("lesson")]
        if rules or lessons:
            tail.append("## The plan's rules and lessons (keep them, every step)\n" + "\n".join(
                [f"- rule: {r['rule']}" + (f" (source: {r['source']})" if r.get("source") else "") for r in rules]
                + [f"- lesson: {x['lesson']}" + (f" (taught by: {x['taughtBy']})" if x.get("taughtBy") else "") for x in lessons]))
    tail.append("## The owner's feedback\nBefore building, read the project's owner feedback log (OWNER_FEEDBACK.md), "
                "as the owner's global rules say; its newest lines win over this handoff.")
    tail.append(f"## The owner's message now\n{message}")
    # P11 (the owner, 2026-12-13: "do P11"): every turn goes in whole, prompt and reply, never cut with "…" (a cut reply
    # showed on Sessions as "P8 is pushed and live (main 9f8ea45; I c…"). The newest turns go first; when the next older
    # turn would pass the budget it and the older ones are left out whole and named, to read in the log. The budget is
    # HANDOFF_CHARS, and also what keeps the whole prompt inside SHOWN (Sessions keeps a prompt whole up to SHOWN; a
    # longer handoff ended with "…" there). The newest turn always goes in, even alone over the budget.
    fixed = sum(len(x) + 2 for x in head + tail) + len("## The last turns of the old session") + 200
    budget = min(HANDOFF_CHARS, SHOWN - fixed)
    picked: list[str] = []
    last = turns[-HANDOFF_TURNS:]
    left_out: list[str] = []
    for i, t in enumerate(reversed(last)):
        prompt = redact(str(t.get("prompt") or ""), 10**9)
        reply = redact(str(t.get("text") or ""), 10**9)
        block = f"### turn {t.get('n', '?')} · {t.get('at', '')}\nThe owner asked:\n{prompt}\n\nThe session replied:\n{reply}"
        if picked and len(block) + 2 > budget:
            left_out = [str(x.get("n", "?")) for x in last[: len(last) - i]]
            break
        budget -= len(block) + 2
        picked.append(block)
    body = list(reversed(picked))
    if left_out:
        body.insert(0, f"Older turns left out whole to keep this handoff short (read them in the log): {', '.join(left_out)}.")
    parts = head + ["## The last turns of the old session", *body] + tail
    return "\n\n".join(parts)
