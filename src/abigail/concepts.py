"""Abigail's revisable cognitive identities, backed by Tirzah nodes and exact sources."""

import re
from uuid import uuid4

from . import ontology, optional, retention
from .interactive import ADMIN, MEMORY, READER


def allocate():
    """A new concept identity, independent of its label and wording."""
    return "idea-" + uuid4().hex


def catalog(scope):
    return "catalog-" + scope


def _profile(tz, engine, scope, key, revision=None):
    latest = ontology._latest(tz, engine, catalog(scope), key)
    if (
        not latest
        or not key.startswith("idea-")
        or (revision is not None and not 1 <= revision <= latest.revision)
    ):
        raise tz.Unavailable("Unknown conceptual identity.")
    ref = tz.Ref("source", key, revision) if revision else latest
    item = retention._body(engine, ADMIN, ref)
    refs = [tz.Ref(*ground["ref"]) for ground in item["grounds"]]
    engine.read_exact(READER, *refs, scopes=(MEMORY,))
    active, historical = [], []
    for ground, source in zip(item["grounds"], refs, strict=True):
        current = ontology._latest(tz, engine, MEMORY, source.key)
        definitions = {
            tz.Ref(*definition["reference"])
            for match in ground["meanings"]
            for definition in match["definitions"]
        }
        if definitions:
            engine.read_exact(READER, *definitions, scopes=(optional.MEANINGS,))
        valid = current == source and all(
            ontology._latest(tz, engine, optional.MEANINGS, ref.key, "entity") == ref for ref in definitions
        )
        (active if valid else historical).append(ground)
    return {
        **item,
        "revision": ref.revision,
        "grounds": active,
        "historical": historical,
        "available": latest == ref and item["state"] == "active" and bool(active),
    }


def _node(change, scope, item, prior=None):
    attributes = {
        key: item[key] for key in ("kind", "label", "purpose", "applicability", "taxonomy", "taxonomy_id")
    }
    attributes.update(key=item["id"], anchor="")
    return change.entity(item["id"], scope, "node", attributes=attributes, prior=prior)


def _write(tz, engine, change, scope, profile):
    item = {
        name: value for name, value in profile.items() if name not in ("revision", "available", "historical")
    }
    if not 1 <= len(item["grounds"]) <= 32:
        raise ValueError("A concept revision must cite one to 32 distinct records.")
    return ontology._put(tz, engine, change, catalog(scope), item["id"], item)


def publish(tz, engine, change, scope, profiles, work):
    nodes, revisions = {}, []
    for profile in profiles:
        key = profile["id"]
        prior = ontology._latest(tz, engine, scope, key, "entity")
        item = {**profile, "work": work.data(), "state": "active"}
        if prior:
            old = _profile(tz, engine, scope, key)
            if (
                old["state"] != "active"
                or old["kind"] != item["kind"]
                or old["taxonomy_id"] != item["taxonomy_id"]
            ):
                raise ValueError("Rebinding cannot change identity kind or classification scheme.")
            combined = {row["key"]: row for row in old["grounds"] + item["grounds"]}
            item = {
                **old,
                **item,
                "grounds": list(combined.values()),
                "label": old["label"],
                "aliases": list(dict.fromkeys(old["aliases"] + [profile["label"]] + item["aliases"]))[:16],
            }
        nodes[key] = prior or _node(change, scope, item)
        revisions.append(_write(tz, engine, change, scope, item).data())
    return nodes, revisions


def _terms(text):
    return {word for word in re.findall(r"[\w-]+", text.casefold()) if len(word) >= 3} - {
        "what",
        "which",
        "this",
        "does",
        "should",
        "from",
        "with",
        "the",
        "and",
        "can",
        "how",
        "after",
        "that",
        "for",
        "are",
        "there",
        "any",
        "about",
        "would",
        "was",
        "why",
        "where",
        "when",
    }


def search(tz, engine, scope, text, *, limit=4):
    """Current concepts whose label or alias overlaps the text. Word overlap is a lead only."""
    terms = _terms(text)
    if not terms:
        return []
    spans = engine.search_sources(ADMIN, catalog(scope), text[:1024], limit=32)
    matches = []
    for span in spans:
        try:
            item = _profile(tz, engine, scope, span.source.key)
        except (tz.Unavailable, tz.Denied):
            continue
        labels = " ".join([item["id"], item["label"], *item["aliases"]])
        overlap = terms & _terms(labels)
        if item["available"] and overlap:
            matches.append((len(overlap), item))
    return [item for _, item in sorted(matches, key=lambda pair: -pair[0])[:limit]]


def candidates(tz, engine, scope, evidence):
    """Existing concepts a discovery job should consider reusing, and whether the list was cut."""
    refs = engine.page_latest(ADMIN, catalog(scope), "source", limit=12)
    matches = search(tz, engine, scope, " ".join(row["statement"] for row in evidence.values()))
    known = {item["id"]: item for item in matches}
    for ref in refs["refs"]:
        try:
            item = _profile(tz, engine, scope, ref.key)
        except (tz.Unavailable, tz.Denied):
            continue
        if item["state"] == "active":
            known.setdefault(ref.key, item)
    return list(known.values())[:12], bool(refs["next"] or len(known) > 12)


def neighbours(tz, engine, scope, key, *, after=None):
    """Current relationships touching one concept, one page at a time."""
    page = engine.page_latest(ADMIN, scope, "assertion", after=after, limit=16)
    generation = ontology._generation(tz, engine, scope)
    items = []
    for ref in page["refs"]:
        item = ontology._read(tz, engine, scope, ref.key)
        if any(endpoint[1] == key for endpoint in item["concepts"]) and ontology._available(
            tz, engine, item, generation
        ):
            items.append(ontology._summary(item))
    return {"items": items, "next": page["next"]}


