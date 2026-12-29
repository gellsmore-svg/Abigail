"""What came of the work, and how it is carried from one conversation to another. There is one account of it, and everything here is a view of that.

No model is asked. A file in the exchange folder is how somebody elsewhere finds a development. Real suppliers throughout, and a stand-in for the host.
"""

# ruff: noqa: F811 - fixtures are taken from the other files
import json
import time

import pytest
from test_exchange import LARCH, LEAK, WHY, pair, put, talk  # noqa: F401
from test_minds import begin, home, pytestmark, run, with_tasks  # noqa: F401
from test_pool import finds, heard_there, her_own
from test_tasks import say, suggest
from test_worker import answers, at_work, settle  # noqa: F401

from abigail import (
    cognition,
    continuity,
    controls,
    digest,
    exchange,
    expected,
    files,
    findings,
    pool,
    retention,
    tasks,
    unattended,
    worker,
)
from abigail.unattended import Ended


def key(mind, identity):
    return next(row["key"] for row in exchange.conversations(mind) if row["id"] == identity)


def kept(mind, text, turn=None, kind="inference", **more):
    """Something of her own."""
    done = retention.retain(mind, text, kind, "self", WHY, turn=turn or say(mind, "Hm."), **more)
    assert "reference" in done, done
    return done["reference"][1]


def log(place):
    return {path.name: path.read_text(encoding="utf-8") for path in (place / "Outbox" / "developments").glob("*")}


def stands_there(place):
    """Every development in the log, by its id."""
    return {row["id"]: row for name, text in log(place).items() if name.startswith("developments-") and name.endswith(".json") for row in json.loads(text)["developments"]}


@pytest.fixture
def moved(monkeypatch):
    """Say what time it is."""
    real = time.gmtime

    def to(when):
        monkeypatch.setattr(time, "gmtime", lambda ts=None: real(when if ts is None else ts))
    return to


@pytest.fixture(autouse=True)
def no_model(monkeypatch):
    def refuse(*_args, **_kwargs):
        raise AssertionError("a model was asked")
    monkeypatch.setattr(unattended, "session", refuse)


# --- the log in the folder ------------------------------------------------------------------------------

def test_somebody_elsewhere_can_find_what_came_of_an_earlier_conversation(pair):
    mind, place = pair
    _, heard = heard_there(mind, place)
    put(place, talk("chat-2", [{"id": "1", "by": "p", "kind": "transcript", "text": "The iron is sound."}]), "b.json")
    part = exchange.next_part(mind)
    first = kept(mind, "The stern is where it fails.", part["turn"], grounds=[heard])
    exchange.next_part(mind, done=part["turn"])
    put(place, talk("chat-3", [{"id": "1", "by": "p", "kind": "transcript", "text": "So the wood it is."}]), "c.json")
    part = exchange.next_part(mind)
    assert retention.retain(mind, "The wood is where it fails.", "inference", "self", WHY, turn=part["turn"], grounds=[heard], supersedes=first)["status"] == "corrected"
    exchange.next_part(mind, done=part["turn"])

    done = continuity.publish(mind, "research")
    assert done["status"] == "written" and done["developments"] == done["new"] == 2
    there = stands_there(place)
    assert there[f"{first}@1"]["says"] == "The stern is where it fails." and there[f"{first}@1"]["conversations"] == ["chat-2"]
    assert there[f"{first}@2"]["what"] == "revised" and there[f"{first}@2"]["before"] == "The stern is where it fails." and there[f"{first}@2"]["conversations"] == ["chat-2", "chat-3"]
    assert there[f"{first}@2"]["rests_on"] == [heard]
    found = log(place)
    assert "The wood is where it fails." in found["developments-0001.md"] and "The wood is where it fails." in found["what-changed.md"]
    index = json.loads(found["index.json"])
    assert index["files"][0]["conversations"] == ["chat-2", "chat-3"] and index["files"][0]["from"] == 1 and index["files"][0]["to"] == 2
    assert continuity.placed(mind)[0]["developments"] == 2 and "developments-0001" in found["what-changed.md"]
    before = {path: path.stat().st_mtime_ns for path in (place / "Outbox" / "developments").iterdir()}
    assert continuity.publish(mind, "research")["status"] == "up to date" and before == {path: path.stat().st_mtime_ns for path in before}


