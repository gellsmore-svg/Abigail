"""Thinking that is carried on by one model after another. The matter is invented: whether an unheard sound is a sound."""

import json
import time

import pytest
from test_tasks import ROOTS, keep, say
from test_tasks import mind as mind  # the same ordinary mind

from abigail import attention, cognition, controls, graph, retention, scrutiny, self_description, tasks

ROOTED = {**ROOTS, **{name: __import__("os").environ.get(f"ABIGAIL_M2_{name}_ROOT") for name in ("DEBORAH", "MILCAH")}}
pytestmark = pytest.mark.skipif(not all(ROOTED.values()), reason="set the ABIGAIL_M2_*_ROOT variables")

SIDES = [{"id": "claim", "claims": "A bell that nobody hears still sounds."}, {"id": "usual", "holder": "my usual answer", "claims": "Sound is what a hearer perceives, so an unheard bell makes no sound."}]
MATTER = "Whether a bell that nobody hears makes a sound."


def premise(name, under, says, about, end="rests here", **more):
    return {"id": name, "under": under, "says": says, "about": about, "basis": "inferred", "how_sure": "Quite, since the claim fails without it.", "otherwise": "The claim would not follow.", "end": end,
            "because": "Nothing further was found under it.", **more}


def standard(side, **more):
    return {"side": side, "standard": f"What the {side} counts as showing it.", "establishes": "What words are used for.", "cannot": "It cannot show what there is.", "on_itself": "It was not perceived either.",
            "on_the_others": "It leaves them undecided.", **more}


def assessed(side):
    return {"side": side, "logic": "It follows, once the premise is granted.", "assumptions": "They were unsaid.", "adequacy": "Enough for the use of the word.", "uncertainty": "What the word covers.", "confidence": "Moderate, as only the use was examined."}


FIRST = {"premises": [premise("p1", "claim", "Events go on whether or not they are perceived.", "existence"), premise("p2", "usual", "To be a sound is to be heard.", "words", "examined further"),
                      premise("p3", "p2", "What cannot be perceived is not there.", "access")], "standards": [standard("claim")]}
SECOND = {"standards": [standard("usual")], "assessments": [assessed("claim"), assessed("usual")], "distinctions": [{"between": ["Sound as a wave", "Sound as heard"], "why": "One needs air, and the other needs a hearer.", "run_together_in": "usual"}],
          "outcome": {"state": "distinguished", "account": "The bell makes a wave. Whether that is called a sound depends on which is meant.", "support": [{"by": "argument", "what": "Each claim is about another thing.", "source": "the two accounts"}],
                      "remains": "Whether being perceived is part of what there is.", "would_settle": "Nothing that is known here."}}


