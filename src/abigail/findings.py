"""What Abigail tells of her own accord, to whom, and when.

Most of what she finds by herself is kept, and is there when its subject comes up again. It is told unasked only when it changes what somebody
does or relies on: it puts right something that was told, answers what was asked, bears on a decision that is being made, or leaves one point
that only they can settle. That is a judgement, and she makes it in the session in which she found it.

It goes to the conversation in which it will be used, and not to the one that its oldest ground came from: where it was asked, or where the
mistaken thing was told, or else the latest one about it in which a person speaks. It is told in full once. Whatever she keeps for later is
brought by the answer to the next conversation about the same. Nothing is told anywhere that rests on something which may not go there.

A finding is no second record of what is understood. It says of memories, each as it was worded then, to whom they matter and why, and what is
told is told of them. When one of them has been put otherwise or withdrawn since, the finding is not told any more: what is understood now is
what counts, and Abigail can say anew whether that is worth telling.
"""

from __future__ import annotations

import hashlib
import json

from . import exchange, exchange_format, refs, retention, tasks
from .files import exclusive_lock

SCOPE = "order"
WHY = {"corrects": "It puts right something that was told.", "answers": "It answers what somebody asked.", "decision": "It bears on a decision that is being made.",
       "needs them": "It leaves one point that only they can settle.", "later": "It was kept until this came up again."}
MATTERS, EVERYTHING, NOTHING = "what matters", "everything", "nothing"
MOST = 6  # findings brought by one answer


def _all(mind) -> list[dict]:
    from .interactive import ADMIN

    tz, engine = mind.open()
    with engine.store.indexed() as index:
        keys = [key for key in index.keys("source", SCOPE) if key.startswith("finding-")]
    return [{"id": key, **json.loads(engine.read(ADMIN, retention._latest(tz, engine, ADMIN, SCOPE, "source", key))["text"])} for key in keys]


def _save(mind, key: str, data: dict) -> None:
    from .interactive import ADMIN

    tz, engine = mind.open()
    with engine.edit(ADMIN, engine.revision(ADMIN, SCOPE)) as change:
        change.source(key, SCOPE, json.dumps(data, ensure_ascii=False, sort_keys=True), prior=retention._latest(tz, engine, ADMIN, SCOPE, "source", key))


def stands(mind, row: dict) -> bool:
    """Whether everything that a finding is told of still says what it said then."""
    from .attention import read
    from .interactive import ADMIN

    now = {one["key"]: one for one in read(mind, row["memories"])}
    if set(now) != set(row["memories"]):
        return False
    tz, engine = mind.open()
    return all(now[key]["revision"] == then or now[key]["statement"] == retention._body(engine, ADMIN, tz.Ref("source", retention._record_key(key), then))["statement"]
               for key, then in (row.get("stood") or {}).items())


def tellings(mind) -> dict[str, list[dict]]:
    """What was to be told of each memory, by the exact revision it was told of: why, and in which files it was told. None are named if it is still kept."""
    rows = _all(mind)
    if not rows:
        return {}
    from . import briefing

    files, found = {row["id"]: row["file"] + ".md" for row in briefing.sent(mind)}, {}
    for row in rows:
        for key in row["memories"]:
            name = f"{key}@{row['stood'][key]}" if key in row.get("stood", {}) else key
            found.setdefault(name, []).append({"finding": row["id"], "why": WHY[row["why"]], "in": [files.get(one["briefing"], one["briefing"]) for one in row["told"]]})
    return found


# --- where it belongs --------------------------------------------------------------------------------

def speaks(mind, key: str) -> bool:
    """Whether a person speaks in a conversation, and not only assistants or a file that was sent."""
    held = exchange.loaded(mind, key)
    people = {one["id"] for one in held["participants"] if one["role"] == "human"}
    return any(one["by"] in people for one in held["contributions"])


