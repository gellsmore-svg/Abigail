"""A look at what a mind did over a stretch of time, and what came of it.

The usual look is the last seven days, and it can be asked for at any time. A look can reach back further, up to a horizon that is usually
twelve weeks, and past that when the look says so. The horizon is about what a look returns. It does not remove what the mind keeps, and a
journal of how the work went is left as it was. What a host said in a session is not part of this look. What came of the work is read from
the records, which that journal's limit does not remove. No model is asked to write the look.
"""

from __future__ import annotations

import calendar
import time

from . import exchange, unattended

DAY, WEEK = 86400, 7 * 86400


def _iso(when: float) -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(when))


def _stamp(value, now: float) -> float:
    """A moment, as a number of seconds, or as a date or a time. A date includes that whole day."""
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).strip().replace("Z", "")
    if len(text) == 10:
        return calendar.timegm(time.strptime(text, "%Y-%m-%d")) + DAY
    for form in ("%Y-%m-%dT%H:%M:%S", "%Y-%m-%dT%H:%M"):
        try:
            return calendar.timegm(time.strptime(text, form))
        except ValueError:
            continue
    raise ValueError("Give a time as 2026-09-01 or 2026-09-01T12:00:00Z.")


def _settings(mind) -> dict:
    from . import worker

    return worker.settings(mind)


def _runs(mind) -> list[dict]:
    from . import worker

    return worker.Journal(mind).read()["runs"]


def _span(mind, *, days: int | None, ending, beyond: bool, now: float | None) -> dict:
    """The stretch a look covers. ``start`` is None when the stretch is kept and not counted."""
    chosen = _settings(mind)
    now = time.time() if now is None else now
    days = chosen["digest_days"] if days is None else days
    if type(days) is not int or days < 1:
        raise ValueError("A look covers a whole number of days, from 1 upward.")
    ending_at = now if ending is None else _stamp(ending, now)
    asked = ending_at - days * DAY
    edge = now - chosen["horizon_weeks"] * WEEK
    kept = "This is a look. What falls outside it is still kept."
    base = {
        "days": days,
        "from": _iso(asked),
        "until": _iso(ending_at),
        "usual": ending is None and days == chosen["digest_days"],
        "horizon_weeks": chosen["horizon_weeks"],
        "clipped": False,
        "kept": True,
        "in_view": True,
        "now": now,
        "ending_at": ending_at,
    }
    if not beyond and ending_at < edge:
        return {
            **base,
            "in_view": False,
            "start": None,
            "note": f"This stretch ends before the usual look of {chosen['horizon_weeks']} weeks. It is still kept. Ask to see beyond that look, and it is shown.",
        }
    start, note = asked, kept
    if not beyond and start < edge:
        start = edge
        base["clipped"] = True
        base["from"] = _iso(start)
        note = (
            f"This look was asked from {_iso(asked)} and begins at {_iso(start)}. "
            f"What is older than the usual {chosen['horizon_weeks']} weeks is still kept."
        )
    return {**base, "start": start, "note": note}


def activity(
    mind, *, days: int | None = None, ending=None, beyond: bool = False, now: float | None = None
) -> dict:
    """What was done in one stretch, and what came of it. The stretch ends now, and covers the usual number of days, unless a look says otherwise.

    The window is open at the start and closed at the end. A stretch that ends before the horizon is kept and not counted, unless ``beyond``.
    A stretch that begins before the horizon is shortened to the horizon, and the result says what was left out of this look.
    Session counts come from the journal. What came of the work comes from the mind's records, which the journal's limit does not remove.
    """
    span = _span(mind, days=days, ending=ending, beyond=beyond, now=now)
    start, ending_at, now = span.pop("start"), span.pop("ending_at"), span.pop("now")
    if not span["in_view"]:
        return {**span, "sessions": None, "conversations": None, "came_of": None}
    counts = {"read": 0, "think": 0, "work": 0, "tokens": 0, "hosts": {}}
    for row in _runs(mind):
        if not (start < row["at"] <= ending_at):
            continue
        if row.get("kind") in ("read", "think", "work"):
            counts[row["kind"]] += 1
        counts["tokens"] += row.get("tokens") or 0
        name = unattended.CALLED.get(row.get("host"), row.get("host") or "")
        if name:
            counts["hosts"][name] = counts["hosts"].get(name, 0) + 1
    conversations = []
    for row in exchange.conversations(mind):
        try:
            at = _stamp(row["imported_at"], now) if row.get("imported_at") else None
        except ValueError:
            at = None
        if at is not None and start < at <= ending_at:
            conversations.append(
                {name: row.get(name) for name in ("id", "revision", "title", "platform")}
                | {"at": row["imported_at"]}
            )
    came = developments(mind, days=span["days"], ending=ending, beyond=beyond, now=now)
    return {
        **span,
        "sessions": counts,
        "conversations": conversations,
        "came_of": came["developments"],
        "developments_from": came["developments_from"],
        "journal_runs_kept": came["journal_runs_kept"],
        "journal_covers_this_look": came["journal_covers_this_look"],
    }


