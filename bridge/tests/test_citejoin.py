"""The KB check's cite line joins the reply it was asked for (citejoin.py; the owner, 2026-12-30, run 034d2ae0:
"I see no output"; "fix and push with joining the reply solution")."""
import json

from agent_bridge.citejoin import KB_STOP_ASK, join
from agent_bridge.runs import parse_result
from agent_bridge.texts import turns_of

ASK = f"Stop hook feedback:\n{KB_STOP_ASK} dec:1572 (the records this prompt got). Add one short line per id."
REPORT = "**Running threads: not stuck**\n- both runs sit inside one long test command"
CITE = "- dec:1572: followed its first half; the second half does not apply."


def stream(*events) -> str:
    return "\n".join(json.dumps(e) for e in events) + "\n"


def said(text, **extra):
    return {"type": "assistant", "message": {"content": [{"type": "text", "text": text}]}, **extra}


def result(text, **extra):
    return {"type": "result", "subtype": "success", "is_error": False, "result": text, **extra}


def test_a_result_that_is_only_the_cite_line_gets_the_reply_before_the_ask():
    out = stream({"type": "system", "subtype": "init"}, said("Checking the runs."), said(REPORT),
                 {"type": "user", "message": {"role": "user", "content": [{"type": "text", "text": ASK}]}},
                 {"type": "system", "subtype": "notification", "key": "stop-hook-error"}, said(CITE), result(CITE))
    assert parse_result(out)["result"] == REPORT + "\n\n" + CITE
    assert parse_result(out)["is_error"] is False


def test_a_result_with_no_ask_stays_as_it_is():
    out = stream(said("Checking the runs."), said(REPORT), result(REPORT))
    assert parse_result(out)["result"] == REPORT
    # the words inside a reply or a tool result are no ask: only the hook's own user line counts
    out = stream(said("the hook says: " + KB_STOP_ASK + " dec:1"), result("short"))
    assert parse_result(out)["result"] == "short"


def test_only_the_asked_turn_is_joined_in_a_live_process_with_more_turns():
    first = [said(REPORT), {"type": "user", "message": {"content": ASK}}, said(CITE), result(CITE)]
    out = stream(*first, said("a later answer"), result("a later answer"))
    assert parse_result(out)["result"] == "a later answer"  # the ask belongs to the turn before
    assert parse_result(stream(*first))["result"] == REPORT + "\n\n" + CITE


def test_a_sub_agent_text_or_a_tool_step_is_never_taken_as_the_reply():
    out = stream(said(REPORT), said("a sub agent's words", parent_tool_use_id="toolu_1"),
                 {"type": "user", "message": {"content": ASK}},
                 {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Read", "input": {}}]}},
                 said(CITE), result(CITE))
    assert parse_result(out)["result"] == REPORT + "\n\n" + CITE


def test_an_answer_that_repeats_the_reply_or_an_error_is_not_doubled():
    whole = REPORT + "\n\n" + CITE
    out = stream(said(REPORT), {"type": "user", "message": {"content": ASK}}, said(whole), result(whole))
    assert parse_result(out)["result"] == whole
    out = stream(said(REPORT), {"type": "user", "message": {"content": ASK}}, result("usage limit", is_error=True))
    assert parse_result(out)["result"] == "usage limit"
    assert join("", CITE) == CITE and join(REPORT, "") == REPORT


def test_the_last_reply_of_a_session_turn_joins_too(tmp_path):
    def line(kind, content, mid=None, **extra):
        m = {"content": content, "model": "m"}
        if mid:
            m["id"] = mid
        return json.dumps({"type": kind, "timestamp": "2026-12-30T02:32:00Z", "message": m, **extra})

    log = tmp_path / "s.jsonl"
    log.write_text("\n".join([
        line("user", "check the running threads"),
        line("assistant", [{"type": "text", "text": "Checking."}], "m1"),
        line("assistant", [{"type": "text", "text": REPORT}], "m2"),
        line("user", ASK, isMeta=True),
        line("assistant", [{"type": "text", "text": CITE}], "m3"),
        line("user", "a second ask"),
        line("assistant", [{"type": "text", "text": "a plain answer"}], "m4"),
        line("user", "a third ask"),
        line("assistant", [{"type": "text", "text": REPORT}], "m5"),
        line("user", ASK, isMeta=True),  # asked, and the session ended with no answer: the reply stays whole
    ]) + "\n", encoding="utf-8")
    turns = turns_of(log)
    assert [t["text"] for t in turns] == [REPORT + "\n\n" + CITE, "a plain answer", REPORT]
