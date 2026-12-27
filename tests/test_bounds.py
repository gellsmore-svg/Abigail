"""What may leave a mind, however things rest on each other. Everything said here is invented. Real suppliers throughout."""

import json
import random

from test_exchange import LARCH, LEAK, WHY, keep, pair, put, talk  # noqa: F401
from test_minds import home, pytestmark, with_tasks  # noqa: F401
from test_tasks import say, suggest

from abigail import briefing, exchange, retention, tasks
from abigail.bounds import Bounds

STAYS = {"may_leave_this_mind": False}


def closed(place, mind, identity="secret", text=LARCH, name="secret.json", **more):
    """A conversation whose file says that nothing of it may leave, given to a session."""
    put(place, talk(identity, [{"id": "1", "by": "p", "kind": "transcript", "text": text}], boundaries=STAYS, **more), name)
    return exchange.next_part(mind, conversation=identity)["turn"]


def think(mind, statement, grounds, turn=None, **more):
    return retention.retain(mind, statement, "inference", "self", WHY, turn=turn or say(mind, "Go on."), grounds=grounds, **more)["reference"][1]


def said(mind, words):
    return keep(mind, say(mind, words), words)["reference"][1]


class Graph(Bounds):
    """The same walk over links that are given, so that shapes can be tried that retain would take long to make."""

    def __init__(self, links, seeds):
        self.links, self.seeds, self.from_there, self._stays, self._words = links, seeds, None, {}, None

    def _seen(self, key):
        return key in self.seeds, self.links.get(key, set()) - {key}, []

    alike: frozenset = frozenset()

    def _echoes(self, key):
        return key in self.alike


def reaches(links, seeds, key):
    found = {key}
    while more := {other for here in found for other in links.get(here, ())} - found:
        found |= more
    return bool(found & seeds)


def test_a_circle_is_not_judged_before_all_of_it_was_seen():
    # a rests on b and b on a, and only then does a rest on what has to stay. This was judged wrongly until M4.2.
    links = {"a": {"b", "secret"}, "b": {"a"}, "c": {"b"}, "free": {"other"}, "other": {"free"}}
    for first in links:
        bounds = Graph(links, {"secret"})
        bounds.stays(first)
        assert {key: bounds.stays(key) for key in links} == {"a": True, "b": True, "c": True, "free": False, "other": False}, first


def test_any_shape_in_any_order_gives_what_a_plain_search_gives():
    chance = random.Random(42)
    for _ in range(400):
        names = [str(number) for number in range(chance.randint(2, 14))]
        links = {name: set(chance.choices(names, k=chance.randint(0, 3))) for name in names}
        seeds = set(chance.sample(names, chance.randint(0, 2)))
        bounds = Graph(links, seeds)
        for name in chance.sample(names, len(names)):
            assert bounds.stays(name) == reaches(links, seeds, name), (links, seeds, name)


def test_likeness_counts_as_much_as_a_link_in_any_order():
    # a rests on b, and only b's words are like what has to stay. Asked about a first, both were let go until 0.6.1.
    for first, second in (("a", "b"), ("b", "a")):
        bounds = Graph({"a": {"b"}}, {"secret"})
        bounds.alike = {"b"}
        assert (bounds.stays(first), bounds.stays(second)) == (True, True), first
    chance = random.Random(421)
    for _ in range(600):
        names = [str(number) for number in range(chance.randint(2, 14))]
        links = {name: set(chance.choices(names, k=chance.randint(0, 3))) for name in names}
        seeds, alike = (set(chance.sample(names, chance.randint(0, 2))) for _ in range(2))
        bounds = Graph(links, seeds)
        bounds.alike = alike
        for name in chance.sample(names, len(names)):
            assert bounds.stays(name) == reaches(links, seeds | alike, name), (links, seeds, alike, name)


