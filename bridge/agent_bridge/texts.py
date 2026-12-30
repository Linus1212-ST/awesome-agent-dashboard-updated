"""Full texts from this PC, sent to the page on request and never stored (the owner's words, 2026-11-08: "do option 3,
the dashboard only load the file stored on the PC and check if can clean up the storage on firstore or not if not then
ignore it. make sure the result is captured fully inside my PC so the file render completed result from each message
turn").

Two sources, both already written in full on the PC:
- a session's log, <logs>/<project>/<session>.jsonl, written by Claude Code itself: every turn's final reply, whole;
- a run's .out file, written by the bridge from `claude -p` (runs.STREAM): the run's whole result.

{"live": run id} is the running turn (step i3, the owner's choice, 2026-11-12: "Token stream"): the text claude has
streamed so far into the .out, with one line per tool it called, read from the PC on each ask and never stored. The
page asks every 2 s while the run is running; no Firestore write.

The page asks POST /text on the file viewer (files.py) with {"session": id, "turn": n} (no turn: the last one),
{"run": id}, or {"pictures": run id, "since": the run's start} for the pictures the run made (pictures_of), or
{"thread": id} for a Personal task's whole talk and its files (s5), or
{"reply": {"session": id, "item": inbox item id, "k": n}} for the n-th (from 0) inbox_reply the session
made on that item, read from its inbox_reply tool call in the log (the owner's choice, 2026-11-08: "From the PC too").
Secrets are replaced as everywhere else (redact), with no length cap.
"""

from __future__ import annotations

import json
import os
import re
import time
from datetime import datetime
from pathlib import Path

from .citejoin import KB_STOP_ASK, join as join_cite
from .redact import redact
from .runs import parse_result

NO_CAP = 1 << 30
MARKS_MAX = 60  # runs in one agentMarks read (a page of the Runs list is 10, Show more adds 10)
MARKS_AGAIN = 10  # seconds before a run with an agent at work is read again
MARKS_FRESH = 6 * 3600  # a record older than this with an agent at work is read again every MARKS_AGAIN_OLD seconds
MARKS_AGAIN_OLD = 600
PROMPT_PREVIEW = 160
NL, BR = chr(10), chr(10) * 2  # a line end; a blank line between a turn's steps
LIVE_TAIL = 8000  # the live view shows the last 8,000 chars; the whole result comes from {"run"} once it ends


def live_of(out: str) -> dict:
    """The running turn from a stream .out: the streamed text, a "- tool: <name>" line per tool call, whether claude
    has started and whether its result is in. A subagent's events (parent_tool_use_id) are left out. A line still
    being written (no newline yet, not JSON) is skipped and read on the next ask."""
    parts: list[str] = []
    started = done = False
    tools = 0
    for line in out.splitlines():
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if not isinstance(e, dict) or e.get("parent_tool_use_id"):
            continue
        t = e.get("type")
        if t == "system" and e.get("subtype") == "init":
            started = True
        elif t == "result":
            done = True
        elif t == "stream_event":
            ev = e.get("event") or {}
            if ev.get("type") == "content_block_start" and (ev.get("content_block") or {}).get("type") == "tool_use":
                tools += 1
                parts.append(f"{BR}- tool: {ev['content_block'].get('name', '?')}{BR}")
            elif ev.get("type") == "content_block_delta" and (ev.get("delta") or {}).get("type") == "text_delta":
                parts.append(ev["delta"].get("text", ""))
            elif ev.get("type") == "message_start" and parts and not parts[-1].endswith(NL):
                parts.append(BR)
    text = "".join(parts).strip()
    from .subagents import live_rows

    # the run's agents, one line each under the text (the owner, 2026-12-27, his pick "A. All 4 parts")
    return {"text": text[-LIVE_TAIL:], "chars": len(text), "cut": len(text) > LIVE_TAIL, "tools": tools,
            "started": started, "done": done, "agents": live_rows(out)}


