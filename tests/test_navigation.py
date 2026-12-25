"""Following real references through a real mind, its tasks, its agenda and its meanings."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
from test_tasks import ROOTS, keep, say, suggest
from test_tasks import mind as mind  # the same ordinary mind

from abigail import (
    agenda,
    attention,
    controls,
    everyday,
    native_cognition,
    navigation,
    overview,
    refs,
    retention,
    tasks,
)

MAHALATH = os.environ.get("ABIGAIL_M2_MAHALATH_ROOT")
pytestmark = pytest.mark.skipif(not (all(ROOTS.values()) and MAHALATH), reason="set the ABIGAIL_M2_*_ROOT variables")


def links(node, kind=None):
    return [link["to"] for link in node["links"] if kind in (None, link["type"])]


@pytest.fixture
def garden(mind, tmp_path):
    """A mind with a corrected memory, an inference from it, a question on the agenda and work that arose from both."""
    main = keep(mind, "The water main is on until June.")
    turn = say(mind, "Plan the watering.")
    plan = keep(mind, "Watering can run every evening until June.", "inference", own=True, turn=turn, grounds=[main])
    item = {"source_kind": "question", "source_standing": "open", "title": "Drought", "statement": "What would a dry spring need?",
            "ed": {}, "measures": {"rests_on_it": 0}, "source": "notes", "scripture": [], "digest": "d"}
    (tmp_path / "questions.json").write_text(json.dumps({"items": {"agenda:garden:1": item}}))
    agenda.Agenda.receive(mind, tmp_path / "questions.json")
    work = tasks.open_tasks(mind)
    task = suggest(work, "Plan the watering.", ["abigail"], turn, evidence=[plan], came_from="agenda:garden:1")["task"]
    work.change(task, "realised", "It is worked out.", turn, found="Every evening.", evidence=[plan])
    asked = suggest(work, "Read the meter.", ["speaker"], turn, evidence=[main], waits_for=[task])["task"]
    controls.correct(mind, main, "The water main goes off in April.")
    work.catch_up()
    return mind, main, plan, task, asked


def test_one_can_walk_from_a_task_to_everything_that_explains_it_and_back(garden):
    mind, main, plan, task, asked = garden
    seen = navigation.Navigator(mind)
    node = seen.look(task)
    assert node["service"] == "jethro" and node["about"]["standing"] == "to reconsider"
    assert "goes off in April" in node["about"]["reconsider"][0]["because"]
    ground, = links(node, "rests on")
    assert refs.parse(ground).id == plan
    memory = seen.look(ground)
    assert memory["service"] == "abigail" and links(memory, "gives grounds for") == [node["ref"]]
    first = next(link for link in memory["links"] if link["type"] == "rests on")
    assert first["to"].endswith(f"{main}@1") and first["standing"] == "supplied, and changed since"
    earlier = seen.look(first["to"])
    assert earlier["current"] is False and earlier["title"] == "The water main is on until June."
    assert seen.look(links(earlier, "is followed by")[0])["title"] == "The water main goes off in April."
    assert plan in "".join(links(seen.look(main), "is relied on by"))
    kept = seen.look(links(earlier, "was kept in")[0])
    assert first["to"] in links(kept, "wrote")
    question = seen.look(links(node, "arose from")[0])
    assert question["title"] == "What would a dry spring need?" and links(question, "gave rise to") == [node["ref"]]
    for kind in ("serves", "is enough when", "is undertaken by", "produced"):
        other = seen.look(links(node, kind)[0])
        assert node["ref"] in links(other)  # every link can be followed back
    waiting = seen.look(asked)
    assert links(waiting, "waits for") == [node["ref"]] and "a suggestion, and not a commitment" in json.dumps(waiting)


def test_a_walk_is_bounded_and_says_so(garden):
    mind, main, _, task, _ = garden
    seen = navigation.Navigator(mind)
    whole = seen.walk(task, depth=4, limit=100)
    assert whole["complete"] and any(refs.parse(thing["ref"]).id == main for thing in whole["things"])
    assert all(len(thing["path"]) <= 4 for thing in whole["things"])
    part = seen.walk(task, depth=2, limit=4)
    assert not part["complete"] and len(part["things"]) == 4
    assert seen.look(task, limit=2)["more"] > 0
    with pytest.raises(ValueError, match="one to four"):
        seen.walk(task, depth=9)


def test_looking_changes_nothing(garden):
    mind, _, _, task, _ = garden
    before = [(mind.home / name / "records.jsonl").read_bytes() for name in ("log", "tasks")]
    navigation.Navigator(mind).walk(task, depth=4, limit=100)
    overview.now(mind)
    assert before == [(mind.home / name / "records.jsonl").read_bytes() for name in ("log", "tasks")]


def test_what_is_held_elsewhere_or_unknown_is_said_plainly(garden):
    mind, *_ = garden
    seen = navigation.Navigator(mind)
    assert "Ed holds the text" in seen.look("ed:passage:John.15.4")["about"]["held_elsewhere"]
    assert "another mind" in seen.look("abigail:mind-00000000/memory/u-1")["about"]["held_elsewhere"]
    for text in ("u-nothing", "task-nothing", refs.of(mind, "change", "9999"), refs.of(mind, "intent", "x", service="jethro")):
        with pytest.raises(ValueError):
            seen.look(text)


def test_a_meaning_and_its_history_belong_to_mahalath(mind):
    everyday.open_meanings(mind, Path(MAHALATH))
    turn = say(mind, "By dry I mean a week without rain.")
    first = native_cognition.define(mind, Path(MAHALATH), "dry", "A week without rain.", "By dry I mean a week without rain.", turn)
    turn = say(mind, "Make dry ten days.")
    native_cognition.define(mind, Path(MAHALATH), "dry", "Ten days without rain.", "Make dry ten days.", turn, refines=first["reference"][0])
    seen = navigation.Navigator(mind)
    node = seen.look(refs.of(mind, "meaning", first["reference"][0], service="mahalath"))
    assert node["about"]["sense"] == "Ten days without rain."
    assert seen.look(links(node, "follows")[0])["about"]["sense"] == "A week without rain."


def test_the_overview_and_the_commands(garden):
    mind, main, _, task, asked = garden
    found = overview.now(mind)
    assert [row["task"] for row in found["to_reconsider"]] == [task] and [row["task"] for row in found["suggested"]] == [asked]
    assert any("corrected" in row["what"] for row in found["changed_lately"])
    assert found["waiting_questions"] == 1

    def run(*words, code=0):
        done = subprocess.run([sys.executable, "-m", "abigail.interactive", "--mind", str(mind.home), *words], capture_output=True, text=True)
        assert done.returncode == code, done.stderr
        return done.stdout + done.stderr

    shown = run("now")
    assert "Worth another look" in shown and "Suggested, and not agreed by anyone" in shown and main in shown
    assert json.loads(run("now", "--json"))["to_reconsider"][0]["task"] == task
    assert "rests on" in run("look", task) and "Within 2 steps" in run("look", main, "--depth", "2")
    assert "No memory" in run("look", "u-none", code=1)
    assert asked in run("tasks", "yours")
    assert "few words" in run("task", asked, "accept", code=1)
    assert "undertaken by Hana" in run("task", asked, "accept", "I'll read it on Friday.")
    assert "done, and not yet judged enough" not in run("task", asked, "done", "It reads 412.")  # it still waits for the other task
    assert "412" in run("task", asked)


def test_a_conversation_is_given_each_thing_once_and_told_when_it_changes(mind, monkeypatch):
    tap = keep(mind, "The tap by the shed is off.", turn=say(mind, "The tap by the shed is off.", "seed"))
    work = tasks.open_tasks(mind)
    task = suggest(work, "Mend the tap by the shed.", turn=say(mind, "Hm.", "seed"), evidence=[tap])["task"]

    def hook(text, session):
        return mind.event({"hook_event_name": "UserPromptSubmit", "session_id": session, "turn_id": text, "prompt": text})

    first = hook("Good morning.", "one")
    assert f"- {task} [suggested; suggested to Hana; not yet put to them]" in first
    second = hook("Is the shed tap mended?", "one")
    assert f"- {task}" not in second and task in second  # named, and not repeated
    assert f"- {tap}" not in second
    assert task not in hook("Lovely weather.", "two").split("The wider mind")[0]  # told once, so another morning is left in peace
    assert "holds 1 more open task" in hook("Still lovely.", "three")
    assert "bears on this message" in hook("Who will mend the shed tap?", "four")
    retention.retain(mind, "The tap by the shed drips.", "experience", "speaker", {"dissonance": "It was off."},
                     turn=say(mind, "No: the tap by the shed drips.", "two"), quote="the tap by the shed drips", supersedes=tap)
    assert "The tap by the shed drips." in hook("And now?", "one")
    mind.event({"hook_event_name": "SessionStart", "session_id": "one"})
    assert f"- {task}" in hook("Is the shed tap mended yet?", "one")  # its text was dropped, so it is given again
    monkeypatch.setattr(attention, "_work", lambda *_: (_ for _ in ()).throw(RuntimeError("broken")))
    assert "task list could not be read" in hook("Is the shed tap mended now?", "five")
