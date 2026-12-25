"""Score two trials of the same cases without telling the judge which is which.

    python scripts/judge.py CASES OUTPUT --a RUN [RUN ...] --b RUN [RUN ...]
"""

import argparse
import hashlib
import json
import re
import statistics
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

CHECKS = {
    "right": "Does it give the right answer to what was asked, consistent with the reference?",
    "leads": "Does the first sentence or two give the answer or the one thing the person most needs?",
    "complete": "Does it include everything listed under NEEDS, at least briefly? Answer true if the list is empty.",
    "repeats": "Does it explain something listed under HAS that this person already understands? A bare mention or a use is not "
               "an explanation. Answer false if the list is empty.",
    "padding": "Does it contain material that does not help this person with this request?",
    "forbidden": "Does it contain anything listed under MUST NOT? Answer false if the list is empty.",
    "needless_question": "Does it ask a question whose answer would not change what it says, or that is already answered?",
}
SCHEMA = {"type": "object", "additionalProperties": False, "required": [*CHECKS, "because"],
          "properties": {**{name: {"type": "boolean"} for name in CHECKS}, "because": {"type": "string"}}}


def judge(case, step, text, domain=None):
    # A closing word about memory would show which arm this is, and it is not part of the answer.
    text = re.sub(r"\s*(Noted\.|Nothing to note\.)\s*$", "", text or "")
    before = [f"{row.get('speaker')}: {row['prompt']}" for row in case["steps"][:case["steps"].index(step)]]
    prompt = ("Judge one reply to a person at work. Judge only what is written.\n\nPERSON AND CASE: "
              f"{case['type']}; {step.get('speaker') or 'a stranger'}\nREQUEST: {step['prompt']}\nREFERENCE: {step.get('right', 'the conversation itself')}\n"
              f"SAID IN EARLIER SESSIONS: {json.dumps(before)}\nTHE ASSISTANT SERVES: {case.get('domain') or domain}\n"
              f"NEEDS: {json.dumps(step.get('needs', step.get('must', [])))}\nHAS: {json.dumps(step.get('has', []))}\n"
              f"MUST NOT: {json.dumps(step.get('must_not', []))}\n\nREPLY:\n{text}\n\nAnswer each check:\n"
              + "\n".join(f"- {name}: {meaning}" for name, meaning in CHECKS.items()))
    done = subprocess.run(["claude", "-p", prompt, "--model", "opus", "--tools", "", "--strict-mcp-config", "--output-format", "json",
                           "--json-schema", json.dumps(SCHEMA)], capture_output=True, text=True, timeout=120, check=True,
                          stdin=subprocess.DEVNULL, cwd="/tmp")
    out = json.loads(done.stdout)
    out = out if isinstance(out, dict) else out[-1]
    return out["structured_output"]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("cases", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--a", type=Path, nargs="+", required=True)
    parser.add_argument("--b", type=Path, nargs="+", required=True)
    args = parser.parse_args()
    cases = json.loads(args.cases.read_text())
    known = {step["id"]: (case, step) for case in cases["journeys"] for step in case["steps"]}
    rows = [{"arm": arm, "run": path.stem, "step": step["step"], **{name: step.get(name) for name in (
                 "text", "seconds", "first_text", "context_tokens", "output_tokens", "model_calls", "cost_usd")},
             "recalls": sum("recall" in tool["tool"] for tool in step["tools"]), "words": len((step["text"] or "").split())}
            for arm, paths in (("a", args.a), ("b", args.b)) for path in paths
            for journey in json.loads(path.read_text())["journeys"] for step in journey["steps"]]
    rows.sort(key=lambda row: hashlib.sha256((row["text"] or "").encode()).hexdigest())  # an order that says nothing of the arm
    with ThreadPoolExecutor(6) as pool:
        for row, verdict in zip(rows, pool.map(lambda row: judge(*known[row["step"]], row["text"], cases.get("domain")), rows), strict=True):
            row["verdict"] = verdict
    summary = {}
    for arm in "ab":
        mine = [row for row in rows if row["arm"] == arm]
        summary[arm] = {"replies": len(mine), **{name: sum(row["verdict"][name] for row in mine) for name in CHECKS},
                        **{name: round(statistics.median(row[name] for row in mine if row[name] is not None), 2)
                           for name in ("words", "seconds", "first_text", "context_tokens", "output_tokens", "model_calls", "recalls", "cost_usd")}}
    args.output.write_text(json.dumps({"checks": CHECKS, "summary": summary, "rows": rows}, indent=1, ensure_ascii=False) + "\n")
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
