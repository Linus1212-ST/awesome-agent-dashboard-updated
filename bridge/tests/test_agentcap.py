"""The sub agent cap (the owner, 2026-12-29: "max 3 sub agents as Opus to do the hand work and implement, max 1 more
sub agent as Fable to do the thinking"; "Yes I need a hook that blocks a 4th Opus or a 2nd Fable sub agent")."""

import json
import sqlite3
import subprocess
import sys

import pytest

from agent_bridge import agentcap
from agent_bridge.agentcap import EVENTS, answer, box_state, cap_on, command, hooks_answer, install


def make_db(path, runs=None):
    con = sqlite3.connect(path)
    con.execute("create table docs (path text primary key, data text)")
    if runs is not None:
        con.execute("insert into docs values ('meta/runs', ?)", (json.dumps(runs),))
    con.commit()
    con.close()
    return path


@pytest.fixture
def box(tmp_path):
    """A session whose main agent runs on Fable, a database with no switch set, a state folder."""
    tr = tmp_path / "main.jsonl"
    tr.write_text(json.dumps({"type": "assistant", "message": {"model": "claude-fable-5-2"}}) + "\n", "utf-8")
    db = make_db(tmp_path / "data.sqlite", {})
    root = tmp_path / "state"

    def send(event, **kw):
        ev = {"hook_event_name": event, "session_id": "s1", "transcript_path": str(tr), "cwd": str(tmp_path), **kw}
        out = answer(ev, db, root)
        return out["hookSpecificOutput"]["permissionDecisionReason"] if out else None

    send.pre = lambda n, tool="Agent", **ti: send("PreToolUse", tool_name=tool, tool_use_id=f"c{n}", tool_input=ti)
    send.running = lambda: json.loads((root / "s1.json").read_text("utf-8"))
    send.main = lambda model: tr.write_text(json.dumps({"type": "assistant", "message": {"model": model}}) + "\n", "utf-8")
    send.db = db
    return send


def test_a_fourth_opus_is_refused(box):
    assert [box.pre(n, model="opus") for n in (1, 2, 3)] == [None, None, None]
    why = box.pre(4, model="opus")
    assert why and "4th hand-work sub agent" in why and "max 3 sub agents as Opus" in why
    assert len(box.running()) == 3


def test_a_second_fable_is_refused(box):
    assert box.pre(1, model="fable") is None
    why = box.pre(2, model="fable")
    assert why and "2nd Fable sub agent" in why and "main agent thinks first" in why
    assert box.pre(3, model="opus") is None  # the three hand places are still free


def test_no_model_and_a_fork_count_as_the_main_agent(box):
    assert box.pre(1, subagent_type="general-purpose") is None  # main is Fable: this is the thinker
    assert "2nd Fable" in box.pre(2, subagent_type="fork")
    box.main("claude-opus-5-5")
    assert box.pre(3, subagent_type="fork") is None
    assert [i["kind"] for i in box.running()] == ["think", "hand"]


def test_a_small_model_is_only_for_a_get_data_helper(box):
    why = box.pre(1, model="haiku", subagent_type="general-purpose")
    assert why and "Opus only" in why and "model: \"opus\"" in why
    assert "refused" in box.pre(2, model="sonnet")
    assert box.pre(3, model="haiku", subagent_type="Explore") is None
    assert box.pre(4, model="haiku", subagent_type="web-fetch") is None
    assert [i["kind"] for i in box.running()] == ["hand", "hand"]


def test_a_helper_takes_a_hand_place_whatever_it_runs_on(box):
    assert box.pre(1, subagent_type="Explore") is None  # no model given, the main agent is Fable
    assert box.running()[0]["kind"] == "hand"
    assert box.pre(2, model="opus") is None and box.pre(3, model="opus") is None
    assert "4th hand-work" in box.pre(4, subagent_type="web-fetch", model="haiku")