def developments(
    mind,
    *,
    days: int | None = None,
    ending=None,
    beyond: bool = False,
    now: float | None = None,
    everything: bool = False,
) -> dict:
    """What came of the work in one stretch, from the records themselves. No model is asked, and the journal is not the source.

    Experience and observation that other people said are the activity around the work, and are not listed here unless a later revision
    changed them. A journal that has dropped older sessions can no longer count those sessions. The records of what was understood stay.
    """
    from . import worker

    if everything:
        now = time.time() if now is None else now
        ending_at = now if ending is None else _stamp(ending, now)
        span = {
            "days": None,
            "from": None,
            "until": _iso(ending_at),
            "usual": False,
            "horizon_weeks": _settings(mind)["horizon_weeks"],
            "clipped": False,
            "kept": True,
            "in_view": True,
            "note": "This is taken from the mind's records. What falls outside a look is still kept.",
        }
        start = 0.0
    else:
        span = _span(mind, days=days, ending=ending, beyond=beyond, now=now)
        start, ending_at = span.pop("start"), span.pop("ending_at")
        span.pop("now", None)
        if not span["in_view"]:
            return {
                **span,
                "developments": None,
                "developments_from": "the mind's records",
                "journal_runs_kept": worker.KEEP_RUNS,
                "journal_covers_this_look": None,
            }
    items = _developments_between(mind, start, ending_at)
    runs = _runs(mind)
    covers = len(runs) < worker.KEEP_RUNS or not runs or runs[0]["at"] <= start
    return {
        **span,
        "developments": items,
        "developments_from": "the mind's records",
        "journal_runs_kept": worker.KEEP_RUNS,
        "journal_covers_this_look": covers,
    }


def _ref_key(item) -> str | None:
    if isinstance(item, (list, tuple)) and len(item) >= 2:
        return str(item[1])
    if isinstance(item, str):
        return item.split("@", 1)[0]
    return None


def _relations(relates) -> list[dict]:
    found = []
    for item in relates or []:
        if isinstance(item, (list, tuple)) and len(item) == 2:
            key = _ref_key(item[1])
            if key:
                found.append({"relation": item[0], "key": key})
    return found


def _grounds(grounds) -> list[str]:
    return [key for item in grounds or [] if (key := _ref_key(item))]


def _what(body: dict, previous: dict | None) -> str | None:
    """What kind of cognitive change this revision is, or None when it is only activity around the work."""
    kind = body.get("kind")
    concept = str(body.get("concept") or "")
    changed = previous is not None and previous.get("statement") != body.get("statement")
    rel_changed = previous is not None and _relations(previous.get("relates")) != _relations(
        body.get("relates")
    )
    if concept.startswith("decision-") and (
        previous is None or changed or str(previous.get("concept") or "") != concept
    ):
        return "decision"
    if kind == "question" and (previous is None or changed):
        return "question"
    if kind == "dissonance" and (previous is None or changed):
        return "dissonance"
    if kind == "reopening" and (previous is None or changed):
        return "reopening"
    if changed or (previous is not None and body.get("withdrawn") and not previous.get("withdrawn")):
        return "revised"
    if previous is not None and rel_changed:
        return "relationship"
    if previous is not None:
        return None
    if kind == "learning":
        return "learning"
    if kind == "inference":
        return "understanding"
    return None


def _task_index(mind) -> dict[str, list[str]]:
    from . import refs, tasks

    if not tasks.begun(mind) or not tasks.root(mind):
        return {}
    work = tasks.open_tasks(mind)
    found: dict[str, list[str]] = {}
    with work.still():
        for task in work.held["tasks"]:
            for text in (*work.cited(task), *work.arose_from(task)):
                named = refs.mine(mind, text, "memory")
                if named:
                    found.setdefault(named.id, []).append(task)
    return found


def _origins(body: dict, known: dict[str, dict]) -> list[dict]:
    found, seen = [], set()
    for place in body.get("heard_in") or []:
        key = place.get("key")
        if not key or key in seen:
            continue
        seen.add(key)
        row = known.get(key) or {}
        found.append(
            {
                "key": key,
                "id": place.get("id") or row.get("id"),
                "revision": place.get("revision") or row.get("revision"),
                "platform": place.get("platform") or row.get("platform"),
            }
        )
    return found


