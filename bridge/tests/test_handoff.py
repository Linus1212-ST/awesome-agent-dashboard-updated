import json

from agent_bridge.handoff import handoff_prompt, last_call, last_context, should_fresh, should_fresh_idle


def test_last_context_is_the_last_turns_input(tmp_path):
    p = tmp_path / "s.jsonl"
    lines = [
        {"type": "user", "message": {"content": "q"}},
        {"type": "assistant", "message": {"usage": {"input_tokens": 10, "cache_read_input_tokens": 1000, "cache_creation_input_tokens": 50}}},
        {"type": "assistant", "message": {"usage": {"input_tokens": 5, "cache_read_input_tokens": 400000, "cache_creation_input_tokens": 0}}},
        {"type": "assistant", "message": {"content": [{"type": "text", "text": "no usage line"}]}},
    ]
    p.write_text("\n".join(json.dumps(x) for x in lines) + "\n", encoding="utf-8")
    assert last_context(p) == 400005
    assert last_context(tmp_path / "missing.jsonl") == 0


def test_should_fresh_rule():
    assert should_fresh("always", 10, 300000) and not should_fresh("never", 10 ** 7, 300000)
    assert should_fresh("auto", 300001, 300000) and not should_fresh("auto", 300000, 300000)
    assert not should_fresh("auto", 10 ** 7, 0)  # the rule is off


def test_should_fresh_idle_rule():
    # plan 5932c351 o8 (the owner, 2026-11-22): idle over 1 hour and context over 200k, both
    now = 1_000_000.0
    assert should_fresh_idle("auto", 200_001, now - 3601, now)
    assert not should_fresh_idle("auto", 200_000, now - 3601, now)  # not over 200k
    assert not should_fresh_idle("auto", 900_000, now - 3600, now)  # not over 1 hour
    assert not should_fresh_idle("never", 900_000, now - 9999, now)
    assert not should_fresh_idle("auto", 900_000, 0.0, now)  # a log with no time


def test_last_call_gives_the_time_of_the_last_usage(tmp_path):
    p = tmp_path / "s.jsonl"
    p.write_text('{"type":"assistant","timestamp":"1970-01-01T00:01:40Z","message":{"usage":{"cache_read_input_tokens":7}}}\n'
                 '{"type":"user","timestamp":"1970-01-01T09:00:00Z","message":{"content":"x"}}\n', encoding="utf-8")
    assert last_call(p) == (7, 100.0) and last_call(tmp_path / "none.jsonl") == (0, 0.0)


def test_handoff_prompt_holds_the_last_turns_the_plan_and_the_message():
    turns = [{"n": i, "at": f"t{i}", "prompt": f"ask {i}", "text": "reply " + "x" * 3000} for i in range(1, 10)]
    text = handoff_prompt("old-sid", "K:/logs/old.jsonl", turns, "carry on with s3", plan_id="plan1", context=412345)
    assert "continues session old-sid" in text and "412,345 tokens" in text and "K:/logs/old.jsonl" in text
    assert "### turn 4" in text and "### turn 3" not in text  # the last six turns
    assert 'plan_id="plan1"' in text and text.rstrip().endswith("carry on with s3")
    assert len(text) < 30000
    assert "## Plan" not in handoff_prompt("s", "l", [], "m")


def test_handoff_carries_the_plans_rules_lessons_and_the_feedback_log():
    """G3 (the owner, 2026-11-18: "all 5 gap, fix one by one"): a fresh session keeps the plan's rules and lessons."""
    parts = {"rules": [{"rule": "no clipping", "source": "owner 2026-10-22"}],
             "lessons": [{"lesson": "measure, never guess", "taughtBy": "s4", "appliedIn": "s5"}]}
    text = handoff_prompt("s", "l", [], "go", plan_id="p1", plan_parts=parts)
    assert "- rule: no clipping (source: owner 2026-10-22)" in text
    assert "- lesson: measure, never guess (taught by: s4)" in text
    assert "OWNER_FEEDBACK.md" in text and text.endswith("## The owner's message now\ngo")
    assert "rules and lessons" not in handoff_prompt("s", "l", [], "go", plan_id="p1", plan_parts={"rules": []})


