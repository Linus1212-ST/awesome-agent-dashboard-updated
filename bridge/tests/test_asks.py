"""The question inside a KB record (asks.py; the owner, 2026-12-29: "improve it by save the question inside so next
time query can understand what is the question and what is my answer"). Its checks, one per pick: a record that names
an answered question holds the question whole; the same question on another plan is another record; the same answer
again makes no second record; a changed answer wins, keeps the old one, and tells the owner once; the older answer can
be put back; the stored records are planned before they are written."""

import pytest

from agent_bridge import asks
from agent_bridge.localdb import LocalStore
from agent_bridge.records import Records, import_feedback
from test_records import fake_embed

Q1, Q2, Q3, Q4 = "a" * 20, "b" * 20, "c" * 20, "d" * 20


def question(store, qid, choice, at, plan="p1", text="What will you look at to say it is done?", title="Done means", note="", **more):
    store.put_many({f"inbox/{qid}": {
        "id": qid, "kind": "question", "title": title, "text": text, "planId": plan, "sessionId": "s1",
        "options": [{"label": "Page + one real big job", "detail": "a page and a job"}, {"label": "Table + live list", "detail": "a table"}],
        "recommended": 0, "status": "delivered", "createdAt": at, "answer": {"choice": choice, "text": note, "at": at}, **more}})


@pytest.fixture
def rec(tmp_path):
    r = Records(LocalStore(tmp_path / "db.sqlite"), fake_embed, by="s1")
    r.told = []
    r.notify = lambda doc, old, new: r.told.append((doc["id"], asks.answer_line(old), asks.answer_line(new)))
    return r


def test_a_record_that_names_a_question_holds_the_question_whole(rec):
    question(rec.store, Q1, "Page + one real big job", "2026-12-16T01:00:00Z")
    rid = rec.add("dec", "Done is judged on the page and one real big job", words_=f'(question {Q1[:8]}) "Page + one real big job"')
    ask = rec.get(rid)["ask"]
    assert ask["question"] == "What will you look at to say it is done?" and ask["title"] == "Done means"
    assert [o["label"] for o in ask["options"]] == ["Page + one real big job", "Table + live list"]
    assert ask["about"] == {"plan": "p1", "session": "s1"} and ask["recommended"] == "Page + one real big job"
    assert ask["now"]["choice"] == "Page + one real big job" and ask["now"]["item"] == Q1 and len(ask["asks"]) == 1
    short = asks.short(rec.get(rid))
    assert short["answer"] == "Page + one real big job" and short["asked"] == 1 and "before" not in short
    # a search by the question's own words finds the record, though its text holds none of them
    assert rec.search("what will you look at")["results"][0]["id"] == rid
    assert "the owner answered \"Page + one real big job\"" in asks.line(rec.get(rid))


def test_the_same_text_on_another_plan_is_another_question(rec):
    question(rec.store, Q1, "Page + one real big job", "2026-12-16T01:00:00Z", plan="p1")
    question(rec.store, Q2, "Table + live list", "2026-12-16T02:00:00Z", plan="p2")
    a = rec.add("dec", "Plan one: the page and one real big job", words_=f'(question {Q1}) "Page + one real big job"')
    b = rec.add("dec", "Plan two: the table and the live list", words_=f'(question {Q2}) "Table + live list"', new=True)
    assert a != b and rec.told == [] and not rec.get(a)["ask"]["before"] and not rec.get(b)["ask"]["before"]


def test_the_same_answer_again_makes_no_second_record(rec):
    question(rec.store, Q1, "Page + one real big job", "2026-12-16T01:00:00Z")
    question(rec.store, Q2, "Page + one real big job", "2026-12-20T01:00:00Z")
    a = rec.add("dec", "Done is the page and one real big job", words_=f'(question {Q1}) "Page + one real big job"')
    # the same answer of the same ask written by a second writer (the log import after the session's own record)
    assert rec.add("dec", "The owner picked the page and a big job", words_=f'(question {Q1}) "Page + one real big job"') == a
    assert "written again" in rec.last
    # the same question asked again, the same answer
    assert rec.add("dec", "Asked again: still the page and one real big job", words_=f'(question {Q2}) "Page + one real big job"') == a
    r = rec.get(a)
    assert len(rec.all("dec")) == 1 and [x["item"] for x in r["ask"]["asks"]] == [Q1, Q2] and r["ask"]["before"] == []
    assert [s["text"] for s in r["ask"]["asks"][0]["said"]] == ["Done is the page and one real big job", "The owner picked the page and a big job"]
    assert r["text"] == "Done is the page and one real big job" and len(r["versions"]) == 1 and rec.told == []
    assert asks.short(r)["asked"] == 2


