"""The sub agent cap: a Claude Code hook that counts the sub agents of a session and refuses one too many.

The owner's rule, word for word (2026-12-29):
  "thread will be only 1 main agent as Fable of Opus start the work, then max 3 sub agents as Opus to do the hand
   work and implement, max 1 more sub agent as Fable to do the thinking, when first the main agent do the thinking
   jobs too, only when main agent has a clear goal to let a second brain think about some other think job only then
   it can launch another sub agent to think"
  "Yes I need a hook that blocks a 4th Opus or a 2nd Fable sub agent"
  "This must keep as core rule and hook so every action in my dashboard when has this hook (or I call a key or
   feature) will do exactly like my rule"
And on 2026-12-30:
  helpers on a small model: "Small task like crawl or get data then yes, working touch my data with the flow then
   Opus only"
  the Workflow tool: "lock it with the same hook"
  the switch: "Implement turn on/off toggle in setting page" (meta/runs subAgentCap, read on every call as
   dangerhook reads autoDelete; on unless it is false)
  a second box: "Create the copy button in right panel first." (install(), asked by the page through POST /hooks)

Registered in ~/.claude/settings.json (install() writes it) on five events of a session:
  PreToolUse  Agent|Workflow   count the sub agents running now; refuse the call that would be a 4th hand-work sub
                               agent or a 2nd Fable sub agent, a small-model call that is not a get-data helper, and
                               every Workflow call; else note the call as running.
  SubagentStart                tie the noted call to the sub agent's id.
  SubagentStop                 the sub agent ended: drop it from the count.
  PostToolUse / PostToolUseFailure  Agent   a foreground call ended, or the call failed: drop it. A background call's
                               answer names its sub agent and its real model: the note takes both.

Kinds. think: a sub agent on Fable (at most MAX_THINK). hand: every other one (at most MAX_HAND together); it runs on
Opus, except a get-data helper: an agent type of HELPERS (read-only: it searches or fetches, it cannot write) may run
on a small model and takes one of the hand places.
The model of a call: tool_input.model, else the `model:` line of the agent definition, else the main agent's model
(read from the session transcript); a fork always runs on the main agent's model.
With the switch off nothing is refused; the count is still kept, so a switch back on is right at once.
State: one file per session in the temp folder (TEMP, K:\\tmp on the owner's Windows box). A note whose transcript
has been quiet for STALE_MIN minutes is dropped (a crashed sub agent never sends its stop).
A broken event never blocks (exit 0, no answer).

The numbers and the models are the owner's to change (2026-12-30: "I can config the numbers with the runs and models
like I type in prompt previously so next time I can change manually"): meta/runs subAgents = {hand: {max, model},
think: {max, model}}, set in Settings, Runs, group "Sub agents", read on every call (limits()). A missing or broken
value falls back to the rule as he typed it: 3 on Opus for the hand work, 1 on Fable for the thinking. A sub agent on
the thinking model is a thinker; one on the hand-work model (or on a model the hook cannot read) is hand work; any
other model passes only for a get-data helper.
Two more fields of the same setting (the owner, 2026-12-30: "build and push both"): main = the models the main agent
may run on (his rule: "1 main agent as Fable of Opus"; a session whose main agent runs on another model gets every
sub agent call refused, since the hook sees only those calls and cannot stop the run itself), and helpers = the agent
types that count as a get-data helper (start: Explore, web-fetch; an empty list means no helper).
"""

from __future__ import annotations

import json
import os
import re
import sqlite3
import sys
import tempfile
import time
from pathlib import Path

MAX_HAND = 3
MAX_THINK = 1
STALE_MIN = 45
HELPERS = ("Explore", "web-fetch")  # read-only agent types: search the files, fetch a web page
EVENTS = (("PreToolUse", "Agent|Workflow"), ("PostToolUse", "Agent"), ("PostToolUseFailure", "Agent"),
          ("SubagentStart", ""), ("SubagentStop", ""))
MARK = "agentcap"  # a hook command that holds this word is one of ours
DB = Path(os.path.expanduser("~")) / ".awesome-agent-dashboard" / "data.sqlite"
SETTINGS = Path(os.path.expanduser("~")) / ".claude" / "settings.json"
OWNER = ('the owner, 2026-12-29: "max 3 sub agents as Opus to do the hand work and implement, max 1 more sub agent '
         'as Fable to do the thinking"')


