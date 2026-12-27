"""subagents.py: a run's agents (subagents and the leader's reporters) with their state and report (the owner,
2026-12-27: "the current run view is not get the sub agent and its result so need improve in this case.")."""
import json

from agent_bridge.subagents import agents_of, count, live_rows
from agent_bridge.texts import live_of


def _l(**e):
    return json.dumps(e)


def _call(i, name, inp, parent=None):
    return _l(type="assistant", parent_tool_use_id=parent, message={"content": [{"type": "tool_use", "id": i, "name": name, "input": inp}]})


def _res(i, text, parent=None):
    return _l(type="user", parent_tool_use_id=parent, message={"content": [{"type": "tool_result", "tool_use_id": i, "content": text}]})


def test_waited_subagent_report_from_handback():
    out = "\n".join([
        _l(type="system", subtype="init", session_id="s1", cwd="K:/x"),
        _call("t1", "Agent", {"description": "Fetch specs", "subagent_type": "web-fetch", "prompt": "go", "run_in_background": False}),
        _l(type="system", subtype="task_started", task_id="a1", tool_use_id="t1"),
        _call("c1", "WebFetch", {}, parent="t1"),
        _call("c2", "WebFetch", {}, parent="t1"),
        _call("h1", "SubagentHandback", {"message": "the report"}, parent="t1"),
        _res("t1", "This agent's report was delivered to you ... SubagentHandback"),
    ])
    [a] = agents_of(out)
    assert (a["desc"], a["type"], a["background"], a["state"], a["report"], a["calls"]) == ("Fetch specs", "web-fetch", False, "done", "the report", 2)
    assert a["tools"] == {"WebFetch": 2}
    assert count(out) == 1
    assert live_of(out)["agents"] == [{"desc": "Fetch specs", "type": "web-fetch", "calls": 2, "state": "done", "now": ""}]


def test_background_subagent_ends_in_its_own_log(tmp_path):
    out = "\n".join([
        _call("t1", "Agent", {"description": "Design", "prompt": "p"}),
        _l(type="system", subtype="task_started", task_id="a9", tool_use_id="t1"),
        _res("t1", "Async agent launched successfully."),
    ])
    assert agents_of(out)[0]["state"] == "at work"  # no log: still at work
    sub = tmp_path / "subagents"
    sub.mkdir()
    (sub / "agent-a9.meta.json").write_text(json.dumps({"finished": True}), encoding="utf-8")
    (sub / "agent-a9.jsonl").write_text("\n".join([
        _l(type="assistant", timestamp="2026-12-27T10:00:00Z", message={"content": [{"type": "tool_use", "id": "x", "name": "Bash", "input": {}}]}),
        _l(type="assistant", timestamp="2026-12-27T10:03:00Z", message={"content": [{"type": "tool_use", "id": "y", "name": "SubagentHandback", "input": {"message": "done here"}}]}),
    ]), encoding="utf-8")
    [a] = agents_of(out, sub)
    assert (a["state"], a["report"], a["later"], a["calls"], a["ms"]) == ("done", "done here", True, 1, 180000)


def test_failed_notification_keeps_its_summary():
    out = "\n".join([
        _call("t1", "Agent", {"description": "Build"}),
        _l(type="system", subtype="task_started", task_id="a2", tool_use_id="t1"),
        _l(type="system", subtype="task_notification", task_id="a2", tool_use_id="t1", status="failed", summary="hit the limit"),
    ])
    [a] = agents_of(out)
    assert (a["state"], a["report"]) == ("failed", "hit the limit")


def test_reporter_rows_merge_the_keep_waiting_call():
    out = "\n".join([
        _call("r1", "mcp__agent-inbox__project_report", {"project": "dashboard", "question": "latest?"}),
        _res("r1", json.dumps({"result": "Reporter abc123def4567890 is running in project dashboard.\nStill going: call project_report(id=\"abc123def4567890\") to keep waiting."})),
        _call("r2", "mcp__agent-inbox__project_report", {"id": "abc123def4567890"}),
        _res("r2", json.dumps({"result": "Report of reporter abc123def4567890:\n- b4e325b (2026-12-27): pins"})),
    ])
    [a] = agents_of(out)
    assert (a["kind"], a["desc"], a["state"], a["run"], a["report"]) == ("reporter", "Reporter in dashboard", "done", "abc123def4567890", "- b4e325b (2026-12-27): pins")


