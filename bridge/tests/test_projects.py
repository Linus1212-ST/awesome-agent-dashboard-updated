"""Projects above plans, each with its own KB (plan 54825b10 s2, s3; walls 1 and 2; edge cases 1, 2, 3)."""

import pytest

from agent_bridge import projects
from agent_bridge.localdb import LocalStore
from agent_bridge.records import Records


def no_embed(texts, kind="document"):
    raise OSError("Ollama off in tests")


@pytest.fixture
def store(tmp_path):
    s = LocalStore(tmp_path / "data.sqlite")
    s.put_many({f"plans/p{i}": {"id": f"p{i}", "title": f"plan {i}", "createdAt": f"2026-12-0{i}"} for i in range(1, 4)})
    rec = Records(s, no_embed)
    for i in range(1, 4):
        rec.add("dec", f"decision number {i} about plan {i} wording {i * 7}", plan=f"p{i}", check=False)
    for r in s.find("records", with_id=True):  # records made before projects carry none
        s.put_many({f"records/{r['__id']}": {k: v for k, v in r.items() if k not in ("__id", "project")}})
    for p in s.find("plans", with_id=True):
        assert "project" not in p
    return s


def test_ensure_makes_kai_the_default_and_moves_every_plan_and_record_into_it(store):
    plans_before, recs_before = len(store.find("plans")), len(store.find("records"))
    got = projects.ensure(store)
    assert got == {"projectMade": 1, "plans": plans_before, "records": recs_before}
    assert projects.default_project(store) == "kai" and projects.cost_cap(store) == 5.0
    assert all(p["project"] == "kai" for p in store.find("plans"))  # wall 1
    assert len(projects.plans_of(store, "kai")) == plans_before
    assert len(projects.records_of(store, "kai")) == recs_before
    assert projects.ensure(store) == {"projectMade": 0, "plans": 0, "records": 0}  # safe to run again


def test_a_record_in_project_a_never_shows_in_project_b(store):
    projects.ensure(store)
    b = projects.create(store, "Game B")
    projects.move_plan(store, "p3", b)
    in_kai = Records(store, no_embed, project="kai")
    in_b = Records(store, no_embed, project=b)
    assert {r["plan"] for r in in_kai.all()} == {"p1", "p2"}
    assert {r["plan"] for r in in_b.all()} == {"p3"}
    assert all(r["plan"] != "p3" for r in in_kai.search("decision about plan wording", k=50)["results"])
    rid = Records(store, no_embed).add("dec", "a new choice for game B only", plan="p3", check=False)
    assert store.get(f"records/{rid}")["project"] == b
    assert in_kai.visible(store.get(f"records/{rid}")) is None and in_b.visible(store.get(f"records/{rid}"))
    gate = Records(store, no_embed).gate_for_run("a new choice for game B only", plan="p1")
    assert rid not in gate["ids"]  # a run of a kai plan never gets project B's records


def test_a_record_with_no_plan_goes_into_the_readers_project_or_the_default(store):
    projects.ensure(store)
    b = projects.create(store, "Other")
    assert store.get(f"records/{Records(store, no_embed).add('find', 'no plan finding one', check=False)}")["project"] == "kai"
    assert store.get(f"records/{Records(store, no_embed, project=b).add('find', 'no plan finding two', check=False)}")["project"] == b


def test_a_moved_plan_takes_its_records_to_the_new_project(store):  # edge case 2, the owner's words
    projects.ensure(store)
    b = projects.create(store, "B")
    n = projects.move_plan(store, "p2", b)
    assert n == 1
    assert store.get("plans/p2")["project"] == b
    assert [r["plan"] for r in projects.records_of(store, b)] == ["p2"]
    assert all(r["plan"] != "p2" for r in projects.records_of(store, "kai"))


def test_the_default_project_is_never_deleted_and_a_rename_keeps_its_plans(store):  # edge case 1
    projects.ensure(store)
    with pytest.raises(ValueError, match="default"):
        projects.delete(store, "kai")
    projects.rename(store, "kai", "Kai main")
    assert projects.get(store, "kai")["name"] == "Kai main"
    assert len(projects.plans_of(store, "kai")) == 3


def test_a_project_with_plans_is_not_deleted_and_an_empty_one_is(store):  # edge case 3
    projects.ensure(store)
    b = projects.create(store, "B")
    projects.move_plan(store, "p1", b)
    with pytest.raises(ValueError, match="move them first"):
        projects.delete(store, b)
    projects.move_plan(store, "p1", "kai")
    projects.delete(store, b)
    assert projects.get(store, b) is None
    assert projects.counts(store)["kai"]["plans"] == 3


def test_settings_default_and_cost_cap(store):
    projects.ensure(store)
    b = projects.create(store, "B")
    projects.set_default(store, b)
    assert projects.default_project(store) == b
    projects.set_cost_cap(store, "7.5")
    assert projects.cost_cap(store) == 7.5
    for bad in ("x", 0, -1, 5000):
        with pytest.raises(ValueError):
            projects.set_cost_cap(store, bad)
    with pytest.raises(ValueError):
        projects.create(store, "b")  # the same name twice
    with pytest.raises(ValueError):
        projects.owner(store, "explode")


def test_plan_start_takes_the_project_or_the_default(store, monkeypatch):
    from test_inbox import make

    projects.ensure(store)
    b = projects.create(store, "B")
    inbox = make(store)
    parts = {"goal": "g", "summary": "s", "rules": [], "lessons": [], "leftover": [],
             "steps": [{"id": "s1", "title": "t", "does": "d", "check": "c"}],
             "board": {"what_for": "w", "idea": ["i"], "product": [{"feature": "f", "steps": ["s1"]}], "materials": []}}
    pid = inbox.plan_start("one", parts=parts)
    assert store.get(f"plans/{pid}")["project"] == "kai"
    pid2 = inbox.plan_start("two", parts=parts, project=b)
    assert store.get(f"plans/{pid2}")["project"] == b
    with pytest.raises(ValueError, match="No project"):
        inbox.plan_start("three", parts=parts, project="nope")
    # the page's New plan picker (s4): the start command carries the project; the session's own argument wins; a
    # project that is gone since falls back to the default
    monkeypatch.setattr(inbox, "running_command", lambda: {"project": b})
    assert store.get(f"plans/{inbox.plan_start('four', parts=parts)}")["project"] == b
    assert store.get(f"plans/{inbox.plan_start('five', parts=parts, project='kai')}")["project"] == "kai"
    monkeypatch.setattr(inbox, "running_command", lambda: {"project": "gone"})
    assert store.get(f"plans/{inbox.plan_start('six', parts=parts)}")["project"] == "kai"
