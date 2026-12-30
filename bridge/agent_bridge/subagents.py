"""The agents a run starts, with what each was sent to do, its state now and its final report (the owner, 2026-12-27:
"the current run view is not get the sub agent and its result so need improve in this case.", "I doubt leader in
office view won't have it too"; his pick on the preview: "A. All 4 parts").

Read from the run's stream record (<runs>/<cid>.out), never stored:
- a subagent: the main thread's Agent (or Task) call; its own lines carry parent_tool_use_id = that call's id (its tool
  calls, its SubagentHandback report); system lines task_started / task_progress / task_notification carry its task id,
  tokens, time and end state. A subagent waited for ends in the call's tool result.
- a background subagent often ends after the run: its end and report are read from its own log
  (<session log>/subagents/agent-<task id>.jsonl and .meta.json), which Claude Code keeps for every subagent.
- a reporter: the Report leader's project_report call (inbox.py); its answer carries "Report of reporter <cid>:" and
  the report, or "Still going" with the reporter's run id.
"""
from __future__ import annotations

import json
import re
import time
from datetime import datetime
from pathlib import Path

AGENT_TOOLS = ("Agent", "Task")
REPORT_TOOL = "project_report"  # an MCP tool's name ends with it (mcp__agent-inbox__project_report)
QUIET_S = 1800  # an agent with no end mark whose own log has not grown for this long has ended (its process is gone)
HOST_QUIET_S = 90  # an agent whose session's process ended and whose own log has not grown for this long is stopped
PROMPT_MAX = 20000
REPORT_MAX = 40000
_CALL = re.compile(r'"name":\s*"(?:Agent|Task)"')
_REPORTER = re.compile(r"[Rr]eporter (?:id=\"?)?([0-9a-f]{12,32})")


def _is_report(name: str) -> bool:
    return name == REPORT_TOOL or name.endswith("__" + REPORT_TOOL)


def has_agents(out: str) -> bool:
    """Cheap look before a full read: the record names an agent call at all."""
    return bool(_CALL.search(out)) or REPORT_TOOL in out


def _text(content) -> str:
    if isinstance(content, str):
        return content
    return "\n".join(str(x.get("text") or "") for x in content or [] if isinstance(x, dict) and x.get("type") == "text")


def _ms(a: str, b: str) -> float | None:
    try:
        return (datetime.fromisoformat(b.replace("Z", "+00:00")) - datetime.fromisoformat(a.replace("Z", "+00:00"))).total_seconds() * 1000
    except (ValueError, AttributeError):
        return None


