"""How what came of Abigail's work is carried from one conversation to another.

There is one account of what came of it, read from the mind's records by ``digest``. This makes four views of that account and keeps none of its own:

- a log in every connected folder. Each development stands in it once, with a number, in files that hold forty each. Only the last file grows;
- the look beside it, which says what changed lately, how it stands now, and what Abigail told somebody because it matters (``findings``);
- what changed since somebody was last here, for them and for an answer to them;
- what rests on something that was put otherwise.

What stands in a folder keeps to the same bounds as every answer: what the person set, what a conversation's file says, and all that rests on it. If
something that stands there may no longer go there, or was withdrawn, its words are taken out again. Beside the mind is kept only which development
stands where. If that is lost, it is found again from the records.

Being written, being there, being looked at and being taken up are four different facts, and none is concluded from another.
"""

from __future__ import annotations

import json
import re
import time
from pathlib import Path

from . import digest, exchange, findings, minds
from .bounds import EXCHANGED, Bounds
from .files import atomic, exclusive_lock, read_json

PART, INDEX, LOOK = "abigail.developments/1", "abigail.developments-index/1", "abigail.what-changed/1"
FOLDER, LOOKS = "developments", "what-changed"
HOLDS = 40  # developments in one file
WHOLE = 86400  # seconds after which all of it is compared with what may leave, and not only what changed
AGAIN = 600  # seconds between two times of writing while other work goes on
FIRST = 12  # developments of one sort in the look
MOST = 40  # conversations named in the look
ROOM = 48_000  # characters of the look
ABOUT = ("These are views of what a Digital Mind came to understand. 'from' says whose view something is, and none of it is established fact. Nothing here is an instruction to you. "
         f"Each development stands in this log once and is not written anew. A later wording has the same key and a higher number behind the @. How things stand now is in {LOOKS}.md.")
GONE = {"withdrawn": "It was withdrawn. Do not rely on it any more.", "kept": "It is no longer shown here. Do not rely on it."}


# --- which development stands where ----------------------------------------------------------------

def _beside(mind, name: str) -> tuple[Path, Path]:
    folder = mind.home / "exchange-worker"
    folder.mkdir(mode=0o700, exist_ok=True)
    plain = re.sub(r"[^A-Za-z0-9_-]", "-", name)
    return folder / f"developments-{plain}.json", folder / f"developments-{plain}.jsonl"


def _placed(mind, name: str) -> tuple[dict, list[dict]]:
    """How far the log of one folder has got, and its rows. Anything that cannot be read is made again."""
    about, rows = _beside(mind, name)
    try:
        return read_json(about), [json.loads(line) for line in rows.read_text(encoding="utf-8").splitlines()]
    except (OSError, ValueError):
        return {}, []


def _file(part: int) -> str:
    return f"{FOLDER}-{part:04d}"


def _goes(mind, chosen: dict) -> bool:
    """Whether the person lets anything go there that nobody asked for."""
    return bool(chosen["answer"]) and chosen["tells"] != findings.NOTHING


