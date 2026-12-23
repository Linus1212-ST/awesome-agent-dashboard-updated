"""Projects: a layer above plans, each with its own KB (plan 54825b10; the owner, 2026-12-15: "tôi cần 1 lớp Project ở
trên plan, nhiều plan cùng thuộc về 1 project và project có KB riêng, còn KB của project có gì thì tôi quyết sau";
"plan hiện tại chia vào project kai, plan khi tạo sẽ phải chọn project nếu không thì vào project mặc định ở setting,
thêm trang quản lý project, tạo sẵn project kai default"; 2026-12-16 edge case 2: "plan moved to another project -> its
KB records follow to new project"; out of scope "Only KB content", so every old record moves into kai).

- projects/<id>: {id, name, createdAt, updatedAt}
- settings/projects: {defaultProject, costCap}: the default project and the cost cap of a big job (the owner,
  2026-12-16: "make 5$ as first cost cap, also show me where to config this setting"); the page's Settings group
  "Projects and jobs" writes it through an owner command.
- plans/<id>.project and records/<id>.project: the project each belongs to.

Reads run on the box that hosts the database (no page cap); another box reads through its data API.

Walls (the owner's pick "These 5", 2026-12-16): 1 every plan in exactly one project; 2 no project's KB records show
in another project. ensure() keeps wall 1 for the plans and records made before projects; of_plan() never returns ""
so every new plan and record gets one.
"""

from __future__ import annotations

import re
import time
from datetime import datetime, timedelta, timezone

KAI = "kai"
SETTINGS = "settings/projects"
COST_CAP = 5.0
OPS = ("create", "rename", "set_default", "delete", "move_plan", "set_cost_cap")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def settings(store) -> dict:
    s = store.get(SETTINGS) or {}
    return {"defaultProject": str(s.get("defaultProject") or KAI), "costCap": float(s.get("costCap") or COST_CAP)}


def default_project(store) -> str:
    return settings(store)["defaultProject"]


def cost_cap(store) -> float:
    return settings(store)["costCap"]


def get(store, pid: str) -> dict | None:
    return store.get(f"projects/{pid}") if pid else None


def all_projects(store) -> list[dict]:
    return sorted(({k: v for k, v in d.items() if k != "__id"} for d in store.find("projects", with_id=True)),
                  key=lambda p: (p.get("createdAt") or "", p.get("id") or ""))


def of_plan(store, plan_id: str) -> str:
    """The plan's project; a plan with none (or no plan) belongs to the default project."""
    plan = store.get(f"plans/{plan_id}") if plan_id else None
    return str((plan or {}).get("project") or "") or default_project(store)


def of_record(r: dict) -> str:
    """A record's project. ensure() gives every old record one; a record still without one counts as kai, where every
    old record goes (never the current default, which may change)."""
    return str(r.get("project") or "") or KAI


def ensure(store) -> dict:
    """Project kai exists and a default is set; every plan and every record without a project goes into kai. Safe to
    run again: it only fills what is missing. Returns the counts it changed."""
    at = _now()
    made = 0
    if not get(store, KAI):
        store.put_many({f"projects/{KAI}": {"id": KAI, "name": KAI, "createdAt": at, "updatedAt": at}})
        made = 1
    s = store.get(SETTINGS) or {}
    if not s.get("defaultProject") or not get(store, s.get("defaultProject")):
        store.put_many({SETTINGS: {**s, "defaultProject": KAI, "costCap": float(s.get("costCap") or COST_CAP), "updatedAt": at}})
    plans = [p for p in store.find("plans", with_id=True) if not p.get("project")]
    for p in plans:
        store.update(f"plans/{p['__id']}", {"project": KAI})
    recs = [r for r in store.find("records", with_id=True) if not r.get("project")]
    for r in recs:
        store.update(f"records/{r['__id']}", {"project": KAI})
    return {"projectMade": made, "plans": len(plans), "records": len(recs)}


def _name(name: str) -> str:
    name = " ".join(str(name or "").split())
    if not name:
        raise ValueError("A project needs a name.")
    if len(name) > 80:
        raise ValueError("A project name is at most 80 characters.")
    return name


def _id_for(store, name: str) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:40] or "project"
    pid, n = base, 2
    while get(store, pid):
        pid, n = f"{base}-{n}", n + 1
    return pid


def create(store, name: str) -> str:
    name = _name(name)
    if any(p.get("name", "").lower() == name.lower() for p in all_projects(store)):
        raise ValueError(f"A project named {name!r} exists already.")
    pid, at = _id_for(store, name), _now()
    store.put_many({f"projects/{pid}": {"id": pid, "name": name, "createdAt": at, "updatedAt": at}})
    return pid


