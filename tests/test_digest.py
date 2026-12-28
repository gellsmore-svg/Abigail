"""Looks over what a mind did, and where one conversation goes on. Nothing here is removed. Real suppliers throughout."""

import json
import time

import pytest
from test_exchange import WHY, pair, put, talk  # noqa: F401
from test_minds import home, pytestmark, run  # noqa: F401
from test_tasks import say

from abigail import digest, exchange, retention, unattended, view, worker

DAY = 86400
NOW = 1_800_000_000.0


def _ran(mind, *rows):
    with worker.Journal(mind).changing() as held:
        held["runs"] = list(rows)


def _row(age, kind, tokens, said=""):
    return {
        "id": kind + str(age),
        "at": NOW - age * DAY,
        "kind": kind,
        "key": "c-1",
        "host": "claude",
        "tokens": tokens,
        "why": None,
        "said": said,
    }


def test_the_usual_look_is_seven_days_and_older_work_stays(pair):  # noqa: F811
    mind, _ = pair
    _ran(
        mind,
        _row(2, "read", 10, "secret words"),
        _row(10, "think", 3),
        _row(20, "work", 5),
        _row(100, "read", 7),
    )
    found = digest.activity(mind, now=NOW)
    assert (
        found["days"] == 7 and found["usual"] and found["in_view"] and not found["clipped"] and found["kept"]
    )
    assert (
        found["sessions"]["read"] == 1
        and found["sessions"]["think"] == 0
        and found["sessions"]["work"] == 0
        and found["sessions"]["tokens"] == 10
    )
    assert "secret words" not in json.dumps(found) and "still kept" in found["note"]
    earlier = digest.preceding(mind, now=NOW)
    assert (
        earlier["sessions"]["think"] == 1
        and earlier["sessions"]["read"] == 0
        and earlier["sessions"]["work"] == 0
    )
    wide = digest.activity(mind, days=30, now=NOW)
    assert (
        wide["sessions"]["read"],
        wide["sessions"]["think"],
        wide["sessions"]["work"],
        wide["sessions"]["tokens"],
    ) == (1, 1, 1, 18)
    old = digest.activity(mind, days=7, ending=NOW - 98 * DAY, now=NOW)
    assert (
        old["in_view"] is False
        and old["kept"] is True
        and old["sessions"] is None
        and "still kept" in old["note"]
    )
    seen = digest.activity(mind, days=7, ending=NOW - 98 * DAY, beyond=True, now=NOW)
    assert seen["in_view"] and seen["sessions"]["read"] == 1 and seen["sessions"]["tokens"] == 7
    clipped = digest.activity(mind, days=90, now=NOW)
    assert (
        clipped["clipped"]
        and clipped["kept"]
        and "still kept" in clipped["note"]
        and clipped["sessions"]["work"] == 1
        and clipped["sessions"]["read"] == 1
    )
    assert len(worker.Journal(mind).read()["runs"]) == 4  # a look removes nothing
    worker.configure(mind, digest_days=30, horizon_weeks=20, stall_minutes=0)
    assert digest.activity(mind, now=NOW)["sessions"]["work"] == 1
    with pytest.raises(ValueError):
        worker.configure(mind, horizon_weeks=0)


def test_a_conversation_is_continued_from_its_latest_revision(pair, capsys):  # noqa: F811
    mind, place = pair
    put(place, talk())
    exchange.take_in(mind)
    found = digest.continuation(mind, conversation="chat-1")
    assert (
        found["identified"]
        and found["revision"] == 1
        and found["earlier_kept"]
        and "Earlier revisions are kept" in found["why"]
    )
    assert "Revision 1" in run(capsys, "--mind", "research", "exchange", "digest", "--conversation", "chat-1")
    assert digest.continuation(mind, conversation="no-such")["identified"] is False


def test_a_participant_is_one_person_only(pair):  # noqa: F811
    mind, place = pair
    put(place, talk())
    exchange.take_in(mind)
    by_id = digest.continuation(mind, participant="p")
    by_name = digest.continuation(mind, participant="hana")
    assert by_id["identified"] and by_id["who"] == {"platform": "ChatGPT", "id": "p", "name": "Hana"}
    assert by_name["identified"] and by_name["current"]["revision"] == 1
    put(
        place,
        talk(
            "chat-2",
            [{"id": "1", "by": "q", "kind": "transcript", "text": "The keel is elm."}],
            participants=[
                {"id": "q", "name": "Omar", "role": "human"},
                {"id": "a", "name": "ChatGPT", "role": "assistant"},
            ],
        ),
        "b.json",
    )
    exchange.take_in(mind)
    assert digest.continuation(mind, participant="Omar")["identified"] is False
    assert "not treated as the same person" in digest.continuation(mind, participant="Omar")["why"]
    assert digest.continuation(mind, participant="Omar on ChatGPT")["identified"] is False  # both are there
    assert (
        digest.continuation(mind, participant="p")["identified"]
        and digest.continuation(mind, participant="q")["identified"]
    )


