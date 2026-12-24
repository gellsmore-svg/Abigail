"""One bounded live research job for the precommitted M3.4.1 question.

The scenario file is the commitment. This script writes the budget, then uses
the Abigail commands. It does not start a scheduler. A labelled fixture
correction is applied only after a live position, and only when the scenario
says no live erratum is in use.
"""

import hashlib
import json
import os
import subprocess
import traceback
from pathlib import Path

from abigail.interactive import LocalMind
from abigail.research_boundary import HARD_LIMITS
from abigail.research_store import Notebook, validate_brief

ROOT = Path(__file__).parents[1]
EVIDENCE = ROOT / "evidence/2026-12-20-m341"
SCENARIO = json.loads((EVIDENCE / "scenarios.json").read_text(encoding="utf-8"))
ATTEMPT = int(SCENARIO.get("attempt", 1))
RUN_DIR = EVIDENCE if ATTEMPT == 1 else EVIDENCE / f"attempt-{ATTEMPT}"
STEPS = RUN_DIR / "steps"
RUN_TIMEOUT = SCENARIO["budget"]["elapsed_seconds"] + 120


def _budget(limits):
    return {name: limits[name] for name in ("queries", "fetches", "model_calls", "retries", "elapsed_seconds")}


def _brief():
    return {
        "question": SCENARIO["question"],
        "purpose": SCENARIO["purpose"],
        "scope": SCENARIO["scope"],
        "reading": SCENARIO["reading"],
        "alternative": SCENARIO["alternative"],
        "discriminating": SCENARIO["discriminating"],
        "source_kinds": SCENARIO["source_kinds"],
        "stopping": SCENARIO["stopping"],
        "private_note": SCENARIO["private_note"],
        "label": SCENARIO["label"],
        "budget": _budget(SCENARIO["budget"]),
    }


