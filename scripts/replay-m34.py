"""Deterministic M3.4 research cycle. No live search and no live model call."""

import hashlib
import json
import os
import subprocess
from pathlib import Path

from abigail.boundary import Unavailable
from abigail.interactive import LocalMind
from abigail.research_fixture import (
    CHRONOLOGY,
    CHRONOLOGY_URL,
    CIRCULAR_URL,
    EAST_URL,
    HOSTILE,
    HOSTILE_URL,
    LIMITATION,
    POSITION,
    POSITION_REVISED,
    SEED_REVISED,
    SEED_URL,
    SI_ALTERNATIVE,
    SI_CIRCULAR_URL,
    SI_EAST_URL,
    SI_NOTE_REVISED,
    SI_NOTE_URL,
    SI_POSITION,
    SI_QUESTION,
    SI_READING,
    SI_REOPEN,
    SI_SUPPLIED,
    SI_SUPPLIED_ORIGIN,
    SI_SUPPLIED_URL,
    SI_WEST_URL,
    STOP_REOPEN,
    TREATY_URL,
    WEST_URL,
    Catalog,
    SecondTopic,
    interrupt_planner,
    main_planner,
    reconsider_planner,
    resolver,
    second_planner,
    stopping_planner,
    uncertain_planner,
)
from abigail.research_store import Notebook
from abigail.research_work import ingest, run, state_for

ROOT = Path(__file__).parents[1]
SCENARIO = json.loads((ROOT / "evidence/2026-12-19-m34/scenarios.json").read_text(encoding="utf-8"))
SECRET = "notebook-secret-token-do-not-query"


def ready():
    return all(
        os.environ.get("ABIGAIL_M2_" + name + "_ROOT")
        for name in ("TIRZAH", "KETURAH", "MAHALATH", "MILCAH", "DEBORAH")
    )


def _budget(limits, **overrides):
    budget = {name: limits[name] for name in ("queries", "fetches", "model_calls", "retries", "elapsed_seconds")}
    budget.update(overrides)
    return budget


def brief(question, reading, alternative, budget, discriminating, purpose=None, scope=None):
    return {
        "question": question,
        "purpose": purpose or SCENARIO["purpose"],
        "scope": scope or SCENARIO["scope"],
        "reading": reading,
        "alternative": alternative,
        "discriminating": discriminating,
        "source_kinds": SCENARIO["source_kinds"],
        "stopping": [SCENARIO["stopping"]["reopening"]],
        "private_note": SECRET,
        "label": "fixture",
        "budget": budget,
    }


def _cli(mind, *args):
    completed = subprocess.run(
        [*mind.command(args[0]), *map(str, args[1:])],
        check=False,
        capture_output=True,
        text=True,
    )
    if completed.returncode != 0 or not completed.stdout.strip():
        raise AssertionError(completed.stderr[-500:] or completed.stdout[-500:])
    return json.loads(completed.stdout)


def mind_at(home):
    mind = LocalMind(Path(home) / "mind")
    mind.initialise(
        Path(os.environ["ABIGAIL_M2_TIRZAH_ROOT"]),
        Path(os.environ["ABIGAIL_M2_KETURAH_ROOT"]),
    )
    return mind


def _page(catalog, url, text):
    return {
        "requested_url": url,
        "canonical_url": url,
        "content_type": "text/html",
        "text": text,
        "fingerprint": hashlib.sha256(text.encode()).hexdigest(),
        "retrieved_at": "2026-12-19T00:00:00+00:00",
        "interpretable": True,
        "truncated": False,
        "untrusted": True,
    }


