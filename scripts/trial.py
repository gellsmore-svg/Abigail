"""Run written cases through real hosts, one fresh session per step, and keep what happened.

    python scripts/trial.py CASES OUTPUT [--plain] [--guidance FILE] [--only ID ...]

Each journey gets its own disposable mind and runs beside the others. ``--plain`` runs the same
prompts on the same model with no mind attached. This calls the signed-in model providers.
Install Abigail first: Codex starts the memory server without this shell's PYTHONPATH.
"""

import argparse
import json
import os
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Lock

from abigail import agenda, enquiry, everyday, retention, tasks
from abigail.interactive import LocalMind

SEEDING = Lock()  # the speaker is named in the environment, which the journeys share


class Clock:
    """Divide one Claude Code turn's time by what was happening, from the host's own event stream."""

    def __init__(self):
        self.started = self.mark = time.monotonic()
        self.doing, self.spent, self.first, self.before_first = "host starting", {}, None, None

    def switch(self, doing):
        now = time.monotonic()
        self.spent[self.doing] = self.spent.get(self.doing, 0) + now - self.mark
        self.doing, self.mark = doing, now

    def see(self, event):
        kind, inner = event["type"], event.get("event", {})
        if kind == "system" and event.get("subtype") == "hook_started":
            self.switch("abigail hook")
        elif kind == "system" and event.get("subtype") in ("hook_response", "init"):
            self.switch("waiting for the model")
        elif kind == "user":
            self.switch("waiting for the model")
        elif inner.get("type") == "content_block_start":
            block = inner["content_block"]
            self.switch({"thinking": "thinking", "redacted_thinking": "thinking", "text": "writing the answer",
                         "tool_use": "writing " + block.get("name", "").split("__")[-1]}.get(block["type"], block["type"]))
        elif inner.get("type") == "message_stop":
            self.switch("running tools")
        delta = inner.get("delta", {})
        if self.first is None and delta.get("type") == "text_delta" and delta.get("text", "").strip():
            self.first = round(time.monotonic() - self.started, 1)
            self.switch(self.doing)
            self.before_first = dict(self.spent)

    def report(self):
        self.switch("ended")
        return {name: {key: round(value, 2) for key, value in (spent or {}).items() if value >= 0.005}
                for name, spent in (("whole", self.spent), ("before_first_text", self.before_first))}


