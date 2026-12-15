"""Session logs kept in LOGS_BACKUP (the owner, 2026-12-15: "30 ngày, sao lưu vào đâu thì được config path"): a copy
outlives Claude Code's 30-day cleanup, and search and the turn viewer read it."""

import json
import os

from agent_bridge.localsearch import LocalSearch
from agent_bridge.logbackup import find, mirror, sessions
from agent_bridge.texts import Texts

from test_localsearch import fake_post, log


def test_mirror_copies_changed_logs_and_never_deletes(tmp_path):
    logs, bk = tmp_path / "logs", tmp_path / "bk"
    a = log(logs, "s-a", ["budget guard"])
    sub = logs / "proj" / "s-a" / "subagents" / "x.jsonl"
    sub.parent.mkdir(parents=True)
    sub.write_text("{}", encoding="utf-8")
    assert mirror(logs, bk)["copied"] == 2 and (bk / "proj" / "s-a" / "subagents" / "x.jsonl").is_file()
    assert mirror(logs, bk)["copied"] == 0  # nothing changed
    log(logs, "s-a", ["budget guard", "phone title"])
    assert mirror(logs, bk)["copied"] == 1
    a.unlink()  # Claude Code's cleanup
    assert mirror(logs, bk)["copied"] == 0 and (bk / "proj" / "s-a.jsonl").is_file()
    assert find(logs, "s-a", bk) == bk / "proj" / "s-a.jsonl" and find(logs, "s-a") is None
    assert sessions(logs, bk) == {"s-a": bk / "proj" / "s-a.jsonl"}


def test_search_keeps_a_deleted_session_and_indexes_replies(tmp_path):
    logs, bk, calls = tmp_path / "logs", tmp_path / "bk", []
    p = log(logs, "s-a", ["budget guard"])
    with open(p, "a", encoding="utf-8") as f:
        f.write("\n" + json.dumps({"type": "assistant", "timestamp": "2026-11-11T03:01:00Z",
                                   "message": {"id": "m1", "model": "x", "content": "phone title stream token"}}))
    log(logs, "s-b", ["archiver push"])
    mirror(logs, bk)
    ls = LocalSearch(logs, tmp_path / "search", fake_post(calls), backup=bk)
    assert ls.refresh()["embedded"] == 2
    hit = ls.search("phone title stream")["results"][0]
    assert hit["session"] == "s-a" and hit["who"] == "claude"
    os.remove(p)
    n = len(calls)
    assert ls.refresh()["embedded"] == 0 and len(calls) == n and "s-a" in ls.index  # read from the backup, same size and time
    assert Texts(logs, None, backup=bk).session("s-a", None)["text"] == "phone title stream token"