def state_dir() -> Path:
    return Path(os.environ.get("AAD_AGENTCAP_DIR") or Path(tempfile.gettempdir()) / "agentcap")


MAIN = ("fable", "opus")  # the rule as typed: "1 main agent as Fable of Opus"
MODELS = ("opus", "fable", "sonnet", "haiku")  # the model families the owner can pick for a kind
MAX_PICK = 9  # the largest number the page offers
NAME = {"opus": "Opus", "fable": "Fable", "sonnet": "Sonnet", "haiku": "Haiku"}


def _prefs(db: Path | None = None) -> dict:
    """meta/runs as it is now; {} when it cannot be read."""
    try:
        con = sqlite3.connect(f"file:{(db or DB).as_posix()}?mode=ro", uri=True, timeout=2)
        try:
            row = con.execute("select data from docs where path='meta/runs'").fetchone()
        finally:
            con.close()
        data = json.loads(row[0]) if row else {}
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def cap_on(db: Path | None = None) -> bool:
    """The owner's switch meta/runs subAgentCap, read now; on unless it is set to false (a wall stays up when the
    database cannot be read)."""
    return _prefs(db).get("subAgentCap") is not False


def limits_of(prefs: dict) -> dict:
    """The owner's numbers and models (meta/runs subAgents); each value that is missing or not one the page offers
    falls back to the rule as he typed it."""
    sub = prefs.get("subAgents") if isinstance(prefs.get("subAgents"), dict) else {}
    out = {}
    for kind, n, model in (("hand", MAX_HAND, "opus"), ("think", MAX_THINK, "fable")):
        row = sub.get(kind) if isinstance(sub.get(kind), dict) else {}
        mx, md = row.get("max"), str(row.get("model") or "").lower()
        ok = isinstance(mx, int) and not isinstance(mx, bool) and 0 <= mx <= MAX_PICK
        out[kind] = {"max": mx if ok else n, "model": md if md in MODELS else model}
    main = [str(m).lower() for m in sub["main"]] if isinstance(sub.get("main"), list) else []
    main = [m for m in ("fable", "opus", "sonnet", "haiku") if m in main]  # read in the order of the rule
    out["main"] = main or list(MAIN)  # no model left would refuse every session: the rule stands in
    hs = sub.get("helpers")
    out["helpers"] = ([h for h in dict.fromkeys(str(x).strip() for x in hs) if re.fullmatch(r"[A-Za-z0-9_.:-]{1,60}", h)][:20]
                      if isinstance(hs, list) else list(HELPERS))
    return out


def limits(db: Path | None = None) -> dict:
    return limits_of(_prefs(db))


def family(model: str) -> str:
    m = (model or "").lower()
    if "fable" in m or "mythos" in m:
        return "fable"
    for f in ("opus", "sonnet", "haiku"):
        if f in m:
            return f
    return "" if not m else "other"  # "": the hook could not read the model; it is counted as hand work


def kind_of(fam: str, helper: bool, lim: dict) -> str | None:
    """think, hand, or None for a model that is neither kind's (it passes only for a get-data helper)."""
    if helper:
        return "hand"
    if fam == lim["think"]["model"] and fam != lim["hand"]["model"]:
        return "think"
    if fam == lim["hand"]["model"] or not fam:
        return "hand"
    return None


def ordinal(n: int) -> str:
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def names(models: list[str]) -> str:
    return " or ".join(NAME[m] for m in models)


def now_text(lim: dict) -> str:
    return (f"Set now (Settings, Runs, Sub agents): at most {lim['hand']['max']} on {NAME[lim['hand']['model']]} for "
            f"the hand work, at most {lim['think']['max']} on {NAME[lim['think']['model']]} for the thinking")


def main_model(transcript: str) -> str:
    """The model of a transcript's agent: its last assistant line."""
    try:
        p = Path(transcript)
        size = p.stat().st_size
        with p.open("rb") as f:
            f.seek(max(0, size - 400_000))
            tail = f.read().decode("utf-8", "replace")
        for line in reversed(tail.splitlines()):
            m = re.search(r'"model"\s*:\s*"(claude-[^"]+)"', line)
            if m and '"type":"assistant"' in line.replace(" ", ""):
                return m.group(1)
    except Exception:
        pass
    return ""


