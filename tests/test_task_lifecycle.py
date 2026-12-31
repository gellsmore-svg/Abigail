"""Suggestion, undertaking, dependency and completion stay distinct.

These are aspects of one task, not a workflow of seven steps. The minds are invented.
Nothing here runs a model or touches a person's own mind.
"""

import pytest
from test_tasks import ROOTS, keep, say, suggest
from test_tasks import mind as mind  # the same ordinary mind

from abigail import briefing, pool, tasks, worker

pytestmark = pytest.mark.skipif(
    not all(ROOTS.values()), reason="set ABIGAIL_M2_TIRZAH_ROOT, _KETURAH_ROOT and _JETHRO_ROOT"
)


def test_a_suggestion_that_waits_is_not_presented_as_undertaken(mind):
    question = keep(mind, "Is the borehole licensed?", "question", own=True)
    work = tasks.open_tasks(mind)
    turn = say(mind, "Think about the borehole.")
    made = suggest(work, "Compare the pumps for the borehole.", ["abigail"], turn, evidence=[question], awaits=question)
    task = made["task"]
    shown = work.describe(task)
    assert shown["standing"] == "waiting"
    assert shown["commitment"] == "suggested" and shown["awaits_decision"] is True
    assert "undertaken by" not in shown and not work._active("undertaken_by", task)
    composed = briefing.compose(mind, "pumps for the borehole")
    row = next(item for item in composed["briefing"]["tasks"]["abigail"] if item["task"] == task)
    assert row["awaits_decision"] is True and row["standing"] == "waiting"
    assert "not agreed to yet" in briefing.written(composed["briefing"])
    keep(mind, "The shed needs a new latch.")  # a conversation's memory is not this task being finished
    assert work.catch_up() == [] and work.standing(task) == "waiting" and not work._active("undertaken_by", task)
    keep(mind, "The borehole is licensed until 2030.", relates=[{"key": question, "relation": "answers"}])
    assert work.catch_up() == [task]
    brought = work.describe(task)
    assert brought["standing"] == "suggested" and brought["awaits_decision"] is True
    assert brought["commitment"] == "suggested" and "undertaken by" not in brought
    assert "awaits" not in brought and brought["settled"]
    assert work.catch_up() == []  # a second receipt does not undertake it or open a second task
    assert len(work.held["tasks"]) == 1
    assert brought["standing"] in pool.HELD_BACK and brought["standing"] not in worker.OPEN


def test_meeting_a_dependency_keeps_an_undertaking_and_makes_it_eligible(mind):
    question = keep(mind, "Is the borehole licensed?", "question", own=True)
    work = tasks.open_tasks(mind)
    turn = say(mind, "Plan the pumps.")
    first = suggest(work, "Find out the licence.", ["abigail"], turn, evidence=[question])["task"]
    second = suggest(
        work, "Compare the pumps for the borehole.", ["abigail"], turn, evidence=[question], waits_for=[first]
    )["task"]
    waiting = work.describe(second)
    assert waiting["standing"] == "waiting" and waiting["commitment"] == "undertaken"
    assert waiting["awaits_decision"] is False and waiting["undertaken by"] == ["Abigail"]
    assert worker.OPEN
    work.change(first, "realised", "The licence is known.", turn, found="Licensed until 2030.", evidence=[question])
    ready = work.describe(second)
    assert ready["standing"] == "undertaken" and ready["commitment"] == "undertaken"
    assert ready["undertaken by"] == ["Abigail"] and "awaits_decision" not in ready or ready["awaits_decision"] is False
    assert ready["standing"] in worker.OPEN and ready["standing"] not in pool.HELD_BACK
    assert ready["settled_dependencies"][0]["task"] == first
    assert "waits_for" not in ready


def test_ready_settles_the_wait_and_does_not_drop_the_undertaking(mind):
    question = keep(mind, "Is the borehole licensed?", "question", own=True)
    other = keep(mind, "The tap by the shed is off.")
    work = tasks.open_tasks(mind)
    turn = say(mind, "Think about the borehole.")
    own = suggest(work, "Compare the pumps once the licence is known.", ["abigail"], turn, evidence=[question], awaits=question)["task"]
    # It was only suggested, because it awaited something. Settle that without undertaking it.
    settled = work.change(own, "ready", "The licence was seen in the folder.", turn, evidence=[question])
    assert settled["awaits_decision"] is True and "undertaken by" not in settled
    assert "awaits" not in settled and settled["settled"]
    assert settled["standing"] == "suggested"
    taken = suggest(work, "Order a seal.", ["abigail"], say(mind, "Order the seal."), evidence=[other], waits_for=[own])["task"]
    work.change(taken, "ready", "The seal no longer depends on that comparison.", say(mind, "Order it anyway."))
    shown = work.describe(taken, full=True)
    assert shown["commitment"] == "undertaken" and shown["undertaken by"] == ["Abigail"]
    assert shown["standing"] != "let go" and "waits_for" not in shown
    assert any(row["what"] == "relationship retired" or "depend" in row["what"] for row in shown["history"])


def test_a_lost_dependency_does_not_withdraw_the_undertaking(mind):
    tap = keep(mind, "The tap by the shed is off.")
    work = tasks.open_tasks(mind)
    turn = say(mind, "Two jobs.")
    first = suggest(work, "Open the tap.", ["abigail"], turn, evidence=[tap])["task"]
    second = suggest(work, "Then water the beans.", ["abigail"], turn, evidence=[tap], waits_for=[first])["task"]
    work.change(second, "ready", "The beans can be watered without that.", turn)
    shown = work.describe(second)
    assert shown["commitment"] == "undertaken" and shown["standing"] == "undertaken"
    assert work.standing(first) == "undertaken" and work._active("undertaken_by", second)
