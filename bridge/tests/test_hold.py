"""The owner's hold (2026-12-13): "close the inbox message and the question along with it will be on hold", for later
phases, shown back when the plan goes on. The page sets the questions "held" with a phase (data.ts holdQuestions);
the bridge opens them again when the plan moves to that phase, and a held question is never re-asked or waited on."""

from agent_bridge.inbox import Inbox, release_held, repeat_of
from test_inbox import FakeStore
from test_phases import PARTS


def held_question(store, pid, qid, phase, title="Hero fantasy"):
    store.put_many({f"inbox/{qid}": {"id": qid, "kind": "question", "planId": pid, "title": title, "status": "held",
                                     "held": {"phase": phase, "at": "t", "from": "r1"}, "reviewId": "r1"}})


def test_a_phase_move_brings_back_only_the_questions_held_for_that_phase():
    store = FakeStore()
    ib = Inbox(store, "PC", [], "s1", "/x")
    pid = ib.plan_start("p", parts=PARTS)
    held_question(store, pid, "q1", "verify")
    held_question(store, pid, "q2", "optimize", title="Other")
    ib.plan_version(pid, "", "to verify", phase="verify", order="go to Verify")
    q1, q2 = store.docs["inbox/q1"], store.docs["inbox/q2"]
    assert q1["status"] == "open" and q1["held"] is None and q1["unheld"]["phase"] == "verify" and q1["unheld"]["back"]
    assert q2["status"] == "held" and q2["held"]["phase"] == "optimize"


def test_a_plain_version_in_the_same_phase_brings_nothing_back():
    store = FakeStore()
    ib = Inbox(store, "PC", [], "s1", "/x")
    pid = ib.plan_start("p", parts=PARTS)
    held_question(store, pid, "q1", "explore")
    ib.plan_version(pid, "", "same phase", parts=PARTS)
    assert store.docs["inbox/q1"]["status"] == "held"
    assert release_held(store, pid, "explore") == ["q1"]  # the move itself is what brings it back


def test_a_held_question_is_never_asked_again():
    store = FakeStore()
    held_question(store, "p1", "q1", "verify")
    why = repeat_of(store, "p1", ["Hero fantasy"])
    assert "on hold until the verify phase" in why and "q1" in why
    assert repeat_of(store, "p1", ["Something new"]) == ""
