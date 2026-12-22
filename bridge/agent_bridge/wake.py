"""The wait between two rounds of watch ends early when a new command arrives (the owner, 2026-12-22, on the flow
rating's fix C: "do B C F fixes"). Measured on 30 days of runs before this: a start waited 4.8 s (middle) from the
press to the spawn, all of it the 5 s round (KB to spawn: 0 s).

The local database keeps a change log (localdb.py changes). During the wait this asks it every TICK seconds for what
changed; a changed command that is new, for this box and not acted on yet ends the wait, so the next round starts at
once. Everything else (a headline, a run's own writes) never ends it, so an idle bridge still does one round every
COMMAND_SECONDS. A database that does not answer falls back to the plain wait: the wake never stops the bridge.
"""

from __future__ import annotations

import time

TICK = 0.25  # seconds between two looks at the change log


class Wake:
    def __init__(self, store, mine, tick: float = TICK, sleep=time.sleep, clock=time.monotonic):
        """mine(command) -> bool: a command this bridge still has to act on (cli.py gives runs.wants)."""
        self.store, self.mine, self.tick, self.sleep, self.clock = store, mine, tick, sleep, clock
        self.seq: int | None = None  # the newest change this wake has looked at

    def _new(self) -> bool:
        """Looks at the changes since the last look; True when one of them is a command to act on now."""
        if self.seq is None:  # the first wait: the round before it read every command
            self.seq = self.store.seq()
            return False
        hit = False
        while True:
            last, rows = self.store.changes(self.seq)
            for r in rows:
                if not hit and r.get("coll") == "commands" and r.get("op") == "set":
                    doc = self.store.get(r["path"])
                    hit = bool(doc) and bool(self.mine(doc))
            if last == self.seq:
                return hit
            self.seq = last

    def wait(self, seconds: float) -> float:
        """Waits at most `seconds`; returns how long it waited. Ends early on a new command for this bridge."""
        began = self.clock()
        end = began + seconds
        while True:
            try:
                if self._new():
                    break
            except (Exception, SystemExit):  # the database does not answer: the plain wait, the round tries again
                self.sleep(max(0.0, end - self.clock()))
                break
            left = end - self.clock()
            if left <= 0:
                break
            self.sleep(min(self.tick, left))
        return self.clock() - began
