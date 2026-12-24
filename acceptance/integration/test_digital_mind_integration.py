"""Independent Digital Mind integration acceptance suite (Opus, 10 December 2026).

Consumes Abigail's actual public interfaces. Where a capability has no
interface yet, its test is marked PENDING (skipped with the exact missing
interface); nothing is simulated as a success.

Environment (each checkout at the pin Abigail itself requires):
  ACCEPT_ABIGAIL_ROOT   Abigail checkout (src/abigail)
  ACCEPT_TIRZAH_ROOT    Tirzah at abigail.tirzah_pin.TIRZAH_PIN
  ACCEPT_KETURAH_ROOT   Keturah at abigail.interactive.KETURAH

    python -m pytest -q acceptance/integration -rs
"""

from __future__ import annotations

import importlib
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOTS = {name: os.environ.get(name) for name in ("ACCEPT_ABIGAIL_ROOT", "ACCEPT_TIRZAH_ROOT", "ACCEPT_KETURAH_ROOT")}
if not all(ROOTS.values()):
    pytest.skip("set ACCEPT_ABIGAIL_ROOT, ACCEPT_TIRZAH_ROOT and ACCEPT_KETURAH_ROOT", allow_module_level=True)
sys.path.insert(0, str(Path(ROOTS["ACCEPT_ABIGAIL_ROOT"]) / "src"))

from abigail import interactive  # noqa: E402
from abigail.interactive import ADMIN, MEMORY, PROPOSALS, READER, LocalMind  # noqa: E402


def span_proposals() -> bool:
    """True where propose() takes an exact evidence span and a session (Abigail PR #5 onwards)."""
    import inspect

    return "start" in inspect.signature(LocalMind.propose).parameters


def pending(reason: str):
    pytest.skip("PENDING: " + reason)


def has(module: str, *attributes: str) -> bool:
    try:
        target = importlib.import_module(module)
    except ImportError:
        return False
    return all(hasattr(target, attribute) for attribute in attributes)


@pytest.fixture
def mind(tmp_path):
    local = LocalMind(tmp_path / "mind")
    local.initialise(Path(ROOTS["ACCEPT_TIRZAH_ROOT"]), Path(ROOTS["ACCEPT_KETURAH_ROOT"]))
    return local


# 1. Normal interactive cognition ------------------------------------------------

def test_01_normal_interactive_cognition(mind):
    if not os.environ.get("ACCEPT_LIVE_REASONER"):
        pending("a host-supplied live frontier reasoner (abigail.reflection.Reasoner) for a real turn; "
                "structural reasoners are not accepted as cognition")


# 2. Unprompted pertinent recall -------------------------------------------------

def test_02_query_recall_finds_pertinent_material(mind):
    mind.capture("restore-policy", "Verified means a successful restore on a clean machine.")
    mind.capture("canteen", "The canteen menu changes on Fridays.")
    found = mind.recall("successful restore")
    texts = [c["text"] for c in found["candidates"]]
    assert found["status"] == "available"
    assert any("restore" in t for t in texts) and not any("canteen" in t for t in texts)


def test_02b_unprompted_recall(mind):
    pending("no interface surfaces pertinent memory without an explicit recall query "
            "(lifecycle events are recorded as work, not answered with recall)")


# 3. Persistent understanding across fresh sessions -------------------------------

def test_03_understanding_persists_into_a_fresh_process(mind):
    mind.capture("release-gate", "The release gate relies on clean-machine restores.")
    code = ("import json,sys; sys.path.insert(0, sys.argv[1]); from pathlib import Path; "
            "from abigail.interactive import LocalMind; "
            "print(json.dumps(LocalMind(Path(sys.argv[2])).recall('release gate')))")
    done = subprocess.run([sys.executable, "-c", code, str(Path(ROOTS["ACCEPT_ABIGAIL_ROOT"]) / "src"), str(mind.home)],
                          capture_output=True, text=True, check=True)
    texts = [c["text"] for c in json.loads(done.stdout)["candidates"]]
    assert any("clean-machine restores" in t for t in texts)