def recall(mind, text, domain):
    """Concept cards for a visible prompt, with their grounds and relationships."""
    if mind.paused.exists() or retention.settings(mind) != {"enabled": True, "domain": domain}:
        return []
    tz, engine = mind.open()
    scope = ontology._scope(domain)
    cards = []
    for item in search(tz, engine, scope, text, limit=3):
        view = neighbours(tz, engine, scope, item["id"])
        cards.append(
            {
                **{key: item[key] for key in ("id", "kind", "label", "aliases", "revision")},
                "grounds": item["grounds"][:4],
                "relationships": view["items"][:4],
                "partial": bool(
                    item["historical"] or len(item["grounds"]) > 4 or view["next"] or len(view["items"]) > 4
                ),
            }
        )
    return cards


def commands(actions):
    actions.add_parser("ontology-review").add_argument("key")
    listing = actions.add_parser("ontology-concepts")
    listing.add_argument("--after")
    actions.add_parser("ontology-search").add_argument("query")
    show = actions.add_parser("ontology-concept")
    show.add_argument("key")
    show.add_argument("--revision", type=int)
    show.add_argument("--after")
    for operation in ("revise", "split", "withdraw", "contest", "restore"):
        edit = actions.add_parser("ontology-" + operation)
        edit.add_argument("key")
        edit.add_argument("--revision", type=int, required=True)
        edit.add_argument("--reason", required=True)
        if operation in ("revise", "split"):
            edit.add_argument("--label", required=True)
        if operation == "split":
            edit.add_argument("--second-label", required=True)
            edit.add_argument("--move", required=True, action="append")


def execute(tz, engine, scope, args):
    version = engine.revision(ADMIN, scope)
    if args.action == "ontology-search":
        return {"items": search(tz, engine, scope, args.query, limit=16), "bounded": True}
    try:
        if args.action == "ontology-review":
            work = engine.latest(ADMIN, scope, "work", args.key)
            row = engine.read(ADMIN, work)
            engine.read_exact(READER, *(tz.Ref(*ref) for ref in row["payload"]["inputs"]), scopes=(MEMORY,))
            if row["payload"].get("meaning_refs"):
                engine.read_exact(
                    READER,
                    *(tz.Ref(*ref) for ref in row["payload"]["meaning_refs"]),
                    scopes=(optional.MEANINGS,),
                )
            return {"work": work.data(), "status": row["status"], "result": row["result"]}
        if args.action == "ontology-concepts":
            page = engine.page_latest(ADMIN, catalog(scope), "source", limit=16, after=args.after)
            return {
                "items": [_profile(tz, engine, scope, ref.key) for ref in page["refs"]],
                "next": page["next"],
            }
        if args.action == "ontology-concept":
            item = _profile(tz, engine, scope, args.key, args.revision)
            return {
                **item,
                "relationships": neighbours(tz, engine, scope, args.key, after=args.after)
                if item["available"]
                else None,
            }
        item = _profile(tz, engine, scope, args.key)
    except (tz.Unavailable, tz.Denied):
        return {"status": "unavailable"}
    eligible = (
        item["state"] in ("contested", "withdrawn") and item["grounds"]
        if args.action == "ontology-restore"
        else item["available"]
    )
    if not eligible or item["revision"] != args.revision or not 1 <= len(args.reason.strip()) <= 380:
        return {"status": "refused"}
    labels = [
        getattr(args, "label", item["label"]),
        *([args.second_label] if args.action == "ontology-split" else []),
    ]
    if any(not 1 <= len(label.strip()) <= 120 for label in labels) or len(set(labels)) != len(labels):
        return {"status": "refused"}
    ref = tz.Ref("source", args.key, args.revision)
    prior = engine.latest(ADMIN, scope, "entity", args.key)
    common = {**item, "reason": args.reason, "previous": ref.data(), "author": "local operator"}
    if args.action == "ontology-split":
        moved = set(args.move)
        if not moved < {row["key"] for row in item["grounds"]}:
            return {"status": "refused"}
    with engine.edit(ADMIN, version) as change:
        change.require_current(ref, prior)
        ontology._put(tz, engine, change, scope, "edit-" + scope, ref.data())
        states = {
            "ontology-withdraw": "withdrawn",
            "ontology-contest": "contested",
            "ontology-restore": "active",
        }
        if args.action in states:
            state = states[args.action]
            _node(change, scope, item, prior)
            return {"revision": _write(tz, engine, change, scope, {**common, "state": state}).data()}
        if args.action == "ontology-revise":
            amended = {**common, "label": args.label, "aliases": [item["label"], *item["aliases"]][:16]}
            _node(change, scope, amended, prior)
            return {"revision": _write(tz, engine, change, scope, amended).data()}
        children = []
        for index, label in enumerate(labels):
            subset = [row for row in item["grounds"] if (row["key"] in moved) == bool(index)]
            child = {
                **common,
                "existing": "",
                "id": allocate(),
                "label": label,
                "aliases": [],
                "grounds": subset,
                "description": args.reason,
                "split_from": ref.data(),
            }
            child["key"] = child["id"]
            child["anchor"] = subset[0]["key"]
            child.pop("review", None)
            _node(change, scope, child)
            children.append(_write(tz, engine, change, scope, child).data())
        _node(change, scope, item, prior)
        _write(tz, engine, change, scope, {**common, "state": "split", "children": children})
        return {"status": "split", "children": children}
