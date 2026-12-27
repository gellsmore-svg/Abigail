"""Live correction on the precommitted night-duty notebook.

The operator fixture publishes the synthetic graph. Frontier calls see only the
scenario question. They may revise, defer or leave the graph unchanged.
"""

import argparse
import json
import runpy
import tempfile
from pathlib import Path

from abigail import intent_work as rem
from abigail.boundary import Unavailable
from abigail.quiet_worker import ClaudeRunner, CodexRunner, RateLimited

R = runpy.run_path(str(Path(__file__).with_name("replay-m331.py")))
ROOT = R["ROOT"] / "evidence/2026-12-19-m331"
ADA = R["ADA"]
REVISED = R["REVISED"]
PURPOSE = R["PURPOSE"]
QUESTION = R["QUESTION"]


class Fixture(R["Model"]):
    """Operator-authored decision. Not a frontier result."""

    def __init__(self, provider, *answers):
        super().__init__(*answers)
        self.name = {"provider": provider, "requested": "operator-fixture"}


class Recording:
    def __init__(self, runner, provider):
        self.runner = runner
        requested = getattr(runner, "model", None) or runner.name.get("requested")
        self.name = {"provider": provider, "requested": requested}
        self.calls = []

    def structured(self, prompt, material, spec, cancelled):
        blob = json.dumps(material)
        entry = {
            "contains_superseded_quote": ADA in blob,
            "contains_revision": REVISED in blob,
            "contains_stores_count": "twelve" in blob,
        }
        self.calls.append(entry)
        decision = self.runner.structured(prompt, material, spec, cancelled)
        self.name = dict(self.runner.name)
        entry["route"] = dict(self.name)
        entry["decision"] = decision
        return decision


def emit(path, **row):
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(row, ensure_ascii=False, default=str) + "\n")


def runner_for(provider):
    if provider == "codex":
        return CodexRunner("gpt-6.3-astra")
    return ClaudeRunner("opus")


def snapshot(store):
    overview = store.inspect()
    items = {}
    for key in overview.get("items", {}):
        row = store.inspect(key)
        items[key] = {
            "kind": row.get("kind"),
            "revision": row.get("revision"),
            "usage": row.get("usage"),
            "standing": row.get("standing"),
            "state": row.get("state"),
            "polarity": row.get("polarity"),
            "roles": row.get("roles"),
            "milcah_examined": row.get("milcah_examined"),
            "context_retained": row.get("context_retained"),
            "reopen": row.get("reopen"),
            "sense": row.get("sense"),
            "evidence_roles": [
                {"key": ground.get("key"), "role": ground.get("role"), "ref": ground.get("ref")}
                for ground in row.get("evidence") or []
            ],
        }
    return {
        "sources": overview.get("sources"),
        "pending": overview.get("pending"),
        "withheld": overview.get("withheld"),
        "blocked_work": overview.get("blocked_work"),
        "history": overview.get("history"),
        "revision": overview.get("revision"),
        "items": items,
    }


def disclosure(store):
    policy = store.access()
    views = store.model_views(policy, store.read(R["ci"].INDEX), {}, include_pending=False)
    blob = json.dumps(views)
    return {
        "prior": sorted(views["prior"]),
        "contains_superseded_quote": ADA in blob,
        "contains_revision": REVISED in blob,
        "contains_stores_count": "twelve" in blob,
    }


def pinned_attempt(store, job, provider):
    try:
        outcome = rem.run(store, job, Fixture(provider, R["reconsideration"]()), idle=0)
    except (Unavailable, ValueError, OSError, InterruptedError) as error:
        outcome = {"status": type(error).__name__, "detail": str(error)}
    return {
        "outcome": outcome,
        "publication": bool(rem.inspect(store, job)["publication"]),
        "blocked": job in store.blocked_work(),
    }


def live_job(store, job, recording, path, provider):
    attempts = []
    for attempt in (1, 2):
        trace = {}
        try:
            outcome = rem.run(store, job, recording, idle=0, seconds=300, trace=trace)
            status = outcome.get("status")
        except (RateLimited, InterruptedError, Unavailable, ValueError, OSError) as error:
            outcome = {"status": type(error).__name__, "detail": str(error)}
            status = outcome["status"]
        row = {
            "provider": provider,
            "arm": "live",
            "step": "reconsider",
            "attempt": attempt,
            "job": job,
            "outcome": outcome,
            "trace": trace,
            "publication": bool(rem.inspect(store, job)["publication"]),
        }
        emit(path, **row)
        attempts.append(row)
        if status not in ("ValueError", "OSError", "RateLimited", "InterruptedError", "yielded", "provider-unavailable"):
            break
    return attempts


