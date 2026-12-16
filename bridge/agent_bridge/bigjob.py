"""Big jobs: a manager session splits a big job into parts and gives each part to a fresh session (plan 54825b10 s5;
the owner, 2026-12-15: "với những việc lớn thì có cơ chế chạy the lô (batching), 1 sesion làm quản lý chia việc ra
thành nhiều phần nhỏ rồi giao mỗi phần cho 1 sesion mới, làm xong thì ghi bàn giao lại cho sesion sau"; "session quản
lý được tự làm việc nếu task nhỏ không quá 50% context limit."; "chạy song song nếu không đụng file và đụng việc của
nhau"; 2026-12-16: "make 5$ as first cost cap").

bigJobs/<id>: {id, title, planId, project, machine, folder, manager (session id), cap, state, parts, order, costUsd,
asks, log}. state: on | asks (stopped, waiting for the owner: the cost cap, or a part failed twice) | done | stopped.
A part: {id, title, does, check, files, estimatePct, mode ("self" | "fresh"), heavy, needs, state (waiting | running |
done | failed | asks), runs (command ids), tries, handoff (path), costUsd, peakContext, startedAt, endedAt}.

Walls (the owner's pick "These 5", 2026-12-16), held here:
  3 the manager never does a part over 50% of the context limit itself: a self part needs estimatePct <= 50, and a
    self part whose manager is over 50% now is refused (it goes to a fresh session);
  4 no two parallel parts touch the same file or the same work: a part starts only when its files (paths or work
    names) share none with a part running now; each fresh part runs with the write guard (sideguard.py) on the files
    the parts running beside it wrote;
  5 one heavy job at a time: a heavy part runs alone.
Edge cases (the owner's pick "These 8"): 4 a self part that reaches 50% hands the rest to a fresh part (part_handoff
rest=); 5 a write to a file a running part wrote is refused by the guard and the part waits (BESIDE-WAIT); 6 a part
run that fails is run again once, then the job asks; 7 a handoff missing or empty fails the part; 8 after a bridge
restart, tick() reads the parts' runs from the store and goes on.
Cost cap: settings/projects.costCap (Settings, "Projects and jobs"), changed per job; the sum of the parts' run costs
at or over it stops the job (state asks), and the manager asks the owner.
"""

from __future__ import annotations

import json
import os
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path

from . import handoffs, projects

SELF_MAX_PCT = 50
CONTEXT_LIMIT = 1_000_000  # tokens; settings/projects.contextLimit overrides
TRIES = 2  # a part run that fails runs once more (edge case 6)
ID = re.compile(r"^[A-Za-z0-9_-]{1,40}$")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def jobs_dir() -> Path:
    from .config import data_dir
    return data_dir() / "bigjobs"


def context_limit(store) -> int:
    return int((store.get(projects.SETTINGS) or {}).get("contextLimit") or CONTEXT_LIMIT)


def norm_key(f: str) -> str:
    f = str(f).strip().strip("'\"")
    return os.path.normcase(os.path.normpath(f)) if re.match(r"^([A-Za-z]:[\\/]|/)", f) else f.lower()


ROLES = ("PO", "Leader", "Dev", "DBA", "QA")


def _clean_part(p: dict, ids: set[str]) -> dict:
    pid = str(p.get("id") or "").strip()
    if not ID.match(pid):
        raise ValueError(f"part id {pid!r}: 1 to 40 letters, digits, - or _")
    if pid in ids:
        raise ValueError(f"part id {pid} is named twice")
    files = [str(f).strip() for f in p.get("files") or [] if str(f).strip()]
    if not files:
        raise ValueError(f"part {pid}: name the files (or work names) it touches, so parallel parts never share one")
    try:
        est = float(p.get("estimatePct"))
    except (TypeError, ValueError):
        raise ValueError(f"part {pid}: estimatePct, the share of the context limit it needs (0 to 100)") from None
    if not 0 <= est <= 100:
        raise ValueError(f"part {pid}: estimatePct is 0 to 100")
    mode = str(p.get("mode") or "fresh")
    if mode not in ("self", "fresh"):
        raise ValueError(f"part {pid}: mode is self or fresh")
    if mode == "self" and est > SELF_MAX_PCT:  # wall 3
        raise ValueError(f"part {pid}: a self part needs at most {SELF_MAX_PCT}% of the context limit (estimate {est:g}%); "
                         "give it mode fresh")
    does = str(p.get("does") or "").strip()
    if not does:
        raise ValueError(f"part {pid}: does, what the part does")
    # the role the manager gives this part's session (the owner, 2026-12-16: "each session divided by the lead session will
    # have its role"; roles "PO", "Dev", "DBA", "QA", "Leader"); the Office floor shows it
    role = str(p.get("role") or "").strip()
    if role and role not in ROLES:
        raise ValueError(f"part {pid}: role is one of {', '.join(ROLES)}")
    return {"id": pid, **({"role": role} if role else {}), "title": str(p.get("title") or pid).strip()[:200], "does": does, "check": str(p.get("check") or "").strip(),
            "files": files, "estimatePct": est, "mode": mode, "heavy": bool(p.get("heavy")),
            "needs": [str(n) for n in p.get("needs") or []], "state": "waiting", "runs": [], "tries": 0, "handoff": "",
            "costUsd": 0.0, "peakContext": None, "startedAt": "", "endedAt": ""}


