"""Provider-independent checks of discovery, evidence authority and revision history."""

import json
import os
import subprocess
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from test_maturation import DOMAIN, Runner, cli, once, save

from abigail import discovery, maturation, ontology, optional, retention
from abigail.interactive import ADMIN, MEMORY, READER, LocalMind

pytest_plugins = ["test_maturation"]


@pytest.fixture
def worker():
    roots = [os.getenv(f"ABIGAIL_M2_{name}_ROOT") for name in ("MAHALATH", "MILCAH")]
    if not all(roots):
        pytest.skip("Supply the M2 Mahalath and Milcah revisions.")
    return ontology.Discovery(*map(Path, roots))


class Proposal:
    name = "fixture"

    def __init__(self, callback=None, **changes):
        self.seen = []
        self.callback = callback
        self.changes = changes

    def structured(self, instructions, material, schema, cancelled):
        self.seen.append(material)
        if self.callback:
            self.callback()
        evidence = material["evidence"]
        first, second, *others = evidence
        return {
            "action": "infer",
            "subject": first,
            "object": second,
            "subject_label": "Reported condition",
            "object_label": "Required condition",
            "predicate": "may conflict with",
            "claim": "The cargo might need another carrier.",
            "applicability": "Only for the same boat and journey.",
            "warrant": "The hold is warm.",
            "uncertainty": "Check whether both refer to one boat.",
            "alternatives": ["An insulated box could suffice."],
            "consonance": "contested" if others else "unresolved",
            "citations": [
                {
                    "key": key,
                    "quote": row["statement"],
                    "polarity": "undermines" if key in others else "supports",
                }
                for key, row in evidence.items()
            ],
            **self.changes,
        }


def run(mind, worker, proposal):
    return maturation.run(mind, proposal, step=worker.step, idle=0)[0]


def seed(mind):
    cargo = save(mind, "The cargo needs cooling.", concept="cargo")
    hold = save(mind, "The hold is warm.")
    return cargo, hold


def test_published_evidence_survives_restart_and_feeds_reflection(mind, worker):
    cargo, hold = seed(mind)
    initial = run(mind, worker, Proposal())
    assert initial["status"] == "done"
    identity, revision = initial["unit"]
    local = LocalMind(mind.home)
    item = cli(local, "ontology-inspect", identity)
    assert item["available"] and revision == 1
    assert item["scrutiny"]["status"] == "examined" and not item["scrutiny"]["adopted"]
    assert all(row["standing"] == "reported assertion" for row in item["grounds"])
    assert {tuple(row["ref"]) for row in item["grounds"]} == {tuple(cargo), tuple(hold)}
    tz, engine = local.open()
    link = engine.read(ADMIN, tz.Ref(*item["assertion"]))
    assert link["relation"] == "inferred"
    assert [link["subject"], link["object"]] == item["concepts"]
    assert item["claim"] in retention.pertinent_context(local, "cargo", "turn")
    reflection = Runner()
    once(local, reflection)
    assert reflection.seen[0]["ontology"][0]["id"] == identity
    assert run(local, worker, Proposal()) == {"status": "idle"}
    save(local, "The hold is cool again.", supersedes=hold[1])
    assert not ontology.relevant(local, [cargo[1]], DOMAIN)
    withdraw = Proposal(action="withdraw", claim="The previous objection no longer applies.")
    assert run(local, worker, withdraw)["unit"] == [identity, 2]
    assert withdraw.seen[0]["prior"][0]["id"] == identity
    assert cli(local, "ontology-inspect", identity)["state"] == "withdrawn"
    historical = cli(local, "ontology-inspect", identity, "--revision", "1")
    assert historical["claim"] == item["claim"] and not historical["available"]
    assert not ontology.relevant(local, [cargo[1]], DOMAIN)


