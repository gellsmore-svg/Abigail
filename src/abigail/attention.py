"""What in memory may bear on what was just said.

Pertinence here is relational. A record comes to mind because it shares telling words with the message, because
someone foresaw this kind of situation when it was kept, because it is tied to a record that came to mind, or because
this person was talking about it lately. The reason is shown beside each record. The model still judges what matters.
"""

from __future__ import annotations

import json
import math
import re

COMMON = frozenset("""about after again also and any anything are because been before but can could did does doing done for from
get give good had has have help her here him his how into its just know last like made make many may more most much must need new
not now off one only other our out over please said same say says she should some something than that the their them then there
these they thing this those time too two use very want was way week were what when where which while who why will with would you
your""".split())
SHOWN = 8  # records, at most, beside the exact evidence
ROOM = 2400  # characters


def words(text: str) -> set[str]:
    """Telling words, cut short so that plain endings do not hide a match."""
    found = set()
    for word in re.findall(r"[^\W_]{3,}", text.casefold()):
        if word not in COMMON:
            for ending in ("ing", "ies", "ed", "es", "s"):
                if word.endswith(ending) and len(word) - len(ending) >= 3:
                    word = word[:-len(ending)]
                    break
            found.add(word[:7].rstrip("e"))
    return found


def read(mind, keys) -> list[dict]:
    """These memories as they now stand, in the order asked for. Withdrawn ones are left out."""
    from .interactive import ADMIN
    from .retention import _record_key

    tz, engine = mind.open()
    found = []
    with engine.store.indexed() as index:
        for key, revision in index.held(keys).items():
            record = json.loads(engine.read(ADMIN, tz.Ref("source", _record_key(key), revision))["text"])
            found.append({"key": key, "revision": revision, **record})
    return found


def lately(mind, limit: int) -> list[dict]:
    """The newest memories, newest first."""
    _, engine = mind.open()
    with engine.store.indexed() as index:
        return read(mind, index.lately(limit))


def attend(mind, message: str, speaker: str | None) -> list[tuple[dict, str]]:
    """The memories that may bear on a message, each with the reason it came to mind."""
    asked = words(message)
    _, engine = mind.open()
    with engine.store.indexed() as index:
        held = index.memories()
        spread, rows = index.telling(asked)
        weights: dict[str, float] = {}
        said = set()
        for word, key, foreseen in rows:
            weights[key] = weights.get(key, 0) + math.log(1 + held / spread[word])
            if not foreseen:
                said.add(key)
        chosen = {key: "shares words with this message" if key in said else "kept for a situation like this"
                  for key in sorted(weights, key=lambda key: (-weights[key], key))[:5]}
        for row in read(mind, list(chosen)[:3]):
            for _, (_, other, _) in row.get("relates", []):
                chosen.setdefault(other, "tied to one above")
        for key in index.lately(4, speaker) if speaker else index.lately(4):
            chosen.setdefault(key, f"lately, with {speaker}" if speaker else "lately")
        for key in index.lately(2):
            chosen.setdefault(key, "lately")
        return [(row, chosen[row["key"]]) for row in read(mind, chosen)]


def _line(row: dict, reason: str) -> str:
    who = "Abigail's own" if row["attribution"] == "self" else f"said by {row['attribution'] or 'someone unnamed'}"
    line = f"- {row['key']}@{row['revision']} [{row['kind']}, {who}, {row['retained_at'][:10]}; {reason}] {row['statement']}"
    for name, label in (("context", "Applies"), ("useful_when", "Useful when")):
        if row.get(name):
            line += f" {label}: {row[name]}"
    return line


def brief(mind, message: str, speaker: str | None, shown=()) -> str:
    """A short list to go with a message, leaving out records that are already shown as exact evidence."""
    _, engine = mind.open()
    with engine.store.indexed() as index:
        held, seen = index.memories(), len(index.held(shown))
    if not held:
        return "Memory holds nothing yet, so there is nothing to recall."
    lines, room = [], ROOM
    for row, reason in attend(mind, message, speaker):
        if row["key"] in shown or len(lines) == SHOWN:
            continue
        line = _line(row, reason)
        if len(line) > room:
            continue
        room -= len(line)
        lines.append(line)
    left = held - len(lines) - seen
    scope = "That is all that memory holds, so recall would find nothing more." if left <= 0 else (
        f"Memory holds {left} more. Use recall only if you need something that is not here.")
    return ("Also in memory. Each is evidence of what was said or thought then, not established truth. "
            "Use one only where it bears on this message.\n" + "\n".join(lines) + "\n" if lines else "") + scope