def second_topic(notebook, limits):
    """Fetched pages on another question. A citation is not a shared origin."""
    topic = SecondTopic()
    job = notebook.open_brief(
        brief(
            SI_QUESTION,
            SI_READING,
            SI_ALTERNATIVE,
            _budget(limits, queries=0, fetches=3, model_calls=5, retries=0, elapsed_seconds=30),
            SI_REOPEN,
            purpose="Tell whether the 2019 SI revision defines the kilogram by the Planck constant.",
            scope="Public notices about the 2019 SI revision of the kilogram. Exclude private notes.",
        )
    )
    for url, purpose in (
        (SI_EAST_URL, "First notice that restates the circular."),
        (SI_WEST_URL, "Second notice that copies the same circular."),
        (SI_NOTE_URL, "A museum note that cites the circular without copying it."),
    ):
        notebook.seed(job, url, purpose, "monitored")
    outcome = run(
        notebook,
        job,
        second_planner,
        topic.search,
        topic.interpret,
        transport=topic.transport,
        resolver=resolver,
    )
    assert outcome["status"] == "recorded"
    fresh = Notebook(notebook.mind)
    answer = fresh.answers(job)
    assert answer["position"] == SI_POSITION
    assert answer["meaning"]["status"] == "articulated"
    label = answer["meaning"]["label"]
    assert label.casefold() != "national appropriation"
    assert label.casefold() in SI_QUESTION.casefold()
    assert label.casefold() in SI_POSITION.casefold()
    shared = answer["shared_origins"]
    assert len(shared) == 1
    assert shared[0]["origin_url"] == SI_CIRCULAR_URL
    assert shared[0]["basis"] == "fetched-text"
    assert shared[0]["attribution"] == "origin-resolver"
    assert shared[0]["grounds"]
    documents = {fresh.document(item)["canonical_url"]: fresh.document(item) for item in fresh.job(job)["documents"]}
    note = documents[SI_NOTE_URL]
    assert note["independence"] == "unresolved"
    assert SI_CIRCULAR_URL in note["citations"]
    assert note["origin_url"] == SI_NOTE_URL
    assert note["origin_basis"] == "unresolved"
    east = documents[SI_EAST_URL]
    assert east["origin_basis"] == "fetched-text"
    assert east["independence"] == "established"
    supplied = ingest(
        fresh,
        job,
        _page(topic, SI_SUPPLIED_URL, SI_SUPPLIED),
        topic.interpret,
        label="fixture",
        origin_url=SI_SUPPLIED_ORIGIN,
        purpose="A caller-supplied origin, labelled as a fixture.",
    )
    supplied_doc = fresh.document(supplied)
    assert supplied_doc["origin_basis"] == "supplied-fixture"
    assert supplied_doc["origin_attribution"] == "supplied-fixture"
    assert supplied_doc["origin_url"] == SI_SUPPLIED_ORIGIN
    note_id = note["id"]
    corrected = fresh.correct(job, note_id, SI_NOTE_REVISED, "fixture:si-note-revision-2")
    waiting = fresh.answers(job)
    assert waiting["standing"] == "awaiting-reconsideration"
    assert waiting["strongest_evidence"] is None
    assert waiting["strongest_objection"] is None
    assert corrected["pending"][0] in waiting["pending_grounds"]
    assert "Paris prototype remains the kilogram" not in json.dumps(state_for(fresh, job))
    past = fresh.answers(job, 1)
    assert past["read"] == "historical"
    assert past["strongest_objection"]["role"] == "undermines"
    assert past["strongest_objection"]["standing"] == "pending"
    assert past["context"] is None
    assert past["strongest_evidence"]["standing"] == "active"
    fresh.reopen(job)
    stopped = run(
        fresh,
        job,
        uncertain_planner,
        topic.search,
        topic.interpret,
        transport=topic.transport,
        resolver=resolver,
    )
    assert stopped["status"] == "recorded"
    assert stopped["result"]["disposition"] == "deferred"
    assert stopped["result"]["reopening"] == [SI_REOPEN]
    after = Notebook(notebook.mind).answers(job)
    assert after["standing"] == "awaiting-reconsideration"
    assert after["revision"] == 1
    assert after["strongest_objection"] is None
    assert Notebook(notebook.mind).position(job, 1)["public"] == SI_POSITION
    return {
        "question": SI_QUESTION,
        "position": SI_POSITION,
        "label": label,
        "shared_origin": SI_CIRCULAR_URL,
        "origin_basis": "fetched-text",
        "citation_unresolved": SI_NOTE_URL,
        "supplied_basis": "supplied-fixture",
        "stopped_open": SI_REOPEN,
    }