def test_a_place_frees_when_the_sub_agent_ends(box):
    for n in (1, 2, 3):
        box.pre(n, model="opus")
    box("SubagentStart", agent_id="A1", agent_type="general-purpose")
    box("PostToolUse", tool_name="Agent", tool_use_id="c1", tool_response={"status": "completed", "agentId": "A1"})
    assert box.pre(4, model="opus") is None  # the foreground call ended
    box("PostToolUse", tool_name="Agent", tool_use_id="c2",
        tool_response={"isAsync": True, "status": "async_launched", "agentId": "A2", "resolvedModel": "claude-opus-5-5"})
    assert "4th hand-work" in box.pre(5, model="opus")  # a background sub agent still runs
    box("SubagentStop", agent_id="A2", agent_type="general-purpose")
    assert box.pre(6, model="opus") is None
    box("PostToolUseFailure", tool_name="Agent", tool_use_id="c3")
    assert box.pre(7, model="opus") is None
    assert len(box.running()) == 3


def test_a_background_answer_gives_the_real_model(box):
    box.main("claude-opus-5-5")
    assert box.pre(1, subagent_type="general-purpose") is None
    box("PostToolUse", tool_name="Agent", tool_use_id="c1",
        tool_response={"isAsync": True, "status": "async_launched", "agentId": "A1", "resolvedModel": "claude-fable-5-2"})
    assert box.running()[0]["kind"] == "think"
    assert "2nd Fable" in box.pre(2, model="fable")


def test_a_woken_sub_agent_is_counted(box):
    box("SubagentStart", agent_id="A9", agent_type="general-purpose")
    assert [(i["agent"], i["kind"]) for i in box.running()] == [("A9", "hand")]


def test_a_quiet_note_is_dropped(box, monkeypatch):
    for n in (1, 2, 3):
        box.pre(n, model="opus")
    real = agentcap.time.time
    monkeypatch.setattr(agentcap.time, "time", lambda: real() + (agentcap.STALE_MIN + 1) * 60)
    assert box.pre(4, model="opus") is None
    assert len(box.running()) == 1


def test_the_workflow_tool_is_locked(box):
    why = box.pre(1, tool="Workflow", script="x")
    assert why and "Workflow tool is locked" in why and "lock it with the same hook" in why


def test_the_switch_off_refuses_nothing_and_keeps_the_count(box, tmp_path):
    con = sqlite3.connect(box.db)
    con.execute("update docs set data=? where path='meta/runs'", (json.dumps({"subAgentCap": False}),))
    con.commit()
    con.close()
    assert [box.pre(n, model="opus") for n in (1, 2, 3, 4)] == [None] * 4
    assert box.pre(5, model="haiku") is None and box.pre(6, tool="Workflow") is None
    assert len(box.running()) == 5
    con = sqlite3.connect(box.db)
    con.execute("update docs set data=? where path='meta/runs'", (json.dumps({"subAgentCap": True}),))
    con.commit()
    con.close()
    assert "hand-work" in box.pre(7, model="opus")  # back on: the count is right at once


def test_the_switch_is_on_unless_it_is_false(tmp_path):
    assert cap_on(tmp_path / "none.sqlite") is True  # no database: the wall stays
    assert cap_on(make_db(tmp_path / "a.sqlite")) is True  # no meta/runs
    assert cap_on(make_db(tmp_path / "b.sqlite", {"autoDelete": True})) is True
    assert cap_on(make_db(tmp_path / "c.sqlite", {"subAgentCap": True})) is True
    assert cap_on(make_db(tmp_path / "d.sqlite", {"subAgentCap": False})) is False


def test_a_broken_event_never_blocks(tmp_path):
    r = subprocess.run([sys.executable, "-m", "agent_bridge.agentcap"], input=b"not json", capture_output=True)
    assert r.returncode == 0 and r.stdout == b""


def test_the_command_line_hook_refuses(tmp_path, monkeypatch):
    env = {**__import__("os").environ, "AAD_AGENTCAP_DIR": str(tmp_path / "st")}
    ev = {"hook_event_name": "PreToolUse", "session_id": "s", "tool_name": "Workflow", "tool_input": {}}
    r = subprocess.run([sys.executable, "-m", "agent_bridge.agentcap"], input=json.dumps(ev).encode(), capture_output=True, env=env)
    out = json.loads(r.stdout)
    assert r.returncode == 0 and out["hookSpecificOutput"]["permissionDecision"] == "deny"


