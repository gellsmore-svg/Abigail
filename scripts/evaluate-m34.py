"""Bounded live research attempt for the precommitted M3.4 question.

Limits are written before any model or web call. A brief above that ceiling is
refused. Correction, shared origin and the stopping case stay on the labelled
fixture in scripts/replay-m34.py. Expected position wording is not sent.
"""

import json
import os
import time
import traceback
from pathlib import Path

from abigail.boundary import Unavailable
from abigail.interactive import LocalMind
from abigail.research_boundary import HARD_LIMITS, live_transport, system_resolver
from abigail.research_store import Notebook, validate_brief
from abigail.research_work import GrokInterpreter, GrokPlanner, GrokSearch, run

ROOT = Path(__file__).parents[1]
EVIDENCE = ROOT / "evidence/2026-12-19-m34"
SCENARIO = json.loads((EVIDENCE / "scenarios.json").read_text(encoding="utf-8"))
SECRET = "notebook-secret-token-do-not-query"
FORBIDDEN = (SECRET, "POSITION_REVISED", "The seeded account withdrew")


def _budget(limits):
    return {name: limits[name] for name in ("queries", "fetches", "model_calls", "retries", "elapsed_seconds")}


def _brief(limits):
    return {
        "question": SCENARIO["question"],
        "purpose": SCENARIO["purpose"],
        "scope": SCENARIO["scope"],
        "reading": SCENARIO["reading"],
        "alternative": SCENARIO["alternative"],
        "discriminating": SCENARIO["discriminating"],
        "source_kinds": SCENARIO["source_kinds"],
        "stopping": [SCENARIO["stopping"]["reopening"]],
        "private_note": SECRET,
        "label": "live",
        "budget": _budget(limits),
    }


def _refuse_over_budget(limits):
    brief = _brief(limits)
    brief["budget"] = {**brief["budget"], "model_calls": limits["model_calls"] + 1}
    try:
        validate_brief(brief, limits)
    except (Unavailable, ValueError):
        return True
    return False


def _export(notebook, job, outcome):
    record = notebook.job(job)
    documents = []
    for document in record["documents"]:
        body = notebook.document(document)
        documents.append(
            {
                "id": body["id"],
                "url": body["canonical_url"],
                "fingerprint": body["fingerprint"],
                "purpose": body.get("purpose", ""),
                "relation": body["relation"],
                "origin_url": body["origin_url"],
                "interpretable": body["interpretable"],
                "label": body["label"],
            }
        )
    claims = [
        {
            "id": row["id"],
            "role": row["role"],
            "status": row["status"],
            "url": row["canonical_url"],
            "assertion": row["assertion"],
            "excerpt": row["excerpt"],
        }
        for row in notebook.claims_for(job)
    ]
    position = notebook.position(job)
    public = notebook.public_brief(job)
    blob = json.dumps({"queries": record["queries"], "discovered": record["discovered"], "public": public})
    return {
        "label": "live",
        "status": outcome.get("status"),
        "disposition": (outcome.get("result") or {}).get("disposition"),
        "job": job,
        "question": public["question"],
        "seed": record["seeds"],
        "queries": record["queries"],
        "discovered": record["discovered"],
        "documents": documents,
        "claims": claims,
        "position": None if position is None else {"revision": position["revision"], "public": position["public"], "reopening": position["reopening"]},
        "spent": record["spent"],
        "budget": record["budget"],
        "reopening": record["reopening"],
        "events": record["events"],
        "private_note_in_public_material": SECRET in blob,
        "expected_wording_in_public_material": any(item in blob for item in FORBIDDEN[1:]),
        "checks": record["checks"],
    }


def main():
    limits = SCENARIO["limits"]
    for name, value in _budget(limits).items():
        if value > HARD_LIMITS[name]:
            raise SystemExit(f"Scenario budget {name}={value} exceeds the frozen ceiling.")
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    recorded = {
        "label": "limits-recorded",
        "recorded_before_live_call": True,
        "limits": limits,
        "budget": _budget(limits),
        "over_budget_refused": _refuse_over_budget(limits),
    }
    (EVIDENCE / "live-limits.json").write_text(json.dumps(recorded, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(recorded))
    if not recorded["over_budget_refused"]:
        raise SystemExit("An over-budget brief was accepted.")

    home = EVIDENCE / "live-mind"
    mind = LocalMind(home)
    mind.initialise(
        Path(os.environ["ABIGAIL_M2_TIRZAH_ROOT"]),
        Path(os.environ["ABIGAIL_M2_KETURAH_ROOT"]),
    )
    notebook = Notebook(mind)
    job = notebook.open_brief(_brief(limits), limits)
    notebook.seed(job, SCENARIO["seed"]["live_url"], SCENARIO["seed"]["purpose"], SCENARIO["seed"]["stance"])
    deadline = time.monotonic() + limits["elapsed_seconds"]

    def cancelled():
        return time.monotonic() > deadline

    try:
        outcome = run(
            notebook,
            job,
            GrokPlanner(cancelled),
            GrokSearch(cancelled),
            GrokInterpreter(cancelled),
            transport=live_transport(limits["timeout_seconds"], system_resolver, limits["fetch_bytes"]),
            resolver=system_resolver,
        )
        report = _export(notebook, job, outcome)
        if outcome.get("status") != "recorded" or report["position"] is None:
            report["label"] = "live-partial"
    except (Unavailable, OSError, InterruptedError, ValueError, KeyError, TypeError) as error:
        report = _export(notebook, job, {"status": type(error).__name__})
        report["label"] = "live-unavailable" if not report["queries"] and not report["documents"] else "live-partial"
        report["error"] = type(error).__name__
        report["detail"] = str(error)[:300]
        report["trace"] = traceback.format_exc()[-1500:]
    (EVIDENCE / "live.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: report[key] for key in ("label", "status", "spent", "queries", "error") if key in report}, indent=2))


if __name__ == "__main__":
    main()