def test_what_the_person_set_and_what_a_file_says_hold_for_the_log_too(pair, home):
    """The first version of this wrote whatever no conversation's file kept back, whatever the person had set."""
    mind, place = pair
    _, heard = heard_there(mind, place)
    open_one = kept(mind, "The stern is where it fails.", grounds=[heard])  # concluded in a session at this computer
    put(place, talk("secret", [{"id": "1", "by": "p", "kind": "transcript", "text": "The spare key is under the stone by the shed."}], boundaries={"may_leave_this_mind": False}), "s.json")
    part = exchange.next_part(mind)
    hidden = retention.retain(mind, "The spare key is under the stone by the shed.", "experience", "speaker", WHY, turn=part["turn"], quote="The spare key is under the stone by the shed.")["reference"][1]
    rests = kept(mind, "The shed can be opened by anybody who looks.", part["turn"], grounds=[hidden])
    exchange.next_part(mind, done=part["turn"])
    continuity.publish(mind, "research")
    assert stands_there(place) == {} and "spare" not in str(log(place)) and "stern" not in str(log(place))  # only what was exchanged there may be told there

    worker.configure(mind, returns="related")
    continuity.publish(mind, "research")
    assert set(stands_there(place)) == {f"{open_one}@1"} and "the shed" not in str(log(place)) and rests not in str(log(place))

    worker.configure(mind, never=[heard])
    continuity.publish(mind, "research")
    there = stands_there(place)
    assert there[f"{open_one}@1"]["what"] == "no longer shown" and "stern" not in str(log(place)) and f"`{open_one}@1`" in log(place)["what-changed.md"]


def test_what_was_withdrawn_is_taken_out_of_every_view(pair):
    mind, place = pair
    worker.configure(mind, returns="related")
    _, heard = heard_there(mind, place)
    wrong = kept(mind, "The stern is where it fails.", grounds=[heard])
    other = kept(mind, "The planks are too thin for new nails.", grounds=[heard])
    continuity.publish(mind, "research")
    assert "stern" in str(log(place))
    controls.withdraw(mind, wrong)
    done = continuity.publish(mind, "research")
    assert done["new"] == 1 and "stern" not in str(log(place)) and "Do not rely on it any more" in log(place)["developments-0001.md"]
    there = stands_there(place)
    assert there[f"{wrong}@1"]["what"] == there[f"{wrong}@2"]["what"] == "withdrawn" and there[f"{other}@1"]["says"].startswith("The planks")
    look = digest.activity(mind)
    assert "stern" not in json.dumps(look) and f"withdrawn: {wrong}@2" in digest.written(look)


def test_a_full_file_is_left_alone_and_only_what_changed_is_read(pair, monkeypatch):
    mind, place = pair
    monkeypatch.setattr(continuity, "HOLDS", 2)
    worker.configure(mind, returns="related")
    _, heard = heard_there(mind, place)
    turn = say(mind, "Hm.")
    says = ["The stern leaks at night.", "Paint keeps the deck dry.", "Every rope has been spliced twice.", "Oars were lost in March.", "A mast can wait until summer."]
    for text in says[:3]:
        kept(mind, text, turn, grounds=[heard])
    continuity.publish(mind, "research")
    full = (place / "Outbox" / "developments" / "developments-0001.json")
    stamp, asked, really = full.stat().st_mtime_ns, [], digest.developments_of
    last = [kept(mind, text, turn, grounds=[heard]) for text in says[3:]]
    monkeypatch.setattr(digest, "developments_of", lambda mind, keys, seen=None: asked.append(list(keys)) or really(mind, keys, seen))
    done = continuity.publish(mind, "research")
    assert done["new"] == 2 and done["files"] == 2 and full.stat().st_mtime_ns == stamp
    assert asked[0] == last  # and not all that the mind holds
    assert [row["n"] for row in sorted(stands_there(place).values(), key=lambda row: row["n"])] == [1, 2, 3, 4, 5]
    index = json.loads(log(place)["index.json"])
    assert [(row["from"], row["to"]) for row in index["files"]] == [(1, 2), (3, 4), (5, 5)]
    for path in mind.home.glob("exchange-worker/developments-*"):  # losing what stands beside the mind loses nothing
        files.remove(path)
    assert continuity.publish(mind, "research")["developments"] == 5


