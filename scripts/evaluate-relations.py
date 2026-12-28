"""Run the frozen relation trials with an isolated mind and capture the exact decisions."""

import argparse
import hashlib
import json
import os
import re
import runpy
import tempfile
from pathlib import Path

from abigail import maturation, ontology
from abigail.interactive import LocalMind
from abigail.optional import MILCAH
from abigail.quiet_worker import ClaudeRunner, CodexRunner

HARNESS = runpy.run_path(str(Path(__file__).with_name("evaluate-m30.py")))
DIRECTORY = HARNESS["CORPUS"].parent / "relations"
DIGEST = "d0049c83a08d5396656322dbd931923c8f85e91556dd601bc645e66b1ddb8116"


def judged_now(recorded):
    """The record as the pinned Milcah would have signed it. Which revision judged then stays in the evidence. All else has to be equal."""
    if isinstance(recorded, dict):
        return {key: MILCAH if key == "supplier" and re.fullmatch("[0-9a-f]{40}", str(value)) else judged_now(value) for key, value in recorded.items()}
    return [judged_now(value) for value in recorded] if isinstance(recorded, list) else recorded


class Trial:
    def __init__(self, runner=None, response=None):
        self.runner = runner
        self.response = response
        self.name = "offline replay"

    def structured(self, instructions, material, schema, cancelled):
        if self.runner:
            self.response = self.runner.structured(instructions, material, schema, cancelled)
            self.name = self.runner.name
        return self.response


def run(home, case, trial, focus=""):
    mind = LocalMind(home)
    HARNESS["initialise"](mind)
    for person, statement in case["reports"]:
        HARNESS["BASE"]["record"](mind, person, statement)
    roots = [Path(os.environ[f"ABIGAIL_M2_{name}_ROOT"]) for name in ("MAHALATH", "MILCAH")]
    if focus:
        previous = json.loads((DIRECTORY / "shared-asset.json").read_text())
        first = maturation.run(
            mind, Trial(response=previous["response"]), step=ontology.Discovery(*roots).step, idle=0
        )[0]
        if first["units"] != previous["result"]["units"]:
            raise ValueError("Different initial relationships.")
    worker = ontology.Discovery(*roots, focus=focus)
    result = maturation.run(mind, trial, step=worker.step, idle=0, seconds=180)[0]
    items = [
        HARNESS["command"](LocalMind(home), "ontology-inspect", identity)
        for identity, _ in result.get("units", [])
    ]
    report = {"case": case["name"], "response": trial.response, "result": result, "items": items}
    if focus:
        report["focus"] = focus
        report["current"] = [
            row["id"] for row in HARNESS["command"](mind, "ontology-list")["items"] if row["available"]
        ]
    return report


def main():
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--live", action="store_true")
    mode.add_argument("--replay", action="store_true")
    parser.add_argument("--provider", choices=["codex", "claude"])
    parser.add_argument("--model")
    parser.add_argument("--follow-up", action="store_true")
    args = parser.parse_args()
    if args.live and not (args.provider and args.model):
        parser.error("Choose an authorised provider and model.")
    corpus = (DIRECTORY / "scenarios.json").read_bytes()
    if hashlib.sha256(corpus).hexdigest() != DIGEST:
        raise ValueError("Changed evaluation cases.")
    for case in json.loads(corpus)["cases"]:
        if args.follow_up and case["name"] != "shared-asset":
            continue
        focus = (
            "Examine only a relationship between the two inspection classes left unexamined in the prior pass. "
            "Reuse their node and taxonomy descriptions exactly. Do not repeat the overlap assessment."
            if args.follow_up
            else ""
        )
        if args.live:
            route = CodexRunner if args.provider == "codex" else ClaudeRunner
            trial = Trial(runner=route(args.model))
        else:
            filename = "follow-up" if args.follow_up else case["name"]
            saved = json.loads((DIRECTORY / (filename + ".json")).read_text())
            trial = Trial(response=saved["response"])
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as directory:
            outcome = run(Path(directory) / "mind", case, trial, focus)
        if args.replay:
            for item in outcome["items"]:
                if item.pop("route") != "offline replay":
                    raise ValueError("Unexpected provider call during replay.")
            for item in saved["items"]:
                item.pop("route")
            if outcome != judged_now(saved):
                raise ValueError("Replay differs from recorded decisions or persistence.")
            print(case["name"], "verified", len(outcome["items"]), "assessments")
        else:
            print(json.dumps(outcome, ensure_ascii=False), flush=True)
        if outcome["result"]["status"] != "done":
            raise RuntimeError(outcome["result"])


if __name__ == "__main__":
    main()