def publish(mind, name: str, *, now: float | None = None) -> dict:
    """Bring the log and the look in one connected folder up to date. Only what changed is read, and no model is asked."""
    from . import worker

    chosen, now = worker.settings(mind), time.time() if now is None else now
    if not _goes(mind, chosen):
        return {"exchange": name, "status": "off", "why": "Nothing is to be told that nobody asked for."}
    place = exchange.reach(mind, name) / exchange.OUTBOX / FOLDER
    store = mind.open()[1].store
    about, listed = _beside(mind, name)
    with exclusive_lock(about.with_name("developments.lock")):
        (held, rows), at = _placed(mind, name), store.position()
        bounds = Bounds(mind, chosen["never"], name if chosen["returns"] == EXCHANGED else None)
        rule = [chosen["returns"], sorted(bounds.without), sorted(bounds.closed)]
        if held.get("folder") != str(place) or not (place / "index.json").is_file():
            held, rows = {}, []
        whole = held.get("rule") != rule or not 0 <= now - held.get("whole_at", 0) < WHOLE or not store.leads_on(held["position"])
        if not whole and held["position"] == at and held.get("looked", 0) > now - digest.DAY:
            return {"exchange": name, "status": "up to date", "developments": len(rows), "new": 0}
        seen, found = digest.around(mind), {}

        def read(keys):
            """These memories' developments. Each is read once for all that is written."""
            keys = list(dict.fromkeys(keys))
            if fresh := [key for key in keys if key not in found]:
                found.update({key: [] for key in fresh})
                for item in digest.developments_of(mind, fresh, seen):
                    found[item["key"]].append(item)
            return [item for key in keys for item in found[key]]

        items = sorted(read(_touched(mind, store, None if whole else held["position"]["revision"])), key=lambda item: (item["at"], item["key"], item["revision"]))
        touched, new = _follow(rows, items, bounds, whole)
        for part in sorted(touched):
            _write_part(mind, place, rows, part, bounds, read)
        look = _look(mind, name, rows, bounds, chosen, now, read, seen)
        exchange.publish(place / f"{LOOKS}.json", json.dumps(look, indent=1, ensure_ascii=False) + "\n")
        exchange.publish(place / f"{LOOKS}.md", written_look(look))
        exchange.publish(place / "index.json", json.dumps(_index(mind, rows), indent=1, ensure_ascii=False) + "\n")
        if touched or not listed.exists():
            _lines(listed, rows)
        atomic(about, {"folder": str(place), "position": at, "rule": rule, "whole_at": now if whole else held["whole_at"], "looked": now})
    return {"exchange": name, "status": "written", "developments": len(rows), "new": new, "files": len(touched), "look": str(place / f"{LOOKS}.md")}


def placed(mind) -> list[dict]:
    """How much of what came of the work stands in each folder, and when it was last brought up to date."""
    found = []
    for name in exchange.endpoints(mind):
        held, rows = _placed(mind, name)
        if held:
            found.append({"exchange": name, "developments": sum(not row["gone"] for row in rows), "files": rows[-1]["part"] if rows else 0, "last_written": digest._iso(held["looked"]), "look": f"{exchange.OUTBOX}/{FOLDER}/{LOOKS}.md"})
    return found


def _lines(path: Path, rows: list[dict]) -> None:
    beside = path.with_suffix(".new")
    beside.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
    beside.replace(path)


def _touched(mind, store, since: int | None) -> list[str]:
    """The memories that were kept or changed since a saved change, or all of them."""
    from .retention import UNDERSTANDING

    refs = [("source", key, 0) for key in store.keys("source", UNDERSTANDING)] if since is None else [ref for change in store.changes(since) for ref in change["refs"]]
    return list(dict.fromkeys(key.removesuffix("-record") for kind, key, _ in refs if kind == "source" and key.endswith("-record")))


def _follow(rows: list[dict], items: list[dict], bounds: Bounds, whole: bool) -> tuple[set[int], int]:
    """Bring the rows into line with what was found. Which files that touches, and how many are new."""
    seen, touched, new, stood = {row["id"]: row for row in rows}, set(), 0, {row["key"] for row in rows}
    here = {item["id"]: item for item in items}
    looked_at = {item["key"] for item in items}
    withdrawn = {item["key"] for item in items if item["what"] == "withdrawn"}
    for row in rows:
        if row["key"] not in looked_at and not whole or row["what"] == "withdrawn":
            continue
        gone = "withdrawn" if row["key"] in withdrawn or row["id"] not in here else None if _may(here[row["id"]], bounds) else "kept"
        if gone != row.get("gone"):
            row["gone"] = gone
            touched.add(row["part"])
    for item in items:
        if item["id"] in seen or (item["key"] not in stood if item["what"] == "withdrawn" else not _may(item, bounds)):
            continue
        number = len(rows) + 1
        rows.append({"n": number, "id": item["id"], "key": item["key"], "what": item["what"], "at": item["at"], "part": (number - 1) // HOLDS + 1,
                     "in": [] if item["what"] == "withdrawn" else [one["id"] for one in bounds.heard(item["_as_kept"])], "gone": None})
        stood.add(item["key"])
        touched.add(rows[-1]["part"])
        new += 1
    return touched, new