def test_a_long_chain_and_a_circle_of_real_memories(pair):  # noqa: F811
    mind, place = pair
    secret = keep(mind, closed(place, mind), LARCH)["reference"][1]
    free = said(mind, "The mast is six metres long.")
    first = think(mind, "A tall mast wants a deep keel.", [free])
    second = think(mind, "A deep keel wants a slipway.", [first])
    bounds = Bounds(mind)
    assert not any(bounds.stays(key) for key in (free, first, second))
    # The circle is closed by developing the first one, and then one part of it comes to rest on what has to stay.
    think(mind, "A tall mast wants a deep keel.", [second])
    assert not Bounds(mind).stays(first) and not Bounds(mind).stays(second)
    think(mind, "A deep keel wants a slipway.", [secret])
    for order in ((first, second, free), (second, first, free), (free, second, first)):
        bounds = Bounds(mind)
        assert {key: bounds.stays(key) for key in order} == {first: True, second: True, free: False}
    made = briefing.compose(mind, "the tall mast and its deep keel")
    assert list(made["holds"]["memories"]) == [free] and first not in json.dumps(made["briefing"]) and second not in json.dumps(made["briefing"])


def test_one_way_that_has_to_stay_is_enough(pair):  # noqa: F811
    mind, place = pair
    secret = keep(mind, closed(place, mind), LARCH)["reference"][1]
    free = said(mind, "The mast is six metres long.")
    mixed = think(mind, "Mast and planks come from different yards.", [free, secret])
    above = think(mind, "Two yards means two deliveries.", [free, mixed])
    # Someone else says the same in the open. It still came of the other conversation too.
    put(place, talk("open", [{"id": "1", "by": "p", "kind": "transcript", "text": LARCH}]), "open.json")
    keep(mind, exchange.next_part(mind, conversation="open")["turn"], LARCH)
    bounds = Bounds(mind)
    assert [bounds.stays(key) for key in (secret, mixed, above, free)] == [True, True, True, False]


def test_an_earlier_wording_and_earlier_grounds_count(pair):  # noqa: F811
    mind, place = pair
    secret = keep(mind, closed(place, mind), LARCH)["reference"][1]
    free = said(mind, "The mast is six metres long.")
    was = think(mind, "The planks are of soft wood.", [secret])
    now = retention.retain(mind, "The mast needs a stay on either side.", "inference", "self", WHY, turn=say(mind, "Go on."), grounds=[free], supersedes=was)
    assert now["status"] == "corrected" and Bounds(mind).stays(was)
    assert list(briefing.compose(mind, "a stay on either side of the mast")["holds"]["memories"]) == [free]


def test_what_abigail_says_about_it_stays_and_what_others_said_openly_does_not(pair):  # noqa: F811
    mind, place = pair
    secret = keep(mind, closed(place, mind), LARCH)["reference"][1]
    turn = say(mind, "The hull is oak, I have looked.")
    openly = keep(mind, turn, "The hull is oak, I have looked.", relates=[{"key": secret, "relation": "contradicts"}])["reference"][1]
    clash = retention.retain(mind, "Two accounts of the timber are held.", "dissonance", "self", WHY, turn=turn, grounds=[openly],
                             relates=[{"key": secret, "relation": "contradicts"}])["reference"][1]
    bounds = Bounds(mind)
    assert bounds.stays(clash) and not bounds.stays(openly)
    made = briefing.compose(mind, "the hull is oak")
    assert secret not in json.dumps(made["briefing"]) and clash not in json.dumps(made["briefing"]) and openly in made["holds"]["memories"]


def test_what_repeats_it_without_saying_so_stays(pair):  # noqa: F811
    mind, place = pair
    keep(mind, closed(place, mind, text="Omar will sell the workshop in autumn."), "Omar will sell the workshop in autumn.")
    free = said(mind, "The mast is six metres long.")
    told = think(mind, "In autumn Omar will probably sell the workshop.", [free])
    assert Bounds(mind).stays(told) and not Bounds(mind).stays(free)


SALE, ALIKE = "Omar will sell the workshop in autumn.", "In autumn Omar will probably sell the workshop."


def outbox(place):
    """Everything that is really written for the other side."""
    return "\n".join(path.read_text(encoding="utf-8") for path in sorted((place / "Outbox").iterdir()))