def def_model(agent_type: str, cwd: str) -> str:
    """The `model:` line of an agent definition file, if the type has one."""
    for base in (Path(cwd or ".") / ".claude" / "agents", Path(os.path.expanduser("~")) / ".claude" / "agents"):
        try:
            head = (base / f"{agent_type}.md").read_text("utf-8").split("---")[1]
            m = re.search(r"^model:\s*(\S+)", head, re.M)
            if m and m.group(1).lower() != "inherit":
                return m.group(1)
        except Exception:
            continue
    return ""


def call_model(ev: dict) -> tuple[str, str]:
    ti = ev.get("tool_input") or {}
    typ = ti.get("subagent_type") or "general-purpose"
    parent = main_model(ev.get("transcript_path", ""))
    if typ == "fork":
        return parent, "a fork runs on the main agent's model"
    if ti.get("model"):
        return str(ti["model"]), "the model given in the call"
    d = def_model(typ, ev.get("cwd", ""))
    if d:
        return d, f"the model of the {typ} agent definition"
    return parent, "no model given, so the main agent's model"


class Store:
    """The notes of one session, read and written under a lock file (two calls of one message arrive together)."""

    def __init__(self, session: str, root: Path | None = None):
        root = root or state_dir()
        root.mkdir(parents=True, exist_ok=True)
        self.file = root / f"{re.sub(r'[^A-Za-z0-9_-]', '_', session)}.json"
        self.lock = self.file.with_suffix(".lock")
        self.fd = None
        self.items: list[dict] = []

    def __enter__(self):
        end = time.time() + 5
        while True:
            try:
                self.fd = os.open(self.lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                break
            except FileExistsError:
                try:
                    if time.time() - self.lock.stat().st_mtime > 10:
                        self.lock.unlink()
                        continue
                except OSError:
                    pass
                if time.time() > end:
                    break
                time.sleep(0.05)
        try:
            self.items = json.loads(self.file.read_text("utf-8"))
        except Exception:
            self.items = []
        return self

    def __exit__(self, *a):
        tmp = self.file.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.items, indent=1), "utf-8")
        os.replace(tmp, self.file)
        if self.fd is not None:
            os.close(self.fd)
            try:
                self.lock.unlink()
            except OSError:
                pass


def alive(it: dict, now: float) -> bool:
    last = it.get("t", 0)
    if it.get("transcript"):
        try:
            last = max(last, Path(it["transcript"]).stat().st_mtime)
        except OSError:
            pass
    return now - last < STALE_MIN * 60


def agent_transcript(ev: dict, agent_id: str) -> str:
    if ev.get("agent_transcript_path"):
        return str(ev["agent_transcript_path"])
    tp = ev.get("transcript_path") or ""
    return str(Path(tp).with_suffix("") / "subagents" / f"agent-{agent_id}.jsonl") if tp and agent_id else ""


def deny(reason: str) -> dict:
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                   "permissionDecisionReason": reason}}


