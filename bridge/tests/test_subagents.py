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