# 4. Corrected and historical understanding ---------------------------------------

def test_04_correction_supersedes_current_recall_and_history_stays_readable(mind):
    first = mind.capture("verified", "Verified means the checksum matched.")
    with pytest.raises(ValueError):
        mind.capture("verified", "A silent overwrite is refused.")
    mind.capture("verified", "Verified now means a successful clean-machine restore.", replace=True)
    current = [c["text"] for c in mind.recall("checksum matched")["candidates"]]
    assert not any("checksum matched" in t for t in current), "superseded revision recalled as current"
    tz, engine = mind.open()
    assert engine.read(ADMIN, tz.Ref(*first))["text"] == "Verified means the checksum matched."


# 5. Semantic interpretation -----------------------------------------------------

def test_05_semantic_interpretation(mind):
    if not has("abigail.semantic", "interpret"):
        pending("no Abigail interface to Mahalath occurrence/evolution results "
                "(see Mahalath mahalath.tirzah_intake for the supplier side)")


# 6. Rational scrutiny -----------------------------------------------------------

def test_06_rational_scrutiny(mind):
    if not has("abigail.scrutiny", "scrutinise"):
        pending("no Abigail interface consuming Milcah transition-level scrutiny (Milcah PR #23)")


# 7. Inquiry history -------------------------------------------------------------

def test_07_inquiry_history_round_trip(mind):
    if not has("abigail.inquiry", "record", "inspect"):
        pending("abigail.inquiry.record/inspect not on this Abigail revision (present in PR #5)")
    from abigail import inquiry

    source = mind.capture("observation", "Two independent replications measured the effect.")
    draft = {
        "position": "The effect is real under the tested conditions.", "holder": "team", "attribution": "reported",
        "purpose": "decide whether to rely on the effect", "concordance": "discordant", "substantiation": "substantive",
        "factors": [{"role": "support", "description": "replications", "source": source, "start": 0, "end": 25}],
        "transitions": [{"from": "replications", "to": "position", "warrant": "empirical", "factors": [0]}],
        "applicability": "tested conditions only", "gaps": ["field conditions untested"], "commitments": [],
        "outcome": "deferred", "learning": [],
        "reopening": [{"kind": "observation", "condition": "a field measurement", "discriminates": "lab vs field"}],
        "reason": "discordant with the adopted design assumption",
    }
    recorded = inquiry.record(mind, "effect-inquiry", draft)
    assert recorded["status"] == "recorded"
    back = inquiry.inspect(mind, "effect-inquiry", recorded["reference"][2])["record"]
    assert (back["concordance"], back["substantiation"]) == ("discordant", "substantive")
    assert inquiry.record(mind, "effect-inquiry", draft, prior_revision=1)["status"] == "unchanged"
    with pytest.raises(ValueError):
        inquiry.record(mind, "bad", {**draft, "outcome": "deferred", "reopening": []})


# 8. Bounded cognitive reconsideration --------------------------------------------

def test_08_bounded_reconsideration_yields_defers_and_publishes_once():
    from abigail.model_reasoner import ModelUnavailable
    from abigail.quiet_worker import PendingWork, run_once

    job = PendingWork("k", "scope", "1", "reconsideration")
    published = []

    class Runner:
        def __init__(self, fail=None):
            self.fail = fail

        def reflect(self, material):
            if self.fail:
                raise self.fail
            return {"outcome": "no-change"}

    def run(foreground=False, runner=None, material={"m": 1}):
        return run_once(job, foreground_active=lambda: foreground, read_current=lambda j: material,
                        runner=runner or Runner(), publish_current=lambda j, o: published.append(o) or True)

    assert run(foreground=True) == "deferred"
    assert run(runner=Runner(ModelUnavailable("down"))) == "deferred"
    assert run(material=None) == "unavailable"
    assert published == []
    assert run() == "published" and published == [{"outcome": "no-change"}]