def test_an_examination_is_carried_on_by_another_model_and_goes_into_the_graph(mind):
    mind.by = {"host": "Claude Code", "model": "first"}
    turn = say(mind, "Does an unheard bell ring?")
    exams = scrutiny.Examinations(mind)
    asked = exams.examine(turn, MATTER, SIDES)
    assert asked["status"] == "begin" and "premises" in asked["form"]
    assert exams.listing()[0]["missing"] == ["all of it"] and exams.examine(turn, examination=asked["examination"])["status"] == "begin"
    held = exams.examine(turn, examination=asked["examination"], judgement=FIRST)
    assert held["status"] == "kept, and not finished" and any("usual" in text for text in held["missing"])
    before = graph.Graph(mind).look(find="bell nobody hears still sounds")
    tension = next(row for row in graph.Graph(mind).look()["catalogue"] if row["key"].startswith("s-dissonance"))
    assert tension["directly_related"] == 1 and before["in_the_graph"]

    again = mind.__class__(mind.home)  # another process and another model, with nothing but the record
    again.by = {"host": "Codex", "model": "second"}
    exams = scrutiny.Examinations(again)
    turn = say(again, "Go on with the bell.", "later")
    more = exams.examine(turn, examination=held["examination"])
    assert more["status"] == "carry on" and more["so_far"]["premises"] and any("usual" in text for text in more["still_to_do"])
    done = exams.examine(turn, examination=held["examination"], judgement=SECOND)
    assert done["status"] == "finished", done
    shown = exams.show(done["examination"])
    assert [row["by"] for row in shown["rounds"]] == ["Claude Code, first", "Codex, second"]
    held = graph.Graph(again)
    premises = held.look("s-premises")["relationships"]
    listed = {row["from"]["is"] for row in premises}
    assert {"Events go on whether or not they are perceived.", "What cannot be perceived is not there."} <= listed and "To be a sound is to be heard." not in listed  # one is about a word
    assert not any(account["standing"] == "stated" for row in premises for account in row["means"])  # nobody is said to believe them
    joined = held.look(done["in_the_graph"]["look_at"][0], history=True)
    assert joined["means"][0]["label"] == "speaks of something else than" and joined["history"][-1]["added"][0]["label"] == "is at odds with"  # how the tension was understood before
    reached = held.bears_on([held.ref(next(row["from"]["key"] for row in premises if "cannot be perceived" in row["from"]["is"]))])
    assert any("Sound is what a hearer perceives" in row["is"] for row in reached["items"])  # two steps down, and still followed to the position
    model = next(row for row in held.look(graph.who_key("usual answer of a language model"))["relationships"] if row["means"][0]["label"] == "is put forward by")
    assert model["means"][0]["standing"] == "candidate" and model["means"][0]["as_understood_by"] == "Abigail"


def test_an_uneven_or_presumptuous_examination_is_refused_and_leaves_nothing(mind):
    turn, exams = say(mind, "x"), scrutiny.Examinations(mind)
    before = exams.store.revision()
    for wrong, why in (({**FIRST, "outcome": {**SECOND["outcome"], "state": "one side better supported"}}, "cannot be concluded"), ({"premises": [{**FIRST["premises"][0], "believed_by": "Hana"}]}, "belief"),
                       ({"premises": [{**FIRST["premises"][0], "basis": "stated", "quote": "events go on"}]}, "exact words"),
                       ({**SECOND, "premises": FIRST["premises"], "standards": [standard("claim"), standard("usual")], "outcome": {**SECOND["outcome"], "support": [{"by": "consensus", "what": "Most say so."}]}}, "how many hold it")):
        refused = exams.examine(turn, MATTER, SIDES, judgement=wrong)
        assert refused["status"] == "put right first" and any(why in text for text in refused["problems"]), (why, refused)
    assert exams.store.revision() == before


def test_a_side_is_tied_to_the_memory_that_holds_its_words_and_what_is_told_of_others_stays_told(mind):
    words = "I say that a bell nobody hears still sounds. My aunt says that it makes no sound."
    turn = say(mind, words)
    own = retention.retain(mind, "Hana says an unheard bell still sounds.", "experience", "speaker", {"consequentiality": "x"}, turn=turn, quote="I say that a bell nobody hears still sounds.")["reference"][1]
    retention.retain(mind, "Hana reports that the aunt denies it.", "experience", "speaker", {"consequentiality": "x"}, turn=turn, quote="My aunt says that it makes no sound.", reported_source="Aunt")
    exams = scrutiny.Examinations(mind)
    sides = [{"id": "claim", "holder": "Hana", "claims": "a bell nobody hears still sounds"}, {"id": "usual", "holder": "Aunt", "claims": "it makes no sound"}]
    exams.examine(turn, MATTER, sides, judgement=FIRST)
    held = graph.Graph(mind)
    assert next(row for row in held.look("s-premises")["relationships"] if "whether or not" in row["from"]["is"])["means"][0]["grounds"]
    standing = {who: next(row for row in held.look(graph.who_key(who))["relationships"] if row["means"][0]["label"] == "is put forward by")["means"][0]["standing"] for who in ("Hana", "Aunt")}
    assert standing == {"Hana": "stated", "Aunt": "candidate"}
    waiting, = [row for row in cognition.Cognition(mind).pending() if "is not finished" in row["because"]]
    assert own in waiting["about"][0]


