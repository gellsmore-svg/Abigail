"""What goes first of all that waits, whatever sort it is. The choosing is tried by itself, and then with real suppliers and a stand-in for the host."""

# ruff: noqa: F811 - fixtures are taken from the other files
import random

import pytest
from test_exchange import LARCH, WHY, pair, put, talk  # noqa: F401
from test_minds import home, pytestmark, with_tasks  # noqa: F401
from test_tasks import say, suggest
from test_worker import answers, at_work, settle, thinks, wonders  # noqa: F401

from abigail import cognition, controls, exchange, findings, pool, retention, tasks, worker
from abigail.pool import ASKED, NEEDED, UNREAD, WAITS, Item, choose
from abigail.unattended import Ended

LOSES = [{"tier": "intentional", "weighs": "consequence", "because": "They act on it tomorrow."}]


def item(name, since, sort="think", *facts):
    return Item(sort, name, f"About {name}", since, (sort, name), facts=dict.fromkeys(facts, "so"))


def before(first, then, at="2026-01-01T00:00:00Z"):
    return {"first": first, "then": then, "because": f"{first} is needed sooner.", "at": at}


def order(items, *judged, **more):
    """The names in the order in which they would be taken, if nothing else happened."""
    found, left = [], list(items)
    while left:
        one = choose(left, judged, **more)
        found.append(one.item.name)
        left.remove(one.item)
    return found


# --- choosing -------------------------------------------------------------------------------------

def test_what_waited_longest_goes_first_whatever_sort_it_is():
    assert order([item("task", 3, "work"), item("thought", 1), item("other-task", 2, "work")]) == ["thought", "other-task", "task"]
    assert choose([item("thought", 1), item("task", 2, "work")]).because == "It has waited longest."
    assert choose([]) is None


def test_who_waits_and_what_was_asked_for_counts_and_the_sort_does_not():
    rows = [item("thought", 1), item("asked", 5, "work", ASKED), item("talk", 9, "read", WAITS)]
    assert order(rows) == ["talk", "asked", "thought"]
    assert order([item("task", 1, "work"), item("asked-thought", 5, "think", ASKED)]) == ["asked-thought", "task"]


def test_a_comparison_moves_the_two_it_is_about_and_nothing_else():
    """On 28 December 2026 one comparison sent a task behind everything else, and won nothing for the other."""
    rows = [item("one", 1), item("second", 2), item("three", 3), item("first", 9)]
    assert order(rows) == ["one", "second", "three", "first"]
    assert order(rows, before("first", "second")) == ["one", "first", "second", "three"]
    assert "“About second”: first is needed sooner." in choose([row for row in rows if row.name != "one"], [before("first", "second")]).because


def test_what_holds_for_the_second_holds_for_what_goes_before_it():
    rows = [item("asked", 5, "work", ASKED), item("thought", 1), item("ground", 9)]
    assert order(rows, before("ground", "asked")) == ["ground", "asked", "thought"]
    assert order(rows, before("ground", "asked"), before("deeper", "ground")) == ["ground", "asked", "thought"]  # what is not here now is left alone


def test_a_later_judgement_stands_where_two_contradict_each_other():
    rows = [item("a", 1), item("b", 2), item("c", 3)]
    round_ = [before("a", "b", "2026-01-01T00:00:00Z"), before("b", "c", "2026-01-02T00:00:00Z"), before("c", "a", "2026-01-03T00:00:00Z")]
    assert order(rows, *round_) == ["b", "c", "a"]
    assert pool.arranged(rows, round_)[1] == [round_[0]]


def test_what_nobody_has_read_is_read_soon_but_not_all_of_it_in_a_row():
    rows = [item("part-1", 5, "read", UNREAD), item("part-2", 6, "read", UNREAD), item("thought", 1)]
    assert choose(rows).item.name == "part-1"
    assert choose(rows, before=[{"unread": True}]).item.name == "thought"
    assert choose(rows[:2], before=[{"unread": True}]).item.name == "part-1"