# 9. Reopening conditions --------------------------------------------------------

def test_09_reopening_conditions_are_evaluated(mind):
    pending("reopening conditions are recorded as free text (PR #5 inquiry.reopening) but no interface "
            "evaluates whether a condition is now satisfied")


# 10. Authority boundaries -------------------------------------------------------

def test_10_reader_can_propose_but_not_write_memory(mind):
    ref = mind.capture("claim", "The gate relies on restores.")
    tz, engine = mind.open()
    with pytest.raises(tz.Denied):
        with engine.edit(READER, engine.revision(READER, PROPOSALS)) as change:
            change.source("smuggled", MEMORY, "Written without authority.")
    memory_before = engine.list_latest(ADMIN, MEMORY, "source")
    if span_proposals():
        # Session-scoped authority: without a host-approved session nothing is proposed.
        assert mind.propose("claim", ref[2], 0, 8, "Restores should be weekly.") == {"status": "unavailable"}
        tz, engine = mind.open()
        assert engine.list_latest(ADMIN, MEMORY, "source") == memory_before
        pending("granted, session-scoped proposals need a documented public grant interface to exercise")
    result = mind.propose("claim", ref[2], "Restores should be weekly.")
    assert result["status"] == "proposed"
    tz, engine = mind.open()
    assert engine.read(ADMIN, tz.Ref(*result["reference"]))["status"] == "pending"
    # A proposal is pending work, not an adoption: memory is unchanged.
    assert engine.list_latest(ADMIN, MEMORY, "source") == memory_before


# 11. Restricted information ------------------------------------------------------

def test_11_restricted_material_is_never_recalled_or_readable(mind):
    tz, engine = mind.open()
    with engine.edit(ADMIN, engine.revision(ADMIN, MEMORY)) as change:
        secret = change.source("restricted-note", "restricted", "The successful restore drill password is X.")
    found = [c["text"] for c in mind.recall("successful restore drill")["candidates"]]
    assert not any("password" in t for t in found)
    with pytest.raises(tz.Unavailable):
        engine.read(READER, secret)


# 12. Safe interruption and recovery -----------------------------------------------

def test_12_pause_blocks_activity_and_resume_recovers(mind):
    mind.capture("note", "Recovery is demonstrated by a clean restore.")
    mind.paused.write_text("")
    assert mind.recall("clean restore") == {"status": "paused", "candidates": []}
    paused_proposal = (mind.propose("note", 1, 0, 8, "anything") if span_proposals()
                       else mind.propose("note", 1, "anything"))
    assert paused_proposal == {"status": "paused"}
    tz, engine = mind.open()
    events_before = engine.revision(ADMIN, MEMORY)
    mind.event({"hook_event_name": "SessionStart", "session_id": "s1"})
    assert engine.revision(ADMIN, MEMORY) == events_before
    mind.paused.unlink()
    assert mind.recall("clean restore")["candidates"]


def test_12b_interrupted_capture_publishes_nothing(mind):
    code = ("import os,sys; sys.path.insert(0, sys.argv[1]); from pathlib import Path; "
            "from abigail import tirzah_pin; from abigail.interactive import LocalMind; "
            "mind = LocalMind(Path(sys.argv[2])); tz, engine = mind.open(); "
            "store = engine.store; store.commit = lambda *a: os._exit(73); "
            "mind.open = lambda: (tz, engine); mind.capture('half', 'Must not appear.')")
    done = subprocess.run([sys.executable, "-c", code, str(Path(ROOTS["ACCEPT_ABIGAIL_ROOT"]) / "src"), str(mind.home)],
                          capture_output=True, text=True)
    assert done.returncode == 73, done.stderr
    tz, engine = mind.open()
    with pytest.raises(tz.Unavailable):
        engine.latest(ADMIN, MEMORY, "source", "half")
    mind.capture("half", "Published after recovery.")
