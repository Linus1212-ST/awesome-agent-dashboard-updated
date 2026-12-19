"""A session's title says its last work (the owner, 2026-12-19: "the continue session title is unusable to trace, make
it like continue to work on which task, and the question answered should change the title of the session due to the
last work")."""

from agent_bridge.handoff import handoff_prompt
from agent_bridge.titles import next_title, work_title


def test_handoff_says_continue_and_the_task():
    p = handoff_prompt("38ebbf6c-6a72", "K:/l.jsonl", [{"n": 1, "prompt": "old", "text": "ok"}],
                       "fix the town street flicker\nmore lines", context=400_000)
    assert work_title(p) == "Continue: fix the town street flicker"


def test_answer_changes_the_title():
    one = 'The owner answered your question "Town scenery" on the dashboard. Choice: A + B + C. Note: go'
    assert work_title(one) == "Answered: Town scenery -> A + B + C"
    two = ('The owner answered 2 items; all their answers come together in this message.\n\n'
           'The owner answered your result "Slash v3" on the dashboard. No note.\n\n'
           'The owner answered your question "Sword" on the dashboard. Choice: B.')
    assert work_title(two) == "Answered: Slash v3; Sword -> B"
    assert next_title("Continue: fix flicker", one) == "Answered: Town scenery -> A + B + C"


def test_handoff_of_an_answer():
    p = handoff_prompt("x", "l", [], 'The owner answered your result "Office v6" on the dashboard. Choice: ok.')
    assert work_title(p) == "Answered: Office v6 -> ok".replace("Answered", "Continue: Answered")


def test_notices_keep_the_title_and_go_words_add_to_it():
    assert next_title("Office floor rooms", "<task-notification>\n<task-id>b1</task-id>") == "Office floor rooms"
    assert next_title("Office floor rooms", "While your turn worked, these messages ran in forks of this session") == "Office floor rooms"
    assert next_title("Office floor rooms", "push it\n\n<kb-records>\nKB first\n</kb-records>") == "Office floor rooms · push it"
    assert next_title("Office floor rooms · push it", "Do C") == "Office floor rooms · Do C"
    assert next_title("", "push it") == "push it"


def test_wrappers_come_off():
    assert work_title("<run-scope>\nscope\n</run-scope>\n\nthe town view got shuttering") == "the town view got shuttering"
    assert work_title('The owner asks back on your question "Tab rows" (id 1) on the dashboard: "why"') == "Asked back: Tab rows"