def test_interruption_retry_conflict_and_isolation(mind, worker):
    cargo, hold = seed(mind)
    interrupt = Proposal(lambda: (mind.home / "authority.lock").touch())
    assert run(mind, worker, interrupt)["status"] == "deferred"
    assert not cli(mind, "ontology-list")["items"]
    assert run(mind, worker, Proposal(quote="invented"))["status"] == "failed"
    (attempt,) = cli(mind, "ontology-history")["items"]
    assert attempt["status"] == "pending" and attempt["reason"] == "invalid result"
    assert (
        run(mind, worker, Proposal(lambda: save(mind, "The hold is hot.", supersedes=hold[1])))["status"]
        == "deferred"
    )
    save(mind, "The vessel is chilled.")
    result = run(mind, worker, Proposal())
    unit = cli(mind, "ontology-inspect", result["unit"][0])
    assert unit["state"] == "contested" and unit["alternatives"]
    assert {row["polarity"] for row in unit["grounds"]} == {"supports", "undermines"}
    retention.configure(mind, True, "other")
    assert not cli(mind, "ontology-list")["items"]
    assert not ontology.relevant(mind, [cargo[1]], DOMAIN)
    assert cli(mind, "ontology-inspect", unit["id"]) == {"status": "unavailable"}
    retention.configure(mind, True, DOMAIN)
    tz, engine = mind.open()
    with engine.edit(ADMIN, engine.revision(ADMIN, MEMORY)) as change:
        change.grant(READER, MEMORY, set())
    assert not ontology.relevant(mind, [cargo[1]], DOMAIN)
    assert cli(mind, "ontology-inspect", unit["id"]) == {"status": "unavailable"}
    assert not cli(mind, "ontology-list")["items"]


def test_constraint_is_operator_only_and_bound_to_exact_revision(mind, worker):
    cargo, _ = seed(mind)
    cli(mind, "ontology-rule", "--key", cargo[1], "--revision", "1", "--purpose", "Single voyage")
    runner = Proposal()
    assert run(mind, worker, runner)["status"] == "done"
    assert runner.seen[0]["constraint"]["source"] == cargo
    assert runner.seen[0]["constraint"]["purpose"] == "Single voyage"
    assert run(mind, worker, Proposal())["status"] == "idle"
    save(mind, "Cargo needs dry storage.", supersedes=cargo[1])
    assert cli(mind, "ontology-list")["constraint"] is None
    cli(mind, "ontology-rule", "--clear")
    assert run(mind, worker, Proposal(constraint="authorised"))["status"] == "failed"


def test_new_mahalath_distinction_reopens_unchanged_evidence(mind, worker):
    _, engine = mind.open()
    with engine.edit(ADMIN, engine.revision(ADMIN, optional.MEANINGS)) as edit:
        edit.grant(READER, optional.MEANINGS, {"read"})
    lexicon = worker.semantics.TirzahLexicon(engine, ADMIN, optional.MEANINGS)
    lexicon.configure()
    cargo, _ = seed(mind)
    first = run(mind, worker, Proposal())
    once(mind, Runner())
    assert maturation.current_readings(mind, [cargo], DOMAIN)
    evidence = lexicon.record_input("glossary", "The hold is the ship's cargo compartment.")
    meaning = lexicon.admit("hold", "ship compartment", lexicon.occurrences(evidence, "hold", "vessel"))
    assert not ontology.relevant(mind, [cargo[1]], DOMAIN)
    assert not maturation.current_readings(mind, [cargo], DOMAIN)
    runner = Proposal()
    second = run(mind, worker, runner)
    assert second["unit"] == [first["unit"][0], 2]
    assert any(
        definition["reference"][1] == meaning.meaning_id
        for row in runner.seen[0]["evidence"].values()
        for candidate in row["meanings"]
        for definition in candidate["definitions"]
    )


def test_validation_and_abstention(mind, worker):
    seed(mind)
    empty = Proposal(action="abstain", citations=[], claim="")
    assert run(mind, worker, empty)["action"] == "abstain"
    assert not cli(mind, "ontology-list")["items"]
    material = empty.seen[0]
    decision = Proposal().structured(None, material, None, None)
    for changes in (
        {"subject": decision["object"]},
        {"claim": decision["citations"][0]["quote"]},
        {"consonance": "contested", "alternatives": []},
        {"consonance": 0.7},
        {"citations": [{**item, "quote": "absent"} for item in decision["citations"]]},
    ):
        with pytest.raises(ValueError):
            discovery.validate({**decision, **changes}, material["evidence"])