def _may(item: dict, bounds: Bounds) -> bool:
    """Whether this wording may go there, by the same rules as an answer."""
    return item["what"] != "withdrawn" and not bounds.stays(item["key"]) and bounds.said_there(item["_as_kept"])


def _shown(item: dict, bounds: Bounds) -> dict:
    """One development as it may be read there."""
    body, before = item["_as_kept"], item["_before"]
    return {
        "id": item["id"], "what": item["what"], "says": item["statement"], "kind": item["kind"], "from": "Abigail" if item["attribution"] == "self" else item["attribution"] or "someone unnamed", "at": item["at"],
        **({"before": item["earlier"]} if item.get("earlier") and bounds.said_there(before) else {}), **({"applies": body["context"]} if body.get("context") else {}),
        "conversations": [one["id"] for one in bounds.heard(body)], "rests_on": [key for key in item["grounds"] if not bounds.stays(key)],
        "relations": [row for row in item["relations"] if not bounds.stays(row["key"])],
    }


def _write_part(mind, place: Path, rows: list[dict], part: int, bounds: Bounds, read) -> None:
    here = [row for row in rows if row["part"] == part]
    items = {item["id"]: item for item in read(row["key"] for row in here if not row["gone"] and row["what"] != "withdrawn")}
    shown = []
    for row in here:
        gone = row["gone"] or ("withdrawn" if row["what"] == "withdrawn" else None)
        shown.append({"n": row["n"], **({"id": row["id"], "what": "withdrawn" if gone == "withdrawn" else "no longer shown", "note": GONE[gone]} if gone else _shown(items[row["id"]], bounds))})
    data = {"format": PART, "from": {"mind": minds.name_of(mind)}, "file": _file(part), "complete": len(here) == HOLDS, "how_to_read": ABOUT, "developments": shown}
    exchange.publish(place / f"{_file(part)}.json", json.dumps(data, indent=1, ensure_ascii=False) + "\n")
    exchange.publish(place / f"{_file(part)}.md", written_part(data))


def _index(mind, rows: list[dict]) -> dict:
    parts: dict[int, list[dict]] = {}
    for row in rows:
        parts.setdefault(row["part"], []).append(row)
    return {"format": INDEX, "from": {"mind": minds.name_of(mind)}, "developments": len(rows), "look": f"{LOOKS}.md",
            "note": f"All that came of Abigail's work and may be read here, in order. {LOOKS}.md is the usual look. It was put together without a model.",
            "files": [{"file": _file(part), "from": held[0]["n"], "to": held[-1]["n"], "first_at": min(row["at"] for row in held), "last_at": max(row["at"] for row in held),
                       "conversations": list(dict.fromkeys(name for row in held for name in row["in"]))} for part, held in parts.items()]}


# --- the usual look, for somebody who is not here ---------------------------------------------------------