def test_a_changed_answer_wins_keeps_the_old_one_and_tells_the_owner(rec):
    question(rec.store, Q1, "Page + one real big job", "2026-12-16T01:00:00Z")
    question(rec.store, Q2, "Table + live list", "2026-12-20T01:00:00Z")
    a = rec.add("dec", "Done is the page and one real big job", words_=f'(question {Q1}) "Page + one real big job"')
    assert rec.add("dec", "Done is now the table and the live list", words_=f'(question {Q2}) "Table + live list"') == a
    r = rec.get(a)
    assert r["text"] == "Done is now the table and the live list" and len(r["versions"]) == 2
    assert r["versions"][0]["text"] == "Done is the page and one real big job" and "changed the answer" in r["versions"][1]["note"]
    assert r["ask"]["now"]["choice"] == "Table + live list" and [b["choice"] for b in r["ask"]["before"]] == ["Page + one real big job"]
    assert rec.told == [(a, "Page + one real big job", "Table + live list")]
    assert asks.short(r)["before"] == ["2026-12-16: Page + one real big job"] and "before \"Page + one real big job\"" in asks.line(r)
    title, body = asks.note_text(r, r["ask"]["before"][0], r["ask"]["now"])
    assert "Done means" in title and "Before (2026-12-16" in body and "Now (2026-12-20" in body and a in body
    # the owner takes it back: his words are needed, the older answer and its text lead again
    with pytest.raises(ValueError):
        rec.edit(a, note="answer back")
    assert rec.edit(a, note="answer back", words_='"put it back"') == 3
    r = rec.get(a)
    assert r["ask"]["now"]["choice"] == "Page + one real big job" and r["text"] == "Done is the page and one real big job"
    assert [b["choice"] for b in r["ask"]["before"]] == ["Table + live list"] and len(r["versions"]) == 3


def test_an_older_answer_that_arrives_late_does_not_win(rec):
    question(rec.store, Q1, "Page + one real big job", "2026-12-16T01:00:00Z")
    question(rec.store, Q2, "Table + live list", "2026-12-20T01:00:00Z")
    a = rec.add("dec", "Done is now the table and the live list", words_=f'(question {Q2}) "Table + live list"')
    assert rec.add("dec", "Done is the page and one real big job", words_=f'(question {Q1}) "Page + one real big job"') == a
    r = rec.get(a)
    assert r["ask"]["now"]["choice"] == "Table + live list" and [b["choice"] for b in r["ask"]["before"]] == ["Page + one real big job"]
    assert r["text"] == "Done is now the table and the live list" and rec.told == []


def test_a_note_is_part_of_the_answer(rec):
    question(rec.store, Q1, "Table + live list", "2026-12-16T01:00:00Z")
    question(rec.store, Q2, "Table + live list", "2026-12-20T01:00:00Z", note="only on the phone")
    a = rec.add("dec", "Done is the table and the live list", words_=f'(question {Q1}) "Table + live list"')
    assert rec.add("dec", "The table, on the phone only", words_=f'(question {Q2}) "Table + live list", note "only on the phone"') == a
    assert rec.told == [(a, "Table + live list", "Table + live list; note: only on the phone")]


def test_a_record_that_only_mentions_a_question_joins_nothing(rec):
    question(rec.store, Q1, "Page + one real big job", "2026-12-16T01:00:00Z")
    question(rec.store, Q2, "Table + live list", "2026-12-20T01:00:00Z", text="Which list?", title="List")
    a = rec.add("dec", "Done is the page and one real big job", words_=f'(question {Q1}) "Page + one real big job"')
    f = rec.add("find", f"The page of question {Q1[:8]} sat 9 screens down")           # a finding: reads the question only
    d = rec.add("dec", f"Question {Q1[:10]} was asked from the phone", new=True)        # a decision that quotes no pick
    m = rec.add("dec", f'Two picks: {Q1} "Page + one real big job" and {Q2} "Table + live list"', new=True)  # names two
    assert len({a, f, d, m}) == 4
    assert rec.get(f)["ask"]["key"] == "" and rec.get(d)["ask"]["key"] == "" and rec.get(m)["ask"]["key"] == ""
    assert [x["item"] for x in rec.get(m)["askMore"]] == [Q2] and asks.short(rec.get(m))["more"][0]["answer"] == "Table + live list"
    assert "may not be the record of its answer" in asks.short(rec.get(f))["note"] and asks.line(rec.get(f)) == ""
    assert len(rec.get(a)["ask"]["asks"]) == 1
    # an open question, a result card and a hash that is no question give nothing
    rec.store.put_many({f"inbox/{Q3}": {"id": Q3, "kind": "question", "title": "Open", "text": "Still open?", "status": "open"},
                        f"inbox/{Q4}": {"id": Q4, "kind": "result", "title": "A card", "answer": {"choice": "ok"}}})
    assert "ask" not in rec.get(rec.add("dec", f"Commit 0e743370 on review {Q4} while {Q3} waits", new=True))


