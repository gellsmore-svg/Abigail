import os
from pathlib import Path

import pytest

from abigail import inquiry, optional
from abigail.interactive import ADMIN, MEMORY, READER, LocalMind


@pytest.fixture
def mind(tmp_path):
    pins = [os.environ.get(f"ABIGAIL_M2_{name}_ROOT") for name in ("TIRZAH", "KETURAH")]
    if not all(pins):
        pytest.skip("Supply the exact pinned Tirzah and Keturah checkouts.")
    instance = LocalMind(tmp_path / "mind")
    instance.initialise(*(Path(root) for root in pins))
    return instance


def test_learning_deferral_and_history(mind):
    source = mind.capture("trial", "The marker appeared in the control sample.")
    draft = {
        "position": "The marker may be produced only by the treatment.",
        "holder": ADMIN,
        "attribution": "own",
        "purpose": "Find a diagnostic marker for the treatment",
        "concordance": "discordant",
        "substantiation": "speculative",
        "factors": [{"role": "contrary", "description": "Control sample", "source": source, "start": 0, "end": 41}],
        "transitions": [{"from": "control observation", "to": "test specificity", "warrant": "Controls delimit specificity",
                         "factors": [0]}],
        "applicability": "This assay and its existing controls.",
        "gaps": ["The non-treatment source of the marker remains unresolved."],
        "commitments": [{"kind": "exploration", "purpose": "Distinguish marker origins", "grounds": "Control signal"}],
        "outcome": "deferred",
        "learning": ["The assay detects the marker without treatment."],
        "reopening": [{"kind": "experimental-capability", "condition": "A calibrated assay distinguishes origins",
                       "discriminates": "Marker from treatment versus marker from controls"}],
        "reason": "The current assay cannot distinguish origins.",
    }
    first = inquiry.record(mind, "marker", draft)
    assert first == {"status": "recorded", "reference": ["source", "marker", 1]}
    assert inquiry.record(mind, "marker", draft, 1)["status"] == "unchanged"
    assert mind.recall("marker")["candidates"][0]["source"] == source
    fresh = LocalMind(mind.home)
    revised = {**draft, "outcome": "non-progress", "reason": "Repeat used the same detection method."}
    with pytest.raises(ValueError, match="inquiry field"):
        inquiry.record(fresh, "marker", {**revised, "governing": True}, 1)
    assert inquiry.record(fresh, "marker", revised, 1)["reference"] == ["source", "marker", 2]
    tz, _ = fresh.open()
    with pytest.raises(tz.Conflict):
        inquiry.record(fresh, "marker", revised, 1)
    same = inquiry.assess_reopening(fresh, "marker", 1, [source])
    assert same["status"] == "no-new-evidence"
    support = fresh.capture("new-measurement", "The calibrated detector distinguishes two origins.")
    review = inquiry.assess_reopening(fresh, "marker", 1, [source, support])
    assert review["status"] == "review-required"
    assert [item["source"] for item in review["new_evidence"]] == [support]
    first_record = inquiry.inspect(fresh, "marker", 1)["record"]
    assert first_record["outcome"] == "deferred"
    assert first_record["reopening"][0]["kind"] == "experimental-capability"
    assert first_record["commitments"][0]["kind"] == "exploration"
    assert inquiry.inspect(fresh, "marker", 2)["record"]["outcome"] == "non-progress"


def test_optional_milcah_uses_real_unavailable_result_with_provenance(mind):
    if not (root := os.environ.get("ABIGAIL_M2_MILCAH_ROOT")):
        pytest.skip("Supply the exact Milcah checkout.")
    text = "A marker appeared in the treatment sample."
    ref = mind.capture("trial", text)
    tz, engine = mind.open()
    request = {"request_id": "marker", "propositions": [], "candidate": {"id": "trial", "text": text}}
    spans = {"trial": tz.Span(tz.Ref(*ref), 0, len(text))}
    result = optional.consult(mind, Path(root), request, spans, ["trial"])
    assert result["scrutiny"]["status"] == "unavailable"
    assert result["consultation"]["stop"]["reason"] == "provider_unavailable"
    (ground,) = result["evidence"]
    assert ground["source"] == ref and ground["end"] == len(text)
    with engine.edit(ADMIN, engine.revision(ADMIN, MEMORY)) as edit:
        edit.grant(READER, MEMORY, set())
    with pytest.raises(tz.Unavailable):
        optional.consult(mind, Path(root), request, spans, ["trial"], lambda _: pytest.fail("sent restricted input"))


