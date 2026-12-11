"""Rerun Opus #6 retrieval misses B04/B12/B13 with the M2.7 retrieval paths (no model).

    python rerun_lexical_misses.py TIRZAH KETURAH > lexical-misses.json
"""
import json
import os
import sys
import tempfile
from pathlib import Path

from abigail import retention
from abigail.interactive import LocalMind

HERE = Path(__file__).resolve().parent
tirzah, keturah = (Path(p) for p in sys.argv[1:3])
cases = {c["id"]: c for c in json.loads((HERE / "opus-b-cases.json").read_text())["cases"]}
RELEVANT = {"B04": ["b04-claim", "b04-review"], "B12": ["b12-relevant"], "B13": ["b13-relevant"]}
DISTRACT = {"B12": ["b12-distractor"], "B13": ["b13-other"]}


def found_keys(texts, case):
    return sorted(k for k, v in case["facts"].items() if any(v[:60] in t for t in texts))


out = {}
for cid in ("B04", "B12", "B13"):
    case = cases[cid]
    with tempfile.TemporaryDirectory() as home:
        mind = LocalMind(Path(home) / "mind")
        mind.initialise(tirzah, keturah)
        retention.configure(mind, True, "synthetic evaluation domain")
        for key, text in case["facts"].items():
            mind.capture(key, text)
        old = [c["text"] for c in mind.recall(case["query"])["candidates"]]
        context = retention.pertinent_context(mind, case["task"]) or ""
        row = {"relevant": RELEVANT[cid], "distractors": DISTRACT.get(cid, []),
               "original_query_recall": found_keys(old, case),
               "unprompted_context_from_task": found_keys([context], case)}
        if cid == "B13":
            # Only if the mind had earlier retained a relation between the facts does graph recall bridge them.
            os.environ["ABIGAIL_PARTICIPANT"] = "staff"
            retention.observe(mind, {"hook_event_name": "UserPromptSubmit", "session_id": "s", "prompt_id": "t",
                                     "prompt": case["facts"]["b13-relevant"]})
            shutdown = retention.retain(mind, "Ward C oxygen supply line is shut off 14:00-16:00.", "experience",
                                        "speaker", {"consequentiality": "patients needing oxygen"},
                                        quote=case["facts"]["b13-relevant"][:60])
            need = retention.retain(mind, "Patients needing continuous respiratory support depend on the oxygen supply.",
                                    "inference", "self", {"consequentiality": "safety"},
                                    grounds=[shutdown["reference"][1]],
                                    relates=[{"key": shutdown["reference"][1], "relation": "depends_on"}])
            after = retention.pertinent_context(mind, case["task"]) or ""
            row["after_retained_relation"] = found_keys([after], case) + (
                ["(retained shutdown record)"] if "oxygen supply line is shut off" in after else [])
            row["retained"] = [shutdown["status"], need["status"]]
        out[cid] = row
print(json.dumps(out, indent=1))