def test_the_model_is_known_from_what_the_host_notes_beside_its_answer(mind, tmp_path):
    noted = tmp_path / "talk.jsonl"
    noted.write_text('{"message":{"model":"claude-one","content":"private words"}}\n{"message":{"model":"<synthetic>"}}\n')
    mind.event({"hook_event_name": "UserPromptSubmit", "session_id": "m", "turn_id": "1", "prompt": "Hello", "transcript_path": str(noted)})
    handle = next(json.loads(path.read_text())["handle"] for path in (mind.home / "turns").glob("*.json"))
    keep(mind, "Hello", turn=handle)
    assert mind.by["model"] == "claude-one"


def begun(mind, turn=None, **more):
    turn = turn or say(mind, "Think about the bell.")
    odd = keep(mind, "The bell was rung and nobody heard it, yet the log says it sounded.", "dissonance", turn=turn, own=True, grounds=[keep(mind, "Think about the bell.", turn=turn)])
    return odd, cognition.Cognition(mind).begin(turn, "recursive_assumption_scrutiny", MATTER, "Two accounts do not fit.", [odd], **more)


def test_partial_thinking_survives_an_interruption_and_a_change_of_model(mind):
    mind.by = {"host": "Claude Code", "model": "first"}
    odd, work = begun(mind)
    assert work["status"] == "begun" and work["next"][0]["step"] == "1" and work["task"].startswith("task-"), work
    turn = say(mind, "Go on.")
    cognition.Cognition(mind).advance(turn, work["id"], done=[{"step": "1", "found": "It was not examined before.", "refs": [odd]}], branches=[{"id": "gauge", "what": "What the log records", "from": "1"}])
    # the session is cut off here, without a word
    other = mind.__class__(mind.home)
    other.by = {"host": "Codex", "model": "second"}
    thinking = cognition.Cognition(other)
    first, = [row for row in thinking.pending() if row["do"] == "go on"]
    assert first["undertaking"] == work["id"]
    seen = thinking.find(work["id"])
    assert seen["found"][0]["found"] == "It was not examined before." and seen["open_branches"][0]["id"] == "gauge" and seen["next"][0]["step"] == "2"
    turn = say(other, "Now you.", "t")
    with pytest.raises(ValueError, match="not finished"):
        thinking.advance(turn, work["id"], finish={"account": "All is well.", "remains": "Nothing."})
    rested = thinking.advance(turn, work["id"], done=[{"step": "2", "found": "Two sides."}], rest={"because": "It depends on the log.", "until": [odd, "a dream comes"]})
    assert rested["status"] == "resting" and rested["nothing_wakes_it_for"]["until"] == ["a dream comes"]
    assert not [row for row in thinking.pending() if row.get("undertaking") == work["id"]]
    controls.correct(other, odd, "The bell was struck, and nobody was near enough to hear it.")
    woken = next(row for row in cognition.Cognition(other).pending() if row.get("undertaking") == work["id"])
    assert odd in woken["because"]
    turn = say(other, "And the rest.", "t")
    rest = [{"step": str(number), "found": f"Found at step {number}."} for number in (3, 4, 5)]
    with pytest.raises(ValueError, match="has changed, and no finding"):
        cognition.Cognition(other).advance(turn, work["id"], done=[*rest, {"step": "6", "found": "It fits."}], branches=[{"id": "gauge", "found": "It records the hammer."}], finish={"account": "They spoke of two things.", "remains": "What a sound is."})
    done = cognition.Cognition(other).advance(turn, work["id"], done=[*rest, {"step": "6", "found": "Nobody was near, which leaves both accounts standing.", "refs": [odd]}], branches=[{"id": "gauge", "found": "It records the hammer."}],
                                              finish={"account": "They spoke of two things.", "remains": "What a sound is."})
    assert done["status"] == "finished" and done["task_closed"] == work["task"]
    assert tasks.open_tasks(other).find(task=work["task"])["standing"] == "realised"
    assert cognition.Cognition(other).find(work["id"])["worked_on_by"] == ["Claude Code, first", "Codex, second"]


