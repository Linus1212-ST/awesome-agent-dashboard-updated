"""The owner's temp (2026-12-15): "the inbox need a status change as temp, so the inbox message still there and no count
for them, the purpose is I want to keep the inbox message for later process". The page sets "temp" (data.ts setTemp);
a temp question is never re-asked and its session may still withdraw it."""

from agent_bridge.inbox import Inbox, repeat_of
from test_inbox import FakeStore


def temp_question(store, pid, qid, title="Hero fantasy", sid="s1"):
    store.put_many({f"inbox/{qid}": {"id": qid, "kind": "question", "planId": pid, "title": title, "status": "temp",
                                     "temp": {"at": "t"}, "sessionId": sid}})


def test_a_temp_question_is_never_asked_again():
    store = FakeStore()
    temp_question(store, "p1", "q1")
    why = repeat_of(store, "p1", ["Hero fantasy"])
    assert "temp" in why and "q1" in why
    assert repeat_of(store, "p1", ["Something else"]) == ""


def test_the_session_can_still_withdraw_a_temp_question():
    store = FakeStore()
    temp_question(store, None, "q1")
    ib = Inbox(store, "PC", [], "s1", "/x")
    out = ib.withdraw("q1", "moot now")
    assert "Not withdrawn" not in out and store.docs["inbox/q1"].get("withdrawn")