def test_the_look_says_what_it_leaves_out(pair, monkeypatch):
    mind, place = pair
    monkeypatch.setattr(continuity, "FIRST", 2)
    worker.configure(mind, returns="related")
    _, heard = heard_there(mind, place)
    turn = say(mind, "Hm.")
    for text in ("The stern leaks at night.", "Paint keeps the deck dry.", "Every rope has been spliced twice."):
        kept(mind, text, turn, grounds=[heard])
    question = kept(mind, "Who built her?", turn, "question", relates=[{"key": heard, "relation": "refines"}])
    continuity.publish(mind, "research")
    look = json.loads(log(place)["what-changed.json"])
    assert look["understood"]["in_all"] == 3 and len(look["understood"]["shown"]) == 2 and "2 of 3 from these days are shown." in log(place)["what-changed.md"]
    assert [row["id"] for row in look["asked"]["shown"]] == [f"{question}@1"]
    kept(mind, "Hana's grandfather built her.", turn, grounds=[heard], relates=[{"key": question, "relation": "answers"}])
    continuity.publish(mind, "research")
    assert json.loads(log(place)["what-changed.json"])["asked"]["shown"] == []  # how it stands now, and not how it stood
    look = digest.activity(mind)
    assert "more are not shown, of 5" in digest.written(look, 2) and "not shown" not in digest.written(look, None)


# --- one understanding, told and looked up -------------------------------------------------------------------

@with_tasks
def test_what_is_told_and_what_can_be_looked_up_are_the_same_understanding(at_work):
    mind, place, made, clock = at_work
    clock.now = time.time()
    _, heard = heard_there(mind, place)
    one = made()
    settle(one)
    her_own(mind)
    worker.configure(mind, think_a_day=1)
    one.session.then = [finds(mind, [heard], why="needs them", asks="Was it larch from the north?")]
    settle(one)
    told = next(row for row in answers(place) if row.get("findings"))
    rests, = told["findings"][0]["rests_on"]
    assert rests in stands_there(place) and stands_there(place)[rests]["says"] == "Larch drops its needles to save water."
    look = json.loads(log(place)["what-changed.json"])
    assert look["told"][0]["rests_on"] == [rests] and look["told"][0]["told_in"][0].removesuffix(".md") + ".json" in {path.name for path in (place / "Outbox").glob("*.json")}
    assert look["begin_with"]["question"] == "Was it larch from the north?" and "## Begin with this" in log(place)["what-changed.md"]
    course = continuity.look_back(mind, about=rests)
    assert "told in 20" in course["course"][0]["development"] and course["became"]["published"] and course["became"]["delivered"] == ["research"] and course["became"]["inspected"] == []
    put(place, talk("chat-9", [{"id": "1", "by": "p", "kind": "transcript", "text": "From the north, yes."}], relations=[{"relation": "responds_to", "exchange": told["id"]}]), "z.json")
    exchange.take_in(mind)
    assert continuity.states(mind, rests)["inspected"][0]["by"] == "it answers what told of it"


@with_tasks
def test_a_finding_that_no_longer_stands_is_not_told(at_work):
    """What is understood now counts. The finding is a view of it, and no second record."""
    mind, place, made, clock = at_work
    _, heard = heard_there(mind, place)
    one = made()
    settle(one)
    her_own(mind)
    worker.configure(mind, think_a_day=1)
    one.session.then = [finds(mind, [heard], why="later")]
    settle(one)
    held = findings._all(mind)[0]
    assert findings.stands(mind, held)
    retention.retain(mind, "Larch drops its needles because of the light.", "inference", "self", WHY, turn=say(mind, "Hm."), grounds=[heard], supersedes=held["memories"][0])
    assert not findings.stands(mind, held)
    put(place, talk("chat-3", [{"id": "1", "by": "p", "kind": "transcript", "text": "Now to the larch again."}], relations=[{"relation": "continues", "exchange": "chat-1"}]), "c.json")
    settle(one)
    assert not any(row.get("findings") for row in answers(place)) and "save water" not in str([row["understanding"] for row in answers(place)])