def _must(store, pid: str) -> dict:
    p = get(store, pid)
    if not p:
        raise ValueError(f"No project {pid!r}.")
    return p


def rename(store, pid: str, name: str) -> None:
    """Edge case 1: a rename keeps the project's id, so its plans and records stay with it."""
    _must(store, pid)
    name = _name(name)
    if any(p.get("name", "").lower() == name.lower() and p["id"] != pid for p in all_projects(store)):
        raise ValueError(f"A project named {name!r} exists already.")
    store.update(f"projects/{pid}", {"name": name, "updatedAt": _now()})


def set_default(store, pid: str) -> None:
    _must(store, pid)
    store.put_many({SETTINGS: {**(store.get(SETTINGS) or {}), "defaultProject": pid, "updatedAt": _now()}})


def set_cost_cap(store, dollars) -> None:
    try:
        v = float(dollars)
    except (TypeError, ValueError):
        raise ValueError("The cost cap is a number of dollars.") from None
    if not (0 < v <= 1000):
        raise ValueError("The cost cap is more than $0 and at most $1000.")
    store.put_many({SETTINGS: {**(store.get(SETTINGS) or {}), "costCap": round(v, 2), "updatedAt": _now()}})


def plans_of(store, pid: str) -> list[dict]:
    return [p for p in store.where("plans", "project", pid)]


def records_of(store, pid: str) -> list[dict]:
    return [r for r in store.where("records", "project", pid)]


def delete(store, pid: str) -> None:
    """Edge cases 1 and 3: the default project is never deleted; a project with plans is not either (move them first);
    an empty one is. Records of it with no plan go to the default project."""
    _must(store, pid)
    if pid == default_project(store):
        raise ValueError(f"Project {pid!r} is the default: set another default first.")
    if plans_of(store, pid):
        raise ValueError(f"Project {pid!r} still has {len(plans_of(store, pid))} plans: move them first.")
    to = default_project(store)
    for r in records_of(store, pid):
        store.update(f"records/{r['id']}", {"project": to})
    store.delete(f"projects/{pid}")


def move_plan(store, plan_id: str, to: str) -> int:
    """Edge case 2 (the owner, 2026-12-16): the plan moves and its KB records follow it. Returns the records moved."""
    _must(store, to)
    plan = store.get(f"plans/{plan_id}")
    if not plan:
        raise ValueError(f"No plan {plan_id!r}.")
    store.update(f"plans/{plan_id}", {"project": to, "updatedAt": _now()})
    moved = 0
    for r in store.where("records", "plan", plan_id):
        if r.get("project") != to:
            store.update(f"records/{r['id']}", {"project": to})
            moved += 1
    return moved


def counts(store) -> dict:
    """{project id: {"plans": n, "records": n}} for the page."""
    out = {p["id"]: {"plans": 0, "records": 0} for p in all_projects(store)}
    for p in store.find("plans"):
        k = str(p.get("project") or KAI)
        out.setdefault(k, {"plans": 0, "records": 0})["plans"] += 1
    for r in store.find("records"):
        k = of_record(r)
        out.setdefault(k, {"plans": 0, "records": 0})["records"] += 1
    return out


def owner(store, op: str, project: str = "", name: str = "", plan: str = "", value=None) -> str:
    """The owner's moves from the Projects page and Settings (a command the bridge runs itself, no Claude run)."""
    if op not in OPS:
        raise ValueError(f"no project action {op!r}; the actions are {', '.join(OPS)}")
    if op == "create":
        return f"project {create(store, name)} made"
    if op == "rename":
        rename(store, project, name)
        return f"project {project} renamed to {name}"
    if op == "set_default":
        set_default(store, project)
        return f"default project is {project}"
    if op == "delete":
        delete(store, project)
        return f"project {project} deleted"
    if op == "move_plan":
        n = move_plan(store, plan, project)
        return f"plan {plan} moved to {project} with {n} records"
    set_cost_cap(store, value)
    return f"cost cap is ${cost_cap(store):.2f}"


# -- What runs in each project (the owner, 2026-12-22, on the flow rating's fix B: "do B C F fixes") ------------------
# The Projects page showed plans and KB counts only: no sessions, no live runs, no cost. The bridge counts them once
# for the page (projectStats/now), so the page reads one small record instead of every run.

STATS = "projectStats/now"
STATS_DAYS = 30  # the runs counted: the last 30 days, and every run going or held now
STATS_TOP = 5    # sessions listed per project: the ones at work first, then the newest
RUNS = ("start", "message")  # the commands that are a run of a session


def _blank() -> dict:
    return {"sessions": 0, "runs": 0, "costUsd": 0.0, "running": 0, "held": 0, "lastAt": "", "top": []}