def test_a_log_row_that_joined_a_record_is_not_imported_again(rec, tmp_path):
    question(rec.store, Q1, "Page + one real big job", "2026-12-16T01:00:00Z")
    a = rec.add("dec", "Done is the page and one real big job", words_=f'(question {Q1}) "Page + one real big job"')
    log = tmp_path / "OWNER_FEEDBACK.md"
    log.write_text(f'- 2026-12-17, the owner (question {Q1}): "Page + one real big job". Meaning: (pick) the page and a real job.\n', encoding="utf-8")
    assert import_feedback(rec, log, "dashboard") == (1, 0)
    assert len(rec.all("dec")) == 1 and len(rec.get(a)["importKeys"]) == 1 and len(rec.get(a)["ask"]["asks"][0]["said"]) == 2
    assert import_feedback(rec, log, "dashboard") == (0, 1)
    assert len(rec.get(a)["ask"]["asks"][0]["said"]) == 2


def test_the_stored_records_are_planned_then_filled(rec):
    question(rec.store, Q1, "Page + one real big job", "2026-12-16T01:00:00Z")
    question(rec.store, Q2, "Table + live list", "2026-12-20T01:00:00Z")
    old = Records(rec.store, fake_embed, by="old")
    old_add = lambda *a, **k: old.add(*a, **k, check=False, duplicate_of="")
    import agent_bridge.asks as m
    place, m.place = m.place, lambda *a, **k: ({}, "")  # records as the older code stored them: no question inside
    try:
        a = old_add("dec", "Done is the page and one real big job", words_=f'(question {Q1[:8]}) "Page + one real big job"')
        b = old_add("dec", "The owner picked the page and a big job", words_=f'(question {Q1}) "Page + one real big job"')
        c = old_add("dec", "Done is now the table and the live list", words_=f'(question {Q2}) "Table + live list"')
        d = old_add("dec", "Bridge restarts only on the owner's word")
    finally:
        m.place = place
    questions = rec.store.find("inbox", [("kind", "EQUAL", "question")])
    rows, changed = asks.plan_fill(rec.all(), questions, "2026-12-29T00:00:00+00:00")
    assert [(x["record"], x["action"]) for x in rows] == [(a, "gets its question"), (b, f"joins {a} (written again)"), (c, f"joins {a} (changed)")]
    assert d not in changed and "ask" not in rec.get(a)  # planned in memory: the database holds nothing new
    rec.store.put_many({f"records/{rid}": {k: v for k, v in r.items() if not k.startswith("__")} for rid, r in changed.items()})
    ra, rb, rc = rec.get(a), rec.get(b), rec.get(c)
    assert rb["status"] == "duplicate" and rc["status"] == "duplicate" and rb["links"]["duplicateOf"] == a and ra["links"]["duplicates"] == [b, c]
    assert rb["text"] == "The owner picked the page and a big job" and rc["text"] == "Done is now the table and the live list"
    assert ra["ask"]["now"]["choice"] == "Table + live list" and [x["choice"] for x in ra["ask"]["before"]] == ["Page + one real big job"]
    assert ra["text"] == "Done is now the table and the live list" and ra["versions"][0]["text"] == "Done is the page and one real big job"
    said = [s for x in ra["ask"]["asks"] for s in x["said"]]
    assert [s.get("was", "") for s in said] == ["", b, c] and all(s.get("by") != "fill" for s in said)
    assert asks.plan_fill(rec.all(), questions, "2026-12-29T00:00:00+00:00") == ([], {})  # a second fill changes nothing
