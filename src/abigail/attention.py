"""What in memory may bear on what was just said.

Pertinence here is relational. A record comes to mind because it shares telling words with the message, because
someone foresaw this kind of situation when it was kept, because it is tied to a record that came to mind, or because
this person was talking about it lately. The reason is shown beside each record. The model still judges what matters.

Work comes to mind in the same way, and also when it has changed and this person has not been told. Everything else
stays in the wider mind and is only counted. Nothing is given twice in one conversation unless it has changed.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
import time

from .files import read_json, remove

COMMON = frozenset("""about after again also and any anything are because been before but can could did does doing done for from
get give good had has have help her here him his how into its just know last like made make many may more most much must need new
not now off one only other our out over please said same say says she should some something than that the their them then there
these they thing this those time too two use very want was way week were what when where which while who why will with would you
your""".split())
SHOWN = 8  # records, at most, beside the exact evidence
ROOM = 2400  # characters
WORK = 4  # tasks, at most
KEEP = 14 * 86400  # seconds that a conversation's own list is kept
BEARS = ("shares words with this message", "kept for a situation like this")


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


def lately(mind, limit: int, kinds=()) -> list[dict]:
    """The newest memories, newest first."""
    _, engine = mind.open()
    with engine.store.indexed() as index:
        return read(mind, index.lately(limit, kinds=kinds))


def of_turn(mind, visible) -> list[dict]:
    """What was retained from the message being answered. A doubt raised beside it is not what anything rests on."""
    kept = [row for row in lately(mind, 12) if row["session"] == visible["session"] and row["turn"] == visible["turn"]]
    return [row for row in kept if row["kind"] != "question"] or kept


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


class Given:
    """What one conversation has been given, and what one person has been told, with the state it was in."""

    def __init__(self, mind, session: str | None, speaker: str | None):
        self.folder = mind.home / "given"
        self.session, self.speaker = self._path("s", session), self._path("p", speaker)
        self.here, self.told = self._read(self.session), self._read(self.speaker)

    def _path(self, sort, name):
        return self.folder / f"{sort}-{hashlib.sha256(name.encode()).hexdigest()[:24]}.json" if name else None

    @staticmethod
    def _read(path) -> dict:
        try:
            return read_json(path) if path else {}
        except (FileNotFoundError, ValueError):
            return {}

    def save(self):
        from .interactive import atomic

        self.folder.mkdir(mode=0o700, exist_ok=True)
        for path, held in ((self.session, self.here), (self.speaker, self.told)):
            if path:
                atomic(path, held)

    @staticmethod
    def forget(mind, session: str) -> None:
        """A conversation that starts, or whose text was shortened, no longer has what it was given."""
        folder = mind.home / "given"
        for path in folder.glob("s-*.json"):
            if time.time() - path.stat().st_mtime > KEEP or path == Given(mind, session, None).session:
                remove(path)


def _work(mind, message: str, speaker: str | None, near: set[str], given: Given) -> list[str]:
    """Tasks worth a thought now, each with the reason, and a count of the rest."""
    from . import tasks

    if not tasks.begun(mind):
        return []
    if not tasks.root(mind):
        return ["This mind has tasks, and they cannot be read, because Jethro is not installed here. If the person asks about work, say so."]
    work = tasks.open_tasks(mind)
    work.catch_up()
    with work.still():
        return _in_view(mind, work, message, speaker, near, given)


def _changed(before, marks: dict[str, str]) -> list[str] | None:
    """Which parts of a task differ from the last time it was given. None if it never was."""
    if before is None:
        return None
    if isinstance(before, str):  # until M3.8 only the standing was kept, so nothing else can be compared
        from .tasks import mark

        return [] if mark(before) == marks["where it stands"] else ["where it stands"]
    return [name for name, mark in marks.items() if before.get(name) != mark]


def witnessed(work, visible: dict, task: str) -> None:
    """Someone changed a task in this conversation, so its present state is not news to them or to it."""
    given = Given(work.mind, visible["session"], visible["speaker"])
    given.here[f"task {task}"] = given.told[f"task {task}"] = work.matters(task)
    given.save()


def _in_view(mind, work, message, speaker, near, given) -> list[str]:
    from . import refs, tasks

    asked, them = words(message), work.identify(speaker) if speaker else None
    now, again, rest = [], [], 0
    for task in work.held["tasks"]:
        standing = work.standing(task)
        if standing in tasks.CLOSED:
            continue
        cited = {ref.id for ref in (refs.mine(mind, text, "memory") for text in work.cited(task) + work.arose_from(task)) if ref}
        bears = bool(cited & near) or len(asked & words(work.wording(task))) >= 2
        name, marks, whose = f"task {task}", work.matters(task), work.whose(task)
        here, fresh = _changed(given.here.get(name), marks), _changed(given.told.get(name), marks)
        if here == []:
            again += [task] if bears else []
            continue
        if standing == "put off" and not fresh and not bears:
            rest += 1
            continue
        if bears:
            reason = "bears on this message" + (f"; changed since you were given it: {', '.join(here)}" if here else "")
        elif fresh and standing == "to reconsider" and whose & {them, tasks.ME}:
            reason = "what it rested on has changed"
        elif fresh is None and them in whose and standing != "put off":
            reason = "not yet put to them" if standing == "suggested" else "theirs, and not yet spoken of"
        elif fresh and them in whose and set(fresh) - {"its wording"}:
            reason = "theirs, and this has changed: " + ", ".join(fresh)
        else:
            rest += 1
            continue
        now.append((not bears, task, standing, reason, marks))
    lines = []
    for _, task, standing, reason, marks in sorted(now, key=lambda row: row[:2])[:WORK]:
        shown = work.describe(task)
        who = "; ".join(f"{part} {', '.join(shown[part])}" for part in ("undertaken by", "suggested to") if part in shown)
        why = "; ".join(shown.get("reconsider_because") or shown["why"])
        lines.append(f"- {task} [{standing}{'; ' + who if who else ''}; {reason}] {shown['what']} Why: {why[:300]} "
                     f"Enough when: {'; '.join(shown['enough_when'])[:200]}")
        given.here[f"task {task}"] = given.told[f"task {task}"] = marks
    rest += max(0, len(now) - WORK)
    said = []
    if lines:
        said.append("Work in view. A suggestion is not a commitment. Speak of one only if it serves what this person is doing now.")
        said += lines
    if again:
        said.append("Also bearing on this, as given earlier: " + ", ".join(again) + ".")
    if rest:
        said.append(f"The wider mind holds {rest} more open task{'s' if rest > 1 else ''}. task_find shows them.")
    return said


def brief(mind, message: str, speaker: str | None, shown=(), session: str | None = None) -> str:
    """A short list to go with a message. What the conversation already has is named and not repeated."""
    _, engine = mind.open()
    with engine.store.indexed() as index:
        held, evidence = index.memories(), index.held(shown)
    if not held:
        return "Memory holds nothing yet, so there is nothing to recall."
    given = Given(mind, session, speaker)
    lines, again, room = [], [], ROOM
    near = set(evidence)
    for row, reason in attend(mind, message, speaker):
        key, revision = row["key"], row["revision"]
        if reason in BEARS:
            near.add(key)
        if key in shown or len(lines) == SHOWN:
            continue
        before = given.here.get(key)
        if before == revision:
            again += [key] if reason in BEARS else []
            continue
        line = _line(row, "changed since you were given it" if before else reason)
        if len(line) > room:
            continue
        room -= len(line)
        lines.append(line)
        given.here[key] = revision
    given.here |= evidence
    left = held - len([key for key in given.here if not key.startswith("task ")])
    scope = "That is all that memory holds, so recall would find nothing more." if left <= 0 else (
        f"Memory holds {left} more. Use recall only if you need something that is not here.")
    said = []
    if lines:
        said.append("Also in memory. Each is evidence of what was said or thought then, not established truth. "
                    "Use one only where it bears on this message.")
        said += lines
    if again:
        said.append("Given earlier in this conversation, and still current: " + ", ".join(again) + ".")
    try:
        work = _work(mind, message, speaker, near, given)
    except Exception as error:  # memory is still of use without the tasks
        work = [f"The task list could not be read ({type(error).__name__}). If the person asks about work, say so."]
    try:
        from .cognition import bearing

        thinking = bearing(mind, message, near)
    except Exception as error:
        thinking = [f"Your own thinking could not be read ({type(error).__name__})."]
    given.save()
    return "\n".join([*said, scope, *thinking, *work])
