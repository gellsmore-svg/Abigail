"""Work that was finished and is taken up again, because something that its result rests on has changed. A stand-in plays the host. Real suppliers throughout."""

# ruff: noqa: F811 - fixtures are taken from the other files
import json
import time

import pytest
from test_exchange import WHY, pair  # noqa: F401
from test_minds import home, pytestmark, with_tasks  # noqa: F401
from test_tasks import say, suggest
from test_worker import at_work, settle, wonders  # noqa: F401

from abigail import cognition, controls, pool, retention, semantics_cli, tasks, worker
from abigail.unattended import Ended

pytestmark = [pytestmark, with_tasks] if not isinstance(pytestmark, list) else [*pytestmark, with_tasks]


def turn_in(ask):
    return ask.split("Pass turn '")[1].split("'")[0]


def concludes(mind, text, turn, grounds=(), instead_of=None):
    kept = retention.retain(mind, text, "inference", "self", WHY, turn=turn, grounds=list(grounds), supersedes=instead_of)
    assert "reference" in kept, kept
    return kept["reference"][1]


def heard(mind, text):
    return retention.retain(mind, text, "experience", "speaker", WHY, turn=say(mind, text), quote=text)["reference"][1]


def finished(mind, what, rests_on, found="It is so."):
    """A task that she undertook and finished, on this evidence."""
    turn = say(mind, f"See to it: {what}")
    task = suggest(tasks.open_tasks(mind), what, whom=["abigail"], turn=turn, evidence=[rests_on], serves=what, enough_when=f"Done: {what}")["task"]
    assert tasks.open_tasks(mind).change(task, "realised", "It was done.", turn=turn, found=found, evidence=[rests_on])["standing"] == "realised"
    return task


def settles(mind, task):
    """A session that finds that the result still holds."""
    def go(ask, run):
        assert tasks.open_tasks(mind).change(task, "still enough", "It holds all the same.", turn=turn_in(ask))["standing"] == "realised"
        return Ended("claude", tokens=1)
    return go


def leaves(ask, run):
    """A session that comes to an end and records nothing."""
    return Ended("claude", tokens=1)


def waits(mind):
    return [row["name"] for row in pool.look(mind)["waiting"]]


def test_a_finished_task_is_taken_up_once_more_for_each_new_reason(at_work):
    """On 28 December 2026 seventeen finished tasks were in question, and nothing took them up or named them."""
    mind, _, made, _ = at_work
    known = heard(mind, "The larch stands in the wet corner.")
    task = finished(mind, "Say what the larch needs", known)
    worker.configure(mind, own_work_a_day=None)
    one = made(settles(mind, task), leaves)
    settle(one)
    assert not one.session.asked and not waits(mind)
    controls.correct(mind, known, "The larch stands on the dry bank.")
    row, = pool.look(mind)["waiting"]
    assert row["name"] == task and row["because"].startswith("Something that she relies on was put otherwise")
    settle(one)
    (_, ask, _), = one.session.asked
    assert f"You finished the task {task}" in ask and "now reads “The larch stands on the dry bank.”" in ask and "still enough" in ask
    assert tasks.open_tasks(mind).standing(task) == "realised" and not waits(mind)
    controls.correct(mind, known, "The larch stands in the shade.")
    settle(one)
    assert len(one.session.asked) == 2 and "The larch stands in the shade." in one.session.asked[1][1]
    assert tasks.open_tasks(mind).standing(task) == "to reconsider" and not waits(mind)  # it was looked at as it stands, and is not begun again for the same reason
    controls.correct(mind, known, "The larch stands in the sun.")
    assert waits(mind) == [task]


def test_what_was_left_in_question_before_this_version_comes_back_and_nothing_else(at_work):
    mind, _, made, _ = at_work
    known, other = heard(mind, "The larch stands in the wet corner."), heard(mind, "The oak was felled.")
    question, still = finished(mind, "Say what the larch needs", known), finished(mind, "Count the oak logs", other)
    begun = suggest(tasks.open_tasks(mind), "Ask for the price of a birch", whom=["abigail"], turn=say(mind, "Do."), evidence=[other], serves="Buy a birch", enough_when="The price is known.")["task"]
    controls.correct(mind, known, "The larch stands on the dry bank.")
    worker.configure(mind, own_work_a_day=None)
    one, work = made(), tasks.open_tasks(mind)
    work.catch_up()
    with one.journal.changing() as held:  # as 0.8.0 left them after its last session on each
        held["work"] = {task: tasks.mark([work.wording(task), sorted(work.cited(task))]) for task in (question, still, begun)}
    assert waits(mind) == [question]