def test_what_was_worked_out_is_not_taken_up_again_without_new_grounds(mind):
    odd, work = begun(mind)
    thinking = cognition.Cognition(mind)
    turn = say(mind, "Finish it.")
    assert thinking.begin(turn, "recursive_assumption_scrutiny", MATTER, "Again.", [odd])["status"] == "already in hand"
    thinking.advance(turn, work["id"], done=[{"step": str(number), "found": f"Point {number}."} for number in range(1, 7)], finish={"account": "They spoke of two things.", "remains": "Nothing."})
    refused = thinking.begin(turn, "recursive_assumption_scrutiny", MATTER, "It came up again.", [odd])
    assert refused["status"] == "was worked out before" and refused["came_out"]["account"] == "They spoke of two things."
    assert "They spoke of two things." in attention.brief(mind, "Does a bell that nobody hears make a sound?", "Hana", session="n")
    fresh = keep(mind, "A microphone recorded the bell while nobody was there.", turn=(turn := say(mind, "A microphone recorded the bell while nobody was there.")))
    assert thinking.begin(turn, "recursive_assumption_scrutiny", MATTER, "Again.", [odd, fresh])["status"] == "was worked out before"  # new grounds have to be said to change something
    assert thinking.begin(turn, "recursive_assumption_scrutiny", MATTER, "Again.", [odd, fresh], "It can be recorded without a hearer.")["status"] == "begun"


WORKED = {"looked_up": "Two earlier memories mention the log.", "worked_out": "The log records the hammer, not the sound.", "alternatives": "A faulty log was weighed and does not fit the date.",
          "matters": "It decides whether the log can be cited.", "remains": "Whether they stood near the bell.", "why_them": "Only they were in the tower then."}


def test_a_person_is_asked_only_after_the_work_was_done_and_sees_what_it_found(mind):
    odd = keep(mind, "The log and the visitors disagree about the bell.", "dissonance", own=True, turn=(turn := say(mind, "Look at the bell log.")), grounds=[keep(mind, "Look at the bell log.", turn=turn)])
    work, turn = tasks.open_tasks(mind), say(mind, "What now?")
    given = {"what": "Explain which definition of sound you use and provide evidence for it.", "whom": ["speaker"], "because": "It is unclear.", "serves": "Know what the log shows", "enough_when": "It is explained.", "evidence": [odd], "turn": turn}
    before = len(work.held["tasks"])
    vague = work.suggest(**given)
    assert vague["status"] == "not yet" and "your own work first" in vague["reason"] and len(work.held["tasks"]) == before
    assert work.suggest(**given, investigated={"worked_out": "I thought about it."})["status"] == "not yet"
    asked = work.suggest(**{**given, "what": "Were you near enough to hear the bell when it was logged?"}, investigated=WORKED)
    assert asked["status"] == "recorded" and asked["worked_out_first"]["remains"] == "Whether they stood near the bell."
    done = work.suggest(**{**given, "what": "Read the log book for May.", "distinct_because": "It is another thing."})
    assert done["status"] == "recorded"  # a suggestion that asks nothing of them needs no such account


def test_a_question_that_was_answered_is_found_and_not_asked_again(mind):
    asked = keep(mind, "Who rang the tower bell in the storm?", "question", own=True, turn=say(mind, "a"))
    told = keep(mind, "The sexton rang the tower bell in the storm.", turn=(turn := say(mind, "The sexton rang the tower bell in the storm.")), relates=[{"key": asked, "relation": "answers"}])
    thinking = cognition.Cognition(mind)
    row, = thinking.find(about="who rang the tower bell during the storm")["earlier"]
    assert row["standing"] == "answered" and row["came_out"].startswith("The sexton")
    assert asked not in json.dumps(thinking.pending())  # it is no longer work
    again = tasks.open_tasks(mind).suggest("Who rang the tower bell in the storm?", ["speaker"], "It is open.", "Know it", "They say.", [told], turn, investigated=WORKED)
    assert again["status"] == "not yet" and "dealt with before" in again["reason"] and "The sexton" in again["reason"]


