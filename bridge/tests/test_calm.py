"""Fix F of the flow rating (the owner, 2026-12-22: "do B C F fixes"): the one retry after a lost inbox server waits
until this box starts Python fast again (calm.py); the retry itself stays the owner's pick of 2026-11-30."""
import test_runs
from agent_bridge.calm import Calm
from agent_bridge.runs import NO_APPROVAL
from test_lost_server import LOST, lost_setup
from test_runs import cmd, wait_done

OK = test_runs.FAKE  # the fake claude that works, read before a test swaps it for the lost server


class Box:
    """A box whose start times are given, and a clock the test moves."""

    def __init__(self, *ms):
        self.ms, self.t, self.asked = list(ms), 1000.0, 0

    def probe(self):
        self.asked += 1
        return self.ms.pop(0) if len(self.ms) > 1 else self.ms[0]

    def calm(self, **kw):
        return Calm(probe=self.probe, clock=lambda: self.t, threaded=False, **kw)


def test_a_calm_box_goes_at_the_second_ask():
    b = Box(1700)
    c = b.calm()
    assert c.ready("r1") == (False, {"startMs": None, "calmMs": 5000, "waitedS": 0})  # this ask measures
    assert c.ready("r1") == (True, {"startMs": 1700, "calmMs": 5000, "waitedS": 0})


def test_a_loaded_box_waits_and_measures_again_every_20_s():
    b = Box(22933, 14635, 1700)  # the start times of 2026-12-13 and 2026-12-21, then a calm one
    c = b.calm()
    c.ready("r1")
    assert c.ready("r1")[0] is False and b.asked == 1  # 22.9 s: loaded; no second measure before 20 s
    b.t += 20
    assert c.ready("r1")[0] is False and b.asked == 2  # measured again: 14.6 s, still loaded
    assert c.ready("r1")[1]["startMs"] == 14635
    b.t += 20
    c.ready("r1")
    assert c.ready("r1") == (True, {"startMs": 1700, "calmMs": 5000, "waitedS": 40})


def test_after_10_minutes_it_goes_anyway():
    b = Box(30000)
    c = b.calm()
    c.ready("r1")
    b.t += 600
    go, n = c.ready("r1")
    assert go and n["gaveUp"] is True and n["waitedS"] == 600


def test_an_old_measure_never_lets_a_later_retry_go():
    b = Box(1700, 30000)
    c = b.calm()
    c.ready("r1")
    assert c.ready("r1")[0]
    b.t += 300  # a retry made later: the calm measure is from before it
    assert c.ready("r2")[0] is False and b.asked == 2
    assert c.ready("r2")[0] is False


def test_a_measure_that_fails_counts_as_loaded():
    def boom():
        raise OSError("no python")

    c = Calm(probe=boom, clock=lambda: 0.0, threaded=False)
    c.ready("r1")
    assert c.ready("r1") == (False, {"startMs": 60000, "calmMs": 5000, "waitedS": 0})


def test_the_retry_waits_on_a_loaded_box_then_runs(tmp_path, monkeypatch):
    store, runs, work = lost_setup(tmp_path, monkeypatch)
    b = Box(22933, 1700)
    runs.calm = b.calm()
    cmd(store, "c1", action="start", folder=str(work), prompt="hello", createdAt="1")
    first = wait_done(runs, "c1", store)
    assert first["status"] == "failed" and NO_APPROVAL in first["error"]
    rid = first["continuedBy"]
    runs.step()
    runs.step()
    r = store.get(f"commands/{rid}")
    assert (r["status"], r["waitReason"], r["serverWait"]["startMs"]) == ("waiting", "server", 22933)
    assert "pid" not in r  # nothing was started into the load
    (tmp_path / "fake_claude.py").write_text(OK)  # the box is calm again: the server starts
    b.t += 20
    runs.step()
    end = wait_done(runs, rid, store)
    assert end["status"] == "done" and end["serverWait"]["startMs"] == 1700 and not end.get("waitReason")


def test_a_run_that_is_not_the_retry_never_waits(tmp_path, monkeypatch):
    store, runs, work = test_runs.setup(tmp_path, monkeypatch)
    b = Box(30000)
    runs.calm = b.calm()
    cmd(store, "c1", action="start", folder=str(work), prompt="hello")
    runs.step()
    assert store.get("commands/c1")["status"] == "running" and b.asked == 0
    wait_done(runs, "c1", store)