def place(mind, *, task: str | None = None, memories=(), why: str | None = None) -> str | None:
    """The conversation in which something will be used. None if there is none that it bears on."""
    from . import briefing
    from .attention import read

    rows = [row for row in exchange.conversations(mind) if row["status"] == "processed" and row["exchange"] in exchange.endpoints(mind)]  # newest first
    here, held = {row["key"] for row in rows}, read(mind, list(memories))
    behind = {ref[1] for row in held for ref in [*(ref for _, ref in row["relates"]), *row["grounds"]]}
    mistaken = {ref[1] for row in held for relation, ref in row["relates"] if relation in ("contradicts", "refines")}
    if why == "corrects" and (told := next((row["answers"] for row in briefing.sent(mind) if row.get("answers") in here and mistaken & set(row["memories"])), None)):
        return told
    if task:
        work = tasks.open_tasks(mind)
        touched = [row["key"] for row in rows if task in exchange.worked(mind, row["key"])]
        if work.held["tasks"][task]["basis"] == "stated" and touched and speaks(mind, touched[-1]):
            return touched[-1]  # it was asked there
        near = {ref.id for ref in (refs.mine(mind, text, "memory") for text in [*work.cited(task), *work.arose_from(task)]) if ref}
    else:
        touched, near = [], set(memories) | behind
    # What it rests on says what it is about. That it was only mentioned, as in a review of all tasks, says less.
    about = [row["key"] for row in rows if near & set(exchange.drawn(mind, row["key"]))]
    return next((key for keys in (about, touched) for key in keys if speaks(mind, key)), next(iter([*about, *touched]), None))


# --- what she says --------------------------------------------------------------------------------------

def keep(mind, turn: str, finding: str, why: str, question: str, changes: str, how_sure: str, evidence: list, not_checked: str | None = None, asks: str | None = None, conversation: str | None = None) -> dict:
    """Keep what is to be told, and say where it would go. It is sent when the session has ended."""
    from .bounds import EXCHANGED, Bounds
    from .worker import settings

    if why not in WHY:
        raise ValueError("why is one of: " + ", ".join(WHY))
    if why == "needs them" and not asks:
        raise ValueError("Say in asks what only they can settle, as one precise point.")
    data = {"finding": tasks._text(finding, "finding"), "why": why, "question": tasks._text(question, "question"), "changes": tasks._text(changes, "changes"), "how_sure": tasks._text(how_sure, "how_sure"),
            **{name: tasks._text(text, name) for name, text in (("not_checked", not_checked), ("asks", asks)) if text}}
    keys = list(dict.fromkeys(str(text).split("@")[0].rsplit("/", 1)[-1] for text in evidence or []))
    with exclusive_lock(mind.home / "authority.lock"):
        if mind.paused.exists():
            raise ValueError("This mind is paused.")
        visible = retention._visible_turn(mind, turn)
        if visible is None:
            raise ValueError("Use the current turn reference from the trusted prompt hook.")
        with mind.open()[1].store.indexed() as index:
            held = index.held(keys)
        if not keys or set(held) != set(keys):
            raise ValueError("Name in evidence the memories that hold this finding. Retain it first, with its grounds.")
        task = next((part for part in str(visible["turn"]).split(":") if part.startswith("task-")), None) if "exchange" in visible else visible.get("task")
        where = exchange.named(mind, conversation) if conversation else place(mind, task=task, memories=keys, why=why)
        name = "finding-" + hashlib.sha256(json.dumps([data["finding"], sorted(keys)]).encode()).hexdigest()[:16]
        if any(row["id"] == name for row in _all(mind)):
            return {"status": "kept already", "finding": name}
        _save(mind, name, {**data, "memories": keys, "stood": held, "conversation": where, "run": visible.get("run"), "at": exchange._now(), "told": []})
    if where is None:
        return {"status": "kept", "finding": name, "note": "No conversation is about this. It is brought by the answer to the next one that is."}
    chosen, row = settings(mind), next(row for row in exchange.conversations(mind) if row["key"] == where)
    look = Bounds(mind, chosen["never"], row["exchange"] if chosen["returns"] == EXCHANGED else None)
    if holding := [key for key in keys if look.stays(key)]:
        return {"status": "kept", "finding": name, "note": f"It cannot be told in “{row['title'] or row['id']}”, since {', '.join(holding)} rests on something that may not go there. If it can be said without that, "
                "retain it as a memory of its own that names no such ground, and give that as evidence."}
    return {"status": "kept", "finding": name, "goes_to": row["title"] or row["id"], "when": "the next time that this comes up there or in another conversation" if why == "later" else "when this session has ended"}


def of_run(mind, run: str) -> list[dict]:
    """What a session asked to have told now."""
    return [row for row in _all(mind) if row["run"] == run and row["why"] != "later" and not row["told"] and row["conversation"] and stands(mind, row)]