def test_what_goes_first_follows_changed_understanding_and_not_repetition(mind):
    turn = say(mind, "Two things to think about.")
    one = keep(mind, "Is the tower safe?", "question", own=True, turn=turn)
    two = keep(mind, "Is the clock slow?", "question", own=True, turn=turn)
    for number in range(3):  # it is said again and again, and nothing rests on it
        keep(mind, "Is the clock slow?", "question", own=True, turn=say(mind, f"r{number}"))
    turn = say(mind, "Now decide.")
    keep(mind, "The bell may be rung only if the tower is safe.", "inference", own=True, turn=turn, grounds=[one])
    first = [row["about"][0].split("@")[0] for row in cognition.Cognition(mind).pending() if row["do"] == "begin"]
    assert first.index(one) < first.index(two)
    thinking = cognition.Cognition(mind)
    a = thinking.begin(turn, "research", "Whether the tower is safe", "It was asked.", [one])
    b = thinking.begin(turn, "research", "Whether the clock is slow", "It was asked.", [two])
    work = tasks.open_tasks(mind)
    with pytest.raises(work.errors, match="does not by itself"):
        work.prefer(b["task"], a["task"], "It came up often.", [{"tier": "situational", "weighs": "repetition", "because": "Said four times."}], turn)
    fair = keep(mind, "The fair opens by the tower clock.", turn=(turn := say(mind, "The fair opens by the tower clock.")))
    judged = work.prefer(b["task"], a["task"], "The fair opens by it.", [{"tier": "intentional", "weighs": "timeliness", "because": "It opens on Saturday."}], turn, evidence=[fair])
    assert judged["next"] == b["task"] and cognition.Cognition(mind).pending()[0]["undertaking"] == b["id"]
    controls.correct(mind, fair, "The fair opens when the mayor says so.")
    work = tasks.open_tasks(mind)
    assert work.order()["look_again"][0]["changed"]
    work.prefer(a["task"], b["task"], "Nothing hangs on the clock now.", [{"tier": "foundational", "weighs": "dependency", "because": "Ringing rests on the tower."}], turn)
    assert cognition.Cognition(mind).pending()[0]["undertaking"] == a["id"]


def test_a_process_can_be_revised_and_what_was_found_goes_on_under_it(mind):
    _, work = begun(mind)
    thinking, turn = cognition.Cognition(mind), say(mind, "Do it otherwise.")
    thinking.advance(turn, work["id"], done=[{"step": "1", "found": "Nothing before."}])
    text, _ = thinking.process_text("recursive_assumption_scrutiny")
    with pytest.raises(ValueError, match="later REVISION"):
        thinking.adapt(turn, "recursive_assumption_scrutiny", text.replace("Say how it comes out", "State how it comes out"), "Clearer.")
    text = text.replace("REVISION 1", "REVISION 2").rstrip() + "\n    7. Ask who bears the cost if this is wrong.\n       PURPOSE: a mistake is not borne by everyone alike.\n       OUTPUT: who is affected\n"
    done = thinking.adapt(turn, "recursive_assumption_scrutiny", text, "What a mistake costs was never asked.")
    assert done["undertakings_that_go_on_under_it"] == [work["id"]]
    seen = thinking.find(work["id"])
    assert seen["found"][0]["found"] == "Nothing before." and "7" in [row["step"] for row in seen["next"]]
    assert next(row for row in thinking.processes() if row["id"] == "recursive_assumption_scrutiny")["adapted"]


