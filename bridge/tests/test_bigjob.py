"""Big jobs and the one handoff format (plan 54825b10 s5, s6; walls 3, 4, 5; edge cases 4 to 8; the $5 cost cap)."""

import pytest

from agent_bridge import bigjob, handoffs, projects
from agent_bridge.localdb import LocalStore


@pytest.fixture
def store(tmp_path, monkeypatch):
    monkeypatch.setattr(bigjob, "jobs_dir", lambda: tmp_path / "bigjobs")
    s = LocalStore(tmp_path / "data.sqlite")
    projects.ensure(s)
    return s


def part(pid, files, est=20, mode="fresh", heavy=False, needs=()):
    return {"id": pid, "title": f"part {pid}", "does": f"do {pid}", "check": f"check {pid}", "files": list(files),
            "estimatePct": est, "mode": mode, "heavy": heavy, "needs": list(needs)}


def make(store, parts, cap=None):
    return bigjob.create(store, manager="mgr", plan_id="", folder="K:/x", machine="box", title="job", parts=parts, cap=cap)


def runs_of(store, jid):
    j = bigjob.get(store, jid)
    return {p["id"]: [store.get(f"commands/{c}") for c in p["runs"]] for p in j["parts"].values()}


def finish(store, cid, status="done", cost=0.5):
    store.update(f"commands/{cid}", {"status": status, "costUsd": cost})


def hand(store, jid, pid, **kw):
    kw = kw or {"decisions": "- kept X", "files": "- K:/x/a.py", "next_step": "- run tests"}
    return bigjob.handoff(store, jid, pid, **kw)


def test_the_first_cost_cap_is_5_dollars_from_settings(store):
    jid = make(store, [part("a", ["a.py"])])
    assert bigjob.get(store, jid)["cap"] == 5.0
    projects.set_cost_cap(store, 2)
    assert bigjob.get(store, make(store, [part("a", ["a.py"])]))["cap"] == 2.0


def test_parts_with_no_shared_file_run_in_parallel_and_a_shared_one_waits(store):  # wall 4
    jid = make(store, [part("a", ["K:/x/a.py"]), part("b", ["K:/x/b.py"]), part("c", ["k:\\x\\A.py"])])
    got = bigjob.step(store, jid)
    assert got["started"] == ["a", "b"]
    assert got["waits"] == [{"part": "c", "why": "shares " + bigjob.norm_key("K:/x/a.py") + " with part a"}]
    cmd = runs_of(store, jid)["a"][0]
    assert cmd["action"] == "start" and cmd["bigJob"] == jid and "part_handoff" in cmd["prompt"]


def test_shared_work_names_count_like_files(store):
    jid = make(store, [part("a", ["login page"]), part("b", ["Login page"])])
    assert bigjob.step(store, jid)["started"] == ["a"]


def test_a_heavy_part_runs_alone(store):  # wall 5
    jid = make(store, [part("a", ["a.py"], heavy=True), part("b", ["b.py"]), part("c", ["c.py"], heavy=True)])
    assert bigjob.step(store, jid)["started"] == ["a"]
    j = bigjob.get(store, jid)
    finish(store, j["parts"]["a"]["runs"][0], cost=0.1)
    hand(store, jid, "a")
    assert bigjob.step(store, jid)["started"] == ["b"]


def test_a_self_part_over_50_percent_is_refused(store):  # wall 3
    with pytest.raises(ValueError, match="at most 50%"):
        make(store, [part("a", ["a.py"], est=60, mode="self")])


def test_the_manager_does_a_small_self_part_and_a_manager_over_50_percent_gives_it_to_a_fresh_session(store):
    jid = make(store, [part("a", ["a.py"], est=30, mode="self"), part("b", ["b.py"], est=30, mode="self")])
    got = bigjob.step(store, jid, manager_context=100_000)
    assert got["self"] == ["a", "b"] and got["started"] == []
    jid2 = make(store, [part("a", ["a.py"], est=30, mode="self")])
    got2 = bigjob.step(store, jid2, manager_context=600_000)  # 60% of 1M: edge case 4, a fresh session does it
    assert got2["self"] == [] and got2["started"] == ["a"]


def test_a_self_part_at_50_percent_hands_the_rest_to_a_fresh_part(store):  # edge case 4
    jid = make(store, [part("a", ["a.py"], est=40, mode="self")])
    bigjob.step(store, jid, manager_context=100_000)
    got = bigjob.handoff(store, jid, "a", decisions="- half done", files="- a.py", next_step="- finish", rest="finish the other half",
                         manager_context=510_000)
    j = bigjob.get(store, jid)
    assert got["state"] == "done" and j["parts"]["a"]["peakContext"] == 510_000
    assert j["order"] == ["a", "a-rest"] and j["parts"]["a-rest"]["mode"] == "fresh" and j["parts"]["a-rest"]["needs"] == ["a"]
    assert bigjob.step(store, jid)["started"] == ["a-rest"]
    assert j["parts"]["a"]["handoff"] in runs_of(store, jid)["a-rest"][0]["prompt"]


