"""Work, kept by the pinned Jethro over real Tirzah records. Nothing here is a stand-in for a supplier."""

import json
import os
import re
from pathlib import Path

import pytest

from abigail import continuity, controls, interactive, refs, retention, tasks
from abigail.interactive import LocalMind

ROOTS = {name: os.environ.get(f"ABIGAIL_M2_{name}_ROOT") for name in ("TIRZAH", "KETURAH", "JETHRO")}
pytestmark = pytest.mark.skipif(
    not all(ROOTS.values()), reason="set ABIGAIL_M2_TIRZAH_ROOT, _KETURAH_ROOT and _JETHRO_ROOT"
)


@pytest.fixture
def mind(tmp_path, monkeypatch):
    local = LocalMind(tmp_path / "mind")
    local.initialise(Path(ROOTS["TIRZAH"]), Path(ROOTS["KETURAH"]))
    retention.configure(local, True, "running a community garden")
    monkeypatch.setenv("ABIGAIL_PARTICIPANT", "Hana")
    return local


def say(mind, text, session="s"):
    mind.event(
        {"hook_event_name": "UserPromptSubmit", "session_id": session, "turn_id": text[:40], "prompt": text}
    )
    return next(
        row["handle"]
        for row in (json.loads(path.read_text()) for path in (mind.home / "turns").glob("*.json"))
        if row["session"] == session
    )


def keep(mind, text, kind="experience", own=False, turn=None, **more):
    kept = retention.retain(
        mind,
        text,
        kind,
        "self" if own else "speaker",
        {"consequentiality": "Affects the garden."},
        turn=turn or say(mind, text),
        quote=None if own else text,
        **more,
    )
    assert "reference" in kept, kept
    return kept["reference"][1]


def suggest(work, what="Check the tap by the shed.", whom=("speaker",), turn=None, **more):
    given = {
        "because": "Nobody can water until it runs.",
        "serves": "Keep the beds watered",
        "enough_when": "Water runs from the tap.",
        **more,
    }
    return work.suggest(what, list(whom), turn=turn, **given)


def test_a_suggestion_is_not_a_commitment_until_that_person_says_so(mind, monkeypatch):
    tap = keep(mind, "The tap by the shed is off.")
    work = tasks.open_tasks(mind)
    made = suggest(work, turn=say(mind, "What next?"), evidence=[tap])
    task = made["task"]
    assert (
        made["standing"] == "suggested" and made["suggested to"] == ["Hana"] and "undertaken by" not in made
    )
    assert made["rests_on"] == [
        {"ref": refs.of(mind, "memory", tap, 1), "says": "The tap by the shed is off.", "stands": "as it was"}
    ]
    assert not [rel for rel in work.held["relationships"].values() if rel["kind"] == "undertaken_by"]
    turn = say(mind, "Yes, I'll check it tonight.")
    with pytest.raises(ValueError, match="exact words"):
        work.change(task, "undertake", "They agreed.", turn, "speaker", quote="I promise to check it")
    with pytest.raises(ValueError, match="exact words"):
        work.change(task, "undertake", "They agreed.", turn, "speaker")
    monkeypatch.setenv("ABIGAIL_PARTICIPANT", "Omar")
    other = say(mind, "Hana will do it.", "o")
    with pytest.raises(ValueError, match="Only the person who is speaking"):
        work.change(task, "undertake", "Omar says so.", other, "Hana", quote="Hana will do it.")
    monkeypatch.setenv("ABIGAIL_PARTICIPANT", "Hana")
    taken = work.change(
        task, "undertake", "Asked and answered.", turn, "speaker", quote="I'll check it tonight."
    )
    assert (
        taken["standing"] == "undertaken"
        and taken["undertaken by"] == ["Hana"]
        and "suggested to" not in taken
    )
    with pytest.raises(ValueError, match="Hana undertook this"):
        work.change(task, "realised", "It seems fine.", turn, found="Water runs.", evidence=[tap])
    done = work.change(
        task,
        "done",
        "Reported.",
        say(mind, "I opened the valve."),
        "speaker",
        quote="I opened the valve.",
        found="Valve opened.",
    )
    assert done["standing"] == "done, and not yet judged enough"  # carried out is not the same as enough
    turn = say(mind, "The tap runs well now.")
    runs = keep(mind, "The tap runs well now.", turn=turn)
    enough = work.change(
        task,
        "realised",
        "Reported.",
        turn,
        "speaker",
        quote="The tap runs well now.",
        found="Water runs.",
        evidence=["this turn"],
    )
    assert enough["standing"] == "realised" and enough["found"] == ["Valve opened.", "Water runs."]
    assert runs in [refs.parse(row["ref"]).id for row in enough["rests_on"]]