def test_the_mind_counts_what_it_holds_and_says_what_changed(mind):
    said = keep(mind, "Bells carry further in cold air.")
    keep(mind, "Is that so in fog?", "question", own=True, turn=say(mind, "b"))
    held = graph.Graph(mind)
    made = held.keep(say(mind, "c"), [{"as": "cold", "name": "Cold air", "description": "Dense air.", "because": "x", "grounds": [said]}, {"as": "far", "name": "Carrying", "description": "How far a sound is heard.", "because": "x", "grounds": [said]}],
                     [{"as": "r", "from": "cold", "to": "far", "label": "lengthens", "meaning": "In cold air the same bell is heard further off.", "because": "It was said.", "carries": "to the second"}])
    told = self_description.SelfDescription(mind)
    rows = {row["unit"]: row for row in told.describe()["measures"]}
    assert rows["memories"]["count"] == 2 and rows["things"]["count"] == 2 and rows["relationships"]["count"] == 1 + 9 + 2  # those of the catalogue are relationships as well
    assert rows["conceptual units of value (CUVs)"]["count"] == 0 and "not one merely by being kept" in rows["conceptual units of value (CUVs)"]["note"]
    assert all(row["means"] and row["counted_in"] for row in rows.values()) and told.recount()["agrees"]
    at = held.engine.store.revision()
    controls.correct(mind, said, "Bells carry further in still, cold air.")
    held = graph.Graph(mind)
    held.keep(say(mind, "d"), [], [{"key": made["keys"]["r"].split("@")[0], "label": "lengthens", "meaning": "Only when it is still, the same bell is heard further off.", "because": "The remark was corrected.", "carries": "to the second"}])
    found = self_description.SelfDescription(mind).changes(str(at))
    changed, = found["memories_changed"]
    assert changed["changes"]["statement"] == {"before": "Bells carry further in cold air.", "after": "Bells carry further in still, cold air."}
    step = found["relationships_changed"][0]["steps"][0]
    assert step["because"] == "The remark was corrected." and step["changed"][0]["changes"]["meaning"]["before"].startswith("In cold air")
    assert found["counts"]["memories_added"] == 0 and any(row["is"] == "Carrying" for row in found["may_bear_on"])
    assert self_description.SelfDescription(mind).changes(str(at + 99))["counts"]["things_added"] == 0
    today = held.engine.store.entry("entity", made["keys"]["cold"].split("@")[0], 1)["recorded_at"][:10]
    assert self_description.SelfDescription(mind).changes(today)["counts"]["memories_added"] == 2  # a day counts from its beginning
    assert "conceptual unit of value" in told.describe("literacy")["literacy"].casefold() and told.capabilities()["processes"] and retention.guidance(mind)


def test_a_question_that_was_worked_on_since_is_not_listed_as_if_nobody_had(mind):
    asked = keep(mind, "Does the frost crack the bell?", "question", own=True, turn=say(mind, "a"))
    beside = keep(mind, "Does the heat crack the bell?", "question", own=True, turn=(turn := say(mind, "b")))
    keep(mind, "It would have to be sudden heat.", "inference", own=True, turn=turn, grounds=[beside], relates=[{"key": beside, "relation": "refines"}])  # a remark beside the question itself
    thinking = cognition.Cognition(mind)
    assert {asked, beside} <= {row["about"][0].split("@")[0] for row in thinking.pending()}
    keep(mind, "Frost cracks a bell only if it is struck while cold.", "inference", own=True, turn=say(mind, "c"), grounds=[asked], relates=[{"key": asked, "relation": "refines"}])
    assert asked not in json.dumps(thinking.pending()) and beside in json.dumps(thinking.pending())
    row, = thinking.worked_on()
    assert row["about"].startswith(asked) and row["standing"] == "worked on" and "struck while cold" in row["came_out"]
    assert thinking.find()["worked_on_and_not_settled"] == 1 and thinking.earlier("Does the frost crack the bell?")[0]["standing"] == "worked on"
    time.sleep(2.5)  # memories are dated to the second
    controls.correct(mind, asked, "Does a hard frost crack the bell?")
    assert asked in json.dumps(thinking.pending()) and all(row["since"] for row in thinking.pending())  # it was put in other words since, and nobody has looked at those
