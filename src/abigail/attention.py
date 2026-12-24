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


def records(mind) -> list[dict]:
    """Every current retained record that has not been withdrawn, read in batches so that a large mind is not reread for each one."""
    from .interactive import ADMIN
    from .retention import UNDERSTANDING, _record_refs

    tz, engine = mind.open()
    refs, found = list(_record_refs(engine, ADMIN, UNDERSTANDING)), []
    for start in range(0, len(refs), 32):
        batch = refs[start:start + 32]
        try:
            texts = [item["text"] for item in engine.read_exact(ADMIN, *batch, scopes=(UNDERSTANDING,))]
        except (tz.Bounds, tz.Unavailable):
            texts = [engine.read(ADMIN, ref)["text"] for ref in batch]
        found += [{"key": ref.key.removesuffix("-record"), "revision": ref.revision, **json.loads(text)}
                  for ref, text in zip(batch, texts, strict=True)]
    return [row for row in found if not row.get("withdrawn")]


def attend(held: list[dict], message: str, speaker: str | None) -> list[tuple[dict, str]]:
    """The records that may bear on a message, each with the reason it came to mind."""
    said = {row["key"]: words(row["statement"] + " " + (row.get("context") or "")) for row in held}
    foreseen = {row["key"]: words(row.get("useful_when") or "") for row in held}
    asked, by_key = words(message), {row["key"]: row for row in held}
    spread = {word: sum(word in said[key] or word in foreseen[key] for key in by_key) for word in asked}

    def weight(shared):
        return sum(math.log(1 + len(held) / spread[word]) for word in shared)

    chosen: dict[str, str] = {}
    matched = sorted(by_key, key=lambda key: (-weight(asked & (said[key] | foreseen[key])), by_key[key]["retained_at"]))
    for key in matched[:5]:
        if asked & said[key]:
            chosen[key] = "shares words with this message"
        elif asked & foreseen[key]:
            chosen[key] = "kept for a situation like this"
    for key in list(chosen)[:3]:
        for _, (_, other, _) in by_key[key].get("relates", []):
            if other in by_key:
                chosen.setdefault(other, "tied to one above")
    recent = sorted(held, key=lambda row: row["retained_at"], reverse=True)
    sessions = {row["session"] for row in held if row["attribution"] == speaker and speaker}
    lately = [row for row in recent if row["session"] in sessions] if speaker else recent
    for row in lately[:4]:
        chosen.setdefault(row["key"], f"lately, with {speaker}" if speaker else "lately")
    for row in recent[:2]:
        chosen.setdefault(row["key"], "lately")
    return [(by_key[key], reason) for key, reason in chosen.items()]


def _line(row: dict, reason: str) -> str:
    who = "Abigail's own" if row["attribution"] == "self" else f"said by {row['attribution'] or 'someone unnamed'}"
    line = f"- {row['key']}@{row['revision']} [{row['kind']}, {who}, {row['retained_at'][:10]}; {reason}] {row['statement']}"
    for name, label in (("context", "Applies"), ("useful_when", "Useful when")):
        if row.get(name):
            line += f" {label}: {row[name]}"
    return line


def brief(mind, message: str, speaker: str | None, shown=()) -> str:
    """A short list to go with a message, leaving out records that are already shown as exact evidence."""
    held = records(mind)
    if not held:
        return "Memory holds nothing yet, so there is nothing to recall."
    lines, room = [], ROOM
    for row, reason in attend(held, message, speaker):
        if row["key"] in shown or len(lines) == SHOWN:
            continue
        line = _line(row, reason)
        if len(line) > room:
            continue
        room -= len(line)
        lines.append(line)
    left = len(held) - len(lines) - len(set(shown) & {row["key"] for row in held})
    scope = "That is all that memory holds, so recall would find nothing more." if left <= 0 else (
        f"Memory holds {left} more. Use recall only if you need something that is not here.")
    return ("Also in memory. Each is evidence of what was said or thought then, not established truth. "
            "Use one only where it bears on this message.\n" + "\n".join(lines) + "\n" if lines else "") + scope
