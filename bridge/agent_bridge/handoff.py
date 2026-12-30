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
import os
import re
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
FEEDBACK_LOG = "OWNER_FEEDBACK.md"
HINT_LOGS = 2  # at most this many feedback logs are named in a handoff
HINT_SKILLS = 6  # and this many skills
_LOG_PATH = re.compile(r"[A-Za-z]:[/\\]+[^\s\"'`<>|*?()\[\]]*?OWNER_FEEDBACK\.md")
_SKILL_PATH = re.compile(r"\.claude[/\\]+skills[/\\]+([\w.-]+)[/\\]")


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


def handoff_hints(log: Path | None, cwd: str = "", skills_dir: Path | None = None) -> tuple[list[str], list[str]]:
    """(feedback logs, skills) the old session worked with, read from the tail of its log: the full paths of the
    OWNER_FEEDBACK.md files its tool calls read or wrote (most used first; then the work folder's own log), and the
    skills it loaded with the Skill tool or whose files it read or wrote. The owner, 2026-12-22, on the Office keep
    check ("Handoff has no log path and no skill name"): "go do all 3". Only files and skills that exist are named; a
    log that cannot be read gives the work folder's own log and no skill."""
    logs: dict[str, list] = {}
    skills: dict[str, int] = {}
    skills_dir = skills_dir or Path.home() / ".claude" / "skills"
    try:
        size = Path(log).stat().st_size
        with open(log, "rb") as f:
            f.seek(max(0, size - TAIL_BYTES))
            data = f.read().decode("utf-8", "replace")
    except (OSError, TypeError):
        data = ""
    for raw in data.splitlines():
        try:
            d = json.loads(raw)
        except ValueError:
            continue
        if not isinstance(d, dict) or d.get("type") != "assistant":
            continue
        for c in (d.get("message") or {}).get("content") or []:
            if not isinstance(c, dict) or c.get("type") != "tool_use":
                continue
            inp = c.get("input") or {}
            if c.get("name") == "Skill" and inp.get("skill"):
                skills[str(inp["skill"])] = skills.get(str(inp["skill"]), 0) + 1
            text = " ".join(str(v) for v in inp.values() if isinstance(v, str))
            for m in _LOG_PATH.findall(text):
                key = os.path.normcase(os.path.normpath(m))
                logs.setdefault(key, [0, os.path.normpath(m)])[0] += 1
            for name in _SKILL_PATH.findall(text):
                skills[name] = skills.get(name, 0) + 1
    found = [v[1] for v in sorted(logs.values(), key=lambda v: -v[0]) if os.path.isfile(v[1])]
    for own in ((Path(cwd) / FEEDBACK_LOG, Path(cwd) / "docs" / FEEDBACK_LOG) if cwd else ()):
        if own.is_file() and os.path.normcase(str(own)) not in {os.path.normcase(x) for x in found}:
            found.append(str(own))
    named = [n for n in sorted(skills, key=lambda n: -skills[n]) if (skills_dir / n / "SKILL.md").is_file()]
    return found[:HINT_LOGS], named[:HINT_SKILLS]


AGENT_TOOLS = ("Agent", "Task")
AGENTS_BYTES = 16 * 1024 * 1024  # an agent call may sit far back in a long session's log
_NOTE = re.compile(r"<tool-use-id>([^<]+)</tool-use-id>.*?<status>([^<]+)</status>(?:.*?<summary>(.*?)</summary>)?", re.S)


def _notes(text: str, calls: dict) -> None:
    for tid, status, summary in _NOTE.findall(text):
        if tid in calls:
            calls[tid]["state"], calls[tid]["summary"] = status.strip(), (summary or "").strip()