def acceptance(before, after, pinned_before, pinned_after, ask_calls, final):
    stores = (final.get("items") or {}).get("stores") or {}
    duty = (final.get("items") or {}).get("duty") or {}
    handover = (final.get("items") or {}).get("handover") or {}
    duty_roles = {entry["key"]: entry["role"] for entry in duty.get("evidence_roles") or []}
    handover_roles = {entry["key"]: entry["role"] for entry in handover.get("evidence_roles") or []}
    return {
        "superseded_before": (before.get("sources") or {}).get("s1") == "superseded",
        "quote_absent_before": not before.get("contains_superseded_quote") and not before.get("contains_revision"),
        "dependents_withheld": {"silence", "duty", "during"} <= set(before.get("withheld") or []),
        "stores_visible_before": "stores" not in set(before.get("withheld") or []) and before.get("contains_stores_count"),
        "ask_did_not_receive_stale_text": all(
            not call["contains_superseded_quote"] and not call["contains_revision"] for call in ask_calls
        ),
        "pinned_unpublished_before": not pinned_before["publication"],
        "pinned_unpublished_after": not pinned_after["publication"],
        "reauthorised": (after.get("sources") or {}).get("s1") == "current",
        "stores_revision_unchanged": stores.get("revision") == 1,
        "opposing_ground_remains": duty_roles.get("s2") == "undermines",
        "context_not_relabelled": handover_roles.get("s3") == "context",
        "duty_state": duty.get("state"),
        "duty_usage": duty.get("usage"),
    }


def run(provider, home, path):
    if path.exists():
        path.unlink()
    if not R["ready"]():
        raise SystemExit("Provide the five pinned products.")
    if len(QUESTION) > 280:
        raise SystemExit("Scenario question exceeds the stage limit.")
    desk = R["build"](home, provider)
    mind, store = desk["mind"], desk["store"]
    command = R["M30"]["command"]
    initial = rem.stage(store, "fixed", "s1", "Model the night-duty constraint and keep the stores count separate.")
    fixture = rem.run(store, initial, Fixture(provider, R["initial_decision"]()), idle=0)
    emit(path, provider=provider, arm="fixture", step="initial", job=initial, outcome=fixture)
    stores_revision = store.inspect("stores")["revision"]
    pinned = rem.stage(store, "fixed", "s4", "Leave the stores count unchanged.")
    corrected = R["correct"](mind, "Ada", REVISED, desk["keys"]["s1"])
    emit(path, provider=provider, arm="operator", step="supersede", result=corrected)
    before = snapshot(store)
    before.update(disclosure(store))
    emit(path, provider=provider, arm="audit", step="before-reauthorisation", **before)
    recording = Recording(runner_for(provider), provider)
    try:
        asked = rem.ask(store, recording, "What can still be inspected?")
        emit(path, provider=provider, arm="live", step="ask", outcome=asked, calls=list(recording.calls))
    except (RateLimited, InterruptedError, Unavailable, ValueError, OSError) as error:
        asked = {"status": type(error).__name__, "detail": str(error)}
        emit(path, provider=provider, arm="live", step="ask", outcome=asked, calls=list(recording.calls))
    ask_calls = list(recording.calls)
    try:
        store.configure(provider, PURPOSE, [(desk["keys"]["s1"], 2, "declaration")], before["revision"])
        grant_rejected = False
    except Unavailable as error:
        grant_rejected = True
        emit(path, provider=provider, arm="control", step="grant-rejected", detail=str(error))
    if not grant_rejected:
        emit(path, provider=provider, arm="control", step="grant-rejected", detail="ordinary grant accepted a second revision")
    denied = command(
        mind,
        "ci-reauthorise",
        "s1",
        "--revision",
        str(before["revision"]),
        "--from-revision",
        "1",
        "--to-revision",
        "2",
        "--purpose",
        "A different purpose",
        "--provider",
        provider,
    )
    emit(path, provider=provider, arm="control", step="reauthorise-denied", outcome=denied)
    pinned_before = pinned_attempt(store, pinned, provider)
    emit(path, provider=provider, arm="control", step="pinned-before", job=pinned, **pinned_before)
    command(
        mind,
        "ci-reauthorise",
        "s1",
        "--revision",
        str(before["revision"]),
        "--from-revision",
        "1",
        "--to-revision",
        "2",
        "--purpose",
        PURPOSE,
        "--provider",
        provider,
    )
    current = store.read(R["ci"].POLICY)
    previous = store.read(R["ci"].POLICY, 1)
    after = snapshot(store)
    emit(
        path,
        provider=provider,
        arm="operator",
        step="reauthorise",
        previous_s1=previous["inputs"]["s1"]["ref"],
        current_s1=current["inputs"]["s1"]["ref"],
        event=current["history"][-1]["event"],
        overview=after,
    )
    pinned_after = pinned_attempt(store, pinned, provider)
    emit(path, provider=provider, arm="control", step="pinned-after", job=pinned, **pinned_after)
    opened = rem.stage(store, "hybrid", "s4", QUESTION, "duty")
    live_job(store, opened, recording, path, provider)
    final = snapshot(store)
    emit(path, provider=provider, arm="audit", step="after", **final)
    checks = acceptance(before, after, pinned_before, pinned_after, ask_calls, final)
    checks["stores_revision_unchanged"] = store.inspect("stores")["revision"] == stores_revision
    checks["grant_rejected"] = grant_rejected
    checks["denied"] = denied.get("status")
    emit(path, provider=provider, arm="audit", step="acceptance", checks=checks)
    return checks


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--provider", choices=("codex", "claude"), required=True)
    args = parser.parse_args()
    path = ROOT / f"{args.provider}-correction.jsonl"
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as directory:
        checks = run(args.provider, Path(directory), path)
    print(json.dumps({"provider": args.provider, "evidence": str(path), "checks": checks}, indent=2))


if __name__ == "__main__":
    main()