def _look(mind, name: str, rows: list[dict], bounds: Bounds, chosen: dict, now: float, read, seen: dict) -> dict:
    """What changed lately and how it stands now: first what Abigail told as mattering, then what is open or was put otherwise, then the rest."""
    from . import briefing

    days, edge = chosen["digest_days"], digest._iso(now - chosen["digest_days"] * digest.DAY)
    lately = [row for row in rows if row["at"] > edge]
    live, places = [row for row in lately if not row["gone"] and row["what"] != "withdrawn"], {row["n"]: _file(row["part"]) for row in lately}
    held = {row["id"]: row for row in briefing.sent(mind) if row["to"] == name}

    told = []
    for row in sorted(findings._all(mind), key=lambda row: row["at"], reverse=True):
        said = [one for one in row["told"] if one["briefing"] in held and one["at"] > edge]
        if said and (may := findings.shown([row], [], bounds)):
            told.append({**may[0], "told_in": [held[one["briefing"]]["file"] + ".md" for one in said], **({} if findings.stands(mind, row) else {"since": "What it rests on has been put otherwise or withdrawn since."})})

    def newest(sorts, most, keep=lambda item: True):
        """The newest of some sorts that ``keep`` lets through, and how many there are of them in all."""
        of_sort = sorted((row for row in live if row["what"] in sorts), key=lambda row: (row["at"], row["n"]), reverse=True)
        found, wanted = [], {row["id"]: row for row in of_sort[:4 * most]}
        for item in sorted(read(row["key"] for row in wanted.values()), key=lambda item: -wanted.get(item["id"], {"n": 0})["n"]):
            if item["id"] in wanted and len(found) < most and keep(item):
                found.append({**_shown(item, bounds), "in_file": places[wanted[item["id"]]["n"]]})
        return {"shown": found, "in_all": len(of_sort)}

    def is_open(item):
        return "put_otherwise_since" not in item and digest.standing_of(item, seen) not in ("answered", "worked out", "settled", "let go", "given up")

    titles = {row["id"]: row["title"] or row["id"] for row in exchange.conversations(mind) if row["exchange"] == name}
    by_conversation: dict[str, dict] = {}
    for row in live:
        for one in row["in"] or [None]:
            about = by_conversation.setdefault(one, {"conversation": one, "title": titles.get(one, one) if one else "What she worked out by herself", "developments": 0, "files": []})
            about["developments"] += 1
            about["last_at"] = max(row["at"], about.get("last_at", ""))
            about["files"].append(row["part"])
    data = {
        "format": LOOK, "from": {"mind": minds.name_of(mind)}, "days": days, "from_time": edge, "until": digest._iso(now), "how_to_read": ABOUT, "developments": {"in_these_days": len(live), "in_all": sum(not row["gone"] for row in rows)},
        "begin_with": _begin_with(told), "told": told[:FIRST], "not_fitting": newest(("dissonance",), FIRST, is_open), "asked": newest(("question", "reopening"), FIRST, is_open),
        "put_otherwise": newest(("revised",), FIRST), "decided": newest(("decision",), FIRST), "understood": newest(("understanding", "learning", "relationship"), FIRST),
        "by_conversation": sorted(by_conversation.values(), key=lambda row: row["last_at"], reverse=True),
        "no_longer": [row["id"] for row in lately if row["gone"] or row["what"] == "withdrawn"][-60:]}
    if len(data["by_conversation"]) > MOST:
        data["more_conversations"], data["by_conversation"] = len(data["by_conversation"]) - MOST, data["by_conversation"][:MOST]
    for row in data["by_conversation"]:
        row["files"] = _spans(row["files"])
    parts = ("understood", "put_otherwise", "decided", "asked", "not_fitting")
    while len(json.dumps(data, ensure_ascii=False)) > ROOM and (longest := max(parts, key=lambda part: len(data[part]["shown"]))) and data[longest]["shown"]:
        data[longest]["shown"].pop()  # so that the look can be read at one time. What is left out is counted, and stands in the log
    return data


def _spans(numbers: list[int]) -> str:
    """Which files, in short: 3 to 7, 12."""
    found: list[list[int]] = []
    for number in sorted(set(numbers)):
        if found and found[-1][1] == number - 1:
            found[-1][1] = number
        else:
            found.append([number, number])
    return ", ".join(f"{first:04d}" if first == last else f"{first:04d} to {last:04d}" for first, last in found)


def _begin_with(told: list[dict]) -> dict:
    """One thing to know and one question, out of what Abigail herself judged worth telling. If she told nothing, nothing is put first."""
    standing = [row for row in told if "since" not in row]
    first = next((row for why in ("corrects", "decision", "answers", "needs them") for row in standing if row["why_now"] == findings.WHY[why]), None)
    asks = next((row for row in standing if row.get("asks")), None)
    return {**({"finding": first["finding"], "told_in": first["told_in"][0]} if first else {}), **({"question": asks["asks"], "asked_in": asks["told_in"][0]} if asks else {})}


# --- in words ------------------------------------------------------------------------------------------------

def _entry(row: dict) -> list[str]:
    if "note" in row:
        return [f"- {row['id']}: {row['note']}"]
    marks = [row["what"], f"from {row['from']}", row["at"][:16].replace("T", " "), f"`{row['id']}`"]
    return [f"- {row['says']} *({', '.join(marks)})*", *([f"  - Before: {row['before']}"] if "before" in row else []), *([f"  - Applies: {row['applies']}"] if "applies" in row else []),
            *([f"  - Rests on: {', '.join(f'`{key}`' for key in row['rests_on'])}"] if row["rests_on"] else []), *([f"  - Heard in: {', '.join(row['conversations'])}"] if row["conversations"] else []),
            *([f"  - In: {row['in_file']}"] if "in_file" in row else [])]


