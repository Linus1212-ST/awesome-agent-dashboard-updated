"""Fix C of the flow rating (the owner, 2026-12-22: "do B C F fixes"): a new command ends the wait between two rounds."""
import threading
import time

from agent_bridge.localdb import LocalStore
from agent_bridge.wake import Wake


class Clock:
    """A clock the sleeps move, so a wait costs no real time."""

    def __init__(self):
        self.t, self.sleeps = 0.0, []

    def now(self):
        return self.t

    def sleep(self, s):
        self.sleeps.append(s)
        self.t += s


def wake_on(store, acted=(), machine="PC"):
    k = Clock()
    mine = lambda c: c.get("status") == "new" and c.get("machine") == machine and c.get("id") not in acted
    return Wake(store, mine, tick=0.25, sleep=k.sleep, clock=k.now), k


def new(store, cid, **f):
    store.put_many({f"commands/{cid}": {"id": cid, "machine": "PC", "status": "new", "action": "start", **f}})


def test_an_idle_wait_takes_the_whole_round(tmp_path):
    store = LocalStore(tmp_path / "d.sqlite")
    w, k = wake_on(store)
    assert w.wait(5) == 5 and len(k.sleeps) == 20  # one look every 0.25 s


def test_a_new_command_ends_the_wait_at_the_next_look(tmp_path):
    store = LocalStore(tmp_path / "d.sqlite")
    w, k = wake_on(store)
    w.wait(1)  # the first wait only notes where the change log stands
    new(store, "c1")
    assert w.wait(5) == 0  # seen at the first look: the round starts at once
    assert w.wait(5) == 5  # the same command never ends a second wait


def test_a_command_that_arrived_during_the_round_ends_the_next_wait(tmp_path):
    store = LocalStore(tmp_path / "d.sqlite")
    w, k = wake_on(store)
    w.wait(1)
    new(store, "c1")  # written while the round worked, after it read its commands
    assert w.wait(5) == 0


def test_other_writes_never_end_the_wait(tmp_path):
    store = LocalStore(tmp_path / "d.sqlite")
    new(store, "c0")
    w, k = wake_on(store, acted={"c9"})
    w.wait(1)
    store.update("commands/c0", {"status": "running", "headline": {"now": "works"}})  # a run's own writes
    new(store, "c8", machine="Other")  # another box's command
    new(store, "c9")  # acted on already (the round wrote it itself)
    new(store, "c7", status="waiting")  # a waiting command is asked again each round, as before
    store.put_many({"inbox/i1": {"id": "i1", "status": "open"}})
    assert w.wait(5) == 5


def test_a_database_that_does_not_answer_gives_the_plain_wait(tmp_path):
    class Down:
        def seq(self, collection=""):
            raise SystemExit("The database host does not answer")

    k = Clock()
    assert Wake(Down(), lambda c: True, sleep=k.sleep, clock=k.now).wait(5) == 5 and k.sleeps == [5]


def test_the_real_wait_ends_within_a_look_of_the_write(tmp_path):
    store = LocalStore(tmp_path / "d.sqlite")
    w = Wake(store, lambda c: c.get("status") == "new")
    w.wait(0.01)
    at = {}
    def press():
        time.sleep(0.6)
        at["sent"] = time.monotonic()
        new(store, "c1")
    threading.Thread(target=press).start()
    waited = w.wait(5)
    late = time.monotonic() - at["sent"]
    assert 0.5 < waited < 1.5 and late < 0.5, (waited, late)