def test_what_a_session_changes_itself_is_no_reason_to_begin_again(at_work):
    mind, _, made, _ = at_work
    known = heard(mind, "The larch stands in the wet corner.")
    view = concludes(mind, "The larch has water enough.", say(mind, "Hm."), [known])
    task = finished(mind, "Say what the larch needs", view)
    worker.configure(mind, own_work_a_day=None)

    def corrects_herself(ask, run):
        concludes(mind, "The larch lacks water in summer.", turn_in(ask), [known], instead_of=view)
        return Ended("claude", tokens=1)

    def takes_back(ask, run):
        assert controls.withdraw_said(mind, view, turn_in(ask))["status"] == "withdrawn"
        return Ended("claude", tokens=1)

    one = made(corrects_herself, takes_back)
    for number, text in enumerate(("The larch has water in spring.", "The larch lacks water in August."), 1):
        controls.correct(mind, view, text)
        settle(one)
        assert len(one.session.asked) == number and tasks.open_tasks(mind).standing(task) == "to reconsider" and not waits(mind)


def test_what_somebody_else_says_during_a_session_brings_it_back(at_work):
    mind, _, made, _ = at_work
    known = heard(mind, "The larch stands in the wet corner.")
    task = finished(mind, "Say what the larch needs", known)
    worker.configure(mind, own_work_a_day=None)

    def is_overtaken(ask, run):
        controls.correct(mind, known, "The larch was moved to the terrace.")
        return Ended("claude", tokens=1)

    one = made(is_overtaken, settles(mind, task))
    controls.correct(mind, known, "The larch stands on the dry bank.")
    settle(one)
    assert ["moved to the terrace" in ask for _, ask, _ in one.session.asked] == [False, True] and tasks.open_tasks(mind).standing(task) == "realised"


def by_herself(mind, run):
    return cognition.turn(mind, run * 16, [])


def test_what_a_person_puts_right_is_never_taken_for_her_own_change(at_work):
    """A correction by hand keeps the session of the earlier wording, which was hers."""
    mind, _, made, _ = at_work
    known = heard(mind, "The larch stands in the wet corner.")
    kept = concludes(mind, "The larch has water enough.", by_herself(mind, "r"), [known])
    task = finished(mind, "Say what the larch needs", kept)
    worker.configure(mind, own_work_a_day=None)
    one = made()

    def own():
        return {item.name: item.own for item in one._own_work(one.journal.read(), worker.settings(mind), [], one.clock())}

    concludes(mind, "The larch lacks water.", by_herself(mind, "s"), [known], instead_of=kept)
    assert own() == {task: True}
    controls.correct(mind, kept, "The larch lacks light.")
    assert own() == {task: False}


@pytest.fixture
def circle(at_work):
    """Two results that rest on each other. Each session puts its own conclusion otherwise, which brings back the other."""
    mind, _, made, clock = at_work
    clock.now = time.time()  # what she decides is kept with the real time
    known = heard(mind, "There is a larch in the wet corner.")
    wet = concludes(mind, "The corner is wet because of the larch.", by_herself(mind, "a"), [known])
    larch = concludes(mind, "The larch grows because the corner is wet.", by_herself(mind, "b"), [known])
    tasked = finished(mind, "Say why the corner is wet", larch), finished(mind, "Say why the larch grows", wet)
    worker.configure(mind, sessions_a_day=None, own_work_a_day=None, think_a_day=None)
    rounds, weighed = [], []

    def goes_round(ask, run):
        if "It is for deciding, and not for doing" in ask:
            weighed.append(ask)
        for task, mine, rests_on, says in ((tasked[0], wet, larch, "The corner is wet, version"), (tasked[1], larch, wet, "The larch grows, version")):
            if f"the task {task}" in ask:
                rounds.append(task)
                concludes(mind, f"{says} {len(rounds)}.", turn_in(ask), [known], instead_of=mine)
                tasks.open_tasks(mind).change(task, "realised", "Worked out anew.", turn=turn_in(ask), found=f"Version {len(rounds)}.", evidence=[rests_on])
        return Ended("claude", tokens=1)

    one = made(*[goes_round] * 300)
    concludes(mind, "The corner is wet because of a spring.", by_herself(mind, "c"), [known], instead_of=wet)
    return mind, one, clock, tasked, rounds, weighed, known, wet


