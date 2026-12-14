"""s5 (plan 320158045dcd43998eaf): work started from Personal is personal (the owner's pick, dec:736), a continue stays
personal, Move to Agent clears the mark, and the sync keeps the mark on the session it rewrites."""
import json

from agent_bridge import personal
from agent_bridge.sync import keep_personal
from agent_bridge.texts import Texts
from test_runs import cmd, setup, wait_done


def test_a_personal_start_marks_run_session_and_plan(tmp_path, monkeypatch):
    store, runs, work = setup(tmp_path, monkeypatch)
    cmd(store, "p1", action="start", folder=str(work), prompt="hello", personal=True)
    runs.step()
    sid = store.get("commands/p1")["sessionId"]
    store.put_many({"plans/pl1": {"id": "pl1", "sessionId": sid}, f"sessions/{sid}": {"id": sid}})  # opened while it runs
    c = wait_done(runs, "p1", store)
    assert c["personal"] is True and c["status"] == "done"
    assert store.get(f"personal/{sid}")["personal"] is True and store.get(f"personal/{sid}")["runs"] == ["p1"]
    assert store.get("plans/pl1")["personal"] is True and store.get(f"sessions/{sid}")["personal"] is True


def test_a_start_without_the_flag_is_not_personal(tmp_path, monkeypatch):
    store, runs, work = setup(tmp_path, monkeypatch)
    cmd(store, "a1", action="start", folder=str(work), prompt="hello")
    c = wait_done(runs, "a1", store)
    assert "personal" not in c and not store.where("personal", "personal", True)


def test_a_continue_of_a_personal_session_stays_personal_in_the_same_session(tmp_path, monkeypatch):
    store, runs, work = setup(tmp_path, monkeypatch)
    cmd(store, "p1", action="start", folder=str(work), prompt="first", personal=True)
    sid = wait_done(runs, "p1", store)["sessionId"]
    cmd(store, "m1", action="message", sessionId=sid, cwd=str(work), prompt="second")  # no flag: a plain continue
    cmd(store, "m2", action="message", sessionId=sid, cwd=str(work), prompt="third", personal=True)
    for m in ("m1", "m2"):
        c = wait_done(runs, m, store)
        assert c["personal"] is True and c["sessionId"] == sid
        assert Texts(None, tmp_path / "out").run(m)["text"].endswith("resumed " + sid)  # --resume of the same session
    assert store.get(f"personal/{sid}")["runs"] == ["p1", "m1", "m2"]


def test_move_to_agent_clears_the_mark_and_done_keeps_it(tmp_path, monkeypatch):
    store, runs, work = setup(tmp_path, monkeypatch)
    cmd(store, "p1", action="start", folder=str(work), prompt="hello", personal=True)
    sid = wait_done(runs, "p1", store)["sessionId"]
    store.put_many({"plans/pl1": {"id": "pl1", "sessionId": sid}})
    cmd(store, "d1", action="personal", sessionId=sid, done=True)
    runs.step()
    assert store.get("commands/d1")["status"] == "done"
    assert store.get(f"personal/{sid}")["done"] is True and store.get(f"personal/{sid}")["personal"] is True
    cmd(store, "g1", action="personal", sessionId=sid, on=False)
    runs.step()
    assert store.get(f"personal/{sid}")["personal"] is False
    assert store.get("commands/p1")["personal"] is False and store.get("plans/pl1")["personal"] is False
    cmd(store, "m1", action="message", sessionId=sid, cwd=str(work), prompt="later")  # after the move: agent work
    assert "personal" not in wait_done(runs, "m1", store)
    cmd(store, "bad", action="personal", sessionId=sid)
    runs.step()
    assert store.get("commands/bad")["status"] == "failed"