def test_the_id_of_a_development_can_be_used_as_it_is_shown(pair):
    """A thinking session was given `u-…@1`, and the tool that keeps what came of it refused that."""
    mind, place = pair
    _, heard = heard_there(mind, place)
    turn = say(mind, "Hm.")
    asked = kept(mind, "Where does she fail?", turn, "question", grounds=[f"{heard}@1"])
    found = kept(mind, "The stern is where it fails.", turn, grounds=[f"{heard}@1"], relates=[{"key": f"{asked}@1", "relation": "answers"}])
    for number, words in ((1, "The keel is where it fails."), (2, "The rudder post is where it fails.")):
        done = retention.retain(mind, words, "inference", "self", WHY, turn=turn, grounds=[heard], supersedes=f"{found}@{number}")
        assert done["status"] == "corrected" and done["reference"][1:] == [found, number + 1]
    for old in ({"grounds": [f"{found}@1"]}, {"grounds": [heard], "relates": [{"key": f"{found}@1", "relation": "refines"}]}, {"grounds": [heard], "supersedes": f"{found}@1"}):
        refused = retention.retain(mind, "It is the fourth plank.", "inference", "self", WHY, turn=turn, **old)
        assert refused["status"] == "refused" and f"is {found}@3. Read it first." in refused["reason"]


# --- four facts ----------------------------------------------------------------------------------------------

def test_written_there_looked_at_and_taken_up_are_four_facts(pair, moved):
    mind, place = pair
    worker.configure(mind, returns="related")
    now = time.time()
    _, heard = heard_there(mind, place)
    found = kept(mind, "The stern is where it fails.", grounds=[heard])
    name = f"{found}@1"
    seen = continuity.states(mind, name)
    assert not seen["published"] and seen["delivered"] == [] and seen["inspected"] == [] and seen["integrated"] == []
    continuity.publish(mind, "research")
    assert continuity.states(mind, name)["published"] and continuity.states(mind, name)["delivered"] == ["research"]
    path = place / "Outbox" / "developments" / "developments-0001.json"
    text = path.read_text(encoding="utf-8")
    path.unlink()
    assert continuity.states(mind, name)["published"] and continuity.states(mind, name)["delivered"] == []
    path.write_text(text, encoding="utf-8")
    put(place, talk("chat-3", [{"id": "1", "by": "p", "kind": "transcript", "text": "I read what you found.", "refs": [name]}]), "c.json")
    exchange.take_in(mind)
    seen = continuity.states(mind, name)
    assert seen["inspected"][0]["conversation"] == "chat-3" and seen["integrated"] == []
    moved(now + 3600)
    turn = say(mind, "To depend on it is not to take it up.")
    kept(mind, "Any repair depends on where it fails.", turn, grounds=[heard], relates=[{"key": found, "relation": "depends_on"}])
    assert continuity.states(mind, name)["integrated"] == []
    kept(mind, "It is the fourth plank from the stern.", turn, grounds=[heard], relates=[{"key": found, "relation": "refines"}])
    assert continuity.states(mind, name)["integrated"][0]["by"] == ["refines"]
    assert continuity.states(mind, "u-0000000000000000@1")["known"] is False


# --- since somebody was last here -------------------------------------------------------------------------------

