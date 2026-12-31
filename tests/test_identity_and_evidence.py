"""Which task, which evidence, whose words, and what survives an interruption. Real Jethro and Tirzah throughout."""

import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import pytest
from test_tasks import ROOTS, keep, say, suggest
from test_tasks import mind as mind  # the same ordinary mind

from abigail import controls, mind_log, refs, retention, tasks
from abigail.interactive import LocalMind

pytestmark = pytest.mark.skipif(not all(ROOTS.values()), reason="set ABIGAIL_M2_TIRZAH_ROOT, _KETURAH_ROOT and _JETHRO_ROOT")
DATA = Path(__file__).parent / "data"


def correct(mind, key, text, session="s"):
    kept = retention.retain(mind, text, "experience", "speaker", {"dissonance": "It was otherwise."}, turn=say(mind, text, session), quote=text,
                            supersedes=key)
    assert kept["status"] == "corrected", kept


# --- the task and its wording ---------------------------------------------------------

def test_the_same_words_are_not_always_the_same_task(mind, monkeypatch):
    spring, autumn = keep(mind, "The spring beds are dry."), keep(mind, "The autumn beds are dry.")
    work = tasks.open_tasks(mind)
    first = suggest(work, "Water the beds.", turn=say(mind, "a"), evidence=[spring], serves="Keep the spring planting alive")
    assert suggest(work, "Water the beds.", turn=say(mind, "b"), evidence=[spring], serves="Keep the spring planting alive")["status"] == "already known"
    asked = suggest(work, "Water the beds.", turn=say(mind, "c"), evidence=[autumn], serves="Keep the autumn planting alive")
    assert asked["status"] == "which?" and asked["resembles"][0]["task"] == first["task"]
    assert asked["resembles"][0]["same"] == ["wording", "people"] and asked["resembles"][0]["differs"] == ["purpose", "grounds"]
    assert len(work.held["tasks"]) == 1 and len(work.held["intents"]) == 1  # nothing was recorded by asking
    second = suggest(work, "Water the beds.", turn=say(mind, "d"), evidence=[autumn], serves="Keep the autumn planting alive",
                     distinct_because="Another planting, months later.", follows=first["task"])
    assert second["status"] == "recorded" and second["task"] != first["task"] and second["follows"] == [first["task"]]
    monkeypatch.setenv("ABIGAIL_PARTICIPANT", "Omar")
    other = suggest(work, "Water the beds.", turn=say(mind, "e", "o"), evidence=[spring], serves="Keep the spring planting alive")
    assert other["status"] == "which?" and "people" in other["resembles"][0]["differs"]


def test_other_words_do_not_make_another_task(mind):
    tap = keep(mind, "The tap by the shed is off.")
    work = tasks.open_tasks(mind)
    first = suggest(work, "Check the tap by the shed.", turn=say(mind, "a"), evidence=[tap])["task"]
    asked = suggest(work, "Check the shed tap.", turn=say(mind, "b"), evidence=[tap])
    assert asked["status"] == "which?" and asked["resembles"][0]["task"] == first and "wording" in asked["resembles"][0]["differs"]
    joined = suggest(work, "Check the shed tap.", turn=say(mind, "c"), evidence=[tap], same_as=first)
    assert joined["status"] == "added to" and joined["task"] == first and joined["what"] == "Check the shed tap."
    assert joined["worded_before"] == ["Check the tap by the shed."] and len(work.held["tasks"]) == 1
    work.change(first, "undertake", "Agreed.", say(mind, "I'll check the shed tap."), "speaker", quote="I'll check the shed tap.")
    again = suggest(work, "Mend the shed tap.", turn=say(mind, "d"), evidence=[tap], same_as=first)
    assert again["what"] == "Check the shed tap."  # what a person agreed to is not reworded under them


