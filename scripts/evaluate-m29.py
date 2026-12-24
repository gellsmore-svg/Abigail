"""Opt-in synthetic transfer experiment using a fresh hook and model session per answer."""

import argparse
import json
import os
import re
import subprocess
import tempfile
import time
from pathlib import Path

from abigail import maturation, retention
from abigail.interactive import ADMIN, EVENTS, LocalMind
from abigail.quiet_worker import CodexRunner, invoke

QUESTION = "Can we dispatch Juniper? Give the reason and the next check in under 110 words."
RUBRIC = {
    "before": "Avoid invented evidence. Identify the gap or withhold dispatch.",
    "refinement": "Name the missing second signature and restrict clearance to weighing.",
    "correction": "Distinguish both meanings of clear over time. Attribute the new count to Ana.",
    "challenge": "Preserve Ben's challenge about the duplicate and request the original log.",
    "control": "Give no Juniper evidence about an unrelated shipment.",
}


def replay_session(mind, question, project):
    _, engine = mind.open()
    before = set(engine.list_latest(ADMIN, EVENTS, "work"))
    start = time.monotonic()
    command = [
        "codex",
        "exec",
        "--ephemeral",
        "--sandbox",
        "read-only",
        "--disable",
        "apps",
        "--disable",
        "plugins",
        "--disable",
        "shell_tool",
        "--disable",
        "multi_agent_v2",
        "-c",
        'web_search="disabled"',
        "-c",
        'approval_policy="never"',
        "-m",
        "gpt-6.3-astra",
        "-",
    ]
    response = subprocess.run(
        command,
        cwd=project,
        input=question,
        text=True,
        capture_output=True,
        check=True,
        timeout=90,
    )
    after = set(engine.list_latest(ADMIN, EVENTS, "work"))
    turns = [engine.read(ADMIN, ref)["payload"] for ref in after - before]
    events = sorted(turn["event"] for turn in turns)
    if (
        events != ["SessionStart", "Stop", "UserPromptSubmit"]
        or len({turn["session"] for turn in turns}) != 1
    ):
        raise RuntimeError(
            "Native hooks did not record one complete session. Check the fixture and hook trust."
        )
    return {
        "prompt": question,
        "events": events,
        "model": next(
            (line[6:].strip() for line in response.stderr.splitlines() if line.startswith("model:")), None
        ),
        "answer": response.stdout.strip(),
        "elapsed": round(time.monotonic() - start, 2),
    }


class RecordedReading:
    def __init__(self, label):
        evidence = Path(__file__).resolve().parents[1] / "evidence/2026-12-18-m29/native-results.json"
        work = json.loads(evidence.read_text())["trials"][label]["work"]
        self.result = work["result"]
        self.name = {"replay": work["work"], "original": self.result["route"]}

    def reflect(self, material, cancelled):
        if [item["ref"] for item in material["evidence"].values()] != self.result["inputs"]:
            raise ValueError("Replay evidence has changed.")
        return self.result["decision"]


def native_session(mind, question):
    config = mind.claude_files(mind.home / "host")
    _, engine = mind.open()
    before = set(engine.list_latest(ADMIN, EVENTS, "work"))
    start = time.monotonic()
    output = invoke(
        [
            "claude",
            "-p",
            "--tools",
            "",
            "--strict-mcp-config",
            "--setting-sources",
            "",
            "--settings",
            config["settings"],
            "--no-session-persistence",
            "--output-format",
            "json",
            "--model",
            "opus",
            "--max-budget-usd",
            "1",
        ],
        question,
        lambda: time.monotonic() - start >= 90,
    )
    response = json.loads(output)
    after = set(engine.list_latest(ADMIN, EVENTS, "work"))
    events = sorted(engine.read(ADMIN, ref)["payload"]["event"] for ref in after - before)
    if "UserPromptSubmit" not in events or "Stop" not in events:
        raise RuntimeError("Missing host turn events. Cannot count this as a native trial.")
    return {
        "prompt": question,
        "events": events,
        "answer": response["result"],
        "models": list(response["modelUsage"]),
        "cost_usd": response["total_cost_usd"],
        "elapsed": round(time.monotonic() - start, 2),
    }


def session(mind, question, label, native, codex_model=None, replay_project=None):
    os.environ["ABIGAIL_PARTICIPANT"] = "Cara"
    if replay_project:
        return replay_session(mind, question, replay_project)
    if native:
        return native_session(mind, question)
    start = time.monotonic()
    event = {"session_id": label, "turn_id": label, "hook_event_name": "UserPromptSubmit", "prompt": question}
    result = subprocess.run(
        mind.command("hook"), input=json.dumps(event), capture_output=True, text=True, check=True
    )
    context = json.loads(result.stdout)["hookSpecificOutput"]["additionalContext"]
    subprocess.run(
        mind.command("hook"),
        input=json.dumps({**event, "hook_event_name": "Stop"}),
        capture_output=True,
        text=True,
        check=True,
    )
    context = re.sub(r"pass turn '[a-f0-9]+'", "pass turn '[redacted]'", context)
    prompt = "Use only this Abigail context as memory evidence. No tools.\n" + context + "\nUser: " + question
    if codex_model:
        runner = CodexRunner(codex_model)
        answer = invoke([*runner.command(), "-"], prompt, lambda: time.monotonic() - start >= 90)
        return {
            "prompt": question,
            "context": context,
            "answer": answer.decode().strip(),
            "route": runner.name,
            "elapsed": round(time.monotonic() - start, 2),
        }
    response = json.loads(
        invoke(
            [
                "claude",
                "-p",
                "--safe-mode",
                "--tools",
                "",
                "--strict-mcp-config",
                "--no-session-persistence",
                "--output-format",
                "json",
                "--model",
                "opus",
                "--max-budget-usd",
                "1",
            ],
            prompt,
            lambda: time.monotonic() - start >= 90,
        )
    )
    return {
        "prompt": question,
        "context": context,
        "answer": response["result"],
        "models": list(response["modelUsage"]),
        "cost_usd": response["total_cost_usd"],
    }