def stats(store, now: datetime | None = None) -> dict:
    """{"at", "days", "projects": {project id: counts}, "free": counts, "linked": {session id: project id}}. A run's project: its plan's project, else
    the project its start named (Start here), else the project its session last worked for; a run with none of these
    is free. counts: sessions, runs and costUsd of the last STATS_DAYS days, running (running or stopping now) and
    held (new, waiting or paused now), lastAt, and top: the STATS_TOP sessions, the ones at work first."""
    from .titles import work_title

    now = now or datetime.now(timezone.utc)
    since = (now - timedelta(days=STATS_DAYS)).isoformat(timespec="seconds")[:19]
    ids = {p["id"] for p in all_projects(store)}
    fallback = default_project(store)
    plan_of: dict[str, str] = {}
    by_session: dict[str, str] = {}
    for p in store.find("plans", with_id=True):
        pj = str(p.get("project") or "")
        plan_of[str(p.get("id") or p["__id"])] = pj if pj in ids else fallback
        if p.get("sessionId"):
            by_session[str(p["sessionId"])] = plan_of[str(p.get("id") or p["__id"])]
    rows = sorted((c for c in store.find("commands") if c.get("action") in RUNS), key=lambda c: str(c.get("createdAt") or "")[:19])

    def own(c: dict) -> str:
        if c.get("planId") and str(c["planId"]) in plan_of:
            return plan_of[str(c["planId"])]
        pj = str(c.get("project") or "")
        return pj if pj in ids else ""

    for c in rows:  # oldest first: the project a session worked for last wins
        if own(c) and c.get("sessionId"):
            by_session[str(c["sessionId"])] = own(c)
    out: dict[str, dict] = {}
    sess: dict[tuple[str, str], dict] = {}
    for c in rows:
        at, status = str(c.get("createdAt") or "")[:19], c.get("status")
        running, held = status in ("running", "stopping"), status in ("new", "waiting", "paused")
        if at < since and not running and not held:
            continue
        sid = str(c.get("sessionId") or "")
        pj = own(c) or by_session.get(sid, "")
        cost = float(c.get("costUsd") or 0)
        for g in (out.setdefault(pj, _blank()), sess.setdefault((pj, sid), {"id": sid, **_blank()}) if sid else None):
            if g is not None:
                g["runs"] += 1
                g["costUsd"] += cost
                g["running"] += int(running)
                g["held"] += int(held)
                g["lastAt"] = max(g["lastAt"], at)
    for (pj, _sid) in sess:
        out[pj]["sessions"] += 1
    for pj, g in out.items():
        mine = sorted((s for (k, _), s in sess.items() if k == pj), key=lambda s: (s["running"] + s["held"] > 0, s["lastAt"]), reverse=True)
        for s in mine[:STATS_TOP]:
            row = store.get(f"sessions/{s['id']}") or {}
            title = str(row.get("title") or "").strip() or str(row.get("firstPrompt") or "").strip().split("\n")[0]
            title = work_title(title) or title  # an older title still carries a handoff wrapper (titles.py)
            g["top"].append({"id": s["id"], "title": title[:160], "runs": s["runs"], "costUsd": round(s["costUsd"], 2),
                             "running": s["running"], "held": s["held"], "lastAt": s["lastAt"]})
        g["costUsd"] = round(g["costUsd"], 2)
    return {"at": now.isoformat(timespec="seconds"), "days": STATS_DAYS,
            "projects": {pid: out.get(pid) or _blank() for pid in sorted(ids)}, "free": out.get("") or _blank(),
            # every session that ever worked for a project, of any age: a session not in it is free, and the page
            # marks it "no project" (the owner, 2026-12-22: "A. Keep the group, add a link on each free session")
            "linked": dict(sorted(by_session.items()))}


def publish_stats(store, state: dict, every: float = 10.0, clock=time.time) -> bool:
    """Writes projectStats/now when a command changed since the last count, at most once every `every` seconds, and
    only when a number changed. state: the caller's dict, kept between rounds. True when it wrote."""
    seq = store.seq("commands")
    if seq == state.get("seq") or clock() - state.get("at", 0.0) < every:
        return False
    s = stats(store)
    state.update(seq=seq, at=clock())
    body = {k: v for k, v in s.items() if k != "at"}
    if body == state.get("body"):
        return False
    state["body"] = body
    store.put_many({STATS: s})
    return True


# -- The project map of a free session (the owner, 2026-12-22, review a35f6191, auto discovery) ------------------------
# "this idea is for the free session I create to act as an orchestrator, this is for the future when I need to do Q&A
# or act as the reporter first, for the real work on the project must stay inside the project."; the pick "A. Project
# map at start + ask on demand, with your pick as override (ways 1 + 2)". Way 1: a free session gets one line per
# project at its start and reads a project's KB only when it asks (record_query(project=...)), read-only. A session
# that works for a project never gets the map and never reads another project's KB (wall 2 stays for project work).