def _developments_between(mind, start: float, ending_at: float) -> list[dict]:
    """Every substantive revision whose record was kept inside the stretch. Withdrawn wording stays in the history."""
    from .interactive import ADMIN
    from .retention import UNDERSTANDING, _body, _latest

    tz, engine = mind.open()
    known = {row["key"]: row for row in exchange.conversations(mind)}
    tasks_of = _task_index(mind)
    items = []
    with engine.store.indexed() as index:
        record_keys = [key for key in index.keys("source", UNDERSTANDING) if key.endswith("-record")]
    for record_key in record_keys:
        latest = _latest(tz, engine, ADMIN, UNDERSTANDING, "source", record_key)
        if latest is None:
            continue
        memory_key, previous = record_key.removesuffix("-record"), None
        for number in range(1, latest.revision + 1):
            try:
                body = _body(engine, ADMIN, tz.Ref("source", record_key, number))
                at = _stamp(body.get("retained_at"), ending_at)
            except (OSError, ValueError, KeyError, TypeError):
                previous = None
                continue
            what = _what(body, previous)
            if what and start < at <= ending_at:
                relations = _relations(body.get("relates"))
                item = {
                    "id": f"{memory_key}@{number}",
                    "key": memory_key,
                    "revision": number,
                    "what": what,
                    "statement": body.get("statement"),
                    "kind": body.get("kind"),
                    "at": body.get("retained_at"),
                    "attribution": body.get("attribution"),
                    "conversations": _origins(body, known),
                    "matters": [text for text in (body.get("context"), body.get("concept")) if text],
                    "tasks": tasks_of.get(memory_key, []),
                    "grounds": _grounds(body.get("grounds")),
                    "relations": relations,
                    "bearing": bool(
                        (body.get("pertinence") or {}).get("consequentiality")
                        or (body.get("pertinence") or {}).get("dissonance")
                    ),
                    "finding": body.get("attribution") == "self"
                    and body.get("kind") in ("inference", "learning", "dissonance"),
                    "challenge": body.get("kind") == "dissonance"
                    or any(row["relation"] == "contradicts" for row in relations),
                    "provenance": "record",
                }
                if previous is not None and previous.get("statement") != body.get("statement"):
                    item["earlier"] = previous.get("statement")
                if what == "decision":
                    item["decision_grounds"] = item["grounds"]
                if body.get("kind") == "dissonance" and number == latest.revision:
                    from . import cognition

                    standing = (
                        cognition.Cognition(mind)
                        .standing(body | {"key": memory_key, "revision": number})
                        .get("standing")
                    )
                    item["dissonance"] = (
                        "resolved" if standing in ("answered", "worked out") else "unresolved"
                    )
                items.append(item)
            previous = body
    return sorted(items, key=lambda row: (row.get("at") or "", row["key"], row["revision"]))


def preceding(
    mind, *, days: int | None = None, before=None, beyond: bool = False, now: float | None = None
) -> dict:
    """The stretch that ends where the usual look begins, or at ``before`` when that moment is named."""
    chosen = _settings(mind)
    now = time.time() if now is None else now
    end = now - chosen["digest_days"] * DAY if before is None else _stamp(before, now)
    return activity(
        mind, days=chosen["digest_days"] if days is None else days, ending=end, beyond=beyond, now=now
    )


def _loaded(mind) -> list[tuple[dict, dict]]:
    return [(row, exchange.loaded(mind, row["key"])) for row in exchange.conversations(mind)]


def _point(row: dict) -> dict:
    return {name: row.get(name) for name in ("id", "key", "revision", "title")}


def continuation(
    mind, *, conversation: str | None = None, participant: str | None = None, application: str | None = None
) -> dict:
    """Where one conversation, one person, or one connecting application goes on, when that one can be told apart.

    A later revision is the place to go on, and earlier revisions are kept. Two people who share a name, or two channels of one platform,
    are not treated as the same.
    """
    named = [
        name
        for name, value in (
            ("conversation", conversation),
            ("participant", participant),
            ("application", application),
        )
        if value
    ]
    if len(named) != 1:
        return {
            "identified": False,
            "why": "Name one conversation, one participant, or one connecting application.",
        }
    if conversation is not None:
        return _conversation(mind, conversation)
    if participant is not None:
        return _participant(mind, participant)
    return _application(mind, application or "")


def _conversation(mind, text: str) -> dict:
    rows = [row for row in exchange.conversations(mind) if text in (row["key"], row["id"])]
    if len(rows) != 1:
        why = (
            "More than one conversation has that id, so it is not one conversation."
            if rows
            else "No imported conversation has that id or key."
        )
        return {"identified": False, "kind": "conversation", "why": why}
    row = rows[0]
    return {
        "identified": True,
        "kind": "conversation",
        **_point(row),
        "earlier_kept": True,
        "why": f"Revision {row['revision']} is where this conversation goes on. Earlier revisions are kept.",
    }