def open_agents(log: Path | None) -> list[dict]:
    """The agents the old session started and left open: a background agent whose last notice is not "completed"
    (failed at a usage limit, stopped, killed) or that has no notice at all, and a waited-for agent with no result.
    An agent started again later under the same description that finished is not open. Each: id, desc, type, model,
    state, summary, prompt (whole). The owner's pick, 2026-12-28, plan 8e077bed s17 F1 ("F1 + F2 + F3"): after the
    usage limit of 2026-12-28 the new session had no list of its 4 stopped agents and dug their prompts out of the log."""
    try:
        size = Path(log).stat().st_size
        with open(log, "rb") as f:
            f.seek(max(0, size - AGENTS_BYTES))
            data = f.read().decode("utf-8", "replace")
    except (OSError, TypeError):
        return []
    calls: dict[str, dict] = {}
    order: list[str] = []
    for raw in data.splitlines():
        try:
            d = json.loads(raw)
        except ValueError:
            continue
        if not isinstance(d, dict) or d.get("isSidechain"):
            continue
        if d.get("type") not in ("assistant", "user"):
            # a notice may land as a queued command (queue-operation content, attachment prompt) and never as a user line
            for text in (d.get("content"), (d.get("attachment") or {}).get("prompt") if isinstance(d.get("attachment"), dict) else None):
                if isinstance(text, str) and "<tool-use-id>" in text:
                    _notes(text, calls)
            continue
        content = (d.get("message") or {}).get("content")
        if d["type"] == "user" and isinstance(content, str):
            _notes(content, calls)
            continue
        for b in content if isinstance(content, list) else []:
            if not isinstance(b, dict):
                continue
            if d["type"] == "assistant" and b.get("type") == "tool_use" and b.get("name") in AGENT_TOOLS:
                i = b.get("input") or {}
                calls[b["id"]] = {"id": b["id"], "desc": str(i.get("description") or "subagent"),
                                  "type": str(i.get("subagent_type") or "general-purpose"), "model": str(i.get("model") or ""),
                                  "background": i.get("run_in_background", True) is not False,
                                  "prompt": str(i.get("prompt") or ""), "state": "", "summary": ""}
                order.append(b["id"])
            elif d["type"] == "user" and b.get("type") == "tool_result" and b.get("tool_use_id") in calls:
                a = calls[b["tool_use_id"]]
                if not a["background"]:
                    a["state"] = "failed" if b.get("is_error") else "completed"
            elif d["type"] == "user" and b.get("type") == "text":
                _notes(str(b.get("text") or ""), calls)
    done = {calls[k]["desc"] for k in order if calls[k]["state"] == "completed"}
    out = []
    for k in order:
        a = calls[k]
        if a["state"] == "completed" or a["desc"] in done:
            continue
        a["state"] = a["state"] or "no end mark, it was still working when the session stopped"
        out.append(a)
    return out


def agents_part(agents: list[dict]) -> str:
    """The handoff's part on the agents the old session left open, each with its prompt whole."""
    if not agents:
        return ""
    rows = ["## Agents the old session left open\nThese agents of the old session did not finish. They belong to the "
            "old session: this session cannot message them. Check which of the files each was to write already exist, "
            "then start each again with its prompt below, telling it what is already written. Start at most 3 at once."]
    for a in agents:
        why = f" ({a['summary']})" if a.get("summary") else ""
        rows.append(f"### {a['desc']} · {a['state']}{why} · {a['type']}" + (f", model {a['model']}" if a["model"] else "")
                    + f"\n{redact(a['prompt'], 10**9)}")
    return "\n\n".join(rows)


def handoff_prompt(old_sid: str, old_log: str, turns: list[dict], message: str, plan_id: str = "", context: int = 0,
                   plan_parts: dict | None = None, feedback: list[str] | None = None, skills: list[str] | None = None,
                   agents: list[dict] | None = None) -> str:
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
    # feedback, skills (handoff_hints): the log goes in by its full path and the old session's skills by name, so the
    # new session does not have to find them (the handoff of 2026-12-22 named neither)
    where = (" at " + " and ".join(feedback)) if feedback else ""
    tail.append(f"## The owner's feedback\nBefore building, read the project's owner feedback log (OWNER_FEEDBACK.md){where}, "
                "as the owner's global rules say; its newest lines win over this handoff.")
    if skills:
        tail.append("## The skills of this work\nThe old session worked with these skills; load each with the Skill tool "
                    "before building: " + ", ".join(skills) + ".")
    if agents:
        tail.append(agents_part(agents))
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
