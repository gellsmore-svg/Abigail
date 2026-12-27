"""Verify recorded provider decisions against a fresh store, including the failed first correction."""

import argparse
import hashlib
import json
import os
import re
import runpy
import tempfile
from pathlib import Path
from unittest.mock import patch

from abigail import concepts, maturation, ontology, retrieval
from abigail.interactive import LocalMind
from abigail.quiet_worker import ClaudeRunner

HARNESS = runpy.run_path(str(Path(__file__).with_name("evaluate-m31.py")))
BASE = HARNESS["BASE"]
# These runs predate whole-record recall. The recorded prompts held excerpts of up to 280 characters.
retrieval.WHOLE = 0


def hook(mind, question, session):
    """The prompt hook, run here rather than in a new process so that the limit above applies."""
    os.environ["ABIGAIL_PARTICIPANT"] = "Cara"
    event = {"session_id": str(session), "turn_id": str(session), "prompt": question}
    context = mind.event({**event, "hook_event_name": "UserPromptSubmit"})
    mind.event({**event, "hook_event_name": "Stop"})
    return context


class Recorded:
    def __init__(self, events):
        self.events = events

    def structured(self, instructions, material, schema, cancelled):
        stage = "review" if "links" in schema["properties"] else "propose"
        self.name = self.events[stage]["route"]
        return self.events[stage]["response"]


def replay(home, case, events, recover):
    mind = LocalMind(home)
    BASE["initialise"](mind)
    keys = [BASE["BASE"]["record"](mind, person, report) for person, report in case["reports"]]
    roots = [Path(os.environ[f"ABIGAIL_M2_{supplier}_ROOT"]) for supplier in ("MAHALATH", "MILCAH")]
    worker = ontology.Discovery(*roots, consolidate=True)
    for stage in ["initial", "correction"] if "correction" in case else ["initial"]:
        rows = {row["arm"]: row for row in events if row["case"] == case["name"] and row["stage"] == stage}
        if stage == "correction":
            index, text = case["correction"]
            BASE["BASE"]["record"](mind, case["reports"][index][0], text, supersedes=keys[index])
        output = rows["work"]
        recorded = {row["key"]: row["id"] for row in output["nodes"]["items"]}
        identifiers = [
            recorded[row["key"]] for row in rows["propose"]["response"]["entities"] if not row["existing"]
        ]
        with patch.object(concepts, "allocate", side_effect=identifiers):
            result = maturation.run(mind, Recorded(rows), step=worker.step, idle=0)[0]
        if result["status"] != "done":
            raise ValueError(result)
        graph = BASE["command"](mind, "ontology-list")
        nodes = BASE["command"](mind, "ontology-concepts")
        context = hook(LocalMind(home), case["question"], stage)
        context = re.sub(r"pass turn '[a-f0-9]+'", "pass turn '[redacted]'", context)
        if recover and output["result"]["status"] == "failed":
            HARNESS["emit"](case, stage, "work", result=result, nodes=nodes, graph=graph)
            HARNESS["answer"](case, stage, "persistent", ClaudeRunner("opus"), context)
        elif not recover:
            if result != output["result"] or nodes != output["nodes"] or graph != output["graph"]:
                raise ValueError(f"Unexpected persisted result in {case['name']} {stage}")
            # The evidence shown then must still be shown. A later version may add a short list after it.
            if not context.startswith(rows["persistent"]["context"]):
                raise ValueError(f"Different hook context in {case['name']} {stage}")
            print(case["name"], stage, len(nodes["items"]), "concepts verified")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--recover-claude-live",
        type=Path,
        help="Spend one explicit Opus answer call on the recorded correction.",
    )
    args = parser.parse_args()
    corpus = HARNESS["CORPUS"]
    if hashlib.sha256(corpus.read_bytes()).hexdigest() != HARNESS["DIGEST"]:
        raise ValueError("Scenario digest mismatch.")
    paths = (
        [args.recover_claude_live]
        if args.recover_claude_live
        else [corpus.with_name(provider + "-persistent.jsonl") for provider in ("claude", "codex")]
    )
    for path in paths:
        events = list(map(json.loads, path.read_text().splitlines()))
        for case in json.loads(corpus.read_text())["cases"]:
            if args.recover_claude_live and case["name"] != "classification":
                continue
            with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as directory:
                replay(Path(directory) / "mind", case, events, bool(args.recover_claude_live))


if __name__ == "__main__":
    main()