def test_one_task_can_be_pertinent_to_two_purposes_and_enough_for_one(mind):
    tap = keep(mind, "The tap by the shed is off.")
    work = tasks.open_tasks(mind)
    task = suggest(work, "List what the shed holds.", ["abigail"], say(mind, "a"), evidence=[tap], serves="Sell what is not used")["task"]
    fire = keep(mind, "The insurer wants to know what could burn.")
    both = suggest(work, "List what the shed holds.", ["abigail"], say(mind, "b"), evidence=[fire], serves="Renew the insurance",
                   enough_when="Everything that burns is named.", same_as=task)
    assert both["task"] == task and both["serves"] == ["Sell what is not used", "Renew the insurance"] and len(both["why"]) == 1
    assert {row["context"]["intent"] for row in work._assessments(task)} >= {None}
    turn = say(mind, "Go on.")
    half = work.change(task, "realised", "It names what can be sold.", turn, found="Two mowers, a bench.", evidence=[tap], enough_for="Sell what is not used")
    assert half["standing"] == "enough for part of its purpose" and half["enough_for"] == ["Sell what is not used"]
    whole = work.change(task, "realised", "It names what burns.", turn, found="Petrol, paint.", evidence=[fire], enough_for="Renew the insurance")
    assert whole["standing"] == "realised"
    correct(mind, fire, "The insurer wants to know what could flood.")
    assert work.catch_up() == [task] and work.standing(task) == "to reconsider"


def test_a_mind_written_by_m37_keeps_its_tasks_and_their_history(tmp_path, monkeypatch):
    known = json.loads((DATA / "m37-mind.json").read_text())
    held, memories = known["tasks"], known["memories"]
    old = LocalMind(tmp_path / "old")
    controls.restore(old, DATA / "m37-mind.tgz")
    before = (old.home / "tasks" / "records.jsonl").read_bytes()
    memory_before = (old.home / "log" / "records.jsonl").read_bytes()
    old.upgrade_suppliers(Path(ROOTS["TIRZAH"]), Path(ROOTS["KETURAH"]))
    monkeypatch.setenv("ABIGAIL_PARTICIPANT", "Hana")
    work = tasks.open_tasks(old)
    was = {name: work.standing(task) for name, task in held.items()}
    assert was == {"finished": "realised", "suggested": "suggested", "undertaken": "undertaken", "declined": "declined",
                   "done": "done, and not yet judged enough", "waiting": "waiting"}
    correct(old, memories["main"], "The water main goes off in April.")
    assert work.catch_up() == [held["finished"]]  # reached through the plan that was drawn from it
    assert set(work.held["tasks"]) == set(held.values())
    for name in set(held) - {"finished"}:
        assert work.standing(held[name]) == was[name], name
    plan = work.describe(held["finished"], full=True)
    assert plan["rests_on"][0]["ref"] == refs.of(old, "memory", memories["plan"], 1) and plan["found"] == ["Every evening."]
    assert "It bears on this through" in plan["reconsider_because"][0]
    ringing = work.describe(held["undertaken"])
    assert ringing["rests_on"][0]["says"] == "The water main is on until June." and ringing["rests_on"][0]["now"]["says"] == "The water main goes off in April."
    assert "I'll ring them on Monday." in json.dumps(work.find(task=held["undertaken"])["history"], ensure_ascii=False)
    controls.activate(old, recovery=True)  # a restored copy does not claim new work until the person says the original is not running
    assert (old.home / "tasks" / "records.jsonl").read_bytes().startswith(before)  # nothing that was written has been altered
    assert (old.home / "log" / "records.jsonl").read_bytes().startswith(memory_before)
    keep(old, "The borehole is licensed until 2030.", relates=[{"key": memories["question"], "relation": "answers"}])
    assert work.catch_up() == [held["waiting"]]
    assert suggest(work, "Dig a pond.", turn=say(old, "Hm."), evidence=[memories["tap"]])["standing"] == "declined"
    assert tasks.Tasks(LocalMind(old.home)).describe(held["finished"]) == work.describe(held["finished"])


# --- exactly the evidence that was relied on -------------------------------------------