def test_a_person_goes_first_but_not_for_ever():
    rows = [item("talk", 9, "read", WAITS), item("thought", 1)]
    waited = [{"waited": True}]
    assert choose(rows, before=waited * 2).item.name == "talk"
    assert choose(rows, before=waited * 3).item.name == "thought"
    assert choose(rows[:1], before=waited * 9).item.name == "talk"


def test_what_was_found_worthwhile_is_not_put_off_again_except_for_a_person():
    rows = [item("asked", 1, "work", ASKED), item("worth-it", 5), item("talk", 9, "read", WAITS)]
    assert order(rows, next_by={"worth-it": "It would be missed."}) == ["talk", "worth-it", "asked"]
    assert choose(rows[:2], next_by={"worth-it": "It would be missed."}).because == "Abigail decided that it goes next: It would be missed."


@pytest.mark.parametrize("seed", range(5))
def test_nothing_is_put_off_for_ever_even_if_nobody_ever_decides(seed):
    """More arrives than can be done, all of it with more to be said for it, and with comparisons at random. Whatever was there at the start has its turn."""
    chance, passed, before_, judged = random.Random(seed), {}, [], []
    items = [item(f"old-{number}", number) for number in range(4)]
    left, steps = {row.name for row in items}, 0
    while left:
        steps += 1
        assert steps < 150, f"{left} never had a turn"
        new = item(f"new-{steps}", 100 + steps, *chance.choice([("read", WAITS), ("work", ASKED), ("work", ASKED, NEEDED), ("read", UNREAD)]))
        items.append(new)
        if chance.random() < 0.3:
            judged.append(before(new.name, chance.choice(items[:-1]).name, f"2026-01-01T00:00:{steps % 60:02}Z"))
        one = choose(items, judged, passed=passed, before=before_)
        for name in one.ahead_of:
            passed[name] = passed.get(name, 0) + 1
        items.remove(one.item)
        left.discard(one.item.name)
        before_.append({"waited": one.waited, "unread": UNREAD in one.item.facts})


# --- what is judged -----------------------------------------------------------------------------------

def her_own(mind, text="Do oaks keep their dead leaves for a reason?", **more):
    return retention.retain(mind, text, "question", "self", WHY, turn=say(mind, "Hm."), **more)["reference"][1]


@with_tasks
def test_a_thought_can_be_put_before_a_task(at_work):
    mind, _, made, _ = at_work
    turn = say(mind, "Compare larch and oak for me.")
    known = retention.retain(mind, "Compare larch and oak for me.", "experience", "speaker", WHY, turn=turn, quote="Compare larch and oak for me.")["reference"][1]
    task = suggest(tasks.open_tasks(mind), "Compare larch and oak", whom=["abigail"], turn=turn, evidence=[known], quote="Compare larch and oak for me.")["task"]
    asked = her_own(mind)
    worker.configure(mind, think_a_day=None, own_work_a_day=None)
    assert [row["name"] for row in pool.look(mind)["waiting"]] == [task, asked]  # a person asked for the task
    held = pool.Order(mind)
    turn = say(mind, "Go on.")
    with pytest.raises(Exception, match="does not by itself"):
        held.prefer(asked, task, "It is new.", [{"tier": "situational", "weighs": "recency", "because": "It came last."}], turn)
    with pytest.raises(ValueError, match="nothing that waits"):
        held.prefer("u-0000000000000000", task, "So.", LOSES, turn)
    held.prefer(asked, task, "The comparison turns on it.", LOSES, turn, evidence=[known], holds_until="2199-01-01T00:00:00Z")
    first, second = pool.look(mind)["waiting"]
    assert (first["name"], second["name"]) == (asked, task) and "The comparison turns on it." in first["because"]
    controls.correct(mind, known, "Compare larch and ash for me.")
    seen = pool.look(mind)
    assert seen["look_again"][0]["first"] == asked and seen["waiting"][0]["name"] == asked  # it still holds, and is to be judged again
    pool.Order(mind).prefer(task, asked, "They wait for it after all.", LOSES, say(mind, "Again."))
    assert [row["name"] for row in pool.look(mind)["waiting"]] == [task, asked]  # the later judgement of the same two took its place
    pool.Order(mind).prefer(asked, task, "For a moment.", LOSES, say(mind, "Once more."), holds_until="2020-01-01T00:00:00Z")
    seen = pool.look(mind)
    assert seen["waiting"][0]["name"] == task and seen["lapsed"]