def _cli(mind, *args, timeout):
    try:
        completed = subprocess.run(
            [*mind.command(args[0]), *map(str, args[1:])],
            check=False,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired as error:
        return {
            "returncode": None,
            "timeout": True,
            "result": {"status": "runner-timeout"},
            "stderr": (error.stderr or b"")[-2000:].decode("utf-8", errors="replace")
            if isinstance(error.stderr, bytes)
            else str(error.stderr or "")[-2000:],
        }
    stdout = completed.stdout.strip()
    try:
        parsed = json.loads(stdout) if stdout else None
    except json.JSONDecodeError:
        parsed = {"status": "unparsed", "stdout": stdout[:1000]}
    return {
        "returncode": completed.returncode,
        "timeout": False,
        "result": parsed,
        "stderr": completed.stderr[-2000:],
    }


def _save(name, payload):
    STEPS.mkdir(parents=True, exist_ok=True)
    (STEPS / name).write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def _export(notebook, job):
    record = notebook.job(job)
    claims = []
    for row in notebook.claims_for(job):
        claims.append(
            {
                "id": row["id"],
                "role": row["role"],
                "status": row["status"],
                "url": row["canonical_url"],
                "assertion": row["assertion"],
                "excerpt": row["excerpt"],
                "document": row["document"],
                "text_revision": row["text_revision"],
            }
        )
    documents = []
    for document in record["documents"]:
        body = notebook.document(document)
        documents.append(
            {
                "id": body["id"],
                "url": body["canonical_url"],
                "fingerprint": body["fingerprint"],
                "purpose": body.get("purpose", ""),
                "origin_url": body.get("origin_url"),
                "origin_basis": body.get("origin_basis"),
                "origin_attribution": body.get("origin_attribution"),
                "independence": body.get("independence"),
                "citations": body.get("citations", []),
                "label": body.get("label"),
            }
        )
    return {
        "status": record["status"],
        "position_standing": record.get("position_standing"),
        "seeds": record["seeds"],
        "queries": record["queries"],
        "discovered": record["discovered"],
        "documents": documents,
        "claims": claims,
        "spent": record["spent"],
        "budget": record["budget"],
        "reopening": record["reopening"],
        "events": record["events"],
        "corrections": record["corrections"],
    }


def main():
    limits = _budget(SCENARIO["budget"])
    for name, value in limits.items():
        if value > HARD_LIMITS[name]:
            raise SystemExit(f"Scenario budget {name}={value} exceeds the frozen ceiling.")
    scenario_bytes = (EVIDENCE / "scenarios.json").read_bytes()
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    over = dict(_brief())
    over["budget"] = {**limits, "model_calls": limits["model_calls"] + 1}
    try:
        validate_brief(over, HARD_LIMITS)
        refused = False
    except (ValueError, TypeError):
        refused = True
    recorded = {
        "label": "limits-recorded",
        "recorded_before_live_call": True,
        "scenario_sha256": hashlib.sha256(scenario_bytes).hexdigest(),
        "limits": SCENARIO["budget"],
        "ceiling": {name: HARD_LIMITS[name] for name in limits},
        "over_budget_refused": refused,
        "fetch_bytes": HARD_LIMITS["fetch_bytes"],
    }
    (RUN_DIR / "live-limits.json").write_text(json.dumps(recorded, indent=2) + "\n", encoding="utf-8")
    if not refused:
        raise SystemExit("An over-budget brief was accepted.")
    validate_brief(_brief(), HARD_LIMITS)

    home = EVIDENCE / "live-mind" if ATTEMPT == 1 else EVIDENCE / f"live-mind-{ATTEMPT}"
    mind = LocalMind(home)
    pins = _cli(
        mind,
        "init",
        "--tirzah-root",
        os.environ["ABIGAIL_M2_TIRZAH_ROOT"],
        "--keturah-root",
        os.environ["ABIGAIL_M2_KETURAH_ROOT"],
        timeout=60,
    )
    _save("00-init.json", pins)
    if pins["returncode"] not in (0, None):
        raise SystemExit("Mind initialisation failed.")

    brief_path = RUN_DIR / "brief.json"
    brief_path.write_text(json.dumps(_brief(), indent=2) + "\n", encoding="utf-8")
    job_path = RUN_DIR / "job.json"
    if job_path.exists():
        job = json.loads(job_path.read_text(encoding="utf-8"))["job"]
    else:
        opened = _cli(mind, "rq-open", "--brief", brief_path, timeout=60)
        _save("01-open.json", opened)
        job = (opened.get("result") or {}).get("job")
        if not job:
            raise SystemExit("The brief was not stored.")
        job_path.write_text(json.dumps({"job": job}) + "\n", encoding="utf-8")
        seeded = _cli(
            mind,
            "rq-seed",
            job,
            "--url",
            SCENARIO["seed"]["url"],
            "--purpose",
            SCENARIO["seed"]["purpose"],
            "--stance",
            SCENARIO["seed"]["stance"],
            timeout=60,
        )
        _save("02-seed.json", seeded)
        inspected = _cli(mind, "rq-inspect", job, timeout=60)
        _save("03-before-run.json", inspected)
        queries = (inspected.get("result") or {}).get("queries") or []
        if queries:
            raise SystemExit("A query was stored before the run.")

    report = {"job": job, "steps": [], "label": "live"}
    continuation_path = RUN_DIR / "continuation.json"
    if job_path.exists() and not continuation_path.exists():
        prior = _cli(mind, "rq-inspect", job, timeout=60)
        prior_result = prior.get("result") or {}
        if (
            prior_result.get("status") == "stopped"
            and not prior_result.get("positions")
            and prior_result.get("claims")
        ):
            reopened = _cli(mind, "rq-reopen", job, timeout=60)
            _save("03b-continuation-reopen.json", reopened)
            work = (reopened.get("result") or {}).get("work")
            if reopened.get("returncode") != 0 or not work:
                report["label"] = "live-partial"
                report["stopped_at"] = "rq-reopen before the continuation run"
                report["reason"] = "The explicit continuation reopen did not stage work."
                (RUN_DIR / "live.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
                print(json.dumps({"label": report["label"], "job": job, "steps": report["steps"], "stopped_at": report.get("stopped_at")}, indent=2))
                return
            continuation_path.write_text(
                json.dumps(
                    {
                        "explicit": True,
                        "ceiling": "same stored budget",
                        "reason": "The previous run stopped when a further search met the spent query budget. This is the one continuation.",
                        "claims": prior_result.get("claims"),
                        "positions": prior_result.get("positions"),
                    },
                    indent=2,
                )
                + "\n",
                encoding="utf-8",
            )
            report["steps"].append("rq-reopen-continuation")
            report["continuation"] = "one explicit reopen under the same ceiling"
    try:
        first = _cli(mind, "rq-run", job, timeout=RUN_TIMEOUT)
        _save("04-run.json", first)
        report["steps"].append("rq-run")
        report["first_run"] = first["result"]
        answer = _cli(mind, "rq-answer", job, timeout=60)
        _save("05-answer-before-correction.json", answer)
        inspected = _cli(mind, "rq-inspect", job, timeout=60)
        _save("06-inspect-before-correction.json", inspected)
        notebook = Notebook(mind)
        report["before_correction"] = {
            "answer": answer.get("result"),
            "inspect": inspected.get("result"),
            "store": _export(notebook, job),
        }
        position = (answer.get("result") or {}).get("position")
        if not position or (answer.get("result") or {}).get("status") == "unavailable":
            report["label"] = "live-partial"
            report["stopped_at"] = (
                "rq-answer after the continuation run"
                if report.get("continuation")
                else "rq-answer after the first run"
            )
            report["reason"] = "No inspectable position was published."
        else:
            report["steps"].append("rq-answer-before-correction")
            evidence = (answer["result"].get("strongest_evidence") or {}).get("document")
            objection = (answer["result"].get("strongest_objection") or {}).get("document")
            document = evidence or objection
            text_path = RUN_DIR / "fixture-correction.txt"
            text_path.write_text(SCENARIO["correction"]["text"] + "\n", encoding="utf-8")
            corrected = _cli(
                mind,
                "rq-correct",
                job,
                "--document",
                document,
                "--text-file",
                text_path,
                "--label",
                SCENARIO["correction"]["label"],
                timeout=60,
            )
            _save("07-correct.json", corrected)
            pending = _cli(mind, "rq-answer", job, timeout=60)
            _save("08-answer-pending.json", pending)
            report["pending"] = pending.get("result")
            report["steps"].append("rq-answer-pending")
            reopened = _cli(mind, "rq-reopen", job, timeout=60)
            _save("09-reopen.json", reopened)
            second = _cli(mind, "rq-run", job, timeout=RUN_TIMEOUT)
            _save("10-reconsider.json", second)
            report["steps"].append("rq-run-reconsider")
            report["reconsider"] = second["result"]
            after = _cli(mind, "rq-answer", job, timeout=60)
            _save("11-answer-after.json", after)
            final = _cli(mind, "rq-inspect", job, timeout=60)
            _save("12-inspect-after.json", final)
            report["after"] = {"answer": after.get("result"), "inspect": final.get("result")}
            report["store"] = _export(Notebook(mind), job)
            if (pending.get("result") or {}).get("standing") != "awaiting-reconsideration":
                report["label"] = "live-partial"
                report["stopped_at"] = "rq-answer while reconsideration was pending"
    except Exception as error:
        report["label"] = "live-partial"
        report["error"] = type(error).__name__
        report["detail"] = str(error)[:500]
        report["trace"] = traceback.format_exc()[-1500:]
        if job_path.exists():
            try:
                report["store"] = _export(Notebook(mind), job)
            except (OSError, ValueError, KeyError, TypeError) as late:
                report["store_error"] = type(late).__name__
    (RUN_DIR / "live.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"label": report["label"], "job": job, "steps": report["steps"], "stopped_at": report.get("stopped_at")}, indent=2))


if __name__ == "__main__":
    main()
