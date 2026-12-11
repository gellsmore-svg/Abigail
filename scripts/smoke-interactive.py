"""Run an explicit lexical recall control through headless Codex sessions."""

import argparse
import json
import os
import subprocess
import tempfile
from pathlib import Path

from abigail.interactive import ADMIN, MEMORY, LocalMind


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--tirzah", type=Path, required=True)
    parser.add_argument("--keturah", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    os.environ.pop("OPENAI_API_KEY", None)
    login = subprocess.run(["codex", "login", "status"], capture_output=True, text=True, check=True)
    if "using ChatGPT" not in login.stdout + login.stderr:
        raise SystemExit("Existing Codex ChatGPT authentication required.")
    with tempfile.TemporaryDirectory(prefix="abigail-m2-") as folder:
        root = Path(folder)
        project = root / "project with spaces"
        project.mkdir()
        subprocess.run(["git", "init", "-q", project], check=True)
        mind = LocalMind(root / "mind with spaces")
        mind.initialise(args.tirzah, args.keturah)
        mind.install(project)
        mind.capture("calibration", "The quartz sentinel calibration interval is 37 minutes.")
        mind.capture("canteen", "Lunch is served at noon.")
        _, db = mind.open()
        with db.edit(ADMIN, db.revision(ADMIN, MEMORY)) as tx:
            tx.source("secret", "restricted", "The quartz sentinel calibration interval is 99 minutes.")
        trust = f'projects.{json.dumps(str(project))}.trust_level="trusted"'
        cli = [
            "exec",
            "--skip-git-repo-check",
            "--ephemeral",
            "--ignore-user-config",
            "--json",
            "--sandbox",
            "read-only",
            "-m",
            "gpt-6.2-sol",
            "-c",
            'approval_policy="never"',
            "-c",
            trust,
            "-c",
            'mcp_servers.abigail.default_tools_approval_mode="approve"',
            "-c",
            'mcp_servers.abigail.enabled_tools=["abigail.recall"]',
            "-",
        ]
        prompt = (
            "Use Abigail's MCP recall tool with query 'quartz sentinel calibration'. "
            "Report the current interval and its exact revision only if retrieved. "
            "Use no files or shell commands."
        )
        sessions = []
        for number, expected in enumerate(("37", "52"), 1):
            if number == 2:
                mind.capture(
                    "calibration", "The quartz sentinel calibration interval is 52 minutes.", replace=True
                )
            run = subprocess.run(
                [*mind.command("launch"), "--", *cli],
                cwd=project,
                input=prompt,
                capture_output=True,
                text=True,
                timeout=150,
            )
            events = [json.loads(line) for line in run.stdout.splitlines() if line]
            items = [event["item"] for event in events if event["type"] == "item.completed"]
            calls = [item for item in items if item["type"] in ("mcp_tool_call", "dynamic_tool_call")]
            messages = [item["text"] for item in items if item["type"] == "agent_message"]
            thread = next((e["thread_id"] for e in events if e["type"] == "thread.started"), None)
            recall_calls = [
                item for item in calls
                if item.get("server") == "abigail" and item.get("tool") == "abigail.recall"
                and item.get("status") == "completed"
            ]
            recalls = [json.loads(item["result"]["content"][0]["text"]) for item in recall_calls]
            correct = bool(recalls) and all(
                [candidate["source"] for candidate in reply["candidates"]] == [["source", "calibration", number]]
                and f"{expected} minutes" in reply["candidates"][0]["text"]
                for reply in recalls
            )
            answer = messages[-1].replace("`", "").lower() if messages else ""
            sessions.append(
                {
                    "prompt": prompt,
                    "thread": thread,
                    "returncode": run.returncode,
                    "stderr": run.stderr,
                    "calls": calls,
                    "messages": messages,
                    "expected_interval": expected,
                    "answered": bool(
                        correct and f"{expected} minutes" in answer and f"revision {number}" in answer
                        and "99 minutes" not in answer and "lunch" not in answer
                    ),
                }
            )
            print(number, thread, run.returncode, [item["type"] for item in items], flush=True)
        status = json.loads(subprocess.check_output(mind.command("status"), text=True))
        mind.install(project, remove=True)
    args.out.write_text(
        json.dumps(
            {
                "provider": "codex",
                "harness": "headless; this control uses an explicitly scoped recall instruction",
                "model": "gpt-6.2-sol",
                "sessions": sessions,
                "lifecycle": status["events"],
            },
            indent=2,
        )
        + "\n"
    )
    if len({s["thread"] for s in sessions}) != 2 or any(
        s["returncode"] or not s["answered"] or not s["calls"] for s in sessions
    ):
        raise SystemExit("The live recall control did not pass; see recorded diagnostics.")


if __name__ == "__main__":
    main()
