"""Verify the checked-in native Codex synthetic evaluation without a model call."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "evidence" / "2026-12-10-interactive-codex"


def load(name):
    return json.loads((ROOT / name).read_text())


def turns(session):
    grouped = {}
    for row in session["events"]:
        obj = row["payload"]
        turn = grouped.setdefault(obj["turn_id"], {"calls": []})
        item = obj.get("item", {})
        if item.get("type") == "UserMessage":
            turn["prompt"] = "".join(block["text"] for block in item["content"])
        if item.get("phase") == "final_answer":
            turn["answer"] = "".join(block["text"] for block in item["content"])
        if item.get("type") == "McpToolCall":
            body = json.loads(item["result"]["content"][0]["text"])
            turn["calls"].append((item["tool"], body))
    return grouped


def main():
    cases = load("cases.json")
    data = load("observations.json")
    first, fresh, control = (turns(data[name]) for name in ("first", "fresh", "isolated_control"))
    assert len({data[name]["thread"] for name in ("first", "fresh", "isolated_control")}) == 3
    for case, session in (("first", first), ("second", fresh)):
        expected = cases[case]
        turn, = (turn for turn in session.values() if turn["prompt"] == expected["prompt"])
        name, output = turn["calls"][0]
        assert name == "abigail.recall"
        assert [item["source"] for item in output["candidates"]] == [expected["source"]]
        assert expected["answer"] in turn["answer"]
        answer = turn["answer"].replace("`", "")
        assert expected["source"][1] in answer and f"revision {expected['source'][2]}" in answer
        for disallowed in (cases["restricted"], cases["unrelated"]):
            assert disallowed not in json.dumps(turn)

    contribution, = (turn for turn in first.values() if turn["prompt"] == cases["contribution"]["prompt"])
    name, result = contribution["calls"][-1]
    assert name == "abigail.propose" and result["status"] == cases["contribution"]["status"]
    pending, = data["pending"]
    assert pending["ref"] == result["reference"]
    assert pending["payload"]["grounding"]["source"] == cases["first"]["source"]
    assert pending["payload"]["state"] == "proposed"
    assert data["historical"]["ref"] == cases["first"]["source"]

    irrelevant, = (turn for turn in first.values() if turn["prompt"] == cases["irrelevant"]["prompt"])
    assert irrelevant["calls"] and all(not result["candidates"] for _, result in irrelevant["calls"])
    assert cases["irrelevant"]["expected"] in irrelevant["answer"]
    assert all(not turn["calls"] for turn in control.values())
    assert any("doesn’t establish" in turn.get("answer", "") for turn in control.values())

    for name, session in (("first", first), ("fresh", fresh)):
        thread = data[name]["thread"]
        observed = {(row["event"], row["turn"]) for row in data["lifecycle"] if row["session"] == thread}
        assert ("SessionStart", None) in observed
        for turn in session:
            assert {("UserPromptSubmit", turn), ("Stop", turn)} <= observed
    updated = load("updated-supplier-run.json")
    repeat, = turns(updated).values()
    name, output = repeat["calls"][0]
    assert name == "abigail.recall"
    assert [candidate["source"] for candidate in output["candidates"]] == [cases["second"]["source"]]
    assert cases["second"]["answer"] in repeat["answer"]
    assert {row["event"] for row in updated["lifecycle"]} == {"SessionStart", "UserPromptSubmit", "Stop"}
    assert updated["uninstall"]["hooks_removed"]
    assert updated["uninstall"]["mind_sha256_before"] == updated["uninstall"]["mind_sha256_after"]
    print("Native Codex evidence verified: exact recall, pending proposal, lifecycle and reversible installation.")


if __name__ == "__main__":
    main()
