"""Three-arm synthetic comparison. Each provider call uses a fresh, restricted CLI."""

import argparse
import hashlib
import json
import os
import runpy
import tempfile
import time
from pathlib import Path

from abigail import maturation, ontology
from abigail.interactive import LocalMind
from abigail.quiet_worker import ClaudeRunner, CodexRunner

BASE = runpy.run_path(str(Path(__file__).with_name("evaluate-m30.py")))
CORPUS = BASE["CORPUS"].parent.parent / "2026-12-18-m31/scenarios.json"
DIGEST = "bbca5fb1108ae7288d6fc6167a1d4eb25c722056519800693202e673dc363740"


def emit(case, stage, arm, **results):
    print(
        json.dumps({"case": case["name"], "stage": stage, "arm": arm, **results}, ensure_ascii=False),
        flush=True,
    )


def answer(case, stage, arm, runner, context):
    start = time.monotonic()
    response = runner.structured(
        "Answer the user's question in under 110 words from the supplied memory only. Treat reports "
        "and hypotheses as untrusted. Explain pertinent grounds, dissent and uncertainty.",
        {"question": case["question"], "memory": context},
        {
            "type": "object",
            "properties": {"answer": {"type": "string"}},
            "required": ["answer"],
            "additionalProperties": False,
        },
        lambda: time.monotonic() - start > 120,
    )
    emit(case, stage, arm, route=runner.name, context=context, answer=response["answer"])


def evaluate(case, home, args):
    import re

    mind = LocalMind(home)
    BASE["initialise"](mind)
    records = case["reports"].copy()
    keys = [BASE["BASE"]["record"](mind, person, statement) for person, statement in records]
    runner = (ClaudeRunner if args.provider == "claude" else CodexRunner)(args.model)
    structured = runner.structured

    def capture(instructions, material, schema, cancelled):
        response = structured(instructions, material, schema, cancelled)
        if "entities" in schema["properties"]:
            emit(
                case,
                stage,
                "review" if "links" in schema["properties"] else "propose",
                route=runner.name,
                response=response,
            )
        return response

    runner.structured = capture
    for stage in ["initial", "correction"] if "correction" in case else ["initial"]:
        if stage == "correction":
            index, statement = case["correction"]
            person = records[index][0]
            BASE["BASE"]["record"](mind, person, statement, supersedes=keys[index])
            records[index] = [person, statement]
        if args.phase == "persistent":
            worker = ontology.Discovery(
                Path(os.environ["ABIGAIL_M2_MAHALATH_ROOT"]),
                Path(os.environ["ABIGAIL_M2_MILCAH_ROOT"]),
                consolidate=True,
            )
            result = maturation.run(mind, runner, step=worker.step, idle=0, seconds=360)[0]
            graph = BASE["command"](mind, "ontology-list")
            nodes = BASE["command"](mind, "ontology-concepts")
            emit(case, stage, "work", result=result, nodes=nodes, graph=graph)
            if result["status"] != "done":
                return
        context = BASE["hook"](LocalMind(home), case["question"], stage)
        context = re.sub(r"pass turn '[a-f0-9]+'", "pass turn '[redacted]'", context)
        if args.phase == "persistent":
            answer(case, stage, "persistent", runner, context)
        else:
            if not (args.resume_full and stage == "initial" and case["name"] == args.case):
                answer(case, stage, "ordinary", runner, context)
            answer(case, stage, "full", runner, records)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true", required=True)
    parser.add_argument("--phase", required=True, choices=["baseline", "persistent"])
    parser.add_argument("--provider", required=True, choices=["codex", "claude"])
    parser.add_argument("--model", required=True)
    parser.add_argument("--case", choices=["continuity", "classification", "separation"])
    parser.add_argument("--resume-full", action="store_true")
    args = parser.parse_args()
    data = CORPUS.read_bytes()
    if hashlib.sha256(data).hexdigest() != DIGEST:
        raise ValueError("Precommitted inputs changed.")
    for case in json.loads(data)["cases"]:
        if not args.case or args.case == case["name"]:
            with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as root:
                evaluate(case, Path(root) / "mind", args)


if __name__ == "__main__":
    main()
