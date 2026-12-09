from __future__ import annotations

import pytest

from abigail.gateway import Candidate, EvidenceGateway
from abigail.mind import Mind, Note, segment

HOST = "host"


def _world(tz, path):
    engine = tz.open_json(path, administrator=HOST)
    with engine.edit(HOST, engine.revision(HOST, "corpus")) as change:
        change.grant("abigail", "corpus", {"read"})
        change.grant("abigail", "cognition", {"read", "write", "configure"})
        a2 = change.source(
            "a2", "corpus", "A2\n§ Result: The automated retry test passed with result code D1.\n"
        )
        x1 = change.source("x1", "restricted", "X1\n§ Trial: Withheld observation.\n")
    mind = Mind(tz, engine)
    mind.initialise()
    return engine, mind, a2, x1


def test_segment_offsets_are_exact():
    text = "A3\n§ Result codes: D1 records an alert. Recovery needs more.\n"
    spans = segment(text)
    assert [(s, text[a:b]) for s, a, b in spans] == [
        ("Result codes", "D1 records an alert."),
        ("Result codes", "Recovery needs more."),
    ]


def test_acquisition_grounds_statements_on_exact_spans(tz, store_path):
    engine, mind, a2, x1 = _world(tz, store_path)
    gateway = EvidenceGateway(tz, engine, "abigail", [Candidate(a2), Candidate(x1)])
    available = gateway.available()
    assert [e.ref for e in available] == [a2]
    keys = mind.acquire(available[0])
    assert keys == ["a2-s1"]
    assert mind.acquire(available[0]) == []  # already assimilated: no new contribution
    record = engine.read("abigail", tz.Ref(*mind.index()["statements"]["a2-s1"]["states"]))
    span = record["ground_groups"][0][0]
    assert engine.read_span("abigail", tz.Span(tz.Ref(*span["ref"]), *span["span"]))["text"].startswith(
        "The automated"
    )


def test_cuv_identity_persists_and_history_is_retained_across_restart(tz, store_path):
    engine, mind, a2, _ = _world(tz, store_path)
    mind.acquire(EvidenceGateway(tz, engine, "abigail", [Candidate(a2)]).available()[0])
    mind.add_cuv("recovery", Note("The pass shows recovery.", "conclusion", "provisional"), ["a2-s1"])
    mind.revise_cuv(
        "recovery", Note("The pass alone leaves recovery open.", "conclusion", "unresolved"), ["a2-s1"]
    )
    reopened = Mind(tz, tz.open_json(store_path, administrator=HOST))
    history = reopened.history("recovery")
    assert [h["note"]["adoption"] for h in history] == ["provisional", "unresolved"]
    assert history[0]["assertion"][:2] == history[1]["assertion"][:2]  # same identity, two revisions
    assert reopened.state()["cuvs"]["recovery"]["revision"] == 2


def test_failed_change_leaves_no_partial_state(tz, store_path):
    engine, mind, a2, _ = _world(tz, store_path)
    before = engine.revision("abigail", "cognition")
    with pytest.raises(KeyError):
        mind.add_cuv("bad", Note("x", "conclusion"), ["no-such-statement"])
    assert engine.revision("abigail", "cognition") == before
    assert mind.state()["cuvs"] == {}
