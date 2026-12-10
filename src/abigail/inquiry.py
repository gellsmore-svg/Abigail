"""Authorised recording of a reasoning journey in Tirzah."""

from __future__ import annotations

import json

from .interactive import ADMIN, MEMORY, READER, LocalMind

INQUIRIES = "inquiries"
ASSESSMENTS = {"discordant", "concordant", "indeterminate"}
SUBSTANTIATION = {"speculative", "substantive", "incomplete"}
OUTCOMES = {"learning", "no-change", "non-progress", "deferred", "stopped"}
COMMITMENTS = {"exploration", "resources", "epistemic-reliance"}


def _text(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"Supply text for {field}.")
    return value.strip()


def _records(value, field):
    if not isinstance(value, list) or any(not isinstance(item, dict) for item in value):
        raise ValueError(f"Supply a list of records for {field}.")
    return value


def record(mind: LocalMind, key: str, draft: dict, prior_revision: int | None = None):
    """Record an explicitly submitted assessment, with immutable evidence and history."""
    tz, engine = mind.open()
    expected = engine.revision(ADMIN, INQUIRIES)
    try:
        prior = engine.latest(ADMIN, INQUIRIES, "source", key)
    except tz.Unavailable:
        prior = None
    if prior_revision != (prior.revision if prior else None):
        raise tz.Conflict("The inquiry has a different current revision.")
    if not isinstance(draft, dict) or set(draft) != {
        "position", "holder", "attribution", "purpose", "concordance", "substantiation", "factors",
        "transitions", "applicability", "gaps", "commitments", "outcome", "learning", "reopening", "reason",
    }:
        raise ValueError("Supply every inquiry field listed in the record contract.")
    if draft["attribution"] not in {"own", "reported", "inferred"}:
        raise ValueError("Supply an attribution category.")
    if draft["concordance"] not in ASSESSMENTS or draft["substantiation"] not in SUBSTANTIATION:
        raise ValueError("Supply both concordance and substantiation independently.")
    if draft["outcome"] not in OUTCOMES:
        raise ValueError("Supply an explicit inquiry outcome.")

    payload = dict(draft)
    for field in ("position", "holder", "purpose", "applicability", "reason"):
        payload[field] = _text(draft[field], field)
    for field in ("gaps", "learning"):
        if not isinstance(draft[field], list):
            raise ValueError(f"Supply a list for {field}.")
        payload[field] = [_text(item, field) for item in draft[field]]
    for dependency in _records(draft["reopening"], "reopening"):
        if set(dependency) != {"kind", "condition", "discriminates"}:
            raise ValueError("Each reopening dependency needs a kind, condition and discriminating purpose.")
        for field in ("kind", "condition", "discriminates"):
            _text(dependency[field], f"reopening {field}")
    if draft["outcome"] == "deferred" and not payload["reopening"]:
        raise ValueError("A deferral requires an inspectable reopening condition.")
    if draft["outcome"] == "learning" and not payload["learning"]:
        raise ValueError("State what the inquiry discovered.")

    payload["factors"] = []
    for factor in _records(draft["factors"], "factors"):
        if set(factor) != {"role", "description", "source", "start", "end"}:
            raise ValueError("Each factor needs a role, description and exact source span.")
        if factor["role"] not in {"support", "contrary", "context", "methodological-limit"}:
            raise ValueError("Supply a factor role.")
        source = tz.Ref(*factor["source"])
        _text(factor["description"], "factor description")
        if engine.read(READER, source)["scope"] != MEMORY:
            raise tz.Unavailable("Requested material is unavailable.")
        evidence = engine.read_span(READER, tz.Span(source, factor["start"], factor["end"]))
        evidence.pop("text")
        payload["factors"].append({**factor, "sha256": evidence["sha256"]})

    for transition in _records(draft["transitions"], "transitions"):
        if set(transition) != {"from", "to", "warrant", "factors"}:
            raise ValueError("Each transition needs endpoints, a warrant and factor indices.")
        for field in ("from", "to", "warrant"):
            _text(transition[field], f"transition {field}")
        if not isinstance(transition["factors"], list) or any(
            type(index) is not int or not 0 <= index < len(payload["factors"]) for index in transition["factors"]
        ):
            raise ValueError("A transition points to an unknown factor.")
    for commitment in _records(draft["commitments"], "commitments"):
        if set(commitment) != {"kind", "purpose", "grounds"} or commitment["kind"] not in COMMITMENTS:
            raise ValueError("Record exploration, resources or epistemic reliance with a purpose and grounds.")
        _text(commitment["purpose"], "commitment purpose")
        _text(commitment["grounds"], "commitment grounds")

    encoded = json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    with engine.edit(ADMIN, expected) as change:
        if prior is not None and engine.read(ADMIN, prior)["text"] == encoded:
            return {"status": "unchanged", "reference": prior.data()}
        ref = change.source(key, INQUIRIES, encoded, prior=prior)
    return {"status": "recorded", "reference": ref.data()}


def inspect(mind: LocalMind, key: str, revision: int):
    tz, engine = mind.open()
    ref = tz.Ref("source", key, revision)
    data = engine.read(ADMIN, ref)
    if data["scope"] != INQUIRIES:
        raise tz.Unavailable("Requested material is unavailable.")
    return {"reference": ref.data(), "sha256": data["sha256"], "record": json.loads(data["text"])}