def test_changes_since_somebody_was_last_here_with_older_ones_that_bear(pair, moved, capsys):
    mind, place = pair
    now = time.time()
    put(place, talk())
    exchange.take_in(mind)
    part = exchange.next_part(mind)
    moved(now - 40 * 86400)
    heard = retention.retain(mind, LARCH, "experience", "speaker", WHY, turn=part["turn"], quote=LARCH)["reference"][1]
    kept(mind, "The stern is where it fails.", part["turn"], grounds=[heard])
    moved(now)
    exchange.next_part(mind, done=part["turn"])
    moved(now + 30)
    kept(mind, "Do we buy the timber this week?", kind="question")
    found = continuity.since(mind, "Hana", now=now + 60)
    assert found["identified"] and [row["statement"] for row in found["since"]] == ["Do we buy the timber this week?"]
    assert [row["statement"] for row in found["older_pertinent"]] == ["The stern is where it fails."] and "not evidence" in found["coverage"] and "still kept" in found["coverage"]
    text = continuity.written_since(found)
    assert "Older changes" in text and "The stern is where it fails." in text
    assert continuity.since(mind, "nobody-else")["identified"] is False
    assert "Hana" in run(capsys, "--mind", "research", "exchange", "digest", "--since", "Hana")


def test_whose_mind_it_is_is_one_person_everywhere_and_nobody_else_is(pair):
    mind, place = pair
    put(place, talk())
    put(place, {**talk("chat-2"), "source": {"platform": "Claude"}}, "b.json")
    exchange.take_in(mind)
    files.atomic(mind.profile, {**files.read_json(mind.profile), "participant": "Hana"})
    whose = continuity.since(mind, "hana")
    assert whose["identified"] and whose["who"]["platform"] in ("ChatGPT, Claude", "Claude, ChatGPT")
    other = continuity.since(mind, "Omar")
    assert not other["identified"] and "not treated as the same person" in other["why"] and "NAME on PLATFORM" in other["why"]
    assert continuity.since(mind, "Omar on Claude")["who"]["platform"] == "Claude"
    assert digest.continuation(mind, participant="Hana")["identified"]


def test_an_answer_says_how_much_else_changed_and_where_it_stands(at_work, moved):
    mind, place, made, clock = at_work
    now = time.time()
    worker.configure(mind, returns="related")
    moved(now - 9000)
    _, heard = heard_there(mind, place)
    one = made()
    settle(one)
    moved(now - 6000)
    kept(mind, "The paint has lead in it.", grounds=[heard])
    leaning = kept(mind, "The larch came from the north.", grounds=[heard])
    settle(one)
    moved(now - 3000)
    put(place, talk("chat-2", [{"id": "1", "by": "p", "kind": "transcript", "text": "Is the deck dry?"}]), "b.json")
    settle(one)
    told = next(row for row in answers(place) if row["scope"]["answers"]["exchange"] == "chat-2")
    assert told["meanwhile"]["developments"] == 2 and told["meanwhile"]["where"] == "developments/what-changed.md" and told["meanwhile"]["bearing_on_this"] == []
    moved(now - 1000)
    kept(mind, "The larch is older than the boat.", grounds=[leaning])
    settle(one)
    put(place, {**talk("chat-1"), "revision": 2, "contributions": [*talk()["contributions"], {"id": "9", "by": "p", "kind": "transcript", "text": "And where is the larch from?"}]}, "c.json")
    moved(now - 500)
    settle(one)
    texts = [path.read_text(encoding="utf-8") for path in (place / "Outbox").glob("*.md")]
    assert any("## Meanwhile" in text and "are not said here" in text for text in texts)


# --- what is expected of somebody ------------------------------------------------------------------------------------