def test_two_results_that_rest_on_each_other_come_to_an_end(circle):
    mind, one, clock, tasked, rounds, weighed, known, wet = circle
    settle(one)
    assert len(rounds) == 2 * pool.ROUNDS and len(weighed) == 1 and "has brought it back 3 times in a row" in weighed[0]
    seen = pool.look(mind)
    held, = seen["coming_round"]
    assert not seen["waiting"] and held["name"] in tasked and held["times"] == 3
    assert "Not taken up again until Abigail has decided about it" in semantics_cli._waits(seen)
    clock.now += 86_401
    settle(one)
    assert len(rounds) == 2 * pool.ROUNDS and len(weighed) == 2  # she is asked once a day, and nothing is done over again


def test_what_goes_round_goes_on_when_she_decides_so_or_somebody_brings_something_new(circle):
    mind, one, clock, tasked, rounds, weighed, known, wet = circle
    settle(one)
    held, = pool.look(mind)["coming_round"]
    pool.Order(mind).decide(held["name"], "next", "Only the wording is left.", say(mind, "Go on."))
    assert waits(mind) == [held["name"]]
    settle(one)
    assert len(rounds) == 2 * pool.ROUNDS + 1 and sum(f"- {held['name']}:" in ask for ask in weighed) == 1  # it was done once more, and not again
    before = len(rounds)
    controls.correct(mind, wet, "The corner was drained last week.")
    assert tasked[1] in waits(mind)
    settle(one)
    assert before < len(rounds) <= before + 2 * pool.ROUNDS + 1


def test_without_the_brake_it_would_have_no_end(circle, monkeypatch):
    """So that the two tests above show something."""
    _, one, _, _, rounds, *_ = circle
    monkeypatch.setattr(pool, "ROUNDS", 10**6)
    with pytest.raises(AssertionError, match="never came to rest"):
        settle(one)
    assert len(rounds) > 6 * 3


def test_thinking_that_only_its_own_changes_bring_back_comes_to_an_end_too(at_work):
    """Each session on what follows from a change changes the other of two that bear on each other."""
    mind, _, made, clock = at_work
    known = heard(mind, "There is a larch in the wet corner.")
    wet = concludes(mind, "The corner is wet because of the larch.", by_herself(mind, "a"), [known])
    larch = concludes(mind, "The larch grows because the corner is wet.", by_herself(mind, "b"), [wet])
    concludes(mind, "The corner is wet because of a spring.", by_herself(mind, "c"), [larch], instead_of=wet)
    worker.configure(mind, sessions_a_day=None, think_a_day=None)
    changed, weighed = [], []

    def goes_round(ask, run):
        if "It is for deciding, and not for doing" in ask:
            weighed.append(ask)
        elif "What follows from the change to" in ask:
            mine, rests_on = (larch, wet) if wet in ask.split("about ")[1][:60] else (wet, larch)
            changed.append(mine)
            concludes(mind, f"It is otherwise, version {len(changed)}.", turn_in(ask), [rests_on], instead_of=mine)
        return Ended("claude", tokens=1)

    one = made(*[goes_round] * 300)
    settle(one, 80)
    assert 2 * pool.ROUNDS - 1 <= len(changed) <= 2 * pool.ROUNDS and weighed and pool.look(mind)["coming_round"]


# --- what a session can read -----------------------------------------------------------------------

def tool(mind, name, **arguments):
    """What a host gets from one of the task tools, and how long it is."""
    _, calls = tasks.tools(lambda name, about, input_schema: name, mind)
    found = calls[f"abigail.task_{name}"](**arguments)
    return found, len(json.dumps(found, ensure_ascii=False))