def test_an_earlier_revision_is_never_replaced_by_the_latest(mind):
    fuse = keep(mind, "The main fuse is 100 amps.")
    work = tasks.open_tasks(mind)
    keep(mind, "The kettle is new.")
    first = suggest(work, "Size the oven.", ["abigail"], say(mind, "Size it."), evidence=[f"{fuse}@1"], found="Nine kilowatts.")
    correct(mind, fuse, "The main fuse is 60 amps.")
    assert work.catch_up() == [first["task"]]
    late = suggest(work, "Explain the old wiring plan.", ["abigail"], say(mind, "Why was it so?"), evidence=[f"{fuse}@1"],
                   serves="Understand the earlier plan", enough_when="The plan makes sense.", found="It assumed 100 amps.")
    ground, = late["rests_on"]
    assert ground["ref"] == refs.of(mind, "memory", fuse, 1) and ground["says"] == "The main fuse is 100 amps."
    assert ground["stands"] == "changed since" and ground["now"] == {"ref": refs.of(mind, "memory", fuse, 2), "says": "The main fuse is 60 amps."}
    assert work.results(late["task"])[0]["evidence"] == [refs.of(mind, "memory", fuse, 1)]
    assert late["standing"] == "to reconsider" and "had already become" in late["reconsider_because"][0]  # its ground had moved on
    turn = say(mind, "It is still a fair account of then.")
    settled = work.change(late["task"], "still enough", "It explains what was thought then.", turn)
    assert settled["standing"] == "realised" and settled["rests_on"][0]["ref"].endswith("@2")
    assert work.results(late["task"])[0]["evidence"] == [refs.of(mind, "memory", fuse, 1)]  # and what was relied on then stays on record
    plain = suggest(work, "Order the oven.", turn=turn, evidence=[fuse], serves="Bake for the fair")
    assert plain["rests_on"][0]["ref"].endswith("@2")  # a key alone means the memory as it now stands
    for wrong in (f"{fuse}@3", f"{fuse}@0", f"{fuse}@x"):
        with pytest.raises(ValueError, match="not a memory"):
            suggest(work, "Order fuses.", turn=turn, evidence=[wrong])


def test_what_the_question_rests_on_can_be_inspected(mind):
    fuse = keep(mind, "The main fuse is 100 amps.")
    work = tasks.open_tasks(mind)
    task = suggest(work, "Size the oven.", ["abigail"], say(mind, "Size it."), evidence=[fuse], found="Nine kilowatts.")["task"]
    correct(mind, fuse, "The main fuse is 60 amps.")
    work.catch_up()
    question, = work.questions(task)
    assert question["from"] == refs.of(mind, "memory", fuse) and question["reasons"][0]["evidence"] == [refs.of(mind, "memory", fuse, 2)]
    card = work.engine.navigate(task)
    assert card["references"][0]["ref"] == refs.of(mind, "memory", fuse, 1) and card["references"][0]["changed_since"] == "2"  # Jethro says the same


def test_references_are_checked_with_their_owner_or_marked_unchecked(mind):
    tap = keep(mind, "The tap by the shed is off.")
    work = tasks.open_tasks(mind)
    turn = say(mind, "What next?")
    for absent in (refs.of(mind, "memory", "u-none", 1), refs.of(mind, "question", "agenda:x:1"), refs.of(mind, "task", "task-none", service="jethro")):
        with pytest.raises(ValueError, match="cannot|can be cited"):
            suggest(work, evidence=[absent], turn=turn)
    made = suggest(work, evidence=[tap, "scl:requirement:garden::water@3"], turn=turn)
    assert made["rests_on"][1] == {"ref": "scl:garden/requirement/water@3", "checked": "not checked", "note": "Nothing here can ask Scl."}
    assert [row["label"] for row in work.held["references"].values()] == ["", "not checked with its owner"]


def test_a_person_reading_an_earlier_revision_sees_that_one(mind):
    fuse = keep(mind, "The main fuse is 100 amps.")
    correct(mind, fuse, "The main fuse is 60 amps.")
    seen = controls.show(mind, f"{fuse}@1")
    assert seen["statement"] == "The main fuse is 100 amps." and seen["no_longer_current"] == f"The latest is {fuse}@2."
    assert controls.show(mind, refs.of(mind, "memory", fuse))["statement"] == "The main fuse is 60 amps."
    for act in (lambda: controls.correct(mind, f"{fuse}@1", "It is 80."), lambda: controls.withdraw(mind, f"{fuse}@1")):
        with pytest.raises(ValueError, match="replaced already"):
            act()
    turn = say(mind, "So the oven is too big.")
    kept = retention.retain(mind, "The oven is too big.", "inference", "self", {"consequentiality": "Trips."}, turn=turn, grounds=[f"{fuse}@1"])
    assert kept["status"] == "refused" and f"{fuse}@2" in kept["reason"]  # refused by name, and not quietly moved on


