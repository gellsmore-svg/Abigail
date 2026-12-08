"""Run the first fixture and write evidence.

PYTHONPATH=src:fixture python -m abigail_fixture.run --reasoner structural
PYTHONPATH=src:fixture python -m abigail_fixture.run --reasoner model --model gemma4:latest
"""

from __future__ import annotations

import argparse
import json
import platform
import sys
import tempfile
from datetime import UTC, datetime
from pathlib import Path

from abigail.model_reasoner import OllamaReasoner
from abigail.structural import StructuralReasoner
from abigail.tirzah_pin import dependency_record, load_consumer

from . import evaluator, scenarios
from .frontier import FrontierReasoner
from .participant_stub import ParticipantStub

CASES = (
    "acquisition",
    "relational_discovery",
    "correction",
    "repeat",
    "scope_controls",
    "participant_views",
    "participant_controls",
)


def _reasoner(args):
    if args.reasoner == "structural":
        return StructuralReasoner()
    if args.reasoner == "frontier":
        return FrontierReasoner(model=args.model, effort=args.effort)
    return OllamaReasoner(
        model=args.model,
        seed=args.seed,
        num_ctx=args.num_ctx,
        num_gpu=args.num_gpu,
        num_predict=args.num_predict,
        think=False if args.no_think else None,
    )


def run(args) -> dict:
    tz = load_consumer()
    reasoner = _reasoner(args)
    started = datetime.now(UTC)
    out = {
        "run": {
            "started": started.isoformat(timespec="seconds"),
            "reasoner": reasoner.name,
            "kind": {
                "structural": "stub: plumbing only",
                "frontier": "direct frontier-model evaluation",
                "model": "local model compatibility",
            }[args.reasoner],
            "python": platform.python_version(),
            "dependency": dependency_record(),
            "args": sys.argv[1:],
        },
        "cases": {},
    }
    with tempfile.TemporaryDirectory(prefix="abigail-fixture-") as tmp:
        root = Path(tmp)
        for case in args.cases:
            active = (
                ParticipantStub()
                if args.reasoner == "structural" and case.startswith("participant_")
                else reasoner
            )
            calls_before = len(getattr(reasoner, "calls", []))
            print(f"[{datetime.now():%H:%M:%S}] {case} ...", file=sys.stderr, flush=True)
            if case == "scope_controls":
                (root / case).mkdir()
                results = scenarios.scope_controls(tz, root / case, reasoner)
                checks = evaluator.evaluate_scope(results)
                record = {variant: rec for variant, (_, rec) in results.items()}
            elif case == "participant_controls":
                (root / case).mkdir()
                results = scenarios.participant_controls(tz, root / case, active)
                checks = evaluator.evaluate_participant_controls(results)
                record = {variant: rec for variant, (_, rec) in results.items()}
            else:
                world, record = getattr(scenarios, case)(tz, root / f"{case}.json", active)
                evaluator_name = "relational" if case == "relational_discovery" else case
                checks = getattr(evaluator, f"evaluate_{evaluator_name}")(world, record)
            entry = {"record": record, "checks": checks}
            if hasattr(reasoner, "calls"):
                entry["model_calls"] = reasoner.calls[calls_before:]
            out["cases"][case] = entry
    out["run"]["finished"] = datetime.now(UTC).isoformat(timespec="seconds")
    return out


def summary(result: dict) -> str:
    lines = [
        f"# Fixture run — {result['run']['reasoner']} ({result['run']['kind']})",
        "",
        f"Started {result['run']['started']}, finished {result['run']['finished']}. "
        f"Tirzah {result['run']['dependency']['pin'][:12]} (consumer API v{result['run']['dependency']['api_version']}).",
        "",
        "Structural checks are pass/fail; observations and reviewer items need human judgement. "
        "Failure signals should read `False`.",
        "",
    ]
    for case, entry in result["cases"].items():
        lines += [f"## {case}", "", "| Check | Kind | Observed |", "| --- | --- | --- |"]
        for item in entry["checks"]:
            observed = "—" if item["observed"] is None else str(item["observed"])
            lines.append(f"| {item['id']} | {item['kind']} | {observed} |")
        lines.append("")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--reasoner", choices=("structural", "frontier", "model"), default="structural")
    parser.add_argument("--model", default=None)
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--num-ctx", type=int, default=16384)
    parser.add_argument("--num-gpu", type=int)
    parser.add_argument("--num-predict", type=int)
    parser.add_argument("--no-think", action="store_true")
    parser.add_argument("--effort", choices=("low", "medium", "high"), default="low")
    parser.add_argument("--cases", nargs="*", default=list(CASES), choices=CASES)
    parser.add_argument(
        "--out", type=Path, default=None, help="directory for evidence (default: print summary only)"
    )
    args = parser.parse_args(argv)
    if args.reasoner == "frontier" and not args.model:
        parser.error("--reasoner frontier requires an explicit --model identity")
    result = run(args)
    text = summary(result)
    print(text)
    if args.out:
        args.out.mkdir(parents=True, exist_ok=True)
        (args.out / "run.json").write_text(json.dumps(result, indent=1, ensure_ascii=False, default=str))
        (args.out / "SUMMARY.md").write_text(text + "\n")
        print(f"\nEvidence written to {args.out}", file=sys.stderr)


if __name__ == "__main__":
    main()
