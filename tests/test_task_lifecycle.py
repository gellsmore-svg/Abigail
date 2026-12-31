"""Suggestion, undertaking, dependency and completion stay distinct.

One satisfied condition does not settle the others. Withdrawing evidence does not drop an undertaking.
A task that is blocked again stays undertaken. The scheduler's own list is what eligibility means.


These are aspects of one task, not a workflow of seven steps. The minds are invented.
Nothing here runs a model or touches a person's own mind.
"""

import time

import pytest
from test_tasks import ROOTS, keep, say, suggest
from test_tasks import mind as mind  # the same ordinary mind

from abigail import briefing, controls, pool, tasks, unattended, worker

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


def _eligible(mind) -> list:
    one = worker.Worker(mind)
    chosen = worker.settings(mind)
    return one._own_work(one.journal.read(), chosen, [], time.time())


def test_one_satisfied_dependency_does_not_settle_the_others(mind):
    licence = keep(mind, "Is the borehole licensed?", "question", own=True)
    pump = keep(mind, "Which pump fits the borehole?", "question", own=True)
    work = tasks.open_tasks(mind)
    turn = say(mind, "Plan the pumps.")
    first = suggest(work, "Find the licence.", ["abigail"], turn, evidence=[licence])["task"]
    second = suggest(work, "Name a pump.", ["abigail"], turn, evidence=[pump])["task"]
    third = suggest(
        work, "Order the pump.", ["abigail"], turn, evidence=[licence], waits_for=[first, second]
    )["task"]
    worker.configure(mind, on=True, host="claude", think_a_day=1, own_work_a_day=2)
    assert third not in {item.name for item in _eligible(mind)}
    work.change(first, "realised", "The licence is known.", turn, found="Licensed until 2030.", evidence=[licence])
    shown = work.describe(third)
    assert shown["standing"] == "waiting" and shown["commitment"] == "undertaken"
    assert shown["undertaken by"] == ["Abigail"]
    assert {row["task"] for row in shown["waits_for"]} == {second}
    assert shown["standing"] in pool.HELD_BACK and shown["standing"] not in worker.OPEN
    assert third not in {item.name for item in _eligible(mind)}
    assert len([row for row in shown.get("settled_dependencies") or [] if row["task"] == first]) == 1
    work.change(second, "realised", "The pump is known.", turn, found="A helical pump.", evidence=[pump])
    ready = work.describe(third)
    assert ready["standing"] == "undertaken" and "waits_for" not in ready
    assert ready["standing"] in worker.OPEN
    assert any(item.action == ("work", third) for item in _eligible(mind))


def test_ready_settles_only_the_condition_the_evidence_names(mind):
    licence = keep(mind, "Is the borehole licensed?", "question", own=True)
    depth = keep(mind, "How deep is the borehole?", "question", own=True)
    work = tasks.open_tasks(mind)
    turn = say(mind, "Two questions.")
    task = suggest(work, "Order the pump.", ["abigail"], turn, evidence=[licence])["task"]
    worker.configure(mind, on=True, host="claude", think_a_day=1, own_work_a_day=2)
    work.change(task, "wait", "The licence is not known.", turn, awaits=licence)
    work.change(task, "wait", "The depth is not known either.", turn, awaits=depth)
    settled = work.change(task, "ready", "The licence was seen.", turn, evidence=[licence])
    awaited = " ".join(settled.get("awaits") or [])
    assert depth in awaited and licence not in awaited
    assert settled["commitment"] == "undertaken" and settled["undertaken by"] == ["Abigail"]
    assert settled["standing"] == "waiting"
    assert task not in {item.name for item in _eligible(mind)}


def test_withdrawn_evidence_does_not_drop_the_undertaking(mind):
    licence = keep(mind, "The borehole is licensed until 2030.")
    work = tasks.open_tasks(mind)
    turn = say(mind, "Use the licence.")
    task = suggest(work, "Order a pump.", ["abigail"], turn, evidence=[licence])["task"]
    work.change(task, "realised", "The pump was ordered.", turn, found="Ordered.", evidence=[licence])
    controls.withdraw(mind, licence)
    work.catch_up()
    shown = work.describe(task)
    assert shown["commitment"] == "undertaken" and shown["undertaken by"] == ["Abigail"]
    assert work._active("undertaken_by", task)
    assert shown["standing"] == "to reconsider"
    assert shown["standing"] != "let go"


def test_partial_and_repeated_evidence_does_not_undertake_or_duplicate(mind):
    licence = keep(mind, "Is the borehole licensed?", "question", own=True)
    work = tasks.open_tasks(mind)
    turn = say(mind, "The licence.")
    task = suggest(work, "Look over the pumps beside the licence.", ["speaker"], turn, evidence=[licence], awaits=licence)["task"]
    keep(mind, "Someone thought it might be licensed.")  # partial, and it does not answer the question
    keep(mind, "The note is ambiguous.", relates=[{"key": licence, "relation": "supports"}])
    assert work.catch_up() == []
    shown = work.describe(task)
    assert shown["standing"] == "waiting" and shown["awaits_decision"] is True
    assert "undertaken by" not in shown
    keep(mind, "The borehole is licensed until 2030.", relates=[{"key": licence, "relation": "answers"}])
    assert work.catch_up() == [task]
    brought = work.describe(task)
    assert brought["standing"] == "suggested" and brought["commitment"] == "suggested"
    keep(mind, "Licensed until 2030, as the folder says.", relates=[{"key": licence, "relation": "answers"}])
    assert work.catch_up() == []
    assert len(work.held["tasks"]) == 1
    assert work.describe(task)["standing"] == "suggested" and "undertaken by" not in work.describe(task)


def test_a_signed_out_host_gives_way_and_an_interrupted_task_stays_eligible(mind, monkeypatch):
    licence = keep(mind, "The borehole is licensed until 2030.")
    work = tasks.open_tasks(mind)
    turn = say(mind, "Order the pump.")
    task = suggest(work, "Order a pump.", ["abigail"], turn, evidence=[licence])["task"]
    worker.configure(mind, on=True, host="claude", fallback=["codex"], think_a_day=1, own_work_a_day=2)
    now = time.time()
    one = worker.Worker(mind)
    with one.journal.changing() as held:
        held["hosts"]["claude"] = {"why": "signed out", "count": 1, "until": now + 600}
    monkeypatch.setattr(unattended, "signed_in", lambda _name: False)
    host, why = one.host(one.journal.read(), worker.settings(mind), now)
    assert host == "codex" and why == "signed out"
    assert any(item.action == ("work", task) for item in _eligible(mind))
    mark = one._mark(work, task)
    with one.journal.changing() as held:
        held["work"][task] = mark
        held["runs"].append(
            {"id": "run-cut", "at": now, "kind": "work", "task": task, "key": task, "ended": now, "why": "interrupted", "host": "codex", "tokens": 0, "seconds": 0}
        )
    assert any(item.action == ("work", task) for item in _eligible(mind))
    work.change(task, "wait", "The fitting is not known.", turn, awaits="which fitting the pump needs")
    blocked = work.describe(task)
    assert blocked["standing"] == "waiting" and blocked["commitment"] == "undertaken"
    assert blocked["undertaken by"] == ["Abigail"] and work._active("undertaken_by", task)
    assert task not in {item.name for item in _eligible(mind)}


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