def test_fork_runs_in_a_new_personal_session(tmp_path, monkeypatch):
    store, runs, work = setup(tmp_path, monkeypatch)
    cmd(store, "p1", action="start", folder=str(work), prompt="hello", personal=True)
    sid = wait_done(runs, "p1", store)["sessionId"]
    cmd(store, "f1", action="message", sessionId=sid, cwd=str(work), prompt="try the other way", forkSession=True)
    c = wait_done(runs, "f1", store)
    assert c["forkOf"] == sid and c["sessionId"] != sid and c["personal"] is True
    assert store.get(f"personal/{c['sessionId']}")["personal"] is True
    assert store.get(f"personal/{sid}")["runs"] == ["p1", "f1"]  # the thread it came from lists the fork's run


def test_sync_keeps_the_mark_on_a_rewritten_session(tmp_path, monkeypatch):
    store, runs, work = setup(tmp_path, monkeypatch)
    personal.mark(store, {"id": "x"}, "s1")
    docs = {"sessions/s1": {"id": "s1"}, "sessions/s2": {"id": "s2"}}
    keep_personal(docs, store)
    assert docs["sessions/s1"]["personal"] is True and "personal" not in docs["sessions/s2"]


def test_thread_reads_the_whole_talk_and_its_files(tmp_path):
    logs = tmp_path / "logs" / "proj"
    logs.mkdir(parents=True)
    rows = [
        {"type": "user", "cwd": "K:/work", "message": {"content": "fix the bug"}},
        {"type": "assistant", "message": {"id": "a", "content": [{"type": "tool_use", "name": "Read", "input": {"file_path": "K:/work/a.py"}}]}},
        {"type": "assistant", "message": {"id": "b", "content": [{"type": "tool_use", "name": "Edit", "input": {"file_path": "K:/work/a.py"}},
                                                                 {"type": "tool_use", "name": "Read", "input": {"file_path": "K:/work/a.py"}}]}},
        {"type": "assistant", "message": {"id": "c", "content": [{"type": "text", "text": "Which name do you want?"}]}},
        {"type": "user", "message": {"content": "call it fix"}},
        {"type": "assistant", "message": {"id": "d", "content": [{"type": "text", "text": "Done."}]}},
    ]
    (logs / "s1.jsonl").write_text("\n".join(json.dumps(r) for r in rows))
    t = Texts(tmp_path / "logs", None).answer({"thread": "s1"})
    assert t["cwd"] == "K:/work" and t["first"] == "fix the bug"
    assert [(x["prompt"], x["text"]) for x in t["turns"]] == [("fix the bug", "Which name do you want?"), ("call it fix", "Done.")]
    assert t["read"] == ["K:/work/a.py"] and t["wrote"] == ["K:/work/a.py"]


def test_inbox_items_and_jobs_of_a_personal_session_are_personal(tmp_path):
    from agent_bridge.inbox import Inbox
    from agent_bridge.jobs import Jobs
    from test_inbox import FakeStore

    store = FakeStore()
    personal.mark(store, {"id": "r1"}, "s1")
    mine = Inbox(store, "PC", [("labs", "K:/labs")], "s1", "K:/labs/x").post("suggestion", "Idea", "do X")
    other = Inbox(store, "PC", [("labs", "K:/labs")], "s2", "K:/labs/x").post("suggestion", "Idea", "do Y")
    assert store.get(f"inbox/{mine}")["personal"] is True and "personal" not in store.get(f"inbox/{other}")
    for jid, sid in (("j1", "s1"), ("j2", "s2")):
        d = tmp_path / jid
        d.mkdir()
        (d / "job.json").write_text(json.dumps({"id": jid, "name": jid, "command": "x", "cwd": str(tmp_path), "sessionId": sid,
                                                "startedAt": "2026-12-14T00:00:00+00:00", "state": "running"}))
    Jobs(store, "PC", root=tmp_path, alive=lambda pid: True).scan(force=True)
    jobs = {k: v for k, v in store.docs.items() if k.startswith("jobs/")}
    assert jobs and jobs.get("jobs/j1", {}).get("personal") is True and "personal" not in jobs.get("jobs/j2", {})
