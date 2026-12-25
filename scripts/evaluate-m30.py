"""Live paired evaluation on the precommitted, unlabelled discovery inputs."""

import argparse
import hashlib
import json
import os
import runpy
import subprocess
import tempfile
from pathlib import Path

from abigail import discovery, maturation, ontology, optional, retention
from abigail.interactive import ADMIN, READER, LocalMind

HERE = Path(__file__).resolve()
CORPUS = HERE.parents[1] / "evidence/2026-12-18-m30/scenarios.json"
COMMITMENT = "c117c73907bfbfb9e44cfedca654c434dd3301b454dabb0b8f6ce8cd17fe6e25"
BASE = runpy.run_path(str(HERE.with_name("evaluate-m29.py")))


def command(mind, action, *args):
    return json.loads(subprocess.check_output([*mind.command(action), *args], text=True, timeout=120))


def initialise(mind):
    mind.initialise(Path(os.environ["ABIGAIL_M2_TIRZAH_ROOT"]), Path(os.environ["ABIGAIL_M2_KETURAH_ROOT"]))
    retention.configure(mind, True, "Synthetic evidence")
    _, engine = mind.open()
    with engine.edit(ADMIN, engine.revision(ADMIN, optional.MEANINGS)) as edit:
        edit.grant(READER, optional.MEANINGS, {"read"})
    module = optional._load(
        "mahalath.tirzah_intake", Path(os.environ["ABIGAIL_M2_MAHALATH_ROOT"]), optional.MAHALATH
    )
    module.TirzahLexicon(engine, ADMIN, optional.MEANINGS).configure()


def evaluate(home, case, args):
    mind = LocalMind(home)
    initialise(mind)
    keys = [BASE["record"](mind, person, text) for person, text in case["reports"]]

    def emit(stage, data):
        print(json.dumps({"case": case["id"], "stage": stage, "data": data}, ensure_ascii=False), flush=True)

    def answer(stage):
        emit(
            stage,
            BASE["session"](
                LocalMind(home),
                case["question"],
                stage,
                False,
                args.model if args.provider == "codex" else None,
            ),
        )

    def discover(stage):
        step = command(
            mind,
            "ontology-run",
            "--idle",
            "0",
            "--provider",
            args.provider,
            "--model",
            args.model,
            "--mahalath-root",
            os.environ["ABIGAIL_M2_MAHALATH_ROOT"],
            "--milcah-root",
            os.environ["ABIGAIL_M2_MILCAH_ROOT"],
        )[0]
        emit(stage, step)
        if step["status"] != "done":
            raise RuntimeError(step)
        if "unit" in step:
            emit(stage + "-unit", command(mind, "ontology-inspect", step["unit"][0]))
            for index, unit in enumerate(step.get("units", [])[1:], 2):
                emit(f"{stage}-unit-{index}", command(mind, "ontology-inspect", unit[0]))

    emit("before-units", command(mind, "ontology-list"))
    answer("before")
    discover("discovery")
    answer("after")
    if "correction" in case:
        index, statement = case["correction"]
        BASE["record"](mind, case["reports"][index][0], statement, supersedes=keys[index])
        emit("invalidated", command(mind, "ontology-list"))
        discover("reconsideration")
        answer("revised")


class Replay:
    name = "offline replay"

    def __init__(self, trial, stage):
        self.expected = trial.get(stage + "-unit")
        self.result = trial[stage]

    def structured(self, instructions, material, schema, cancelled):
        schema = discovery.schema()
        if self.expected:
            assert self.expected["inputs"] == [row["ref"] for row in material["evidence"].values()]
            return {key: self.expected[key] for key in schema["properties"]}
        assert self.result["action"] == "abstain"
        blank = {key: "" for key in schema["properties"]}
        return {
            **blank,
            "action": "abstain",
            "warrant": self.result["warrant"],
            "consonance": "unresolved",
            "alternatives": [],
            "citations": [],
        }


