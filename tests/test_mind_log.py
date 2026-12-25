"""A mind in Tirzah's record log behaves as it did in Tirzah's own store, and survives being moved, cut off or stripped."""

import contextlib
import json
import os
import random
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest

from abigail import attention, controls, retention
from abigail.interactive import ADMIN, MEMORY, READER, LocalMind
from abigail.mind_log import open_log
from abigail.moving import KEPT, move

TIRZAH, KETURAH = (os.environ.get(f"ABIGAIL_M2_{name}_ROOT") for name in ("TIRZAH", "KETURAH"))
needs_suppliers = pytest.mark.skipif(not (TIRZAH and KETURAH), reason="set ABIGAIL_M2_TIRZAH_ROOT and ABIGAIL_M2_KETURAH_ROOT")
WORDS = "tap shed key beans water sowing Hana's plot forty-two naïve STRASSE straße the and compost gate".split()


def attempt(call):
    """What a call returns, or the kind of refusal."""
    try:
        return call()
    except ValueError as error:
        return type(error).__name__


def do(tz, engine, step):
    """Apply one random edit. The random source is seeded per step, so both stores are asked for the same."""
    rng = random.Random(step)
    principal = rng.choice([ADMIN, ADMIN, ADMIN, "reader"])
    scope = rng.choice(["one", "one", "two"])

    def ref(kind):
        found = [ref for page in [attempt(lambda: engine.page_latest(ADMIN, s, kind)) for s in ("one", "two")] for ref in page["refs"]]
        return rng.choice(found) if found else None

    def edit():
        with engine.edit(principal, engine.store.load()["revision"]) as change:
            for _ in range(rng.randint(1, 3)):
                what = rng.choice(["source", "revise", "entity", "assertion", "assertion", "retire", "work", "claim", "done", "break"])
                key = f"k{rng.randint(0, 25)}"
                if what == "source":
                    change.source("s" + key, scope, " ".join(rng.choices(WORDS, k=rng.randint(1, 9))))
                elif what == "revise":
                    held = ref("source")
                    change.source(held.key, scope, " ".join(rng.choices(WORDS, k=4)), prior=held)
                elif what == "entity":
                    change.entity("e" + key, scope, "thing")
                elif what == "assertion":
                    left, right, ground = ref("entity"), ref("entity"), ref("source")
                    text = change._entry(ground)["text"]
                    change.assertion("a" + key, scope, "leans-on", left, right, ((tz.Span(ground, 0, len(text)),),),
                                     prior=attempt(lambda: engine.latest(ADMIN, scope, "assertion", "a" + key))
                                     if rng.random() < .3 else None)
                elif what == "retire":
                    change.retire_assertion(ref("assertion"))
                elif what == "work":
                    change.work("w" + key, scope, {"n": rng.randint(0, 2)}, trigger=ref("source"))
                elif what == "claim":
                    change.claim(ref("work"))
                elif what == "done":
                    change.complete(ref("work"), {"found": rng.random()})
                elif rng.random() < .1:
                    raise ValueError("given up half way")
    return attempt(lambda: _none_missing(edit))


def _none_missing(edit):
    try:
        return edit()
    except AttributeError as error:  # the step chose a record of a kind that does not exist yet
        raise ValueError(str(error)) from error


def ask(tz, engine, step):
    """Questions of every sort, with the same answer expected from both stores."""
    rng = random.Random(-step)
    principal, scope = rng.choice([ADMIN, "reader", "stranger"]), rng.choice(["one", "two", "three"])
    kind = rng.choice(["source", "entity", "assertion", "work", "contract"])
    roots = attempt(lambda: engine.page_latest(ADMIN, "one", rng.choice(["source", "entity", "assertion"])))["refs"]
    root = (rng.choice(roots),) if roots else (tz.Ref("source", "none", 1),)
    return [
        attempt(lambda: engine.page_latest(principal, scope, kind, limit=rng.randint(1, 6), after=rng.choice([None, "ek12", "sk2"]))),
        attempt(lambda: engine.page_latest(ADMIN, scope, "work", status=rng.choice(["pending", "claimed", "done", "odd"]))),
        attempt(lambda: engine.search_sources(principal, scope, " ".join(rng.choices(WORDS, k=3)), limit=rng.randint(1, 5))),
        attempt(lambda: engine.related_many(principal, "one", root, depth=rng.randint(1, 3), limit=rng.randint(1, 9),
                                            direction=rng.choice(["both", "incoming", "outgoing"]),
                                            include_history=rng.random() < .4)),
        attempt(lambda: engine.read_exact(principal, *root, scopes=(scope,), current=True)),
    ]