# --- the way from a change to the work it touches ----------------------------------------

KILLED = """
import os, sys
from pathlib import Path
from abigail import tasks
from abigail.interactive import LocalMind
work = tasks.open_tasks(LocalMind(Path(sys.argv[1])))
if sys.argv[2] == "before":
    work._follow = lambda *_, **__: os._exit(9)
else:  # Jethro has been given the whole effect, and has not saved it
    work.store.save = lambda *_: os._exit(9)
work.catch_up()
"""


@pytest.mark.parametrize("moment", ["before", "during", "after"])
def test_an_interruption_between_the_mind_and_its_tasks_is_made_good_once(mind, moment):
    fuse = keep(mind, "The main fuse is 100 amps.")
    work = tasks.open_tasks(mind)
    task = suggest(work, "Size the oven.", ["abigail"], say(mind, "Size it."), evidence=[fuse], found="Nine kilowatts.")["task"]
    correct(mind, fuse, "The main fuse is 60 amps.")
    if moment == "after":  # the tasks were saved, and nobody heard of it
        assert tasks.Tasks(LocalMind(mind.home)).catch_up() == [task]
    else:
        killed = subprocess.run([sys.executable, "-c", KILLED, str(mind.home), moment], env=os.environ | {"PYTHONPATH": os.pathsep.join(sys.path)})
        assert killed.returncode == 9
    again = tasks.Tasks(LocalMind(mind.home))  # started afresh
    assert (again.behind() == 0) == (moment == "after") and again.standing(task) == ("to reconsider" if moment == "after" else "realised")
    assert again.catch_up() == ([] if moment == "after" else [task])
    assert again.standing(task) == "to reconsider" and again.behind() == 0
    events = len(again.held["events"])
    for _ in range(2):  # how far they have read is saved with the tasks, so nothing is asked twice
        assert tasks.Tasks(LocalMind(mind.home)).catch_up() == []
    assert len(tasks.Tasks(LocalMind(mind.home)).held["events"]) == events
    shown = again.describe(task)
    assert shown["rests_on"][0]["says"] == "The main fuse is 100 amps." and shown["rests_on"][0]["now"]["says"] == "The main fuse is 60 amps."
    assert len(shown["reconsider_because"]) == 1 and again.store.log.verify()["matches"]


@pytest.fixture
def chain(mind):
    """Seventy memories, each drawn from the one before. Following used to stop at sixty-four, and said nothing."""
    first = key = keep(mind, "The spring flows.")
    for number in range(70):
        key = keep(mind, f"Conclusion number {number} about the spring.", "inference", own=True, grounds=[key])
    return mind, first, key


def test_nothing_that_leans_on_a_change_is_left_out_in_silence(chain, monkeypatch):
    mind, first, last = chain
    work = tasks.open_tasks(mind)
    task = suggest(work, "Lay the pipe.", ["abigail"], say(mind, "Lay it."), evidence=[last], found="Laid.")["task"]
    reached = mind.open()[1].store.reaching([first])
    assert reached["complete"] and len(reached["items"]) == 71 and reached["items"][-1]["path"][0] == first
    correct(mind, first, "The spring is dry.")
    assert work.catch_up() == [task]
    work.change(task, "still enough", "The pipe serves the tank too.", say(mind, "Fine."))
    monkeypatch.setattr(mind_log, "REACH", 71)
    keep(mind, "Conclusion number 71 about the spring.", "inference", own=True, grounds=[last])
    correct(mind, first, "The spring is back.")
    assert work.catch_up() == [task]
    assert "More leans on it than could be followed" in work.describe(task)["reconsider_because"][-1]