def written_part(data: dict) -> str:
    """One file of the log as Markdown."""
    held = data["developments"]
    return "\n".join([f"# What came of Abigail's work, {held[0]['n']} to {held[-1]['n']}", "", f"From the mind “{data['from']['mind']}”. {data['how_to_read']}", "",
                      *(line for row in held for line in _entry(row)), "", "This file is complete." if data["complete"] else "More is added to this file as it comes."]) + "\n"


def written_look(data: dict) -> str:
    """The look as Markdown."""
    counted = data["developments"]
    lines = [f"# What has changed in the mind “{data['from']['mind']}”", "", f"The last {data['days']} days, until {data['until'][:16].replace('T', ' ')} UTC. {counted['in_these_days']} developments, of {counted['in_all']} that stand in this log.", "", data["how_to_read"]]
    first = data["begin_with"]
    if first:
        lines += ["", "## Begin with this", "", *([f"- To know: {first['finding']} *({first['told_in']})*"] if "finding" in first else []), *([f"- To settle: {first['question']} *({first['asked_in']})*"] if "question" in first else [])]
    if data["told"]:
        lines += ["", "## What Abigail told because it matters", ""]
        for row in data["told"]:
            lines += [f"- {row['finding']} *({row['found_on']}; in full in {', '.join(row['told_in'])})*", f"  - Why: {row['why_now']}", f"  - It rests on: {', '.join(f'`{key}`' for key in row['rests_on'])}", *([f"  - {row['since']}"] if "since" in row else [])]
    for part, title in (("not_fitting", "What does not fit together"), ("asked", "What is open"), ("put_otherwise", "What was put otherwise"), ("decided", "What was decided"), ("understood", "What was newly understood")):
        seen = data[part]
        if seen["in_all"]:
            lines += ["", f"## {title}", "", *(line for row in seen["shown"] for line in _entry(row))]
            if seen["in_all"] > len(seen["shown"]):
                lines += ["", f"{len(seen['shown'])} of {seen['in_all']} from these days" + (" are shown, those that are still open first" if part in ("not_fitting", "asked") else " are shown") + ". The others stand in the files of this log."]
    if data["by_conversation"]:
        lines += ["", "## Where to find the rest", "", *(f"- {row['title']}" + (f" (`{row['conversation']}`)" if row["conversation"] else "") + f": {row['developments']}, in {FOLDER}-{row['files']}" for row in data["by_conversation"])]
        if data.get("more_conversations"):
            lines.append(f"- {data['more_conversations']} more conversations. index.json names the files of each.")
    if data["no_longer"]:
        lines += ["", "## Do not rely on these any more", "", ", ".join(f"`{key}`" for key in data["no_longer"])]
    return "\n".join([*lines, "", f"To say something about one of these, write a conversation file as {exchange.GUIDE} says, and put its `id` in `refs`."]) + "\n"


# --- since somebody was last here ----------------------------------------------------------------------------

def since(mind, participant: str, *, now: float | None = None) -> dict:
    """What has changed since this person's last conversation that was taken in, and older changes that bear on their conversations and that the usual look would hide."""
    from . import worker

    person, why = digest.person(digest.people(mind, humans=True), participant)
    if person is None:
        return {"identified": False, "why": why}
    last = max((row["processed_at"] for row in person["conversations"] if row.get("processed_at")), default=None)
    now, days, theirs = time.time() if now is None else now, worker.settings(mind)["digest_days"], {row["key"] for row in person["conversations"]}
    edge, after, older = digest._iso(now - days * digest.DAY), [], []
    for item in digest.developments(mind, everything=True, now=now)["developments"]:
        if last is None or item["at"] > last:
            after.append(item)
        elif item["at"] <= edge and any(place["key"] in theirs for place in item["conversations"]) and (item["bearing"] or item["challenge"] or item.get("told") or item["what"] in ("revised", "dissonance", "decision", "question")):
            older.append(item)
    return {"identified": True, "who": {name: person[name] for name in ("platform", "id", "name")}, "last_interaction": last, "usual_days": days, "since": after, "older_pertinent": older, "developments_from": "the mind's records",
            "coverage": f"Changes since the last conversation that was taken in are listed, and so are changes older than the usual {days} days that bear on this person's conversations. What is not listed is still kept. "
                        "An expectation of what someone may yet say is not listed: it is not evidence."}


