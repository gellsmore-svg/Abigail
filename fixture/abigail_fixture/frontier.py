"""Run the model-under-test through an existing ChatGPT-authenticated Codex harness."""

from __future__ import annotations

import json
import os
import subprocess
import tempfile
import time

from abigail.model_reasoner import PARTICIPANT_SYSTEM, SYSTEM, ModelUnavailable, participant_format


class FrontierReasoner:
    def __init__(self, model: str, effort: str):
        self.model = model
        self.effort = effort
        self.name = f"codex:{model}"
        self.calls: list[dict] = []
        self.env = {k: v for k, v in os.environ.items() if k != "OPENAI_API_KEY"}
        login = self._run(["codex", "login", "status"])
        if login.returncode or "using ChatGPT" not in login.stdout + login.stderr:
            raise ModelUnavailable(
                "The frontier fixture requires an existing ChatGPT-authenticated Codex session."
            )
        version = self._run(["codex", "--version"])
        self.version = version.stdout.strip()

    def _run(self, command, **options):
        try:
            return subprocess.run(
                command, capture_output=True, text=True, env=self.env, timeout=180, **options
            )
        except (OSError, subprocess.TimeoutExpired) as error:
            raise ModelUnavailable(f"{self.name} harness did not complete: {error}") from error

    def reflect(self, material: dict) -> dict:
        context = material.get("participant_context")
        prompt = (
            "You are the model under test. Work only from this synthetic input. Do not use tools, read files, "
            "or search. Return one JSON object with no Markdown or surrounding explanation.\n\n"
        )
        if context:
            prompt += PARTICIPANT_SYSTEM + "\nResponse schema:\n" + json.dumps(participant_format(material))
        else:
            prompt += SYSTEM
        prompt += "\n\nCase input:\n" + json.dumps(material, ensure_ascii=False, indent=1)
        started = time.monotonic()
        with tempfile.TemporaryDirectory(prefix="abigail-frontier-") as cwd:
            result = self._run(
                [
                    "codex",
                    "exec",
                    "--sandbox",
                    "read-only",
                    "--ephemeral",
                    "--ignore-user-config",
                    "--skip-git-repo-check",
                    "--json",
                    "-m",
                    self.model,
                    "-c",
                    'approval_policy="never"',
                    "-c",
                    f'model_reasoning_effort="{self.effort}"',
                    "-",
                ],
                cwd=cwd,
                input=prompt,
            )
        try:
            events = [json.loads(line) for line in result.stdout.splitlines() if line]
        except json.JSONDecodeError as error:
            raise ModelUnavailable(f"{self.name} returned invalid harness events.") from error
        completed = next((event for event in events if event["type"] == "turn.completed"), None)
        if result.returncode or completed is None:
            error = next((e.get("message") for e in events if e["type"] == "error"), None)
            raise ModelUnavailable(f"{self.name} did not finish: {error or result.stderr[:400]}")
        items = [e["item"] for e in events if e["type"] == "item.completed"]
        if any(item["type"] not in ("reasoning", "agent_message", "error") for item in items):
            raise ModelUnavailable(f"{self.name} used a tool outside the fixture input.")
        raw = "\n".join(item["text"] for item in items if item["type"] == "agent_message")
        call = {
            "model": self.model,
            "route": f"{self.version} exec, ChatGPT authentication",
            "reasoning_effort": self.effort,
            "duration_s": round(time.monotonic() - started, 1),
            "usage": completed.get("usage"),
            "input": prompt,
            "raw": raw,
        }
        self.calls.append(call)
        try:
            proposal = json.loads(raw)
            if not isinstance(proposal, dict):
                raise ValueError("Expected a JSON object.")
            if any(
                proposal.get(key) is not None and not isinstance(proposal[key], list)
                for key in ("consult", "contributions", "links", "enquiries")
            ):
                raise ValueError("Proposal collections must be lists.")
        except ValueError as error:
            call["parse_error"] = str(error)
            return {"_malformed": raw}
        return proposal