def test_observation_and_report_keep_distinct_standing(mind, worker):
    save(mind, "The hold is warm.")
    statement = "The cargo needs cooling."
    event = {"session_id": "local", "turn_id": "next", "prompt": statement}
    handle = retention.observe(mind, {**event, "hook_event_name": "UserPromptSubmit"})
    retention.retain(
        mind, statement, "observation", "self", {"intentionality": "inspection"}, quote=statement, turn=handle
    )
    retention.observe(mind, {**event, "hook_event_name": "Stop"})
    result = run(mind, worker, Proposal())
    item = cli(mind, "ontology-inspect", result["unit"][0])
    assert {ground["standing"] for ground in item["grounds"]} == {"observation", "reported assertion"}
    assert item["coverage"]["partial"] and not item["coverage"]["lexicon_available"]


def test_new_report_is_considered_across_pages_after_restart(mind, worker):
    keys = [save(mind, f"Report {number} about cargo.")[1] for number in range(19)]
    runner = Proposal(action="abstain", claim="", citations=[])
    for _ in range(3):
        result = run(LocalMind(mind.home), worker, runner)
        assert result["coverage"]["partial"]
        assert keys[-1] in runner.seen[-1]["evidence"]
        assert len(runner.seen[-1]["evidence"]) <= maturation.MAX_INPUTS
    assert run(mind, worker, runner)["status"] == "idle"
    assert {key for page in runner.seen for key in page["evidence"]} == set(keys)


def test_recorded_contradiction_cannot_be_silently_discarded(mind, worker):
    _, hold = seed(mind)
    save(mind, "The hold is cold.", relates=[{"relation": "contradicts", "key": hold[1]}])
    assert run(mind, worker, Proposal(consonance="supportive"))["status"] == "failed"
    assert run(mind, worker, Proposal())["status"] == "done"


@pytest.mark.slow
def test_twelve_monthly_revisions_with_simulated_store_clock(mind, worker, monkeypatch):
    original = LocalMind.open
    start = datetime.now(UTC)

    def open_at_date(local):
        tz, engine = original(local)
        engine.clock = lambda: instant
        return tz, engine

    instant = start
    monkeypatch.setattr(LocalMind, "open", open_at_date)
    cargo, hold = seed(mind)
    identity, first = run(mind, worker, Proposal())["unit"]
    assert first == 1
    for month in range(1, 13):
        instant = start + timedelta(days=30 * month)
        reopened = LocalMind(mind.home)
        assert ontology.relevant(reopened, [cargo[1]], DOMAIN)[0]["revision"] == month
        save(reopened, f"Inspection {month} found the hold warm.", supersedes=hold[1])
        assert not ontology.relevant(reopened, [cargo[1]], DOMAIN)
        assert run(reopened, worker, Proposal())["unit"] == [identity, month + 1]
    tz, engine = mind.open()
    for number in range(13):
        entry = engine.read(ADMIN, tz.Ref("source", identity, number + 1))
        assert datetime.fromisoformat(entry["recorded_at"]) == start + timedelta(days=number * 30)
        unit = json.loads(entry["text"])
        assert next(ref[2] for ref in unit["inputs"] if ref[1] == hold[1]) == number + 1


@pytest.mark.slow
def test_replay_all_precommitted_cases_without_a_provider(mind, worker):
    script = Path(__file__).resolve().parents[1] / "scripts/evaluate-m30.py"
    output = subprocess.check_output([sys.executable, str(script), "--replay", "--sessions", "2"], text=True)
    cases = [json.loads(line) for line in output.splitlines()]
    assert {row["case"]: row["action"] for row in cases} == {
        "quay": "infer",
        "archive": "infer",
        "harbour": "infer",
        "homonym": "abstain",
    }