def create(store, *, manager: str, plan_id: str, folder: str, machine: str, title: str, parts: list[dict],
           cap: float | None = None) -> str:
    if not parts:
        raise ValueError("A big job needs its parts.")
    clean, ids = [], set()
    for p in parts:
        c = _clean_part(p, ids)
        ids.add(c["id"])
        clean.append(c)
    for c in clean:
        bad = [n for n in c["needs"] if n not in ids or n == c["id"]]
        if bad:
            raise ValueError(f"part {c['id']} needs {', '.join(bad)}: not a part of this job")
    cap = projects.cost_cap(store) if cap is None else float(cap)
    if cap <= 0:
        raise ValueError("The cost cap is more than $0.")
    jid = uuid.uuid4().hex[:16]
    at = _now()
    store.put_many({f"bigJobs/{jid}": {
        "id": jid, "title": str(title or "Big job").strip()[:200], "planId": plan_id,
        "project": projects.of_plan(store, plan_id), "machine": machine, "folder": folder, "manager": manager,
        "cap": round(cap, 2), "state": "on", "parts": {c["id"]: c for c in clean}, "order": [c["id"] for c in clean],
        "costUsd": 0.0, "asks": "", "log": [f"{at} made, {len(clean)} parts, cap ${cap:.2f}"], "createdAt": at, "updatedAt": at}})
    return jid


def get(store, jid: str) -> dict:
    j = store.get(f"bigJobs/{jid}")
    if not j:
        raise ValueError(f"No big job {jid}.")
    return j


def _save(store, j: dict, line: str = "") -> None:
    if line:
        j["log"] = (j.get("log") or [])[-199:] + [f"{_now()} {line}"]
    j["updatedAt"] = _now()
    store.put_many({f"bigJobs/{j['id']}": j})


def running(j: dict) -> list[dict]:
    return [p for p in j["parts"].values() if p["state"] == "running"]


def ready(j: dict) -> list[dict]:
    done = {p["id"] for p in j["parts"].values() if p["state"] == "done"}
    return [j["parts"][i] for i in j["order"] if j["parts"][i]["state"] == "waiting" and set(j["parts"][i]["needs"]) <= done]


def clash(part: dict, going: list[dict]) -> str:
    """Why part cannot start beside the parts going now ("" when it can): wall 4, a shared file or work; wall 5, a
    heavy part runs alone."""
    if going and (part["heavy"] or any(g["heavy"] for g in going)):
        return "a heavy part runs alone"
    mine = {norm_key(f) for f in part["files"]}
    for g in going:
        both = mine & {norm_key(f) for f in g["files"]}
        if both:
            return f"shares {sorted(both)[0]} with part {g['id']}"
    return ""


def cost(store, j: dict) -> float:
    total = 0.0
    for p in j["parts"].values():
        pc = 0.0
        for cid in p["runs"]:
            pc += float((store.get(f"commands/{cid}") or {}).get("costUsd") or 0)
        p["costUsd"] = round(pc, 4)
        total += pc
    j["costUsd"] = round(total, 4)
    return total


def _handoff_path(j: dict, pid: str) -> Path:
    return jobs_dir() / j["id"] / f"{pid}.md"


def part_prompt(j: dict, p: dict) -> str:
    needs = [f"- {n}: {j['parts'][n]['handoff']}" for n in p["needs"] if j["parts"][n].get("handoff")]
    return "\n".join([
        f"You do one part of a big job (big job {j['id']}, \"{j['title']}\"; plan {j.get('planId') or 'none'}).",
        f"Part {p['id']}: {p['title']}", "", "What it does:", p["does"], "",
        "Its check:", p["check"] or "(none given)", "",
        "Files and work it may touch (only these; a file a part beside you wrote is refused by the write guard: then reply "
        "with the line `BESIDE-WAIT: <part id>` and stop):", *[f"- {f}" for f in p["files"]], "",
        *(["Read the handoffs of the parts it needs first:", *needs, ""] if needs else []),
        f"When done, call the inbox tool part_handoff(job=\"{j['id']}\", part=\"{p['id']}\", ...) with the owner's words "
        "you were given, your decisions, the files you touched, open asks and the next step. A part with no handoff, or "
        "an empty one, counts as failed.",
    ])


