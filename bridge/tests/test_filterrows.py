"""The list filter's rows (filterrows.py): every row of a list, slim, with its project; asked through POST /usage."""
import pytest

from agent_bridge.filterrows import TITLE, filter_rows
from agent_bridge.usage import UsageCheck

DOCS = {
    "settings": [],
    "plans": [{"id": "p1", "project": "dash", "title": "First plan"}, {"id": "p2"}],
    "sessionLinks": [{"id": "s1", "project": "game", "running": 1, "held": 0, "byHand": True}, {"id": "s2", "project": ""}],
    "sessions": [{"id": "s1", "title": "one\n two", "lastAt": "2026-12-28T02:00:00+00:00", "workType": "cc", "machine": "box", "cwd": "K:/x",
                  "models": {"fable": 3, "opus": 1}, "subagents": 2, "tokens": {"total": 9, "costUsd": 1.5}},
                 {"id": "s2", "firstPrompt": "x" * 300, "lastAt": "2026-12-28T03:00:00+00:00"}] + [{"id": f"n{i}", "lastAt": "2026-12-01"} for i in range(600)],
    "commands": [{"id": "r1", "prompt": "do it", "createdAt": "2026-12-28T01:00:00", "status": "done", "action": "message", "model": "m",
                  "effort": "medium", "permissionMode": "auto", "machine": "box", "costUsd": 0.5, "planId": "p1", "sessionId": "s1"},
                 {"id": "r2", "headline": {"now": "head"}, "createdAt": "2026-12-28T02:00:00", "sessionId": "s1"},
                 {"id": "r3", "action": "stop", "createdAt": "2026-12-28T03:00:00", "project": "own", "sessionId": "s1"},
                 {"id": "r4", "createdAt": "2026-12-27T03:00:00", "planId": "p2"}, {"id": "r5", "createdAt": "2026-12-26", "planId": "gone"}],
    "inbox": [{"id": "i1", "title": "ask", "createdAt": "2026-12-28", "kind": "question", "status": "open", "topic": "scope", "planId": "p1"},
              {"id": "i2", "text": "body", "createdAt": "2026-12-27", "sessionId": "s1"}],
}


class Store:
    def get(self, path):
        return None  # no settings row: the default project is kai

    def find(self, coll, with_id=False, **kw):
        return [{**d, "__id": d["id"]} if with_id else dict(d) for d in DOCS[coll]]


def test_sessions_are_whole_slim_and_newest_first():
    got = filter_rows(Store(), "sessions")
    rows = got["rows"]
    assert len(rows) == 602 and [r["id"] for r in rows[:2]] == ["s2", "s1"]  # more than the 500 cap of a search
    assert rows[1] == {"id": "s1", "t": "one two", "at": "2026-12-28T02:00:00+00:00", "workType": "cc", "machine": "box", "cwd": "K:/x",
                       "models": ["fable", "opus"], "subagents": 2, "costUsd": 1.5, "project": "game", "running": True, "held": False,
                       "byHand": True, "personal": False}
    assert len(rows[0]["t"]) == TITLE and rows[0]["project"] == "" and rows[0]["models"] == []


def test_a_run_takes_its_plans_project_then_its_own_then_its_sessions():
    by = {r["id"]: r for r in filter_rows(Store(), "runs")["rows"]}
    assert by["r1"]["project"] == "dash" and by["r1"]["mode"] == "auto" and by["r1"]["t"] == "do it"
    assert by["r2"]["project"] == "game" and by["r2"]["t"] == "head"  # no plan, no own: the session's
    assert by["r3"]["project"] == "own" and by["r3"]["t"] == "stop"
    assert by["r4"]["project"] == "kai"  # a plan with no project is in the default project
    assert by["r5"]["project"] == ""  # a plan that is gone decides nothing
    assert filter_rows(Store(), "runs")["plans"] == {"p1": "First plan", "p2": ""} and filter_rows(Store(), "sessions")["plans"] == {}


def test_inbox_rows_and_the_usage_door():
    by = {r["id"]: r for r in filter_rows(Store(), "inbox")["rows"]}
    assert by["i1"]["project"] == "dash" and by["i1"]["topic"] == "scope" and by["i2"]["project"] == "game" and by["i2"]["t"] == "body"
    u = UsageCheck(None, None)
    with pytest.raises(ValueError):
        u.answer({"what": "filter", "list": "inbox"})  # no store: refused
    u.store = Store()
    assert u.answer({"what": "filter", "list": "inbox"})["list"] == "inbox"
    with pytest.raises(ValueError):
        u.answer({"what": "filter", "list": "plans"})