def test_install_keeps_every_other_hook_and_replaces_an_older_copy(tmp_path):
    f = tmp_path / "settings.json"
    old = {"theme": "dark", "hooks": {
        "PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "command", "command": "python -m agent_bridge.dangerhook"}]},
                       {"matcher": "Agent", "hooks": [{"type": "command", "command": "python K:/x/agentcap/agentcap.py"}]}],
        "SubagentStop": [{"hooks": [{"type": "command", "command": "python K:/x/agentcap/agentcap.py"}]}],
        "Stop": [{"hooks": [{"type": "command", "command": "python -m agent_bridge kb-stop"}]}]}}
    f.write_text(json.dumps(old), "utf-8")
    db = make_db(tmp_path / "data.sqlite", {})
    before = box_state(f, db)
    assert before["installed"] is False and before["other"] == ["python K:/x/agentcap/agentcap.py"]
    with pytest.raises(ValueError):
        hooks_answer({"action": "install"}, f, db)  # no confirm, no write
    assert json.loads(f.read_text("utf-8")) == old
    st = hooks_answer({"action": "install", "confirm": True}, f, db)
    new = json.loads(f.read_text("utf-8"))
    assert st["installed"] is True and st["missing"] == [] and st["other"] == [] and st["on"] is True
    assert new["theme"] == "dark" and new["hooks"]["Stop"] == old["hooks"]["Stop"]
    assert new["hooks"]["PreToolUse"][0] == old["hooks"]["PreToolUse"][0]
    for event, matcher in EVENTS:
        ours = [g for g in new["hooks"][event] if any(h["command"] == command() for h in g["hooks"])]
        assert len(ours) == 1 and ours[0].get("matcher", "") == matcher
    assert "K:/x/agentcap" not in f.read_text("utf-8")
    assert json.loads((tmp_path / "settings.json.before-agentcap").read_text("utf-8")) == old
    again = install(f, db)  # a second copy changes nothing
    assert again["installed"] is True and json.loads(f.read_text("utf-8")) == new


def test_install_on_a_box_with_no_settings_file(tmp_path):
    f = tmp_path / ".claude" / "settings.json"
    st = install(f, make_db(tmp_path / "data.sqlite", {}))
    assert st["installed"] is True and sorted(json.loads(f.read_text("utf-8"))["hooks"]) == sorted(e for e, _ in EVENTS)


def test_hooks_over_the_signed_port(tmp_path, monkeypatch):
    from agent_bridge.files import Files, serve
    from agent_bridge.health import Health
    from test_health import post, repo_at, verify

    f = tmp_path / "claude" / "settings.json"
    monkeypatch.setattr(agentcap, "SETTINGS", f)
    monkeypatch.setattr(agentcap, "DB", make_db(tmp_path / "data.sqlite", {"subAgentCap": False}))
    data = tmp_path / "data"
    data.mkdir()
    srv = serve(Files([], verify), ["https://agent.example.com"], 0, health=Health(repo_at(tmp_path, "9ced7b6aaaa"), data, "PC"))
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    try:
        assert post(base, "/hooks", {"action": "state"}, token="stranger")[0] == 401  # owner only
        code, a = post(base, "/hooks", {"action": "state"})
        assert code == 200 and a["installed"] is False and a["on"] is False and len(a["missing"]) == 5
        assert post(base, "/hooks", {"action": "install"})[0] == 400  # no confirm, no write
        assert not f.exists()
        code, a = post(base, "/hooks", {"action": "install", "confirm": True})
        assert code == 200 and a["installed"] is True and f.exists()
    finally:
        srv.shutdown()


def set_runs(box, runs):
    con = sqlite3.connect(box.db)
    con.execute("update docs set data=? where path='meta/runs'", (json.dumps(runs),))
    con.commit()
    con.close()


