"""Taking in and answering without anybody asking. No model is used here: a stand-in plays the host. Real suppliers throughout."""

import json
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest
from test_exchange import LARCH, WHY, held, keep, pair, put, talk  # noqa: F401
from test_minds import home, pytestmark, run, with_tasks  # noqa: F401
from test_tasks import say, suggest

from abigail import (
    briefing,
    everyday,
    exchange,
    exchange_cli,
    hosts,
    retention,
    selection,
    tasks,
    unattended,
    view,
    worker,
)
from abigail.unattended import Ended


class Clock:
    now = 1_800_000_000.0

    def __call__(self):
        return self.now


class Host:
    """Reads what waits through the same functions as the tools, or does what it is told to do instead."""

    def __init__(self, mind, *then):
        self.mind, self.then, self.asked = mind, list(then), []

    def __call__(self, mind, host, ask, run, *, minutes, model=None, stall_minutes=None, stop):
        self.asked.append((host, ask, run))
        way = self.then.pop(0) if self.then else "read"
        if callable(way):
            way = way(ask, run)
        if isinstance(way, Ended):
            return way
        if way != "read":
            return Ended(
                host,
                way,
                f"The host's own words on {way}.",
                tokens=0 if way in unattended.OF_THE_HOST else 500,
            )
        part = exchange.next_part(mind, conversation=ask.split("'")[1], run=run)
        while part["status"] == "read this":
            for row in part["contributions"]:
                if row["kind"] == "transcript":
                    retention.retain(
                        mind, row["text"], "experience", "speaker", WHY, turn=part["turn"], quote=row["text"]
                    )
            part = exchange.next_part(mind, done=part["turn"], run=run)
        return Ended(host, said="Done.", tokens=1000, seconds=3)


@pytest.fixture
def at_work(pair, monkeypatch):  # noqa: F811
    """A mind whose exchange goes by itself, with Claude Code, or else Codex if a test says so."""
    mind, place = pair
    monkeypatch.setattr(hosts, "find", lambda name, path=None: f"/bin/{name}")
    monkeypatch.setattr(unattended, "signed_in", lambda name: True)
    worker.configure(mind, on=True, host="claude")
    clock = Clock()

    def made(*then, **chosen):
        if chosen:
            worker.configure(mind, **chosen)
        return worker.Worker(mind, clock=clock, session=Host(mind, *then))

    return mind, place, made, clock


def settle(one, rounds=40):
    """Go on until there is nothing more to do at this time."""
    for _ in range(rounds):
        if one.step() and one.before and not one.changed:
            assert not [
                row for name, row in one.journal.read()["tries"].items() if name.startswith("answer:")
            ], one.journal.read()["tries"]
            return
    raise AssertionError("It never came to rest.")


def receipt(place, name="chat-1"):
    return next(
        data
        for path in (place / "Receipts").glob("*.json")
        if (data := json.loads(path.read_text(encoding="utf-8")))["id"] == name
    )


def answers(place):
    return [
        json.loads(path.read_text(encoding="utf-8")) for path in sorted((place / "Outbox").glob("*.json"))
    ]


# --- the whole way ----------------------------------------------------------------------------------


def test_a_file_that_arrives_is_taken_in_and_answered_without_anybody_asking(at_work):
    mind, place, made, _ = at_work
    one = made()
    settle(one)
    assert not one.session.asked and not answers(place)
    put(place, talk())
    assert one.step() == worker.SETTLE and not one.session.asked  # it may still be changing
    settle(one)
    assert len(one.session.asked) == 1 and LARCH in [row["statement"] for row in held(mind).values()]
    said, data = receipt(place), answers(place)[0]
    assert (
        said["status"] == "processed"
        and said["taken_in_by"] == {"host": "Claude Code"}
        and said["answer"]
        == {"id": data["id"], "file": next((place / "Outbox").glob("*.md")).name, "something_new": True}
    )
    assert data["scope"]["answers"]["exchange"] == "chat-1" and (place / "Inbox" / "a.json").exists()
    # The other side goes on from the answer. Only what is new is said.
    put(
        place,
        talk(
            "chat-2",
            [
                {"id": "1", "by": "p", "kind": "transcript", "text": LARCH},
                {"id": "2", "by": "p", "kind": "transcript", "text": "It was launched in 1961."},
            ],
            relations=[{"relation": "responds_to", "exchange": data["id"]}],
        ),
        "b.json",
    )
    settle(one)
    second = next(row for row in answers(place) if row["scope"]["answers"]["exchange"] == "chat-2")
    assert [row["says"] for row in second["understanding"]] == ["It was launched in 1961."]


def test_waiting_uses_no_host_and_does_not_open_the_mind(at_work, monkeypatch):
    mind, place, made, clock = at_work
    put(place, talk())
    one = made()
    settle(one)
    monkeypatch.setattr(mind, "open", lambda: pytest.fail("The mind was opened with nothing to do."))
    monkeypatch.setattr(exchange, "take_in", lambda *_: pytest.fail("Files were read with nothing to do."))
    began = time.perf_counter()
    for _ in range(200):
        assert one.step() == 5
    assert len(one.session.asked) == 1 and time.perf_counter() - began < 2


