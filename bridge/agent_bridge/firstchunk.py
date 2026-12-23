"""The time to a run's first streamed chunk (the owner, 2026-12-23: "I also want the fist chunk time too").

A run's .out grows while claude streams (STREAM, --include-partial-messages). The moment the bridge hands the prompt
over (a new process, a message fed into a live one, a one-shot run) the run is watched; one small thread reads what
each watched .out gained every EVERY seconds and notes the time of the first "content_block_delta" stream event: the
first piece of thinking, text or tool input the model sent. Runs._finish takes the number into the run's tel as
firstChunkMs.

How exact: the thread looks every 0.1 s, and a live process's lines reach the .out through its copier, which looks
every 0.2 s, so the number is up to about 0.3 s late, never early. It counts from the hand-over, so a new process's
start time is inside it. A run with no chunk (an error before the model answered) has no number; a watch ends after
LIMIT seconds or when the run ends. A bridge restart loses the watches of the runs going then.
"""

from __future__ import annotations

import json
import threading
import time
from pathlib import Path

EVERY = 0.1
LIMIT = 1800.0
MARK = b"content_block_delta"


def is_chunk(raw: bytes) -> bool:
    if MARK not in raw:
        return False
    try:
        d = json.loads(raw)
    except (ValueError, UnicodeDecodeError):
        return False
    return isinstance(d, dict) and d.get("type") == "stream_event" and (d.get("event") or {}).get("type") == "content_block_delta"


class FirstChunk:
    def __init__(self, out_dir: Path, clock=time.time, every: float = EVERY, thread: bool = True):
        self.out_dir, self.clock, self.every, self.use_thread = out_dir, clock, every, thread
        self.w: dict[str, dict] = {}  # run id -> {t0, pos, rest}
        self.found: dict[str, int] = {}
        self.lock = threading.Lock()
        self.thread: threading.Thread | None = None

    def watch(self, cid: str) -> None:
        with self.lock:
            self.found.pop(cid, None)
            self.w[cid] = {"t0": self.clock(), "pos": 0, "rest": b""}
            if self.use_thread and (self.thread is None or not self.thread.is_alive()):
                self.thread = threading.Thread(target=self._loop, daemon=True)
                self.thread.start()

    def take(self, cid: str) -> int | None:
        """The run's first chunk time in ms, once; its watch ends."""
        self.look()  # a run that ended inside one wait of the thread
        with self.lock:
            self.w.pop(cid, None)
            return self.found.pop(cid, None)

    def look(self) -> None:
        with self.lock:
            items = list(self.w.items())
        for cid, s in items:
            now = self.clock()
            try:
                with open(self.out_dir / f"{cid}.out", "rb") as f:
                    f.seek(s["pos"])
                    data = f.read()
            except OSError:
                data = b""
            hit = False
            if data:
                s["pos"] += len(data)
                *lines, s["rest"] = (s["rest"] + data).split(b"\n")
                hit = any(is_chunk(x) for x in lines)
            with self.lock:
                if self.w.get(cid) is not s:
                    continue
                if hit:
                    self.found[cid] = max(0, round((now - s["t0"]) * 1000))
                    del self.w[cid]
                elif now - s["t0"] > LIMIT:
                    del self.w[cid]

    def _loop(self) -> None:
        while True:
            with self.lock:
                if not self.w:
                    self.thread = None
                    return
            try:
                self.look()
            except Exception:  # noqa: BLE001: the measure never stops a run
                pass
            time.sleep(self.every)