def test_what_rests_on_a_repetition_stays_whichever_is_asked_about_first(pair):  # noqa: F811
    mind, place = pair
    secret = keep(mind, closed(place, mind, text=SALE), SALE)["reference"][1]
    free = said(mind, "The mast is six metres long.")
    alike = think(mind, ALIKE, [free])
    above = think(mind, "The mast has to be finished by August.", [alike])
    top = think(mind, "So the mast gets no varnish.", [free, above])
    linked = think(mind, "The mast needs another shed.", [secret])
    both = think(mind, "The mast moves twice.", [above, linked])
    # A circle: the repetition comes to rest on what was concluded from it.
    think(mind, ALIKE, [top])
    everything = (free, alike, above, top, linked, both)
    for order in (everything, everything[::-1], (top, alike, free, both, above, linked), (above, free, both, linked, top, alike)):
        bounds = Bounds(mind)
        assert {key: bounds.stays(key) for key in order} == {key: key != free for key in everything}, order
    made = briefing.send(mind, "research", "the mast")
    assert list(made["holds"]["memories"]) == [free]
    text = outbox(place)
    assert free in text and not any(word in text for word in (*everything[1:], "autumn", "August", "varnish", "another shed", "moves twice"))


def test_an_earlier_wording_that_repeats_it_counts_too(pair):  # noqa: F811
    mind, place = pair
    keep(mind, closed(place, mind, text=SALE), SALE)
    free = said(mind, "The mast is six metres long.")
    was = think(mind, ALIKE, [free])
    now = retention.retain(mind, "The mast needs a stay on either side.", "inference", "self", WHY, turn=say(mind, "Go on."), grounds=[free], supersedes=was)
    above = think(mind, "Two stays hold the mast.", [was])
    assert now["status"] == "corrected" and Bounds(mind).stays(above) and Bounds(mind).stays(was)
    briefing.send(mind, "research", "the mast and its stays")
    text = outbox(place)
    assert free in text and not any(word in text for word in (was, above, "autumn", "either side"))


def test_an_answer_holds_nothing_that_rests_on_a_repetition(pair):  # noqa: F811
    """The answer that goes by itself, from a conversation that is open, after one that is not."""
    mind, place = pair
    keep(mind, turn := closed(place, mind, text=SALE), SALE)
    exchange.next_part(mind, done=turn)
    put(place, talk("open", [{"id": "1", "by": "p", "kind": "transcript", "text": LARCH}]), "open.json")
    turn = exchange.next_part(mind, conversation="open")["turn"]
    heard = keep(mind, turn, LARCH)["reference"][1]
    alike = think(mind, ALIKE, [heard], turn)
    above = think(mind, "The hull has to be ready by August.", [alike], turn)
    plain = think(mind, "Nobody has established the timber.", [heard], turn)
    exchange.next_part(mind, done=turn)
    for returns in ("exchanged", "related"):
        made = briefing.answer(mind, "research", exchange.named(mind, "open"), returns=returns)
        assert set(made["holds"]["memories"]) == {heard, plain} and made["left_out"]["may_not_leave"] >= 2
    briefing.send_answer(mind, exchange.named(mind, "open"))
    text = outbox(place)
    assert heard in text and plain in text and not any(word in text for word in (alike, above, "autumn", "August"))


@with_tasks
def test_a_task_stays_if_it_rests_on_a_repetition_or_is_one(pair):  # noqa: F811
    mind, place = pair
    keep(mind, closed(place, mind, text=SALE), SALE)
    free = said(mind, "The mast is six metres long.")
    above = think(mind, "The mast has to be finished by August.", [think(mind, ALIKE, [free])])
    work = tasks.open_tasks(mind)
    openly = suggest(work, "Measure the mast", turn=say(mind, "Go on."), evidence=[free])["task"]
    rests = suggest(work, "Finish the mast by August", turn=say(mind, "Go on."), evidence=[above])["task"]
    after = suggest(work, "Paint the mast", turn=say(mind, "Go on."), evidence=[free], follows=rests, distinct_because="It comes after that.")["task"]
    worded = suggest(work, "Clear the mast out before Omar will sell the workshop in autumn", turn=say(mind, "Go on."), evidence=[free])["task"]
    every = (openly, rests, after, worded)
    for order in (every, every[::-1], (after, openly, worded, rests)):
        bounds = Bounds(mind)
        assert {task: bounds.task_stays(work, task) for task in order} == {task: task != openly for task in every}, order
    briefing.send(mind, "research", "the mast")
    text = outbox(place)
    assert openly in text and not any(word in text for word in (rests, after, worded, "autumn", "August", "Paint"))


