"""Model-driven reasoner over a local Ollama HTTP endpoint (standard library only).

The prompt states Abigail's rules and the general purpose. It contains no
target relationship, expected enquiry or expected conclusion: those live only
in the independent evaluator. Raw model output is kept for the evidence
record; malformed output is reported, never repaired into a success.
"""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request

from .reflection import PROPOSAL_SCHEMA

SYSTEM = """You are the reflective reasoning component of Abigail, a system that develops \
evidence-grounded understanding over time. You receive Abigail's current understanding as JSON:
- statements: verbatim evidence sentences, each with its document, section and, for dialogue, the participant who said it;
- contributions: conceptual contributions Abigail already holds, with role, adoption, whose position it is, and the handles they rest on;
- links and enquiries already recorded;
- unread: authorised documents not yet read.

Reflect under the given purpose and propose changes as JSON. Rules:
1. Cite only handles that appear in the input. Every contribution must have grounds.
2. Keep who-said-what distinct. position_of is "abigail" for Abigail's own interpretation; use a participant key \
only when that participant's own statement is among the grounds. Never present an inference about someone as their statement.
3. A proposal, a role, influence or confidence is not a decision or an authority.
4. State adoption honestly: held, provisional, rejected or unresolved. Prefer unresolved when the evidence leaves a question open, \
and keep plausible alternatives rather than forcing agreement.
5. To change an existing contribution, set "revises" to its handle and give the additional grounds; the earlier version is \
kept automatically. Only propose something if it rests on a basis not already recorded; proposing nothing is acceptable.
6. Distinguish a disputed premise (what should count or matter) from a contested warrant (whether the evidence supports the \
conclusion) and record an unknown locus when you cannot tell.
7. For each enquiry judge separately (a) whether resolving it would be valuable and (b) whether asking a particular participant \
now is warranted, or whether it should stay an internal enquiry (for example because authorised evidence can answer it).
8. If an unread document might matter, list its handle in "consult"; you will then receive its content before deriving anything.

Respond with a single JSON object with exactly these keys (lists may be empty):
""" + json.dumps(PROPOSAL_SCHEMA, indent=1)


class ModelUnavailable(RuntimeError):
    """The model could not be consulted. Never substitute a stub result for this."""


class OllamaReasoner:
    def __init__(
        self, model: str | None = None, host: str | None = None, seed: int = 7, timeout: float = 900
    ):
        self.model = model or os.environ.get("ABIGAIL_MODEL", "gemma4:latest")
        self.host = (host or os.environ.get("OLLAMA_HOST", "http://localhost:11434")).rstrip("/")
        self.seed = seed
        self.timeout = timeout
        self.name = f"ollama:{self.model}"
        self.calls: list[dict] = []

    def reflect(self, material: dict) -> dict:
        body = {
            "model": self.model,
            "stream": False,
            "format": "json",
            "options": {"temperature": 0, "seed": self.seed, "num_ctx": 16384},
            "messages": [
                {"role": "system", "content": SYSTEM},
                {"role": "user", "content": json.dumps(material, indent=1, ensure_ascii=False)},
            ],
        }
        request = urllib.request.Request(
            f"{self.host}/api/chat", json.dumps(body).encode(), {"Content-Type": "application/json"}
        )
        started = time.monotonic()
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                reply = json.load(response)
        except urllib.error.HTTPError as error:
            detail = error.read().decode(errors="replace")[:500]
            raise ModelUnavailable(f"{self.name} returned HTTP {error.code}: {detail}") from error
        except urllib.error.URLError as error:
            raise ModelUnavailable(f"{self.name} unreachable at {self.host}: {error.reason}") from error
        raw = reply.get("message", {}).get("content", "")
        call = {
            "model": self.model,
            "seed": self.seed,
            "duration_s": round(time.monotonic() - started, 1),
            "prompt_tokens": reply.get("prompt_eval_count"),
            "output_tokens": reply.get("eval_count"),
            "raw": raw,
        }
        self.calls.append(call)
        try:
            proposal = json.loads(raw)
        except json.JSONDecodeError as error:
            call["parse_error"] = str(error)
            return {"consult": [], "contributions": [], "links": [], "enquiries": [], "_malformed": raw}
        if not isinstance(proposal, dict):
            call["parse_error"] = "not an object"
            return {"consult": [], "contributions": [], "links": [], "enquiries": [], "_malformed": raw}
        return proposal