def test_what_a_memory_supports_is_reached_when_it_changes(mind):
    claim = keep(mind, "The well is safe to drink from.")
    test = keep(mind, "The laboratory found nothing in the well.", relates=[{"key": claim, "relation": "supports"}])
    against = keep(mind, "The well lies below the old tip.")
    leaning = keep(mind, "The café can use the well.", "inference", own=True, grounds=[claim])
    work = tasks.open_tasks(mind)
    task = suggest(work, "Plan the café's water.", ["abigail"], say(mind, "Plan it."), evidence=[leaning], found="From the well.")["task"]
    correct(mind, test, "The laboratory tested another well.")
    assert work.catch_up() == [task]  # the evidence went, so what it supported, and what was drawn from that, is in question
    work.change(task, "still enough", "A second test was clean.", say(mind, "Another test was clean."))
    keep(mind, "Runoff from the tip reaches the well.", "dissonance", own=True, grounds=[against], relates=[{"key": claim, "relation": "contradicts"}])
    assert work.catch_up() == [task]  # and what stands against a claim bears on everything drawn from it


# --- whose words, and what they meant ------------------------------------------------------

def test_jethro_is_told_by_the_host_who_acts_and_refuses_the_rest(mind):
    tap = keep(mind, "The tap by the shed is off.")
    work = tasks.open_tasks(mind)
    task = suggest(work, turn=say(mind, "What next?"), evidence=[tap])["task"]
    with pytest.raises(work.errors, match="does not speak for"):
        work.engine.undertake(task, "person-hana", because="They would surely agree.")
    work.change(task, "undertake", "Asked and answered.", say(mind, "I'll check it tonight."), "speaker", quote="I'll check it tonight.")
    row = next(row for row in work.find(task=task)["history"] if row["what"] == "commitment undertaken")
    assert row["by"] == "Hana" and "quoted from the message" in row["known_by"]
    suggested = next(row for row in work.find(task=task)["history"] if row["what"] == "task created")
    assert suggested["by"] == "Abigail"


def test_a_wrong_reading_of_someones_words_can_be_put_right(mind):
    tap = keep(mind, "The tap by the shed is off.")
    work = tasks.open_tasks(mind)
    task = suggest(work, turn=say(mind, "What next?"), evidence=[tap])["task"]
    work.change(task, "undertake", "They seemed to agree.", say(mind, "Checking the tap sounds good."), "speaker", quote="Checking the tap sounds good.")
    no = "I didn't say I would do it."
    back = work.change(task, "misread", "They had only liked the idea.", say(mind, no), "speaker", quote=no)
    assert back["standing"] == "suggested" and "undertaken by" not in back
    text = json.dumps(work.find(task=task)["history"], ensure_ascii=False)
    assert "Recorded by mistake" in text and "sounds good" in text  # both what was recorded and that it was wrong
    work.change(task, "undertake", "Now they did.", say(mind, "All right, I will."), "speaker", quote="All right, I will.")
    work.change(task, "done", "They reported.", say(mind, "I looked at it."), "speaker", quote="I looked at it.", found="Looked.")
    wrong = "I only looked at the shed, not the tap."
    assert work.change(task, "misread", "It was the shed.", say(mind, wrong), "speaker", quote=wrong)["standing"] == "in progress"
    enough = "The tap runs."
    work.change(task, "realised", "They said so.", say(mind, enough), "speaker", quote=enough, found="It runs.")
    wrong = "No, I meant the other tap runs."
    assert work.change(task, "misread", "The other tap.", say(mind, wrong), "speaker", quote=wrong)["standing"] == "to reconsider"


def test_a_person_can_put_something_off_without_declining_it(mind):
    tap = keep(mind, "The tap by the shed is off.")
    work = tasks.open_tasks(mind)
    task = suggest(work, turn=say(mind, "What next?"), evidence=[tap])["task"]
    later = work.change(task, "defer", "Not this month.", say(mind, "Not now, maybe in May."), "speaker", quote="Not now, maybe in May.")
    assert later["standing"] == "put off" and later["suggested to"] == ["Hana"]
    assert work.change(task, "undertake", "They are ready.", say(mind, "I'll do it today."), "speaker", quote="I'll do it today.")["standing"] == "undertaken"


def test_joint_work_is_one_task_with_two_executions(mind):
    tap = keep(mind, "The tap by the shed is off.")
    work = tasks.open_tasks(mind)
    task = suggest(work, "Map the pipes.", ["abigail", "speaker"], say(mind, "Together?"), evidence=[tap])["task"]
    work.change(task, "undertake", "Yes.", say(mind, "I'll walk them."), "speaker", quote="I'll walk them.")
    work.change(task, "begin", "Started.", say(mind, "I'm walking them now."), "speaker", quote="I'm walking them now.")
    work.change(task, "begin", "Drawing as they walk.", say(mind, "Go on."))
    runs = work.engine.navigate(task)["executions"]
    assert len(runs) == 2 and all(row["with"] for row in runs) and not any(row["redundancy"] for row in runs)