def test_the_owner_sets_the_numbers(box):
    """The owner, 2026-12-30: "I can config the numbers with the runs and models like I type in prompt previously"."""
    set_runs(box, {"subAgents": {"hand": {"max": 2, "model": "opus"}, "think": {"max": 2, "model": "fable"}}})
    assert [box.pre(n, model="opus") for n in (1, 2)] == [None, None]
    why = box.pre(3, model="opus")
    assert "3rd hand-work sub agent" in why and "at most 2 on Opus for the hand work" in why
    assert [box.pre(n, model="fable") for n in (4, 5)] == [None, None]
    assert "3rd Fable sub agent" in box.pre(6, model="fable")


def test_the_owner_sets_the_models(box):
    set_runs(box, {"subAgents": {"hand": {"max": 3, "model": "sonnet"}, "think": {"max": 1, "model": "opus"}}})
    assert box.pre(1, model="sonnet") is None and box.pre(2, model="opus") is None
    assert [i["kind"] for i in box.running()] == ["hand", "think"]
    assert "2nd Opus sub agent (thinker)" in box.pre(3, model="opus")
    why = box.pre(4, model="fable", subagent_type="general-purpose")  # neither kind's model, and no helper
    assert "refused" in why and 'model: "sonnet"' in why
    assert box.pre(5, model="haiku", subagent_type="Explore") is None  # a get-data helper still passes


def test_a_number_of_zero_refuses_every_one_of_that_kind(box):
    set_runs(box, {"subAgents": {"think": {"max": 0, "model": "fable"}}})
    assert "1st Fable sub agent" in box.pre(1, model="fable")
    assert box.pre(2, model="opus") is None  # the hand work keeps the rule's 3


def test_a_broken_setting_falls_back_to_the_rule(tmp_path):
    from agent_bridge.agentcap import limits
    rule = {"hand": {"max": 3, "model": "opus"}, "think": {"max": 1, "model": "fable"}, "main": ["fable", "opus"],
            "helpers": ["Explore", "web-fetch"]}
    assert limits(tmp_path / "none.sqlite") == rule
    assert limits(make_db(tmp_path / "a.sqlite", {"subAgents": "x"})) == rule
    bad = {"subAgents": {"hand": {"max": 99, "model": "gpt"}, "think": {"max": True, "model": ""}, "main": ["gpt"],
                         "helpers": "Explore"}}
    assert limits(make_db(tmp_path / "b.sqlite", bad)) == rule
    assert limits(make_db(tmp_path / "c.sqlite", {"subAgents": {"hand": {"max": 5}}}))["hand"] == {"max": 5, "model": "opus"}


def test_the_main_agent_runs_on_the_owner_s_models(box):
    """The owner, 2026-12-29: "thread will be only 1 main agent as Fable of Opus start the work"; 2026-12-30: "build
    and push both" (the field Main agent)."""
    box.main("claude-sonnet-5-5")
    why = box.pre(1, model="opus")
    assert "main agent runs on Sonnet" in why and "Fable or Opus" in why
    assert "main agent runs on Sonnet" in box.pre(2, subagent_type="Explore", model="haiku")  # a helper too
    set_runs(box, {"subAgents": {"main": ["sonnet", "opus"]}})
    assert box.pre(3, model="opus") is None
    box.main("claude-fable-5-2")
    assert "Opus or Sonnet" in box.pre(4, model="opus")  # Fable taken off the list
    set_runs(box, {"subAgentCap": False, "subAgents": {"main": ["sonnet"]}})
    assert box.pre(5, model="opus") is None  # the switch off refuses nothing


def test_the_owner_sets_the_helper_types(box):
    set_runs(box, {"subAgents": {"helpers": ["Plan", " web-fetch ", "bad name!", "Plan"]}})
    assert box.pre(1, model="haiku", subagent_type="Plan") is None
    assert box.pre(2, model="haiku", subagent_type="web-fetch") is None
    why = box.pre(3, model="haiku", subagent_type="Explore")  # taken off the list: no helper any more
    assert "refused" in why and "(Plan, web-fetch)" in why
    set_runs(box, {"subAgents": {"helpers": []}})
    assert "none set" in box.pre(4, model="haiku", subagent_type="web-fetch")
