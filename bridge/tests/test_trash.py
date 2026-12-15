"""The trash (the owner, 2026-12-15: "Xoá mềm có thùng rác 7 ngày cho các bảng moneyEntries, plans, records, inbox":
"có option xóa vĩnh viễn")."""

import pytest

from agent_bridge.dataapi import DataApi, SWEEP_SECONDS, TRASH_DAYS
from agent_bridge.localdb import LocalStore


@pytest.fixture
def api(tmp_path):
    now = [1_000_000.0]
    store = LocalStore(tmp_path / "data.sqlite")
    return DataApi(store, sleep=lambda s: None, clock=lambda: now[0]), store, now


def test_delete_of_a_trash_collection_goes_to_the_trash(api):
    a, s, _ = api
    s.put_many({"plans/p1": {"title": "P"}, "inbox/i1": {"title": "Q"}, "records/r1": {"t": 1}})
    for p in ("plans/p1", "inbox/i1", "records/r1"):
        assert a.answer({"op": "delete", "path": p})["ok"]
        assert s.get(p) is None
    rows = s.find("trash", [], "", True, 0)
    assert len(rows) == 3 and {r["paths"][0] for r in rows} == {"plans/p1", "inbox/i1", "records/r1"}


def test_other_collections_and_forever_delete_at_once(api):
    a, s, _ = api
    s.put_many({"planSteps/x": {"a": 1}, "plans/p1": {"a": 1}})
    a.answer({"op": "delete", "path": "planSteps/x"})
    a.answer({"op": "delete", "path": "plans/p1", "forever": True})
    assert s.get("planSteps/x") is None and s.get("plans/p1") is None
    assert s.find("trash", [], "", True, 0) == []


def test_a_record_with_its_links_is_one_entry_and_restores_whole(api):
    a, s, _ = api
    s.put_many({"plans/p1": {"title": "P"}, "planSteps/s1": {"planId": "p1"}, "inbox/i1": {"planId": "p1"}})
    a.answer({"op": "trash", "id": "g1", "paths": ["plans/p1", "planSteps/s1"], "label": "P"})
    a.answer({"op": "trash", "id": "g1", "paths": ["inbox/i1"]})  # a second call joins the same entry
    e = s.get("trash/g1")
    assert e["count"] == 3 and e["label"] == "P"
    assert all(s.get(p) is None for p in ("plans/p1", "planSteps/s1", "inbox/i1"))
    r = a.answer({"op": "restore", "id": "g1"})
    assert r["ok"] and len(r["paths"]) == 3
    assert s.get("planSteps/s1") == {"planId": "p1"} and s.get("trash/g1") is None


def test_batch_deletes_go_to_one_entry(api):
    a, s, _ = api
    s.put_many({"inbox/a": {"n": 1}, "inbox/b": {"n": 2}, "commands/c": {"n": 3}})
    a.answer({"op": "batch", "trash": "b1", "writes": [{"op": "delete", "path": "inbox/a"}, {"op": "delete", "path": "inbox/b"},
                                                     {"op": "delete", "path": "commands/c"}]})
    assert s.get("trash/b1")["count"] == 2 and s.get("commands/c") is None


def test_purge_deletes_for_good_and_queues_the_plan_folder(api):
    a, s, _ = api
    s.put_many({"plans/p1": {"title": "P", "machine": "M", "cwd": "K:/w"}})
    a.answer({"op": "trash", "id": "g", "paths": ["plans/p1"]})
    assert a.answer({"op": "purge", "id": "g"}) == {"ok": True, "folders": 1}
    assert s.get("trash/g") is None and s.get("plans/p1") is None
    cmd = s.find("commands", [], "", True, 0)[0]
    assert cmd["action"] == "delete_plan_files" and cmd["plan"] == "p1" and cmd["machine"] == "M"


def test_entries_older_than_seven_days_are_purged(api):
    a, s, now = api
    s.put_many({"records/r": {"t": 1}})
    a.answer({"op": "delete", "path": "records/r"})
    now[0] += TRASH_DAYS * 86400 - 10
    a.answer({"op": "count", "coll": "trash"})
    assert len(s.find("trash", [], "", True, 0)) == 1  # 7 days not over yet
    now[0] += SWEEP_SECONDS
    a.answer({"op": "count", "coll": "trash"})
    assert s.find("trash", [], "", True, 0) == []


def test_trash_ids_and_paths_are_checked(api):
    a, s, _ = api
    with pytest.raises(ValueError):
        a.answer({"op": "trash", "id": "../x", "paths": ["inbox/a"]})
    with pytest.raises(ValueError):
        a.answer({"op": "trash", "paths": ["trash/x"]})
    assert a.answer({"op": "restore", "id": "nope"})["ok"] is False


def test_linked_records_of_any_collection_join_by_trash_id_and_meta_deleted_is_cleared(api):
    a, s, _ = api
    s.put_many({"sessions/s1": {"t": 1}, "planSteps/x": {"p": 1}, "meta/deleted": {"paths": {"sessions/s1": "d", "sessions/o": "d"}}})
    a.answer({"op": "batch", "writes": [{"op": "delete", "path": "sessions/s1", "trash": "g9", "label": "S"},
                                        {"op": "delete", "path": "planSteps/x", "trash": "g9"}]})
    assert s.get("trash/g9")["count"] == 2 and s.get("trash/g9")["label"] == "S"
    a.answer({"op": "delete", "path": "planSteps/y", "trash": "g9"})  # gone already: nothing added
    a.answer({"op": "restore", "id": "g9"})
    assert s.get("sessions/s1") == {"t": 1} and s.get("meta/deleted")["paths"] == {"sessions/o": "d"}
