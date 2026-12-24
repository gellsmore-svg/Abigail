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
    if not isinstance(value, str) or not value.strip() or len(value) > 800:
        raise ValueError(f"Supply text for {field}.")
    return value.strip()


def _records(value, field):
    if not isinstance(value, list) or len(value) > 16 or any(not isinstance(item, dict) for item in value):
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

    payload = {**draft, "recorded_by": ADMIN, "contract": "abigail.inquiry/2"}
    if draft["attribution"] == "own" and draft["holder"] != ADMIN:
        raise ValueError("An own position must name the local recorder. Use reported or inferred for another holder.")
    for field in ("position", "holder", "purpose", "applicability", "reason"):
        payload[field] = _text(draft[field], field)
    for field in ("gaps", "learning"):
        if not isinstance(draft[field], list) or len(draft[field]) > 16:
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
    current = set()
    for factor in _records(draft["factors"], "factors"):
        if set(factor) - {"use"} != {"role", "description", "source", "start", "end"}:
            raise ValueError("Each factor needs a role, description and exact source span.")
        if factor["role"] not in {"support", "contrary", "context", "methodological-limit"}:
            raise ValueError("Supply a factor role.")
        source = tz.Ref(*factor["source"])
        _text(factor["description"], "factor description")
        use = factor.get("use", "current")
        if use not in {"current", "historical"} or source.kind != "source":
            raise ValueError("A factor requires a source and explicit current or historical use.")
        span = tz.Span(source, factor["start"], factor["end"])
        evidence, = engine.read_exact(READER, source, scopes=(MEMORY,), current=use == "current")
        if evidence["scope"] != MEMORY or span.end > len(evidence["text"]):
            raise tz.Unavailable("Requested material is unavailable.")
        if use == "current":
            current.add(source)
        payload["factors"].append({**factor, "use": use, "sha256": evidence["sha256"]})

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
    if len(encoded.encode()) > 16384:
        raise ValueError("The inquiry exceeds its retained record size limit.")
    with engine.edit(ADMIN, expected) as change:
        for source in current:
            change.require_current(source)
        if prior is not None and change.closure(prior)[prior]["text"] == encoded:
            return {"status": "unchanged", "reference": prior.data()}
        ref = change.source(key, INQUIRIES, encoded, prior=prior)
    return {"status": "recorded", "reference": ref.data()}


def inspect(mind: LocalMind, key: str, revision: int):
    """Read one recorded inquiry revision with its checked grounds."""
    tz, engine = mind.open()
    ref = tz.Ref("source", key, revision)
    data = engine.read(ADMIN, ref)
    if data["scope"] != INQUIRIES:
        raise tz.Unavailable("Requested material is unavailable.")
    return {"reference": ref.data(), "sha256": data["sha256"], "record": json.loads(data["text"])}


def disclosed(mind: LocalMind, key: str, revision: int):
    """Use the operator's named disclosure and recheck its exact grounds."""
    tz, engine = mind.open()
    result = inspect(mind, key, revision)
    factors = result["record"]["factors"]
    for factor in factors:
        ref = tz.Ref(*factor["source"])
        record, = engine.read_exact(READER, ref, scopes=(MEMORY,))
        if record["scope"] != MEMORY or record["sha256"] != factor["sha256"]:
            raise tz.Unavailable("Requested material is unavailable.")
    return result


def assess_reopening(mind: LocalMind, key: str, revision: int, evidence):
    """Check whether exact evidence adds anything to the recorded grounds."""
    tz, engine = mind.open()
    journey = disclosed(mind, key, revision)
    known = {tuple(factor["source"]) for factor in journey["record"]["factors"]}
    refs = tuple(dict.fromkeys(tz.Ref(*item) for item in evidence))
    records = engine.read_exact(READER, *refs, scopes=(MEMORY,), current=True)
    new = []
    for ref, record in zip(refs, records, strict=True):
        if ref.kind != "source" or record["scope"] != MEMORY:
            raise tz.Unavailable("Requested material is unavailable.")
        if tuple(ref.data()) not in known:
            new.append({"source": ref.data(), "sha256": record["sha256"]})
    return {
        "inquiry": journey["reference"], "conditions": journey["record"]["reopening"],
        "new_evidence": new, "status": "review-required" if new else "no-new-evidence",
    }
