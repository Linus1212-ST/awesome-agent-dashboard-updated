"""The one retry after a lost inbox server waits until this box starts Python fast again (the owner, 2026-12-22, on the
flow rating's fix F: "do B C F fixes"; the retry itself is the owner's pick of 2026-11-30: "Start log and one retry").

Measured on inbox-start.log, 1,391 server starts from 2026-11-30 to 2026-12-22: ready in 1.7 s (middle), 3.3 s for 90%.
The runs that ended with "inbox_approve ... not found" started their server in 14.6 s, 22.9 s and never (over 26 s):
the box was loaded, Python itself took 7 to 15 s to begin, and the run reached its first permission check first. The
retry was sent in the same second, into the same load: 2 of 3 retries ended the same way.

So the retry first measures a start itself: one small Python process that loads the MCP code, as the inbox server
does. Under CALM_MS it goes. Over it, it waits (waitReason "server") and measures again every EVERY seconds; after
LIMIT seconds it goes anyway and fails as any run does. The measure runs on its own thread: it never holds the round.
"""

from __future__ import annotations

import os
import subprocess
import sys
import threading
import time

CALM_MS = 5000   # a start under this is calm: 96.5% of the measured starts (1,340 of 1,388) are ready under 5 s
EVERY = 20       # seconds between two measures while the box is loaded
LIMIT = 600      # seconds a retry waits at most; then it goes anyway
PROBE_LIMIT = 60 # seconds one measure may take; a longer one counts as PROBE_LIMIT


def probe_ms() -> int:
    """How long this box takes now to start Python and load the MCP code (what the inbox server does first)."""
    extra = {"creationflags": subprocess.CREATE_NO_WINDOW} if os.name == "nt" else {}
    began = time.monotonic()
    try:
        subprocess.run([sys.executable, "-c", "import mcp.server"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL, timeout=PROBE_LIMIT, **extra)
    except (subprocess.TimeoutExpired, OSError):
        return PROBE_LIMIT * 1000
    return int((time.monotonic() - began) * 1000)


class Calm:
    def __init__(self, probe=probe_ms, calm_ms: int = CALM_MS, every: float = EVERY, limit: float = LIMIT,
                 clock=time.time, threaded: bool = True):
        self.probe, self.calm_ms, self.every, self.limit, self.clock, self.threaded = probe, calm_ms, every, limit, clock, threaded
        self.since: dict[str, float] = {}  # run id -> when it first asked
        self.last: tuple[float, int] | None = None  # (when measured, ms)
        self.busy = False
        self.lock = threading.Lock()

    def _measure(self) -> None:
        try:
            ms = self.probe()
        except Exception:  # noqa: BLE001: a measure that fails counts as loaded
            ms = PROBE_LIMIT * 1000
        with self.lock:
            self.last, self.busy = (self.clock(), ms), False

    def ready(self, key: str) -> tuple[bool, dict]:
        """(go now, the numbers for the run's row). Asked once a round while the retry waits."""
        now = self.clock()
        with self.lock:
            first = self.since.setdefault(key, now)
            last, busy = self.last, self.busy
            fresh = last is not None and last[0] >= first  # measured after this retry was made
            out = {"startMs": last[1] if fresh else None, "calmMs": self.calm_ms, "waitedS": int(now - first)}
            if fresh and last[1] <= self.calm_ms:
                self.since.pop(key, None)
                return True, out
            if now - first >= self.limit:
                self.since.pop(key, None)
                return True, {**out, "gaveUp": True}
            due = not busy and (not fresh or now - last[0] >= self.every)
            if due:
                self.busy = True
        if due:
            if self.threaded:
                threading.Thread(target=self._measure, daemon=True).start()
            else:
                self._measure()
        return False, out

    def drop(self, key: str) -> None:
        with self.lock:
            self.since.pop(key, None)
