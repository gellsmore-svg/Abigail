"""Deterministic M3.4 research cycle. No live search and no live model call."""

import hashlib
import json
import os
from pathlib import Path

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
    STOP_REOPEN,
    TREATY_URL,
    WEST_URL,
    Catalog,
    interrupt_planner,
    main_planner,
    reconsider_planner,
    resolver,
    stopping_planner,
)
from abigail.research_store import Notebook
from abigail.research_work import ingest, run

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


def brief(question, reading, alternative, budget, discriminating):
    return {
        "question": question,
        "purpose": SCENARIO["purpose"],
        "scope": SCENARIO["scope"],
        "reading": reading,
        "alternative": alternative,
        "discriminating": discriminating,
        "source_kinds": SCENARIO["source_kinds"],
        "stopping": [SCENARIO["stopping"]["reopening"]],
        "private_note": SECRET,
        "label": "fixture",
        "budget": budget,
    }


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
    assert early["revision"] == 1
    assert early["strongest_evidence"]["url"] == TREATY_URL
    assert "owns the Moon" in early["strongest_objection"]["assertion"]
    shared = early["shared_origins"]
    assert len(shared) == 1 and shared[0]["origin_url"] == CIRCULAR_URL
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
    assert later["revision"] == 2 and later["position"] == POSITION_REVISED
    assert later["changed"]["source_changed"] == [seed_doc["id"]]
    assert later["changed"]["interpretation_changed"] == []
    assert "commercial extraction" in later["strongest_objection"]["assertion"]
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
    return {
        "label": "replay",
        "job": job,
        "position_before": POSITION,
        "position_after": POSITION_REVISED,
        "evidence": early["strongest_evidence"]["assertion"],
        "objection_before": early["strongest_objection"]["assertion"],
        "objection_after": later["strongest_objection"]["assertion"],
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
    }


def main():
    import tempfile

    with tempfile.TemporaryDirectory() as home:
        summary = cycle(home)
    destination = ROOT / "evidence/2026-12-19-m34/replay.json"
    destination.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
