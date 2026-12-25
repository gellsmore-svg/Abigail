"""What a program that shows a mind is given, over the real command."""

import json
import os
import subprocess
import sys

import pytest
from test_identity_and_evidence import correct
from test_tasks import ROOTS, keep, say, suggest
from test_tasks import mind as mind  # the same ordinary mind

from abigail import refs, tasks, view

pytestmark = pytest.mark.skipif(not all(ROOTS.values()), reason="set ABIGAIL_M2_TIRZAH_ROOT, _KETURAH_ROOT and _JETHRO_ROOT")


@pytest.fixture
def seen(mind):
    fuse = keep(mind, "The main fuse is 100 amps.")
    keep(mind, "Is the wiring sound?", "question", own=True)
    work = tasks.open_tasks(mind)
    sized = suggest(work, "Size the oven.", ["abigail"], say(mind, "Size it."), evidence=[fuse], found="Nine kilowatts.", serves="Bake for the fair")["task"]
    asked = suggest(work, "Ring the electrician.", turn=say(mind, "a"), evidence=[fuse], serves="Have a safe hall")["task"]
    waits = suggest(work, "Order the oven.", turn=say(mind, "b"), evidence=[fuse], waits_for=[asked], serves="Bake for the fair")["task"]
    correct(mind, fuse, "The main fuse is 60 amps.")
    return mind, view.View(mind), fuse, sized, asked, waits


def test_the_work_is_told_apart_by_whose_it_is_and_how_it_stands(seen):
    mind, shown, _, sized, asked, waits = seen
    rows = {row["task"]: row for row in shown.work()["tasks"]}
    assert rows[sized]["is"]["to_reconsider"] and rows[sized]["is"]["abigails"] and "60 amps" in rows[sized]["in_question_because"][0]
    assert rows[asked]["is"]["suggested_to_viewer"] and not rows[asked]["is"]["undertaken_by_viewer"] and not rows[asked]["is"]["blocked"]
    assert rows[waits]["is"]["blocked"] and rows[waits]["serves"][0]["says"] == "Bake for the fair"
    node = shown.look(rows[asked]["ref"])
    assert node["viewer_can"][:3] == ["accept", "decline", "later"] and "done" not in node["viewer_can"]
    after = shown.answer(asked, "accept", "I'll ring on Monday.")
    assert "release" in after["viewer_can"] and after["task"]["undertaken by"] == ["Hana"]
    event = next(row for row in after["task"]["history"] if row["what"] == "commitment undertaken")
    assert event["because"] == "I'll ring on Monday." and event["known_by"].startswith("typed in Noah")
    for name in after["viewer_can"]:  # whatever is offered is accepted by Jethro
        assert name in view.ANSWERS
    back = shown.answer(asked, "that was misread", "I pressed the wrong button.")
    assert "undertaken by" not in back["task"] and "accept" in back["viewer_can"]


def test_the_mind_shows_what_changed_and_what_that_bore_on(seen):
    mind, shown, fuse, sized, *_ = seen
    found = shown.understanding()
    change, = found["changes"]
    assert change["was"]["says"] == "The main fuse is 100 amps." and change["says"] == "The main fuse is 60 amps." and change["bears_on_is_complete"]
    assert found["unsettled"][0]["says"] == "Is the wiring sound?" and {row["says"] for row in found["intents"]} == {"Bake for the fair", "Have a safe hall"}
    assert "fuse" in shown.understanding("which fuse is fitted?")["understanding"][0]["says"]
    node = shown.look(refs.of(mind, "memory", fuse, 1))
    assert node["current"] is False and [row["state"] for row in node["revisions"]] == ["held now", "held earlier"]
    put = shown.correct(refs.of(mind, "memory", fuse), "The main fuse is 63 amps.")
    assert put["title"] == "The main fuse is 63 amps." and tasks.open_tasks(mind).behind() == 0
    assert shown.around(refs.of(mind, "task", sized, service="jethro"), 2)["things"]


def test_everything_that_is_offered_can_be_done(seen):
    """Each answer that Noah would show as open to the person is tried on a copy of the state, and Jethro accepts it."""
    mind, shown, _, _, asked, _ = seen
    for step in (None, ("accept", "Yes."), ("begin", "Started."), ("done", "Rang."), ("enough", "All well."), ("release", "Not mine."), ("that was misread", "It is.")):
        if step:
            shown.answer(asked, *step)
        work = tasks.open_tasks(mind)
        for name in shown.look(asked)["viewer_can"]:
            with pytest.raises(KeyError, match="undone"), work._writing(None, "speaker"):
                inner, work._writing = work._writing, lambda *_: _Same()
                try:
                    work.change(asked, view.ANSWERS[name], "Words.", who="speaker", found="Words.")
                finally:
                    work._writing = inner
                raise KeyError("undone")


class _Same:
    def __enter__(self):
        return None

    def __exit__(self, *_):
        return False


def test_the_command_answers_line_by_line_and_refuses_plainly(seen):
    mind, _, fuse, *_ = seen
    lines = [{"id": 1, "op": "hello"}, {"id": 2, "op": "look", "ref": fuse}, {"id": 3, "op": "look", "ref": "u-none"}, {"id": 4, "op": "delete"},
             {"id": 5, "op": "answer", "task": "x", "answer": "accept", "words": "y", "viewer": "Omar"}]
    done = subprocess.run([sys.executable, "-m", "abigail.interactive", "--mind", str(mind.home), "view"], capture_output=True, text=True,
                          input="\n".join([*map(json.dumps, lines), "not json"]) + "\n", env=os.environ, timeout=60)
    answers = [json.loads(line) for line in done.stdout.splitlines()]
    assert [row["ok"] for row in answers] == [True, True, False, False, False, False], done.stderr
    assert answers[0]["result"]["viewer"] == "Hana" and answers[0]["result"]["schema"] == view.SCHEMA
    assert "No memory" in answers[2]["error"] and "op must be" in answers[3]["error"] and "viewer" in answers[4]["error"]
