"""Check the published synthetic evidence without an online model route."""

import json
from pathlib import Path

EVIDENCE = Path(__file__).resolve().parents[1] / "evidence" / "2026-12-10-m26"


def load(name):
    return json.loads((EVIDENCE / name).read_text())


def events(run, kind):
    return [row["payload"]["item"] for row in run if row["payload"]["item"]["type"] == kind]


def calls(run, tool):
    return [json.loads(item["result"]["content"][0]["text"]) for item in events(run, "McpToolCall")
            if item["tool"] == tool and item.get("status") == "completed"]


def main():
    data = load("native-codex.json")
    case = load("recall-cases.json")
    graph, lexical, plain, cognition = (data[name]["items"] for name in ("graph", "lexical", "control", "cognition"))
    ref = case["expected"]["ref"]
    first, *later = calls(graph, "abigail.recall")
    hit, = [candidate for candidate in first["candidates"] if candidate["source"] == ref]
    assert hit["relationship"]["status"] == "candidate"
    assert len(hit["relationship"]["path"]) == 2
    assert all(not turn["candidates"] for turn in later)
    lexical_calls = calls(lexical, "abigail.recall")
    assert ref not in [candidate["source"] for candidate in lexical_calls[0]["candidates"]]
    assert any(candidate["source"] == ref for turn in lexical_calls[1:] for candidate in turn["candidates"])
    assert not calls(plain, "abigail.recall")
    assert "VAULT-RESTRICTED" not in json.dumps(data)
    contexts = calls(cognition, "abigail.context")
    assert not contexts[0]["candidates"]
    assert any(hit["expression"] == "countersignature" for turn in contexts[1:] for hit in turn["candidates"])
    scrutiny, = calls(cognition, "abigail.finish_scrutiny")
    assert scrutiny["status"] == "examined" and scrutiny["stop"]["reason"] == "unresolved_dissonance"
    assert len(scrutiny["sources"]) == 3
    reflection = load("reflection-readback.json")
    assert reflection["status"] == "done" and reflection["result"]["disposition"] == "non-progress"
    assert reflection["result"]["learning"] and reflection["result"]["reopening"]
    print("M2.6 evidence verified for graph recall, controls, native cognition and durable reflection.")


if __name__ == "__main__":
    main()
