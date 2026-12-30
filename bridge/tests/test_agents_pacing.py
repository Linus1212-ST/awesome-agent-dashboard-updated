"""s17 of plan 8e077bed (the owner's pick, 2026-12-28: "F1 + F2 + F3"): a handoff lists the agents the old session
left open (F1), a working plan run starts with the 5-hour window (F2) and the subagent rule (F2, F3)."""
import json

from agent_bridge.handoff import agents_part, handoff_prompt, open_agents
from agent_bridge.planfrom import AGENTS_RULE, scope_text


def _use(tid, desc, prompt, bg=True):
    return {"type": "assistant", "message": {"content": [{"type": "tool_use", "id": tid, "name": "Agent",
            "input": {"description": desc, "prompt": prompt, "subagent_type": "general-purpose", "model": "opus",
                      "run_in_background": bg}}]}}


def _note(tid, status, summary=""):
    return f"<task-notification>\n<task-id>x</task-id>\n<tool-use-id>{tid}</tool-use-id>\n<status>{status}</status>\n<summary>{summary}</summary>\n</task-notification>"


def test_open_agents_lists_the_failed_and_the_unfinished_and_skips_the_done(tmp_path):
    p = tmp_path / "s.jsonl"
    lines = [
        _use("t1", "Write chapter 2", "write ch02"),
        _use("t2", "Write chapter 5", "write ch05 whole prompt"),
        _use("t3", "Build chapter 10 figures", "build ch10"),
        _use("t4", "Write chapter 7", "write ch07"),
        _use("t5", "Waited agent", "wait", bg=False),
        {"type": "queue-operation", "content": _note("t1", "completed")},  # a notice that only came as a queued command
        {"type": "attachment", "attachment": {"type": "queued_command", "prompt": _note("t2", "failed", "hit your 5-hour limit")}},
        {"type": "user", "message": {"content": _note("t3", "failed", "limit")}},
        _use("t6", "Build chapter 10 figures", "build ch10 again"),
        {"type": "user", "message": {"content": _note("t6", "completed")}},
        {"type": "assistant", "isSidechain": True, "message": {"content": [{"type": "tool_use", "id": "s1", "name": "Agent", "input": {}}]}},
    ]
    p.write_text("\n".join(json.dumps(x) for x in lines) + "\n", encoding="utf-8")
    got = {a["desc"]: a for a in open_agents(p)}
    assert set(got) == {"Write chapter 5", "Write chapter 7", "Waited agent"}  # chapter 2 done; chapter 10 done on the second try
    assert got["Write chapter 5"]["state"] == "failed" and "5-hour limit" in got["Write chapter 5"]["summary"]
    assert got["Write chapter 5"]["prompt"] == "write ch05 whole prompt"
    assert got["Write chapter 7"]["state"].startswith("no end mark")
    assert open_agents(tmp_path / "missing.jsonl") == []


def test_the_handoff_carries_each_open_agents_prompt_whole():
    agents = [{"desc": "Write chapter 5", "state": "failed", "summary": "limit", "type": "general-purpose", "model": "fable",
               "prompt": "You write chapter 5. " + "x" * 3000}]
    part = agents_part(agents)
    assert "Agents the old session left open" in part and "x" * 3000 in part and "model fable" in part
    text = handoff_prompt("old", "log", [{"n": 1, "at": "t", "prompt": "p", "text": "r"}], "go on", agents=agents)
    assert "x" * 3000 in text and text.index("Agents the old session") < text.index("The owner's message now")
    assert "Agents the old session" not in handoff_prompt("old", "log", [], "go on")


def test_working_runs_get_the_subagent_rule_and_others_do_not():
    assert AGENTS_RULE in scope_text("action") and AGENTS_RULE in scope_text("", "s3")
    assert "at most 3 at once" in AGENTS_RULE and "80%" in AGENTS_RULE
    assert AGENTS_RULE not in scope_text("qa") and AGENTS_RULE not in scope_text("")


class _Budget:
    def __init__(self, w):
        self.w = w

    def window(self):
        return self.w


def test_a_working_plan_run_starts_with_the_window_line():
    from agent_bridge.runs import Runs

    r = Runs.__new__(Runs)
    r.budget = _Budget({"percent": 41.6, "resetsAt": "2026-12-28T10:20:00+00:00"})
    text, mark = r.window_first({"planId": "p", "kind": "action"}, "do it")
    assert text.startswith("<usage-window>5-hour window: 42% used, resets at ") and text.endswith("do it")
    assert mark["usageWindow"]["percent"] == 41.6
    assert r.window_first({"planId": "p", "stepId": "s2"}, "x")[0].startswith("<usage-window>")
    assert r.window_first({"planId": "p", "kind": "qa"}, "x") == ("x", {})  # not a working run
    assert r.window_first({"kind": "action"}, "x") == ("x", {})  # no plan
    r.budget = _Budget(None)
    assert r.window_first({"planId": "p", "kind": "action"}, "x") == ("x", {})  # window not readable
    r.budget = None
    assert r.window_first({"planId": "p", "kind": "action"}, "x") == ("x", {})