@with_tasks
def test_what_is_expected_is_no_evidence_whatever_becomes_of_it(pair, moved):
    mind, place = pair
    _, heard = heard_there(mind, place)
    turn, now = say(mind, "Hm."), time.time()
    task = suggest(tasks.open_tasks(mind), "Order the timber", whom=["abigail"], turn=turn, evidence=[heard])["task"]
    row = expected.expect(mind, turn, "How thick the old planks are.", "Omar", "Which timber to buy.", "A measurement.", holds_up=[task], look_again="2020-01-01")
    seen, = expected.listing(mind, now)
    assert seen["stands"] == "to look at again" and seen["is_evidence"] is False and not expected.is_evidence(seen)
    assert "no evidence" in row["note"] and not tasks.open_tasks(mind).standing(task) == "waiting"  # it holds nothing up by itself
    with pytest.raises(ValueError, match="Retain it first"):
        expected.came(mind, turn, row["expected"], "came", "Omar said so.")
    said = say(mind, "Omar says about forty millimetres.")
    forty = retention.retain(mind, "Omar says about forty millimetres.", "experience", "speaker", WHY, turn=said, quote="Omar says about forty millimetres.")["reference"][1]
    assert expected.came(mind, said, row["expected"], "came in part", "Only the port side.", [forty])["rested_on_it"] == [task]
    assert expected.listing(mind, 0)[0]["stands"] == "came in part"
    expected.came(mind, said, row["expected"], "came", "Both sides.", [forty])
    assert expected.listing(mind, now) == []
    controls.withdraw(mind, forty)
    assert expected.listing(mind, 0)[0]["stands"] == "expected"  # what it was met with is gone
    assert not [one for one in digest.developments(mind, everything=True)["developments"] if "planks" in str(one["statement"])]


@with_tasks
def test_a_conversation_that_may_bring_what_is_needed_is_known_as_that(at_work, monkeypatch):
    mind, place, made, clock = at_work
    _, heard = heard_there(mind, place)
    turn = say(mind, "Hm.")
    task = suggest(tasks.open_tasks(mind), "Order the timber", whom=["abigail"], turn=turn, evidence=[heard])["task"]
    name = expected.expect(mind, turn, "The price of larch.", "Claude", "Whether it can be paid.", "A price.", holds_up=[task])["expected"]
    report = [{"id": "1", "by": "a", "kind": "summary", "text": "Larch costs forty a metre."}]
    for number, who in ((2, "ChatGPT"), (3, "Claude")):
        data = talk(f"chat-{number}", report)
        put(place, {**data, "participants": [{"id": "a", "name": who, "role": "assistant"}]}, f"{number}.json")
        monkeypatch.setattr(exchange, "_now", lambda at=number: time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() + 60 * at)))  # the second a good while after the first
        exchange.take_in(mind)
    one = made()
    settle(one)
    asks = [ask for _, ask, _ in one.session.asked]
    assert key(mind, "chat-3") in asks[0] and name in asks[0] and "work_came" in asks[0]  # it goes before the one that came first
    assert name not in asks[1]


@with_tasks
def test_what_has_not_come_in_time_is_looked_at_once(at_work):
    mind, place, made, clock = at_work
    _, heard = heard_there(mind, place)
    one = made()
    settle(one)
    turn = say(mind, "Hm.")
    name = expected.expect(mind, turn, "The price of larch.", "Omar", "Whether it can be paid.", "A price.", about=[heard], look_again="2020-01-01")["expected"]
    worker.configure(mind, think_a_day=None)
    asked = len(one.session.asked)
    one.session.then = [lambda ask, run: Ended("claude", tokens=1)] * 3
    settle(one)
    due, = [ask for _, ask, _ in one.session.asked[asked:] if name in ask]
    assert "no evidence against anything" in due and "Omar" in due
    settle(one)
    assert len([ask for _, ask, _ in one.session.asked if name in ask]) == 1 and pool.look(mind)["expected_of_others"][0]["stands"] == "to look at again"


# --- what rests on what ---------------------------------------------------------------------------------------------------

