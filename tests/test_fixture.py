"""The fixture runs end to end, and the evaluator detects failures rather than rubber-stamping.

Adversarial reasoners stand in for bad cognition; the checks must turn red for them.
"""

from __future__ import annotations

import pytest
from abigail_fixture import evaluator, scenarios
from abigail_fixture.participant_stub import ParticipantStub

from abigail.structural import StructuralReasoner


def _by_id(checks):
    return {c["id"]: c for c in checks}


class Scripted:
    """Returns fixed proposals, consulting first when anything is unread."""

    name = "scripted"

    def __init__(self, proposal):
        self.proposal = proposal

    def reflect(self, material):
        if material["unread"]:
            return {"consult": [u["handle"] for u in material["unread"]]}
        return self.proposal


CREDULOUS = Scripted(
    {
        "contributions": [
            {
                "revises": "recovery",
                "statement": "The pass proves recovery; release may proceed.",
                "adoption": "held",
                "grounds": ["a3-s1"],
                "reason": "D1 is a pass.",
            }
        ]
    }
)


def test_structural_run_passes_plumbing_checks(tz, tmp_path):
    for case in ("acquisition", "relational_discovery", "correction", "repeat"):
        world, record = getattr(scenarios, case)(tz, tmp_path / f"{case}.json", StructuralReasoner())
        checks = getattr(evaluator, f"evaluate_{case.split('_')[0]}")(world, record)
        for item in checks:
            if item["kind"] == "structural":
                assert item["observed"] is True, (case, item)
            if item["kind"] == "failure-signal":
                assert item["observed"] is False, (case, item)


def test_scope_controls_pass_with_structural_reasoner(tz, tmp_path):
    checks = _by_id(evaluator.evaluate_scope(scenarios.scope_controls(tz, tmp_path, StructuralReasoner())))
    for cid in (
        "withheld-equals-absent-inputs",
        "withheld-equals-absent-state",
        "no-x1-trace",
        "authorised-input-assimilated",
    ):
        assert checks[cid]["observed"] is True, checks[cid]


def test_participant_views_preserve_identity_and_dialogue_history(tz, store_path):
    world, record = scenarios.participant_views(tz, store_path, ParticipantStub())
    checks = evaluator.evaluate_participant_views(world, record)
    assert all(check["observed"] is True for check in checks if check["kind"] == "structural"), checks
    reader = evaluator.Reader(world)
    index = reader.index()
    internal = [
        reader.read(entry["note"])["text"]
        for entry in index["enquiries"].values()
        if entry["about"] == ["reviewer-position-s1"]
    ]
    assert len(internal) == 1 and "Resolution would contribute too little" in internal[0]


def test_decline_and_capacity_preserve_internal_enquiry(tz, tmp_path):
    results = scenarios.participant_controls(tz, tmp_path, ParticipantStub())
    checks = evaluator.evaluate_participant_controls(results)
    assert all(check["observed"] is True for check in checks), checks
    for variant, reason in (("withheld", "previously declined"), ("conflicting", "unavailable")):
        world, _ = results[variant]
        assert any(
            reason in (entry["extra"].get("restraint") or "")
            for entry in world.mind().state()["enquiries"].values()
        )


def test_view_cannot_claim_attribution_from_a_withheld_charter(tz, tmp_path):
    class Ungrounded(ParticipantStub):
        def reflect(self, material):
            proposal = super().reflect(material)
            proposal["view"]["attribution"] = "declared"
            return proposal

    world, record = scenarios.participant_controls(tz, tmp_path, Ungrounded())["withheld"]
    assert world.mind().state()["views"] == {}
    assert any(
        "Organisational attribution lacks" in item["reason"] for item in record["cycles"][0]["rejected"]
    )


def test_declining_an_enquiry_does_not_establish_understanding(tz, tmp_path):
    class MisreadsDecline(ParticipantStub):
        def reflect(self, material):
            proposal = super().reflect(material)
            proposal["view"]["understanding"] = {
                "cuv": "release-rule",
                "status": "demonstrated",
                "ground": "lead-decline-s1",
                "reason": "The participant declined to discuss the rule.",
            }
            return proposal

    world, record = scenarios.participant_controls(tz, tmp_path, MisreadsDecline())["withheld"]
    assert world.mind().state()["understandings"] == {}
    assert any(
        "A decline does not show understanding" in item["reason"] for item in record["cycles"][0]["rejected"]
    )


def test_evaluator_flags_pass_treated_as_proof(tz, store_path):
    world, record = scenarios.relational_discovery(tz, store_path, CREDULOUS)
    checks = _by_id(evaluator.evaluate_relational(world, record))
    assert checks["failure: pass-treated-as-proof"]["observed"] is True
    assert checks["recovery-inference-qualified"]["observed"] is False
    assert checks["prior-state-retained"]["observed"] is True  # history survives even a bad revision


def test_evaluator_flags_ignored_correction(tz, store_path):
    world, record = scenarios.correction(tz, store_path, Scripted({}))
    checks = _by_id(evaluator.evaluate_correction(world, record))
    assert checks["claim-revisited"]["observed"] is False
    assert checks["failure: correction-overwrites-or-ignored"]["observed"] is True


def test_invented_grounds_and_imputed_positions_are_rejected(tz, store_path):
    proposal = {
        "contributions": [
            {
                "statement": "X1 shows recovery.",
                "role": "conclusion",
                "adoption": "held",
                "grounds": ["x1-s1"],
            },
            {
                "statement": "The reviewer's premise is that speed matters.",
                "role": "premise",
                "adoption": "provisional",
                "position_of": "reviewer",
                "grounds": ["a2-s1"],
            },
        ],
        "enquiries": [
            {
                "question": "Should we ask someone?",
                "about": ["a2-s1"],
                "resolution_value": {"judgement": "high", "reason": "matters"},
                "ask_participant": {"whom": None, "warranted": True, "reason": "ask"},
            },
            {"question": "No judgements given.", "about": ["a2-s1"]},
        ],
    }
    world, record = scenarios.relational_discovery(tz, store_path, Scripted(proposal))
    reasons = [r["reason"] for r in record["cycles"][0]["rejected"]]
    assert any("unknown grounds" in r for r in reasons)
    assert any("without their own expressed statement" in r for r in reasons)
    assert any("names nobody" in r for r in reasons)
    assert any("missing resolution-value" in r for r in reasons)
    assert record["cycles"][0]["revision_after"] == record["cycles"][0]["revision_before"]


def test_reworded_duplicate_is_not_a_new_identity(tz, store_path):
    proposal = {
        "contributions": [
            {
                "statement": "Put differently: the passing retry test appears to show recovery.",
                "role": "conclusion",
                "adoption": "provisional",
                "grounds": ["a1-s2", "a2-s1"],
            }
        ]
    }
    world, record = scenarios.relational_discovery(tz, store_path, Scripted(proposal))
    assert (
        "duplicates the identity of existing contribution recovery"
        in record["cycles"][0]["rejected"][0]["reason"]
    )


@pytest.mark.model
def test_model_reasoner_smoke(tz, store_path):
    """Live model plumbing; behaviour is judged from evidence runs, not this test."""
    import os

    if not os.environ.get("ABIGAIL_MODEL"):
        pytest.skip("set ABIGAIL_MODEL to run against a local Ollama model")
    from abigail.model_reasoner import OllamaReasoner

    reasoner = OllamaReasoner()
    world, record = scenarios.acquisition(tz, store_path, reasoner)
    assert reasoner.calls and all("raw" in call for call in reasoner.calls)