def answer(ev: dict, db: Path | None = None, root: Path | None = None) -> dict | None:
    name = ev.get("hook_event_name", "")
    session = str(ev.get("session_id") or "none")
    now = time.time()

    if name == "PreToolUse":
        prefs = _prefs(db)
        on = prefs.get("subAgentCap") is not False
        lim = limits_of(prefs)
        if ev.get("tool_name") == "Workflow":
            if not on:
                return None
            return deny("Sub agent cap: the Workflow tool is locked. It starts many agents at once, outside the count "
                        f"of {lim['hand']['max']} hand-work sub agents and {lim['think']['max']} thinker. Do the work in the main agent, or start sub "
                        "agents one by one with the Agent tool. Rule: the owner, 2026-12-30: \"lock it with the same "
                        f"hook\"; {OWNER}.")
        ti = ev.get("tool_input") or {}
        typ = ti.get("subagent_type") or "general-purpose"
        model, why = call_model(ev)
        fam = family(model)
        helper = typ in lim["helpers"]
        main_fam = family(main_model(ev.get("transcript_path", "")))
        if on and main_fam and main_fam not in lim["main"]:  # a model the hook cannot read ("") is not refused
            return deny(f"Sub agent cap: this session's main agent runs on {NAME.get(main_fam, 'another model')}; the "
                        f"main agent runs on {names(lim['main'])} (Settings, Runs, Sub agents, Main agent), so it "
                        "starts no sub agent. Do the work yourself. Rule: the owner, 2026-12-29: \"thread will be only "
                        "1 main agent as Fable of Opus start the work\".")
        kind = kind_of(fam, helper, lim)
        if kind is None and on:
            hand = lim["hand"]["model"]
            return deny(f"Sub agent cap: a {typ} sub agent on {model} ({why}) is refused. Another model is only for a "
                        f"get-data helper ({', '.join(lim['helpers']) or 'none set'}); work that touches the owner's data runs on "
                        f"{NAME[hand]}: pass model: \"{hand}\". Rule: the owner, 2026-12-30: \"Small task like crawl or "
                        f"get data then yes, working touch my data with the flow then Opus only\". {now_text(lim)}.")
        kind = kind or "hand"
        with Store(session, root) as st:
            st.items = [i for i in st.items if alive(i, now)]
            same = [i for i in st.items if i["kind"] == kind]
            cap = lim[kind]["max"]
            if on and len(same) >= cap:
                rows = "; ".join(f'{i.get("type")} on {i.get("model") or "?"} ({i.get("desc", "")}, '
                                 f'{int((now - i["t"]) / 60)} min)' for i in same)
                what = (f"a {ordinal(cap + 1)} {NAME[lim['think']['model']]} sub agent (thinker)" if kind == "think"
                        else f"a {ordinal(cap + 1)} hand-work sub agent")
                fix = ("Do this thinking yourself (the main agent thinks first), or wait for the running thinker to "
                       "end." if kind == "think" else "Wait for one of them to end, or do this work yourself.")
                return deny(f"Sub agent cap: this call would start {what} ({why}: {model or 'unknown'}). "
                            f"Running now: {rows or 'none'}. {fix} Rule: {OWNER}. {now_text(lim)}.")
            st.items.append({"call": ev.get("tool_use_id"), "agent": None, "kind": kind, "model": model, "type": typ,
                             "helper": helper, "desc": str(ti.get("description") or "")[:60], "t": now})
        return None

    if name == "SubagentStart":
        aid, typ = ev.get("agent_id"), ev.get("agent_type")
        with Store(session, root) as st:
            free = [i for i in st.items if not i.get("agent")]
            pick = next((i for i in free if i.get("type") == typ), free[0] if free else None)
            if not aid or any(i.get("agent") == aid for i in st.items):
                pass
            elif pick is not None:
                pick["agent"], pick["transcript"] = aid, agent_transcript(ev, aid)
            else:  # started with no Agent call before it (a finished sub agent woken by a message): count it too
                tp = agent_transcript(ev, aid)
                model = main_model(tp)
                helper = typ in limits(db)["helpers"]
                st.items.append({"call": None, "agent": aid, "kind": kind_of(family(model), helper, limits(db)) or "hand",
                                 "model": model, "type": typ, "helper": helper, "desc": "woken again", "t": now,
                                 "transcript": tp})
        return None

    if name == "SubagentStop":
        aid = ev.get("agent_id")
        with Store(session, root) as st:
            st.items = [i for i in st.items if not (aid and i.get("agent") == aid)]
        return None

    if name in ("PostToolUse", "PostToolUseFailure") and ev.get("tool_name") == "Agent":
        call = ev.get("tool_use_id")
        tr = ev.get("tool_response") if isinstance(ev.get("tool_response"), dict) else {}
        aid = tr.get("agentId")
        background = name == "PostToolUse" and (tr.get("isAsync") is True or str(tr.get("status", "")).startswith("async"))
        with Store(session, root) as st:
            if not background:
                st.items = [i for i in st.items if i.get("call") != call and not (aid and i.get("agent") == aid)]
            else:  # the answer names the sub agent of this call: make the tie exact, and take the real model
                mine = next((i for i in st.items if i.get("call") == call), None)
                other = next((i for i in st.items if aid and i.get("agent") == aid and i is not mine), None)
                if mine is not None and aid:
                    if other is not None:
                        other["agent"], other["transcript"] = mine.get("agent"), mine.get("transcript")
                    mine["agent"], mine["transcript"] = aid, agent_transcript(ev, aid)
                    if tr.get("resolvedModel"):
                        mine["model"] = tr["resolvedModel"]
                        mine["kind"] = kind_of(family(mine["model"]), bool(mine.get("helper")), limits(db)) or "hand"
    return None


