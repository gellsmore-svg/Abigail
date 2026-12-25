"""Questions waiting for Abigail, and what it has decided about each.

The items are kept exactly as they were received. What Abigail decides about one is a separate
record with its own history, so a reason for taking something up, putting it off or returning to
it is never lost. Nothing here starts an investigation. There is no score: the facts that bear on
pertinence are shown, and the mind judges.
"""

from __future__ import annotations

import hashlib
import json
import re
import shutil
from pathlib import Path

from . import retention, tasks
from .research_store import Notebook

NATURES = {
    "finding": "an earlier finding that still needs scrutiny",
    "dissonance": "two things held that do not yet fit together",
    "question": "asked as a question",
    "hypothesis": "proposed, and not established",
    "statement": "asserted by its source, so the question is whether it holds",
    "not now": "nothing to investigate as it stands",
}
DECISIONS = ("take up", "defer", "reopen", "set aside")
STATE = {"take up": "taken up", "defer": "deferred", "reopen": "reopened", "set aside": "set aside"}
HOUSEKEEPING = re.compile(r"manuscript|readability|Appendix|author confirmation|Ed's (current|cross-domain)", re.I)
UNRESOLVED = re.compile(r"\brivals\b|unresolved|remains? open|set beside|relates to", re.I)
COMMON = frozenset("about after also does from have into more only over said same should some than that their them then "
                   "there these they this those what when where which while whose with would".split())


def nature(item: dict) -> tuple[str, str]:
    """A first reading of what kind of thing an item is, with its reason. Abigail may revise it."""
    standing, earlier = item["source_standing"], item["ed"]
    if "finding" in earlier:
        return "finding", "It carries a finding that no person has reviewed."
    if HOUSEKEEPING.search(item["statement"]) and item["source_kind"] == "question":
        return "not now", "It asks about the source's own text or tools."
    if UNRESOLVED.search(item["statement"]) and (item["source_kind"] == "question" or "open" in standing):
        return "dissonance", "Its source leaves open how two things it holds fit together."
    if item["source_kind"] == "question" or "question" in earlier:
        return "question", "It is recorded as open, or has been worded as a question."
    if item["source_kind"] == "hypothesis" or "hypothes" in standing:
        return "hypothesis", "Its source calls it a hypothesis."
    if item["source_kind"] in ("relationship", "analogy"):
        return "not now", "It links two other items. Take up one of them, and read this beside it."
    if "definition" in standing and "+" not in standing:
        return "not now", "It says how a word is used. Take up a claim that uses the word."
    return "statement", f"Its source holds it as: {standing}."


def _words(text: str) -> set[str]:
    return {word.casefold()[:6] for word in re.findall(r"[A-Za-z]{4,}", text) if word.casefold() not in COMMON}


def _wording(item: dict) -> str:
    asked = json.dumps([item["title"], item["statement"], item["ed"].get("question")], ensure_ascii=False)
    return hashlib.sha256(asked.encode()).hexdigest()


