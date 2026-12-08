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

CASES = ("acquisition", "relational_discovery", "correction", "repeat", "scope_controls")


def _reasoner(args):
    if args.reasoner == "structural":
        return StructuralReasoner()
    return OllamaReasoner(model=args.model, seed=args.seed)


def run(args) -> dict:
    tz = load_consumer()
    reasoner = _reasoner(args)
    started = datetime.now(UTC)
    out = {
        "run": {
            "started": started.isoformat(timespec="seconds"),
            "reasoner": reasoner.name,
            "kind": "stub: plumbing only" if args.reasoner == "structural" else "model-driven behaviour",
            "python": platform.python_version(),
            "dependency": dependency_record(),
            "args": sys.argv[1:],
        },
        "cases": {},
    }
    with tempfile.TemporaryDirectory(prefix="abigail-fixture-") as tmp:
        root = Path(tmp)
        for case in args.cases:
            calls_before = len(getattr(reasoner, "calls", []))
            print(f"[{datetime.now():%H:%M:%S}] {case} ...", file=sys.stderr, flush=True)
            if case == "scope_controls":
                (root / case).mkdir()
                results = scenarios.scope_controls(tz, root / case, reasoner)
                checks = evaluator.evaluate_scope(results)
                record = {variant: rec for variant, (_, rec) in results.items()}
            else:
                world, record = getattr(scenarios, case)(tz, root / f"{case}.json", reasoner)
                checks = getattr(evaluator, f"evaluate_{case.split('_')[0]}")(world, record)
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
    parser.add_argument("--reasoner", choices=("structural", "model"), default="structural")
    parser.add_argument("--model", default=None)
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--cases", nargs="*", default=list(CASES), choices=CASES)
    parser.add_argument(
        "--out", type=Path, default=None, help="directory for evidence (default: print summary only)"
    )
    args = parser.parse_args(argv)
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