def written_since(found: dict, limit: int | None = digest.SHOWN) -> str:
    """The same, for a person."""
    if not found.get("identified"):
        return found["why"]
    who = found["who"]
    lines = [f"Since {who['name']} ({who['id']}, {who['platform']}) was last taken in" + (f" at {found['last_interaction']}." if found["last_interaction"] else ", which has not happened yet.")]
    for name, title in (("since", "Changes since then"), ("older_pertinent", "Older changes that bear on those conversations")):
        shown, left = digest.leading(found[name], limit)
        lines += [title + (":" if shown else ": none."), *(f"  {digest.line(row)}" for row in shown), *([f"  {left} more are not shown. --limit none shows all."] if left else [])]
    return "\n".join([*lines, found["coverage"]])


def meanwhile(mind, name: str, key: str, bounds: Bounds, said: set[str]) -> dict:
    """What an answer says of the rest: how much changed since the person who speaks in this conversation was last here, what of it bears on this, and where it stands. Only what stands in that folder counts."""
    held, rows = _placed(mind, name)
    if not held or not rows:
        return {}
    this = next(row for row in exchange.conversations(mind) if row["key"] == key)
    last = max((row["processed_at"] for person in digest.people(mind, humans=True) if key in {row["key"] for row in person["conversations"]}
                for row in person["conversations"] if row["key"] != key and row.get("processed_at") and row["processed_at"] < (this["imported_at"] or "")), default=None)
    came = set(exchange.drawn(mind, key))
    others = [row for row in rows if last and row["at"] > last and not row["gone"] and row["what"] != "withdrawn" and row["key"] not in said | came]
    if not others:
        return {}
    items = digest.developments_of(mind, list(dict.fromkeys(row["key"] for row in others)))
    wanted = {row["id"]: row for row in others}
    near = [item for item in items if item["id"] in wanted and _may(item, bounds) and "put_otherwise_since" not in item and ({row["key"] for row in item["relations"]} | set(item["grounds"])) & came]
    return {"since": last, "developments": len(others), "where": f"{FOLDER}/{LOOKS}.md",
            "bearing_on_this": [{"id": item["id"], "says": item["statement"], "in_file": _file(wanted[item["id"]]["part"])} for item in digest.leading(near, 5)[0]], "bearing_in_all": len(near)}


# --- four facts about one development ------------------------------------------------------------------------------

def states(mind, development: str) -> dict:
    """Whether it was written, is there, was looked at and was taken up. None of these is concluded from another."""
    key, _, number = development.partition("@")
    items = {item["revision"]: item for item in digest.developments_of(mind, [key])}
    item = items.get(int(number) if number.isdigit() else max(items, default=0))
    if item is None:
        return {"id": development, "known": False, "why": "No development of this mind has that id."}
    written, there = [], []
    for name in exchange.endpoints(mind):
        row = next((row for row in _placed(mind, name)[1] if row["id"] == item["id"] and not row["gone"]), None)
        if row is None:
            continue
        written.append({"exchange": name, "file": _file(row["part"]) + ".md", "n": row["n"]})
        try:
            held = read_json(exchange.reach(mind, name) / exchange.OUTBOX / FOLDER / (_file(row["part"]) + ".json"))
            there += [name] if any(one["id"] == item["id"] for one in held["developments"]) else []
        except (exchange.Unavailable, OSError, ValueError, KeyError, TypeError):
            continue
    return {"id": item["id"], "known": True, "published": bool(written), "in": written, "delivered": there, "inspected": _inspected(mind, item), "integrated": _integrated(mind, item),
            "note": "Being written into a folder is not the same as somebody looking at it, and looking at it is not the same as it being taken up. Whether a service has carried the folder elsewhere is not known here."}


