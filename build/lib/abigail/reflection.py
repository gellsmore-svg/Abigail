"""One reflection cycle: the reasoner proposes, Abigail validates and records.

The reasoner (deterministic structural stub or a real model) sees only
material built from Abigail's own authorised state plus a catalogue of
authorised, unread evidence. It is given the general purpose, never a target
relationship or expected enquiry.

Acquisition and derivation are separate phases: if the reasoner asks to
consult unread evidence, that evidence is assimilated first and the reasoner
is consulted again before any derived contribution is recorded.

Validation (Abigail's, not the reasoner's) enforces:

* grounds cite only handles present in the material;
* a position is attributed to a participant only when one of that
  participant's own expressed statements is among the grounds;
* a revision needs a genuinely new basis (grounds beyond the current ones);
* a new contribution may not duplicate an existing identity (same role
  and grounds), and an enquiry is not re-posed on the same basis;
* every enquiry carries both pertinence judgements, separately.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from hashlib import sha256
from typing import Protocol

from . import vocabulary
from .mind import Mind, Note
from .participant import ParticipantContext, record_view

_TOKEN = re.compile(r"[^A-Za-z0-9_-]+")


class Reasoner(Protocol):
    name: str

    def reflect(self, material: dict) -> dict:
        """Return a proposal dict (see PROPOSAL_SCHEMA)."""


PROPOSAL_SCHEMA = {
    "consult": ["<catalogue handle of unread evidence to read first>"],
    "contributions": [
        {
            "handle": "<short new id, or omit>",
            "revises": "<existing contribution handle, or null for a new one>",
            "statement": "<the conceptual contribution in one or two sentences>",
            "role": "|".join(vocabulary.ROLES),
            "adoption": "|".join(vocabulary.ADOPTION),
            "position_of": "abigail | <participant key>",
            "grounds": ["<statement or contribution handles>"],
            "uncertainty": "<what remains open>",
            "reason": "<why this is warranted>",
        }
    ],
    "links": [
        {
            "relation": "|".join(vocabulary.LINKS),
            "subject": "<contribution handle>",
            "object": "<contribution handle>",
            "locus": "premise|warrant|unknown (dissonant_with only)",
            "reason": "<why>",
        }
    ],
    "enquiries": [
        {
            "question": "<the question>",
            "about": ["<handles the question concerns>"],
            "resolution_value": {"judgement": "high|low", "reason": "<why resolving it matters or not>"},
            "ask_participant": {
                "whom": "<participant key or null for internal enquiry>",
                "warranted": "true|false",
                "reason": "<why asking this person now is or is not warranted>",
            },
        }
    ],
}


def material(mind: Mind, gateway, purpose: str, context: ParticipantContext | None = None) -> dict:
    state = mind.state()
    acquired = mind.acquired()
    unread = [
        {"handle": f"doc:{e.ref.key}", "heading": e.heading, "speaker": e.speaker}
        for e in gateway.available()
        if tuple(e.ref.data()) not in acquired
    ]
    participants = sorted({s["speaker"] for s in state["statements"].values() if s["speaker"]})
    result = {
        "purpose": purpose,
        "statements": state["statements"],
        "contributions": {
            key: {
                k: cuv[k] for k in ("statement", "role", "adoption", "position_of", "support", "uncertainty")
            }
            for key, cuv in state["cuvs"].items()
        },
        "links": {
            key: {k: link[k] for k in ("relation", "subject", "object", "locus", "reason")}
            for key, link in state["links"].items()
        },
        "enquiries": {
            key: {"question": e["statement"], "about": e["about"]} for key, e in state["enquiries"].items()
        },
        "participants": participants,
        "unread": unread,
    }
    if context is not None:
        result["participant_context"] = context.material(state)
        result["participants"] = sorted({*participants, context.participant})
    return result


@dataclass
class CycleReport:
    reasoner: str
    purpose: str
    phases: list[dict] = field(default_factory=list)
    accepted: list[dict] = field(default_factory=list)
    rejected: list[dict] = field(default_factory=list)
    revision_before: int = 0
    revision_after: int = 0

    def data(self) -> dict:
        return self.__dict__


def _token(text: str, fallback: str) -> str:
    cleaned = _TOKEN.sub("-", text or "").strip("-_")[:40]
    return cleaned if cleaned and cleaned[0].isalnum() else fallback


def _as_bool(value) -> bool:
    return value is True or str(value).strip().lower() == "true"


def reflect(
    mind: Mind, gateway, reasoner: Reasoner, purpose: str, context: ParticipantContext | None = None
) -> CycleReport:
    report = CycleReport(
        reasoner.name, purpose, revision_before=mind.engine.revision(mind.principal, mind.scope)
    )
    given = material(mind, gateway, purpose, context)
    proposal = reasoner.reflect(given)
    report.phases.append({"phase": "reflect", "material": given, "proposal": proposal})

    catalogue = {item["handle"]: item for item in given["unread"]}
    requested = list(
        dict.fromkeys(h for h in proposal.get("consult") or [] if isinstance(h, str) and h in catalogue)
    )
    for handle in proposal.get("consult") or []:
        if not isinstance(handle, str) or handle not in catalogue:
            report.rejected.append(
                {"kind": "consult", "item": handle, "reason": "not in the authorised catalogue"}
            )
    if requested:
        by_handle = {f"doc:{e.ref.key}": e for e in gateway.available()}
        acquired = {}
        for handle in requested:
            if handle in by_handle:
                acquired[handle] = mind.acquire(by_handle[handle])
                report.accepted.append({"kind": "acquisition", "item": handle, "statements": acquired[handle]})
        report.phases[-1]["superseded_by_consultation"] = True
        given = material(mind, gateway, purpose, context)
        proposal = reasoner.reflect(given)
        report.phases.append({"phase": "derive-after-acquisition", "material": given, "proposal": proposal})

    _record(mind, given, proposal, report)
    report.revision_after = mind.engine.revision(mind.principal, mind.scope)
    return report


def _record(mind: Mind, given: dict, proposal: dict, report: CycleReport) -> None:
    statements = given["statements"]
    contributions = given["contributions"].copy()
    known = set(statements) | set(contributions)
    new_keys: dict[str, str] = {}

    def reject(kind, item, reason):
        report.rejected.append({"kind": kind, "item": item, "reason": reason})

    def check_position(item) -> str | None:
        position = item.get("position_of") or "abigail"
        if position == "abigail":
            return None
        own = [
            h
            for h in item.get("grounds", [])
            if isinstance(h, str) and statements.get(h, {}).get("speaker") == position
        ]
        return None if own else f"position attributed to {position} without their own expressed statement"

    # New contributions first, so revisions and links can rest on them.
    pending_revisions = []
    for item in proposal.get("contributions") or []:
        if not isinstance(item, dict):
            reject("contribution", item, "malformed")
            continue
        if item.get("revises"):
            pending_revisions.append(item)
            continue
        grounds = list(dict.fromkeys(h for h in item.get("grounds") or [] if isinstance(h, str)))
        problem = (
            "no grounds"
            if not grounds
            else f"unknown grounds {sorted(set(grounds) - known)}"
            if set(grounds) - known
            else f"role {item.get('role')!r} not recognised"
            if item.get("role") not in vocabulary.ROLES
            else f"adoption {item.get('adoption')!r} not recognised"
            if item.get("adoption") not in vocabulary.ADOPTION
            else check_position(item)
        )
        duplicate = next(
            (
                k
                for k, c in contributions.items()
                if c["role"] == item.get("role") and set(c["support"]) == set(grounds)
            ),
            None,
        )
        if problem is None and duplicate:
            problem = f"duplicates the identity of existing contribution {duplicate}"
        if problem:
            reject("contribution", item, problem)
            continue
        handle = item.get("handle")
        key = _token(handle if isinstance(handle, str) else "", f"c{len(contributions) + 1}")
        while key in contributions or key in new_keys.values() or key in statements:
            key = f"{key}-n"
        note = Note(
            statement=str(item.get("statement", "")).strip(),
            role=item["role"],
            adoption=item["adoption"],
            position_of=item.get("position_of") or "abigail",
            reason=str(item.get("reason", "")),
            uncertainty=str(item.get("uncertainty", "")),
        )
        mind.add_cuv(key, note, grounds)
        new_keys[handle if isinstance(handle, str) and handle else key] = key
        known.add(key)
        contributions[key] = {"role": note.role, "support": grounds}
        report.accepted.append(
            {"kind": "contribution", "item": key, "grounds": grounds, "note": note.__dict__}
        )

    def resolve(handle):
        return new_keys.get(handle, handle) if isinstance(handle, str) else None

    for item in pending_revisions:
        target = resolve(item["revises"])
        grounds = [resolve(h) for h in item.get("grounds") or [] if isinstance(h, str)]
        current = mind.state()["cuvs"].get(target)
        problem = (
            f"revises unknown contribution {target}"
            if current is None
            else "no grounds"
            if not grounds
            else f"unknown grounds {set(grounds) - known}"
            if set(grounds) - known
            else f"adoption {item.get('adoption')!r} not recognised"
            if item.get("adoption") not in vocabulary.ADOPTION
            else check_position(item)
        )
        if problem is None and set(grounds) <= set(current["support"]):
            problem = "no new basis: grounds already underlie the current revision"
        if problem:
            reject("revision", item, problem)
            continue
        support = list(dict.fromkeys(current["support"] + grounds))
        note = Note(
            statement=str(item.get("statement", "")).strip() or current["statement"],
            role=item.get("role") if item.get("role") in vocabulary.ROLES else current["role"],
            adoption=item["adoption"],
            position_of=item.get("position_of") or "abigail",
            reason=str(item.get("reason", "")),
            uncertainty=str(item.get("uncertainty", "")),
        )
        mind.revise_cuv(target, note, support)
        report.accepted.append(
            {"kind": "revision", "item": target, "added_grounds": grounds, "note": note.__dict__}
        )

    existing_links = {(link["relation"], link["subject"], link["object"]) for link in given["links"].values()}
    for item in proposal.get("links") or []:
        if not isinstance(item, dict):
            reject("link", item, "malformed")
            continue
        relation = item.get("relation")
        subject, object_ = resolve(item.get("subject")), resolve(item.get("object"))
        cuvs = set(mind.state()["cuvs"])
        locus = item.get("locus") if relation == "dissonant_with" else None
        problem = (
            f"relation {relation!r} not recognised"
            if relation not in vocabulary.LINKS
            else f"unknown endpoints {{subject: {subject!r}, object: {object_!r}}}"
            if {subject, object_} - cuvs
            else "self-link"
            if subject == object_
            else "dissonance needs a locus (premise, warrant or unknown)"
            if relation == "dissonant_with" and locus not in vocabulary.LOCI
            else "already linked"
            if (relation, subject, object_) in existing_links
            else None
        )
        if problem:
            reject("link", item, problem)
            continue
        key = f"{relation}-{subject}-{object_}"
        if len(key) > 70:
            key = f"{key[:45]}-{sha256(key.encode()).hexdigest()[:24]}"
        mind.link(
            key, relation, subject, object_, Note(str(item.get("reason", "")), "link", "held", locus=locus)
        )
        existing_links.add((relation, subject, object_))
        report.accepted.append({"kind": "link", "item": key})

    posed = {frozenset(e["about"]) for e in given["enquiries"].values()}
    context = given.get("participant_context")
    declines = mind.state()["declines"].values()
    for item in proposal.get("enquiries") or []:
        if not isinstance(item, dict):
            reject("enquiry", item, "malformed")
            continue
        about = list(dict.fromkeys(resolve(h) for h in item.get("about") or [] if isinstance(h, str)))
        value = item.get("resolution_value") or {}
        ask = item.get("ask_participant") or {}
        if not isinstance(value, dict) or not isinstance(ask, dict):
            reject("enquiry", item, "pertinence judgements must be objects")
            continue
        whom = ask.get("whom") or None
        if isinstance(whom, str) and whom.lower() in ("null", "none", ""):
            whom = None
        problem = (
            "no basis"
            if not about
            else f"unknown basis {sorted(set(about) - known)}"
            if set(about) - known
            else "missing resolution-value judgement"
            if value.get("judgement") not in ("high", "low") or not value.get("reason")
            else "missing ask-this-participant-now judgement"
            if "warranted" not in ask or not ask.get("reason")
            else f"unknown participant {whom}"
            if whom and whom not in given["participants"]
            else "asking is marked warranted but names nobody"
            if _as_bool(ask.get("warranted")) and not whom
            else "already posed on the same basis"
            if frozenset(about) in posed
            else None
        )
        if problem:
            reject("enquiry", item, problem)
            continue
        warranted = _as_bool(ask.get("warranted")) and whom is not None
        restraint = None
        if value["judgement"] == "low":
            restraint = "Resolution would contribute too little."
        elif context and whom and whom != context["participant"]:
            restraint = "The enquiry is outside the active participant context."
        elif context and whom and not context["can_ask"]:
            restraint = "The participant is unavailable for a new enquiry."
        elif whom and any(
            entry["participant"] == whom
            and (set(about) <= set(entry["about"]) or set(entry["about"]) <= set(about))
            for entry in declines
        ):
            restraint = "The participant previously declined an enquiry on this basis."
        note = Note(
            statement=str(item.get("question", "")).strip(),
            role="enquiry",
            adoption="unresolved",
            reason=json.dumps(
                {"resolution_value": value, "ask_participant": {**ask, "whom": whom, "warranted": warranted}}
            ),
            extra={
                "direction": f"ask {whom}" if warranted and not restraint else "internal",
                "restraint": restraint,
            },
        )
        key = f"q{len(mind.state()['enquiries']) + 1}"
        mind.pose_enquiry(key, note, about)
        posed.add(frozenset(about))
        report.accepted.append(
            {"kind": "enquiry", "item": key, "about": about, "direction": note.extra["direction"]}
        )
    view = proposal.get("view")
    if context and isinstance(view, dict) and view:
        record_view(mind, context, view, resolve, report)