@with_tasks
def test_a_matter_that_was_decided_about_is_not_offered_until_its_grounds_change(at_work):
    mind, _, _, _ = at_work
    worker.configure(mind, think_a_day=None)
    one, two, three = her_own(mind), her_own(mind, "Does bark tell the age of a larch?"), her_own(mind, "Is the old larch hollow?")
    held, turn = pool.Order(mind), say(mind, "Go on.")
    shows = retention.retain(mind, "Oaks keep them until spring growth pushes them off.", "inference", "self", WHY, turn=turn, grounds=[one])["reference"][1]
    with pytest.raises(ValueError, match="in evidence"):
        held.decide(one, "settled", "It is known.", turn)
    held.decide(one, "settled", "It is known.", turn, evidence=[shows])
    held.decide(two, "let go", "Nobody needs it.", turn)
    held.decide(three, "rest", "Nobody has looked inside.", turn, wakes=[three])

    def offered():
        return {row["name"] for row in pool.look(mind)["waiting"]}

    assert not offered() & {one, two, three}
    assert cognition.Cognition(mind).earlier("Do oaks keep their dead leaves for a reason?")[0]["standing"] == "settled"
    retention.retain(mind, "The old larch sounds hollow.", "inference", "self", WHY, turn=say(mind, "Knock."), grounds=[three])
    assert offered() & {one, two, three} == {three}  # something new bears on what it waits for
    controls.correct(mind, shows, "Some oaks keep them until spring.")
    assert offered() & {one, two, three} == {one, three}


@with_tasks
def test_a_decision_about_a_task_is_kept_with_the_task(at_work):
    mind, _, _, _ = at_work
    worker.configure(mind, think_a_day=None, own_work_a_day=None)
    question = her_own(mind)
    work = tasks.open_tasks(mind)
    first, second = (suggest(work, what, whom=["abigail"], turn=say(mind, what), evidence=[question], distinct_because="It is another.")["task"] for what in ("Measure the larch", "Draw the oak leaf"))
    held, turn = pool.Order(mind), say(mind, "Go on.")
    with pytest.raises(ValueError, match="task_change"):
        held.decide(first, "settled", "Done.", turn)
    assert held.decide(first, "let go", "Nobody needs it.", turn)["standing"] == "let go"
    assert held.decide(second, "rest", "It needs a leaf.", turn, wakes=["a leaf from the tree"])["standing"] == "waiting"
    assert {row["name"] for row in pool.look(mind)["waiting"]} == {question}


@with_tasks
def test_ready_ends_a_waiting_that_has_no_object_any_more(at_work):
    """A task waited for a suggestion that nobody answered, though what it was for had happened in another way."""
    mind, _, _, _ = at_work
    question, work = her_own(mind), tasks.open_tasks(mind)
    other = suggest(work, "Plant the second larch", whom=["Mara"], turn=say(mind, "a"), evidence=[question])["task"]
    task = suggest(work, "Say what that tree raises", whom=["abigail"], turn=say(mind, "b"), evidence=[question], waits_for=[other], distinct_because="It is another.")["task"]
    assert work.standing(task) == "waiting"
    assert work.change(task, "ready", "They chose the larch without saying so.", say(mind, "c"))["standing"] == "undertaken"