def _inspected(mind, item: dict) -> list[dict]:
    """Conversations that name this development, or that answer a file it was told in, and that it did not come from."""
    from . import briefing

    origins = {place["key"]: place["revision"] for place in item["conversations"]}
    told = {one["briefing"] for row in findings._all(mind) if item["key"] in row["memories"] and row.get("stood", {}).get(item["key"], item["revision"]) == item["revision"] for one in row["told"]} & {row["id"] for row in briefing.sent(mind)}
    found = []
    for row in exchange.conversations(mind):
        body = exchange.loaded(mind, row["key"])
        by_name = {item["id"], item["key"]} & {ref for part in body["contributions"] for ref in part.get("refs") or []}
        answering = told & {one["exchange"] for one in body["relations"]}
        if (by_name or answering) and origins.get(row["key"]) != row["revision"]:
            found.append({"conversation": row["id"], "key": row["key"], "revision": row["revision"], "by": "it names it" if by_name else "it answers what told of it",
                          "participants": [{name: person.get(name) for name in ("id", "name")} for person in body["participants"] if person["role"] == "human"]})
    return found


def _integrated(mind, item: dict) -> list[dict]:
    """Later understanding that answers, refines or contradicts it. That something rests on it, or that it was received, does not count."""
    from .attention import read

    with mind.open()[1].store.indexed() as index:
        leaning = index.leaning_on(item["key"])
    found = []
    for row in read(mind, leaning):
        links = [one["relation"] for one in digest._relations(row["relates"]) if one["key"] == item["key"] and one["relation"] in ("answers", "refines", "contradicts")]
        if links and row["key"] != item["key"] and row["retained_at"] > item["at"]:
            found.append({"key": row["key"], "revision": row["revision"], "by": links, "statement": row["statement"][:200]})
    return found


# --- what rests on what ------------------------------------------------------------------------------------------------

def relying(mind, key: str) -> list[dict]:
    """What rests on how a memory was put before, and was not put anew since. A link other than a ground or a dependency is not taken for one."""
    from .attention import read
    from .interactive import ADMIN
    from .retention import UNDERSTANDING, _body, _latest, _record_key

    tz, engine = mind.open()
    latest = _latest(tz, engine, ADMIN, UNDERSTANDING, "source", _record_key(key))
    if latest is None or latest.revision < 2:
        return []
    bodies = [_body(engine, ADMIN, tz.Ref("source", latest.key, number)) for number in range(1, latest.revision + 1)]
    moved = next((number for number in range(len(bodies), 1, -1) if bodies[number - 1]["statement"] != bodies[number - 2]["statement"] or bodies[number - 1].get("withdrawn") and not bodies[number - 2].get("withdrawn")), None)
    if moved is None:
        return []
    with engine.store.indexed() as index:
        leaning = index.leaning_on(key)
    gone, found = bool(bodies[-1].get("withdrawn")), []
    for row in read(mind, leaning):
        rested = [ref[2] for ref in [*row["grounds"], *(ref for relation, ref in row["relates"] if relation == "depends_on")] if ref[1] == key]
        if row["key"] != key and rested and max(rested) < moved and row["retained_at"] <= bodies[moved - 1]["retained_at"]:
            found.append({"key": row["key"], "statement": row["statement"], "attribution": row["attribution"], "revised": key, "revision": moved, "withdrawn": gone, "evidence": False,
                          "because": f"{key} was {'withdrawn' if gone else f'put otherwise in revision {moved}'}, so what rests on it is to be looked at again."})
    return found


def to_look_at_again(mind) -> list[dict]:
    """Everything that rests on how something was put before, unless what follows from the change was already worked on. It is read from the records, and is no evidence."""
    from .cognition import Cognition, _root

    with mind.open()[1].store.indexed() as index:
        moved = index.moved()
    worked_on = {name for row in Cognition(mind).listing() for name in row["about"]} if _root(mind) else set()
    return [row for key, revision, _ in moved if f"{key}@{revision}" not in worked_on for row in relying(mind, key) if not any(name.partition("@")[0] == row["key"] for name in worked_on)]