def about(mind, key: str, came: list[dict]) -> tuple[list[dict], list[dict]]:
    """Findings that an answer to one conversation should bring: those not told yet, and corrections that were told in another."""
    if not (rows := _all(mind)):
        return [], []
    named = {relation["exchange"] for relation in exchange.loaded(mind, key)["relations"]}
    follows = {exchange_format.key(name) for name in named} | {row["answers"] for name in named if (row := exchange._kept(*mind.open(), name) if retention.KEY.fullmatch(name) else None) and row.get("answers")}
    near = {row["key"] for row in came} | {ref[1] for row in came for ref in [*(ref for _, ref in row["relates"]), *row["grounds"]]}
    bearing = [row for row in rows if (row["conversation"] in {key, *follows} or near & set(row["memories"])) and stands(mind, row)]
    return [row for row in bearing if not row["told"]][:MOST], [row for row in bearing if row["why"] == "corrects" and row["told"] and key not in {one["conversation"] for one in row["told"]}][:MOST]


def shown(rows: list[dict], elsewhere: list[dict], bounds) -> list[dict]:
    """How findings stand in what is sent. One that rests on something which may not go there is left out."""
    may = [row for row in rows if not any(bounds.stays(key) for key in row["memories"]) and not any(bounds._repeats(row[name]) for name in ("finding", "question", "changes") if row.get(name))]
    also = [row for row in elsewhere if not any(bounds.stays(key) for key in row["memories"])]
    return [{"id": row["id"], "finding": row["finding"], "why_now": WHY[row["why"]], **{name: row[name] for name in ("question", "changes", "how_sure", "not_checked", "asks") if name in row}, "found_on": row["at"][:10], "rests_on": [f"{key}@{row['stood'][key]}" if key in row.get("stood", {}) else key for key in row["memories"]],
             "whose": "Abigail’s own work. Nobody else has agreed to it."} for row in may] + [
        {"id": row["id"], "finding": row["finding"], "told_in_full_in": row["told"][0]["briefing"]} for row in also]


def were_told(mind, rows: list[dict], briefing: str, key: str) -> None:
    """Note where findings were told. The caller holds the lock of the mind."""
    held = {row["id"]: row for row in _all(mind)}
    for row in rows:
        kept = held[row["id"]]
        _save(mind, row["id"], {name: value for name, value in kept.items() if name != "id"} | {"told": [*kept["told"], {"briefing": briefing, "conversation": key, "at": exchange._now()}]})


GUIDANCE = (" What you find is kept in this mind, and is told to nobody unless you say so with work_tell. Do that only if it puts right something that was told, answers what somebody asked, bears on a decision that they are making, or leaves one point "
            "that only they can settle. That it was much work, or confirms what they hold, is not enough. If they should hear it only when the subject comes up again, give why 'later'. Name in grounds every earlier memory that a finding rests on: what may be "
            "told, and where, is decided by that, and what names no grounds stays here.")


def tools(capability, mind) -> tuple[list, dict]:
    """The tool with which a session that nobody watches has something told. With a person there, she says it to them."""
    text = {"type": "string"}
    declared = [capability(
        "work_tell", "Have a finding told where it will be used, after this session. Retain it first, and name it in evidence. Without conversation it goes where it was asked, or to the latest conversation about it.", input_schema={
            "type": "object", "additionalProperties": False, "required": ["turn", "finding", "why", "question", "changes", "how_sure", "evidence"], "properties": {
                "turn": text, "finding": {**text, "description": "In a sentence or two, for somebody who was not there"}, "why": {**text, "enum": list(WHY), "description": "; ".join(f"{name}: {said}" for name, said in WHY.items())},
                "question": {**text, "description": "The question that it answers, and why it comes now"}, "changes": {**text, "description": "What it changes in what was said or relied on before"},
                "how_sure": text, "not_checked": {**text, "description": "What you did not check"}, "asks": {**text, "description": "What you ask of them, if anything"},
                "evidence": {"type": "array", "items": text, "description": "Keys of the memories that hold it"}, "conversation": {**text, "description": "Another conversation than the usual one, by its key"}}})]

    def call(**arguments):
        try:
            return keep(mind, **arguments)
        except (ValueError, TypeError) as error:
            return {"status": "refused", "reason": str(error)[:400]}

    return declared, {"abigail.work_tell": call}