def start_fresh(store, j: dict, p: dict, guard_settings: str = "") -> str:
    """The part's fresh session: a start command the bridge runs (runs.py _start)."""
    cid = uuid.uuid4().hex[:20]
    store.put_many({f"commands/{cid}": {
        "id": cid, "action": "start", "machine": j["machine"], "folder": j["folder"], "prompt": part_prompt(j, p),
        "planId": j.get("planId") or "", "bigJob": j["id"], "part": p["id"], "status": "new", "createdAt": _now(),
        **({"role": p["role"]} if p.get("role") else {}),
        **({"besideSettings": guard_settings} if guard_settings else {})}})
    p.update(state="running", startedAt=_now(), tries=p["tries"] + 1)
    p["runs"].append(cid)
    return cid


def step(store, jid: str, manager_context: int = 0, guard=None) -> dict:
    """The manager's job_next: stop at the cost cap; start every fresh part that may start now; name the self parts
    the manager may do now. guard(job, part, going) -> settings path of the write guard (runs.py), or None."""
    j = get(store, jid)
    if j["state"] in ("done", "stopped"):
        return {"state": j["state"], "started": [], "self": [], "waits": [], "costUsd": j["costUsd"], "cap": j["cap"]}
    spent = cost(store, j)
    if spent >= j["cap"]:
        j.update(state="asks", asks=f"cost cap: ${spent:.2f} of ${j['cap']:.2f} spent")
        _save(store, j, j["asks"])
        return {"state": "asks", "asks": j["asks"], "started": [], "self": [], "waits": [], "costUsd": spent, "cap": j["cap"]}
    if j["state"] == "asks":
        return {"state": "asks", "asks": j["asks"], "started": [], "self": [], "waits": [], "costUsd": spent, "cap": j["cap"]}
    limit = context_limit(store)
    started, selfs, waits = [], [], []
    for p in ready(j):
        why = clash(p, running(j))
        if why:
            waits.append({"part": p["id"], "why": why})
            continue
        if p["mode"] == "self":
            if manager_context > limit * SELF_MAX_PCT / 100:  # wall 3 / edge case 4: over 50% now, a fresh session does it
                p["mode"] = "fresh"
            else:
                p.update(state="running", startedAt=_now(), by="self", contextAtStart=manager_context)
                selfs.append(p["id"])
                continue
        going = running(j)
        start_fresh(store, j, p, guard(j, p, going) if guard and going else "")
        started.append(p["id"])
    if all(p["state"] == "done" for p in j["parts"].values()):
        j["state"] = "done"
    _save(store, j, (f"started {', '.join(started)}" if started else "") + (f"; self {', '.join(selfs)}" if selfs else ""))
    return {"state": j["state"], "started": started, "self": selfs, "waits": waits, "costUsd": spent, "cap": j["cap"],
            "contextPct": round(100 * manager_context / limit, 1) if manager_context else None}


def handoff(store, jid: str, pid: str, *, owner_words="", decisions="", files="", open_asks="", next_step="", rest: str = "",
            manager_context: int | None = None) -> dict:
    """A part's handoff in the one format (handoffs.py). Empty: the part fails (edge case 7). rest: a self part that
    reached 50% hands what is left to a new fresh part (edge case 4)."""
    j = get(store, jid)
    p = j["parts"].get(pid)
    if not p:
        raise ValueError(f"Big job {jid} has no part {pid}.")
    if p["state"] != "running":
        raise ValueError(f"Part {pid} is {p['state']}, not running.")
    path = handoffs.write(_handoff_path(j, pid), f"Handoff of part {pid}: {p['title']} (big job {jid})",
                          owner_words=owner_words, decisions=decisions, files=files, open_asks=open_asks, next_step=next_step)
    h = handoffs.read(path)
    p["handoff"] = str(path)
    if p.get("by") == "self" and manager_context is not None:
        p["peakContext"] = manager_context
    if handoffs.empty(h):
        p.update(state="failed", endedAt=_now(), why="empty handoff")
        _save(store, j, f"part {pid} failed: empty handoff")
        return {"part": pid, "state": "failed", "handoff": str(path), "why": "empty handoff: decisions, files and next step are all empty"}
    p.update(state="done", endedAt=_now())
    line = f"part {pid} done"
    if rest.strip():
        nid = f"{pid}-rest"
        n = 2
        while nid in j["parts"]:
            nid, n = f"{pid}-rest{n}", n + 1
        j["parts"][nid] = {**_clean_part({"id": nid, "title": f"{p['title']} (rest)", "does": rest.strip(), "check": p["check"],
                                          "files": p["files"], "estimatePct": p["estimatePct"], "mode": "fresh",
                                          "heavy": p["heavy"], "needs": [pid]}, set(j["parts"]))}
        j["order"].insert(j["order"].index(pid) + 1, nid)
        line += f", rest goes to fresh part {nid}"
    if all(q["state"] == "done" for q in j["parts"].values()):
        j["state"] = "done"
    _save(store, j, line)
    return {"part": pid, "state": "done", "handoff": str(path), "job": j["state"]}


