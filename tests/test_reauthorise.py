"""Source reauthorisation, evidence roles and one correction cycle."""

import os
import runpy
from pathlib import Path

import pytest

from abigail import intent_governance as governance
from abigail import intent_store as ci
from abigail import intent_work as rem
from abigail.boundary import Unavailable

R = runpy.run_path(str(Path(__file__).parents[1] / "scripts/replay-m331.py"))
M30 = R["M30"]


@pytest.fixture
def desk(tmp_path):
    if not R["ready"]():
        pytest.skip("Provide the five pinned products.")
    os.environ["ABIGAIL_PARTICIPANT"] = "fixture"
    built = R["publish_initial"](R["build"](tmp_path))
    return built


@pytest.mark.slow
def test_correction_cycle_keeps_the_unrelated_item(tmp_path):
    if not R["ready"]():
        pytest.skip("Provide the five pinned products.")
    summary = R["cycle"](tmp_path)
    assert summary["grant_rejected"] and summary["denied"] == "unavailable"
    assert summary["stores_revision"] == 1 and summary["duty_state"] == "open"
    assert summary["history"] == "source-reauthorised"
    assert summary["examined"] == ["s1", "s2"] and summary["context"] == ["s3"]
    assert summary["blocked_before"] and summary["blocked_after"]


def test_reauthorisation_is_denied_outside_the_exact_grant(desk):
    store, mind, keys = desk["store"], desk["mind"], desk["keys"]
    purpose = R["PURPOSE"]
    grant = store.read(ci.POLICY)["revision"]

    def deny(**overrides):
        arguments = {
            "handle": "s1",
            "grant_revision": grant,
            "old_revision": 1,
            "new_revision": 2,
            "purpose": purpose,
            "provider": "codex",
        }
        arguments.update(overrides)
        with pytest.raises(Unavailable):
            store.reauthorise(**arguments)

    deny(new_revision=3)
    deny(old_revision=2)
    deny(purpose="Another purpose")
    deny(provider="claude")
    deny(grant_revision=grant + 1)
    mind.pause(True)
    with pytest.raises(Unavailable):
        store.reauthorise("s1", grant, 1, 2, purpose, "codex")
    mind.pause(False)
    R["correct"](mind, "Ada", R["REVISED"], keys["s1"])
    extra = M30["BASE"]["record"](mind, "Cam", "The studio lead has not named who decides a live take.")
    with pytest.raises(Unavailable):
        store.configure("codex", purpose, [(keys["s1"], 2, "declaration")], grant)
    with pytest.raises(Unavailable):
        store.configure("codex", purpose, [(extra, 1, "clarification")], grant)


def test_source_revocation_is_distinct_and_does_not_adopt_a_later_revision(desk):
    store, mind = desk["store"], desk["mind"]
    purpose = R["PURPOSE"]
    grant = store.read(ci.POLICY)["revision"]
    M30["command"](
        mind,
        "ci-revoke-source",
        "s3",
        "--revision",
        str(grant),
        "--purpose",
        purpose,
        "--provider",
        "codex",
    )
    revoked = store.read(ci.POLICY)
    assert revoked["history"][-1]["event"] == "source-grant-revoked"
    assert revoked["enabled"] and store.inspect()["sources"]["s3"] == "revoked"
    with pytest.raises(Unavailable):
        store.reauthorise("s3", revoked["revision"], 1, 2, purpose, "codex")
    with pytest.raises(Unavailable):
        store.configure("codex", purpose, [(desk["keys"]["s3"], 1, "report")], revoked["revision"])
    extra = M30["BASE"]["record"](mind, "Cam", "The studio lead has not named who decides a live take.")
    store.configure("codex", purpose, [(extra, 1, "clarification")], revoked["revision"])
    added = store.read(ci.POLICY)
    assert added["inputs"]["s3"]["status"] == "revoked" and "s5" in added["inputs"]
    closed = store.revoke()
    assert closed == {"status": "revoked"}
    overview = M30["command"](mind, "ci-inspect")
    assert overview == {"status": "unavailable"}
    with pytest.raises(Unavailable):
        store.reauthorise("s1", added["revision"], 1, 2, purpose, "codex")


def test_revision_during_a_call_does_not_publish(desk):
    store, mind, keys = desk["store"], desk["mind"], desk["keys"]
    job = rem.stage(store, "hybrid", "s4", "Reconsider only while this grant is current.")

    def supersede(_stop):
        R["correct"](mind, "Ada", R["REVISED"], keys["s1"])
        return {"operations": ["develop"], "public": "The source changed during the call."}

    try:
        outcome = rem.run(
            store,
            job,
            R["Model"](
                {"operations": ["evidence"], "public": "Read the current reports."},
                supersede,
            ),
            idle=0,
        )
    except (Unavailable, InterruptedError, ValueError) as error:
        outcome = {"status": type(error).__name__}
    assert outcome["status"] != "develop"
    saved = rem.inspect(store, job)
    assert not saved["publication"] and saved["checkpoint"]
    assert job in store.inspect()["blocked_work"]
    assert store.inspect("stores")["usage"] == "active"
    with pytest.raises(ValueError):
        rem.run(store, job, R["Model"](), idle=0)
    store.reauthorise("s1", 1, 1, 2, R["PURPOSE"], "codex")
    with pytest.raises(ValueError):
        rem.run(store, job, R["Model"](), idle=0)
    assert not rem.inspect(store, job)["publication"]
    assert store.inspect("stores")["revision"] == 1


def test_a_moved_term_and_its_binding_are_withheld(desk):
    store = desk["store"]
    mind = desk["mind"]
    keys = desk["keys"]
    store.define(
        "silence-term",
        "silence",
        "No audible alerts on night duty",
        ["property-denoting", "contextual"],
        "s1",
        0,
    )
    governance.bind(store, "silence", 1, "silence-term", 1, "applicability", "Bound to Ada's duty")
    assert "duty" in store.inspect()["pending"]
    job = rem.stage(store, "fixed", "s4", "Check the binding before the source moves.")
    R["correct"](mind, "Ada", R["REVISED"], keys["s1"])
    overview = store.inspect()
    assert "silence" in overview["withheld"] and job in overview["blocked_work"]
    views = store.model_views(store.access(), store.read(ci.INDEX), {}, include_pending=False)
    assert "silence-term" not in views["semantics"]
    assert "silence" not in views["prior"]
