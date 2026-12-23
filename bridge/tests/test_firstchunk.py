"""firstchunk.py: the time from the prompt's hand-over to the run's first content_block_delta stream event."""

import json
import time

from agent_bridge.firstchunk import FirstChunk, is_chunk

DELTA = json.dumps({"type": "stream_event", "event": {"type": "content_block_delta", "delta": {"text": "Hi"}}})
INIT = json.dumps({"type": "system", "subtype": "init"})
QUOTE = json.dumps({"type": "user", "message": {"content": "the words content_block_delta in a tool result"}})


def test_is_chunk_takes_only_the_stream_event():
    assert is_chunk(DELTA.encode()) and not is_chunk(INIT.encode()) and not is_chunk(QUOTE.encode())
    assert not is_chunk(b'{"type":"stream_event","event":{"type":"content_block_delta"')  # half a line


def test_first_chunk_time_once_and_none_without_a_chunk(tmp_path):
    now = [100.0]
    fc = FirstChunk(tmp_path, clock=lambda: now[0], thread=False)
    fc.watch("r1")
    fc.watch("r2")
    fc.look()  # no file yet: nothing, no error
    out = tmp_path / "r1.out"
    out.write_text(INIT + "\n" + QUOTE + "\n" + DELTA[:20], encoding="utf-8")
    now[0] = 101.0
    fc.look()
    assert fc.found == {}  # the delta's line is not whole yet
    with open(out, "a", encoding="utf-8") as f:
        f.write(DELTA[20:] + "\n" + DELTA + "\n")
    now[0] = 102.5
    fc.look()
    now[0] = 109.0
    assert fc.take("r1") == 2500 and fc.take("r1") is None
    (tmp_path / "r2.out").write_text(INIT + "\n", encoding="utf-8")
    assert fc.take("r2") is None and fc.w == {}


def test_the_thread_finds_it_and_stops(tmp_path):
    fc = FirstChunk(tmp_path, every=0.02)
    (tmp_path / "r1.out").write_text("", encoding="utf-8")
    fc.watch("r1")
    time.sleep(0.15)
    with open(tmp_path / "r1.out", "a", encoding="utf-8") as f:
        f.write(DELTA + "\n")
    for _ in range(100):
        if fc.found:
            break
        time.sleep(0.02)
    ms = fc.take("r1")
    assert ms is not None and 100 <= ms < 2000
    time.sleep(0.1)
    assert fc.thread is None