@pytest.mark.parametrize("seed", range(3))
def test_the_log_answers_exactly_as_the_suppliers_own_store_does(tz, tmp_path, seed):
    ticks = {}

    def clock(name):
        def now():
            from datetime import UTC, datetime, timedelta

            ticks[name] = ticks.get(name, 0) + 1
            return datetime(2026, 12, 25, tzinfo=UTC) + timedelta(seconds=ticks[name])
        return now

    document = tz.open_json(tmp_path / "mind.json", administrator=ADMIN, clock=clock("document"))
    log = open_log(tz, tmp_path / "log", administrator=ADMIN, clock=clock("log"))
    for engine in (document, log):
        with engine.edit(ADMIN, 0) as change:
            for scope in ("one", "two"):
                change.adopt_contract(scope, change.contract(f"c-{scope}", scope, (tz.Rule("leans-on", "thing", "thing"),)))
            change.grant("reader", "one", {"read", "write"})
    done = 0
    for step in range(seed * 1000 + 1, seed * 1000 + 151):
        outcomes = [do(tz, engine, step) for engine in (document, log)]
        assert outcomes[0] == outcomes[1], step
        done += outcomes[0] is None
        asked = [ask(tz, engine, step) for engine in (document, log)]
        assert asked[0] == asked[1], step
    assert done > 40  # enough of the edits took effect to mean something
    assert log.store.whole() == document.store.load()
    assert log.store.check()["index_matches_log"]
    # A mind taken in whole from the document is the same mind, and carries on in the same way.
    moved = open_log(tz, tmp_path / "moved", administrator=ADMIN)
    moved.store.take_over(document.store.load())
    assert moved.store.whole() == document.store.load()
    for step in range(5000, 5040):
        assert ask(tz, moved, step) == ask(tz, document, step)
    with pytest.raises(ValueError, match="already holds"):
        moved.store.take_over(document.store.load())


def test_two_writers_cannot_overwrite_each_other(tz, tmp_path):
    first, second = (open_log(tz, tmp_path / "log", administrator=ADMIN) for _ in range(2))
    with pytest.raises(tz.Conflict), first.edit(ADMIN, 0) as mine:
        mine.source("a", MEMORY, "Mine.")
        with second.edit(ADMIN, 0) as theirs:
            theirs.source("a", MEMORY, "Theirs.")
    assert first.read(ADMIN, first.latest(ADMIN, MEMORY, "source", "a"))["text"] == "Theirs."
    assert len(first.search_sources(ADMIN, MEMORY, "theirs mine")) == 1


def test_a_lost_or_damaged_index_is_built_again(tz, tmp_path):
    engine = open_log(tz, tmp_path / "log", administrator=ADMIN)
    for number in range(5):
        with engine.edit(ADMIN, number) as change:
            change.source(f"a{number}", MEMORY, f"The tap number {number}.")
    before = engine.search_sources(ADMIN, MEMORY, "tap")
    engine.store.close()
    (tmp_path / "log" / "recall.sqlite").write_bytes(b"not a database, and long enough to be read as one" * 9)
    (tmp_path / "log" / "index.sqlite").unlink()
    again = open_log(tz, tmp_path / "log", administrator=ADMIN)
    assert again.search_sources(ADMIN, MEMORY, "tap") == before and len(before) == 5


WRITER = """
import sys
from pathlib import Path
from abigail.mind_log import open_log
from abigail.tirzah_pin import load_consumer
engine = open_log(load_consumer(), Path(sys.argv[1]), administrator="host")
number = engine.store.revision()
while True:
    with engine.edit("host", number) as change:
        change.source(f"a{number}", "memory", f"Tap {number}.")
        change.source(f"b{number}", "memory", f"Gate {number}.")
    number += 1
    print(number, flush=True)
"""


def test_a_writer_that_is_killed_leaves_whole_changes_only(tz, tmp_path):
    for _ in range(4):
        writer = subprocess.Popen([sys.executable, "-c", WRITER, str(tmp_path / "log")], stdout=subprocess.PIPE, text=True)
        seen = 0
        until = time.monotonic() + random.uniform(.3, .8)
        while time.monotonic() < until or not seen:
            seen = int(writer.stdout.readline())
        writer.send_signal(signal.SIGKILL)
        rest = writer.communicate()[0].split()
        engine = open_log(tz, tmp_path / "log", administrator=ADMIN)
        now = engine.store.revision()
        assert now >= int(rest[-1] if rest else seen)  # nothing that was reported as saved is gone
        with engine.store.indexed() as index:
            keys = index.keys("source")
        assert sorted(keys) == sorted([f"{letter}{number}" for letter in "ab" for number in range(now)])
        assert engine.store.check()["index_matches_log"]


# Whole minds.


def old_mind(home):
    """A mind as an earlier version left it: the same records, in one JSON document."""
    mind = LocalMind(home)
    mind.initialise(Path(TIRZAH), Path(KETURAH))
    retention.configure(mind, True, "running a community garden")
    kept = [keep(mind, f"s{number}", text) for number, text in enumerate(
        ["The tap by the shed is off.", "The skip comes at eight.", "The gate sticks in the rain."])]
    turn = hear(mind, "s9", "So nobody can water.")
    retention.retain(mind, "Watering has to wait for the tap.", "inference", "self", {"consequentiality": "Plan."},
                     turn=turn, grounds=[kept[0]], relates=[{"key": kept[0], "relation": "depends_on"}])
    controls.correct(mind, kept[1], "The skip comes at nine.")
    controls.withdraw(mind, kept[2])
    return mind, kept