@with_tasks
def test_what_nothing_takes_up_by_itself_is_looked_at_after_a_while(at_work):
    mind, _, made, _ = at_work
    worker.configure(mind, think_a_day=None, own_work_a_day=None)
    question, work = her_own(mind), tasks.open_tasks(mind)
    task = suggest(work, "Say what that tree raises", whom=["abigail"], turn=say(mind, "b"), evidence=[question], awaits="a tree is chosen")["task"]
    assert work.standing(task) == "waiting"
    one = made()
    one.session.then = [Ended("claude", tokens=1)]
    settle(one)
    assert one.journal.read()["passed"] == {task: 1}  # one session went by, for something else
    with one.journal.changing() as held:
        held["passed"][task] = pool.STALE
    her_own(mind, "Is the old larch hollow?")
    kind, rows = one.next(worker.settings(mind))
    assert kind == "weigh" and rows[0]["name"] == task and rows[0]["stands"] == "waiting"
    one.session.then = [Ended("claude", tokens=1)]
    one.do((kind, rows), worker.settings(mind))
    assert "It stands so: waiting. 20 sessions went by." in one.session.asked[-1][1] and "end the waiting" in one.session.asked[-1][1]
    assert task not in one.journal.read()["passed"]


@with_tasks
def test_work_that_a_host_left_half_done_goes_on(at_work):
    """A host reached its limit after it had written something down. The task is still open, so the next session goes on with it."""
    mind, _, made, _ = at_work
    question = her_own(mind)
    task = suggest(tasks.open_tasks(mind), "Compare the leaves", whom=["abigail"], turn=say(mind, "Do."), evidence=[question])["task"]
    worker.configure(mind, own_work_a_day=None, fallback=["codex"])

    def half(ask, run):
        turn = ask.split("Pass turn '")[1].split("'")[0]
        tasks.open_tasks(mind).change(task, "reword", "Only the oak is left.", turn=turn, what="Compare the oak leaves")
        return "limit"

    one = made(half, Ended("codex", tokens=1))
    settle(one)
    assert sum(task in ask for _, ask, _ in one.session.asked) == 2


# --- at work ---------------------------------------------------------------------------------------------

@with_tasks
def test_it_is_seen_what_others_were_put_ahead_of_and_then_decided(at_work):
    mind, place, made, clock = at_work
    worker.configure(mind, think_a_day=None, own_work_a_day=None, sessions_a_day=None)
    old = her_own(mind)
    pool.Order(mind).decide(old, "next", "It is the oldest.", say(mind, "So."))
    one = made()
    state = one.journal
    assert one.next(worker.settings(mind)) and one.picked.item.name == old and "It is the oldest." in one.picked.because
    with state.changing() as held:
        held["passed"][old] = pool.PASSED
    kind, rows = one.next(worker.settings(mind))
    assert kind == "weigh" and rows == [{"name": old, "what": "Do oaks keep their dead leaves for a reason?", "passed": pool.PASSED}]

    def lets_go(ask, run):
        assert old in ask and "Do none of the work itself" in ask
        pool.Order(mind).decide(old, "let go", "Nobody needs it.", ask.split("Pass turn '")[1].split("'")[0])
        return Ended("claude", said="Let go.", tokens=5)

    one.session.then = [lets_go]
    settle(one)
    assert [row["kind"] for row in state.read()["runs"]] == ["weigh"] and old not in state.read()["passed"]
    assert not pool.look(mind)["waiting"]


@with_tasks
def test_each_session_says_why_it_came_first_and_who_was_passed_over(at_work):
    mind, place, made, clock = at_work
    worker.configure(mind, think_a_day=None, sessions_a_day=None)
    old = her_own(mind)
    put(place, talk())
    one = made()
    one.session.then = ["read", thinks()(mind)]
    settle(one)
    first, second = one.journal.read()["runs"][:2]
    assert (first["kind"], second["kind"]) == ("read", "think") and first["went_first"] == "A person waits for an answer." and first["waited"]
    assert old in second["names"] and not one.journal.read()["passed"].get(old)
    assert worker.status(mind)["sessions"][-1]["went_first"] == "A person waits for an answer."