def hook(mind, question, session):
    event = {"session_id": str(session), "turn_id": str(session), "prompt": question}
    os.environ["ABIGAIL_PARTICIPANT"] = "Cara"
    for kind in ("UserPromptSubmit", "Stop"):
        raw = subprocess.check_output(
            mind.command("hook"), text=True, input=json.dumps({**event, "hook_event_name": kind})
        )
        if kind == "UserPromptSubmit":
            context = json.loads(raw)["hookSpecificOutput"]["additionalContext"]
    return context


def replay(home, case, sessions):
    trial = json.loads(CORPUS.with_name("live.json").read_text())[case["id"]]
    mind = LocalMind(home)
    initialise(mind)
    keys = [BASE["record"](mind, person, text) for person, text in case["reports"]]
    worker = ontology.Discovery(
        Path(os.environ["ABIGAIL_M2_MAHALATH_ROOT"]), Path(os.environ["ABIGAIL_M2_MILCAH_ROOT"])
    )
    assert not command(mind, "ontology-list")["items"]
    assert "Provisional cognitive units" not in hook(mind, case["question"], 0)
    revisions = []

    def apply(stage):
        runner = Replay(trial, stage)
        result = maturation.run(LocalMind(home), runner, step=worker.step, idle=0)[0]
        assert result["status"] == "done" and result["action"] == runner.result["action"]
        if runner.expected:
            assert result["unit"] == runner.result["unit"]
            item = command(mind, "ontology-inspect", result["unit"][0])
            assert item["available"] and item["grounds"] == runner.expected["grounds"]
            assert item["state"] == runner.expected["state"] and item["scrutiny"]["status"] == "examined"
            revisions.append(result["unit"])
            return item
        assert not command(mind, "ontology-list")["items"]
        return None

    current = apply("discovery")
    count = sessions if "correction" in case else 1
    for number in range(1, count + 1):
        if "correction" in case and number == count // 2 + 1:
            index, statement = case["correction"]
            BASE["record"](mind, case["reports"][index][0], statement, supersedes=keys[index])
            assert not command(mind, "ontology-list")["items"][0]["available"]
            assert current["id"] not in hook(mind, case["question"], "invalidated")
            current = apply("reconsideration")
            assert revisions[0][0] == revisions[1][0] and revisions[1][1] == 2
        context = hook(LocalMind(home), case["question"], number)
        if current:
            assert current["id"] in context and current["claim"] in context
            if len(revisions) == 2:
                assert trial["discovery-unit"]["claim"] not in context
        else:
            assert "Provisional cognitive units" not in context
    if len(revisions) == 2:
        old = command(mind, "ontology-inspect", current["id"], "--revision", "1")
        assert not old["available"] and old["claim"] == trial["discovery-unit"]["claim"]
    print(
        json.dumps(
            {
                "case": case["id"],
                "verified_post_discovery_sessions": count,
                "revisions": revisions,
                "action": trial["discovery"]["action"],
            }
        ),
        flush=True,
    )


def main():
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--live", action="store_true")
    mode.add_argument("--replay", action="store_true")
    parser.add_argument("--sessions", type=int, default=30)
    parser.add_argument("--provider", choices=("codex", "claude"))
    parser.add_argument("--model")
    parser.add_argument("--case")
    args = parser.parse_args()
    if args.live and not (args.provider and args.model):
        parser.error("Supply both provider and model for a live run.")
    if not __debug__ or not 2 <= args.sessions <= 100:
        parser.error("Enable assertions and select 2 to 100 sessions.")
    if args.provider == "claude" and args.model != "opus":
        parser.error("The Claude answer harness uses opus.")
    corpus = CORPUS.read_bytes()
    if hashlib.sha256(corpus).hexdigest() != COMMITMENT:
        raise ValueError("Changed scenarios.")
    cases = json.loads(corpus)["cases"]
    if args.case and args.case not in {case["id"] for case in cases}:
        parser.error("Unknown scenario.")
    for case in cases:
        if not args.case or args.case == case["id"]:
            with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as directory:
                if args.live:
                    evaluate(Path(directory) / "mind", case, args)
                else:
                    replay(Path(directory) / "mind", case, args.sessions)


if __name__ == "__main__":
    main()
