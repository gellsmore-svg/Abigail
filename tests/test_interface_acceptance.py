"""Abigail-side acceptance of the pinned Tirzah consumer contract.

Each test names a primitive the first fixture depends on (CUV-REASONING-FIXTURE.md,
BUILD-NEXT.md) and checks it through the public API only. A failure here is a
contract gap to raise upstream, not something to patch around in Abigail.
"""

from __future__ import annotations

import pytest

from abigail.tirzah_pin import TIRZAH_PIN, dependency_record

HOST = "host"
MIND = "abigail"


def _engine(tz, path):
    return tz.open_json(path, administrator=HOST)


def _setup(tz, path):
    engine = _engine(tz, path)
    with engine.edit(HOST, engine.revision(HOST, "corpus")) as change:
        change.grant(MIND, "corpus", {"read"})
        change.grant(MIND, "cognition", {"read", "write", "configure"})
        a2 = change.source("a2", "corpus", "Result. The automated retry test passed with result code D1.")
        x1 = change.source("x1", "restricted", "Trial observation. Withheld.")
    return engine, a2, x1


def test_pin_is_the_verified_revision():
    record = dependency_record()
    assert record["checkout_revision"] == TIRZAH_PIN
    assert record["api_version"] == 1


def test_exact_spans_survive_reopen(tz, store_path):
    engine, a2, _ = _setup(tz, store_path)
    reopened = _engine(tz, store_path)
    span = reopened.read_span(MIND, tz.Span(a2, 8, 39))
    assert span["text"] == "The automated retry test passed"
    assert span["sha256"] == reopened.read(MIND, a2)["sha256"]


def test_denied_and_absent_are_indistinguishable(tz, store_path):
    engine, _, x1 = _setup(tz, store_path)
    outcomes = []
    for ref in (x1, tz.Ref("source", "never-written", 1)):
        with pytest.raises(tz.Unavailable) as caught:
            engine.read(MIND, ref)
        outcomes.append((type(caught.value), str(caught.value)))
    assert outcomes[0] == outcomes[1]


def test_cognition_cannot_ground_on_unreadable_evidence(tz, store_path):
    """Access before cognition is enforced by the store, not only by Abigail."""
    engine, a2, x1 = _setup(tz, store_path)
    with engine.edit(MIND, engine.revision(MIND, "cognition")) as change:
        contract = change.contract("c", "cognition", (tz.Rule("states", "statement", "document"),))
        change.adopt_contract("cognition", contract)
        statement = change.entity("s1", "cognition", "statement")
        document = change.entity("d1", "cognition", "document")
        change.assertion("ok", "cognition", "states", statement, document, ((tz.Span(a2, 0, 6),),))
    with pytest.raises(tz.Unavailable):
        with engine.edit(MIND, engine.revision(MIND, "cognition")) as change:
            change.assertion("leak", "cognition", "states", statement, document, ((tz.Span(x1, 0, 6),),))


def test_revision_keeps_prior_interpretation_and_chronology(tz, store_path):
    engine, a2, _ = _setup(tz, store_path)
    with engine.edit(MIND, engine.revision(MIND, "cognition")) as change:
        contract = change.contract("c", "cognition", (tz.Rule("formulated_as", "cuv", "cuv"),))
        change.adopt_contract("cognition", contract)
        cuv = change.entity("cuv-1", "cognition", "cuv")
        first = change.assertion(
            "cuv-1-content", "cognition", "formulated_as", cuv, cuv, ((tz.Span(a2, 0, 6),),)
        )
        change.select("cognition", change.mapping("view", "cognition", (first,)))
    before = engine.revision(MIND, "cognition")
    with engine.edit(MIND, before) as change:
        second = change.assertion(
            "cuv-1-content", "cognition", "formulated_as", cuv, cuv, ((tz.Span(a2, 7, 20),),), prior=first
        )
        change.select(
            "cognition", change.mapping("view", "cognition", (second,), prior=tz.Ref("mapping", "view", 1))
        )
    reopened = _engine(tz, store_path)
    assert reopened.read(MIND, first)["ground_groups"][0][0]["span"] == [0, 6]
    assert reopened.active(MIND, "cognition", at_revision=before)["assertions"] == [first.data()]
    assert reopened.active(MIND, "cognition")["assertions"] == [second.data()]


def test_entity_identity_is_reusable_across_view_scopes(tz, store_path):
    engine, a2, _ = _setup(tz, store_path)
    with engine.edit(HOST, engine.revision(HOST, "cognition")) as change:
        for view in ("view-a", "view-b"):
            change.grant(MIND, view, {"read", "write"})
    with engine.edit(MIND, engine.revision(MIND, "cognition")) as change:
        contract = change.contract("c", "cognition", (tz.Rule("formulated_as", "cuv", "cuv"),))
        change.adopt_contract("cognition", contract)
        cuv = change.entity("cuv-1", "cognition", "cuv")
        content = change.assertion(
            "cuv-1-content", "cognition", "formulated_as", cuv, cuv, ((tz.Span(a2, 0, 6),),)
        )
        for view in ("view-a", "view-b"):
            change.select(view, change.mapping(f"{view}-map", view, (content,)))
    a = engine.active(MIND, "view-a")
    b = engine.active(MIND, "view-b")
    assert a["assertions"] == b["assertions"] == [content.data()]


def test_stale_cognitive_write_conflicts(tz, store_path):
    engine, _, _ = _setup(tz, store_path)
    stale = engine.revision(MIND, "cognition")
    with engine.edit(HOST, stale) as change:
        change.source("a3", "corpus", "Result codes.")
    with pytest.raises(tz.Conflict):
        with engine.edit(MIND, stale):
            pass


def test_entities_carry_no_attributes(tz, store_path):
    """Recorded gap G1: typed CUV attributes need a grounded source or a follow-up contract."""
    engine, _, _ = _setup(tz, store_path)
    with engine.edit(MIND, engine.revision(MIND, "cognition")) as change:
        cuv = change.entity("cuv-1", "cognition", "cuv")
    assert set(engine.read(MIND, cuv)) == {"ref", "scope", "portable", "recorded_at", "recorded_by", "type"}