@with_tasks
def test_a_task_that_came_of_no_conversation_is_carried_out_too(at_work):
    mind, _, made, _ = at_work
    question = her_own(mind)
    task = suggest(tasks.open_tasks(mind), "Compare the leaves", whom=["abigail"], turn=say(mind, "Do."), evidence=[question])["task"]
    worker.configure(mind, own_work_a_day=None)

    def does_it(ask, run):
        turn = ask.split("Pass turn '")[1].split("'")[0]
        found = retention.retain(mind, "They are kept by habit.", "inference", "self", WHY, turn=turn, grounds=[question])["reference"][1]
        assert tasks.open_tasks(mind).change(task, "realised", "Compared.", turn=turn, found="By habit.", evidence=[found])["standing"] == "realised"
        return Ended("claude", tokens=1)

    one = made(does_it)
    settle(one)
    assert one.journal.read()["runs"][0]["task"] == task and tasks.open_tasks(mind).standing(task) == "realised"


# --- what is told ------------------------------------------------------------------------------------------

def heard_there(mind, place, name="chat-1", file="a.json", text=LARCH, **more):
    """A conversation that was read, and the memory that came of it."""
    put(place, talk(name, [{"id": "1", "by": "p", "kind": "transcript", "text": text}], **more), file)
    part = exchange.next_part(mind)
    key = retention.retain(mind, text, "experience", "speaker", WHY, turn=part["turn"], quote=text)["reference"][1]
    exchange.next_part(mind, done=part["turn"])
    return part["conversation"], key


def finds(mind, grounds, text="Larch drops its needles to save water.", **more):
    """What a session of her own does: retains what it found, and asks to have it told."""
    def go(ask, run):
        mind.by.update(host="Claude Code", model=None, run=run)
        turn = ask.split("Pass turn '")[1].split("'")[0]
        kept = retention.retain(mind, text, "inference", "self", WHY, turn=turn, grounds=grounds)["reference"][1]
        go.said = findings.keep(mind, turn, "It is about water, and not about the cold.", question="Why larches drop their needles, which was open.", changes="The cold is a sign.", how_sure="Fairly.",
                                not_checked="Other trees.", evidence=[kept], **{"why": "decision", **more})
        return Ended("claude", tokens=1)
    return go


@with_tasks
def test_a_finding_goes_where_it_is_used_and_once(at_work):
    mind, place, made, clock = at_work
    first, heard = heard_there(mind, place)
    latest, _ = heard_there(mind, place, "chat-2", "b.json", "The larch by the gate is bare.")
    retention.retain(mind, "The gate larch is the one we spoke of.", "inference", "self", WHY, turn=say(mind, "x"), grounds=[heard])
    one = made()
    settle(one)
    sent = len(answers(place))
    her_own(mind)
    worker.configure(mind, think_a_day=1)
    one.session.then = [go := finds(mind, [heard])]
    settle(one)
    assert go.said["goes_to"] and len(answers(place)) == sent + 1
    told = next(row for row in answers(place) if row.get("findings"))
    assert told["scope"]["answers"]["exchange"] == "chat-1" and told["findings"][0]["finding"].startswith("It is about water") and told["findings"][0]["not_checked"] == "Other trees."
    assert [row["says"] for row in told["understanding"]] == ["Larch drops its needles to save water."] and not told["tasks"]["abigail"]
    text = next(path.read_text(encoding="utf-8") for path in (place / exchange.OUTBOX).glob("*.md") if "It is about water" in path.read_text(encoding="utf-8"))
    assert "## What Abigail found" in text and "How sure: Fairly." in text and "Nobody else has agreed" in text
    settle(one)
    assert len(answers(place)) == sent + 1


@with_tasks
def test_a_thought_is_told_only_if_all_that_it_rests_on_may_be(at_work):
    mind, place, made, clock = at_work
    _, heard = heard_there(mind, place)
    private = retention.retain(mind, "My aunt planted it.", "experience", "speaker", WHY, turn=say(mind, "My aunt planted it."), quote="My aunt planted it.")["reference"][1]
    one = made()
    settle(one)
    sent = len(answers(place))
    her_own(mind)
    her_own(mind, "Who planted the larch?")
    worker.configure(mind, think_a_day=1)
    one.session.then = [go := finds(mind, [heard, private], "The planted larch saves water.")]
    settle(one)
    assert "cannot be told" in go.said["note"] and len(answers(place)) == sent and "planted" not in str(answers(place))