def test_a_later_revision_closes_and_only_an_outright_word_opens_again(pair):  # noqa: F811
    mind, place = pair
    contributions = [{"id": "1", "by": "p", "kind": "transcript", "text": LARCH}]
    put(place, talk("chat", contributions), "1.json")
    key = keep(mind, exchange.next_part(mind)["turn"], LARCH)["reference"][1]
    assert not Bounds(mind).stays(key)
    for revision, boundaries, stays in ((2, STAYS, True), (3, None, True), (4, {"may_leave_this_mind": True}, False), (5, None, False)):
        put(place, talk("chat", contributions, revision=revision, **({"boundaries": boundaries} if boundaries else {})), f"{revision}.json")
        exchange.take_in(mind)
        assert Bounds(mind).stays(key) is stays, revision
        assert (exchange.conversations(mind)[0]["may_leave"] is False) is stays


@with_tasks
def test_a_task_stays_with_whatever_it_came_from(pair):  # noqa: F811
    mind, place = pair
    turn = closed(place, mind, text=LARCH + " " + LEAK)
    secret = keep(mind, turn, LARCH)["reference"][1]
    free = said(mind, "The mast is six metres long.")
    work = tasks.open_tasks(mind)
    rests = suggest(work, "Order planks for the hull", turn=say(mind, "Go on."), evidence=[secret])["task"]
    # Its evidence is free to go, and its wording is not: it was thought of while that conversation was read.
    worded = suggest(work, "Ask the yard about larch for the mast", turn=turn, evidence=[free], whom=["abigail"])["task"]
    openly = suggest(work, "Measure the mast", turn=say(mind, "Go on."), evidence=[free], serves="A mast that stands", enough_when="Its length is known")["task"]
    after = suggest(work, "Paint the mast", turn=say(mind, "Go on."), evidence=[free], follows=worded, distinct_because="It comes after that.")["task"]
    bounds = Bounds(mind)
    assert {task: bounds.task_stays(work, task) for task in (rests, worded, openly, after)} == {rests: True, worded: True, openly: False, after: True}
    # A result that was found with what has to stay makes the whole task stay.
    done = suggest(work, "Weigh the mast", turn=say(mind, "Go on."), evidence=[free], whom=["abigail"], serves="A light boat", enough_when="Its weight is known")["task"]
    assert not Bounds(mind).task_stays(work, done)
    work.change(done, "done", "It was weighed.", turn=say(mind, "Go on."), found="Forty kilos.", evidence=[secret])
    assert Bounds(mind).task_stays(work, done)
    made = briefing.compose(mind, "the mast")
    assert [row["task"] for row in [*made["briefing"]["tasks"]["abigail"], *made["briefing"]["tasks"]["people"]]] == [openly]


@with_tasks
def test_the_words_of_a_purpose_stay_if_they_were_first_said_there(pair):  # noqa: F811
    mind, place = pair
    turn = closed(place, mind)
    secret = keep(mind, turn, LARCH)["reference"][1]
    free = said(mind, "The mast is six metres long.")
    work = tasks.open_tasks(mind)
    first = suggest(work, "Order planks", turn=turn, evidence=[secret], serves="Selling the boat before Omar hears of it")
    intent = next(key for key, row in work.held["intents"].items() if row["statement"].startswith("Selling"))
    second = suggest(work, "Measure the mast", turn=say(mind, "Go on."), evidence=[free], serves=intent)["task"]
    assert first["task"] != second and not Bounds(mind).task_stays(work, second)
    assert "Selling" not in json.dumps(briefing.compose(mind, "the mast")["briefing"])