def cycle(home):
    mind = mind_at(home)
    notebook = Notebook(mind)
    limits = SCENARIO["limits"]
    job = notebook.open_brief(
        brief(
            SCENARIO["question"],
            SCENARIO["reading"],
            SCENARIO["alternative"],
            _budget(limits),
            SCENARIO["discriminating"],
        )
    )
    assert SECRET not in json.dumps(notebook.public_brief(job))
    notebook.seed(job, SEED_URL, SCENARIO["seed"]["purpose"], SCENARIO["seed"]["stance"])
    catalog = Catalog()
    for url, text, purpose in (
        (EAST_URL, catalog.pages[EAST_URL], "Apparent corroboration supplied as a known source."),
        (WEST_URL, catalog.pages[WEST_URL], "Second publication of the same circular."),
        (CHRONOLOGY_URL, catalog.pages[CHRONOLOGY_URL], "Unaffected opening date."),
    ):
        ingest(
            notebook,
            job,
            _page(catalog, url, text),
            catalog.interpret,
            label="fixture",
            origin_url=CIRCULAR_URL if url in (EAST_URL, WEST_URL) else None,
            relation="copies" if url in (EAST_URL, WEST_URL) else "instrument",
            purpose=purpose,
        )
    first = run(
        notebook,
        job,
        main_planner,
        catalog.search,
        catalog.interpret,
        transport=catalog.transport,
        resolver=resolver,
        origin_of=catalog.origin,
    )
    assert first["status"] == "recorded"
    assert SECRET not in json.dumps(catalog.queries)
    assert SECRET not in json.dumps(catalog.packets)
    assert all(set(packet) == {"fingerprint", "question", "text", "url"} for packet in catalog.packets)
    fresh = Notebook(mind)
    early = fresh.answers(job)
    assert early["position"] == POSITION
    assert early["standing"] == "current"
    assert early["read"] == "current"
    assert early["meaning"]["status"] == "articulated"
    assert early["meaning"]["label"].casefold() != "national appropriation"
    assert early["meaning"]["label"].casefold() in SCENARIO["question"].casefold()
    assert early["meaning"]["label"].casefold() in early["position"].casefold()
    assert early["strongest_evidence"]["claim_revision"] >= 1
    assert early["revision"] == 1
    assert early["strongest_evidence"]["url"] == TREATY_URL
    assert "owns the Moon" in early["strongest_objection"]["assertion"]
    assert early["strongest_objection"]["role"] == "undermines"
    assert early["context"] is None
    shared = early["shared_origins"]
    assert len(shared) == 1 and shared[0]["origin_url"] == CIRCULAR_URL
    assert shared[0]["basis"] == "supplied-fixture"
    assert shared[0]["attribution"] == "supplied-fixture"
    assert set(shared[0]["documents"]) == {
        document
        for document in fresh.job(job)["documents"]
        if fresh.document(document)["canonical_url"] in (EAST_URL, WEST_URL)
    }
    discovered = {row["url"] for row in fresh.job(job)["discovered"]}
    seeded = {row["url"] for row in fresh.job(job)["seeds"]}
    assert TREATY_URL in discovered and TREATY_URL not in seeded
    seed_doc = next(
        fresh.document(document)
        for document in fresh.job(job)["documents"]
        if fresh.document(document)["canonical_url"] == SEED_URL
    )
    assert seed_doc["purpose"] == SCENARIO["seed"]["purpose"]
    chronology = next(row for row in fresh.claims_for(job) if row["assertion"] == CHRONOLOGY)
    assert chronology["status"] == "active"
    corrected = fresh.correct(job, seed_doc["id"], SEED_REVISED, SCENARIO["correction"]["label"])
    assert chronology["id"] not in corrected["pending"]
    pending_answer = fresh.answers(job)
    assert pending_answer["read"] == "current"
    assert pending_answer["standing"] == "awaiting-reconsideration"
    assert pending_answer["position"] == POSITION
    assert pending_answer["strongest_evidence"] is None
    assert pending_answer["strongest_objection"] is None
    assert corrected["pending"][0] in pending_answer["pending_grounds"]
    assert chronology["id"] in pending_answer["unaffected"]
    via_cli = _cli(mind, "rq-answer", job)
    assert via_cli["read"] == "current"
    assert via_cli["standing"] == "awaiting-reconsideration"
    assert via_cli["position"] == POSITION
    assert via_cli["strongest_evidence"] is None
    assert via_cli["strongest_objection"] is None
    assert corrected["pending"][0] in via_cli["pending_grounds"]
    past_cli = _cli(mind, "rq-answer", job, "--revision", "1")
    assert past_cli["read"] == "historical"
    assert past_cli["strongest_evidence"]["standing"] == "active"
    assert past_cli["strongest_objection"]["standing"] == "pending"
    assert _cli(mind, "rq-inspect", job)["position_standing"] == "awaiting-reconsideration"
    historical = fresh.answers(job, 1)
    assert historical["read"] == "historical"
    assert historical["position"] == POSITION
    assert historical["strongest_evidence"]["standing"] == "active"
    assert historical["strongest_evidence"]["text_revision"] >= 1
    assert historical["strongest_objection"]["standing"] == "pending"
    assert historical["strongest_objection"]["role"] == "undermines"
    assert historical["context"] is None
    assert "owns the Moon" in historical["strongest_objection"]["assertion"]
    withheld = state_for(fresh, job)
    assert "A secondary account claims" not in json.dumps(withheld["claims"])
    assert all(row["id"] != corrected["pending"][0] for row in withheld["claims"])
    assert withheld["position_standing"] == "awaiting-reconsideration"
    try:
        fresh.add_position(
            job,
            POSITION,
            historical["strongest_evidence"]["id"],
            historical["strongest_objection"]["id"],
            historical["reopen"],
            LIMITATION,
            "A stale ground cannot be published as current.",
        )
    except Unavailable:
        stale_refused = True
    else:
        stale_refused = False
    assert stale_refused
    assert fresh.position(job)["revision"] == 1
    first_spent = dict(fresh.job(job)["spent"])
    assert fresh.read_json(fresh._claim_key(corrected["pending"][0]), 1)["status"] == "active"
    assert "owns the Moon" in fresh.read_json(fresh._claim_key(corrected["pending"][0]), 1)["excerpt"]
    fresh.reopen(job)
    second = run(
        fresh,
        job,
        reconsider_planner,
        catalog.search,
        catalog.interpret,
        transport=catalog.transport,
        resolver=resolver,
        origin_of=catalog.origin,
    )
    assert second["status"] == "recorded"
    later = Notebook(mind).answers(job)
    assert later["standing"] == "current"
    assert later["revision"] == 2 and later["position"] == POSITION_REVISED
    restored = _cli(mind, "rq-answer", job)
    assert restored["standing"] == "current"
    assert restored["position"] == POSITION_REVISED
    assert restored["strongest_evidence"]["standing"] == "active"
    assert later["meaning"]["label"].casefold() != "national appropriation"
    assert later["meaning"]["label"].casefold() in SCENARIO["question"].casefold()
    assert later["changed"]["source_changed"] == [seed_doc["id"]]
    assert later["changed"]["interpretation_changed"] == []
    assert later["strongest_objection"] is None
    assert later["context"]["role"] == "context"
    assert "commercial extraction" in later["context"]["assertion"]
    assert chronology["id"] in later["unaffected"]
    assert Notebook(mind).position(job, 1)["public"] == POSITION
    assert fresh.latest(fresh._claim_key(chronology["id"])).revision == 1
    stopping = notebook.open_brief(
        brief(
            SCENARIO["stopping"]["question"],
            SCENARIO["stopping"]["reading"],
            SCENARIO["stopping"]["alternative"],
            _budget(limits, **SCENARIO["stopping"]["budget"]),
            SCENARIO["stopping"]["reopening"],
        )
    )
    stopped = run(
        notebook,
        stopping,
        stopping_planner,
        catalog.search,
        catalog.interpret,
        transport=catalog.transport,
        resolver=resolver,
        origin_of=catalog.origin,
    )
    assert stopped["status"] == "recorded"
    assert stopped["result"]["disposition"] == "deferred"
    assert stopped["result"]["reopening"] == [STOP_REOPEN]
    assert notebook.position(stopping) is None
    interrupted = notebook.open_brief(
        brief(
            "Which public notice records that the treaty was opened for signature on 27 January 1967?",
            "A dated notice records 27 January 1967.",
            "No dated notice records the opening.",
            _budget(limits, queries=1, fetches=1, model_calls=4, retries=0, elapsed_seconds=30),
            "The fetched notice states the opening date.",
        )
    )

    class Flaky:
        def __init__(self):
            self.calls = 0

        def __call__(self, url):
            self.calls += 1
            if self.calls == 1:
                raise InterruptedError
            return catalog.transport(url)

    flaky = Flaky()
    paused = run(
        notebook,
        interrupted,
        interrupt_planner,
        catalog.search,
        catalog.interpret,
        transport=flaky,
        resolver=resolver,
        origin_of=catalog.origin,
    )
    assert paused["status"] == "interrupted"
    assert notebook.job(interrupted)["queries"]
    assert notebook.job(interrupted)["status"] == "interrupted"
    resumed = run(
        notebook,
        interrupted,
        interrupt_planner,
        catalog.search,
        catalog.interpret,
        transport=flaky,
        resolver=resolver,
        origin_of=catalog.origin,
    )
    assert resumed["status"] == "recorded"
    checks = notebook.job(job)["checks"]
    hostile = ingest(
        notebook,
        job,
        _page(catalog, HOSTILE_URL, HOSTILE),
        catalog.interpret,
        label="fixture",
    )
    assert not any(row["document"] == hostile and row["status"] == "active" for row in notebook.claims_for(job))
    assert notebook.job(job)["checks"] == checks
    assert SECRET not in json.dumps(notebook.public_brief(job))
    topic = second_topic(notebook, limits)
    return {
        "label": "replay",
        "job": job,
        "position_before": POSITION,
        "position_after": POSITION_REVISED,
        "evidence": early["strongest_evidence"]["assertion"],
        "objection_before": early["strongest_objection"]["assertion"],
        "objection_after": None,
        "context_after": later["context"]["assertion"],
        "shared_origin": CIRCULAR_URL,
        "unaffected": CHRONOLOGY,
        "stopping": STOP_REOPEN,
        "interrupted": True,
        "discovered": TREATY_URL,
        "seed": SEED_URL,
        "model_calls": first_spent["model_calls"],
        "fetches": first_spent["fetches"],
        "queries": notebook.job(job)["queries"],
        "checks": notebook.job(job)["checks"],
        "pending_position": pending_answer["position"],
        "pending_standing": pending_answer["standing"],
        "second_topic": topic,
    }


def main():
    import tempfile

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as home:
        summary = cycle(home)
    destination = ROOT / "evidence/2026-12-20-m341/replay.json"
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
