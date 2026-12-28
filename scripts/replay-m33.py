"""Re-execute model decisions, revisions and negative controls offline in fresh stores."""

import argparse
import hashlib
import json
import re
import runpy
import tempfile
from pathlib import Path

from abigail import intent_work as rem
from abigail.optional import MILCAH

E = runpy.run_path(str(Path(__file__).with_name("evaluate-m33.py")))
ROOT = E["ROOT"]


def check(ok, field):
    if not ok:
        raise ValueError("Trial mismatch in " + field)


def judged_now(recorded):
    """The record as the pinned Milcah would have signed it. Which revision judged then stays in the evidence. All else has to be equal."""
    if isinstance(recorded, dict):
        return {key: MILCAH if key == "supplier" and re.fullmatch("[0-9a-f]{40}", str(value)) else judged_now(value) for key, value in recorded.items()}
    return [judged_now(value) for value in recorded] if isinstance(recorded, list) else recorded


class Replay:
    def __init__(self, record):
        self.calls = list(record["trace"]["calls"])
        self.name = {"provider": record["provider"]}

    def structured(self, prompt, material, spec, cancelled):
        entry = self.calls.pop(0)
        check(self.name["provider"] == entry["route"]["provider"], "provider")
        self.name = entry["route"]
        return entry["decision"]


def trial_file(path, provenance):
    provider, mode = path.stem.split("-")[:2]
    rows = [json.loads(line) for line in path.read_text().splitlines()]
    summary = []
    for case in E["cases"]():
        if "retry" in path.name and case["id"] != "atlas":
            continue
        if mode in ("directed", "fixed") and case["id"] != "relay":
            continue
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as directory:
            trial = None if mode == "baseline" else E["Trial"](Path(directory), provider, case)
            evidence = []
            for stage, new in enumerate(case["stages"]):
                if stage and mode in ("fixed", "directed"):
                    continue
                evidence += new

                def take(arm, stage=stage, case=case):
                    row = rows.pop(0)
                    check(
                        (row["case"], row["provider"], row["stage"], row["arm"])
                        == (case["id"], provider, stage, arm),
                        "order",
                    )
                    return row

                if not trial:
                    for arm, material in (
                        ("ordinary", E["ordinary"](evidence, case["question"])),
                        ("full", evidence),
                    ):
                        row = take(arm)
                        check(
                            row["input"] == {"question": case["question"], "memory": material},
                            "baseline input",
                        )
                        summary.append(
                            dict(
                                case=case["id"],
                                stage=stage,
                                arm=arm,
                                records=len(material),
                                status=row.get("failure", "recorded"),
                            )
                        )
                    continue
                row = take(mode)
                trial.load(stage)
                before = trial.store.inspect()["pending"]
                job = trial.job(mode, stage)
                check(job == row["job"], "work identity")
                view = trial.store
                work = rem.inspect(view, job)["state"]
                receipt = {
                    "trial": path.stem,
                    "case": case["id"],
                    "stage": stage,
                    "job": job,
                    "inputs": work["payload"]["grounds"],
                    "trigger": work["trigger"],
                    "context": json.loads(work["payload"]["context"]),
                }
                if mode == "hybrid":
                    receipt["evidence"] = view.evidence(view.access())
                provenance.append(receipt)
                model = Replay(row)
                trace = {}
                entry = dict(case=case["id"], stage=stage, pending_before=before, job=job)
                try:
                    outcome = rem.run(trial.store, job, model, idle=0, trace=trace)
                except ValueError as exc:
                    check(
                        type(exc).__name__ == row.get("failure")
                        and str(exc) == "Milcah could not locate every proposed transition."
                        and not rem.inspect(trial.store, job)["publication"],
                        "scrutiny rejection",
                    )
                    entry.update(status="withheld", reason=str(exc))
                else:
                    check(outcome == row["outcome"], "publication")
                    entry["status"] = outcome["status"]
                    state = trial.store.inspect()
                    receipt["publication"] = outcome["publication"]
                    if case["id"] == "signal":
                        receipt["term"] = view.inspect("quiet")
                        receipt["disputes"] = [
                            view.inspect(key) for key, v in state["items"].items() if v["kind"] == "dispute"
                        ]
                    entry["pending_after"] = state["pending"]
                    entry["revisions"] = {
                        key: state["items"][key]["entity"][2] for key in outcome["publication"]["items"]
                    }
                    entry["disputes"] = {
                        key: trial.store.inspect(key)["state"]
                        for key, info in state["items"].items()
                        if info["kind"] == "dispute"
                    }
                    if mode == "hybrid":
                        use = take("persistent")
                        check(
                            use["input"] == {"question": case["question"], "memory": trial.memory()},
                            "fresh use",
                        )
                        entry["answer"] = use.get("failure", "recorded")
                check(
                    not model.calls and trace == judged_now(row["trace"]), "public decisions, operations and validation"
                )
                entry["calls"] = len(trace["calls"])
                entry["operations"] = [
                    op for c in trace["calls"] for op in c["decision"].get("operations", [])
                ]
                summary.append(entry)
    check(not rows, "trailing events")
    return summary


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--provenance", action="store_true")
    args = parser.parse_args()
    manifest = ROOT / "verification.json"
    if manifest.exists():
        for path, digest in json.loads(manifest.read_text())["sha256"].items():
            if path.startswith("evidence/"):
                check(hashlib.sha256((ROOT.parents[1] / path).read_bytes()).hexdigest() == digest, path)
    provenance = []
    result = {p.stem: trial_file(p, provenance) for p in sorted(ROOT.glob("*.jsonl"))}
    if (ROOT / "provenance.json").exists():
        check(provenance == judged_now(json.loads((ROOT / "provenance.json").read_text())), "provenance")
    if (ROOT / "replay.json").exists():
        check(result == json.loads((ROOT / "replay.json").read_text()), "summary")
    print(json.dumps(provenance if args.provenance else result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
