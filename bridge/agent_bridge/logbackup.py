"""Claude Code's session logs, kept whole in a backup folder (the owner, 2026-12-15: "30 ngày, sao lưu vào đâu thì được
config path").

Claude Code deletes a session log 30 days after its last change (cleanupPeriodDays 30 in ~/.claude/settings.json). The
bridge copies every log (<logs>/<project>/<session>.jsonl and its subagents' logs) into LOGS_BACKUP (.env) before that:
a log is copied again when its size or time changed, and a copy is never deleted. The search index (localsearch.py),
the turn viewer (texts.py) and a plan from a session (digest.py) read a log from the backup when Claude Code's own copy
is gone.

python -m agent_bridge logs-backup     copies once now and prints the counts
"""

from __future__ import annotations

import os
import shutil
import time
from pathlib import Path


def backup_root() -> Path | None:
    """LOGS_BACKUP from the environment or the repo's .env; None when it is not set."""
    from .config import REPO, main_checkout, read_env

    env = {**read_env(main_checkout(REPO) / ".env"), **read_env(REPO / ".env"), **os.environ}
    want = (env.get("LOGS_BACKUP") or "").strip()
    return Path(want) if want else None


def mirror(logs: Path, dest: Path) -> dict:
    """Copies each *.jsonl under logs whose copy in dest is missing or differs in size or time. Never deletes.
    {"files", "copied", "failed", "bytes", "seconds"}; failed counts the copies that could not be made this round."""
    t, files, copied, failed, size = time.time(), 0, 0, 0, 0
    if not logs or not Path(logs).is_dir():
        return {"files": 0, "copied": 0, "failed": 0, "bytes": 0, "seconds": 0.0}
    for src in Path(logs).rglob("*.jsonl"):
        files += 1
        try:
            st = src.stat()
            out = dest / src.relative_to(logs)
            try:
                o = out.stat()
                if o.st_size == st.st_size and int(o.st_mtime) == int(st.st_mtime):
                    continue
            except OSError:
                pass
            out.parent.mkdir(parents=True, exist_ok=True)
            part = out.with_name(out.name + ".part")
            shutil.copy2(src, part)  # copy2 keeps the time, so the index sees the same log
            part.replace(out)
            copied, size = copied + 1, size + st.st_size
        except OSError:
            failed += 1  # a log being written or gone this moment, or a folder that can't be written: tried next round
    return {"files": files, "copied": copied, "failed": failed, "bytes": size, "seconds": round(time.time() - t, 1)}


def roots(logs: Path | None, backup: Path | None = None) -> list[Path]:
    """Claude Code's own logs first, then the backup (given by the caller: backup_root() in the bridge)."""
    return [p for p in (logs, backup) if p and Path(p).is_dir()]


def sessions(logs: Path | None, backup: Path | None = None) -> dict[str, Path]:
    """Every main session log by its id: Claude Code's own copy when it is there, else the backup's."""
    out: dict[str, Path] = {}
    for root in reversed(roots(logs, backup)):
        out.update({p.stem: p for p in Path(root).glob("*/*.jsonl")})
    return out


def find(logs: Path | None, session_id: str, backup: Path | None = None) -> Path | None:
    """The largest log of a session id: Claude Code's own copies first, the backup when none is left."""
    if not session_id or "/" in session_id or "\\" in session_id:
        return None
    for root in roots(logs, backup):
        files = list(Path(root).glob(f"*/{session_id}.jsonl"))
        if files:
            return max(files, key=lambda p: p.stat().st_size)
    return None