def test_handoff_keeps_every_turn_whole_and_leaves_out_older_ones_by_name():
    # P11 (the owner, 2026-12-13: "do P11"): no reply or prompt is cut with "…"; older turns over the budget are named
    from agent_bridge import handoff as h
    long = "word " * 3000  # 15,000 characters, more than one sixth of the budget
    turns = [{"n": i, "at": "t", "prompt": f"ask {i} " + "p" * 2500, "text": f"reply {i} " + long} for i in range(1, 7)]
    out = handoff_prompt("old", "log.jsonl", turns, "now")
    assert "…" not in out
    assert out.count(long.strip()) == 1  # the newest turn whole; the next one would pass the budget
    assert "### turn 6" in out and "### turn 5" not in out
    assert "left out whole" in out and "1, 2, 3, 4, 5." in out
    assert len(out) <= h.SHOWN  # Sessions shows it whole


def test_handoff_newest_turn_goes_in_even_over_the_budget():
    from agent_bridge import handoff as h
    big = "x " * h.HANDOFF_CHARS
    out = handoff_prompt("old", "log.jsonl", [{"n": 1, "prompt": "a", "text": "small"}, {"n": 2, "prompt": "b", "text": big}], "now")
    assert big.strip() in out and "### turn 1" not in out and "left out whole" in out and "…" not in out


def test_p13_fresh_message_reads_owner_prompts_whole(tmp_path):
    # P13 (the owner, 2026-12-13: "A: read prompts whole"): runs.py read the turns with a 2,000 cap, so a handoff still
    # showed "The owner asked: Plan this with the owne…" on Sessions after P11.
    import inspect

    from agent_bridge import runs
    from agent_bridge.texts import NO_CAP, turns_of

    src = inspect.getsource(runs.Runner._fresh_message) if hasattr(runs, "Runner") else inspect.getsource(runs)
    assert "turns_of(path, NO_CAP)" in src and "turns_of(path, 2000)" not in src
    long = "Plan this with the owner. " + "x" * 5000 + " END"
    p = tmp_path / "s.jsonl"
    p.write_text("\n".join(json.dumps(x) for x in [
        {"type": "user", "message": {"content": long}},
        {"type": "assistant", "message": {"id": "a", "content": [{"type": "text", "text": "ok"}]}},
    ]) + "\n", encoding="utf-8")
    out = handoff_prompt("old", str(p), turns_of(p, NO_CAP), "now")
    assert long in out and "owne…" not in out


def test_handoff_names_the_feedback_log_by_path_and_the_old_sessions_skills(tmp_path):
    # the owner, 2026-12-22 ("Handoff has no log path and no skill name": "go do all 3")
    from agent_bridge.handoff import handoff_hints

    work, other, skills = tmp_path / "work", tmp_path / "other", tmp_path / "skills"
    for d in (work / "docs", other, skills / "office-view", skills / "exp-code"):
        d.mkdir(parents=True)
    (work / "docs" / "OWNER_FEEDBACK.md").write_text("own", encoding="utf-8")
    (other / "OWNER_FEEDBACK.md").write_text("used", encoding="utf-8")
    for n in ("office-view", "exp-code"):
        (skills / n / "SKILL.md").write_text("s", encoding="utf-8")
    use = lambda name, **inp: {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": name, "input": inp}]}}
    log = tmp_path / "s.jsonl"
    log.write_text("\n".join(json.dumps(x) for x in [
        use("Read", file_path=str(other / "OWNER_FEEDBACK.md")),
        use("Bash", command=f'tail -5 "{other / "OWNER_FEEDBACK.md"}"'),
        use("Read", file_path=str(tmp_path / "gone" / "OWNER_FEEDBACK.md")),  # not on disk: never named
        use("Skill", skill="office-view"),
        use("Skill", skill="no-such-skill"),
        use("Edit", file_path="C:/Users/x/.claude/skills/exp-code/SKILL.md"),
        {"type": "user", "message": {"content": "C:/Users/x/.claude/skills/ui-ux/SKILL.md"}},  # only tool calls count
    ]) + "\n", encoding="utf-8")
    logs, named = handoff_hints(log, str(work), skills)
    assert logs == [str(other / "OWNER_FEEDBACK.md"), str(work / "docs" / "OWNER_FEEDBACK.md")]  # most used, then the folder's own
    assert named == ["office-view", "exp-code"]
    out = handoff_prompt("old", str(log), [], "now", feedback=logs, skills=named)
    assert f"(OWNER_FEEDBACK.md) at {logs[0]} and {logs[1]}," in out
    assert "load each with the Skill tool before building: office-view, exp-code." in out
    assert handoff_hints(tmp_path / "missing.jsonl", str(tmp_path)) == ([], [])
    plain = handoff_prompt("old", "l", [], "now")  # no hints: the old text, no skills section
    assert "(OWNER_FEEDBACK.md), as the owner's global rules say" in plain and "The skills of this work" not in plain