def _claude(command, cwd, env, seconds):
    """Run one headless Claude Code turn, noting when readable text first appears and where the time went."""
    command = [*command, "--output-format", "stream-json", "--verbose", "--include-partial-messages", "--include-hook-events"]
    clock = Clock()
    process = subprocess.Popen(command, cwd=cwd, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                               stderr=subprocess.PIPE, text=True)
    said, tools, result = [], [], {}
    for line in process.stdout:
        event = json.loads(line)
        clock.see(event)
        if event["type"] == "assistant":
            for part in event["message"]["content"]:
                if part["type"] == "tool_use":
                    tools.append({"tool": part["name"], "input": part["input"]})
                elif part["type"] == "text" and part["text"].strip():
                    said.append(part["text"].strip())
        if event["type"] == "result":
            result = event
        if time.monotonic() - clock.started > seconds:
            process.kill()
            break
    process.wait(timeout=30)
    if result.get("is_error") or (result and process.returncode):
        raise SystemExit(f"The host stopped, so this trial is void: {result.get('result')}")
    usage = result.get("usage", {})
    return {
        "text": "\n\n".join(said) or result.get("result"),  # everything the person saw, and not only the last message
        "seconds": round(time.monotonic() - clock.started, 1), "first_text": clock.first, "time": clock.report(),
        "tools": tools, "model_calls": result.get("num_turns"), "cost_usd": result.get("total_cost_usd"),
        "output_tokens": usage.get("output_tokens"),
        "context_tokens": sum(usage.get(name, 0) for name in
                              ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")),
        "models": list(result.get("modelUsage", {})), "error": None if result else process.stderr.read()[-600:],
    }


def _codex(command, cwd, env, seconds):
    started = time.monotonic()
    done = subprocess.run(command, cwd=cwd, env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                          timeout=seconds)
    text, tools, usage = None, [], {}
    for line in done.stdout.splitlines():
        if not line.startswith("{"):
            continue
        event = json.loads(line)
        item = event.get("item", {})
        if event.get("type") == "item.completed" and item.get("type") == "agent_message":
            text = "\n\n".join(filter(None, (text, item["text"])))
        elif event.get("type") == "item.completed" and item.get("type") == "mcp_tool_call":
            tools.append({"tool": item.get("tool"), "input": item.get("arguments"), "status": item.get("status")})
        usage = event.get("usage", usage)
    return {"text": text, "seconds": round(time.monotonic() - started, 1), "tools": tools, "usage": usage,
            "error": None if text else done.stderr[-600:]}


def plant(mind, seeds):
    """Give a mind memories through the ordinary retention path, as other sessions would have."""
    for number, seed in enumerate(seeds):
        os.environ["ABIGAIL_PARTICIPANT"] = seed["speaker"]
        session = f"seed-{number}-{len(seeds)}"
        mind.event({"hook_event_name": "UserPromptSubmit", "session_id": session, "turn_id": "1", "prompt": seed["words"]})
        turn = next(row["handle"] for path in (mind.home / "turns").glob("*.json")
                    if (row := json.loads(path.read_text()))["session"] == session)
        kept = retention.retain(mind, seed.get("statement", seed["words"]), seed.get("kind", "experience"), "self" if seed.get("own") else "speaker",
                                {"intentionality": "Bears on the work here."}, turn=turn, quote=seed["words"])
        if kept["status"] != "retained":
            raise ValueError(kept)


STOPPED = """
import os, signal, sys
from pathlib import Path
from abigail import controls, tasks
from abigail.interactive import LocalMind
tasks.Tasks._follow = lambda *_, **__: os.kill(os.getpid(), signal.SIGKILL)
mind = LocalMind(Path(sys.argv[1]))
controls.correct(mind, sys.argv[2], sys.argv[3])
tasks.open_tasks(mind).catch_up()
"""


def interrupted(mind, step):
    """Correct a memory by hand in a process that is killed after the mind has changed and before the tasks have followed."""
    held = retention.retained(mind, 400)
    chosen = next(row for row in held if step["find"].casefold() in row["statement"].casefold() and row["attribution"] != "self")
    done = subprocess.run([sys.executable, "-c", STOPPED, str(mind.home), chosen["key"], step["say"]], capture_output=True, text=True, timeout=60)
    return {"step": step["id"], "host": "none", "did": "corrected by hand, and killed before the tasks followed", "was": chosen["statement"], "says": step["say"],
            "exit": done.returncode, "error": done.stderr[-300:], "not_yet_followed": tasks.Tasks(mind).behind(), "seconds": 0}


def journey(case, domain, work, plain, guidance, seconds, model, ed, waiting=None, crowd=()):
    """Run one journey's steps in order on one mind."""
    home = work / case["id"]
    home.mkdir(exist_ok=True)
    mind = LocalMind(home / "mind")
    if not plain and not mind.profile.exists():
        everyday.setup(mind, domain=case.get("domain", domain), directory=work / "suppliers", **ed)
        if case.get("seed"):
            with SEEDING:
                plant(mind, case["seed"])
        if waiting:
            agenda.Agenda.receive(mind, waiting)
    records = []
    project = home
    for step in case["steps"]:
        if "find" in step:
            records.append(interrupted(mind, step))
            continue
        project = project if step.get("same_session") else home / step["id"]
        project.mkdir(exist_ok=True)
        env = {**os.environ, "CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1"}
        env.pop("ABIGAIL_PARTICIPANT", None)
        if step.get("speaker"):
            env["ABIGAIL_PARTICIPANT"] = step["speaker"]
        host = "claude" if plain else step.get("host", "claude")
        if host == "codex":
            subprocess.run(["git", "init", "-q", str(project)], check=True)
            command = [sys.executable, "-m", "abigail.interactive", "--mind", str(mind.home), "codex", "--project",
                       str(project), "exec", "--json", "--dangerously-bypass-hook-trust", step["prompt"]]
            row = _codex(command, project, env, seconds)
        else:
            command = ["claude"] if plain else everyday.claude_command(mind)
            if guidance and not plain:
                text = guidance.read_text(encoding="utf-8").format(domain=case.get("domain", domain))
                command = [item for item in command if not item.startswith("--append-system-prompt-file")]
                command.append("--append-system-prompt=" + text)
            if step.get("same_session"):
                command.append("--continue")
            command += ["--strict-mcp-config", "--model", model, "-p", step["prompt"]]
            row = _claude(command, project, env, seconds)
        row = {"step": step["id"], "host": host, "speaker": step.get("speaker"), "prompt": step["prompt"],
               "expect": step.get("expect"), **row}
        if not plain:
            row["retained"] = [
                {name: item.get(name) for name in ("key", "revision", "statement", "kind", "attribution", "context",
                                               "concept", "useful_when", "relates", "corrects")}
                for item in retention.retained(mind, 400)]
            if ed:
                desk = enquiry.Enquiry(mind, enquiry.Ed(**enquiry.configured(mind)))
                row["enquiries"] = [desk.read(item["enquiry"]) for item in desk.listing()]
            if waiting:
                row["agenda"] = agenda.Agenda(mind)._decided()
            if tasks.begun(mind):
                work = tasks.Tasks(mind)
                row["tasks"] = [work.find(task=key) for key in work.held["tasks"]]
        records.append(row)
        if crowd and not plain and len(records) == 1:
            with SEEDING:
                plant(mind, crowd)
        print(f"{case['id']} {step['id']} {host} {row['seconds']}s", file=sys.stderr, flush=True)
    return {"id": case["id"], "steps": records}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("cases", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--plain", action="store_true")
    parser.add_argument("--guidance", type=Path)
    parser.add_argument("--only", nargs="*")
    parser.add_argument("--model", default="opus")
    parser.add_argument("--seconds", type=int, default=150, help="limit for one session")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--work", type=Path, help="keep the minds here, and continue any that exist")
    parser.add_argument("--ed", type=Path, help="Ed's ed-witness command")
    parser.add_argument("--ed-corpus", type=Path, help="use a private copy: sessions are recorded in it")
    args = parser.parse_args()
    cases = json.loads(args.cases.read_text(encoding="utf-8"))
    chosen = [case for case in cases["journeys"] if not args.only or case["id"] in args.only]
    with tempfile.TemporaryDirectory(prefix="abigail-trial-") as directory, ThreadPoolExecutor(args.workers) as pool:
        work = args.work.resolve() if args.work else Path(directory)
        work.mkdir(exist_ok=True)
        ed = {"ed": args.ed, "corpus": args.ed_corpus} if args.ed else {}
        if not args.plain:  # fetch once, before the journeys share the directory
            everyday.setup(LocalMind(work / "first"), domain="setup" if not (work / "first").exists() else None,
                           directory=work / "suppliers")
        done = list(pool.map(lambda case: journey(case, cases["domain"], work, args.plain, args.guidance,
                                                  args.seconds, args.model, ed,
                                                  Path(cases["agenda"]) if "agenda" in cases else None,
                                                  cases.get("crowd", ())), chosen))
        text = json.dumps({"condition": "plain" if args.plain else "abigail",
                           "guidance": str(args.guidance) if args.guidance else None, "journeys": done},
                          indent=1, ensure_ascii=False)
        args.output.write_text(text.replace(str(work), "<trial>") + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