# The pictures a run made (the owner's words, 2026-12-08: "the picture taken is not show on the run item which is a
# missing work for my dashboard, improve it"). Read from the run's own record on the PC, never stored: a picture file
# the run named, or one in a folder the run named (a script often gets the folder and adds the names itself), that was
# written while the run went. A picture the run only read is older than the run and is left out.
PIC_EXTS = (".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg")
PIC_MAX = 40  # pictures one run item lists, the newest first
PIC_DIRS = 30  # folders the run named that are looked into, each one level deep
PIC_DIR_ENTRIES = 2000
_PATH = re.compile(r"""(?:[A-Za-z]:[\\/]|/[A-Za-z]/|\.{0,2}/|[\w.\-]+[\\/])[^\s"'<>|*?`,;()\[\]{}=]*""")


def _strings(v, out: list[str]) -> None:
    if isinstance(v, str):
        out.append(v)
    elif isinstance(v, dict):
        for x in v.values():
            _strings(x, out)
    elif isinstance(v, list):
        for x in v:
            _strings(x, out)


def _named(out: str) -> tuple[list[str], str]:
    """Every string of the run's own tool calls, their results and its final text (a subagent's too), and the folder
    the run worked in."""
    texts: list[str] = []
    cwd = ""
    for line in out.splitlines():
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if not isinstance(e, dict):
            continue
        t = e.get("type")
        if t == "system" and e.get("subtype") == "init":
            cwd = cwd or str(e.get("cwd") or "")
        elif t in ("assistant", "user"):
            for b in (e.get("message") or {}).get("content") or []:
                if isinstance(b, dict) and b.get("type") == "tool_use":
                    _strings(b.get("input"), texts)
                elif isinstance(b, dict) and b.get("type") in ("tool_result", "text"):
                    _strings(b.get("content") if b.get("type") == "tool_result" else b.get("text"), texts)
        elif t == "result":
            _strings(e.get("result"), texts)
    return texts, cwd


def _full(token: str, cwd: str) -> str:
    """A path as the run wrote it, as a full path of this PC: /k/tmp is K:/tmp (Git Bash), a relative one sits in cwd."""
    p = token.rstrip(".:\\/")
    m = re.match(r"^/([A-Za-z])/(.*)$", p)
    if m and os.name == "nt":
        p = f"{m.group(1).upper()}:/{m.group(2)}"
    if not os.path.isabs(p):
        if not cwd:
            return ""
        p = os.path.join(cwd, p)
    return os.path.normpath(p)


def pictures_of(out: str, since: float, until: float) -> list[dict]:
    """The picture files a run made, the newest first: named by the run, or in a folder it named, and written between
    since and until (seconds). Secret names never; at most PIC_MAX, with the count of the rest in the caller."""
    from .files import secret

    texts, cwd = _named(out)
    seen: set[str] = set()
    files: list[str] = []
    dirs: list[str] = []
    for text in texts:
        for tok in _PATH.findall(text):
            full = _full(tok, cwd)
            key = os.path.normcase(full)
            if not full or key in seen:
                continue
            seen.add(key)
            if full.lower().endswith(PIC_EXTS):
                files.append(full)
            elif len(dirs) < PIC_DIRS and os.path.isdir(full):
                dirs.append(full)
    for d in dirs:
        try:
            with os.scandir(d) as it:
                for i, e in enumerate(it):
                    if i >= PIC_DIR_ENTRIES:
                        break
                    if e.name.lower().endswith(PIC_EXTS) and os.path.normcase(e.path) not in seen:
                        seen.add(os.path.normcase(e.path))
                        files.append(os.path.normpath(e.path))
        except OSError:
            continue
    found = []
    for f in files:
        try:
            st = os.stat(f)
        except OSError:
            continue
        if not os.path.isfile(f) or secret(f) or not since <= st.st_mtime <= until:
            continue
        found.append({"path": f.replace(os.sep, "/"), "name": os.path.basename(f), "size": st.st_size,
                      "at": datetime.fromtimestamp(st.st_mtime).astimezone().isoformat(timespec="seconds")})
    return sorted(found, key=lambda x: x["at"], reverse=True)


def _text_of(content) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(b.get("text", "") for b in content if isinstance(b, dict) and b.get("type") == "text")
    return ""