class Agenda:
    """The received items, and one mind's decisions about them."""

    def __init__(self, mind):
        self.mind = mind
        self.path = mind.home / "agenda.json"
        self.notebook = Notebook(mind)
        self.items = json.loads(self.path.read_text(encoding="utf-8"))["items"]

    @staticmethod
    def receive(mind, source: Path) -> dict:
        """Take in the items unchanged. A different agenda does not silently replace one that has decisions."""
        data = source.read_bytes()
        items = json.loads(data)["items"]
        for item in items.values():
            nature(item)
        path = mind.home / "agenda.json"
        if path.exists() and path.read_bytes() != data:
            lost = {key for key, row in Agenda(mind)._decided().items() if key not in items and row}
            if lost:
                raise ValueError(f"This agenda drops {len(lost)} items that already have decisions, such as {sorted(lost)[0]}.")
            shutil.copyfile(path, mind.home / f"agenda-{hashlib.sha256(path.read_bytes()).hexdigest()[:12]}.json")
        shutil.copyfile(source, path)
        counts = {}
        for item in items.values():
            counts[nature(item)[0]] = counts.get(nature(item)[0], 0) + 1
        return {"status": "received", "items": len(items), "sha256": hashlib.sha256(data).hexdigest(), "natures": counts}

    @staticmethod
    def _key(item: str) -> str:
        return "agenda-" + hashlib.sha256(item.encode()).hexdigest()[:20]

    def _decided(self) -> dict:
        listed = self.notebook.read_json("agenda-decided") or {"items": []}
        return {item: self.notebook.read_json(self._key(item)) for item in listed["items"]}

    def _connected(self, item: str) -> list[str]:
        """Items its source links to this one, and items whose earlier findings share a relationship."""
        prefix, record = item.rsplit(":", 1)
        shared = set(self.items[item]["ed"].get("relationships", []))
        found = [key for key, row in self.items.items() if key != item and (
            key.startswith(prefix) and record in key.rsplit(":", 1)[1].split("--")
            or shared & set(row["ed"].get("relationships", [])))]
        return found[:8]

    def view(self, item: str, decided: dict | None = None, *, full: bool = False) -> dict:
        row, own = self.items[item], (decided if decided is not None else self.notebook.read_json(self._key(item))) or {}
        kind, why = nature(row)
        earlier = row["ed"]
        shown = {
            "item": item, "title": row["title"], "statement": row["statement"], "nature": own.get("nature", kind),
            "state": own.get("state", "waiting"), "rests_on_it": row["measures"].get("rests_on_it", 0),
            **({"question": earlier["question"]} if "question" in earlier else {}),
            **({"suggested_priority": f"{earlier['priority']}, set by a model: {earlier['because']}"} if "priority" in earlier else {}),
            **({"state": "reopened", "reopened_because": f"Its wording changed after this was decided: {own['state']}."}
               if own.get("state") and self._reworded(item, own) else {}),
            **{name: own[name] for name in ("reasons", "reopen_when", "depends_on", "enquiries") if own.get(name)},
        }
        if full:
            shown.update({"nature_because": own.get("nature_because", why), "source": row["source"], "digest": row["digest"],
                          "source_standing": row["source_standing"], "scripture": row["scripture"], "earlier": earlier,
                          "connected": self._connected(item), "history": self.history(item),
                          "work_arising": tasks.arising(self.mind, "question", item)})
            if own.get("decided_on") and own["decided_on"] != row["statement"]:
                shown["decided_on"] = own["decided_on"]
        return shown

    def history(self, item: str) -> list[dict]:
        latest = self.notebook.latest(self._key(item))
        return [self.notebook.read_json(self._key(item), revision) for revision in range(1, latest.revision + 1)] if latest else []

    def find(self, about="", nature_is=None, state=None, item=None, limit=8):
        """Look through the agenda. With ``item``, show one in full."""
        if item:
            return self.view(self._known(item), full=True)
        wanted, decided = _words(about), self._decided()
        rows = []
        for key, row in self.items.items():
            shown = self.view(key, decided.get(key, {}))
            if nature_is and shown["nature"] != nature_is or state and shown["state"] != state:
                continue
            matched = len(wanted & _words(" ".join((key, row["title"], row["statement"], row["ed"].get("question", "")))))
            if wanted and not matched:
                continue
            rows.append((-matched, "suggested_priority" not in shown, -shown["rests_on_it"], key, shown))
        rows.sort(key=lambda entry: entry[:4])
        return {"found": len(rows), "items": [entry[-1] for entry in rows[:max(1, min(limit, 20))]],
                "note": "Shown in order of matching words. That is not a ranking of what matters."}

    def _known(self, item: str) -> str:
        if item in self.items:
            return item
        matches = [key for key in self.items if key.endswith(":" + item)]
        if len(matches) != 1:
            raise ValueError("Give an item exactly as the agenda lists it.")
        return matches[0]

    def decide(self, item, decision, reasons, turn, reopen_when=None, depends_on=None, nature_is=None, nature_because=None):
        """Keep one decision with its reasons. Deciding does not start anything."""
        item = self._known(item)
        if self.mind.paused.exists() or retention._visible_turn(self.mind, turn) is None:
            return {"status": "refused", "reason": "Use the current turn reference from the trusted prompt hook."}
        if decision not in DECISIONS:
            raise ValueError("decision must be one of: " + ", ".join(DECISIONS))
        if not reasons or set(reasons) - set(retention.DIMENSIONS) or not all(
                isinstance(text, str) and 0 < len(text.strip()) <= 400 for text in reasons.values()):
            raise ValueError("Give a short reason under at least one of: " + ", ".join(retention.DIMENSIONS))
        held = self.notebook.read_json(self._key(item)) or {}
        if decision == "defer" and not reopen_when:
            raise ValueError("Say what would bring it back.")
        if decision == "reopen" and held.get("state") not in ("deferred", "set aside", "investigated") and not (
                held and self._reworded(item, held)):
            raise ValueError("Only something put off, set aside or investigated can be reopened.")
        if nature_is is not None and (nature_is not in NATURES or not nature_because):
            raise ValueError("nature_is must be one of: " + ", ".join(NATURES) + ", with nature_because.")
        # None says nothing about what it waits for, and leaves that alone. An empty list says that it waits for nothing.
        needs = held.get("depends_on", []) if depends_on is None else [self._known(other) for other in depends_on]
        if self._waits_for(needs, item):
            raise ValueError("Items cannot wait for each other, directly or through others.")
        self._save(item, {**held, "state": STATE[decision], "reasons": reasons, "reopen_when": reopen_when,
                          "depends_on": needs, "digest": self.items[item]["digest"], "decided_on": self.items[item]["statement"],
                          "wording": _wording(self.items[item]),
                          **({"nature": nature_is, "nature_because": nature_because} if nature_is else {})})
        waiting = [other for other in needs if (self.notebook.read_json(self._key(other)) or {}).get("state") != "investigated"]
        return {"status": STATE[decision], "item": item, **({"not_yet_investigated": waiting} if waiting else {})}

    def _waits_for(self, starts: list[str], item: str) -> bool:
        """Whether any of these waits for the item, however many steps away."""
        seen, ahead = set(), list(starts)
        while ahead:
            other = ahead.pop()
            if other == item:
                return True
            if other not in seen:
                seen.add(other)
                ahead.extend((self.notebook.read_json(self._key(other)) or {}).get("depends_on") or [])
        return False

    def _reworded(self, item: str, held: dict) -> bool:
        """Whether the question itself changed after it was decided."""
        if "wording" in held:
            return held["wording"] != _wording(self.items[item])
        return "digest" in held and held["digest"] != self.items[item]["digest"]

    def _save(self, item: str, body: dict) -> None:
        with self.notebook.lock(), self.notebook.edit() as change:
            self.notebook.put_json(change, self._key(item), body)
            listed = self.notebook.read_json("agenda-decided") or {"items": []}
            if item not in listed["items"]:
                listed["items"].append(item)
                self.notebook.put_json(change, "agenda-decided", listed)

    def export(self) -> dict:
        """Everything about every item, for another system to read. It creates no task and names no one to do one."""
        decided, items = self._decided(), []
        for key, row in self.items.items():
            shown = self.view(key, decided.get(key, {}))
            items.append({
                "id": key, "portable_id": self._key(key), "nature": shown["nature"], "state": shown["state"], "received": row,
                "decisions": self.history(key), "connected": self._connected(key),
                "depends_on": [{"id": other, "portable_id": self._key(other)} for other in shown.get("depends_on", [])],
                "reopen_when": shown.get("reopen_when"), "enquiries": shown.get("enquiries", []),
                "work_was_chosen": shown["state"] in ("taken up", "reopened"),
            })
        return {"format": "abigail.agenda.v1", "sha256_of_received": hashlib.sha256(self.path.read_bytes()).hexdigest(),
                "note": "A question is not a task. work_was_chosen says that Abigail decided to look into it, and not that "
                        "anyone undertook to.", "items": items}

    def enquired(self, item: str, enquiry: str, state: str, outcome: str, reopen_when: str) -> None:
        """Record what became of an enquiry that took this item up."""
        row = self.items[item]
        held = self.notebook.read_json(self._key(item)) or {"depends_on": []}
        if state == "taken up" or "digest" not in held:  # opening an enquiry reads the question as it now stands
            held = {**held, "digest": row["digest"], "wording": _wording(row), "decided_on": row["statement"]}
        others = [row for row in held.get("enquiries", []) if row["enquiry"] != enquiry]
        self._save(item, {**held, "state": state, "reopen_when": reopen_when,
                          "enquiries": [*others, {"enquiry": enquiry, "outcome": outcome}]})