def test_what_changed_since_someone_was_last_taken_in_names_that_person(pair, capsys):  # noqa: F811
    mind, place = pair
    put(place, talk())
    exchange.take_in(mind)
    text = run(capsys, "--mind", "research", "exchange", "digest", "--since", "Hana")
    assert "Hana" in text and "p" in text and "not evidence" in text
    assert "not treated as the same person" in run(
        capsys, "--mind", "research", "exchange", "digest", "--since", "nobody-else"
    )


def test_an_application_is_one_platform_and_channel(pair):  # noqa: F811
    mind, place = pair
    put(place, talk())
    exchange.take_in(mind)
    one = digest.continuation(mind, application="ChatGPT")
    assert (
        one["identified"]
        and one["channel"] == "mobile voice"
        and one["current"]["id"] == "chat-1"
        and one["also"] == []
    )
    put(place, talk("chat-2"), "b.json")
    exchange.take_in(mind)
    both = digest.continuation(mind, application="chatgpt")
    assert (
        both["identified"]
        and both["current"]["id"] == "chat-2"
        and both["also"][0]["id"] == "chat-1"
        and both["also"][0]["revision"] == 1
    )
    put(
        place,
        talk(
            "chat-3",
            [{"id": "1", "by": "p", "kind": "transcript", "text": "Written down."}],
            source={"platform": "ChatGPT", "channel": "web"},
        ),
        "c.json",
    )
    exchange.take_in(mind)
    assert digest.continuation(mind, application="ChatGPT")["identified"] is False
    assert "more than one channel" in digest.continuation(mind, application="ChatGPT")["why"]
    voice = digest.continuation(mind, application="ChatGPT/mobile voice")
    assert (
        voice["identified"]
        and voice["current"]["id"] == "chat-2"
        and {row["id"] for row in voice["also"]} == {"chat-1"}
    )
    assert digest.continuation(mind, application="ChatGPT/web")["current"]["id"] == "chat-3"


def test_what_came_of_the_work_stays_when_the_journal_does_not(pair, monkeypatch):  # noqa: F811
    """A revision is still found after the journal has kept only its last 2,000 runs. Asking for the look calls no model."""
    mind, _ = pair

    def refuse(*_args, **_kwargs):
        raise AssertionError("a look asked a model")

    monkeypatch.setattr(unattended, "session", refuse)
    turn = say(mind, "The stern fails where the planks meet.")
    experience = retention.retain(
        mind,
        "The stern fails where the planks meet.",
        "experience",
        "speaker",
        WHY,
        turn=turn,
        quote="The stern fails where the planks meet.",
    )["reference"][1]
    kept = retention.retain(
        mind, "The iron is what lets the water in.", "inference", "self", WHY, turn=turn, grounds=[experience]
    )
    later = say(mind, "The wood is what lets the water in.")
    retention.retain(
        mind,
        "The wood is what lets the water in.",
        "inference",
        "self",
        WHY,
        turn=later,
        grounds=[experience],
        supersedes=kept["reference"][1],
    )
    now = time.time()
    old = [
        {
            "id": f"old{number}",
            "at": now - 2 * DAY,
            "kind": "read",
            "key": "c-1",
            "host": "claude",
            "tokens": 1,
            "why": None,
            "said": "secret words",
        }
        for number in range(5)
    ]
    recent = [
        {
            "id": f"new{number}",
            "at": now,
            "kind": "read",
            "key": "c-1",
            "host": "claude",
            "tokens": 1,
            "why": None,
        }
        for number in range(worker.KEEP_RUNS)
    ]
    with worker.Journal(mind).changing() as held:
        held["runs"] = old + recent
    assert len(worker.Journal(mind).read()["runs"]) == worker.KEEP_RUNS
    found = digest.developments(mind, now=now + 1)
    said = {row["statement"] for row in found["developments"]}
    assert "The iron is what lets the water in." in said and "The wood is what lets the water in." in said
    revised = next(
        row for row in found["developments"] if row["statement"] == "The wood is what lets the water in."
    )
    assert (
        revised["what"] == "revised"
        and revised["earlier"] == "The iron is what lets the water in."
        and revised["provenance"] == "record"
    )
    assert found["journal_covers_this_look"] is False and found["developments_from"] == "the mind's records"
    look = digest.activity(mind, now=now + 1)
    assert look["sessions"]["read"] == worker.KEEP_RUNS and look["journal_covers_this_look"] is False
    assert {row["statement"] for row in look["came_of"]} >= said
    text = digest.written(look)
    assert (
        "What came of it:" in text
        and "The wood is what lets the water in." in text
        and "secret words" not in text
    )
    assert "last 2000 runs" in text and "mind's records" in text
    assert digest.preceding(mind, now=now + 1)["developments_from"] == "the mind's records"


def test_the_window_can_set_how_far_a_look_reaches(pair):  # noqa: F811
    mind, _ = pair
    seen = view.View(mind)
    assert (
        seen.arrange('{"digest_days": 14, "horizon_weeks": 8, "stall_minutes": 0}')["automatic"]["settings"][
            "digest_days"
        ]
        == 14
    )
    assert worker.settings(mind)["stall_minutes"] == 0 and worker.settings(mind)["horizon_weeks"] == 8