def test_what_an_enquiry_concluded_stays_if_its_question_does(pair):  # noqa: F811
    """An enquiry keeps its question and its position as memories, and the position names the question as its ground."""
    mind, place = pair
    turn = closed(place, mind, text="Does the old word mean ark or chest?")
    question = keep(mind, turn, "Does the old word mean ark or chest?", kind="question")["reference"][1]
    position = think(mind, "It is used of a floating box.", [question], relates=[{"key": question, "relation": "answers"}])
    later = think(mind, "So a box could be meant to float.", [position])
    assert Bounds(mind).stays(position) and Bounds(mind).stays(later)


# --- one place ----------------------------------------------------------------------------------

def test_only_what_was_exchanged_there_goes_back_unless_more_was_allowed(pair, home):  # noqa: F811
    mind, place = pair
    private = said(mind, "The boat was a present from my aunt.")
    put(place, talk())
    turn = exchange.next_part(mind)["turn"]
    heard = keep(mind, turn, LARCH)["reference"][1]
    own = think(mind, "Nobody has established the timber.", [heard], turn)
    tied = think(mind, "The present may be of larch.", [heard, private], turn)
    exchange._mark_read(mind, turn)
    made = briefing.answer(mind, "research", key := exchange.conversations(mind)[0]["key"])
    assert set(made["holds"]["memories"]) == {heard, own} and made["left_out"]["may_not_leave"] == 2
    assert not any(text in json.dumps(made["briefing"]) for text in (private, tied, "aunt", "present"))
    wide = briefing.answer(mind, "research", key, returns="related")
    assert set(wide["holds"]["memories"]) == {heard, own, tied, private}
    never = briefing.answer(mind, "research", key, returns="related", without=[private])
    assert set(never["holds"]["memories"]) == {heard, own}
    # Words that were put right here, and not there, are not sent there either.
    keep(mind, say(mind, "My aunt says it is oak."), "My aunt says it is oak.", supersedes=heard)
    assert "oak" not in json.dumps(briefing.answer(mind, "research", key)["briefing"])
    corrections = briefing.answer(mind, "research", key, returns="related")["briefing"]["corrections"]
    assert corrections[0]["was"] == LARCH


def test_an_answer_says_only_what_was_not_said_there_before(pair):  # noqa: F811
    mind, place = pair
    put(place, talk())
    turn = exchange.next_part(mind)["turn"]
    heard = keep(mind, turn, LARCH)["reference"][1]
    exchange.next_part(mind, done=turn)
    key = exchange.conversations(mind)[0]["key"]
    first = briefing.send_answer(mind, key)
    assert first["something"] and briefing.send_answer(mind, key)["id"] == first["id"] and len(list((place / "Outbox").iterdir())) == 2
    data = json.loads(next((place / "Outbox").glob("*.json")).read_text(encoding="utf-8"))
    assert data["scope"]["answers"] == {"exchange": "chat-1", "revision": 1, "receipt": next((place / "Receipts").iterdir()).name}
    assert data["relations_to_exchanges"] == [{"relation": "responds_to", "exchange": "chat-1"}] and data["understanding"][0]["memory"] == heard
    # A second conversation that adds nothing is acknowledged in a sentence, and nothing is made up for it.
    put(place, talk("chat-2", [{"id": "1", "by": "p", "kind": "transcript", "text": LARCH}]), "b.json")
    turn = exchange.next_part(mind)["turn"]
    exchange.next_part(mind, done=turn)
    second = briefing.send_answer(mind, exchange.named(mind, "chat-2"))
    data = briefing.content(mind, second["id"])
    assert not second["something"] and "nothing new to say" in data["acknowledgement"] and not data["understanding"]
    assert briefing.send_answer(mind, key, further=True) is None


def test_what_may_not_leave_is_acknowledged_without_a_word_about_it(pair):  # noqa: F811
    mind, place = pair
    turn = closed(place, mind)
    keep(mind, turn, LARCH)
    exchange.next_part(mind, done=turn)
    made = briefing.send_answer(mind, exchange.conversations(mind)[0]["key"])
    text = (place / "Outbox").glob("*.md").__next__().read_text(encoding="utf-8")
    assert not made["something"] and "may not leave this mind" in text and "larch" not in text