def test_an_empty_or_missing_handoff_fails_the_part(store):  # edge case 7
    jid = make(store, [part("a", ["a.py"]), part("b", ["b.py"])])
    bigjob.step(store, jid)
    assert bigjob.handoff(store, jid, "a", owner_words="hi")["state"] == "failed"
    j = bigjob.get(store, jid)
    finish(store, j["parts"]["b"]["runs"][0])  # ended with no handoff at all
    out = bigjob.tick(store, jid)
    assert any("part b no handoff, run again" in x for x in out)


def test_a_failed_run_runs_once_more_then_the_job_asks(store):  # edge case 6
    jid = make(store, [part("a", ["a.py"])])
    bigjob.step(store, jid)
    finish(store, bigjob.get(store, jid)["parts"]["a"]["runs"][0], "failed", 0.2)
    assert bigjob.tick(store, jid) == ["part a run failed, run again"]
    finish(store, bigjob.get(store, jid)["parts"]["a"]["runs"][1], "failed", 0.2)
    bigjob.tick(store, jid)
    j = bigjob.get(store, jid)
    assert j["state"] == "asks" and "failed twice" in j["asks"] and len(j["parts"]["a"]["runs"]) == 2


def test_the_cost_cap_stops_the_job_and_the_owner_can_raise_it(store):
    jid = make(store, [part("a", ["a.py"]), part("b", ["b.py"], needs=["a"])], cap=0.10)
    bigjob.step(store, jid)
    j = bigjob.get(store, jid)
    finish(store, j["parts"]["a"]["runs"][0], cost=0.12)
    hand(store, jid, "a")
    got = bigjob.step(store, jid)
    assert got["state"] == "asks" and got["started"] == [] and "cost cap" in got["asks"]
    bigjob.owner_go_on(store, jid, 1.0, "go on with $1")
    assert bigjob.step(store, jid)["started"] == ["b"]


def test_a_restarted_bridge_goes_on_from_the_store(store, tmp_path):  # edge case 8
    jid = make(store, [part("a", ["a.py"]), part("b", ["b.py"], needs=["a"])])
    bigjob.step(store, jid)
    cid = bigjob.get(store, jid)["parts"]["a"]["runs"][0]
    hand(store, jid, "a")
    finish(store, cid)
    again = LocalStore(tmp_path / "data.sqlite")  # a new process reads the same file
    bigjob.tick(again, jid)
    assert bigjob.step(again, jid)["started"] == ["b"]


def test_the_job_is_done_when_every_part_is(store):
    jid = make(store, [part("a", ["a.py"])])
    bigjob.step(store, jid)
    assert hand(store, jid, "a")["job"] == "done"


def test_one_reader_opens_a_part_handoff_and_a_terminal_state_file(store, tmp_path):  # s6
    jid = make(store, [part("a", ["a.py"])])
    bigjob.step(store, jid)
    h = handoffs.read(hand(store, jid, "a", owner_words="làm ngay", decisions="- kept X", files="- a.py", next_step="- go")["handoff"])
    assert h["owner_words"] == "làm ngay" and h["decisions"] == "- kept X" and h["next_step"] == "- go"
    state = tmp_path / "state.md"
    state.write_text("# Session state abc\n\n- Folder: K:\\x\n\n## Owner's words (2)\n\n### 1. 2026-12-15 UTC\n\nmở plan đi\n\n"
                     "## Files touched (1)\n\n- K:\\x\\a.py\n\n## Last todo list (1)\n\n- [done] a\n\n## Decisions\n\n- kai is default\n\n"
                     "## Open asks\n\n- (none yet: add each as it happens)\n\n## Next step\n\n- build s4\n", encoding="utf-8")
    s = handoffs.read(state)
    assert "mở plan đi" in s["owner_words"] and s["files"] == "- K:\\x\\a.py" and s["decisions"] == "- kai is default"
    assert s["open_asks"] == "" and s["next_step"] == "- build s4" and "Last todo list" in s["other"]
    assert not handoffs.empty(s) and handoffs.empty(handoffs.parse("# x\n\n## Decisions\n\n- (none)\n")) and handoffs.read(tmp_path / "no.md") is None


def test_bad_parts_are_refused(store):
    for bad, why in (([part("a", [])], "name the files"), ([part("a", ["x"]), part("a", ["y"])], "twice"),
                     ([part("a", ["x"], needs=["z"])], "not a part"), ([{**part("a", ["x"]), "estimatePct": "lots"}], "estimatePct")):
        with pytest.raises(ValueError, match=why):
            make(store, bad)


def test_a_part_carries_the_role_its_manager_gives_onto_its_run(store):
    # the owner, 2026-12-16: "each session divided by the lead session will have its role"
    jid = make(store, [{**part("a", ["a.py"]), "role": "DBA"}, part("b", ["b.py"])])
    bigjob.step(store, jid)
    runs = runs_of(store, jid)
    assert runs["a"][0]["role"] == "DBA"
    assert "role" not in runs["b"][0]
    with pytest.raises(ValueError, match="role is one of"):
        make(store, [{**part("c", ["c.py"]), "role": "Boss"}])