@with_tasks
def test_what_is_kept_for_later_comes_with_the_next_answer_about_it(at_work):
    mind, place, made, clock = at_work
    first, heard = heard_there(mind, place)
    one = made()
    settle(one)
    her_own(mind)
    worker.configure(mind, think_a_day=1)
    one.session.then = [finds(mind, [heard], why="later")]
    settle(one)
    assert not any(row.get("findings") for row in answers(place))
    put(place, talk("chat-3", [{"id": "1", "by": "p", "kind": "transcript", "text": "Now to the larch again."}], relations=[{"relation": "continues", "exchange": "chat-1"}]), "c.json")
    settle(one)
    told, = [row for row in answers(place) if row.get("findings")]
    assert told["scope"]["answers"]["exchange"] == "chat-3" and told["findings"][0]["why_now"] == findings.WHY["later"]


@with_tasks
def test_a_correction_goes_where_the_mistaken_thing_was_told(at_work, monkeypatch):
    mind, place, made, clock = at_work
    minutes = iter(range(10, 60))
    monkeypatch.setattr(exchange, "_now", lambda: f"2026-12-28T12:{next(minutes, 59):02}:00Z")  # the two do not arrive in one second
    first, heard = heard_there(mind, place)
    one = made()
    settle(one)
    later, other = heard_there(mind, place, "chat-2", "b.json", "The gate needs paint.")
    settle(one)
    turn = say(mind, "Hm.")
    wrong = retention.retain(mind, "It is not larch.", "inference", "self", WHY, turn=turn, grounds=[heard, other], relates=[{"key": heard, "relation": "contradicts"}])["reference"][1]
    assert findings.place(mind, memories=[wrong], why="decision") == later
    assert findings.place(mind, memories=[wrong], why="corrects") == first


@with_tasks
def test_nothing_is_told_if_the_person_does_not_want_it(at_work):
    mind, place, made, clock = at_work
    _, heard = heard_there(mind, place)
    one = made()
    settle(one)
    sent = len(answers(place))
    her_own(mind)
    with pytest.raises(ValueError, match="tells is"):
        worker.configure(mind, tells="sometimes")
    worker.configure(mind, think_a_day=1, tells="nothing")
    one.session.then = [finds(mind, [heard])]
    settle(one)
    assert len(answers(place)) == sent and findings._all(mind)[0]["told"] == []


@with_tasks
def test_a_person_can_see_what_waits_and_why_and_set_what_is_told(at_work, capsys):
    from abigail import exchange_cli
    from abigail.semantics_cli import _waits

    mind, place, made, _ = at_work
    asked = her_own(mind)
    seen = pool.look(mind)  # her own thinking is off, and what waits for it is shown all the same
    assert seen["waiting"][0]["name"] == asked and seen["only_when_asked"] == ["think"] and "since that is turned off: what is marked 'to think through'" in _waits(seen)
    worker.configure(mind, think_a_day=None)
    put(place, talk())
    exchange.take_in(mind)
    seen = pool.look(mind)
    assert "only_when_asked" not in seen
    assert [row["sort"] for row in seen["waiting"]] == ["read", "think"] and seen["waiting"][1]["name"] == asked
    assert pool.look(mind, 1)["not_shown"] == "1 more."
    text = _waits(seen)
    assert "to read" in text and "A person waits for an answer." in text and "Do oaks keep" in text
    assert exchange_cli.DOING["weigh"] and worker.settings(mind)["tells"] == "what matters"


@with_tasks
def test_every_tool_that_a_host_may_use_is_let_through(at_work):
    """A tool can be offered and allowed and still be stopped at the door."""
    from abigail import everyday

    mind, *_ = at_work
    names = {*everyday.allowed(mind), *everyday.allowed(mind, unattended=True)}
    assert {"work_find", "work_prefer", "work_decide", "work_tell"} <= names
    assert [name for name in sorted(names) if name != "withdraw" and not mind.allows_mcp("abigail." + name, None)] == []
