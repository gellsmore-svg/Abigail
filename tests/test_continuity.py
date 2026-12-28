"""What can be carried from one conversation to another, and what is not evidence.

No model is asked. A file in the exchange folder is how a participant finds a development. Real suppliers throughout.
"""

import json
import time

from test_exchange import LARCH, LEAK, WHY, pair, put, talk  # noqa: F401
from test_minds import home, pytestmark  # noqa: F401
from test_tasks import say

from abigail import continuity, exchange, retention, unattended


def _key(mind, identity):
    return next(row["key"] for row in exchange.conversations(mind) if row["id"] == identity)


def _at(monkeypatch, when):
    real = time.gmtime
    monkeypatch.setattr(
        time, "gmtime", lambda ts=None, _real=real, _when=when: _real(_when if ts is None else ts)
    )


def test_a_participant_can_find_a_finding_from_an_earlier_conversation(pair, monkeypatch):  # noqa: F811
    mind, place = pair

    def refuse(*_args, **_kwargs):
        raise AssertionError("publication asked a model")

    monkeypatch.setattr(unattended, "session", refuse)
    put(place, talk())
    exchange.take_in(mind)
    part = exchange.next_part(mind, conversation=_key(mind, "chat-1"))
    experience = retention.retain(mind, LARCH, "experience", "speaker", WHY, turn=part["turn"], quote=LARCH)[
        "reference"
    ][1]
    other = retention.retain(mind, LEAK, "experience", "speaker", WHY, turn=part["turn"], quote=LEAK)[
        "reference"
    ][1]
    finding = retention.retain(
        mind,
        "The stern is where it fails.",
        "inference",
        "self",
        WHY,
        turn=part["turn"],
        grounds=[experience],
        relates=[{"key": other, "relation": "supports"}],
    )
    finding_key = finding["reference"][1]
    rests = retention.retain(
        mind,
        "The paint choice rests on where it fails.",
        "inference",
        "self",
        WHY,
        turn=part["turn"],
        grounds=[finding_key],
    )["reference"][1]
    linked = continuity.connections(mind, finding_key)
    assert experience in linked["dependencies"] and other not in linked["dependencies"]
    assert any(
        row["relation"] == "supports" and row["key"] == other for row in linked["unexpected"]["linked"]
    )
    assert other in linked["unexpected"]["alongside"] and rests in linked["unexpected"]["resting_on_this"]
    assert "shared subject" in linked["note"]
    exchange.next_part(mind, done=part["turn"], conversation=_key(mind, "chat-1"))

    put(
        place,
        talk("chat-2", [{"id": "1", "by": "p", "kind": "transcript", "text": "The iron is sound."}]),
        "b.json",
    )
    exchange.take_in(mind)
    second = exchange.next_part(mind, conversation=_key(mind, "chat-2"))
    revised = retention.retain(
        mind,
        "The wood is where it fails.",
        "inference",
        "self",
        WHY,
        turn=second["turn"],
        grounds=[experience],
        supersedes=finding_key,
    )
    assert revised["status"] == "corrected"
    exchange.next_part(mind, done=second["turn"], conversation=_key(mind, "chat-2"))

    secret = "The spare key is under the stone by the shed."
    put(
        place,
        talk(
            "chat-secret",
            [{"id": "1", "by": "p", "kind": "transcript", "text": secret}],
            boundaries={"may_leave_this_mind": False},
        ),
        "s.json",
    )
    exchange.take_in(mind)
    hidden = exchange.next_part(mind, conversation=_key(mind, "chat-secret"))
    quoted = retention.retain(mind, secret, "experience", "speaker", WHY, turn=hidden["turn"], quote=secret)[
        "reference"
    ][1]
    retention.retain(
        mind,
        "The spare key stays where it was put.",
        "inference",
        "self",
        WHY,
        turn=hidden["turn"],
        grounds=[quoted],
    )

    written = continuity.publish_new(mind)
    folder = place / "Outbox" / "developments"
    texts = {path.name: path.read_text(encoding="utf-8") for path in folder.glob("*.json")}
    joined = "\n".join(texts.values())
    assert "spare key" not in joined and "stone" not in joined
    assert f"{finding_key}@1" in written and f"{finding_key}@2" in written
    developed = json.loads(texts[f"{finding_key}-r2.json"])
    assert developed["format"] == "abigail.development/1" and developed["provenance"] == "record"
    assert {row["id"] for row in developed["conversations"]} == {"chat-1", "chat-2"}
    assert (
        developed["statement"] == "The wood is where it fails."
        and developed["earlier"] == "The stern is where it fails."
    )
    first = json.loads(texts[f"{finding_key}-r1.json"])
    assert {row["id"] for row in first["conversations"]} == {"chat-1"}
    index = json.loads(texts["developments.json"])
    assert (
        f"{finding_key}@2" in {row["id"] for row in index["developments"]}
        and "not a summary" in index["note"]
    )
    recent = json.loads((folder / "recent.json").read_text(encoding="utf-8"))
    assert "generated" not in recent and recent["window_days"] == 7

    identity = f"{finding_key}@2"
    stood = continuity.states(mind, identity)
    assert (
        stood["published"] is True
        and stood["delivered"] == ["research"]
        and stood["inspected"] == []
        and stood["integrated"] == []
    )
    put(
        place,
        talk(
            "chat-3",
            [
                {
                    "id": "1",
                    "by": "p",
                    "kind": "transcript",
                    "text": "I read what you found.",
                    "refs": [identity],
                }
            ],
        ),
        "c.json",
    )
    exchange.take_in(mind)
    inspected = continuity.states(mind, identity)
    assert inspected["inspected"][0]["conversation"] == "chat-3" and inspected["integrated"] == []

    _at(monkeypatch, time.time() + 3600)
    turn = say(mind, "Depending on it is not the same as taking it up.")
    retention.retain(
        mind,
        "Any repair depends on where it fails.",
        "inference",
        "self",
        WHY,
        turn=turn,
        grounds=[experience],
        relates=[{"key": finding_key, "relation": "depends_on"}],
    )
    assert continuity.states(mind, identity)["integrated"] == []
    retention.retain(
        mind,
        "The repair takes up the finding about where it fails.",
        "inference",
        "self",
        WHY,
        turn=turn,
        grounds=[experience],
        relates=[{"key": finding_key, "relation": "answers"}],
    )
    taken = continuity.states(mind, identity)["integrated"]
    assert taken and "answers" in taken[0]["by"]

    kept = (folder / f"{finding_key}-r2.json").read_bytes()
    (folder / f"{finding_key}-r2.json").write_bytes(kept + b"\n")
    recent_bytes = (folder / "recent.json").read_bytes()
    assert continuity.publish_new(mind) == []
    assert (folder / f"{finding_key}-r2.json").read_bytes() == kept + b"\n"
    assert (folder / "recent.json").read_bytes() == recent_bytes


