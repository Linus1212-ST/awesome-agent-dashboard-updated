"""Runs whose turn ended while their agents still work (the owner, 2026-12-30: "on dashboard I don't see the sub-agents
working, thread or inside the main run, also the run is out of running list so how can I know what is going on if I'm
not read the results?"; his pick: "A. All 3 fixes").

A background subagent keeps working after the turn that started it sends its result: the run's row ends (done) and
leaves the running list, while the agent works on inside the session's claude process. This keeps, per box, the list of
those runs in agentsAtWork/<box>: each run with its agents at work now (n) and the fields a run row is drawn with. The
page puts them in the running list as "agents at work (n)" (fix 1) and shows them in the session's thread and on its
newest run (fix 2). A run leaves the list once its last agent at work ended, done or stopped (fix 3: an agent whose
session's process ended reads "stopped", subagents.py).

Read from the run's record and its agents' own logs (texts.Texts._agent_rows), never from a guess. A run joins when it
ends with an agent at work (runs.py _finish calls add); the list is read again every EVERY seconds; on start the list
saved before is read back, and the first time the runs that ended in the last SEED_HOURS with agents are looked at.
"""
from __future__ import annotations

import time
from datetime import datetime, timezone

COLL = "agentsAtWork"
EVERY = 20.0  # seconds between two reads of the listed runs
SEED_HOURS = 24  # the first start looks at the runs that ended this long ago with agents
KEEP_HOURS = 48  # a run is never listed longer than this after its end (an agent that never wrote an end)
FIELDS = ("action", "status", "machine", "sessionId", "cwd", "folder", "planId", "stepId", "createdAt", "startedAt",
          "endedAt", "headline", "workType", "subagents", "model")
TEXT_MAX = 300


def _age_h(at: str) -> float:
    try:
        return (datetime.now(timezone.utc) - datetime.fromisoformat(str(at).replace("Z", "+00:00"))).total_seconds() / 3600
    except (ValueError, TypeError):
        return 0.0


def row_of(c: dict, n: int) -> dict:
    """The fields of a run row the page draws, with n agents at work."""
    r = {k: c[k] for k in FIELDS if c.get(k) not in (None, "")}
    for k in ("prompt", "ownerText"):
        if c.get(k):
            r[k] = str(c[k])[:TEXT_MAX]
    r["id"], r["agentsAtWork"] = c["id"], n
    return r


class AgentsAtWork:
    def __init__(self, store, machine: str, texts, out_dir):
        self.store, self.machine, self.texts, self.out_dir = store, machine, texts, out_dir
        self.watch: set[str] = set()
        self.shown: dict[str, int] | None = None
        self.next = 0.0
        self.seeded = False

    def add(self, run_id: str) -> None:
        """A run ended with agents: look at it on the next read (runs.py _finish)."""
        self.watch.add(run_id)
        self.next = 0.0

    def _seed(self) -> None:
        self.seeded = True
        had = self.store.get(f"{COLL}/{self.machine}")
        if had is not None:  # the list saved before this start
            self.watch |= set((had.get("runs") or {}).keys())
            return
        for st in ("done", "failed", "stopped", "lost"):
            for c in self.store.where("commands", "status", st):
                if c.get("machine") == self.machine and c.get("subagents") and _age_h(c.get("endedAt") or "") < SEED_HOURS:
                    self.watch.add(c["id"])

    def work_of(self, run_id: str) -> int:
        """The run's agents at work now (subagents and reporters), read from its record and their logs."""
        path = self.out_dir / f"{run_id}.out"
        if not path.is_file():
            return 0
        from .subagents import has_agents

        out = path.read_text(encoding="utf-8", errors="replace")
        if not has_agents(out):
            return 0
        return sum(1 for a in self.texts._agent_rows(run_id, out) if a["state"] == "at work")

    def step(self, now: float | None = None) -> list[str]:
        now = time.time() if now is None else now
        if now < self.next:
            return []
        self.next = now + EVERY
        if not self.seeded:
            self._seed()
        rows, log = {}, []
        for rid in sorted(self.watch):
            c = self.store.get(f"commands/{rid}") or {}
            if not c or c.get("status") in ("new", "waiting", "running", "stopping"):
                continue  # still in its turn: the running list has it already; looked at again after its end
            if _age_h(c.get("endedAt") or "") > KEEP_HOURS:
                self.watch.discard(rid)
                continue
            try:
                n = self.work_of(rid)
            except Exception as e:  # noqa: BLE001: one bad record never stops the others
                log.append(f"{rid}: agents not read ({str(e)[:80]})")
                n = 0
            if n:
                rows[rid] = row_of({**c, "id": rid}, n)
            else:
                self.watch.discard(rid)
        now_shown = {k: v["agentsAtWork"] for k, v in rows.items()}
        if now_shown != self.shown:  # None on the first read: the list saved before is always written again
            for rid in set(self.shown or {}) - set(now_shown):
                log.append(f"{rid}: its agents ended, it leaves the running list")
            for rid in set(now_shown) - set(self.shown or {}):
                log.append(f"{rid}: ended with {now_shown[rid]} agent(s) at work, kept in the running list")
            self.store.put_many({f"{COLL}/{self.machine}": {"machine": self.machine, "at": datetime.now(timezone.utc).isoformat(),
                                                            "runs": rows}})
            self.shown = now_shown
        return log
