"""A look at what a mind did over a stretch of time.

The usual look is the last seven days, and it can be asked for at any time. A look can reach back further, up to a horizon that is usually
twelve weeks, and past that when the look says so. The horizon is about what a look returns. It does not remove what the mind keeps, and a
journal of how the work went is left as it was. What a host said in a session is not part of this look.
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


def activity(mind, *, days: int | None = None, ending=None, beyond: bool = False, now: float | None = None) -> dict:
    """What was done in one stretch. The stretch ends now, and covers the usual number of days, unless a look says otherwise.

    The window is open at the start and closed at the end. A stretch that ends before the horizon is kept and not counted, unless ``beyond``.
    A stretch that begins before the horizon is shortened to the horizon, and the result says what was left out of this look.
    """
    chosen = _settings(mind)
    now = time.time() if now is None else now
    days = chosen["digest_days"] if days is None else days
    if type(days) is not int or days < 1:
        raise ValueError("A look covers a whole number of days, from 1 upward.")
    ending_at = now if ending is None else _stamp(ending, now)
    asked = ending_at - days * DAY
    horizon = chosen["horizon_weeks"] * WEEK
    edge = now - horizon
    kept = "This is a look. What falls outside it is still kept."
    base = {"days": days, "from": _iso(asked), "until": _iso(ending_at), "usual": ending is None and days == chosen["digest_days"],
            "horizon_weeks": chosen["horizon_weeks"], "clipped": False, "kept": True, "in_view": True}
    if not beyond and ending_at < edge:
        return {**base, "in_view": False, "sessions": None, "conversations": None,
                "note": f"This stretch ends before the usual look of {chosen['horizon_weeks']} weeks. It is still kept. Ask to see beyond that look, and it is shown."}
    start = asked
    note = kept
    if not beyond and start < edge:
        start = edge
        base["clipped"] = True
        base["from"] = _iso(start)
        note = (f"This look was asked from {_iso(asked)} and begins at {_iso(start)}. "
                f"What is older than the usual {chosen['horizon_weeks']} weeks is still kept.")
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
            conversations.append({name: row.get(name) for name in ("id", "revision", "title", "platform")} | {"at": row["imported_at"]})
    return {**base, "sessions": counts, "conversations": conversations, "note": note}


def preceding(mind, *, days: int | None = None, before=None, beyond: bool = False, now: float | None = None) -> dict:
    """The stretch that ends where the usual look begins, or at ``before`` when that moment is named."""
    chosen = _settings(mind)
    now = time.time() if now is None else now
    end = now - chosen["digest_days"] * DAY if before is None else _stamp(before, now)
    return activity(mind, days=chosen["digest_days"] if days is None else days, ending=end, beyond=beyond, now=now)


def _loaded(mind) -> list[tuple[dict, dict]]:
    return [(row, exchange.loaded(mind, row["key"])) for row in exchange.conversations(mind)]


def _point(row: dict) -> dict:
    return {name: row.get(name) for name in ("id", "key", "revision", "title")}


def continuation(mind, *, conversation: str | None = None, participant: str | None = None, application: str | None = None) -> dict:
    """Where one conversation, one person, or one connecting application goes on, when that one can be told apart.

    A later revision is the place to go on, and earlier revisions are kept. Two people who share a name, or two channels of one platform,
    are not treated as the same.
    """
    named = [name for name, value in (("conversation", conversation), ("participant", participant), ("application", application)) if value]
    if len(named) != 1:
        return {"identified": False, "why": "Name one conversation, one participant, or one connecting application."}
    if conversation is not None:
        return _conversation(mind, conversation)
    if participant is not None:
        return _participant(mind, participant)
    return _application(mind, application or "")


def _conversation(mind, text: str) -> dict:
    rows = [row for row in exchange.conversations(mind) if text in (row["key"], row["id"])]
    if len(rows) != 1:
        why = "More than one conversation has that id, so it is not one conversation." if rows else "No imported conversation has that id or key."
        return {"identified": False, "kind": "conversation", "why": why}
    row = rows[0]
    return {"identified": True, "kind": "conversation", **_point(row), "earlier_kept": True,
            "why": f"Revision {row['revision']} is where this conversation goes on. Earlier revisions are kept."}


def _participant(mind, text: str) -> dict:
    wanted, people = text.casefold(), {}
    for row, body in _loaded(mind):
        platform = (body.get("source") or {}).get("platform") or row.get("platform") or ""
        for person in body.get("participants") or []:
            identity = (platform, person.get("id"), person.get("name") or "")
            held = people.setdefault(identity, {"platform": platform, "id": person.get("id"), "name": person.get("name") or "", "conversations": []})
            if row["key"] not in {one["key"] for one in held["conversations"]}:
                held["conversations"].append(row)
    matches = [person for person in people.values() if text == person["id"] or wanted == person["name"].casefold()]
    if len(matches) != 1:
        if not matches:
            why = "Nobody who has taken part matches that."
        else:
            listed = ", ".join(f"{person['name']} ({person['id']}) on {person['platform']}" for person in matches)
            why = f"More than one person matches: {listed}. They are not treated as the same person."
        return {"identified": False, "kind": "participant", "why": why}
    person = matches[0]
    current, *rest = person["conversations"]
    return {"identified": True, "kind": "participant", "who": {name: person[name] for name in ("platform", "id", "name")},
            "current": _point(current), "also": [_point(row) for row in rest], "earlier_kept": True,
            "why": f"Revision {current['revision']} of “{current['title'] or current['id']}” is where this goes on. Earlier revisions are kept."}


def _application(mind, text: str) -> dict:
    rows = []
    for row, body in _loaded(mind):
        source = body.get("source") or {}
        rows.append({**row, "channel": source.get("channel") or ""})
    if not rows and not text:
        return {"identified": False, "kind": "application", "why": "No conversation came from that application."}
    if "/" in text:
        platform, _, channel = text.partition("/")
        matched = [row for row in rows if row["platform"].casefold() == platform.strip().casefold() and row["channel"].casefold() == channel.strip().casefold()]
    else:
        matched = [row for row in rows if row["platform"].casefold() == text.casefold()]
        channels = {row["channel"] for row in matched}
        if len(channels) > 1:
            shown = ", ".join(sorted(channel or "no channel" for channel in channels))
            example = next(iter(channels))
            return {"identified": False, "kind": "application",
                    "why": f"{matched[0]['platform']} is used through more than one channel ({shown}), so that is not one application. Name the channel as well, such as {matched[0]['platform']}/{example}."}
    if not matched:
        return {"identified": False, "kind": "application", "why": "No conversation came from that application."}
    current, *rest = matched
    application = f"{current['platform']}/{current['channel']}" if current["channel"] else current["platform"]
    return {"identified": True, "kind": "application", "application": application, "platform": current["platform"], "channel": current["channel"],
            "current": _point(current), "also": [_point(row) for row in rest], "earlier_kept": True,
            "why": f"“{current['title'] or current['id']}”, revision {current['revision']}, is the latest from {application}. Earlier revisions are kept."}


def written(found: dict) -> str:
    """The same, for a person. It repeats nothing that a host said."""
    if "identified" in found and "sessions" not in found:
        return found.get("why") or ""
    if not found.get("in_view", True):
        return found.get("note") or ""
    sessions = found.get("sessions") or {}
    hosts = ", ".join(f"{name} {count}" for name, count in sessions.get("hosts", {}).items())
    lines = [f"{'The usual look, ' if found.get('usual') else ''}{found['days']} days, from {found['from'][:16].replace('T', ' ')} to {found['until'][:16].replace('T', ' ')}.",
             f"Sessions: {sessions.get('read', 0)} taking a conversation in, {sessions.get('think', 0)} of her own thinking, {sessions.get('work', 0)} of her own tasks. {sessions.get('tokens', 0):,} tokens."
             + (f" {hosts}." if hosts else "")]
    conversations = found.get("conversations") or []
    if conversations:
        lines.append("Conversations:")
        lines += [f"  {row['title'] or row['id']} [{row['id']}, revision {row['revision']}, {row['platform']}]" for row in conversations]
    else:
        lines.append("No conversation was imported in this stretch.")
    if found.get("note"):
        lines.append(found["note"])
    return "\n".join(lines)