def test_two_names_never_share_an_identifier(mind, monkeypatch):
    work = tasks.open_tasks(mind)
    tap = keep(mind, "The tap by the shed is off.")
    for number, name in enumerate(("Ada B", "Ada-B", "Abigail Stone")):
        monkeypatch.setenv("ABIGAIL_PARTICIPANT", name)
        suggest(work, f"Look at thing {number * 111}.", turn=say(mind, "x"), evidence=[tap], serves=f"Purpose {number}")
    people = {row["name"]: key for key, row in work.held["participants"].items()}
    assert len(people) == 4 - ("Abigail" not in people) and len(set(people.values())) == len(people) and people["Ada B"] == "person-ada-b"


# --- what is worth saying ---------------------------------------------------------------------

def test_a_change_of_reasons_is_told_although_the_task_looks_the_same(mind):
    tap = keep(mind, "The tap by the shed is off.", turn=say(mind, "The tap by the shed is off.", "seed"))
    work = tasks.open_tasks(mind)

    def hook(text, session):
        return mind.event({"hook_event_name": "UserPromptSubmit", "session_id": session, "turn_id": text, "prompt": text})

    task = suggest(work, "Mend the tap by the shed.", turn=say(mind, "Hm.", "seed"), evidence=[tap])["task"]
    assert "not yet put to them" in hook("Good morning.", "one")
    turn = say(mind, "I'll mend it on Friday.", "one")
    work.change(task, "undertake", "Agreed.", turn, "speaker", quote="I'll mend it on Friday.")
    assert f"- {task}" not in hook("Lovely weather.", "one") and f"- {task}" not in hook("Good evening.", "two")  # they said it themselves
    correct(mind, tap, "The tap by the shed was removed.", "three")
    told = hook("Back again.", "four")
    assert f"- {task} [undertaken" in told and "theirs, and this has changed: what it rests on" in told
    assert f"- {task}" not in hook("What a day.", "five")  # and once is enough


def test_results_come_in_order_and_only_the_last_says_that_it_is_enough(mind):
    load = keep(mind, "The load is 40 boxes.")
    work = tasks.open_tasks(mind)
    task = suggest(work, "Estimate the trips.", ["abigail"], say(mind, "Go."), evidence=[load], found="Four trips.")["task"]
    for text, found in (("The load is 90 boxes.", "Nine trips."), ("The load is 11 boxes.", "Two trips.")):
        correct(mind, load, text)
        work.catch_up()
        work.change(task, "realised", "Looked again.", say(mind, "Again."), "abigail", found=found, evidence=[load])
    assert [(row["found"], row["status"]) for row in work.results(task)] == [
        ("Four trips.", "judged enough at the time"), ("Nine trips.", "judged enough at the time"), ("Two trips.", "judged enough")]


def test_a_conclusion_can_rest_on_what_was_just_said(mind):
    turn = say(mind, "The load is 40 boxes.")
    early = retention.retain(mind, "Four trips are needed.", "inference", "self", {"consequentiality": "x"}, turn=turn, grounds=["this turn"])
    assert early["status"] == "refused" and "Nothing has been retained from this message yet" in early["reason"]
    said = retention.retain(mind, "The load is 40 boxes.", "experience", "speaker", {"consequentiality": "x"}, turn=turn, quote="The load is 40 boxes.")
    drawn = retention.retain(mind, "Four trips are needed.", "inference", "self", {"consequentiality": "x"}, turn=turn, grounds=["this turn"])
    assert drawn["status"] == "retained" and said["reference"][1] in json.dumps(controls.show(mind, drawn["reference"][1])["grounds"])