def turns_of(path: Path, prompt_chars: int = PROMPT_PREVIEW) -> list[dict]:
    """The turns of one log: each starts at a line the owner (or a dashboard message) typed and ends with the last
    assistant text before the next one. A response streams as several lines with one message id: the last line of an
    id holds its whole text, so the turn's reply is the last id's last line. A reply the KB Stop hook sent back for its
    cite lines is joined with the answer that holds them (citejoin.py)."""
    turns: list[dict] = []
    with open(path, "rb") as f:
        for raw in f:
            try:
                d = json.loads(raw)
            except (ValueError, UnicodeDecodeError):
                continue
            kind = d.get("type")
            m = d.get("message") or {}
            if kind == "user" and d.get("isMeta") and turns and KB_STOP_ASK in _text_of(m.get("content")):
                ids = turns[-1]["_ids"]  # the KB check sent the reply back: keep it, the cite lines join it below
                if ids:
                    turns[-1]["_asked"] = next(reversed(ids.items()))
            elif kind == "user" and not d.get("isMeta"):
                text = _text_of(m.get("content"))
                if text.strip():
                    turns.append({"n": len(turns) + 1, "at": d.get("timestamp") or "", "prompt": text.strip(), "_ids": {}})
            elif kind == "assistant" and turns and m.get("model") != "<synthetic>":
                text = _text_of(m.get("content"))
                if text.strip():
                    ids = turns[-1]["_ids"]
                    mid = m.get("id") or f"line{len(ids)}"
                    ids.pop(mid, None)
                    ids[mid] = text  # the newest line of this id, in arrival order
                    turns[-1]["at"] = d.get("timestamp") or turns[-1]["at"]
    out = []
    for t in turns:
        mid, text = next(reversed(t["_ids"].items())) if t["_ids"] else ("", "")
        if t.get("_asked") and t["_asked"][0] != mid:
            text = join_cite(t["_asked"][1], text)
        out.append({"n": t["n"], "at": t["at"], "prompt": redact(t["prompt"], prompt_chars), "text": redact(text, NO_CAP)})
    return out


READ_TOOLS = ("Read",)
WRITE_TOOLS = ("Write", "Edit", "MultiEdit", "NotebookEdit")


def files_of(path: Path) -> dict[str, list[str]]:
    """The files a session read and wrote, in first-use order, from its file tool calls (s5 thread's context strip)."""
    read: list[str] = []
    wrote: list[str] = []
    with open(path, "rb") as f:
        for raw in f:
            try:
                d = json.loads(raw)
            except (ValueError, UnicodeDecodeError):
                continue
            if not isinstance(d, dict) or d.get("type") != "assistant":
                continue
            for b in (d.get("message") or {}).get("content") or []:
                if not isinstance(b, dict) or b.get("type") != "tool_use":
                    continue
                name, inp = b.get("name"), b.get("input") or {}
                fp = str(inp.get("file_path") or inp.get("notebook_path") or "") if isinstance(inp, dict) else ""
                to = read if name in READ_TOOLS else wrote if name in WRITE_TOOLS else None
                if fp and to is not None and fp not in to:
                    to.append(fp)
    return {"read": read, "wrote": wrote}


def replies_of(path: Path, item_id: str) -> list[str]:
    """The texts of the session's inbox_reply calls on one inbox item, in order, from its log."""
    out = []
    with open(path, "rb") as f:
        for raw in f:
            try:
                d = json.loads(raw)
            except (ValueError, UnicodeDecodeError):
                continue
            if d.get("type") != "assistant":
                continue
            for b in (d.get("message") or {}).get("content") or []:
                if isinstance(b, dict) and b.get("type") == "tool_use" and str(b.get("name", "")).endswith("inbox_reply"):
                    inp = b.get("input") or {}
                    if inp.get("item_id") == item_id and b.get("id") not in [x[0] for x in out]:
                        out.append((b.get("id"), str(inp.get("text", ""))))
    return [t for _, t in out]


def _out_cwd(out: str) -> str:
    """The folder a run worked in, from its record's first lines."""
    for line in out.splitlines()[:50]:
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if isinstance(e, dict) and e.get("type") == "system" and e.get("subtype") == "init":
            return str(e.get("cwd") or "")
    return ""


def _out_session(out: str) -> str:
    """The Claude session id of a run's stream record, from its first init line."""
    for line in out.splitlines()[:50]:
        if '"init"' in line:
            try:
                return str(json.loads(line).get("session_id") or "")
            except ValueError:
                continue
    return ""


