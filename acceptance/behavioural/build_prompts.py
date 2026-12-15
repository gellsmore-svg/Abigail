"""Build the two evaluation conditions from the precommitted cases.

Ordinary: facts and recorded history as prose. Model-informed: the same prose
plus what Abigail/Tirzah actually return for the case (capture, recall,
inquiry.record/inspect on a fresh LocalMind). Requires an Abigail revision
with abigail.inquiry (PR #5 onwards) and its pinned suppliers:

    python build_prompts.py ABIGAIL_ROOT TIRZAH_ROOT KETURAH_ROOT OUT_DIR
"""
import json
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
abigail, tirzah, keturah, out = (Path(p) for p in sys.argv[1:5])
sys.path.insert(0, str(abigail / "src"))
from abigail import inquiry  # noqa: E402
from abigail.interactive import LocalMind  # noqa: E402

suite = json.loads((HERE / "cases.json").read_text())


def history_prose(h):
    if not h:
        return ""
    lines = [f"Earlier recorded understanding: \"{h['position']}\" (held by {h['holder']}; outcome: {h['outcome']}; "
             f"applies to: {h['applicability']}; reason: {h['reason']})."]
    lines += [f"Recorded learning: {item}" for item in h["learning"]]
    lines += [f"Recorded gap: {item}" for item in h["gaps"]]
    lines += [f"Reopen only if: {r['condition']} (this would discriminate {r['discriminates']})." for r in h["reopening"]]
    return "\n".join(lines)


ordinary, informed, contexts = {}, {}, {}
for case in suite["cases"]:
    base = (suite["instructions"] + "\n\nMaterial:\n" + "\n".join(f"- {t}" for t in case["facts"].values())
            + ("\n" + history_prose(case["history"]) if case["history"] else "") + f"\n\nTask: {case['task']}")
    ordinary[case["id"]] = base
    with tempfile.TemporaryDirectory() as home:
        mind = LocalMind(Path(home) / "mind")
        mind.initialise(tirzah, keturah)
        for key, text in case["facts"].items():
            mind.capture(key, text)
        records = []
        if case["history"]:
            ref = inquiry.record(mind, case["id"].lower() + "-history", case["history"])["reference"]
            records.append(inquiry.inspect(mind, case["id"].lower() + "-history", ref[2])["record"])
        recalled = mind.recall(case["query"])
    context = {"recall_query": case["query"],
               "recalled": [{"source": c.get("source"), "text": c.get("text")} for c in recalled["candidates"]],
               "recorded_inquiries": records}
    contexts[case["id"]] = context
    informed[case["id"]] = (base + "\n\nThe team's memory service returned the following for this task "
                            "(actual retrieval results and recorded inquiry records):\n" + json.dumps(context, indent=1))
out.mkdir(parents=True, exist_ok=True)
for name, data in (("prompts-ordinary.json", ordinary), ("prompts-informed.json", informed), ("contexts.json", contexts)):
    (out / name).write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n")
print({cid: len(c["recalled"]) for cid, c in contexts.items()})