# ---- the hook on a box: is it in the Claude settings, and put it there (the right panel's copy button) ----

def command() -> str:
    return f"{Path(sys.executable).as_posix()} -m agent_bridge.agentcap"


def _ours(settings: dict) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    for event, groups in (settings.get("hooks") or {}).items():
        for g in groups if isinstance(groups, list) else []:
            for h in (g.get("hooks") or []) if isinstance(g, dict) else []:
                if MARK in str(h.get("command", "")):
                    out.setdefault(event, []).append(str(h["command"]))
    return out


def box_state(settings: Path | None = None, db: Path | None = None) -> dict:
    """What the page shows for this box: is the hook on all its events, with which command, is the switch on."""
    path = settings or SETTINGS
    try:
        data = json.loads(path.read_text("utf-8")) if path.exists() else {}
        error = ""
    except Exception as e:
        data, error = {}, f"the settings file cannot be read: {type(e).__name__}"
    ours = _ours(data)
    want = command()
    events = [e for e, _ in EVENTS]
    missing = [e for e in events if want not in ours.get(e, [])]
    other = sorted({c for cs in ours.values() for c in cs if c != want})
    prefs = _prefs(db)
    lim = limits_of(prefs)
    return {"file": path.as_posix(), "command": want, "installed": not missing and not other, "missing": missing,
            "other": other, "on": prefs.get("subAgentCap") is not False, "maxHand": lim["hand"]["max"],
            "maxThink": lim["think"]["max"], "handModel": lim["hand"]["model"], "thinkModel": lim["think"]["model"],
            "helpers": lim["helpers"], "mainModels": lim["main"], "error": error}


def install(settings: Path | None = None, db: Path | None = None) -> dict:
    """Write the hook into this box's Claude settings: our five entries, in place of any older copy of the hook. Every
    other key and hook of the file stays as it is; the file before the change is kept beside it."""
    path = settings or SETTINGS
    data = json.loads(path.read_text("utf-8")) if path.exists() else {}
    if not isinstance(data, dict):
        raise ValueError("the settings file is not a JSON object")
    hooks = data.setdefault("hooks", {})
    for event in list(hooks):  # take out every older copy of the hook
        groups = []
        for g in hooks[event]:
            rest = [h for h in g.get("hooks") or [] if MARK not in str(h.get("command", ""))]
            if rest:
                groups.append({**g, "hooks": rest})
        if groups:
            hooks[event] = groups
        else:
            del hooks[event]
    for event, matcher in EVENTS:
        entry = {"hooks": [{"type": "command", "command": command(), "timeout": 10}]}
        hooks.setdefault(event, []).append({"matcher": matcher, **entry} if matcher else entry)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        path.with_name(path.name + ".before-agentcap").write_bytes(path.read_bytes())
    tmp = path.with_name(path.name + ".agentcap.tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", "utf-8")
    json.loads(tmp.read_text("utf-8"))  # read back before the swap
    os.replace(tmp, path)
    return box_state(path, db)


def hooks_answer(body: dict, settings: Path | None = None, db: Path | None = None) -> dict:
    """POST /hooks of the bridge: {action: "state"} or {action: "install", confirm: true}."""
    action = body.get("action", "state")
    if action == "state":
        return box_state(settings, db)
    if action == "install":
        if body.get("confirm") is not True:
            raise ValueError("confirm the copy on the page")
        return install(settings, db)
    raise ValueError("unknown action")


def main() -> int:
    try:
        event = json.loads(sys.stdin.buffer.read().decode("utf-8", "replace") or "{}")
        out = answer(event)
    except Exception:
        return 0  # a broken event never blocks
    if out:
        sys.stdout.write(json.dumps(out, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
