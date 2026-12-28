"""What can be carried from one conversation to another, and what must not be treated as settled.

Publication, delivery, inspection and use are four different facts. An expectation of what somebody may yet say is kept apart from
the records, and is never evidence. No model is asked to summarise any of this, and a file that was already written is not written again.
"""

from __future__ import annotations

import json
import time
from pathlib import Path

from . import digest, exchange
from .files import atomic, read_json

RECORD, INDEX = "abigail.development/1", "abigail.developments/1"
FOLDER = "developments"


def _folder(mind) -> Path:
    path = mind.home / "exchange-worker"
    path.mkdir(mode=0o700, exist_ok=True)
    return path


def _load(path: Path, empty):
    try:
        held = read_json(path)
    except (OSError, ValueError):
        return empty
    return held if isinstance(held, type(empty)) else empty


# --- publication -----------------------------------------------------------------------


def _catalogue(rows: list[dict]) -> dict:
    return {
        "format": INDEX,
        "note": "What came of Abigail's work that may be shared. Each file is one development and is written once. "
        "This list grows when something new is kept. It is not a summary made by a model.",
        "developments": rows,
    }


def _index_row(item: dict, filename: str) -> dict:
    return {
        "id": item["id"],
        "key": item["key"],
        "revision": item["revision"],
        "what": item["what"],
        "at": item["at"],
        "file": filename,
        "conversations": [place.get("id") for place in item.get("conversations") or [] if place.get("id")],
    }


def _record(item: dict) -> dict:
    return {"format": RECORD, **item}


def _filename(development_id: str) -> str:
    key, _, revision = development_id.rpartition("@")
    return f"{key}-r{revision or 1}.json"


def publish_new(mind) -> list[str]:
    """Write each substantive development that may leave, once, into each connected folder. Nothing is rewritten, and no model is asked.

    Returns quietly when no folder is connected. What may not leave stays, with everything that rests on it.
    """
    from .bounds import Bounds

    places = []
    for name in exchange.endpoints(mind):
        try:
            places.append((name, exchange.reach(mind, name)))
        except (exchange.Unavailable, KeyError, OSError):
            continue
    if not places:
        return []
    bounds = Bounds(mind)
    shared = [
        item
        for item in (digest.developments(mind, everything=True).get("developments") or [])
        if not bounds.stays(item["key"])
    ]
    written = []
    for _, place in places:
        folder = place / exchange.OUTBOX / FOLDER
        index_path = folder / "developments.json"
        existing = (_load(index_path, {}) or {}).get("developments") or []
        if not isinstance(existing, list):
            existing = []
        known = {row.get("id") for row in existing if isinstance(row, dict)}
        added = False
        for item in shared:
            filename = _filename(item["id"])
            path = folder / filename
            if not path.exists():
                if exchange.publish(path, json.dumps(_record(item), indent=1, ensure_ascii=False) + "\n"):
                    written.append(item["id"])
            if item["id"] not in known:
                existing.append(_index_row(item, filename))
                known.add(item["id"])
                added = True
        if added:
            exchange.publish(
                index_path, json.dumps(_catalogue(existing), indent=1, ensure_ascii=False) + "\n"
            )
        _recent(mind, folder, existing)
    return written


def _recent(mind, folder: Path, catalogue: list[dict]) -> None:
    """The usual look, as the ids of files already written. It is replaced only when that set changes."""
    from . import worker

    days, now = worker.settings(mind)["digest_days"], time.time()
    edge = now - days * digest.DAY
    recent = []
    for row in catalogue:
        try:
            at = digest._stamp(row.get("at"), now)
        except (TypeError, ValueError):
            continue
        if at > edge:
            recent.append({name: row.get(name) for name in ("id", "what", "at", "file", "conversations")})
    if not recent and not (folder / "recent.json").exists():
        return
    exchange.publish(
        folder / "recent.json",
        json.dumps(
            {
                "format": INDEX,
                "window_days": days,
                "developments": recent,
                "note": "The usual look. Older developments stay in their own files, and in the mind's records. This is not a summary made by a model.",
            },
            indent=1,
            ensure_ascii=False,
            sort_keys=True,
        )
        + "\n",
    )


# --- four states -----------------------------------------------------------------------


