"""A free session's start carries the project map; a plan's or a project's start does not (the owner, 2026-12-22,
review a35f6191: "A. Project map at start + ask on demand")."""

from agent_bridge import projects
from agent_bridge.localdb import LocalStore
from agent_bridge.runs import Runs


def runs(tmp_path):
    s = LocalStore(tmp_path / "data.sqlite")
    s.put_many({"plans/p1": {"id": "p1", "title": "plan 1", "status": "open", "createdAt": "2026-12-01"}})
    projects.ensure(s)
    r = Runs.__new__(Runs)
    r.store = s
    return r, s


def test_a_free_start_gets_the_map_and_its_row_says_so(tmp_path):
    r, s = runs(tmp_path)
    text, fields = r.map_first({"id": "c1", "action": "start"}, "report on every project")
    assert text.startswith("report on every project\n\n<project-map>\nProjects you can ask (read-only).")
    assert "- kai: kai | 1 open plans, newest: plan 1 | 0 KB records" in text and text.endswith("</project-map>")
    assert fields["projectMap"]


def test_a_start_for_a_plan_or_a_project_gets_no_map(tmp_path):
    r, s = runs(tmp_path)
    assert r.map_first({"id": "c1", "planId": "p1"}, "do the step") == ("do the step", {})
    assert r.map_first({"id": "c1", "project": "kai"}, "work here") == ("work here", {})


def test_a_handoff_keeps_the_map_only_for_a_free_old_session(tmp_path):
    r, s = runs(tmp_path)
    s.put_many({"commands/a": {"id": "a", "action": "message", "sessionId": "old", "planId": "p1", "createdAt": "2026-12-20T01:00:00"}})
    assert r.map_first({"id": "c2"}, "go on", "old") == ("go on", {})
    assert "<project-map>" in r.map_first({"id": "c2"}, "go on", "other")[0]


def no_embed(texts, kind="document"):
    raise OSError("Ollama off in tests")


def test_the_projects_the_owner_picked_come_first_with_their_records(tmp_path):
    from agent_bridge.records import Records
    r, s = runs(tmp_path)
    r.picked_embed = no_embed
    game = projects.create(s, "Game")
    Records(s, no_embed, project=game).add("dec", "the dice powers boost stats and chances too", check=False)
    Records(s, no_embed).add("dec", "the dice of the core project stay out", check=False)
    text, fields = r.map_first({"id": "c1", "action": "start", "askProjects": [game, "gone", game]}, "what is open on the dice powers")
    lines = text.split("\n")
    assert lines[5] == "- game: Game (picked by the owner) | 0 open plans | 1 KB records" and "(picked" not in lines[6]
    block = text.split("<picked-records>\n")[1]
    assert block.count("\n- ") == 1 and "- [game] dec:" in block and "boost stats" in block and "stay out" not in text
    assert fields["askProjects"] == [game] and len(fields["askGiven"]) == 1


def test_a_pick_on_a_plan_start_is_ignored(tmp_path):
    r, s = runs(tmp_path)
    assert r.map_first({"id": "c1", "planId": "p1", "askProjects": ["kai"]}, "do the step") == ("do the step", {})