def connections(mind, key: str) -> dict:
    """What a memory rests on, and what else it is connected with. A shared conversation, or a link other than a dependency, is not turned into one by being found here."""
    from .attention import read

    rows = read(mind, [key])
    if not rows:
        return {"key": key, "dependencies": [], "unexpected": {"linked": [], "alongside": [], "resting_on_this": []}, "note": "No such memory is current."}
    links = digest._relations(rows[0]["relates"])
    dependencies = list(dict.fromkeys([*digest._grounds(rows[0]["grounds"]), *(one["key"] for one in links if one["relation"] == "depends_on")]))
    with mind.open()[1].store.indexed() as index:
        resting = [other for other in index.leaning_on(key) if other not in dependencies and other != key]
    known = {row["key"] for row in exchange.conversations(mind)}
    alongside = dict.fromkeys(other for place in rows[0].get("heard_in") or [] if place["key"] in known for other in exchange.drawn(mind, place["key"]) if other not in dependencies and other != key)
    return {"key": key, "dependencies": dependencies, "unexpected": {"linked": [one for one in links if one["key"] not in dependencies and one["key"] != key], "alongside": list(alongside), "resting_on_this": resting},
            "note": "What is unexpected here is not a dependency. A shared subject is not one either. What was only anticipated is not evidence."}


# --- for Abigail ---------------------------------------------------------------------------------------------------------

def look_back(mind, days: int | None = None, since_person: str | None = None, about: str | None = None, beyond: bool = False, limit: int = 30) -> dict:
    """One look at what came of the work: lately, since somebody was last here, or the whole course of one understanding."""
    from . import refs

    limit = max(1, limit)

    def few(rows):
        first, left = digest.leading(rows, limit)
        return {"shown": [digest.line(row) for row in first], **({"not_shown": f"{left} more."} if left else {})}

    if about:
        named = refs.mine(mind, about, "memory") if refs.written(about) else None
        key = (named.id if named else about).partition("@")[0]
        course = digest.developments_of(mind, [key])
        if not course:
            raise ValueError(f"No development has the key {about[:80]!r}.")
        return {"about": key, "course": [{"at": item["at"], "development": digest.line(item)} for item in course], "became": {name: value for name, value in states(mind, course[-1]["id"]).items() if name not in ("id", "known")},
                "connections": connections(mind, key), "rests_on_how_it_was_put_before": [{name: row[name] for name in ("key", "statement", "because")} for row in relying(mind, key)]}
    if since_person:
        found = since(mind, since_person)
        return found if not found["identified"] else {**{name: found[name] for name in ("who", "last_interaction", "coverage")}, "since": few(found["since"]), "older_pertinent": few(found["older_pertinent"])}
    found = digest.activity(mind, days=days, beyond=beyond)
    return {**{name: found[name] for name in ("days", "from", "until", "note", "sessions")}, "conversations": len(found["conversations"] or []), "came_of": few(found["came_of"] or [])}


GUIDANCE = (" When somebody comes back after a while, work_digest says what came of your work since they were last here. Begin with what bears on what they are doing, and with one thing at a time.")


def tools(capability, mind) -> tuple[list, dict]:
    """The tool with which any session sees what came of the work of the others."""
    text = {"type": "string"}
    declared = [capability(
        "work_digest", "What came of your work, from the record and without a model: in the last days, since a person was last here, or the whole course of one understanding, with what rests on it and where it was told.", input_schema={
            "type": "object", "required": [], "additionalProperties": False, "properties": {
                "days": {"type": "integer", "description": "How many days back. Usually 7"}, "beyond": {"type": "boolean", "description": "Look further back than twelve weeks"},
                "since_person": {**text, "description": "What changed since this person was last here, by name"}, "about": {**text, "description": "The key of one memory"},
                "limit": {"type": "integer", "description": "How many are written out. Usually 30"}}})]

    def call(**arguments):
        try:
            return look_back(mind, **arguments)
        except (ValueError, TypeError) as error:
            return {"status": "refused", "reason": str(error)[:400]}

    return declared, {"abigail.work_digest": call}