def _find(mind, development_id: str) -> dict | None:
    for name in exchange.endpoints(mind):
        try:
            path = exchange.reach(mind, name) / exchange.OUTBOX / FOLDER / _filename(development_id)
        except (exchange.Unavailable, KeyError, OSError):
            continue
        if path.is_file():
            try:
                return json.loads(path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
    for item in digest.developments(mind, everything=True).get("developments") or []:
        if item["id"] == development_id:
            return item
    return None


def _inspected(mind, item: dict) -> list[dict]:
    """Later conversations that name this development. The folder it was written to does not count, and nor does a cursor."""
    identity, origins = item["id"], {place.get("key") for place in item.get("conversations") or []}
    found = []
    for row in exchange.conversations(mind):
        try:
            body = exchange.loaded(mind, row["key"])
        except (OSError, ValueError):
            continue
        named = [ref for part in body.get("contributions") or [] for ref in (part.get("refs") or [])]
        if identity not in named and item["key"] not in named:
            continue
        if row["key"] in origins and row.get("revision") == next(
            (
                place.get("revision")
                for place in item.get("conversations") or []
                if place.get("key") == row["key"]
            ),
            None,
        ):
            continue
        found.append(
            {
                "conversation": row.get("id"),
                "key": row["key"],
                "revision": row.get("revision"),
                "participants": [
                    {"id": person.get("id"), "name": person.get("name")}
                    for person in body.get("participants") or []
                    if person.get("role") == "human"
                ],
            }
        )
    return found


def _pairs(relates) -> list[tuple]:
    found = []
    for item in relates or []:
        if isinstance(item, (list, tuple)) and len(item) == 2:
            ref = item[1]
            key = ref[1] if isinstance(ref, (list, tuple)) and len(ref) >= 2 else ref
            found.append((item[0], key))
        elif isinstance(item, dict) and item.get("relation") and item.get("key"):
            found.append((item["relation"], item["key"]))
    return found


def _integrated(mind, item: dict) -> list[dict]:
    """A later record that takes this up, rejects it with a reason, or reassesses it. Receiving the file does not."""
    from .attention import read

    _, engine = mind.open()
    with engine.store.indexed() as index:
        leaning = index.leaning_on(item["key"])
    found = []
    for row in read(mind, leaning):
        if row["key"] == item["key"] or (row.get("retained_at") or "") <= (item.get("at") or ""):
            continue
        links = [
            relation
            for relation, key in _pairs(row.get("relates"))
            if key == item["key"] and relation in ("answers", "refines", "contradicts")
        ]
        reassessment = str(row.get("context") or "").casefold().startswith(("rejection", "reassessment"))
        if links or reassessment:
            found.append(
                {
                    "key": row["key"],
                    "revision": row["revision"],
                    "by": links or ["reassessment"],
                    "statement": row["statement"][:200],
                }
            )
    return found


def states(mind, development_id: str) -> dict:
    """Publication, delivery, inspection and demonstrated use, kept apart. None of them is inferred from another."""
    delivered, published = [], False
    for name in exchange.endpoints(mind):
        try:
            folder = exchange.reach(mind, name) / exchange.OUTBOX / FOLDER
        except (exchange.Unavailable, KeyError, OSError):
            continue
        if (folder / _filename(development_id)).is_file():
            delivered.append(name)
        catalogue = (_load(folder / "developments.json", {}) or {}).get("developments") or []
        if any(isinstance(row, dict) and row.get("id") == development_id for row in catalogue):
            published = True
    record = _find(mind, development_id)
    return {
        "id": development_id,
        "published": published,
        "delivered": delivered,
        "inspected": _inspected(mind, record) if record else [],
        "integrated": _integrated(mind, record) if record else [],
        "note": "Being written into a folder is not the same as somebody looking at it, and looking at it is not the same as it being taken up. A cursor is not evidence that it was understood.",
    }


# --- since the last reliable interaction ------------------------------------------------


def _people(mind) -> list[dict]:
    found: dict[tuple, dict] = {}
    for row in exchange.conversations(mind):
        try:
            body = exchange.loaded(mind, row["key"])
        except (OSError, ValueError):
            continue
        platform = (body.get("source") or {}).get("platform") or row.get("platform") or ""
        for person in body.get("participants") or []:
            if person.get("role") != "human":
                continue
            identity = (platform, person.get("id"), person.get("name") or "")
            held = found.setdefault(
                identity,
                {
                    "platform": platform,
                    "id": person.get("id"),
                    "name": person.get("name") or "",
                    "conversations": [],
                },
            )
            if row["key"] not in {one["key"] for one in held["conversations"]}:
                held["conversations"].append(row)
    return list(found.values())


def _person(mind, text: str) -> dict | None:
    wanted = text.casefold()
    matches = [
        person for person in _people(mind) if text == person["id"] or wanted == person["name"].casefold()
    ]
    if len(matches) != 1:
        return None
    return matches[0]


def _select(items: list[dict], person: dict, last: str | None, now: float, days: int) -> dict:
    """Changes since the last conversation that was taken in, and older pertinent changes that bear on those conversations."""
    edge = now - days * digest.DAY
    keys = {row["key"] for row in person["conversations"]}
    after, older = [], []
    for item in items:
        tied = any(place.get("key") in keys for place in item.get("conversations") or [])
        try:
            at = digest._stamp(item.get("at"), now)
        except (TypeError, ValueError):
            continue
        pertinent = (
            item.get("bearing")
            or item.get("what") in ("revised", "dissonance", "decision", "question")
            or item.get("challenge")
        )
        if last and item.get("at") and item["at"] > last:
            after.append(item)
        elif tied and pertinent and at <= edge:
            older.append(item)
    return {"since": after, "older_pertinent": older}


def since(mind, participant: str, *, now: float | None = None) -> dict:
    """What has changed since this person's last conversation that was taken in, including older changes the usual look would hide.

    The source is the mind's records. Anticipated contributions are not included: they are not evidence.
    """
    from . import worker

    person = _person(mind, participant)
    if person is None:
        return {
            "identified": False,
            "why": "Nobody who has taken part matches that, or more than one person does. They are not treated as the same person.",
        }
    processed = [row["processed_at"] for row in person["conversations"] if row.get("processed_at")]
    last = max(processed) if processed else None
    now = time.time() if now is None else now
    days = worker.settings(mind)["digest_days"]
    chosen = _select(
        digest.developments(mind, everything=True, now=now).get("developments") or [], person, last, now, days
    )
    return {
        "identified": True,
        "who": {name: person[name] for name in ("platform", "id", "name")},
        "last_interaction": last,
        "usual_days": days,
        **chosen,
        "developments_from": "the mind's records",
        "coverage": f"The usual look is {days} days. Changes since the last conversation that was taken in are listed, including ones older than that look, "
        "and so are older pertinent changes that bear on those conversations. What is not listed is still kept. An expectation of what someone may yet say is not listed: it is not evidence.",
    }


def written_since(found: dict) -> str:
    """The same, for a person."""
    if not found.get("identified"):
        return found.get("why") or ""
    who = found["who"]
    lines = [
        f"Since {who['name']} ({who['id']}) was last taken in"
        + (
            f" at {found['last_interaction']}."
            if found.get("last_interaction")
            else ", which has not happened yet."
        )
    ]
    for name, title in (
        ("since", "Changes since then"),
        ("older_pertinent", "Older changes that bear on those conversations"),
    ):
        rows = found.get(name) or []
        lines.append(title + (":" if rows else ": none."))
        lines += [f"  {row['what']}: {row.get('statement') or ''} [{row['id']}]" for row in rows]
    if found.get("coverage"):
        lines.append(found["coverage"])
    return "\n".join(lines)


# --- expectations, which are not evidence ------------------------------------------------


def _expectations(mind) -> dict:
    held = _load(_folder(mind) / "expectations.json", {})
    return held if isinstance(held, dict) and isinstance(held.get("items"), list) else {"items": []}


def anticipate(
    mind,
    *,
    question: str,
    contributor: str,
    content: str,
    scope: str,
    dependents: list,
    suffice: str,
    review_after: str | None = None,
) -> dict:
    """Record what is expected from someone, and what rests on it. This is not evidence, and it does not establish the claim."""
    import secrets

    held = _expectations(mind)
    row = {
        "id": "x-" + secrets.token_hex(8),
        "question": question,
        "contributor": contributor,
        "content": content,
        "scope": scope,
        "dependents": list(dependents),
        "suffice": suffice,
        "review_after": review_after,
        "status": "expected",
        "matches": [],
        "is_evidence": False,
    }
    held["items"].append(row)
    atomic(_folder(mind) / "expectations.json", held)
    return row


def expectations(mind) -> list[dict]:
    """What is still expected. None of it is evidence."""
    return [{**row, "is_evidence": False} for row in _expectations(mind)["items"]]


def is_evidence(row: dict) -> bool:
    """Whether this row is established evidence. An expectation never is, and a timeout does not make it so."""
    if str(row.get("id") or "").startswith("x-") or row.get("status") in (
        "expected",
        "partial",
        "review",
        "candidate",
    ):
        return False
    return row.get("provenance") == "record"


def fulfil(mind, identity: str, found: str, *, partial: bool = False, provenance: str) -> dict:
    """Note a candidate match, with where it came from. A partial match stays partial. The expectation does not become evidence."""
    held = _expectations(mind)
    row = next(item for item in held["items"] if item["id"] == identity)
    row["matches"].append({"found": found, "partial": partial, "provenance": provenance})
    row["status"] = "partial" if partial or row["status"] == "partial" else "candidate"
    row["is_evidence"] = False
    atomic(_folder(mind) / "expectations.json", held)
    return row


def timed_out(mind, identity: str, *, now: float | None = None) -> dict:
    """When the time has passed, the expectation is for review. That supplies no evidence against the claim it was waiting on."""
    held = _expectations(mind)
    row = next(item for item in held["items"] if item["id"] == identity)
    now = time.time() if now is None else now
    due = False
    if row.get("review_after"):
        try:
            due = digest._stamp(row["review_after"], now) <= now
        except (TypeError, ValueError):
            due = False
    if due:
        row["status"] = "review"
    row["is_evidence"] = False
    row["evidence_against"] = False
    atomic(_folder(mind) / "expectations.json", held)
    return row


# --- connections that were not already dependencies ------------------------------------


def connections(mind, key: str) -> dict:
    """What this rests on, and pertinent connections that were not recorded as dependencies.

    A shared conversation, or a link other than depends_on, is not turned into a dependency. Topic likeness is not one either.
    """
    from .attention import read

    rows = read(mind, [key])
    if not rows:
        return {"key": key, "dependencies": [], "unexpected": [], "note": "No such memory is current."}
    body = rows[0]
    dependencies = list(
        dict.fromkeys(
            [
                *_grounds_of(body),
                *[ref for relation, ref in _pairs(body.get("relates")) if relation == "depends_on" and ref],
            ]
        )
    )
    linked = [
        {"relation": relation, "key": ref}
        for relation, ref in _pairs(body.get("relates"))
        if relation != "depends_on" and ref and ref not in dependencies and ref != key
    ]
    _, engine = mind.open()
    with engine.store.indexed() as index:
        resting = [other for other in index.leaning_on(key) if other not in dependencies and other != key]
    alongside = []
    known = {row["key"]: row for row in exchange.conversations(mind)}
    for place in body.get("heard_in") or []:
        for other in exchange.drawn(mind, place["key"]) if place.get("key") in known else []:
            if other not in dependencies and other != key and other not in alongside:
                alongside.append(other)
    return {
        "key": key,
        "dependencies": dependencies,
        "unexpected": {"linked": linked, "alongside": alongside, "resting_on_this": resting},
        "note": "These connections are not dependencies. A shared subject is not one either. What was only anticipated is not evidence.",
    }


def _grounds_of(body: dict) -> list[str]:
    return [
        key
        for item in body.get("grounds") or []
        if (key := (item[1] if isinstance(item, (list, tuple)) and len(item) >= 2 else None))
    ]


# --- a revision reopens what rests on it, without erasing it ---------------------------


def note_revision(mind, key: str) -> list[dict]:
    """Name what rests on a conclusion that was just revised. The earlier wording stays. This list is not a new piece of evidence."""
    from .attention import read
    from .interactive import ADMIN
    from .retention import UNDERSTANDING, _latest, _record_key

    tz, engine = mind.open()
    latest = _latest(tz, engine, ADMIN, UNDERSTANDING, "source", _record_key(key))
    revision = latest.revision if latest is not None else None
    with engine.store.indexed() as index:
        depending = index.leaning_on(key)
    marked = []
    for row in read(mind, depending):
        if row["key"] == key:
            continue
        marked.append(
            {
                "key": row["key"],
                "statement": row["statement"],
                "revised": key,
                "revision": revision,
                "because": f"{key} was revised"
                + (f" to revision {revision}" if revision else "")
                + ", so what rests on it is to be looked at again.",
                "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "evidence": False,
            }
        )
    path = _folder(mind) / "reopened.json"
    held = _load(path, {"items": []})
    if not isinstance(held.get("items"), list):
        held = {"items": []}
    already = {(row.get("key"), row.get("revised"), row.get("revision")) for row in held["items"]}
    for row in marked:
        if (row["key"], row["revised"], row["revision"]) not in already:
            held["items"].append(row)
    if marked:
        atomic(path, held)
    return marked


def to_look_at_again(mind) -> list[dict]:
    """Understandings to look at again because something they rest on was revised. None of these rows is evidence."""
    held = _load(_folder(mind) / "reopened.json", {"items": []})
    return [{**row, "evidence": False} for row in held.get("items") or [] if isinstance(row, dict)]