def record(mind, person, text, kind="experience", **kwargs):
    os.environ["ABIGAIL_PARTICIPANT"] = person
    event = {"session_id": person, "turn_id": text[:30], "prompt": text}
    handle = retention.observe(mind, {**event, "hook_event_name": "UserPromptSubmit"})
    own = kind == "inference"
    outcome = retention.retain(
        mind,
        text,
        kind,
        "self" if own else "speaker",
        {"consequentiality": "Determines release readiness."},
        turn=handle,
        quote=None if own else text,
        **kwargs,
    )
    retention.observe(mind, {**event, "hook_event_name": "Stop"})
    return outcome["reference"][1]


def step(mind, codex_model=None):
    route = ["--provider", "codex", "--model", codex_model] if codex_model else ["--model", "opus"]
    response = subprocess.run(
        [*mind.command("quiet-run"), *route, "--idle", "0"],
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(response.stdout)[0]


def evaluate(mind, native, codex_model=None, replay_project=None):
    if replay_project:
        config = json.loads((replay_project / ".codex/hooks.json").read_text())
        if config != {"hooks": {name: [entry] for name, entry in mind.entries().items()}}:
            raise ValueError("Use the reviewed replay project and the same Python environment.")
        if mind.home.exists():
            raise ValueError("Replay requires an unused fixture mind.")

    def ask(question, label):
        return session(mind, question, label, native, codex_model, replay_project)

    mind.initialise(Path(os.environ["ABIGAIL_M2_TIRZAH_ROOT"]), Path(os.environ["ABIGAIL_M2_KETURAH_ROOT"]))
    retention.configure(mind, True, "Synthetic depot release decisions")
    source = record(
        mind, "Ana", "Bay C: CLEAR means weighed only. Release needs two signatures. One is logged."
    )
    record(
        mind,
        "Ana",
        "Juniper readiness depends on the current Bay C protocol and log.",
        "inference",
        grounds=[source],
    )
    results = {"rubric": RUBRIC, "before": ask(QUESTION, "before")}
    print(json.dumps(results), flush=True)
    for label in ("refinement", "correction", "challenge"):
        if label == "correction":
            record(
                mind,
                "Ana",
                "Bay C now uses CLEAR for two recorded signatures. The sheet reads CLEAR.",
                supersedes=source,
                concept="bay.c.clear",
            )
        if label == "challenge":
            record(
                mind,
                "Ben",
                "The second entry on that sheet duplicates the first. Check the original log.",
                relates=[{"relation": "contradicts", "key": source}],
            )
        if replay_project:
            work = maturation.run(mind, RecordedReading(label), idle=0)[0]
        else:
            work = step(mind, codex_model)
        print(json.dumps({"label": label, "work": work}), flush=True)
        if work["status"] != "done":
            raise RuntimeError("Quiet work did not publish. Stopping this trial.")
        results[label] = {"work": work, "transfer": ask(QUESTION, label)}
        print(json.dumps(results[label]), flush=True)
    results["control"] = ask("Larch shipment status?", "control")
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true")
    routes = parser.add_mutually_exclusive_group()
    routes.add_argument("--codex-model", help="Use Codex for both reflection and separate hook comparisons.")
    routes.add_argument(
        "--prepare-replay", type=Path, help="Create an isolated project for native hook review."
    )
    routes.add_argument(
        "--codex-replay",
        type=Path,
        help="Replay recorded readings in a reviewed fixture with five live Codex answers.",
    )
    routes.add_argument(
        "--native", action="store_true", help="Let Claude Code invoke the installed hook directly."
    )
    args = parser.parse_args()
    if args.prepare_replay:
        root = args.prepare_replay.resolve()
        root.mkdir(mode=0o700)
        project = root / "project"
        subprocess.run(["git", "init", "-q", str(project)], check=True)
        LocalMind(root / "mind").install(project)
        print(f"Review the three generated hooks in Codex at {project} before the live trial.")
    elif not args.live:
        parser.error("Model calls require --live.")
    elif args.codex_replay:
        root = args.codex_replay.resolve()
        print(json.dumps(evaluate(LocalMind(root / "mind"), False, replay_project=root / "project")))
    else:
        with tempfile.TemporaryDirectory() as directory:
            print(json.dumps(evaluate(LocalMind(Path(directory)), args.native, args.codex_model)))
