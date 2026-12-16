"""Approval titles show the call's purpose (the owner, 2026-12-16: "I want to see the title as purpose, not Allow Bash")."""

from agent_bridge.approvaltitle import purpose


def test_owner_examples_keep_the_sessions_words():
    assert purpose("Bash", {"command": "rm -rf K:/tmp/x", "description": "remove temp to clean storage"}) == "Remove temp to clean storage"
    assert purpose("Bash", {"command": "git rm -r data", "description": "Remove committed data"}) == "Remove committed data"
    assert purpose("PowerShell", {"command": "x", "description": "Stop the old bridge"}) == "Stop the old bridge"


def test_no_title_says_allow_or_asks():
    for tool, call in [("Bash", {"command": "ls"}), ("Edit", {"file_path": "K:/a/Inbox.tsx"}), ("mcp__agent-inbox__plan_start", {}),
                       ("WebFetch", {"url": "https://example.com/a"}), ("Weird", None), ("run_command", {"program": "C:/py/python.exe", "args": ["p.py"]})]:
        t = purpose(tool, call)
        assert t and not t.startswith("Allow") and not t.endswith("?"), t


def test_read_from_the_call_when_no_words():
    assert purpose("Edit", {"file_path": "K:\\a\\web\\Inbox.tsx"}) == "Edit Inbox.tsx"
    assert purpose("Write", {"file_path": "K:/a/notes.md"}) == "Write notes.md"
    assert purpose("write_file", {"path": "K:/a/n.md", "content": "x"}) == "Write n.md"
    assert purpose("run_command", {"program": "C:/py/python.exe", "args": ["p.py", "-q"]}) == "Run python.exe p.py -q"
    assert purpose("WebFetch", {"url": "https://example.com/a"}) == "Read the page example.com"
    assert purpose("Bash", {"command": "git status\ngit log"}) == "Run git status"
    assert purpose("mcp__agent-inbox__plan_start", {}) == "Agent-inbox: plan start"


def test_long_words_are_one_short_line():
    t = purpose("Bash", {"description": "a " * 200})
    assert len(t) <= 120 and "\n" not in t