def test_agreeing_to_part_commits_to_that_part_only(mind):
    tap = keep(mind, "The tap by the shed is off.")
    work = tasks.open_tasks(mind)
    task = suggest(work, "Check the tap and ring the plumber.", turn=say(mind, "What next?"), evidence=[tap])[
        "task"
    ]
    taken = work.change(
        task,
        "undertake",
        "They said so.",
        say(mind, "I'll check the tap."),
        "speaker",
        quote="I'll check the tap.",
        what="Check the tap.",
    )
    assert taken["what"] == "Check the tap." and taken["undertaken by"] == ["Hana"]


def test_a_declined_suggestion_stays_declined(mind):
    tap = keep(mind, "The tap by the shed is off.")
    work = tasks.open_tasks(mind)
    task = suggest(work, turn=say(mind, "What next?"), evidence=[tap])["task"]
    said = work.change(
        task,
        "decline",
        "Not theirs to do.",
        say(mind, "No, the plumber does that."),
        "speaker",
        quote="No, the plumber does that.",
    )
    assert (
        said["standing"] == "declined"
        and work.find("yours")["found"] == 0
        and work.find("finished")["found"] == 1
    )
    assert "No, the plumber does that." in json.dumps(work.find(task=task)["history"], ensure_ascii=False)
    again = suggest(work, turn=say(mind, "Hm."), evidence=[tap])
    assert again["status"] == "already known" and again["standing"] == "declined"
    with pytest.raises(ValueError, match="evidence that has changed"):
        work.change(task, "suggest again", "Worth another try.", say(mind, "Hm hm."))


def test_abigails_own_work_and_what_it_may_claim(mind):
    tap = keep(mind, "The tap by the shed is off.")
    work = tasks.open_tasks(mind)
    turn = say(mind, "Can you work out which beds need water first?")
    with pytest.raises(ValueError, match="what understanding gives rise"):
        suggest(work, "Order the beds.", ["abigail"], turn, evidence=[])
    with pytest.raises(ValueError, match="not a memory"):
        suggest(work, "Order the beds.", ["abigail"], turn, evidence=["u-invented"])
    with pytest.raises(ValueError, match="turn reference"):
        suggest(work, "Order the beds.", ["abigail"], "f" * 32, evidence=[tap])
    task = suggest(
        work,
        "Order the beds by need.",
        ["abigail"],
        turn,
        evidence=[tap],
        quote="Can you work out which beds need water first?",
        constraints=["The beans come first."],
    )["task"]
    shown = work.describe(task)
    assert shown["standing"] == "undertaken" and shown["constraints"] == ["The beans come first."]
    assert work.held["tasks"][task]["basis"] == "stated"
    with pytest.raises(ValueError, match="what shows that it is enough"):
        work.change(task, "realised", "Finished.", turn, found="Beans, then peas.")
    order = keep(mind, "Beans, then peas, then the rest.", "inference", own=True, turn=turn, grounds=[tap])
    assert (
        work.change(
            task, "realised", "It answers the question.", turn, found="Beans, then peas.", evidence=[order]
        )["standing"]
        == "realised"
    )
    done = suggest(
        work,
        "Estimate the water used.",
        ["abigail"],
        say(mind, "How much water is that?"),
        evidence=[order],
        found="40 litres.",
    )
    assert done["standing"] == "realised" and done["found"] == ["40 litres."]
    with pytest.raises(ValueError, match="your own finished work"):
        suggest(
            work,
            "Fill the butt.",
            ["speaker"],
            say(mind, "And the butt?"),
            evidence=[order],
            found="It is full.",
        )
    assert work.held["participants"].keys() <= {"abigail", "person-hana"}
    assert not [
        rel for rel in work.held["relationships"].values() if rel["target"] == "person-hana"
    ]  # no person was given anything