def _participant(mind, text: str) -> dict:
    wanted, people = text.casefold(), {}
    for row, body in _loaded(mind):
        platform = (body.get("source") or {}).get("platform") or row.get("platform") or ""
        for person in body.get("participants") or []:
            identity = (platform, person.get("id"), person.get("name") or "")
            held = people.setdefault(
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
    matches = [
        person for person in people.values() if text == person["id"] or wanted == person["name"].casefold()
    ]
    if len(matches) != 1:
        if not matches:
            why = "Nobody who has taken part matches that."
        else:
            listed = ", ".join(
                f"{person['name']} ({person['id']}) on {person['platform']}" for person in matches
            )
            why = f"More than one person matches: {listed}. They are not treated as the same person."
        return {"identified": False, "kind": "participant", "why": why}
    person = matches[0]
    current, *rest = person["conversations"]
    return {
        "identified": True,
        "kind": "participant",
        "who": {name: person[name] for name in ("platform", "id", "name")},
        "current": _point(current),
        "also": [_point(row) for row in rest],
        "earlier_kept": True,
        "why": f"Revision {current['revision']} of “{current['title'] or current['id']}” is where this goes on. Earlier revisions are kept.",
    }


def _application(mind, text: str) -> dict:
    rows = []
    for row, body in _loaded(mind):
        source = body.get("source") or {}
        rows.append({**row, "channel": source.get("channel") or ""})
    if not rows and not text:
        return {
            "identified": False,
            "kind": "application",
            "why": "No conversation came from that application.",
        }
    if "/" in text:
        platform, _, channel = text.partition("/")
        matched = [
            row
            for row in rows
            if row["platform"].casefold() == platform.strip().casefold()
            and row["channel"].casefold() == channel.strip().casefold()
        ]
    else:
        matched = [row for row in rows if row["platform"].casefold() == text.casefold()]
        channels = {row["channel"] for row in matched}
        if len(channels) > 1:
            shown = ", ".join(sorted(channel or "no channel" for channel in channels))
            example = next(iter(channels))
            return {
                "identified": False,
                "kind": "application",
                "why": f"{matched[0]['platform']} is used through more than one channel ({shown}), so that is not one application. Name the channel as well, such as {matched[0]['platform']}/{example}.",
            }
    if not matched:
        return {
            "identified": False,
            "kind": "application",
            "why": "No conversation came from that application.",
        }
    current, *rest = matched
    application = f"{current['platform']}/{current['channel']}" if current["channel"] else current["platform"]
    return {
        "identified": True,
        "kind": "application",
        "application": application,
        "platform": current["platform"],
        "channel": current["channel"],
        "current": _point(current),
        "also": [_point(row) for row in rest],
        "earlier_kept": True,
        "why": f"“{current['title'] or current['id']}”, revision {current['revision']}, is the latest from {application}. Earlier revisions are kept.",
    }


def written(found: dict) -> str:
    """The same, for a person. It repeats nothing that a host said."""
    if "identified" in found and "sessions" not in found:
        return found.get("why") or ""
    if not found.get("in_view", True):
        return found.get("note") or ""
    sessions = found.get("sessions") or {}
    hosts = ", ".join(f"{name} {count}" for name, count in sessions.get("hosts", {}).items())
    lines = [
        f"{'The usual look, ' if found.get('usual') else ''}{found['days']} days, from {found['from'][:16].replace('T', ' ')} to {found['until'][:16].replace('T', ' ')}.",
        f"Sessions: {sessions.get('read', 0)} taking a conversation in, {sessions.get('think', 0)} of her own thinking, {sessions.get('work', 0)} of her own tasks. {sessions.get('tokens', 0):,} tokens."
        + (f" {hosts}." if hosts else ""),
    ]
    conversations = found.get("conversations") or []
    if conversations:
        lines.append("Conversations:")
        lines += [
            f"  {row['title'] or row['id']} [{row['id']}, revision {row['revision']}, {row['platform']}]"
            for row in conversations
        ]
    else:
        lines.append("No conversation was imported in this stretch.")
    if found.get("in_view", True) and "came_of" in found:
        came = found["came_of"] or []
        if came:
            lines.append("What came of it:")
            for item in came:
                earlier = f" Earlier: {item['earlier']}" if item.get("earlier") else ""
                lines.append(f"  {item['what']}: {item.get('statement') or ''}{earlier}")
        else:
            lines.append(
                "What came of it: nothing in the records of this stretch changed what is understood."
            )
    if found.get("journal_covers_this_look") is False:
        lines.append(
            f"Session counts use the last {found['journal_runs_kept']} runs, and can leave earlier sessions out. "
            "What came of the work is taken from the mind's records, which are kept."
        )
    if found.get("note"):
        lines.append(found["note"])
    return "\n".join(lines)