@pytest.fixture
def much_changed(at_work):
    """A finished task that rests on four things, each of which was put otherwise many times and also reaches it through others."""
    mind, _, made, _ = at_work
    filler = " It was measured again in the morning and in the evening, and written down each time." * 5
    roots = [heard(mind, f"Bed {number} is dry.{filler}") for number in range(4)]
    views = [concludes(mind, f"Bed {number} of the garden, seen from side {side}, needs water.{filler}", say(mind, "Hm."), [root]) for number, root in enumerate(roots) for side in range(3)]
    turn = say(mind, "See to it.")
    task = suggest(tasks.open_tasks(mind), "Say which bed comes first", whom=["abigail"], turn=turn, evidence=[*roots, *views])["task"]
    tasks.open_tasks(mind).change(task, "realised", "It was done.", turn=turn, found="Bed 1.", evidence=[*roots, *views])
    for number, root in enumerate(roots):
        for day in range(5):
            controls.correct(mind, root, f"Bed {number} is wet on day {day}.{filler}")
    worker.configure(mind, own_work_a_day=None)
    tasks.open_tasks(mind).catch_up()
    return mind, made, task, roots


def test_a_task_with_very_much_to_say_can_be_read_whole(much_changed):
    """On 29 December 2026 seven of 34 tasks were looked at and not settled. Each was longer than what the host shows of one answer."""
    mind, _, task, roots = much_changed
    whole = tasks.open_tasks(mind).find(task=task)
    every = tasks.open_tasks(mind).find(task=task, part="every_reason")["every_reason"]
    assert len(every) > 40 and sum(map(len, every)) > tasks.ROOM  # what one answer held until 0.8.1
    assert len(whole["reconsider_because"]) == len(roots) and all(f"now reads “Bed {number} is wet on day 4." in whole["reconsider_because"][3 - number] for number in range(4))  # each once, with its latest wording
    assert "more of these reasons came of the same memory" in whole["reconsider_because"][0] and "bears on this through" not in whole["reconsider_because"][0]
    found, long = tool(mind, "find", task=task)
    assert long <= tasks.ROOM and found["reconsider_because"] and found["not_shown"]
    for part in tasks.PARTS:
        got = []
        while True:
            page, long = tool(mind, "find", task=task, part=part, skip=len(got))
            assert long <= tasks.ROOM and page["standing"] == "to reconsider"
            got += page[part]
            if "not_shown" not in page:
                break
            assert f"part '{part}' and skip {len(got)} shows them" in page["not_shown"][part]
        assert len(got) == page["of"] and (part != "every_reason" or got == every)
    assert tool(mind, "find", task=task, part="moon")[0]["status"] == "refused"


def test_what_a_session_records_and_a_list_of_tasks_are_short_enough_too(much_changed):
    mind, _, task, _ = much_changed
    for number in range(9):
        tap = heard(mind, f"Tap {number} runs." + " It is slow." * 40)
        suggest(tasks.open_tasks(mind), f"Water bed {number} at {number} o'clock", whom=["abigail"], turn=say(mind, f"Then bed {number}."), evidence=[tap], serves=f"Purpose {number}", distinct_because="Another bed.")
    seen, skip = [], 0
    while True:
        page, long = tool(mind, "find", view="mine", skip=skip)
        assert long <= tasks.ROOM and page["tasks"]
        seen += [row["task"] for row in page["tasks"]]
        skip = len(seen)
        if "not_shown" not in page:
            break
        assert f"{page['found'] - skip} more. Ask again with skip {skip}," in page["not_shown"]
    assert len(seen) == len(set(seen)) == page["found"] == 10 and task in seen
    done, long = tool(mind, "change", task=task, change="reword", because="It was too wide.", turn=say(mind, "Go on."), what="Say which bed comes first today")
    assert done["status"] == "recorded" and long <= tasks.ROOM


