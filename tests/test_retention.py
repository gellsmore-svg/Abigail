"""M2.7 automatic retention for one mind: deterministic mechanism tests on real suppliers.

These test what the mechanism guarantees. Whether the executing model judges
pertinence well is tested separately on the native host (evidence/2026-12-10-m27).
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

from abigail import retention
from abigail.interactive import LocalMind

TIRZAH = os.environ.get("ABIGAIL_M2_TIRZAH_ROOT")
KETURAH = os.environ.get("ABIGAIL_M2_KETURAH_ROOT")
pytestmark = pytest.mark.skipif(not (TIRZAH and KETURAH), reason="set ABIGAIL_M2_TIRZAH_ROOT and ABIGAIL_M2_KETURAH_ROOT")
DOMAIN = "reliability of the Marigold backup service"


@pytest.fixture
def mind(tmp_path, monkeypatch):
    local = LocalMind(tmp_path / "mind")
    local.initialise(Path(TIRZAH), Path(KETURAH))
    retention.configure(local, True, DOMAIN)
    return local


def retain(mind, *args, **kwargs):
    return retention.retain(mind, *args, turn=kwargs.pop("turn", getattr(mind, "test_turn", "")), **kwargs)


def hook(mind, event, participant="ana"):
    """Deliver a lifecycle event exactly as a host does: JSON on stdin to the hook command."""
    done = subprocess.run(mind.command("hook"), input=json.dumps(event), capture_output=True, text=True,
                          env={**os.environ, "ABIGAIL_PARTICIPANT": participant}, check=True)
    out = json.loads(done.stdout)
    if context := out.get("hookSpecificOutput", {}).get("additionalContext"):
        mind.test_turn = re.search(r"pass turn '([a-f0-9]{32})'", context)[1]
    return out


def prompt(mind, text, participant="ana", session="s1", turn="t1"):
    return hook(mind, {"hook_event_name": "UserPromptSubmit", "session_id": session, "prompt_id": turn,
                       "prompt": text}, participant)


def test_automatic_retention_needs_no_approval_and_survives_a_fresh_process(mind):
    prompt(mind, "The overnight Marigold backup finished, but this morning's restore test failed on a corrupted archive.")
    seen = retain(mind, "The Marigold backup completed but a restore from it failed.", "experience", "ana",
                            {"dissonance": "completion contradicts recoverability"},
                            quote="this morning's restore test failed on a corrupted archive")
    assert seen["status"] == "retained"
    derived = retain(mind, "Completion of a backup does not establish that it can be restored.", "inference",
                               "self", {"substantiation": "the success criterion lacked a restore check"},
                               grounds=[seen["reference"][1]])
    assert derived["status"] == "retained"
    code = ("import json,sys; from pathlib import Path; from abigail.interactive import LocalMind; "
            "print(json.dumps(LocalMind(Path(sys.argv[1])).recall('restored')))")
    fresh = json.loads(subprocess.run([sys.executable, "-c", code, str(mind.home)], capture_output=True, text=True,
                                      check=True).stdout)
    texts = [c["text"] for c in fresh["candidates"]]
    assert any("does not establish that it can be restored" in t and "the mind's own understanding" in t for t in texts)


def test_two_people_disagree_inside_one_mind(mind):
    prompt(mind, "Marigold restores are verified weekly.", participant="ana", turn="t1")
    a = retain(mind, "Marigold restores are verified weekly.", "experience", "ana",
                         {"intentionality": "recovery assurance"}, quote="Marigold restores are verified weekly")
    prompt(mind, "No, Marigold restores have not been verified since October.", participant="ben", session="s2", turn="t2")
    b = retain(mind, "Marigold restores have not been verified since October.", "experience", "ben",
                         {"dissonance": "contradicts Ana"}, quote="have not been verified since October",
                         relates=[{"key": a["reference"][1], "relation": "contradicts"}])
    d = retain(mind, "Ana and Ben disagree about whether restores are verified; unresolved.", "dissonance",
                         "self", {"dissonance": "two attributed accounts conflict"},
                         grounds=[a["reference"][1], b["reference"][1]])
    assert {a["status"], b["status"], d["status"]} == {"retained"} and b["relations"] == 1
    kept = {(r["attribution"], r["kind"]) for r in retention.retained(mind)}
    assert {("ana", "experience"), ("ben", "experience"), ("self", "dissonance")} <= kept
    # Attribution is verified against what that person visibly typed, not taken from the model.
    wrong = retain(mind, "Ben said restores are weekly.", "experience", "ben", {"dissonance": "x"},
                             quote="Marigold restores are verified weekly")
    assert wrong["status"] == "refused"


def test_repeats_are_not_stored_and_corrections_keep_history(mind):
    prompt(mind, "The Marigold retention period is 30 days.")
    first = retain(mind, "The Marigold retention period is 30 days.", "experience", "ana",
                             {"consequentiality": "bounds recovery"}, quote="retention period is 30 days")
    again = retain(mind, "the marigold retention period is 30 days", "experience", "ana",
                             {"consequentiality": "bounds recovery"}, quote="retention period is 30 days")
    assert again == {"status": "unchanged", "reference": first["reference"]}
    prompt(mind, "Correction: the Marigold retention period is 45 days.", turn="t2")
    fixed = retain(mind, "The Marigold retention period is 45 days.", "experience", "ana",
                             {"consequentiality": "changes recovery window"}, quote="retention period is 45 days",
                             supersedes=first["reference"][1])
    assert fixed["status"] == "corrected" and fixed["reference"][2] == 2
    tz, engine = mind.open()
    assert "30 days" in engine.read("host", tz.Ref(*first["reference"]))["text"]
    texts = [c["text"] for c in mind.recall("retention period")["candidates"]]
    assert any("45 days" in t for t in texts) and not any("30 days" in t for t in texts)


def test_questions_reopening_and_graph_reach_without_shared_words(mind):
    prompt(mind, "Ward C oxygen supply line is shut off 14:00-16:00.")
    shutdown = retain(mind, "Ward C oxygen supply is shut off from 14:00 to 16:00.", "experience", "ana",
                                {"consequentiality": "affects ventilated patients"}, quote="oxygen supply line is shut off")
    need = retain(mind, "A Marigold-monitored patient on ward C requires continuous respiratory support.",
                            "inference", "self", {"intentionality": "patient safety"}, grounds=[shutdown["reference"][1]],
                            relates=[{"key": shutdown["reference"][1], "relation": "depends_on"}])
    question = retain(mind, "Is a backup oxygen source available for the shutdown window?", "question", "self",
                                {"substantiation": "gap in the plan"}, relates=[{"key": need["reference"][1],
                                                                               "relation": "depends_on"}])
    reopen = retain(mind, "Reopen the ventilation plan if the shutdown window changes.", "reopening", "self",
                              {"discrimination": "a changed window changes the risk"},
                              relates=[{"key": shutdown["reference"][1], "relation": "reopens_when"}])
    assert all(r["status"] == "retained" for r in (shutdown, need, question, reopen))
    # "respiratory support" shares no word with the shutdown record; the retained relation reaches it.
    texts = [c["text"] for c in mind.recall("continuous respiratory support")["candidates"]]
    assert any("oxygen supply is shut off" in t for t in texts)


def test_restraint_domain_and_action_boundaries(mind, tmp_path):
    prompt(mind, "Hello, how are you today?")
    unground = retain(mind, "Backups are fine.", "inference", "self", {"substantiation": "x"})
    assert unground["status"] == "refused"
    with pytest.raises(ValueError):  # a reason under the accepted dimensions is required, never a score
        retain(mind, "Something.", "question", "self", {"score": "0.9"})
    mind.paused.write_text("")
    assert retain(mind, "Paused.", "question", "self", {"intentionality": "x"})["status"] == "paused"
    mind.paused.unlink()
    off = LocalMind(tmp_path / "other")
    off.initialise(Path(TIRZAH), Path(KETURAH))
    assert retain(off, "Not enabled.", "question", "self", {"intentionality": "x"})["status"] == "unavailable"
    # Retention never writes outside the mind's own directory or acts externally. events.jsonl is its lifecycle log.
    assert {p.name for p in mind.home.iterdir()} <= {"profile.json", "log", "init.lock", "authority.lock",
                                                     "turns", "paused", "grants", "grants.lock", "events.jsonl"}


def test_hook_accepts_claude_turn_ids_and_returns_pertinent_context(mind):
    prompt(mind, "The Marigold archive checksum is verified nightly.")
    retain(mind, "The Marigold archive checksum is verified nightly.", "experience", "ana",
                     {"substantiation": "integrity evidence"}, quote="archive checksum is verified nightly")
    reply = prompt(mind, "What do we know about the Marigold archive checksum?", turn="t9")
    context = reply["hookSpecificOutput"]["additionalContext"]
    assert "checksum is verified nightly" in context and "not established truth" in context
    stop = hook(mind, {"hook_event_name": "Stop", "session_id": "s1", "prompt_id": "t9",
                       "last_assistant_message": "The checksum is verified nightly, per Ana."})
    assert "retain" in stop["hookSpecificOutput"]["additionalContext"]  # the answer is out, so it asks once
    stop = hook(mind, {"hook_event_name": "Stop", "session_id": "s1", "prompt_id": "t9", "stop_hook_active": True})
    assert stop == {"continue": True}
    assert retention._visible_turn(mind, mind.test_turn) is None
    assert not list((mind.home / "turns").glob("*.json"))


def test_speaker_and_self_aliases_resolve_from_the_host_not_the_model(mind):
    prompt(mind, "Our offsite copy of Marigold is kept in Leeds.", participant="dara")
    named = retain(mind, "The Marigold offsite copy is in Leeds.", "experience", "user",
                             {"intentionality": "recovery location"}, quote="offsite copy of Marigold is kept in Leeds")
    assert named["status"] == "retained"
    assert any(r["attribution"] == "dara" for r in retention.retained(mind))
    unquoted = retain(mind, "Someone said something.", "experience", "speaker", {"intentionality": "x"})
    assert unquoted["status"] == "refused" and "speaker" in unquoted["reason"]
    own = retain(mind, "Is the Leeds copy tested?", "question", "Abigail", {"substantiation": "gap"})
    assert own["status"] == "retained"
    reply = prompt(mind, "Anything else?", participant="dara", turn="t5")
    assert "current speaker is dara" in reply["hookSpecificOutput"]["additionalContext"]


def test_a_speaker_corrects_what_the_same_source_told_them(mind):
    prompt(mind, "The electrician told me the fuse is 100 amps.", participant="dara")
    first = retain(mind, "The fuse is 100 amps.", "experience", "speaker", {"consequentiality": "Limits the load."},
                   quote="The electrician told me the fuse is 100 amps.", reported_source="the electrician")
    prompt(mind, "Sorry, the electrician now says 60.", participant="dara", turn="t2")
    mended = retain(mind, "The fuse is 60 amps.", "experience", "speaker", {"dissonance": "It was 100."},
                    quote="the electrician now says 60", reported_source="The electrician", supersedes=first["reference"][1])
    assert mended["reference"][1:] == [first["reference"][1], 2]


def test_prose_grounds_are_refused_with_guidance_not_an_exception(mind):
    prompt(mind, "Review the scheduled job.")
    result = retain(mind, "The job should keep running.", "inference", "self", {"intentionality": "x"},
                              grounds=["ben (T6) asked to disable the nightly job"])
    assert result["status"] == "refused" and "record keys" in result["reason"]


def test_attribution_is_optional_and_relayed_claims_keep_the_intermediary(mind):
    prompt(mind, "I was told by Jules that the check run was cancelled.", participant="")
    params = ("Jules reportedly said the check run was cancelled.", "experience", "speaker",
              {"substantiation": "reported rather than witnessed"})
    assert retain(mind, *params, quote="Jules that the check run was cancelled", reported_source="Jules")["status"] == "retained"
    stored, = retention.retained(mind)
    assert stored["attribution"] is None
    assert stored["reported_source"] == "Jules"
    original = stored["key"]
    earlier = mind.test_turn
    prompt(mind, "I personally ran and signed the scheduled check.", participant="maya", turn="t2")
    assert retain(mind, *params, quote="Jules that the check run was cancelled")["status"] == "refused"
    assert retain(mind, *params, quote="Jules that the check run was cancelled", turn=earlier)["status"] == "refused"
    result = retain(mind, "Maya says she ran and signed the scheduled check.", "experience", "speaker",
                    {"dissonance": "contrary account"}, quote="I personally ran and signed the scheduled check.",
                    relates=[{"key": original, "relation": "contradicts"}])
    assert result["status"] == "retained"


def test_retention_cannot_replace_manually_captured_source(mind):
    mind.capture("manual", "Maintained by the operator.")
    prompt(mind, "A different report came in.")
    assert retain(mind, "A different report came in.", "experience", "speaker",
                  {"intentionality": "review"}, quote="A different report came in.",
                  supersedes="manual")["status"] == "refused"


def test_retention_extends_the_current_strict_contract_without_inheriting_drafts(mind):
    from abigail.interactive import ADMIN, MEMORY

    tz, engine = mind.open()
    types = {"asset": {"attributes": {"name": {"type": "string", "required": True}}}}
    with engine.edit(ADMIN, engine.revision(ADMIN, MEMORY)) as change:
        remote = change.contract("labels-contract", "labels", (tz.Rule("aliases", "label", "label"),),
                                 types={"label": {}})
        accepted = change.contract("asset-contract", MEMORY,
                                   (tz.Rule("labelled", "asset", "label", object_scope="labels"),),
                                   types=types, references={"labels": remote})
        change.adopt_contract(MEMORY, accepted)
        change.contract("draft-contract", MEMORY, (tz.Rule("draft", "asset", "asset"),), types=types)

    prompt(mind, "Restore verification failed on Friday.")
    result = retain(mind, "Restore verification failed on Friday.", "experience", "speaker",
                    {"consequentiality": "changes confidence in recovery"}, quote="Restore verification failed")
    linked = retain(mind, "Completion and recoverability need separate checks.", "inference", "self",
                    {"discrimination": "distinguishes the checks"}, grounds=[result["reference"][1]],
                    relates=[{"key": result["reference"][1], "relation": "refines"}])
    assert linked["status"] == "retained"
    with engine.edit(ADMIN, engine.revision(ADMIN, MEMORY)) as change:
        adopted = change.adopted_contract(MEMORY)
        assert adopted["references"] == {"labels": remote.data()}
        assert adopted["rules"]["labelled"]["object_scope"] == "labels"
        assert "draft" not in adopted["rules"]
        assert adopted["types"]["asset"] == types["asset"]


def test_same_statement_develops_on_new_grounds_and_graph_path(mind):
    prompt(mind, "The recovery path has a test log.")
    mind.capture("recovery-approval", "Dual signoff remains an independent contingency.")
    mind.capture("lab-run", "The first failed checksum came from a disposable test.")
    terms = ("Checksum validation is incomplete.", "inference", "self",
             {"substantiation": "Recovery evidence is incomplete."})
    first = retain(mind, *terms, grounds=["lab-run"])
    assert first["status"] == "retained"
    assert retain(mind, *terms, grounds=["lab-run"])["status"] == "unchanged"
    developed = retain(mind, *terms, grounds=["recovery-approval"],
                       relates=[{"key": "recovery-approval", "relation": "contradicts"}],
                       context="Only for the disposable rehearsal")
    assert developed["status"] == "developed"
    _, key, revision = developed["reference"]
    assert revision == 2
    tz, engine = mind.open()
    historical = json.loads(engine.read("host", tz.Ref("source", key + "-record", 1))["text"])
    assert historical["grounds"] == [["source", "lab-run", 1]]
    item, = retention.retained(mind)
    assert item["grounds"] == [["source", "lab-run", 1], ["source", "recovery-approval", 1]]
    assert item["context"] == "Only for the disposable rehearsal"
    fresh = prompt(mind, "Where does checksum validation stand?", session="new", turn="new")
    context = fresh["hookSpecificOutput"]["additionalContext"]
    assert all(value in context for value in ("Dual signoff", '"relationship"', "u_contradicts", '"sha256"', "applicability"))


def test_corrections_index_new_wording_and_keep_reappearing_old_report_historical(mind):
    terms = ("experience", "speaker", {"consequentiality": "Changes the recovery decision."})
    prompt(mind, "I observed 30 days of retention.")
    first = retain(mind, "Observed 30 days of retention.", *terms, quote="I observed 30 days of retention.")
    key = first["reference"][1]
    prompt(mind, "Correction: I observed 45 days of retention.", turn="t2")
    fixed = retain(mind, "Observed 45 days of retention.", *terms, quote="I observed 45 days of retention.",
                   supersedes=key)
    assert fixed["status"] == "corrected"
    assert retain(mind, "Observed 45 days of retention.", *terms,
                  quote="I observed 45 days of retention.")["reference"] == fixed["reference"]
    prompt(mind, "I observed 30 days of retention.", turn="t3")
    old = retain(mind, "Observed 30 days of retention.", *terms, quote="I observed 30 days of retention.")
    assert old == {"status": "unchanged", "reference": first["reference"]}
    prompt(mind, "I independently counted 30 days on the cold tier.", participant="ben", turn="t4")
    assert retain(mind, "Observed 30 days of retention.", *terms, quote="I independently counted 30 days",
                  supersedes=key)["status"] == "refused"
    assert retain(mind, "Observed 30 days of retention.", *terms, quote="I independently counted 30 days",
                  relates=[{"key": key, "relation": "contradicts"}])["status"] == "retained"


def test_concept_survives_rewording_and_unknown_observations_can_add_ground(mind):
    terms = ("experience", "speaker", {"discrimination": "Separates two evidence sources."})
    prompt(mind, "The first independent test reported a mismatch.", participant="")
    first = retain(mind, "A mismatch was reported.", *terms, quote="The first independent test reported a mismatch.")
    prompt(mind, "A separate rehearsal also reported a mismatch.", participant="", session="s2", turn="t2")
    second = retain(mind, "A mismatch was reported.", *terms, quote="A separate rehearsal also reported a mismatch.")
    assert second["status"] == "developed"
    assert second["reference"][1] == first["reference"][1]
    report, = retention.retained(mind)
    assert report["attribution"] is None and len(report["quotes"]) == 2
    idea = ("inference", "self", {"discrimination": "Separates reporting from repeatability."})
    initial = retain(mind, "Agreement alone leaves repeatability untested.", *idea, concept="recovery.repeatability",
                     grounds=[second["reference"][1]])
    again = retain(mind, "Consensus does not demonstrate reproducibility.", *idea, concept="recovery.repeatability",
                   grounds=[second["reference"][1]])
    assert again == {"status": "unchanged", "reference": initial["reference"]}


def test_optional_visible_attention_and_durable_inquiry(mind, monkeypatch):
    roots = [os.environ.get(f"ABIGAIL_M2_{supplier}_ROOT") for supplier in ("MAHALATH", "DEBORAH")]
    if not all(roots):
        pytest.skip("Supply the exact Mahalath and Deborah checkouts.")
    from abigail.native_cognition import select_inquiry
    from abigail.optional import MAHALATH, MEANINGS, _load

    _, engine = mind.open()
    with engine.edit("host", engine.revision("host", MEANINGS)) as change:
        change.grant("interactive", MEANINGS, {"read"})
    lexicon = _load("mahalath.tirzah_intake", Path(roots[0]), MAHALATH).TirzahLexicon(engine, "host", MEANINGS)
    lexicon.configure()
    definition = lexicon.record_input("fixture-definition", "A countersignature requires an independent reviewer.")
    lexicon.admit("countersignature", "independent reviewer sign-off",
                  lexicon.occurrences(definition, "countersignature", "restart"))
    monkeypatch.setenv("ABIGAIL_HOOK_MAHALATH", roots[0])
    reply = prompt(mind, "The countersignature only appeared on the earlier worksheet.")
    assert "independent reviewer sign-off" in reply["hookSpecificOutput"]["additionalContext"]
    Q = "Would an independent reviewer sign the revised worksheet?"
    q = retain(mind, Q, "question", "self", {"substantiation": "No review of the revision."})
    key = q["reference"][1]
    deferred = select_inquiry(mind, Path(roots[1]), key=key, turn=mind.test_turn, capacity=1, grounds=[], quote="",
                             judgement={"decision": "defer", "dimensions": {"discrimination": "Need an independent review."},
                                        "reopen_when": "A dated review for the revised worksheet appears."})
    assert deferred["status"] == "retained"
    assert "dated review" in next(r for r in retention.retained(mind) if r["concept"])["context"]
    reopen = {"decision": "reopen", "dimensions": {"substantiation": "Revision is independently reviewed."},
              "trigger": "A signed revision appeared"}
    assert select_inquiry(mind, Path(roots[1]), key=key, turn=mind.test_turn, capacity=1,
                          grounds=[], quote="", judgement=reopen)["status"] == "refused"
    prompt(mind, "A signed revision appeared in the independent review log.", session="next", turn="t2")
    opened = select_inquiry(mind, Path(roots[1]), key=key, turn=mind.test_turn, capacity=1,
                           grounds=[], quote="A signed revision appeared", judgement=reopen)
    assert opened["status"] == "developed" and opened["reference"][1] == deferred["reference"][1]
    assert len([r for r in retention.retained(mind) if r["concept"]]) == 1


def test_verified_supplier_update_keeps_memory_and_retention_policy(mind, tmp_path):
    mind.capture("operator-note", "A surviving revision.")
    prior = mind.profile.read_bytes()
    with pytest.raises((ValueError, subprocess.CalledProcessError)):
        mind.upgrade_suppliers(tmp_path / "absent", Path(KETURAH))
    assert mind.profile.read_bytes() == prior
    mind.upgrade_suppliers(Path(TIRZAH), Path(KETURAH))
    assert retention.settings(mind) == {"enabled": True, "domain": DOMAIN}
    assert mind.recall("surviving")["candidates"][0]["source"] == ["source", "operator-note", 1]


def test_native_inquiry_tool_contract_is_explicit_and_read_only_config_cannot_write(mind):
    root = os.environ.get("ABIGAIL_M2_DEBORAH_ROOT")
    if not root:
        pytest.skip("Supply the exact Deborah checkout.")
    request = {"jsonrpc": "2.0", "id": 1, "method": "tools/list"}
    command = mind.command("mcp")
    got = subprocess.run([*command, "--deborah-root", root], input=json.dumps(request) + "\n",
                         text=True, capture_output=True, check=True).stdout
    offered = {tool["name"]: tool for tool in json.loads(got)["result"]["tools"]}
    schema = offered["abigail.select_inquiry"]["inputSchema"]
    assert set(schema["required"]) == {"key", "decision", "dimensions", "capacity", "turn"}
    assert "reopen_when" in schema["properties"] and "trigger" in schema["properties"]
    settings = mind.claude_config()["mcpServers"]["abigail"]
    got = subprocess.run([settings["command"], *settings["args"]], input=json.dumps(request) + "\n",
                         text=True, capture_output=True, check=True).stdout
    assert [tool["name"] for tool in json.loads(got)["result"]["tools"]] == ["abigail.recall"]