def test_no_agents_reads_nothing():
    out = _call("t1", "Bash", {"command": "ls"})
    assert agents_of(out) == [] and count(out) == 0 and live_rows(out) == []


def test_marks_count_by_state_and_one_read_for_a_list(tmp_path):
    from agent_bridge.subagents import marks_of
    from agent_bridge.texts import Texts

    out = "\n".join([
        _l(type="system", subtype="init", session_id="s1", cwd="K:/x"),
        _call("t1", "Agent", {"description": "A", "run_in_background": False}),
        _res("t1", "ok"),
        _call("t2", "Agent", {"description": "B"}),
        _call("t3", "Agent", {"description": "C"}),
        _l(type="system", subtype="task_started", task_id="a3", tool_use_id="t3"),
        _l(type="system", subtype="task_notification", task_id="a3", tool_use_id="t3", status="failed", summary="x"),
    ])
    assert marks_of(agents_of(out)) == {"n": 3, "done": 1, "work": 1, "bad": 1}
    t = Texts.__new__(Texts)
    t.out_dir, t.logs, t.backup, t.store, t.on_named = tmp_path, tmp_path / "logs", None, None, None
    (tmp_path / "aa11.out").write_text(out, encoding="utf-8")
    (tmp_path / "bb22.out").write_text(_l(type="system", subtype="init", session_id="s2"), encoding="utf-8")
    got = t.agent_marks(["aa11", "bb22", "cc33", "../x"])
    assert got == {"marks": {"aa11": {"n": 3, "done": 1, "work": 1, "bad": 1}}}  # no agent, no record, bad id: left out
    assert t.agent_marks(["aa11"]) == got  # the second ask is answered the same
    assert t.answer({"agentMarks": ["aa11"]}) == got


def test_quiet_log_without_an_end_reads_ended(tmp_path):
    import os
    import time

    out = "\n".join([
        _call("t1", "Agent", {"description": "Build"}),
        _l(type="system", subtype="task_started", task_id="a7", tool_use_id="t1"),
    ])
    sub = tmp_path / "subagents"
    sub.mkdir()
    log = sub / "agent-a7.jsonl"
    log.write_text(_l(type="assistant", timestamp="2026-12-27T10:00:00Z", message={"content": [{"type": "text", "text": "half way"}]}), encoding="utf-8")
    assert agents_of(out, sub)[0]["state"] == "at work"  # the log is fresh: it may still work
    old = time.time() - 3600
    os.utime(log, (old, old))
    [a] = agents_of(out, sub)
    assert (a["state"], a["later"], a["report"]) == ("ended", True, "half way")


def test_session_from_the_record_and_reporter_state_from_its_run(tmp_path):
    from agent_bridge.texts import Texts

    class Store:
        def get(self, path):
            return {"commands/aa11": {"sessionId": "s9"}, "commands/" + "c" * 20: {"status": "stopped"}}.get(path)

    t = Texts.__new__(Texts)
    t.out_dir, t.logs, t.backup, t.store, t.on_named = tmp_path, tmp_path / "logs", None, Store(), None
    sub = tmp_path / "logs" / "proj" / "s9" / "subagents"
    sub.mkdir(parents=True)
    (tmp_path / "logs" / "proj" / "s9.jsonl").write_text("{}", encoding="utf-8")
    (sub / "agent-a9.meta.json").write_text(json.dumps({"finished": True}), encoding="utf-8")
    (sub / "agent-a9.jsonl").write_text(_l(type="assistant", timestamp="2026-12-27T10:00:00Z", message={"content": [
        {"type": "tool_use", "id": "y", "name": "SubagentHandback", "input": {"message": "built"}}]}), encoding="utf-8")
    out = "\n".join([  # no init line: a turn the live process started by itself
        _call("t1", "Agent", {"description": "Build"}),
        _l(type="system", subtype="task_started", task_id="a9", tool_use_id="t1"),
        _call("r1", "mcp__agent-inbox__project_report", {"project": "kai", "question": "status"}),
        _res("r1", json.dumps({"result": "Still going. Reporter " + "c" * 20})),
    ])
    (tmp_path / "aa11.out").write_text(out, encoding="utf-8")
    rows = t.agents("aa11")["agents"]
    assert [(a["kind"], a["state"]) for a in rows] == [("agent", "done"), ("reporter", "stopped")]
    assert rows[0]["report"] == "built"
    assert t.agent_marks(["aa11"]) == {"marks": {"aa11": {"n": 2, "done": 1, "work": 0, "bad": 1}}}
