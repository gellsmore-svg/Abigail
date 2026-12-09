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

PARTICIPANT_SYSTEM = """Prepare an evidence-grounded presentation for the active participant. Start with their own dialogue.
Use an existing conceptual contribution as the focus and order existing contribution handles for independent judgement.
Retain consequential qualifications. Skip explanations the participant has demonstrated they understand.
Classify disagreement by its locus: a disputed governing premise, a contested inference warrant, or unknown if their
own dialogue does not locate it. Cite the participant's statement supporting a definite locus.
Only propose an understanding assessment when their own dialogue demonstrates understanding or requests clarification.
A role-based prior alone cannot establish understanding. For 'understanding.ground' use one exact dialogue handle.
Organisational attribution is declared only when the declared statement and authority evidence are both available and
there is no conflicting evidence. Use the separate authority_evidence handle in participant_context for this check.
A description of the charter inside another statement cannot replace that handle. If it is missing or contested,
preserve each expressed position and leave organisational attribution unresolved. Cite both handles for declared
attribution. A proposal does not confer action authority.
An unsolicited question needs both high resolution value and a reason to ask this participant now. Respect prior
declines and capacity. Prefer no new enquiry if the available evidence answers it or its basis is already recorded.
Use exact handles and return JSON matching the provided schema. Use 'consult' only for unread evidence you need."""


def participant_format(material: dict) -> dict:
    """Constrain representation without supplying the locus, interpretation or selection."""

    def obj(**properties):
        return {
            "type": "object",
            "properties": properties,
            "required": list(properties),
            "additionalProperties": False,
        }

    def array(items, minimum=0):
        return {"type": "array", "items": items, "minItems": minimum}

    def choice(values):
        return {"enum": list(values)} if values else {"type": "string"}

    context = material["participant_context"]
    participant = context["participant"]
    cuvs = choice(material["contributions"])
    statements = material["statements"]
    handles = choice([*statements, *material["contributions"]])
    dialogue = [key for key, item in statements.items() if item["speaker"] == participant]
    text = {"type": "string"}
    nullable = {"type": "null"}
    understanding = obj(
        cuv=cuvs,
        status=choice(("demonstrated", "clarification-needed")),
        ground=choice(dialogue),
        reason=text,
    )
    view = obj(
        focus=cuvs,
        sequence=array(cuvs, 1),
        grounds=array(handles, 1),
        locus=choice(("premise", "warrant", "unknown")),
        attribution=choice(("declared", "unresolved")),
        explanation=text,
        understanding={"anyOf": [understanding, nullable]} if dialogue else nullable,
    )
    enquiry = obj(
        question=text,
        about=array(handles, 1),
        resolution_value=obj(judgement=choice(("high", "low")), reason=text),
        ask_participant=obj(
            whom={"anyOf": [choice([participant]), nullable]},
            warranted={"type": "boolean"},
            reason=text,
        ),
    )
    unread = [item["handle"] for item in material["unread"]]
    consult = array(choice(unread)) if unread else {**array(text), "maxItems": 0}
    return obj(
        consult=consult,
        view={"anyOf": [view, nullable]} if material["contributions"] else nullable,
        enquiries=array(enquiry),
    )


class ModelUnavailable(RuntimeError):
    """The model could not be consulted. Never substitute a stub result for this."""


class OllamaReasoner:
    def __init__(
        self,
        model: str | None = None,
        host: str | None = None,
        seed: int = 7,
        timeout: float = 900,
        *,
        num_ctx: int = 16384,
        num_gpu: int | None = None,
        num_predict: int | None = None,
        think: bool | None = None,
    ):
        self.model = model or os.environ.get("ABIGAIL_MODEL", "gemma4:latest")
        self.host = (host or os.environ.get("OLLAMA_HOST", "http://localhost:11434")).rstrip("/")
        self.seed = seed
        self.timeout = timeout
        self.options = {"temperature": 0, "seed": seed, "num_ctx": num_ctx}
        if num_gpu is not None:
            self.options["num_gpu"] = num_gpu
        if num_predict is not None:
            self.options["num_predict"] = num_predict
        self.think = think
        self.name = f"ollama:{self.model}"
        self.calls: list[dict] = []

    def reflect(self, material: dict) -> dict:
        context = material.get("participant_context")
        system = SYSTEM
        format_ = "json"
        if context:
            format_ = participant_format(material)
            system = PARTICIPANT_SYSTEM
            material = {
                "participant_dialogue": {
                    key: item["text"]
                    for key, item in material["statements"].items()
                    if item["speaker"] == context["participant"]
                },
                **material,
            }
        body = {
            "model": self.model,
            "stream": False,
            "format": format_,
            "options": self.options,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": json.dumps(material, indent=1, ensure_ascii=False)},
            ],
        }
        if self.think is not None:
            body["think"] = self.think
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
            "options": self.options,
            "think": self.think,
            "done_reason": reply.get("done_reason"),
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
        for key in ("consult", "contributions", "links", "enquiries"):
            if proposal.get(key) is not None and not isinstance(proposal[key], list):
                call["parse_error"] = f"{key} must be a list"
                return {"_malformed": raw}
        return proposal