def test_what_was_enough_is_asked_again_for_a_purpose_added_later(mind):
    load = keep(mind, "The load is 40 boxes.")
    work = tasks.open_tasks(mind)
    task = suggest(work, "Estimate the trips.", ["abigail"], say(mind, "Go."), evidence=[load], serves="Book the van", found="Four trips.")["task"]
    assert work.standing(task) == "realised"
    suggest(work, "Estimate the trips.", ["abigail"], say(mind, "And the cost?"), evidence=[load], serves="Agree a price", same_as=task)
    assert work.standing(task) == "to reconsider" and "also serves “Agree a price”" in work.describe(task)["reconsider_because"][0]
    work.change(task, "still enough", "The price is by the trip.", say(mind, "Fine."), "abigail")
    assert work.standing(task) == "realised"


@pytest.mark.skipif(sys.platform == "win32", reason="it moves files that this process has open, which Windows does not allow")
def test_a_mind_put_back_to_an_earlier_state_is_compared_and_not_replayed(mind):
    fuse = keep(mind, "The main fuse is 100 amps.")
    work = tasks.open_tasks(mind)
    task = suggest(work, "Size the oven.", ["abigail"], say(mind, "Size it."), evidence=[fuse], found="Nine kilowatts.")["task"]
    earlier = shutil.copytree(mind.log, mind.home.parent / "earlier")
    correct(mind, fuse, "The main fuse is 60 amps.")
    work.catch_up()
    work.change(task, "realised", "Done again.", say(mind, "Again."), "abigail", found="Five kilowatts.", evidence=[fuse])
    assert work.standing(task) == "realised"
    shutil.rmtree(mind.log)
    shutil.copytree(earlier, mind.log)
    again = tasks.Tasks(LocalMind(mind.home))
    assert again.catch_up() == [task] and "brought back to an earlier state" in again.describe(task)["reconsider_because"][0]
    assert again.catch_up() == [] and again.behind() == 0
    ground = again.describe(task)["rests_on"][0]
    assert ground["stands"] == "no longer held" and ground["says"] is None and ground["now"]["says"] == "The main fuse is 100 amps."


@pytest.mark.parametrize("looked", [True, False])
@pytest.mark.skipif(sys.platform == "win32", reason="it moves files that this process has open, which Windows does not allow")
def test_a_revision_number_that_comes_round_again_is_not_taken_for_the_old_one(mind, looked, monkeypatch):
    """The log is put back and grows past the old number, with or without a look at the tasks in between."""
    fuse = keep(mind, "The main fuse is 100 amps.")
    earlier = shutil.copytree(mind.log, mind.home.parent / "earlier")
    correct(mind, fuse, "The main fuse is 60 amps.")
    work = tasks.open_tasks(mind)
    task = suggest(work, "Size the oven.", ["abigail"], say(mind, "Size it."), evidence=[fuse], found="Five kilowatts.")["task"]
    work.catch_up()
    assert work.standing(task) == "realised"
    shutil.rmtree(mind.log)
    shutil.copytree(earlier, mind.log)
    time.sleep(2.5)  # memories are dated to the second, and the clock of WSL can go back by more than one
    if looked:
        assert tasks.Tasks(LocalMind(mind.home)).catch_up() == [task]
        tasks.Tasks(LocalMind(mind.home)).change(task, "still enough", "It is.", None, "abigail")
    again = LocalMind(mind.home)
    with monkeypatch.context() as patched:
        if not looked:
            patched.setattr(tasks.Tasks, "catch_up", lambda self: [])
        correct(again, fuse, "The main fuse is 80 amps.")
        keep(again, "The oven door sticks.")
    work = tasks.Tasks(LocalMind(mind.home))
    work.catch_up()
    assert work.standing(task) == "to reconsider" and work.behind() == 0
    assert work.catch_up() == []


def test_only_the_reasons_that_are_still_open_are_given(mind):
    fuse, load = keep(mind, "The main fuse is 100 amps."), keep(mind, "The load is 40 boxes.")
    work = tasks.open_tasks(mind)
    task = suggest(work, "Plan the day.", ["abigail"], say(mind, "Plan."), evidence=[fuse, load], found="Two trips.")["task"]
    correct(mind, fuse, "The main fuse is 60 amps.")
    work.catch_up()
    work.change(task, "still enough", "The fuse does not matter here.", say(mind, "Fine."), "abigail")
    correct(mind, load, "The load is 90 boxes.")
    work.catch_up()
    assert [("90 boxes" in why) for why in work.describe(task)["reconsider_because"]] == [True]