def received(mind) -> bool:
    return (mind.home / "agenda.json").is_file()


def tools(capability, mind) -> tuple[list, dict]:
    """The two agenda tools for the native host."""
    from .boundary import Unavailable

    text = {"type": "string"}
    kinds = {"type": "string", "enum": list(NATURES)}

    def schema(required, **properties):
        return {"type": "object", "properties": properties, "required": required, "additionalProperties": False}

    declared = [
        capability("agenda_find", "Look through the questions waiting for this mind. Kinds: " + "; ".join(
            f"{name}, {meaning}" for name, meaning in NATURES.items()) + ". Give item to see one in full, with its source, "
            "any earlier finding, connected items and history.", input_schema=schema(
                [], about={"type": "string", "description": "Words for what it should bear on"}, nature_is=kinds,
                state={"type": "string", "enum": ["waiting", *STATE.values(), "investigated"]}, item=text, limit={"type": "integer"})),
        capability("agenda_decide", "Decide about one waiting question and keep the reasons. defer needs reopen_when. "
                   "When it waits for another item, name that item in depends_on as well as in the reasons. Give an empty list when it no longer waits. Correct nature_is if the first reading was wrong. "
                   "This starts nothing. Pass the item to enquiry_open to investigate it.", input_schema=schema(
                       ["item", "decision", "reasons", "turn"], item=text, decision={"type": "string", "enum": list(DECISIONS)},
                       reasons={"type": "object", "properties": {name: text for name in retention.DIMENSIONS},
                                "additionalProperties": False},
                       reopen_when=text, depends_on={"type": "array", "items": text}, nature_is=kinds, nature_because=text, turn=text)),
    ]

    def guarded(name):
        def call(**arguments):
            try:
                return getattr(Agenda(mind), name)(**arguments)
            except (Unavailable, ValueError, TypeError) as error:
                return {"status": "refused", "reason": str(error)[:400]}
        return call

    return declared, {f"abigail.agenda_{name}": guarded(name) for name in ("find", "decide")}


GUIDANCE = """
An agenda of questions is waiting for Abigail. Look there when the conversation touches one of them, or when someone asks
what to investigate next. Judge by what it serves, what else rests on it, what it would settle, and whether evidence can be
had. Take up few, say why, and keep the reasons for what you put off. An earlier finding there is a first attempt, not an answer."""


def commands(actions) -> None:
    """Declare the operator's agenda command."""
    command = actions.add_parser("agenda", help="Load the waiting questions, or list them.")
    command.add_argument("--load", type=Path)
    command.add_argument("--export", type=Path, help="Write every item with its decisions, for another system to read.")
    command.add_argument("--about", default="")
    command.add_argument("--state")
    command.add_argument("--item")


def execute(mind, args) -> dict:
    if args.load:
        return Agenda.receive(mind, args.load)
    if not received(mind):
        raise ValueError("No agenda has been loaded. Use --load FILE.")
    if args.export:
        exported = Agenda(mind).export()
        with args.export.expanduser().open("x", encoding="utf-8") as out:
            json.dump(exported, out, ensure_ascii=False, indent=1)
        return {"status": "exported", "items": len(exported["items"]), "file": str(args.export)}
    return Agenda(mind).find(args.about, state=args.state, item=args.item, limit=20)
