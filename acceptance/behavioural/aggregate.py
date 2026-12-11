"""Unblind and aggregate scores exactly as SCORING.md specifies (fraction of tagged checks passed)."""
import collections
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
run = Path(sys.argv[1])
suffix = sys.argv[2] if len(sys.argv) > 2 else ""  # "" for v1, "-v2" for the memory-only addendum
cases = json.loads((HERE / "cases.json").read_text())["cases"]
scores = json.loads((run / f"scores{suffix}.raw.json").read_text())
key = json.loads((run / f"blinding-key{suffix}.json").read_text())
measure = {check["id"]: check["measure"] for case in cases for check in case["rubric"]}
totals = collections.defaultdict(lambda: [0, 0])
per_case = {}
for case in cases:
    cid = case["id"]
    per_case[cid] = {}
    for label in ("X", "Y"):
        condition = key[cid][label]
        results = scores[cid][label]
        passed = [cid_check for cid_check, verdict in results.items() if verdict["result"] == "pass"]
        per_case[cid][condition] = {"passed": len(passed), "of": len(results),
                                    "failed": sorted(set(results) - set(passed))}
        for check, verdict in results.items():
            cell = totals[(measure[check], condition)]
            cell[0] += verdict["result"] == "pass"
            cell[1] += 1
summary = {}
for (m, condition), (p, n) in sorted(totals.items()):
    summary.setdefault(m, {})[condition] = f"{p}/{n}"
(run / f"scores-unblinded{suffix}.json").write_text(json.dumps({"by_measure": summary, "by_case": per_case}, indent=1) + "\n")
print(json.dumps(summary, indent=1))
for cid, row in per_case.items():
    other = next(name for name in row if name != "ordinary")
    print(cid, "ordinary", row["ordinary"]["passed"], "/", row["ordinary"]["of"], "|", other, row[other]["passed"], "/",
          row[other]["of"], "| failed:", row["ordinary"]["failed"], row[other]["failed"])
