"""Bounded current evidence for ordinary recall."""

from __future__ import annotations

import json

WITHDRAWN = "Withdrawn by the person who keeps this mind."  # what remains current when a memory is taken back
WHOLE = 1500  # a record this short is returned entire, so that no qualification is cut off


def _result(span, record):
    start, end = (0, len(record["text"])) if len(record["text"]) <= WHOLE else (span.start, span.end)
    return {
        "source": span.source.data(), "sha256": record["sha256"],
        "start": start, "end": end, "text": record["text"][start:end],
    }


def recall(tz, engine, principal, scope, query, *, graph=True, context=()):
    """Lexical matches plus a few related records, each with its exact source and grounds."""
    lexical = engine.search_sources(principal, scope, query, limit=4)
    if len(context) > 2:
        raise ValueError("Recall accepts at most two exact contextual entities.")
    entities = tuple(tz.Ref(*value) for value in context)
    if any(ref.kind != "entity" for ref in entities):
        raise ValueError("Context must identify exact entities.")
    if entities and any(
        record["scope"] != scope
        for record in engine.read_exact(principal, *entities, scopes=(scope,), current=True)
    ):
        raise tz.Unavailable("Requested material is unavailable.")

    paths = []
    roots = tuple(dict.fromkeys([*(span.source for span in lexical), *entities]))
    if graph and roots:
        try:
            groups = engine.related_many(principal, scope, roots, depth=2, limit=8, fanout=6)
            seen = {span.source for span in lexical}
            for root, group in zip(roots, groups, strict=True):
                for hit in group:
                    target = tz.Ref(*hit["ref"])
                    if target.kind == "source" and target not in seen:
                        seen.add(target)
                        paths.append((target, root, hit["path"]))
        except tz.Unavailable:
            pass

    found = []
    lexical = tuple(span for span in lexical if engine.read(principal, span.source)["text"] != WITHDRAWN)
    if not lexical:
        return {"status": "available", "candidates": []}
    try:
        exact = engine.read_exact(principal, *(span.source for span in lexical), scopes=(scope,), current=True)
        found.extend(_result(span, record) for span, record in zip(lexical, exact, strict=True))
    except tz.Unavailable:
        return {"status": "unavailable", "candidates": []}

    added = 0
    for target, root, path in paths:
        if added == 2:
            break
        assertions = tuple(dict.fromkeys(tz.Ref(*hop["assertion"]) for hop in path))
        try:
            record, _, *grounds = engine.read_exact(
                principal, target, root, *assertions, scopes=(scope,), current=True,
            )
        except (tz.Unavailable, tz.Bounds):
            continue
        if record["scope"] != scope or record["text"] == WITHDRAWN:
            continue
        matches = [
            entry["span"] for assertion in grounds
            for group in assertion["ground_groups"] for entry in group
            if entry["ref"] == target.data() and entry.get("span")
        ]
        if not matches:
            continue
        start, end = matches[0]
        result = _result(tz.Span(target, start, min(end, start + 280)), record)
        result["relationship"] = {
            "status": "candidate", "root": root.data(), "path": path,
            "grounds": [
                {"assertion": assertion["ref"], "spans": [
                    entry for group in assertion["ground_groups"] for entry in group
                    if entry["ref"] in (target.data(), root.data()) and "span" in entry
                ]}
                for assertion in grounds
            ],
        }
        if len(json.dumps([*found, result]).encode()) <= 9600:
            found.append(result)
            added += 1
    return {"status": "available", "candidates": found}
