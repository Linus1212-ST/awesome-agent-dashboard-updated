"""A sync state file that cannot be read never stops the watch loop (2026-12-29: a power cut left the file half
zero bytes; every round failed on it and no inbox answer went out)."""
import json

from agent_bridge.sync import State


def _good(tmp_path):
    p = tmp_path / "state-x.json"
    s = State(p)
    s.files["a.jsonl"] = {"offset": 5}
    s.written["sessions/a"] = "h1"
    s.held["sessions/a"] = {"tokens": 7}
    s.save()
    return p


def test_saved_state_reads_back(tmp_path):
    p = _good(tmp_path)
    s = State(p)
    assert s.files == {"a.jsonl": {"offset": 5}} and s.written == {"sessions/a": "h1"} and s.held == {"sessions/a": {"tokens": 7}}
    assert not list(tmp_path.glob("*.tmp")) and not list(tmp_path.glob("*.damaged-*"))


def test_zero_bytes_tail_is_set_aside_and_state_starts_empty(tmp_path, capsys):
    p = _good(tmp_path)
    whole = p.read_bytes()
    p.write_bytes(whole[: len(whole) // 2] + b"\x00" * 64)  # the shape the power cut left
    s = State(p)
    assert s.files == {} and s.written == {} and s.held == {}
    aside = list(tmp_path.glob("state-x.json.damaged-*"))
    assert len(aside) == 1 and aside[0].read_bytes().endswith(b"\x00" * 64)  # the damaged file is kept, whole
    assert not p.exists()
    assert "cannot be read" in capsys.readouterr().out
    s.files["b.jsonl"] = {"offset": 1}
    s.save()  # the next round saves a fresh file and reads it back
    assert State(p).files == {"b.jsonl": {"offset": 1}}


def test_cut_file_bad_utf8_and_wrong_shape_start_empty(tmp_path):
    for i, data in enumerate([b'{"version": 4, "files": {"a"', b"\xff\xfe\x00", b"[1, 2]", b""]):
        p = tmp_path / f"state-{i}.json"
        p.write_bytes(data)
        assert State(p).files == {}
        assert len(list(tmp_path.glob(f"state-{i}.json.damaged-*"))) == 1


def test_old_version_is_not_damage(tmp_path):
    p = tmp_path / "state-old.json"
    p.write_text(json.dumps({"version": 1, "files": {"a": {}}}), encoding="utf-8")
    assert State(p).files == {}
    assert p.exists() and not list(tmp_path.glob("*.damaged-*"))  # read again from the logs, the file stays