def test_a_file_that_is_still_arriving_waits_and_duplicates_are_read_once(at_work):
    mind, place, made, clock = at_work
    whole, one = json.dumps(talk()), made()
    put(place, whole[: len(whole) // 2])
    settle(one)
    assert not one.session.asked and not list((place / "Receipts").glob("*.json"))
    put(place, whole)
    put(place, whole, "a (1).json")
    settle(one)
    put(place, whole, "again.json")
    settle(one)
    settle(made())  # and after a restart
    assert len(one.session.asked) == 1 and len(answers(place)) == 1


def test_a_correction_from_there_is_read_again_and_answered_as_a_correction(at_work):
    mind, place, made, _ = at_work
    put(place, talk())
    one = made()
    settle(one)
    key = next(key for key, row in held(mind).items() if row["statement"] == LARCH)
    better = talk(revision=2)
    better["contributions"][0]["text"] = "It is oak. I had it looked at."

    def corrected(ask, run):
        part = exchange.next_part(mind, conversation=ask.split("'")[1], run=run)
        retention.retain(
            mind,
            "It is oak. I had it looked at.",
            "experience",
            "speaker",
            WHY,
            turn=part["turn"],
            quote="It is oak. I had it looked at.",
            supersedes=key,
        )
        exchange.next_part(mind, done=part["turn"], run=run)
        return Ended("claude", tokens=1)

    one.session.then = [corrected]
    put(place, better, "a2.json")
    settle(one)
    last = next(row for row in answers(place) if row["scope"]["answers"]["revision"] == 2)
    assert last["corrections"][0]["was"] == LARCH and last["corrections"][0]["now"].startswith("It is oak")


def test_a_clock_that_is_put_back_loses_no_answer(at_work, monkeypatch):
    mind, place, made, _ = at_work
    monkeypatch.setattr(exchange, "_now", lambda: "2001-01-01T00:00:00Z")
    put(place, talk())
    settle(made())
    assert len(answers(place)) == 1


def test_what_may_not_leave_is_taken_in_and_not_repeated_by_the_answer(at_work):
    mind, place, made, _ = at_work
    put(place, talk(boundaries={"may_leave_this_mind": False}))
    settle(made())
    assert held(mind) and "acknowledgement" in answers(place)[0]
    assert "larch" not in json.dumps(answers(place)) + "".join(
        path.read_text(encoding="utf-8") for path in (place / "Receipts").glob("*.json")
    )


def test_what_was_there_before_it_was_turned_on_is_not_answered_afterwards(pair, monkeypatch):  # noqa: F811
    mind, place = pair
    put(place, talk())
    turn = exchange.next_part(mind)["turn"]
    exchange.next_part(mind, done=turn)
    monkeypatch.setattr(hosts, "find", lambda name, path=None: name)
    worker.configure(mind, on=True, host="codex")
    settle(worker.Worker(mind, session=Host(mind)))
    assert not answers(place)


def test_what_was_taken_in_before_is_answered_when_asked_without_reading_it_again(pair, monkeypatch, capsys):  # noqa: F811
    mind, place = pair
    put(place, talk())
    turn = exchange.next_part(mind)["turn"]
    heard = keep(mind, turn, LARCH)["reference"][1]
    exchange.next_part(mind, done=turn)
    briefing.send(mind, "research", "larch hull")  # it was told there already, by hand
    monkeypatch.setattr(hosts, "find", lambda name, path=None: name)
    worker.configure(mind, on=True, host="claude")
    before = (exchange.conversations(mind), {key: row["revision"] for key, row in held(mind).items()})
    made = exchange_cli.answer(mind, None)
    assert [row["status"] for row in made] == ["sent"] and made[0]["something"]
    data = answers(place)[-1] if answers(place)[-1]["scope"].get("answers") else answers(place)[0]
    assert (
        data["scope"]["full"]
        and [row["memory"] for row in data["understanding"]] == [heard]
        and receipt(place)["answer"]["id"] == data["id"]
    )
    assert (exchange.conversations(mind), {key: row["revision"] for key, row in held(mind).items()}) == before
    # Asking again, or the process going on, sends nothing more. And no host took part.
    count = len(answers(place))
    assert (
        exchange_cli.answer(mind, None) == []
        and exchange_cli.answer(mind, "chat-1")[0]["status"] == "was answered already"
    )
    settle(one := worker.Worker(mind, session=Host(mind)))
    assert len(answers(place)) == count and not one.session.asked and not worker.status(mind)["sessions"]


def test_whether_everything_is_in_place(at_work, monkeypatch):
    mind, place, _, _ = at_work
    found = exchange_cli.check(mind)
    assert (
        not found["ready"]
        and "does not run" in " ".join(found["wrong"])
        and found["hosts"] == {"claude": {"found": True, "signed_in": True}}
    )
    monkeypatch.setattr(worker, "running", lambda mind: True)
    assert exchange_cli.check(mind)["ready"]
    worker.configure(mind, fallback=["codex"], sessions_a_day=6, tokens_a_day=600_000)
    monkeypatch.setattr(unattended, "signed_in", lambda name: name == "claude")
    found = exchange_cli.check(mind)
    assert (
        found["ready"]
        and found["notes"] == ["Codex is not signed in."]
        and "at most 600,000" in exchange_cli._checked(found)
    )
    monkeypatch.setattr(unattended, "signed_in", lambda name: False)
    assert not exchange_cli.check(mind)["ready"]
    monkeypatch.setattr(
        unattended, "signed_in", lambda name: None
    )  # it does not say, and a session will show it
    place.rename(place.with_name("away"))
    assert "is not there" in " ".join(exchange_cli.check(mind)["wrong"])


# --- failures ------------------------------------------------------------------------------------------


def test_a_host_that_cannot_be_used_is_left_alone_for_longer_each_time(at_work):
    mind, place, made, clock = at_work
    put(place, talk())
    one = made(*["limit"] * 9)
    settle(one)
    assert (
        len(one.session.asked) == 1
        and receipt(place)["processing"]["state"] == "will be tried again"
        and "usage limit" in receipt(place)["processing"]["why"]
    )
    waits = []
    for _ in range(4):
        since = clock.now
        while (count := len(one.session.asked)) and clock.now < since + 100_000:
            clock.now += 600
            settle(one)
            if len(one.session.asked) > count:
                break
        waits.append(clock.now - since)
    assert waits == sorted(waits) and waits[0] >= 1800 and waits[-1] <= 21600 + 600
    # The conversation is not to blame, so it is never given up for this.
    one.session.then = []
    clock.now += 30_000
    settle(one)
    assert receipt(place)["status"] == "processed" and not worker.Journal(mind).read()["hosts"]


def test_signing_in_again_is_noticed_without_starting_a_session(at_work, monkeypatch):
    mind, place, made, clock = at_work
    put(place, talk())
    one, there = made("signed out"), []
    settle(one)
    assert (
        receipt(place)["processing"]["state"] == "needs a person"
        and "claude auth login" in worker.status(mind)["attention"][0]
    )
    monkeypatch.setattr(unattended, "signed_in", lambda name: there.append(name) or len(there) > 3)
    for _ in range(40):
        clock.now += 600
        settle(one)
    assert len(there) == 4 and len(one.session.asked) == 2 and receipt(place)["status"] == "processed"


def test_a_conversation_that_keeps_failing_is_left_to_a_person(at_work):
    mind, place, made, clock = at_work
    put(place, talk())
    put(
        place,
        talk("chat-2", [{"id": "1", "by": "p", "kind": "transcript", "text": "The mast is new."}]),
        "b.json",
    )
    bad = exchange.exchange_format.key("chat-1")

    def fails(ask, run):
        return "other" if bad in ask else "read"

    one = made(*[fails] * 20)
    for _ in range(60):
        clock.now += 600
        settle(one)
    assert (
        sum(bad in ask for _, ask, _ in one.session.asked) == 3
        and receipt(place, "chat-2")["status"] == "processed"
    )
    said = receipt(place)["processing"]
    assert (
        said["state"] == "stopped, and needs a person"
        and said["tries"] == 3
        and "own words" not in json.dumps(said)
    )
    found = worker.status(mind)
    assert "tried 3 times" in " ".join(found["attention"]) and any(
        "The host's own words" in row["detail"] for row in found["sessions"]
    )
    one.session.then = []
    worker.retry(mind)
    settle(one)
    assert receipt(place)["status"] == "processed" and not any(
        "tried" in text for text in worker.status(mind)["attention"]
    )


def test_a_session_that_says_it_is_done_and_is_not_is_not_believed(at_work):
    mind, place, made, clock = at_work
    put(place, talk())
    one = made(Ended("claude", said="All done!", tokens=5))
    settle(one)
    assert (
        receipt(place)["status"] == "imported"
        and "before everything was read" in receipt(place)["processing"]["why"]
        and not answers(place)
    )


def test_a_day_takes_no_more_than_was_allowed(at_work, monkeypatch):
    mind, place, made, clock = at_work
    one = made(sessions_a_day=2)
    for number in range(4):
        put(place, talk(f"chat-{number}"), f"{number}.json")
    settle(one)
    monkeypatch.setattr(worker.time, "time", clock)
    assert len(one.session.asked) == 2 and "used up" in " ".join(worker.status(mind)["attention"])
    assert (
        "used up"
        in worker.told(
            mind, next(row for row in exchange.conversations(mind) if row["status"] == "imported")
        )["processing"]["why"]
    )
    clock.now += 80_000
    settle(one)
    assert len(one.session.asked) == 2
    clock.now += 7_000
    settle(one)
    assert len(one.session.asked) == 4
    worker.configure(mind, sessions_a_day=50, tokens_a_day=2000)
    put(place, talk("chat-9"), "9.json")
    settle(one)
    assert len(one.session.asked) == 4  # two of a thousand each lie within the last day


def test_without_a_limit_nothing_waits_for_tomorrow(at_work, capsys):
    mind, place, made, clock = at_work
    one = made(sessions_a_day=2, tokens_a_day=1500, think_a_day=3)
    assert {name: row["state"] for name, row in worker.status(mind)["allowances"].items()} == {
        "sessions_a_day": "limited",
        "tokens_a_day": "limited",
        "own_work_a_day": "off",
        "think_a_day": "limited",
    }
    run(capsys, "exchange", "automatic", "--no-limits")
    chosen = worker.settings(mind)
    assert [chosen[name] for name in worker.QUOTAS] == [None] * 4 and "Her own tasks: 0, no limit" in run(
        capsys, "exchange", "automatic"
    )
    kept = json.loads(mind.profile.read_text(encoding="utf-8"))["automatic"]
    assert (kept["sessions_a_day"], kept["think_a_day"], kept["own_work_a_day"]) == (
        2,
        3,
        0,
    )  # what an earlier version goes by
    for number in range(8):
        put(place, talk(f"chat-{number}"), f"{number}.json")
    settle(one)
    assert len(one.session.asked) == 8
    run(capsys, "exchange", "automatic", "--think-a-day", "0", "--sessions-a-day", "9")  # each on its own
    chosen = worker.settings(mind)
    assert (
        chosen["sessions_a_day"],
        chosen["tokens_a_day"],
        chosen["own_work_a_day"],
        chosen["think_a_day"],
    ) == (9, None, None, 0)
    assert "Her own thinking: 0, off" in run(capsys, "exchange", "automatic")
    for wrong in (["--sessions-a-day", "0"], ["--minutes", "none"]):
        with pytest.raises(SystemExit):
            run(capsys, "exchange", "automatic", *wrong)
    with pytest.raises(ValueError):
        worker.configure(mind, minutes=None)


def test_her_own_work_pauses_when_it_keeps_failing_and_the_host_is_not_to_blame(at_work):
    mind, place, made, clock = at_work
    for number in range(6):
        retention.retain(
            mind,
            f"Does larch number {number} drop its needles because of the cold?",
            "question",
            "self",
            WHY,
            turn=say(mind, "Hm."),
        )
    one = made(*["failed"] * 4, think_a_day=None)
    settle(one)
    assert len(one.session.asked) == 3
    put(place, talk())  # what arrives is not held up by it, and one that goes well ends it
    one.session.then = []
    clock.now += 60
    before = len(one.session.asked)
    one.session.then = ["read"] + [Ended("claude", said="Thought.", tokens=1)] * 9
    settle(one)
    assert receipt(place)["status"] == "processed" and len(one.session.asked) == before + 1 + 3


def test_another_host_goes_on_only_if_it_was_named_and_that_is_said(at_work):
    mind, place, made, clock = at_work
    put(place, talk())
    one = made("signed out", "read")
    settle(one)
    assert [host for host, *_ in one.session.asked] == ["claude"]
    worker.configure(mind, fallback=["codex"])
    one.session.then = ["limit", "read"]
    settle(one)
    assert [host for host, *_ in one.session.asked] == ["claude", "claude", "codex"]
    said = receipt(place)["taken_in_by"]
    assert (
        said["host"] == "Codex" and said["instead_of"] == "Claude Code" and "usage limit" in said["because"]
    )
    assert worker.status(mind)["sessions"][0]["instead_of"] == "claude" and len(answers(place)) == 1


def test_naming_another_model_ends_what_the_wrong_one_caused(at_work):
    mind, place, made, clock = at_work
    worker.configure(mind, model=[("claude", "no-such-model")])
    put(place, talk())
    one = made("model", "read")
    settle(one)
    assert worker.status(mind)["hosts"]
    worker.configure(mind, model=[("claude", "")])
    assert not worker.status(mind)["hosts"]
    settle(one)
    assert len(answers(place)) == 1


def test_a_session_is_told_what_the_answer_cannot_hold(at_work):
    mind, place, made, _ = at_work
    put(place, talk("private", boundaries={"may_leave_this_mind": False}))
    settle(one := made())
    secret = exchange.drawn(mind, exchange.conversations(mind)[0]["key"])
    seen = []

    def look(ask, run):
        seen.append(exchange.next_part(mind, conversation=ask.split("'")[1], run=run))

    put(place, talk("open"))
    one.session.then = [look]
    settle(one)
    assert secret and seen[0]["what_the_answer_can_hold"]["may_not_be_told"] == sorted(secret)
    assert "what_the_answer_can_hold" not in exchange.next_part(mind)  # somebody who is there can say it


def test_a_host_that_stops_half_way_is_followed_by_one_that_goes_on_from_there(at_work):
    mind, place, made, clock = at_work
    long = [
        {"id": str(number), "by": "p", "kind": "transcript", "text": f"Plank {number} is {'sound ' * 400}"}
        for number in range(6)
    ]
    put(place, talk("long", long))
    read = []

    def part_only(ask, run):
        part = exchange.next_part(mind, conversation=ask.split("'")[1], run=run)
        read.extend(row["id"] for row in part["contributions"])
        exchange.next_part(mind, done=part["turn"], run=run)
        return "network"

    def rest(ask, run):
        part = exchange.next_part(mind, conversation=ask.split("'")[1], run=run)
        while part["status"] == "read this":
            read.extend(row["id"] for row in part["contributions"])
            part = exchange.next_part(mind, done=part["turn"], run=run)
        return Ended("codex", tokens=1)

    settle(made(part_only, rest, fallback=["codex"]))
    assert read == [str(number) for number in range(6)] and receipt(place, "long")["status"] == "processed"


def test_a_drive_that_is_away_and_an_outbox_that_cannot_be_written(at_work, monkeypatch):
    mind, place, made, clock = at_work
    put(place, talk())
    one = made()
    aside = place.with_name("away")

    def away(ask, run):
        one.session(mind, "claude", ask, run, minutes=1, stop=None)
        place.rename(aside)
        return Ended("claude", tokens=1)

    one.session.then = [away, "read"]
    for _ in range(10):
        one.step()
    assert exchange.conversations(mind)[0]["status"] == "processed" and "is not there" in one.problems[0]
    aside.rename(place)
    clock.now += 600
    settle(one)
    assert len(answers(place)) == 1 and receipt(place)["status"] == "processed"


def test_a_crash_in_the_middle_counts_and_is_made_good(at_work):
    mind, place, made, clock = at_work
    put(place, talk())

    def crash(ask, run):
        part = exchange.next_part(mind, conversation=ask.split("'")[1], run=run)
        retention.retain(mind, LARCH, "experience", "speaker", WHY, turn=part["turn"], quote=LARCH)
        raise KeyboardInterrupt

    one = made(crash)
    with pytest.raises(KeyboardInterrupt):
        settle(one)
    assert worker.Journal(mind).read()["runs"][0]["ended"] is None and not worker.busy(mind)
    again = made()
    again.recover()
    settle(again)
    assert not again.session.asked and "cut off" in receipt(place)["processing"]["why"]
    clock.now += 200
    settle(again)
    assert (
        receipt(place)["status"] == "processed"
        and [row["statement"] for row in held(mind).values()].count(LARCH) == 1
        and len(answers(place)) == 1
    )


def test_a_session_that_was_left_behind_can_change_nothing(at_work):
    mind, place, made, clock = at_work
    put(place, talk())
    left = []

    def forgotten(ask, run):
        left.append(worker.fenced(mind, run, lambda **more: {"status": "changed something"}))
        assert left[0]()["status"] == "changed something"
        return "time"

    settle(made(forgotten))
    assert left[0]()["status"] == "refused"

    def later(ask, run):
        assert left[0]()["status"] == "refused"  # another session is at work, and it is not this one
        return "read"

    clock.now += 600
    settle(made(later))
    assert receipt(place)["status"] == "processed"


def test_a_person_and_the_worker_do_not_read_the_same_thing(at_work):
    mind, place, made, clock = at_work
    put(place, talk())
    turn = exchange.next_part(mind)["turn"]  # a session that a person has open
    clock.now = time.time()
    one = made()
    settle(one)
    assert not one.session.asked
    exchange.next_part(mind, done=turn)
    settle(one)
    assert not one.session.asked and len(answers(place)) == 1  # they read it, and it is still answered

    call = exchange.tools(lambda *_, **__: None, mind)[1]["abigail.exchange_next"]
    put(place, talk("chat-2"), "b.json")

    def meanwhile(ask, run):
        assert call()["status"] == "nothing to do"
        return "read"

    settle(made(meanwhile))
    assert receipt(place, "chat-2")["status"] == "processed"


def test_stopping_and_pausing(at_work):
    mind, place, made, clock = at_work
    worker.configure(mind, paused=True)
    put(place, talk())
    one = made()
    for _ in range(4):
        assert one.step() == 5
    assert not one.session.asked and not exchange.conversations(mind)
    worker.configure(mind, paused=False)
    one.session.then = ["stopped"]
    settle(one)
    assert len(one.session.asked) <= 40 and receipt(place)["status"] in ("imported", "processed")


# --- what Abigail took on ------------------------------------------------------------------------------


@with_tasks
def test_work_of_her_own_is_done_only_as_far_as_was_allowed_and_then_told(at_work):
    mind, place, made, clock = at_work
    put(place, talk())
    tasked = []

    def takes_on(ask, run):
        part = exchange.next_part(mind, conversation=ask.split("'")[1], run=run)
        key = retention.retain(mind, LARCH, "experience", "speaker", WHY, turn=part["turn"], quote=LARCH)[
            "reference"
        ][1]
        tasked.append(
            suggest(
                tasks.open_tasks(mind),
                "Compare what is held about larch and oak",
                whom=["abigail"],
                turn=part["turn"],
                evidence=[key],
            )["task"]
        )
        exchange.next_part(mind, done=part["turn"], run=run)
        return Ended("claude", tokens=1)

    def does_it(ask, run):
        assert tasked[0] in ask
        turn = ask.split("Pass turn '")[1].split("'")[0]
        assert (
            retention.retain(
                mind, "Larch it is.", "experience", "speaker", WHY, turn=turn, quote="Larch it is."
            )["status"]
            == "refused"
        )  # nobody spoke
        key = held(mind) and next(iter(held(mind)))
        found = retention.retain(
            mind, "Nothing held tells larch from oak.", "inference", "self", WHY, turn=turn, grounds=[key]
        )["reference"][1]
        done = tasks.open_tasks(mind).change(
            tasked[0],
            "realised",
            "It was compared.",
            turn=turn,
            found="Nothing held tells them apart.",
            evidence=[found],
        )
        assert done["standing"] == "realised"
        return Ended("claude", tokens=1)

    one = made(takes_on)
    settle(one)
    assert (
        len(one.session.asked) == 1 and len(answers(place)) == 1
    )  # it was taken on, and by itself nothing is carried out
    one.session.then = [does_it]
    worker.configure(mind, own_work_a_day=1)
    settle(one)
    assert len(one.session.asked) == 2 and len(answers(place)) == 2
    told = next(
        row
        for row in answers(place)
        if row["tasks"]["abigail"] and row["tasks"]["abigail"][0]["standing"] == "realised"
    )
    assert told["tasks"]["abigail"][0]["found"] == ["Nothing held tells them apart."] and [
        row["says"] for row in told["understanding"]
    ] == ["Nothing held tells larch from oak."]
    clock.now += 90_000
    settle(one)
    assert len(one.session.asked) == 2


# --- the hosts -------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "words, why",
    [
        ("The 'gpt-5.5' model is not supported when using Codex with a ChatGPT account.", "model"),
        (
            "There's an issue with the selected model (nonsense-model). It may not exist or you may not have access to it.",
            "model",
        ),
        ("Not logged in · Please run /login", "signed out"),
        ("Error: Not logged in. Run `codex login` or set CODEX_API_KEY.", "signed out"),
        ("You've hit your usage limit. Try again at 3:05 PM.", "limit"),
        ("You've hit your session limit · resets 3pm", "limit"),
        ("exceeded retry limit, last status: 429 Too Many Requests", "limit"),
        ("stream disconnected before completion: error sending request", "network"),
        ("Unable to connect to API (ECONNREFUSED)", "network"),
        ("API Error: 529 Overloaded", "network"),
        ("required MCP servers failed to initialize: abigail", "tools"),
        ("Segmentation fault", "other"),
    ],
)
def test_a_failure_is_known_by_the_words_that_hosts_use(words, why):
    assert unattended.reason(words) == why and "{" not in unattended.advice("codex", why)


@pytest.fixture
def stand_in(pair, monkeypatch):  # noqa: F811
    """Both hosts, played by a script that is started as they are and uses the real tools over their real protocol."""
    real = unattended.command

    def command(*given, **more):
        line = real(*given, **more)
        return [sys.executable, str(Path(__file__).with_name("stand_in_host.py")), given[1], *line[1:]]

    monkeypatch.setattr(hosts, "find", lambda name, path=None: name)
    monkeypatch.setattr(unattended, "command", command)
    return pair


def test_both_hosts_are_given_the_same_and_nothing_else(pair, monkeypatch):  # noqa: F811
    mind, _ = pair
    monkeypatch.setattr(hosts, "find", lambda name, path=None: name)
    claude, codex = (unattended.command(mind, name, "Read it.", "r1", "m") for name in ("claude", "codex"))
    settings = dict(part.split("=", 1) for flag, part in zip(codex, codex[1:], strict=False) if flag == "-c")
    server = json.loads(
        Path(next(part.partition("=")[2] for part in claude if part.startswith("--mcp-config="))).read_text(
            encoding="utf-8"
        )
    )["mcpServers"]
    started = [server["abigail"]["command"], *server["abigail"]["args"]]
    assert (
        started[started.index("--host") + 1] == "Claude Code" and started[started.index("--model") + 1] == "m"
    )  # so that a record can say who worked it out
    started[started.index("--host") + 1] = "Codex"
    assert list(server) == ["abigail"] and started == [
        json.loads(settings["mcp_servers.abigail.command"]),
        *json.loads(settings["mcp_servers.abigail.args"]),
    ]
    named = {
        part.removeprefix("mcp__abigail__abigail_")
        for part in next(part for part in claude if part.startswith("--allowedTools="))
        .partition("=")[2]
        .split(",")
    }
    assert (
        named
        == {part.split('"')[0] for part in settings["mcp_servers.abigail.tools"].split('"abigail.')[1:]}
        == set(everyday.allowed(mind, unattended=True))
    )
    assert (
        "withdraw" not in named
        and Path(
            next(part.partition("=")[2] for part in claude if part.startswith("--append-system-prompt-file="))
        )
        .read_text(encoding="utf-8")
        .strip()
        == json.loads(settings["developer_instructions"]).strip()
    )
    assert (
        claude[claude.index("--tools") + 1] == ""
        and "--strict-mcp-config" in claude
        and "--ignore-user-config" in codex
        and settings["features.shell_tool"] == "false"
    )
    assert not any("hook" in part.lower() for part in claude) and settings["features.hooks"] == "false"


@pytest.mark.parametrize("host", ["claude", "codex"])
def test_a_session_really_started_reads_through_the_tools(stand_in, host, monkeypatch):
    mind, place = stand_in
    put(place, talk())
    done = worker.configure(mind, on=True, host=host)
    assert done["done_before"] == {}
    settle(worker.Worker(mind))
    assert (
        receipt(place)["taken_in_by"] == {"host": unattended.CALLED[host]}
        and LARCH in [row["statement"] for row in held(mind).values()]
        and len(answers(place)) == 1
    )
    row = worker.status(mind)["sessions"][0]
    assert row["said"] == f"Read with {host}." and row["tokens"] == 1010 and row["outcome"] == "done"


def test_a_session_that_hangs_is_ended_with_all_it_started(stand_in, monkeypatch):
    mind, place = stand_in
    monkeypatch.setenv("STAND_IN", "hang")
    began = time.monotonic()
    assert unattended.session(mind, "claude", "Read 'x'.", "r", minutes=0.03).why == "time"
    stop = threading.Event()
    threading.Timer(1, stop.set).start()
    assert (
        unattended.session(mind, "codex", "Read 'x'.", "r", minutes=5, stop=stop.is_set).why == "stopped"
        and time.monotonic() - began < 25
    )


def test_what_a_host_says_of_its_failure_stays_here(stand_in, monkeypatch, capsys):
    mind, place = stand_in
    put(place, talk())
    monkeypatch.setenv(
        "STAND_IN", "fail:The 'gpt-5.5' model is not supported when using Codex with a ChatGPT account."
    )
    with pytest.raises(SystemExit) as error:
        run(capsys, "exchange", "process", "--host", "codex")
    assert "does not offer the model" in str(error.value) and "gpt-5.5" in str(error.value)
    assert "gpt-5.5" not in (place / "Receipts").glob("*.json").__next__().read_text(encoding="utf-8")
    monkeypatch.setenv("STAND_IN", "read")
    assert (
        "Read with codex." in run(capsys, "exchange", "process", "--host", "codex")
        and receipt(place)["status"] == "processed"
        and not answers(place)
    )
    assert "gpt-5.5" in run(capsys, "exchange", "log")


# --- the process, the commands and the window --------------------------------------------------------------


def test_the_process_starts_once_does_its_work_and_stops(pair, monkeypatch, capsys):  # noqa: F811
    mind, place = pair
    monkeypatch.setattr(hosts, "find", lambda name, path=None: name)
    run(capsys, "exchange", "automatic", "--host", "claude", "--every", "2")
    put(place, "{}", "wrong.json")
    try:
        assert json.loads(run(capsys, "exchange", "start", "--json"))["automatic"]["running"]
        assert (
            worker.start(mind) == {"status": "runs already"} and "runs already" in worker.serve(mind).lower()
        )
        until = time.monotonic() + 20
        while not list((place / "Receipts").glob("*.json")) and time.monotonic() < until:
            time.sleep(0.2)
        assert "refused" in next((place / "Receipts").glob("*.json")).name
        assert "Abigail looks by itself" in (place / "START-HERE.md").read_text(encoding="utf-8")
    finally:
        assert worker.stop(mind)["status"] == "stopped"
    assert not worker.running(mind) and "does not run at present" in worker.status(mind)["attention"][0]


def test_the_settings_are_checked_and_the_rest_stays(pair, monkeypatch, capsys):  # noqa: F811
    mind, _ = pair
    monkeypatch.setattr(hosts, "find", lambda name, path=None: name)
    with pytest.raises(SystemExit, match="--host"):
        run(capsys, "exchange", "start")
    run(
        capsys,
        "exchange",
        "automatic",
        "on",
        "--host",
        "codex",
        "--fallback",
        "claude",
        "--model",
        "codex=some-model",
        "--returns",
        "related",
        "--never",
        "u-1",
        "--tokens-a-day",
        "500000",
        "--no-answer",
    )
    assert "Sessions: 0, at most 7" in run(capsys, "exchange", "automatic", "--sessions-a-day", "7")
    chosen = worker.settings(mind)
    assert (
        chosen["host"],
        chosen["fallback"],
        chosen["models"],
        chosen["returns"],
        chosen["never"],
        chosen["tokens_a_day"],
        chosen["sessions_a_day"],
        chosen["answer"],
    ) == ("codex", ["claude"], {"codex": "some-model"}, "related", ["u-1"], 500000, 7, False)
    assert list(exchange.endpoints(mind)) == ["research"]
    for wrong in (["--minutes", "0"], ["--never", "not a key"], ["--model", "other=x"]):
        with pytest.raises(SystemExit):
            run(capsys, "exchange", "automatic", *wrong)
    assert worker.settings(mind) == chosen


def test_a_session_is_told_only_what_needs_the_person(at_work):
    mind, place, made, clock = at_work
    put(place, talk())
    person, model = exchange.at_start(mind)
    assert "does not run" in person and "take in" not in model
    settle(made("signed out"))
    assert any("sign in" in text for text in worker.status(mind)["attention"])


def test_the_window_shows_and_steers_it(at_work, monkeypatch):
    mind, place, made, clock = at_work
    put(place, talk())
    settle(made())
    seen = view.View(mind)
    found = seen.exchange()
    assert found["automatic"]["sessions"][0]["outcome"] == "done" and found["conversations"][0]["answer"][
        "text"
    ].startswith("# Abigail’s answer")
    monkeypatch.setattr(worker, "start", lambda _: {"status": "started"})
    for action in ("pause", "resume", "retry", "start"):
        assert "automatic" in seen.steer(action)
    assert seen.arrange('{"returns": "related", "minutes": 5}')["automatic"]["settings"]["minutes"] == 5
    with pytest.raises(ValueError):
        seen.steer("format the disk")
    with pytest.raises(ValueError):
        seen.arrange('{"done_before": {}}')


@pytest.mark.skipif(
    sys.platform == "win32", reason="Windows keeps this in the registry, which a test leaves alone."
)
def test_starting_at_sign_in_is_asked_of_systemd_and_undone(at_work, home, monkeypatch):  # noqa: F811
    mind, *_ = at_work
    monkeypatch.setenv("XDG_CONFIG_HOME", str(home / "config"))
    asked = []
    monkeypatch.setattr(
        subprocess, "run", lambda line, **_: asked.append(line[2:]) or subprocess.CompletedProcess(line, 0)
    )
    worker.set_at_login(mind, True)
    text = worker._unit(mind).read_text(encoding="utf-8")
    assert worker.at_login(mind) and '"exchange" "worker"' in text and str(mind.home) in text
    worker.set_at_login(mind, False)
    assert not worker.at_login(mind) and [line[0] for line in asked] == ["daemon-reload", "enable", "disable"]


def test_a_task_note_does_not_stop_the_answer(at_work):
    """Something that is said here, between two conversations, is not told there."""
    mind, place, made, clock = at_work
    put(place, talk())
    one = made()
    settle(one)
    retention.retain(
        mind,
        "My aunt gave me the boat.",
        "experience",
        "speaker",
        WHY,
        turn=say(mind, "My aunt gave me the boat."),
        quote="My aunt gave me the boat.",
    )
    put(
        place,
        talk("chat-2", [{"id": "1", "by": "p", "kind": "transcript", "text": "The boat needs paint."}]),
        "b.json",
    )
    settle(one)
    assert (
        "aunt" not in json.dumps(answers(place))
        and len(answers(place)) == 2
        and briefing.sent(mind)[0]["something"]
    )


# --- her own thinking ----------------------------------------------------------------------------


def wonders(mind):
    return retention.retain(
        mind,
        "Do larches drop their needles because of the cold?",
        "question",
        "self",
        WHY,
        turn=say(mind, "Hm."),
    )["reference"][1]


def thinks(finish=True):
    """What a model does in such a session: takes the matter up, saves what it finds, and ends or is cut off."""

    def way(mind):
        from abigail import cognition

        def go(ask, run):
            mind.by.update(host="Claude Code", model=None, run=run)  # as the command names it for its tools
            thinking, turn = cognition.Cognition(mind), ask.split("Pass turn '")[1].split("'")[0]
            if "Go on with the undertaking" in ask:
                name = ask.split("undertaking ")[1].split(":")[0]
            else:
                about = ask.split("about ")[1].split(": ")[0].split(", ")
                name = thinking.begin(
                    turn, "research", "Why larches drop their needles", "It was open.", about
                )["id"]
            left = [row["step"] for row in thinking.find(name)["next"]]
            thinking.advance(turn, name, done=[{"step": left[0], "found": f"Found {left[0]} in {run[:3]}."}])
            if finish:
                while left := [row["step"] for row in thinking.find(name)["next"]]:
                    thinking.advance(turn, name, done=[{"step": left[0], "found": "Worked through."}])
                thinking.advance(
                    turn,
                    name,
                    finish={"account": "The cold is a sign and not the cause.", "remains": "Nothing."},
                )
            return Ended("claude", said="Thought.", tokens=700, model="claude-one")

        return go

    return way


def test_she_thinks_by_herself_only_as_often_as_she_may(at_work):
    from abigail import cognition

    mind, _, made, clock = at_work
    wonders(mind)
    task = made(thinks(finish=False)(mind), thinks()(mind))
    host = task.session
    settle(task)
    assert not host.asked  # none are allowed at first
    worker.configure(mind, think_a_day=1)
    settle(task)
    assert len(host.asked) == 1
    (row,) = cognition.Cognition(mind).listing()
    assert cognition.Cognition(mind).find(row["id"])["worked_on_by"] == [
        "Claude Code, claude-one"
    ]  # it said so only when it ended
    assert (
        row["state"] == "under way" and len(cognition.Cognition(mind).find(row["id"])["found"]) == 1
    )  # it was cut off after one step, and that step is kept
    clock.now += 86_401
    settle(task)
    assert (
        "Go on with the undertaking" in host.asked[1][1]
        and cognition.Cognition(mind).listing()[0]["state"] == "finished"
    )
    clock.now += 86_401
    settle(task)
    assert len(host.asked) == 2  # it is settled, and nothing brings it up again


def test_without_a_limit_she_goes_on_until_nothing_is_open(at_work):
    from abigail import cognition

    mind, _, made, clock = at_work
    for number in range(70):  # more than are shown at once, and more than the newest sixty
        retention.retain(
            mind,
            f"Does larch number {number} drop its needles because of the cold?",
            "question",
            "self",
            WHY,
            turn=say(mind, "Hm."),
        )
    task = made(think_a_day=None, sessions_a_day=None)
    task.session.then = [Ended("claude", said="It came to nothing.", tokens=1)] * 100
    settle(task, rounds=400)
    assert (
        len(task.session.asked) == 70 and len(cognition.Cognition(mind).pending(500)) == 70
    )  # each was tried once, and none again as it stands
    settle(task)
    assert len(task.session.asked) == 70


def test_a_matter_that_got_nowhere_waits_for_something_to_change(at_work):
    from abigail import controls

    mind, _, made, clock = at_work
    asked = wonders(mind)
    task = made("failed", "failed")
    host = task.session
    worker.configure(mind, think_a_day=5)
    settle(task)
    assert len(host.asked) == 1
    clock.now += 86_401
    settle(task)
    assert len(host.asked) == 1
    controls.correct(mind, asked, "Do larches drop their needles because the days grow short?")
    settle(task)
    assert len(host.asked) == 2


def test_thinking_needs_no_folder_and_can_be_asked_for(pair, monkeypatch):  # noqa: F811
    from abigail import semantics_cli

    mind, _ = pair
    exchange.disconnect(mind, "research")
    monkeypatch.setattr(hosts, "find", lambda name, path=None: f"/bin/{name}")
    wonders(mind)
    worker.configure(mind, on=True, host="claude", think_a_day=1)
    host = Host(mind, thinks()(mind))
    done = worker.think(mind, session=host)
    assert done["why"] is None and done["changes"][1] > done["changes"][0]
    assert worker.think(mind, session=host)["status"] == "nothing to think about"
    assert semantics_cli.export(mind)["undertakings"][0]["end"]["account"].startswith("The cold is a sign")


# --- which host, and when nothing is waiting --------------------------------------------------------------


def test_nothing_waiting_asks_no_host(at_work, capsys):
    mind, _, made, _ = at_work
    one = made()
    settle(one)
    assert not one.session.asked and worker.status(mind)["quiet"] == "nothing to do"
    assert "Nothing is waiting. That is not a fault in a host." in run(capsys, "exchange", "automatic")


def test_the_allowance_is_not_a_fault_in_a_host(at_work, monkeypatch):
    mind, place, made, clock = at_work
    monkeypatch.setattr(worker.time, "time", clock)
    one = made(sessions_a_day=1)
    put(place, talk())
    put(place, talk("chat-2"), "b.json")
    settle(one)
    assert len(one.session.asked) == 1 and worker.status(mind)["quiet"] == "limit"


def test_a_host_without_a_session_of_its_own_is_skipped(at_work):
    mind, place, made, _ = at_work
    put(place, talk())
    one = made("read", host="grok", fallback=["claude"])
    settle(one)
    assert [host for host, *_ in one.session.asked] == ["claude"]
    said = receipt(place)["taken_in_by"]
    assert said["host"] == "Claude Code" and said["instead_of"] == "Grok" and "alone" in said["because"]
    assert "grok" not in one.journal.read()["hosts"]


def test_turning_on_does_not_pick_a_host_that_has_no_session(pair, monkeypatch):  # noqa: F811
    mind, _ = pair
    monkeypatch.setattr(hosts, "find", lambda name, path=None: "/bin/grok" if name == "grok" else None)
    with pytest.raises(ValueError, match="Neither Claude Code nor Codex"):
        worker.configure(mind, on=True)
    monkeypatch.setattr(
        hosts, "find", lambda name, path=None: f"/bin/{name}" if name in ("claude", "grok") else None
    )
    worker.configure(mind, on=True)
    assert worker.settings(mind)["host"] == "claude"


def test_the_preferred_host_is_tried_again_after_its_wait(at_work, monkeypatch):
    mind, place, made, clock = at_work
    monkeypatch.setattr(worker.time, "time", clock)
    put(place, talk())
    one = made("limit", "read", fallback=["codex"])
    settle(one)
    assert [host for host, *_ in one.session.asked] == ["claude", "codex"] and receipt(place)[
        "status"
    ] == "processed"
    clock.now += 1800
    put(place, talk("chat-2"), "b.json")
    one.session.then = ["read"]
    settle(one)
    hosts_used = [host for host, *_ in one.session.asked]
    assert hosts_used[-1] == "claude" and hosts_used.count("claude") == 2
    second = next(row["key"] for row in exchange.conversations(mind) if row["id"] == "chat-2")
    assert second in one.session.asked[-1][1] and receipt(place, "chat-2")["status"] == "processed"


def test_a_host_that_stalls_is_followed_from_the_remaining_parts(at_work):
    mind, place, made, _ = at_work
    long = [
        {"id": str(number), "by": "p", "kind": "transcript", "text": f"Plank {number} is {'sound ' * 400}"}
        for number in range(6)
    ]
    put(place, talk("long", long))
    read = []

    def part_only(ask, run):
        part = exchange.next_part(mind, conversation=ask.split("'")[1], run=run)
        read.extend(row["id"] for row in part["contributions"])
        exchange.next_part(mind, done=part["turn"], run=run)
        return "stalled"

    def rest(ask, run):
        part = exchange.next_part(mind, conversation=ask.split("'")[1], run=run)
        while part["status"] == "read this":
            read.extend(row["id"] for row in part["contributions"])
            part = exchange.next_part(mind, done=part["turn"], run=run)
        return Ended("codex", tokens=1)

    one = made(part_only, rest, fallback=["codex"])
    settle(one)
    assert read == [str(number) for number in range(6)] and receipt(place, "long")["status"] == "processed"
    assert [host for host, *_ in one.session.asked] == ["claude", "codex"]
    assert (
        unattended.went_quiet(False, 10_000, 10) is False and unattended.went_quiet(True, 30, None) is False
    )
    assert unattended.went_quiet(True, 600, 10) is True and unattended.went_quiet(True, 600, 0) is False


def test_the_hosts_can_be_named_in_order(at_work, capsys):
    mind, *_ = at_work
    run(capsys, "exchange", "automatic", "--hosts", "claude", "--hosts", "codex", "--hosts", "grok")
    chosen = worker.settings(mind)
    assert (chosen["host"], chosen["fallback"]) == ("claude", ["codex", "grok"])
    assert "Claude Code, or else Codex or Grok" in run(capsys, "exchange", "automatic")


def test_a_session_that_had_spoken_and_then_stops_is_stalled_and_silence_is_not(stand_in, monkeypatch):
    mind, _ = stand_in
    monkeypatch.setenv("STAND_IN", "hang")
    assert (
        unattended.session(mind, "claude", "Read 'x'.", "r", minutes=0.05, stall_minutes=0.02).why == "time"
    )
    monkeypatch.setenv("STAND_IN", "mutter")
    began = time.monotonic()
    assert (
        unattended.session(mind, "claude", "Read 'x'.", "r", minutes=2, stall_minutes=0.05).why == "stalled"
    )
    assert time.monotonic() - began < 30
    monkeypatch.setenv("STAND_IN", "hang")
    path = mind.log / "records.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("", encoding="utf-8")

    def write_later():
        time.sleep(0.4)
        path.write_text("kept\n", encoding="utf-8")

    threading.Thread(target=write_later, daemon=True).start()
    assert (
        unattended.session(mind, "claude", "Read 'x'.", "r", minutes=2, stall_minutes=0.05).why == "stalled"
    )


@with_tasks
def test_work_that_moved_is_not_begun_again(at_work):
    mind, place, made, _ = at_work
    put(place, talk())
    tasked = []

    def takes_on(ask, run):
        part = exchange.next_part(mind, conversation=ask.split("'")[1], run=run)
        key = retention.retain(mind, LARCH, "experience", "speaker", WHY, turn=part["turn"], quote=LARCH)[
            "reference"
        ][1]
        tasked.append(
            suggest(
                tasks.open_tasks(mind),
                "Compare what is held about larch and oak",
                whom=["abigail"],
                turn=part["turn"],
                evidence=[key],
            )["task"]
        )
        exchange.next_part(mind, done=part["turn"], run=run)
        return Ended("claude", tokens=1)

    def moved(ask, run):
        turn = ask.split("Pass turn '")[1].split("'")[0]
        key = next(iter(held(mind)))
        tasks.open_tasks(mind).change(
            tasked[0], "done", "Compared part of it.", turn=turn, found="Oak is not larch.", evidence=[key]
        )
        return "limit"

    one = made(takes_on)
    settle(one)
    one.session.then = [moved, "read"]
    worker.configure(mind, own_work_a_day=2, fallback=["codex"])
    settle(one)
    assert sum(tasked[0] in ask for _, ask, _ in one.session.asked) == 1
    assert tasked[0] in one.journal.read()["work"]


@with_tasks
def test_work_that_did_not_move_is_taken_up_by_the_next_host(at_work):
    mind, place, made, _ = at_work
    put(place, talk())
    tasked = []

    def takes_on(ask, run):
        part = exchange.next_part(mind, conversation=ask.split("'")[1], run=run)
        key = retention.retain(mind, LARCH, "experience", "speaker", WHY, turn=part["turn"], quote=LARCH)[
            "reference"
        ][1]
        tasked.append(
            suggest(
                tasks.open_tasks(mind),
                "Compare what is held about larch and oak",
                whom=["abigail"],
                turn=part["turn"],
                evidence=[key],
            )["task"]
        )
        exchange.next_part(mind, done=part["turn"], run=run)
        return Ended("claude", tokens=1)

    def does_it(ask, run):
        assert tasked[0] in ask
        return Ended("codex", tokens=1)

    one = made(takes_on)
    settle(one)
    one.session.then = ["limit", does_it]
    worker.configure(mind, own_work_a_day=2, fallback=["codex"])
    settle(one)
    assert [host for host, ask, _ in one.session.asked if tasked[0] in ask] == ["claude", "codex"]


def test_what_was_passed_over_goes_next_and_a_kind_that_is_not_ready_is_not_owed_a_turn():
    work = {"kind": "work", "id": "task-1", "bearing": True}
    arrived = {"kind": "read", "id": "2026-01-01T00:00:00Z c-1", "bearing": False}
    assert selection.pick([arrived, work], {}) is work
    passed = selection.noted({}, {"read", "work"}, "work")
    assert passed == {"answer": 0, "read": 1, "work": 0, "think": 0}
    assert selection.pick([arrived, work], passed) is arrived
    assert selection.noted(passed, {"work"}, "work")["read"] == 0


def test_incoming_conversations_do_not_keep_her_own_thinking_waiting(at_work, monkeypatch):
    from abigail import cognition

    mind, place, made, _clock = at_work
    item = {
        "do": "begin",
        "process": "research",
        "matter": "Why the keel is elm",
        "about": ["u-missing"],
        "because": "It was asked, and nobody has looked into it.",
    }
    monkeypatch.setattr(cognition.Cognition, "pending", lambda self, limit=12: [item])
    put(
        place,
        talk(
            relations=[
                {"relation": "responds_to", "exchange": "earlier", "note": "It answers the earlier one."}
            ]
        ),
    )
    exchange.take_in(mind)
    one = made(think_a_day=2)
    chosen = worker.settings(mind)
    assert one.next(chosen)[0] == "read" and one.journal.read()["passed"]["think"] == 1
    assert exchange.conversations(mind)[0]["status"] == "imported"
    assert one.next(chosen)[0] == "think"


@with_tasks
def test_a_pertinent_task_goes_before_a_conversation_that_does_not_bear(at_work):
    mind, place, made, _clock = at_work
    put(place, talk())

    def takes_on(ask, run):
        part = exchange.next_part(mind, conversation=ask.split("'")[1], run=run)
        key = retention.retain(mind, LARCH, "experience", "speaker", WHY, turn=part["turn"], quote=LARCH)[
            "reference"
        ][1]
        suggest(
            tasks.open_tasks(mind),
            "Compare what is held about larch and oak",
            whom=["abigail"],
            turn=part["turn"],
            evidence=[key],
        )
        exchange.next_part(mind, done=part["turn"], run=run)
        return Ended("claude", tokens=1)

    one = made(takes_on)
    settle(one)
    worker.configure(mind, own_work_a_day=1)
    put(
        place,
        talk("chat-2", [{"id": "1", "by": "p", "kind": "transcript", "text": "The paint is grey."}]),
        "b.json",
    )
    exchange.take_in(mind)
    assert one.next(worker.settings(mind))[0] == "work"


@with_tasks
def test_undertaking_a_task_does_not_by_itself_put_it_ahead_of_a_conversation(at_work):
    mind, place, made, _clock = at_work
    put(place, talk())

    def takes_on(ask, run):
        part = exchange.next_part(mind, conversation=ask.split("'")[1], run=run)
        key = retention.retain(
            mind,
            LARCH,
            "experience",
            "speaker",
            {"intentionality": "She wants the boat afloat."},
            turn=part["turn"],
            quote=LARCH,
        )["reference"][1]
        suggest(
            tasks.open_tasks(mind),
            "Compare what is held about larch and oak",
            whom=["abigail"],
            turn=part["turn"],
            evidence=[key],
        )
        exchange.next_part(mind, done=part["turn"], run=run)
        return Ended("claude", tokens=1)

    one = made(takes_on)
    settle(one)
    worker.configure(mind, own_work_a_day=1)
    put(
        place,
        talk(
            "chat-2",
            [{"id": "1", "by": "p", "kind": "transcript", "text": "The paint is grey."}],
            relations=[{"relation": "responds_to", "exchange": "chat-1"}],
        ),
        "b.json",
    )
    exchange.take_in(mind)
    assert one.next(worker.settings(mind))[0] == "read"


@with_tasks
def test_a_task_that_only_waits_is_not_taken_ahead_of_a_conversation(at_work):
    mind, place, made, _clock = at_work
    put(place, talk())

    def takes_on(ask, run):
        part = exchange.next_part(mind, conversation=ask.split("'")[1], run=run)
        key = retention.retain(mind, LARCH, "experience", "speaker", WHY, turn=part["turn"], quote=LARCH)[
            "reference"
        ][1]
        question = retention.retain(
            mind, "Is the timber ordered?", "question", "self", WHY, turn=part["turn"]
        )["reference"][1]
        made_task = suggest(
            tasks.open_tasks(mind),
            "Order the timber",
            whom=["abigail"],
            turn=part["turn"],
            evidence=[key],
            awaits=question,
        )
        assert made_task["standing"] == "waiting"
        exchange.next_part(mind, done=part["turn"], run=run)
        return Ended("claude", tokens=1)

    one = made(takes_on)
    settle(one)
    worker.configure(mind, own_work_a_day=1)
    put(
        place,
        talk("chat-2", [{"id": "1", "by": "p", "kind": "transcript", "text": "The paint is grey."}]),
        "b.json",
    )
    exchange.take_in(mind)
    assert one.next(worker.settings(mind))[0] == "read"


def test_a_successful_session_leaves_a_finding_where_it_can_be_read(at_work):
    mind, place, made, clock = at_work
    put(place, talk())

    def finds(ask, run):
        part = exchange.next_part(mind, conversation=ask.split("'")[1], run=run)
        key = retention.retain(mind, LARCH, "experience", "speaker", WHY, turn=part["turn"], quote=LARCH)[
            "reference"
        ][1]
        retention.retain(
            mind, "The stern is where it fails.", "inference", "self", WHY, turn=part["turn"], grounds=[key]
        )
        exchange.next_part(mind, done=part["turn"], run=run)
        return Ended("claude", said="Done.", tokens=10)

    one = made("failed", finds, answer=False)
    for _ in range(5):
        if any(row["why"] == "failed" for row in one.journal.read()["runs"]):
            break
        one.step()
    assert any(row["why"] == "failed" for row in one.journal.read()["runs"])
    assert not (place / "Outbox" / "developments").exists()
    clock.now = one.wake
    settle(one)
    body = json.loads(
        next((place / "Outbox" / "developments").glob("u-*-r1.json")).read_text(encoding="utf-8")
    )
    assert (
        body["statement"] == "The stern is where it fails."
        and body["conversations"][0]["id"] == "chat-1"
        and body["finding"] is True
    )
