"""What Abigail expects from somebody else, and what waits for it.

She may know that something will come from outside: a measurement, a decision, what another assistant is looking up. That is kept with whom it is
expected from, what would be enough, what rests on it, and when to look at it again. It is no evidence. That it was expected says nothing for a
claim, and that it has not come says nothing against one. Only what somebody then really said is evidence, and it is kept as a memory like
anything else that is heard. An expectation that was met names that memory, and no longer counts as met if the memory is withdrawn.

Nothing is held up by an expectation itself. A task waits because it was said to wait, and other work goes on. What an expectation does is to make
the conversation that may bring it known as one that other work cannot go on without, and to be looked at again when its time has passed.
"""

from __future__ import annotations

import hashlib
import json

from . import digest, exchange, tasks

EXPECTED, PART, CAME, LET_GO = "expected", "came in part", "came", "let go"
OUTCOMES = (CAME, PART, LET_GO)
OPEN = (EXPECTED, PART)


def _rows(mind) -> list[dict]:
    from .pool import Order

    return Order(mind)._rows("expects-") if mind.profile.is_file() else []


def is_evidence(row: dict) -> bool:
    """An expectation never is, whatever became of it. The memory that it was met with may be."""
    return False


def expect(mind, turn: str, what: str, of: str, question: str, enough_when: str, holds_up: list | None = None, about: list | None = None, look_again: str | None = None) -> dict:
    """Keep what is expected of somebody. Expecting the same of the same person again takes the place of the earlier one."""
    from .pool import Order

    order = Order(mind)
    if look_again:
        digest._stamp(look_again, 0)
    data = {"what": tasks._text(what, "what"), "of": tasks._text(of, "of"), "question": tasks._text(question, "question"), "enough_when": tasks._text(enough_when, "enough_when"),
            "holds_up": list(dict.fromkeys(order._named(name) for name in holds_up or [])), "about": order._evidence(about), "look_again": look_again, "met_with": {}, "stands": EXPECTED, "because": None}
    data["id"] = "expects-" + hashlib.sha256(json.dumps([data["of"].casefold(), data["what"].casefold()]).encode()).hexdigest()[:16]
    order._save(turn, data["id"], data)
    return {"status": "expected", "expected": data["id"], "note": "It is no evidence, and nothing is held up by it alone. A task that cannot go on without it waits only if you say so with task_change."}


def came(mind, turn: str, expected: str, outcome: str, because: str, evidence: list | None = None) -> dict:
    """Say what became of it: it came, came in part, or is no longer expected. What came is named by the memory that holds it."""
    from .pool import Order

    if outcome not in OUTCOMES:
        raise ValueError("outcome is one of: " + ", ".join(OUTCOMES))
    order = Order(mind)
    row = next((row for row in _rows(mind) if row["id"] == expected), None)
    if row is None:
        raise ValueError(f"{str(expected)[:80]!r} is nothing that is expected. work_find lists what is.")
    met = order._evidence(evidence)
    if outcome != LET_GO and not met:
        raise ValueError("Name in evidence the memory that holds what they said. Retain it first, in their words. That it was expected is no evidence.")
    order._save(turn, expected, {name: value for name, value in row.items() if name not in ("at", "by")} | {"stands": outcome, "met_with": {**row["met_with"], **met}, "because": tasks._text(because, "because")})
    return {"status": outcome, "expected": expected, "rested_on_it": row["holds_up"],
            "note": "Say with task_change and ready which of these can go on now." if outcome == CAME and row["holds_up"] else "What rested on it is as open as it was. That it did not come is no evidence against anything." if outcome == LET_GO else ""}


def standing(mind, row: dict, now: float) -> str:
    """How an expectation stands, from the record as it is now."""
    from .attention import read

    if row["stands"] in (CAME, PART) and len(read(mind, list(row["met_with"]))) < len(row["met_with"]):
        return EXPECTED  # what it was met with was withdrawn
    if row["stands"] in OPEN and row["look_again"] and digest._stamp(row["look_again"], now) <= now:
        return "to look at again"
    return row["stands"]


def listing(mind, now: float) -> list[dict]:
    """All that is still expected, each with how it stands. None of it is evidence."""
    rows = [{**{name: row[name] for name in ("id", "what", "of", "question", "enough_when", "holds_up", "look_again", "met_with", "at")}, "stands": standing(mind, row, now), "is_evidence": False} for row in _rows(mind)]
    return [row for row in rows if row["stands"] not in (CAME, LET_GO)]


def may_bring(mind, key: str, waiting: list[dict]) -> list[dict]:
    """What a conversation may bring of all that is expected: from somebody by that name who speaks in it, or because it names the expectation. Whether it does is judged when it is read."""
    if not waiting:
        return []
    held = exchange.loaded(mind, key)
    speaking = {one["by"] for one in held["contributions"]}
    names = {(one.get("name") or "").casefold() for one in held["participants"] if one["id"] in speaking} - {""}
    named = {ref.partition("@")[0] for one in held["contributions"] for ref in one.get("refs") or []}
    return [row for row in waiting if row["of"].casefold() in names or row["id"] in named]


def told_to(rows: list[dict]) -> str:
    """What the session that reads such a conversation is told."""
    if not rows:
        return ""
    lines = [f"- {row['id']}: {row['what'][:300]} From {row['of']}. Enough: {row['enough_when'][:200]}" for row in rows]
    return "\nSomething in it may be what you expected. If it is, retain what they said, and then say so with work_came. If it is not, leave that as it is.\n" + "\n".join(lines) + "\n"


GUIDANCE = (" When something that you need will come from somebody else, keep that with work_expect, and go on with what does not need it. An expectation is no evidence, and neither is it when nothing comes.")


def tools(capability, mind) -> tuple[list, dict]:
    text = {"type": "string"}
    several = {"type": "array", "items": text}

    def schema(required, **properties):
        return {"type": "object", "properties": properties, "required": required, "additionalProperties": False}

    declared = [
        capability("work_expect", "Keep what you expect from somebody else, what rests on it and when to look at it again. It is no evidence, and nothing is held up by it alone.", input_schema=schema(
            ["turn", "what", "of", "question", "enough_when"], turn=text, what={**text, "description": "What is to come"}, of={**text, "description": "From whom, by the name they have in conversations"},
            question={**text, "description": "What it would answer"}, enough_when={**text, "description": "What would be enough"}, holds_up={**several, "description": "Keys of tasks, undertakings or memories that rest on it"},
            about={**several, "description": "Keys of memories it is about"}, look_again={**text, "description": "When to look at it again if it has not come, as 2026-09-01"})),
        capability("work_came", "Say what became of something you expected. came, or came in part: name in evidence the memory that holds what they said. let go: say why it is not expected any more.", input_schema=schema(
            ["turn", "expected", "outcome", "because"], turn=text, expected={**text, "description": "Its key, as work_find gives it"}, outcome={**text, "enum": list(OUTCOMES)}, because=text, evidence=several)),
    ]

    def guarded(act):
        def call(**arguments):
            try:
                return act(mind, **arguments)
            except (ValueError, TypeError) as error:
                return {"status": "refused", "reason": str(error)[:400]}
        return call

    return declared, {"abigail.work_expect": guarded(expect), "abigail.work_came": guarded(came)}
