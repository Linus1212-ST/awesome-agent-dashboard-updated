"""Personal work (plan 320158045dcd43998eaf s5, the owner's words, 2026-12-14: "so how the session control of personal
work? and how a person can relate what his/her context link with what session? how to continue the work?"; picks: work
"Started from Personal" is personal; "I like option a" = Home card + thread; Home is "one list, needs-you first").

A start or a message the page sends with personal: true marks its run (commands/<id>), its session and every plan that
session opened with personal: true, the field the page's isPersonal reads. A message to a session already marked stays
personal with no flag (a continue stays personal).

The mark lives in its own record, personal/<session id> {sessionId, personal, done, runs, planIds, at}, because
sessions/<id> is rewritten whole by the sync from Claude Code's logs (sync.py); the sync puts personal: true back on each
marked session (marked_sessions). Move to Agent (action "personal", on: false) clears the mark everywhere; Done (done:
true) keeps the mark and moves the task to the done end of the Home list.
"""

from __future__ import annotations

from datetime import datetime, timezone


def now_iso() -> str:  # inbox.now_iso's form; inbox.py imports this module, so not imported from there
    return datetime.now(timezone.utc).isoformat(timespec="seconds")

COLL = "personal"


def record(store, sid: str) -> dict | None:
    return store.get(f"{COLL}/{sid}") if sid else None


def is_on(store, sid: str) -> bool:
    return bool((record(store, sid) or {}).get("personal"))


def wants(store, c: dict) -> bool:
    """A run is personal when the page sent it so, or when it goes to a session already marked."""
    return c.get("personal") is True or is_on(store, str(c.get("sessionId") or ""))


def _plans_of(store, sid: str) -> list[dict]:
    try:
        return store.where("plans", "sessionId", sid)
    except Exception:  # noqa: BLE001: a store with no plans never stops the mark
        return []


def mark(store, c: dict, sid: str = "") -> list[str]:
    """Marks the run, its session and the plans the session opened personal. Returns the paths written."""
    sid = sid or str(c.get("sessionId") or "")
    wrote = []
    if c.get("id") and store.update(f"commands/{c['id']}", {"personal": True}):
        wrote.append(f"commands/{c['id']}")
    if not sid:
        return wrote
    old = record(store, sid) or {}
    runs = list(old.get("runs") or [])
    if c.get("id") and c["id"] not in runs:
        runs.append(c["id"])
    plans = [p["id"] for p in _plans_of(store, sid) if p.get("id")]
    for pid in plans:
        if store.update(f"plans/{pid}", {"personal": True}):
            wrote.append(f"plans/{pid}")
    if c.get("planId") and c["planId"] not in plans and store.update(f"plans/{c['planId']}", {"personal": True}):
        plans.append(c["planId"])
        wrote.append(f"plans/{c['planId']}")
    store.put_many({f"{COLL}/{sid}": {**old, "id": sid, "sessionId": sid, "personal": True, "done": bool(old.get("done")),
                                      "runs": runs, "planIds": sorted(set(plans) | set(old.get("planIds") or [])),
                                      "at": old.get("at") or now_iso(), "updatedAt": now_iso()}})
    wrote.append(f"{COLL}/{sid}")
    if store.update(f"sessions/{sid}", {"personal": True}):
        wrote.append(f"sessions/{sid}")
    return wrote


def set_state(store, sid: str, on: bool | None = None, done: bool | None = None) -> dict:
    """The thread's Move to Agent (on=False: the mark goes from the session, its runs and its plans) and Done."""
    old = record(store, sid) or {"id": sid, "sessionId": sid, "runs": [], "planIds": []}
    new = {**old, "updatedAt": now_iso()}
    if done is not None:
        new["done"] = bool(done)
        new["doneAt"] = now_iso() if done else None
    if on is not None:
        new["personal"] = bool(on)
        if not on:
            new["movedAt"] = now_iso()
        runs = set(old.get("runs") or []) | {r["id"] for r in store.where("commands", "sessionId", sid) if r.get("id")}
        plans = set(old.get("planIds") or []) | {p["id"] for p in _plans_of(store, sid) if p.get("id")}
        for rid in runs:
            store.update(f"commands/{rid}", {"personal": bool(on)})
        for pid in plans:
            store.update(f"plans/{pid}", {"personal": bool(on)})
        store.update(f"sessions/{sid}", {"personal": bool(on)})
    store.put_many({f"{COLL}/{sid}": new})
    return new


def marked_sessions(store) -> set[str]:
    """The sessions the sync writes with personal: true."""
    try:
        return {str(d.get("sessionId") or d.get("id")) for d in store.where(COLL, "personal", True)}
    except Exception:  # noqa: BLE001: no store or no collection yet: nothing marked
        return set()