def tick(store, jid: str, guard=None) -> list[str]:
    """The bridge's round for one job (edge cases 6, 7, 8): a part run that ended with no handoff fails; a failed run
    is run once more; a second fail makes the job ask. Reads only the store, so a restarted bridge goes on."""
    j = get(store, jid)
    if j["state"] != "on":
        return []
    out = []
    for p in list(j["parts"].values()):
        if p["state"] != "running" or p.get("by") == "self" or not p["runs"]:
            continue
        c = store.get(f"commands/{p['runs'][-1]}") or {}
        st = c.get("status")
        if st not in ("done", "failed", "stopped", "lost"):
            continue
        p = j["parts"][p["id"]]  # part_handoff may have changed it
        if p["state"] != "running":
            continue
        if st == "done" and p.get("handoff") and not handoffs.empty(handoffs.read(p["handoff"])):
            p.update(state="done", endedAt=_now())
            continue
        why = "no handoff" if st == "done" else f"run {st}" + (f": {str(c.get('error'))[:120]}" if c.get("error") else "")
        if p["tries"] < TRIES:
            p["state"] = "waiting"
            going = running(j)
            if clash(p, going):
                out.append(f"part {p['id']} {why}, waits to run again")
                continue
            start_fresh(store, j, p, guard(j, p, going) if guard and going else "")
            out.append(f"part {p['id']} {why}, run again")
        else:
            p.update(state="asks", endedAt=_now(), why=why)
            j.update(state="asks", asks=f"part {p['id']} failed twice ({why})")
            out.append(j["asks"])
    cost(store, j)
    if j["state"] == "on" and j["costUsd"] >= j["cap"]:
        j.update(state="asks", asks=f"cost cap: ${j['costUsd']:.2f} of ${j['cap']:.2f} spent")
        out.append(j["asks"])
    if j["state"] == "on" and all(p["state"] == "done" for p in j["parts"].values()):
        j["state"] = "done"
        out.append("done")
    _save(store, j, "; ".join(out))
    return out


def owner_go_on(store, jid: str, cap: float | None, words: str) -> str:
    """After the owner's answer: a new cap (or the same) and the job goes on; failed parts wait to run again."""
    j = get(store, jid)
    if cap is not None:
        if float(cap) <= 0:
            raise ValueError("The cost cap is more than $0.")
        j["cap"] = round(float(cap), 2)
    for p in j["parts"].values():
        if p["state"] in ("asks", "failed"):
            p.update(state="waiting", tries=0)
    j.update(state="on", asks="")
    _save(store, j, f"goes on, cap ${j['cap']:.2f}; the owner: {' '.join(str(words).split())[:300]}")
    return f"job {jid} goes on, cap ${j['cap']:.2f}"


def stop(store, jid: str, words: str) -> str:
    j = get(store, jid)
    j["state"] = "stopped"
    _save(store, j, f"stopped; the owner: {' '.join(str(words).split())[:300]}")
    return f"job {jid} stopped"


def summary(j: dict) -> dict:
    return {k: j[k] for k in ("id", "title", "state", "asks", "cap", "costUsd", "planId", "project")} | {
        "parts": [{k: j["parts"][i].get(k) for k in ("id", "title", "mode", "state", "files", "estimatePct", "heavy", "needs",
                                                       "tries", "handoff", "costUsd", "peakContext", "why")} for i in j["order"]],
        "log": (j.get("log") or [])[-10:]}


def dumps(x) -> str:
    return json.dumps(x, ensure_ascii=False)
