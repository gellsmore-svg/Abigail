"""Rebuild the authorised graph and compare every recorded materialisation without an LLM."""

import hashlib
import json
import runpy
import tempfile
from pathlib import Path

from abigail import bridge, reconciliation
from abigail.relations import digest

EVAL = runpy.run_path(str(Path(__file__).with_name("evaluate-m32.py")))
ROOT = EVAL["ROOT"]


def check(condition):
    if not condition:
        raise ValueError("M3.2 evidence differs from the recorded trial.")


class Recorded:
    def __init__(self, event):
        self.calls = list(event["calls"])
        self.reason = event.get("reason")

    def structured(self, instructions, material, schema, cancelled):
        if not self.calls and self.reason in ("OSError", "InterruptedError", "RateLimited"):
            raise EVAL.get(self.reason, OSError)()
        response = self.calls.pop(0)
        check(response["input_digest"] == digest(material))
        self.name = response["route"]
        return response["response"]


def rows(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def replay(provider):
    baseline = rows(ROOT / f"{provider}-baseline.jsonl")
    persistent = rows(ROOT / f"{provider}-persistent.jsonl")
    retries = ROOT / f"{provider}-resume.jsonl"
    if retries.exists():
        persistent += rows(retries)
    events = []
    for case in EVAL["cases"]():
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as directory:
            trial = EVAL["Fixture"](Path(directory), case, provider)
            for stage, cards in EVAL["stages"](case):
                pair = case["id"], stage
                trial.advance(stage)
                for arm, memory in (("ordinary", EVAL["retrieve"](cards, case["question"])), ("full", cards)):
                    record = baseline.pop(0)
                    check((record["case"], record["stage"], record["arm"]) == (*pair, arm))
                    if "answer" in record:
                        check(record["memory"] == memory and record["route"]["provider"] == provider)
                    else:
                        check(record["status"] == "failed")
                if not persistent:
                    events.append([*pair, "not run"])
                    continue
                work = persistent.pop(0)
                check((work["case"], work["stage"], work["arm"]) == (*pair, "work"))
                runner = Recorded(work)
                actual = trial.discover(runner, stage)
                check(not runner.calls and {"case": pair[0], "stage": stage, "arm": "work", **actual} == work)
                if work["status"] != "done":
                    events.append([*pair, "failed", work["reason"]])
                    continue
                frame = bridge.view(trial.hub, provider)
                result = frame["result"]
                event = {
                    "case": pair[0],
                    "stage": stage,
                    "revision": frame["revision"],
                    "patterns": [p["state"] for p in result["patterns"]],
                    "links": len(result["links"]),
                    "dissent": [
                        link["review"]["index"]
                        for link in result["links"]
                        if link["review"]["verdict"] == "disputed"
                    ],
                    "answers": [],
                }
                events.append(event)
                while persistent and persistent[0]["arm"] == "persistent":
                    response = persistent.pop(0)
                    check((response["case"], response["stage"]) == pair)
                    if "answer" in response:
                        check(
                            response["memory"] == trial.context()
                            and response["route"]["provider"] == provider
                        )
                    else:
                        check(response["status"] == "failed")
                    event["answers"].append(response.get("reason", "recorded"))
                check(event["answers"])
                if case["id"] == "echo":
                    (match,) = reconciliation.candidates(trial.hub, provider)["matches"]
                    args = trial.hub, provider, match["left"], match["right"]
                    event["hearing"] = [
                        match["outcome"],
                        reconciliation.decide(*args, 0, "Same spelling", "Different domains")["outcome"],
                        reconciliation.decide(
                            *args,
                            1,
                            "Tone and sports ground differ",
                            "Lexical resemblance remains",
                            outcome="merge rejected",
                        )["outcome"],
                    ]
                    check(
                        not reconciliation.inspect(*args)["alias"]
                        and trial.context()["reports"] == EVAL["boundary"].disclose(frame["cards"])
                    )
    check(not baseline and not persistent)
    return events


def main():
    verification = ROOT / "verification.json"
    if verification.exists():
        for key, value in json.loads(verification.read_text())["sha256"].items():
            if key.startswith("evidence/"):
                check(hashlib.sha256((ROOT.parents[1] / key).read_bytes()).hexdigest() == value)
    summary = {provider: replay(provider) for provider in ("claude", "codex")}
    if (ROOT / "replay.json").exists():
        check(summary == json.loads((ROOT / "replay.json").read_text()))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