def test_changed_understanding_brings_finished_work_back_as_a_question(mind):
    main = keep(mind, "The water main is on until June.")
    turn = say(mind, "Plan the watering.")
    plan = keep(
        mind, "Watering can run every evening until June.", "inference", own=True, turn=turn, grounds=[main]
    )
    work = tasks.open_tasks(mind)
    first = suggest(work, "Plan the watering.", ["abigail"], turn, evidence=[plan])["task"]
    printer = keep(mind, "The printer is in the shed.")
    second = suggest(
        work,
        "Print the rota.",
        ["abigail"],
        turn := say(mind, "Go on."),
        evidence=[printer],
        waits_for=[first],
    )["task"]
    assert work.describe(second)["standing"] == "waiting"
    for task, shown in ((first, plan), (second, printer)):
        work.change(task, "realised", "It is worked out.", turn, found="A plan.", evidence=[shown])
    assert {work.standing(task) for task in (first, second)} == {"realised"}
    keep(mind, "The gate sticks.")
    assert work.catch_up() == []  # unrelated
    turn = say(mind, "Correction: the water main goes off in April.")
    retention.retain(
        mind,
        "The water main goes off in April.",
        "experience",
        "speaker",
        {"dissonance": "The plan assumed June."},
        turn=turn,
        quote="the water main goes off in April",
        supersedes=main,
    )
    again = continuity.to_look_at_again(mind)
    assert any(row["key"] == plan and row["revised"] == main and row["evidence"] is False for row in again)
    assert (
        first in work.catch_up()
    )  # the note names what rests on it; the task is reopened only when catch_up is asked
    shown = work.describe(first)
    assert shown["standing"] == "to reconsider" and "goes off in April" in shown["reconsider_because"][0]
    assert work.standing(second) == "to reconsider"  # it relied on the first
    events = len(work.held["events"])
    assert work.catch_up() == [] and len(work.held["events"]) == events
    settled = work.change(first, "still enough", "The rota already stops in March.", turn)
    assert settled["standing"] == "realised" and work.standing(second) == "realised"
    assert all(row["stands"] == "as it was" for row in settled["rests_on"])
    history = [row["what"] for row in work.find(task=first)["history"]]
    assert "outcome realised" in history and "reconsideration pertinent" in history


def test_a_refinement_asks_again_only_where_it_stands_against_what_was_held(mind):
    length = keep(mind, "The open day lasts ninety minutes.")
    work = tasks.open_tasks(mind)
    task = suggest(
        work,
        "Time the open day.",
        ["abigail"],
        say(mind, "Time it."),
        evidence=[length],
        found="Three parts of thirty.",
    )["task"]
    keep(mind, "The open day starts at ten.", relates=[{"key": length, "relation": "refines"}])
    assert work.catch_up() == [] and work.standing(task) == "realised"
    text = "The open day has to end after an hour."
    retention.retain(
        mind,
        text,
        "experience",
        "speaker",
        {"dissonance": "It was ninety minutes."},
        turn=say(mind, text),
        quote=text,
        relates=[{"key": length, "relation": "refines"}],
    )
    assert work.catch_up() == [task] and work.standing(task) == "to reconsider"


def test_an_answer_brings_forward_the_work_that_waited_for_it(mind):
    question = keep(mind, "Is the borehole licensed?", "question", own=True)
    work = tasks.open_tasks(mind)
    turn = say(mind, "Think about the borehole.")
    task = suggest(
        work, "Compare the pumps for the borehole.", ["abigail"], turn, evidence=[question], awaits=question
    )["task"]
    assert work.describe(task)["standing"] == "waiting" and question in work.describe(task)["awaits"][0]
    assert not work.held["executions"] and not work._active("undertaken_by", task)
    keep(mind, "The borehole is licensed until 2030.", relates=[{"key": question, "relation": "answers"}])
    assert work.catch_up() == [task]
    assert work.describe(task)["standing"] == "suggested"  # it can be taken up now, and nobody has yet


def test_a_withdrawn_memory_is_shown_as_withdrawn(mind):
    tap = keep(mind, "The tap by the shed is off.")
    work = tasks.open_tasks(mind)
    task = suggest(work, turn=say(mind, "What next?"), evidence=[tap])["task"]
    controls.withdraw(mind, tap)
    assert work.catch_up() == []  # it was never finished, so there is no result to question
    assert work.describe(task)["rests_on"][0] == {
        "ref": refs.of(mind, "memory", tap, 1),
        "says": None,
        "stands": "withdrawn",
    }


def test_tasks_survive_a_restart_and_a_backup(mind, tmp_path):
    tap = keep(mind, "The tap by the shed is off.")
    task = suggest(tasks.open_tasks(mind), turn=say(mind, "What next?"), evidence=[tap])["task"]
    before = tasks.open_tasks(mind).find(task=task)
    controls.backup(mind, tmp_path / "saved.tgz")
    other = LocalMind(tmp_path / "other")
    controls.restore(other, tmp_path / "saved.tgz")
    assert (
        tasks.Tasks(other).find(task=task) == before
        and tasks.Tasks(LocalMind(mind.home)).find(task=task) == before
    )