def hear(mind, session, text):
    mind.event({"hook_event_name": "UserPromptSubmit", "session_id": session, "turn_id": session, "prompt": text})
    return next(row["handle"] for row in (json.loads(path.read_text()) for path in (mind.home / "turns").glob("*.json"))
                if row["session"] == session)


def keep(mind, session, text):
    return retention.retain(mind, text, "experience", "speaker", {"consequentiality": "Affects the garden."},
                            turn=hear(mind, session, text), quote=text)["reference"][1]


def put_back(mind, tz):
    """Undo the move, to stand for a mind that was never moved."""
    engine = mind.open()[1]
    state = engine.store.whole()
    engine.store.close()
    mind._engines.clear()
    mind.document.write_text(json.dumps(state))
    for path in mind.log.iterdir():
        path.unlink()
    mind.log.rmdir()
    return state


@needs_suppliers
def test_an_earlier_mind_is_moved_whole_and_the_earlier_file_is_kept(tz, tmp_path, monkeypatch):
    monkeypatch.setenv("ABIGAIL_PARTICIPANT", "Hana")
    mind, kept = old_mind(tmp_path / "mind")
    shown = {key: controls.show(mind, key) for key in kept}
    recalled = mind.recall("tap shed skip gate water")
    state = put_back(mind, tz)
    before = mind.document.read_bytes()
    with pytest.raises(ValueError, match="abigail setup"):
        mind.open()
    moved = mind.upgrade_suppliers(Path(TIRZAH), Path(KETURAH))
    assert moved["revision"] == state["revision"] and moved["held"]["source"]["records"] == len(state["entries"]["source"])
    assert (mind.home / KEPT).read_bytes() == before
    assert mind.open()[1].store.whole() == state
    assert {key: controls.show(mind, key) for key in kept} == shown and mind.recall("tap shed skip gate water") == recalled
    assert mind.upgrade_suppliers(Path(TIRZAH), Path(KETURAH)) is None  # once is enough
    with pytest.raises(ValueError, match="Unrecognised"):  # an earlier version refuses it, and does not start afresh
        tz.open_json(mind.document, administrator=ADMIN).revision(ADMIN, MEMORY)
    assert keep(mind, "after", "The pump is mended.")


@needs_suppliers
@pytest.mark.parametrize("stop", ["rename", "link", "atomic"])
def test_a_move_that_stops_part_way_can_be_run_again(tz, tmp_path, monkeypatch, stop):
    monkeypatch.setenv("ABIGAIL_PARTICIPANT", "Hana")
    mind, _ = old_mind(tmp_path / "mind")
    state = put_back(mind, tz)

    def fail(*_, **__):
        raise RuntimeError("stopped")

    with monkeypatch.context() as patched:
        patched.setattr("abigail.interactive.atomic" if stop == "atomic" else f"os.{stop}", fail)
        with contextlib.suppress(RuntimeError):
            move(mind, tz)
            raise AssertionError("it did not stop")
    assert json.loads(mind.document.read_text()) == state  # the earlier mind is untouched
    move(mind, tz)
    assert mind.open()[1].store.whole() == state and json.loads((mind.home / KEPT).read_text()) == state


@needs_suppliers
def test_a_log_made_from_another_document_is_refused(tz, tmp_path, monkeypatch):
    monkeypatch.setenv("ABIGAIL_PARTICIPANT", "Hana")
    mind, _ = old_mind(tmp_path / "mind")
    state = mind.open()[1].store.whole()
    mind.document.write_text(json.dumps(state))
    with pytest.raises(ValueError, match="not the document"):
        move(mind, tz)
    assert json.loads(mind.document.read_text()) == state


@needs_suppliers
def test_attention_reads_a_few_records_of_a_large_mind(tz, tmp_path, monkeypatch):
    monkeypatch.setenv("ABIGAIL_PARTICIPANT", "Hana")
    mind, kept = old_mind(tmp_path / "mind")
    _, engine = mind.open()
    row = attention.read(mind, [kept[0]])[0]
    for start in range(0, 600, 15):
        with engine.edit(ADMIN, engine.revision(ADMIN, MEMORY)) as change:
            for number in range(start, start + 15):
                record = {**row, "statement": f"Plot {number} belongs to member {number}.", "session": f"p{number}",
                          "attribution": "Omar", "retained_at": f"2026-01-01T00:{number // 60:02d}:{number % 60:02d}Z"}
                change.source(f"u-{number:016d}", MEMORY, retention.rendered(record))
                change.source(f"u-{number:016d}-record", retention.UNDERSTANDING, json.dumps(record))
    reads = []
    entry = engine.store.entry
    monkeypatch.setattr(engine.store, "entry", lambda *ref: reads.append(ref) or entry(*ref))
    with engine.store.indexed():
        reads.clear()
    assert kept[0] in attention.brief(mind, "Is the tap still off?", "Hana")
    assert len(reads) < 40
    assert engine.latest(READER, MEMORY, "source", "u-0000000000000599").revision == 1