MAP_HEAD = ("Projects you can ask (read-only). Real work on a project stays inside that project.\n"
            "To read a project's knowledge base: record_query(project=\"<id>\", about=\"<your question>\").")


def is_free(store, command: dict | None = None, session_id: str = "") -> bool:
    """True for a free session: its run names no plan and no project, it holds no plan, and no earlier run of it
    worked for a plan or a project (the same rule as stats() "linked", read for one session)."""
    c = command or {}
    if c.get("planId") or (c.get("project") and get(store, str(c["project"]))):
        return False
    if not session_id or session_id == "unknown":
        return True
    if store.where("plans", "sessionId", session_id):
        return False
    ids = {p["id"] for p in all_projects(store)}
    return not any(r.get("planId") or str(r.get("project") or "") in ids
                   for r in store.where("commands", "sessionId", session_id) if r.get("action") in RUNS)


PICKED = "picked by the owner"  # way 2: the projects the owner pressed at the start (Ask projects, /r #project)
PICKED_K = 3                    # records of each picked project that go with the first message


def picked_of(store, command: dict | None) -> list[str]:
    """The projects the owner picked at this start (askProjects on the command), the ones that exist, in his order."""
    ids = {p["id"] for p in all_projects(store)}
    out: list[str] = []
    for x in (command or {}).get("askProjects") or []:
        if str(x) in ids and str(x) not in out:
            out.append(str(x))
    return out


def picked_records(store, picked: list[str], text: str, embed=None) -> tuple[str, list[str]]:
    """(the block, the record ids): the PICKED_K records of each picked project that match the message best, read-only
    (the owner, 2026-12-22, review a35f6191 v5: "A. Chips in the Start box + #project in /r")."""
    from .records import TYPES, Records, query_of

    lines, ids = [], []
    for pid in picked:
        rec = Records(store, by="bridge", project=pid) if embed is None else Records(store, embed, by="bridge", project=pid)
        for r in rec.search(query_of(text), "", PICKED_K)["results"]:
            ids.append(r["id"])
            lines.append(f"- [{pid}] {r['id']} [{TYPES[r['type']]}] {' '.join(str(r.get('text') or '').split())[:300]}")
    if not lines:
        return "", []
    return "Records of the projects the owner picked for this session (read-only; ask for more with record_query(project=...)):\n" + "\n".join(lines), ids


def project_map(store, picked: list[str] | None = None) -> str:
    """One line per project: id, name, open plans and the newest one, KB records, last work. The projects the owner
    picked come first, marked; the rest by name."""
    st = (store.get(STATS) or stats(store)).get("projects") or {}
    plans, n = list(store.find("plans")), counts(store)
    fallback = default_project(store)
    lines = [MAP_HEAD]
    picked = picked or []
    for p in sorted(all_projects(store), key=lambda p: (picked.index(p["id"]) if p["id"] in picked else len(picked), str(p.get("name") or "").lower())):
        pid = p["id"]
        open_ = sorted((q for q in plans if (str(q.get("project") or "") or fallback) == pid and q.get("status") == "open"),
                       key=lambda q: str(q.get("updatedAt") or ""), reverse=True)
        g = st.get(pid) or _blank()
        last = " ".join(str(g["top"][0].get("title") or "").split())[:70] if g.get("top") else ""
        lines.append(f"- {pid}: {p.get('name') or pid}" + (f" ({PICKED})" if pid in picked else "") + f" | {len(open_)} open plans"
                     + (f", newest: {' '.join(str(open_[0].get('title') or '').split())[:60]}" if open_ else "")
                     + f" | {n.get(pid, {}).get('records', 0)} KB records"
                     + (f" | last work {str(g.get('lastAt') or '')[:10]}: {last}" if last else ""))
    return "\n".join(lines)


REFUSED = ("Refused: this session works for a plan or a project, and real work on a project stays inside that project "
           "(no project's KB records show in another project). Only a free session reads other projects.")


def reader_for(store, project: str, command: dict | None, session_id: str):
    """What record_query(project=...) reads with: a Records reader of the asked project for a free session (reads
    only: record_add and record_edit never take it); the refusal as text for a session that works for a plan or a
    project (wall 2); the project map for "?" or an id that is no project."""
    from .records import Records

    if not is_free(store, command, session_id):
        return REFUSED
    if not get(store, project):
        return ("" if project == "?" else f"No project {project!r}.\n") + project_map(store)
    return Records(store, by=session_id, project=project)