@with_tasks
def test_what_rests_on_something_that_was_put_otherwise_is_looked_at_again(pair, moved):
    mind, place = pair
    now = time.time()
    moved(now - 9000)
    _, heard = heard_there(mind, place)
    ground = kept(mind, "The stern is where it fails.", grounds=[heard])
    moved(now - 8000)
    rests = kept(mind, "New nails go into the stern first.", grounds=[ground])
    linked = kept(mind, "The stern was painted last.", grounds=[heard], relates=[{"key": ground, "relation": "supports"}])
    assert continuity.to_look_at_again(mind) == []
    moved(now - 7000)
    retention.retain(mind, "The keel is where it fails.", "inference", "self", WHY, turn=say(mind, "Hm."), grounds=[heard], supersedes=ground)
    again, = continuity.to_look_at_again(mind)
    assert again["key"] == rests and again["revised"] == ground and again["evidence"] is False  # a link that is no dependency is not taken for one
    assert linked in continuity.connections(mind, ground)["unexpected"]["resting_on_this"] and continuity.connections(mind, linked)["dependencies"] == [heard]
    matter = next(row for row in cognition.Cognition(mind).pending(50) if row.get("changed") == ground)
    assert matter["relied_on"] == [rests] and "1 rests on how it was put before" in matter["because"]
    item = pool.of_matter(mind, matter, ground, (), now)
    assert pool.RELIED in item.facts
    moved(now - 6000)
    retention.retain(mind, "New nails go into the keel first.", "inference", "self", WHY, turn=say(mind, "Hm."), grounds=[ground], supersedes=rests)
    assert continuity.to_look_at_again(mind) == []


@with_tasks
def test_what_rested_on_something_withdrawn_is_offered_and_not_dropped(pair, moved):
    mind, place = pair
    now = time.time()
    moved(now - 9000)
    _, heard = heard_there(mind, place)
    ground = kept(mind, "The stern is where it fails.", grounds=[heard])
    rests = kept(mind, "New nails go into the stern first.", grounds=[ground, heard])
    moved(now - 7000)
    controls.withdraw(mind, ground)
    matter = next(row for row in cognition.Cognition(mind).pending(50) if row["matter"].startswith("Whether this still holds"))
    assert matter["about"] == [f"{rests}@1"] and "withdrawn" in matter["because"] and pool.RELIED in pool.of_matter(mind, matter, rests, (), now).facts


# --- by itself ---------------------------------------------------------------------------------------------------------------

def test_what_came_of_a_session_can_be_found_and_a_failure_to_write_it_is_said(at_work, monkeypatch):
    mind, place, made, clock = at_work
    put(place, talk())

    def concludes(ask, run):
        part = exchange.next_part(mind, conversation=ask.split("'")[1], run=run)
        heard = retention.retain(mind, LARCH, "experience", "speaker", WHY, turn=part["turn"], quote=LARCH)["reference"][1]
        kept(mind, "The stern is where it fails.", part["turn"], grounds=[heard])
        exchange.next_part(mind, done=part["turn"], run=run)
        return Ended("claude", said="Done.", tokens=10)

    one = made(concludes)
    settle(one)
    assert [row["says"] for row in stands_there(place).values()] == ["The stern is where it fails."]
    assert worker.status(mind)["developments"][0]["developments"] == 1

    def full(*_args, **_kwargs):
        raise OSError(28, "No space left on device")
    monkeypatch.setattr(continuity, "publish", full)
    kept(mind, "Something new altogether.", grounds=[next(iter(stands_there(place).values()))["rests_on"][0]])
    settle(one)
    assert "could not be written" in one.unwritten[0] and "No space left" in one.unwritten[0]


def test_nothing_is_written_there_if_nothing_is_to_be_told_unasked(at_work):
    mind, place, made, clock = at_work
    worker.configure(mind, tells="nothing", returns="related")
    _, heard = heard_there(mind, place)
    kept(mind, "The stern is where it fails.", grounds=[heard])
    settle(made())
    assert not (place / "Outbox" / "developments").exists() and continuity.publish(mind, "research")["status"] == "off"


def test_a_host_can_look_back(pair):
    mind, place = pair
    _, heard = heard_there(mind, place)
    found = kept(mind, "The stern is where it fails.", grounds=[heard])
    declared, handled = continuity.tools(lambda name, *_args, **_more: name, mind)
    look = handled["abigail.work_digest"]
    assert declared == ["work_digest"] and "The stern is where it fails." in str(look()["came_of"]["shown"])
    assert look(limit=1, since_person="Hana")["who"]["name"] == "Hana"
    assert look(about=found)["connections"]["dependencies"] == [heard]
    assert look(about="u-0000000000000000")["status"] == "refused"