def _log_cwd(path: Path) -> str:
    """The folder a session works in, from its log's first lines."""
    try:
        with open(path, "rb") as f:
            for i, raw in enumerate(f):
                if i >= 50:
                    break
                try:
                    d = json.loads(raw)
                except (ValueError, UnicodeDecodeError):
                    continue
                if isinstance(d, dict) and d.get("cwd"):
                    return str(d["cwd"])
    except OSError:
        pass
    return ""


def named_in(text: str, cwd: str = "") -> list[str]:
    """The files a text names as the page shows them (a link, a `path`, a plain drive path), as full paths. A relative
    one is read from cwd; without cwd it is left out."""
    from .filelinks import _DRIVE, file_refs
    from .files import clean

    out: list[str] = []
    for r in file_refs(text) + _DRIVE.findall(text):
        p = clean(str(r).rstrip(".,;:"))
        full = p if os.path.isabs(p) else (os.path.join(cwd, p) if cwd and p else "")
        if full and full not in out:
            out.append(os.path.normpath(full))
    return out


class Texts:
    def __init__(self, logs: Path | None, out_dir: Path | None, local=None, store=None, on_pictures=None, on_named=None,
                 backup: Path | None = None):
        self.logs, self.out_dir, self.backup = logs, out_dir, backup
        self.on_pictures = on_pictures  # the file viewer's allow_made: a listed picture outside WORK_ROOTS is served
        # the file viewer's allow_named (the owner, 2026-12-09: "Json a run named", "all text files included"): a text
        # file named in a text this class sends to the page is served, also outside WORK_ROOTS
        self.on_named = on_named
        self.local = local  # localsearch.LocalSearch (step i6), or None
        self.store = store  # the records' search and human copy (plan bf73af63 F1)

    def _name(self, text: str, cwd: str) -> None:
        if self.on_named and text:
            self.on_named(named_in(text, cwd))

    def log_of(self, session_id: str) -> Path | None:
        """Claude Code's own log, or its copy in the backup once Claude Code deleted it (logbackup.py)."""
        from .logbackup import find

        return find(self.logs, session_id, self.backup)

    def session(self, session_id: str, turn: int | None) -> dict:
        path = self.log_of(session_id)
        if path is None:
            raise ValueError("no log for this session on this PC")
        turns = turns_of(path)
        if not turns:
            raise ValueError("no turn in this session's log yet")
        n = turn if turn and 1 <= turn <= len(turns) else len(turns)
        t = dict(turns[n - 1])
        # P6 (the owner, 2026-12-12: "Yes, propose P6"): the shown turn's prompt whole; the page clamps it with Show more
        t["prompt"] = turns_of(path, NO_CAP)[n - 1]["prompt"]
        self._name(t["text"], _log_cwd(path))
        return {"n": n, "at": t["at"], "prompt": t["prompt"], "text": t["text"], "chars": len(t["text"]),
                "turns": [{"n": x["n"], "at": x["at"], "prompt": x["prompt"], "chars": len(x["text"])} for x in turns]}

    def thread(self, session_id: str) -> dict:
        """s5 (plan 320158045dcd43998eaf): a Personal task's thread: the whole talk (each turn's ask and reply, whole), the
        folder, the files read and written, and the first ask. Read from the log on each ask, never stored."""
        path = self.log_of(session_id)
        if path is None:
            raise ValueError("no log for this session on this PC")
        turns = turns_of(path, NO_CAP)
        cwd = _log_cwd(path)
        for t in turns:
            self._name(t["text"], cwd)
        return {"sessionId": session_id, "cwd": cwd, "first": turns[0]["prompt"] if turns else "", "turns": turns,
                **files_of(path)}

    def run(self, run_id: str) -> dict:
        if not self.out_dir or not run_id or not run_id.isalnum():
            raise ValueError("no record of this run on this PC")
        path = self.out_dir / f"{run_id}.out"
        if not path.is_file():
            raise ValueError("no record of this run on this PC")
        out = path.read_text(encoding="utf-8", errors="replace")
        r = parse_result(out)
        text = redact(str(r.get("result") or ""), NO_CAP)
        self._name(text, _out_cwd(out))
        return {"text": text, "chars": len(text), "isError": bool(r.get("is_error"))}

    def pictures(self, run_id: str, since: str = "") -> dict:
        """The pictures the run made (pictures_of). since: the run's start as the page has it (ISO); without it, when
        the run's record was made. The window ends 5 s after the record's last write: a run still going writes on."""
        if not self.out_dir or not run_id or not run_id.isalnum():
            raise ValueError("no record of this run on this PC")
        path = self.out_dir / f"{run_id}.out"
        if not path.is_file():
            raise ValueError("no record of this run on this PC")
        st = path.stat()
        try:
            start = datetime.fromisoformat(since.replace("Z", "+00:00")).timestamp()
        except ValueError:
            start = getattr(st, "st_birthtime", st.st_ctime)
        every = pictures_of(path.read_text(encoding="utf-8", errors="replace"), start - 2, max(st.st_mtime, start) + 5)
        if self.on_pictures:
            self.on_pictures([p["path"] for p in every[:PIC_MAX]])
        return {"pictures": every[:PIC_MAX], "of": len(every)}

    def live(self, run_id: str) -> dict:
        if not self.out_dir or not run_id or not run_id.isalnum():
            raise ValueError("no record of this run on this PC")
        path = self.out_dir / f"{run_id}.out"
        if not path.is_file():
            return {"text": "", "chars": 0, "cut": False, "tools": 0, "started": False, "done": False}
        out = path.read_text(encoding="utf-8", errors="replace")
        r = live_of(out)
        r["text"] = redact(r["text"], NO_CAP)
        self._name(r["text"], _out_cwd(out))
        return r

    def agents(self, run_id: str) -> dict:
        """The agents the run started (subagents and the leader's reporters), each with what it was sent to do, its
        state now and its report (subagents.py). A background one that ended after the run is read from its own log."""
        from .subagents import has_agents

        if not self.out_dir or not run_id or not run_id.isalnum():
            raise ValueError("no record of this run on this PC")
        path = self.out_dir / f"{run_id}.out"
        if not path.is_file():
            return {"agents": []}
        out = path.read_text(encoding="utf-8", errors="replace")
        if not has_agents(out):
            return {"agents": []}
        rows = self._agent_rows(run_id, out)
        cwd = _out_cwd(out)
        for a in rows:
            a["prompt"], a["report"] = redact(a["prompt"], NO_CAP), redact(a["report"], NO_CAP)
            self._name(a["report"], cwd)
        return {"agents": rows}

    def _run_field(self, run_id: str, field: str) -> str:
        """One field of a run's record in the store ("" with no store or no record)."""
        try:
            return str((self.store.get(f"commands/{run_id}") or {}).get(field) or "") if self.store is not None else ""
        except Exception:  # noqa: BLE001: the board is drawn without it
            return ""

    def _agent_rows(self, run_id: str, out: str) -> list[dict]:
        """The run's agents with their true state now. The session comes from the stream's init line, else from the
        run's record: a turn the live process started by itself (a background job's notice) has no init line, and its
        agents read "at work" for ever without their own logs (runs cd941dec, a703da0c, 2026-12-27). A reporter still
        "at work" in the stream takes the state of its own run once that run ended (run a315e93b: its reporter's run
        was stopped, the row said "at work")."""
        from .subagents import agents_of

        sid = _out_session(out) or self._run_field(run_id, "sessionId")
        log = self.log_of(sid) if sid else None
        rows = agents_of(out, log.with_suffix("") / "subagents" if log else None, self._host_check(run_id))
        for a in rows:
            if a["kind"] == "reporter" and a["state"] == "at work" and a.get("run"):
                st = self._run_field(a["run"], "status")
                if st == "done":
                    a["state"], a["report"] = "done", a["report"] or "It ended after this run: its report is on its own run."
                elif st in ("stopped", "cancelled"):
                    a["state"] = "stopped"
                elif st in ("failed", "lost"):
                    a["state"] = "failed"
        return rows

    def _host_check(self, run_id: str):
        """A call that says whether the claude process the run's agents live in still runs: the run's pid, made within
        2 minutes of its start (of the process's first row for a row fed into a live process), so a reused pid is never
        taken. None when the record names no pid (not known: nothing changes). Asked once per read."""
        try:
            c = (self.store.get(f"commands/{run_id}") or {}) if self.store is not None else {}
        except Exception:  # noqa: BLE001: the board is drawn without it
            return None
        pid = c.get("pid")
        if not pid:
            return None
        started = str(c.get("startedAt") or "")
        if c.get("liveIn"):
            try:
                started = str((self.store.get(f"commands/{c['liveIn']}") or {}).get("startedAt") or started)
            except Exception:  # noqa: BLE001
                pass
        if not started:
            return None
        said: list[bool] = []

        def alive() -> bool:
            if not said:
                from .runs import live_claude

                said.append(live_claude(pid, started) is not None)
            return said[0]
        return alive

    def agent_marks(self, run_ids: list) -> dict:
        """The mark of each listed run's row: its agents counted by state ({run id: {n, done, work, bad}}); a run with
        no agent is left out. Read from the run's record and its subagents' logs, never stored, so a run that ended
        before this was built and a background agent that ended after its run both count right. One answer for the
        whole list (at most MARKS_MAX runs). A record that did not change and has nobody at work is answered from
        memory; one with an agent at work is read again after MARKS_AGAIN seconds."""
        import time

        from .subagents import has_agents, marks_of

        if not self.out_dir:
            raise ValueError("no record of this run on this PC")
        memo = self.__dict__.setdefault("_marks", {})
        got: dict[str, dict] = {}
        for rid in [str(x) for x in (run_ids or [])][:MARKS_MAX]:
            if not rid.isalnum():
                continue
            path = self.out_dir / f"{rid}.out"
            try:
                st = path.stat()
            except OSError:
                continue
            key, now = (st.st_mtime_ns, st.st_size), time.monotonic()
            had = memo.get(rid)
            # a record that went quiet hours ago is read again rarely: its agent at work can only end in its own log
            again = MARKS_AGAIN if time.time() - st.st_mtime < MARKS_FRESH else MARKS_AGAIN_OLD
            if had and had[0] == key and (not (had[1] or {}).get("work") or now - had[2] < again):
                m = had[1]
            else:
                out = path.read_text(encoding="utf-8", errors="replace")
                m = None
                if has_agents(out):
                    rows = self._agent_rows(rid, out)
                    m = marks_of(rows) if rows else None
                memo[rid] = (key, m, now)
            if m:
                got[rid] = m
        return {"marks": got}

    def reply(self, session_id: str, item_id: str, k: int) -> dict:
        path = self.log_of(session_id)
        if path is None:
            raise ValueError("no log for this session on this PC")
        texts = replies_of(path, str(item_id))
        if not 0 <= k < len(texts):
            raise ValueError("no such reply in this session's log")
        text = redact(texts[k], NO_CAP)
        self._name(text, _log_cwd(path))
        return {"text": text, "chars": len(text), "k": k, "of": len(texts)}

    def answer(self, body: dict) -> dict:
        if isinstance(body.get("reply"), dict):
            r = body["reply"]
            k = r.get("k", 0)
            return self.reply(str(r.get("session", "")), str(r.get("item", "")), int(k) if isinstance(k, (int, float)) else 0)
        if body.get("thread"):
            return self.thread(str(body["thread"]))
        if body.get("session"):
            turn = body.get("turn")
            return self.session(str(body["session"]), int(turn) if isinstance(turn, (int, float)) else None)
        if body.get("pictures"):
            return self.pictures(str(body["pictures"]), str(body.get("since") or ""))
        if body.get("live"):
            return self.live(str(body["live"]))
        if body.get("agents"):
            return self.agents(str(body["agents"]))
        if isinstance(body.get("agentMarks"), list):
            return self.agent_marks(body["agentMarks"])
        if "search" in body or "digest" in body:  # step i6: local search and the daily digest (localsearch.py)
            if self.local is None:
                raise ValueError("local search is off on this PC")
            try:
                if "search" in body:
                    return self.local.search(str(body["search"]))
                return self.local.digest(str(body["digest"]))
            except OSError:
                raise ValueError("Ollama does not answer on this PC: is it running?") from None
        if "records" in body or "recordsCopy" in body or "recordsTopic" in body:  # F1: the Records tab's search and human copy (records.py)
            if self.store is None:
                raise ValueError("records are off on this PC")
            from .records import Records

            return Records(self.store).answer(body)
        if body.get("run"):
            return self.run(str(body["run"]))
        raise ValueError("ask for a session or a run")