def test_changes_since_the_last_conversation_include_older_ones_that_bear(pair, monkeypatch):  # noqa: F811
    mind, place = pair
    moment = time.time()
    put(place, talk())
    exchange.take_in(mind)
    part = exchange.next_part(mind, conversation=_key(mind, "chat-1"))
    _at(monkeypatch, moment - 40 * 86400)
    experience = retention.retain(mind, LARCH, "experience", "speaker", WHY, turn=part["turn"], quote=LARCH)[
        "reference"
    ][1]
    retention.retain(
        mind,
        "The stern is where it fails.",
        "inference",
        "self",
        WHY,
        turn=part["turn"],
        grounds=[experience],
    )
    _at(monkeypatch, moment)
    exchange.next_part(mind, done=part["turn"], conversation=_key(mind, "chat-1"))
    _at(monkeypatch, moment + 30)
    kept = retention.retain(
        mind,
        "Do we buy the timber this week?",
        "question",
        "self",
        WHY,
        turn=say(mind, "Do we buy the timber this week?"),
    )
    assert "reference" in kept, kept
    found = continuity.since(mind, "Hana", now=moment + 60)
    assert found["identified"] and found["developments_from"] == "the mind's records"
    assert any(row["statement"] == "Do we buy the timber this week?" for row in found["since"])
    assert any(row["statement"] == "The stern is where it fails." for row in found["older_pertinent"])
    assert "not evidence" in found["coverage"] and "still kept" in found["coverage"]
    text = continuity.written_since(found)
    assert "Older changes" in text and "The stern is where it fails." in text
    assert continuity.since(mind, "nobody-else")["identified"] is False


def test_an_expectation_is_not_evidence_and_a_timeout_supplies_none(pair):  # noqa: F811
    mind, _place = pair
    row = continuity.anticipate(
        mind,
        question="Will Omar measure the planks?",
        contributor="Omar",
        content="The length of the old planks.",
        scope="The hull",
        dependents=["u-none"],
        suffice="A measurement.",
        review_after="2020-01-01T00:00:00Z",
    )
    assert row["id"].startswith("x-") and continuity.is_evidence(row) is False and row["is_evidence"] is False
    found = continuity.fulfil(mind, row["id"], "about forty inches", provenance="record")
    assert found["status"] == "candidate" and continuity.is_evidence(found) is False
    partial = continuity.fulfil(mind, row["id"], "somewhere near forty", partial=True, provenance="record")
    assert partial["status"] == "partial" and continuity.is_evidence(partial) is False
    reviewed = continuity.timed_out(mind, row["id"])
    assert (
        reviewed["status"] == "review"
        and reviewed["evidence_against"] is False
        and continuity.is_evidence(reviewed) is False
    )
    assert all(
        item["is_evidence"] is False and continuity.is_evidence(item) is False
        for item in continuity.expectations(mind)
    )