def test_the_tools_say_why_they_refuse(mind):
    from keturah import capability

    declared, handlers = tasks.tools(capability, mind)
    assert len(declared) == 5
    assert "No task" in handlers["abigail.task_find"](task="task-none")["reason"]
    assert (
        handlers["abigail.task_change"](task="x", change="finish", because="y", turn="z")["status"]
        == "refused"
    )
    tap = keep(mind, "The tap by the shed is off.")
    made = handlers["abigail.task_suggest"](
        what="Mend the tap.",
        whom=["speaker"],
        because="No water.",
        serves="Water the beds",
        enough_when="It runs.",
        evidence=[tap],
        turn=say(mind, "Hm."),
    )
    assert made["status"] == "recorded"
    refused = handlers["abigail.task_change"](
        task=made["task"], change="begin", because="Now.", turn=say(mind, "Hm hm.")
    )
    assert refused["status"] == "refused" and "acceptance of responsibility" in refused["reason"]


def test_references_say_whose_and_which():
    one = refs.parse("abigail:mind-3f9a21c4/memory/u-3bdbe56ed4cbe34f@2")
    assert (one.service, one.instance, one.kind, one.id, one.number) == (
        "abigail",
        "mind-3f9a21c4",
        "memory",
        "u-3bdbe56ed4cbe34f",
        2,
    )
    for text, now in (
        ("jethro:task:task-1", "jethro/task/task-1"),
        ("ed:passage:John.15.4", "ed/passage/John.15.4"),
    ):
        assert str(refs.parse(text)) == now and refs.same(text, now)  # the form that Jethro 0.4 wrote
    assert refs.same("jethro:mind-1/task/task-1", "jethro/task/task-1") and not refs.same(
        "jethro:mind-1/task/task-1", "jethro:mind-2/task/task-1"
    )
    for text in ("memory", "abigail/", "a b/c/d", "agenda:cbo:17", "", None):
        with pytest.raises(ValueError, match="Not a reference"):
            refs.parse(text)
    assert not re.search(r"\s", str(one))


def test_references_agree_with_the_contract_that_the_suite_shares():
    published = json.loads(
        (Path(ROOTS["KETURAH"]) / "src" / "keturah" / "data" / "reference-v1.json").read_text()
    )
    assert published["contract"] == refs.CONTRACT
    for row in published["valid"]:
        ref = refs.parse(row["text"])
        assert (ref.service, ref.instance, ref.kind, ref.id, ref.revision) == tuple(
            row[name] for name in ("authority", "instance", "kind", "identifier", "revision")
        )
        assert str(ref) == row["text"]
    for row in published["invalid"][1:]:  # the first is the colon form, which is converted here
        with pytest.raises(ValueError, match="Not a reference"):
            refs.parse(row["text"])


def test_a_long_list_of_tasks_is_whole_for_a_person_and_says_what_it_leaves_out_for_a_model(mind, capsys):
    kept = keep(mind, "The garden has many parts.")
    work, turn = tasks.open_tasks(mind), say(mind, "What next?")
    names = [
        "Prune",
        "Water",
        "Rake",
        "Mow",
        "Dig",
        "Paint",
        "Mend",
        "Sort",
        "Weigh",
        "Label",
        "Stack",
        "Sweep",
        "Oil",
        "Sharpen",
        "Count",
        "Fetch",
        "Burn",
        "Lift",
        "Trim",
        "Wash",
        "Bind",
        "Sow",
        "Graft",
    ]
    made = [
        suggest(
            work,
            f"{name} the {thing} by hand.",
            ["abigail"],
            turn,
            evidence=[kept],
            distinct_because="It is other work.",
        )["task"]
        for name, thing in zip(
            names,
            [
                "apples",
                "beds",
                "leaves",
                "lawn",
                "trench",
                "fence",
                "gate",
                "seeds",
                "onions",
                "pots",
                "logs",
                "path",
                "hinge",
                "spade",
                "canes",
                "straw",
                "stumps",
                "turf",
                "hedge",
                "glass",
                "wheat",
                "peas",
                "pears",
            ],
            strict=True,
        )
    ]
    first = work.find("mine", limit=100)
    assert (
        first["found"] == 23
        and len(first["tasks"]) == tasks.MOST
        and first["not_shown"].startswith("3 more. Ask again with skip 20")
    )
    rest = work.find("mine", limit=100, skip=20)
    assert "not_shown" not in rest and {row["task"] for row in first["tasks"] + rest["tasks"]} == set(made)
    for command, whole in ((["tasks"], True), (["tasks", "mine"], True), (["now"], False)):
        interactive.main(["--mind", str(mind.home), *command])
        out = capsys.readouterr().out
        assert (sum(task in out for task in made) == 23) is whole and (
            "17 more. 'abigail tasks open' lists them all." in out
        ) is not whole