def _from_log(sub_dir: Path, task_id: str) -> dict | None:
    """A subagent's own log: its report (the SubagentHandback message, else its last text), its tool calls, its time,
    whether Claude Code marked it finished, and an API error that ended it."""
    log = sub_dir / f"agent-{task_id}.jsonl"
    if not log.is_file():
        return None
    try:
        meta = json.loads((sub_dir / f"agent-{task_id}.meta.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        meta = {}
    report, last, tools, first, end, error = "", "", [], "", "", ""
    for line in log.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if not isinstance(e, dict):
            continue
        ts = str(e.get("timestamp") or "")
        if ts:
            first, end = first or ts, ts
        if e.get("type") != "assistant":
            continue
        if e.get("isApiErrorMessage"):
            error = _text((e.get("message") or {}).get("content"))
        for b in (e.get("message") or {}).get("content") or []:
            if not isinstance(b, dict):
                continue
            if b.get("type") == "tool_use":
                if b.get("name") == "SubagentHandback":
                    report = str((b.get("input") or {}).get("message") or "")
                else:
                    tools.append(str(b.get("name") or "?"))
            elif b.get("type") == "text" and str(b.get("text") or "").strip():
                last = str(b["text"])
    try:
        quiet = time.time() - log.stat().st_mtime
    except OSError:
        quiet = 0.0
    return {"report": report or last, "handback": bool(report), "tools": tools, "ms": _ms(first, end) if first and end else None,
            "finished": bool(meta.get("finished")), "error": error, "quiet": quiet}


def agents_of(out: str, sub_dir: Path | None = None, host_alive=None) -> list[dict]:
    """Every agent the run started, in the order it started them. Each: id (the call's id), kind ("agent" or
    "reporter"), desc, type, background, prompt, tools ({name: count}), calls, state ("at work", "done", "failed",
    "stopped", "ended"), report, now (its last step while it works), tokens, ms, later (its end was read from its own
    log, after this run), run (a reporter's run id).
    host_alive: a call that says whether the claude process the run's agents live in still runs (None: not known). A
    subagent lives inside its session's process: once that process ended, an agent with no end mark is stopped at once
    (the owner's pick, 2026-12-30: "A. All 3 fixes", fix 3 "an agent whose session process ended reads 'stopped' at
    once"; builder 1 read "at work" after the old session's process ended)."""
    ag: dict[str, dict] = {}
    order: list[str] = []
    by_task: dict[str, str] = {}
    reporters: dict[str, str] = {}  # a reporter's run id -> the row that first named it
    for line in out.splitlines():
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if not isinstance(e, dict):
            continue
        t, p = e.get("type"), e.get("parent_tool_use_id")
        if t == "system":
            st, tu = e.get("subtype"), e.get("tool_use_id")
            if tu in ag and st == "task_started":
                by_task[str(e.get("task_id"))] = tu
                ag[tu]["task"] = str(e.get("task_id") or "")
            elif tu in ag and st == "task_progress":
                u = e.get("usage") or {}
                ag[tu].update({"tokens": u.get("total_tokens"), "ms": u.get("duration_ms"), "now": str(e.get("description") or "")})
            elif tu in ag and st == "task_notification":
                s = str(e.get("status") or "")
                ag[tu]["state"] = "done" if s == "completed" else s or "ended"
                ag[tu]["summary"] = str(e.get("summary") or "")
            continue
        if t not in ("assistant", "user"):
            continue
        for b in (e.get("message") or {}).get("content") or []:
            if not isinstance(b, dict):
                continue
            kind = b.get("type")
            if t == "assistant" and not p and kind == "tool_use":
                name, i = str(b.get("name") or ""), b.get("input") or {}
                if name in AGENT_TOOLS:
                    ag[b["id"]] = {"id": b["id"], "kind": "agent", "desc": str(i.get("description") or "subagent"),
                                   "type": str(i.get("subagent_type") or "general-purpose"),
                                   "background": i.get("run_in_background", True) is not False,
                                   "prompt": str(i.get("prompt") or "")[:PROMPT_MAX], "tools": {}, "calls": 0,
                                   "state": "at work", "report": "", "now": "", "tokens": None, "ms": None, "later": False}
                    order.append(b["id"])
                elif _is_report(name):
                    rid = str(i.get("id") or "").strip()
                    if rid and rid in reporters:  # a call that keeps waiting on a reporter already listed
                        ag[b["id"]] = {"same": reporters[rid]}
                        continue
                    ag[b["id"]] = {"id": b["id"], "kind": "reporter", "desc": f"Reporter in {i.get('project') or '?'}",
                                   "type": "reporter", "background": False, "prompt": str(i.get("question") or ""),
                                   "tools": {}, "calls": 0, "state": "at work", "report": "", "now": "", "tokens": None,
                                   "ms": None, "later": False, "run": rid}
                    order.append(b["id"])
                    if rid:
                        reporters[rid] = b["id"]
            elif t == "assistant" and p in ag and kind == "tool_use" and "same" not in ag[p]:
                a = ag[p]
                if b.get("name") == "SubagentHandback":
                    a["report"] = str((b.get("input") or {}).get("message") or "")
                else:
                    n = str(b.get("name") or "?")
                    a["tools"][n] = a["tools"].get(n, 0) + 1
                    a["calls"] += 1
            elif t == "user" and not p and kind == "tool_result" and b.get("tool_use_id") in ag:
                a = ag[b["tool_use_id"]]
                if "same" in a:
                    a = ag[a["same"]]
                text = _text(b.get("content"))
                if a["kind"] == "reporter":
                    if text.lstrip().startswith("{"):  # an MCP tool's answer comes as {"result": "<text>"}
                        try:
                            text = str(json.loads(text).get("result") or text)
                        except (ValueError, AttributeError):
                            pass
                    m = _REPORTER.search(text)
                    if m and not a.get("run"):
                        a["run"] = m.group(1)
                        reporters[a["run"]] = a["id"]
                    if text.startswith("Report of reporter"):
                        a["state"], a["report"] = "done", text.split("\n", 1)[1] if "\n" in text else ""
                    elif "Still going" in text:
                        a["state"], a["now"] = "at work", text.split("\n", 1)[0]
                    else:
                        a["state"], a["report"] = "failed", text
                elif not a["background"]:
                    a["state"] = "failed" if b.get("is_error") else "done"
                    if not a["report"] and "SubagentHandback" not in text:
                        a["report"] = text
    rows = [ag[k] for k in order]
    for a in rows:
        task = a.pop("task", "")
        got = _from_log(sub_dir, task) if sub_dir is not None and task and a["kind"] == "agent" else None
        if got:
            if got["handback"] or not a["report"]:
                a["report"] = got["report"]
            if got["tools"] and len(got["tools"]) >= a["calls"]:
                a["tools"] = {}
                for n in got["tools"]:
                    a["tools"][n] = a["tools"].get(n, 0) + 1
                a["calls"] = len(got["tools"])
            if got["ms"]:
                a["ms"] = got["ms"]
            if a["state"] == "at work" and (got["finished"] or got["handback"]):
                a["state"], a["later"] = ("failed" if got["error"] and not got["handback"] else "done"), True
                a["tokens"] = None  # the run's last count was taken while it still worked
            elif a["state"] == "at work" and got["quiet"] > HOST_QUIET_S and host_alive is not None and host_alive() is False:
                a["state"], a["later"], a["tokens"], a["now"] = "stopped", True, None, ""
                a["why"] = "its session's process ended"
            elif a["state"] == "at work" and got["quiet"] > QUIET_S:
                # no end mark and a log that stopped growing: its run was stopped or hit a limit and took it along
                # (run 1ed7082d, 2026-12-27: "stopped at the usage limit", its agent read "at work" a day later)
                a["state"], a["later"], a["tokens"] = "ended", True, None
            elif a["state"] == "failed" and got["handback"]:
                a["state"] = "done"  # it was sent on (SendMessage) after a failed try and handed back
            if got["error"] and not a["report"]:
                a["report"] = got["error"]
        elif a["kind"] == "agent" and a["state"] == "at work" and host_alive is not None and host_alive() is False:
            a["state"], a["later"], a["tokens"], a["now"] = "stopped", True, None, ""  # no own log: the process says it
            a["why"] = "its session's process ended"
        summary = a.pop("summary", "")
        if not a["report"] and a["state"] in ("failed", "stopped") and summary:
            a["report"] = summary
        a["report"] = a["report"][:REPORT_MAX]
    return rows


def count(out: str) -> int:
    """How many agents a run started (for the run's record at its end); 0 with no agent call."""
    return len(agents_of(out)) if has_agents(out) else 0


def marks_of(rows: list[dict]) -> dict:
    """A run's agents counted by state, for the mark on its row: {n, done, work, bad}. "work" is still at work, "bad"
    is failed, stopped or ended with no report state; n is all of them (the owner, 2026-12-27, on the preview of the
    run row's mark: "yes I want it so do and push")."""
    m = {"n": len(rows), "done": 0, "work": 0, "bad": 0}
    for a in rows:
        m["done" if a["state"] == "done" else "work" if a["state"] == "at work" else "bad"] += 1
    return m


def live_rows(out: str) -> list[dict]:
    """The slim rows of the Live view: name, type, tool calls, state, its last step."""
    if not has_agents(out):
        return []
    return [{"desc": a["desc"], "type": a["type"], "calls": a["calls"], "state": a["state"], "now": a["now"]} for a in agents_of(out)]