def test_what_no_session_could_read_comes_back_once(much_changed):
    mind, made, task, roots = much_changed
    short = finished(mind, "Say what the larch needs", known := heard(mind, "The larch stands in the wet corner."))
    controls.correct(mind, known, "The larch stands on the dry bank.")
    one, work = made(leaves, leaves), tasks.open_tasks(mind)
    work.catch_up()
    with one.journal.changing() as held:  # as 0.8.1 left them after a session on each
        held["work"] = {name: tasks.mark([work.wording(name), sorted(work.cited(name)), sorted(work.in_question(name))]) for name in (task, short)}
    seen = pool.look(mind)
    assert [row["name"] for row in seen["waiting"] if row["sort"] == "work"] == [task] and [row["name"] for row in seen["looked_at_and_not_settled"]] == [short]
    settle(one)
    (_, ask, _), = one.session.asked
    assert all(f"now reads “Bed {number} is wet on day 4." in ask for number in range(4))
    seen = pool.look(mind)
    assert not [row for row in seen["waiting"] if row["sort"] == "work"] and {row["name"] for row in seen["looked_at_and_not_settled"]} == {task, short}  # nothing is left without being named
    assert semantics_cli._waits(seen).count("Looked at, and still in question") == 2


def test_a_short_answer_is_left_as_it_is():
    found = {"task": "task-1", "why": ["So."] * 3}
    assert tasks.fitting(found) is found and tasks.fitting("so") == "so"


# --- sessions that something else ended -----------------------------------------------------------

def test_what_was_stopped_from_outside_is_still_to_be_done(at_work):
    """On 28 December 2026 an upgrade cut a session short, and what it was about was then taken for thought through."""
    mind, _, made, _ = at_work
    asked = wonders(mind)
    worker.configure(mind, think_a_day=None)
    one = made("stopped", leaves)
    while not one.session.asked:
        one.step()
    assert waits(mind) == [asked] and not one.journal.read()["thought"]
    settle(one)
    assert len(one.session.asked) == 2 and not waits(mind)  # that session came to its end, so it was tried as it stands


def test_what_an_earlier_version_took_for_thought_through_after_a_stop_comes_back(at_work):
    mind, _, made, _ = at_work
    asked = wonders(mind)
    worker.configure(mind, think_a_day=None)
    one = made("stopped")
    while not one.session.asked:
        one.step()
    item = one._thinking({**one.journal.read(), "runs": []}, worker.settings(mind), one.clock())[0].action[1]
    with one.journal.changing() as held:  # as 0.8.0 left it
        held["thought"][one._matter(item)] = one._stands(item)
    assert waits(mind) == [asked]


@pytest.mark.parametrize(("why", "again"), [("stopped", True), ("interrupted", True), ("time", False)])
def test_a_task_that_was_cut_off_is_begun_again(at_work, why, again):
    mind, _, made, _ = at_work
    known = heard(mind, "The larch stands in the wet corner.")
    task = suggest(tasks.open_tasks(mind), "Compare the leaves", whom=["abigail"], turn=say(mind, "Do."), evidence=[known])["task"]
    worker.configure(mind, own_work_a_day=None)
    one = made(Ended("claude", tokens=1))
    settle(one)
    assert not waits(mind)
    with one.journal.changing() as held:
        held["runs"][-1]["why"] = why
    assert waits(mind) == ([task] if again else [])


def test_a_decision_that_was_cut_off_is_still_to_be_made(circle):
    mind, one, clock, tasked, rounds, weighed, *_ = circle
    goes_round, then = one.session.then[0], []

    def cut_short(ask, run):
        ended = goes_round(ask, run)
        return "stopped" if len(weighed) == 1 and not then and not then.append(1) else ended

    one.session.then = [cut_short] * 300
    settle(one)
    assert len(rounds) == 2 * pool.ROUNDS and len(weighed) == 2


def test_what_crashes_again_and_again_is_not_begun_for_ever(at_work):
    mind, _, made, _ = at_work
    known = heard(mind, "The larch stands in the wet corner.")
    task = suggest(tasks.open_tasks(mind), "Compare the leaves", whom=["abigail"], turn=say(mind, "Do."), evidence=[known])["task"]
    worker.configure(mind, own_work_a_day=None)
    one = made(leaves)
    settle(one)
    found = []
    for _ in range(4):
        with one.journal.changing() as held:
            held["runs"][-1]["why"] = "interrupted"
            held["runs"].append({**held["runs"][-1]})
        found.append(waits(mind))
    assert found[0] == [task] and found[-1] == []