def test_optional_mahalath_resolves_distinct_source_and_meaning_scopes(mind):
    if not (root := os.environ.get("ABIGAIL_M2_MAHALATH_ROOT")):
        pytest.skip("Supply the exact Mahalath checkout.")
    ref = mind.capture("trial", "The permissive allowed the test to run.")
    tz, engine = mind.open()
    span = tz.Span(tz.Ref(*ref), 4, 14)
    with pytest.raises(tz.Unavailable):
        optional.contextual_read(mind, Path(root), span, "test")
    with engine.edit(ADMIN, engine.revision(ADMIN, optional.MEANINGS)) as edit:
        edit.grant(READER, optional.MEANINGS, {"read"})
    module = optional._load("mahalath.tirzah_intake", Path(root), optional.MAHALATH)
    lexicon = module.TirzahLexicon(engine, ADMIN, optional.MEANINGS)
    lexicon.configure()
    evidence = lexicon.record_input("glossary", "The permissive authorises the test.")
    grounds = lexicon.occurrences(evidence, "permissive", "test")
    definition = lexicon.admit("permissive", "test run authorisation", grounds)
    reading = optional.contextual_read(mind, Path(root), span, "test")
    assert reading["state"] == "existing"
    assert reading["occurrence"]["source_revision"] == str(ref[2])
    assert reading["candidates"][0]["meaning_id"] == definition.meaning_id


def test_reflection_is_explicit_bounded_and_persists_without_adoption(mind):
    if not (root := os.environ.get("ABIGAIL_M2_DEBORAH_ROOT")):
        pytest.skip("Supply the exact Deborah checkout.")
    tz, engine = mind.open()
    source = tz.Ref(*mind.capture("assay", "The marker appeared in the control sample."))
    work = optional.stage_reflection(
        mind, Path(root), "marker-origin", purpose="Find a diagnostic marker",
        question="Can this assay distinguish origins?", context="Treatment and control",
        alternatives=("control signal", "treatment signal"), grounds=(source,),
    )
    def deny(*_):
        return False

    def allow(*_):
        return True

    assert optional.reflect_once(mind, Path(root), work, authorize=deny, investigate=lambda *_: pytest.fail()) == {
        "status": "unavailable"
    }
    assert optional.reflect_once(mind, Path(root), work, authorize=allow, investigate=None) == {
        "status": "provider-unavailable"
    }
    result = {"disposition": "deferred", "reason": "Origins cannot be separated in the available evidence.",
              "learning": ["The assay detects a signal in the control."],
              "reopening": ["A method isolates the origin of each signal."]}
    observed = optional.reflect_once(mind, Path(root), work, authorize=allow, investigate=lambda *_: result)
    assert observed["status"] == "recorded"
    assert engine.read(ADMIN, observed["work"])["result"] == result
    assert engine.latest(ADMIN, MEMORY, "source", source.key) == source
    assert optional.reflect_once(mind, Path(root), work, authorize=allow, investigate=lambda *_: pytest.fail()) == {
        "status": "conflict"
    }


def test_relational_discovery_reaches_nonlexical_evidence(mind):
    tz, engine = mind.open()
    first = tz.Ref(*mind.capture("anchor", "The thermal run reported a valve signal."))
    witness = tz.Ref(*mind.capture("witness", "An independent witness documented calibration drift."))
    with engine.edit(ADMIN, engine.revision(ADMIN, MEMORY)) as change:
        contract = change.contract("memory-test", MEMORY, (tz.Rule("constrains", "position", "finding"),))
        change.adopt_contract(MEMORY, contract)
        position = change.entity("assumption", MEMORY, "position")
        finding = change.entity("measured", MEMORY, "finding")
        link = change.assertion("warrant", MEMORY, "constrains", position, finding,
                                ((tz.Span(first, 0, 7), tz.Span(witness, 0, 14)),))
    assert [hit["source"] for hit in mind.recall("thermal valve", graph=False)["candidates"]] == [first.data()]
    lexical, connected = mind.recall("thermal valve")["candidates"]
    assert lexical["source"] == first.data()
    assert connected["source"] == witness.data()
    assert connected["relationship"]["status"] == "candidate"
    paths = mind.related(first.key, first.revision)["paths"]
    corroboration = next(path for path in paths if path["ref"] == witness.data())
    assert [edge["assertion"] for edge in corroboration["path"]] == [link.data(), link.data()]
    mind.capture(witness.key, "The recorded drift was corrected.", replace=True)
    assert mind.related(first.key, first.revision)["paths"] == ()
    assert [hit["source"] for hit in mind.recall("thermal valve")["candidates"]] == [first.data()]
