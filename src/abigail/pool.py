"""What Abigail does next, out of all that waits for her, whatever sort of work it is.

A conversation to read, a task that she undertook and a matter to think through are different work, and each is done in its own way. Which
goes first is one question for all of them: what is lost, and for whom, if this waits while the other is done? What sort it is, how old it
is, how much rests on it and how strongly it was put do not answer that by themselves.

What is known without judging is taken from the record: whether a person waits, whether somebody asked for it, whether other work cannot go
on, whether something that she relies on was put otherwise, whether anybody has read it. What it means, Abigail judges, as a comparison of two things in words or as a decision about one. No score
is kept or computed. A comparison moves only the two that it is about: the second waits for the first, and the first takes the place that the
second had. Everything else stays where it was.

Where nothing tells two apart, the one that has waited longer goes first, across all sorts. When others keep being put ahead of something, that
is a reason to look at it again and not yet a reason to do it: Abigail decides whether it goes next, rests, is settled or is let go. If nobody
decides, it goes next all the same, so that nothing is put off for ever without anyone having meant it.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from datetime import UTC, datetime

from . import exchange, retention, tasks
from .files import exclusive_lock, read_json

SCOPE = "order"
WAITS, ASKED, NEEDED, UNREAD = "a person waits for an answer", "a person asked for it", "other work cannot go on without it", "nobody has read it yet"
RELIED = "something that she relies on was put otherwise"
IN_A_ROW = 3  # so many times a waiting person goes first while other work waits too, and then one of the others has its turn
PASSED = 5  # so many that came later were put ahead, and it is looked at again
STALE = 20  # the same for work that is held back, as by something it waits for: does it still?
HELD_BACK = ("waiting", "paused", "put off", "suggested", "done, and not yet judged enough")  # nothing takes these up by itself
APART = 10  # at least so many sessions between two that only decide on the order
AT_ONCE = 5  # so many are looked at in one of those
ROUNDS = 3  # so many times in a row what she changed herself brings something back, and then she decides about it instead of doing it again
DECISIONS = ("next", "rest", "settled", "let go")


@dataclass
class Item:
    """One thing that could be done now."""

    sort: str  # read, work or think
    name: str  # a conversation, a task, an undertaking or a memory
    what: str
    since: float
    action: tuple
    names: set[str] = field(default_factory=set)  # all that a judgement may call it by
    facts: dict[str, str] = field(default_factory=dict)
    own: bool = False  # it came back, and only because of what she changed herself

    def __post_init__(self):
        self.names |= {self.name}


@dataclass
class Picked:
    """What goes next, and why it and not another."""

    item: Item
    because: str
    waited: bool = False  # a person waited for it
    ahead_of: tuple[str, ...] = ()  # what has waited longer


def when(text: str | None, otherwise: float) -> float:
    if not text:
        return otherwise
    found = datetime.fromisoformat(text.replace("Z", "+00:00"))
    return (found if found.tzinfo else found.replace(tzinfo=UTC)).timestamp()


# --- choosing ------------------------------------------------------------------------------------

def arranged(items: list[Item], judged: list[dict]) -> tuple[dict[str, dict[str, dict]], list[dict]]:
    """Which goes before which, from judgements with the newest first. One that contradicts what was judged later is left out, and given back."""
    called = {name: item.name for item in items for name in item.names}
    after: dict[str, dict[str, dict]] = {item.name: {} for item in items}
    against = []
    for row in sorted(judged, key=lambda row: row["at"], reverse=True):
        first, then = called.get(row["first"]), called.get(row["then"])
        if first is None or then is None or first == then:
            continue  # one of them is done, or cannot be done now
        if first in _reached(after, then):
            against.append(row)
        else:
            after[first].setdefault(then, row)
    return after, against


def _reached(after: dict[str, dict], start: str) -> set[str]:
    found, waiting = {start}, [start]
    while waiting:
        new = set(after[waiting.pop()]) - found
        found |= new
        waiting += new
    return found


def choose(items: list[Item], judged: list[dict] = (), *, next_by: dict[str, str] | None = None, passed: dict[str, int] | None = None, before: list[dict] = ()) -> Picked | None:
    """The one that goes next. ``next_by`` gives those that were decided to go next, with the reason, and ``before`` the sessions so far, newest last."""
    if not items:
        return None
    passed, by_name = passed or {}, {item.name: item for item in items}
    kept = {name: f"Abigail decided that it goes next: {because}" for name, because in (next_by or {}).items() if name in by_name}
    kept |= {name: f"{passed[name]} that came later were put ahead of it, and nobody decided otherwise." for name in by_name if passed.get(name, 0) >= 2 * PASSED and name not in kept}
    after, _ = arranged(items, judged)
    reached = {name: _reached(after, name) for name in by_name}
    behind = {then for rows in after.values() for then in rows}
    front = [item for item in items if item.name not in behind]

    def facts(item):  # what holds for the second of two holds for what has to go before it
        return {fact for name in reached[item.name] for fact in by_name[name].facts if fact != UNREAD} | ({UNREAD} & set(item.facts))

    def since(item):
        return min(by_name[name].since for name in reached[item.name])

    waiting = [item for item in front if WAITS in facts(item)]
    in_a_row = 0
    for row in reversed(before):
        if not row.get("waited"):
            break
        in_a_row += 1
    decided = [item for item in front if reached[item.name] & set(kept)]
    unread = [item for item in front if UNREAD in item.facts]
    others = [item for item in front if item not in waiting]
    if waiting and not (others and in_a_row >= IN_A_ROW):
        among, reason = waiting, WAITS
    elif decided:
        among, reason = decided, None
    elif unread and (len(unread) == len(others) or not (before and before[-1].get("unread"))):
        among, reason = [item for item in unread if not any(facts(item) < facts(other) for other in unread)], None  # its weight is not known, so it is read soon, though not twice in a row while other work waits
    else:
        rest = [item for item in others if item not in unread] or front
        among = [item for item in rest if not any(facts(item) < facts(other) for other in rest)]
        reason = None
    one = min(among, key=lambda item: (since(item), item.since, item.name))
    if reason is None:
        reason = next((kept[name] for name in sorted(reached[one.name]) if name in kept), None) if among is decided else (
            "; ".join(sorted(facts(one))) or ("It has waited longest." if len(items) > 1 else "Nothing else waits."))
    for then, row in after[one.name].items():
        reason += f" It goes before “{by_name[then].what[:80]}”: {row['because']}"
    return Picked(one, _sentence(reason), WAITS in facts(one), tuple(item.name for item in items if item is not one and item.since < one.since))


def _sentence(text: str) -> str:
    text = text[0].upper() + text[1:]
    return text if text.endswith((".", "!", "?")) or ": " in text else text + "."


# --- what was judged -------------------------------------------------------------------------------

class Order:
    """What Abigail judged about what goes before what, and decided about single things."""

    def __init__(self, mind):
        self.mind = mind
        self.tz, self.engine = mind.open()

    def _latest(self, key):
        from .interactive import ADMIN

        return retention._latest(self.tz, self.engine, ADMIN, SCOPE, "source", key)

    def _rows(self, start: str) -> list[dict]:
        from .interactive import ADMIN

        with self.engine.store.indexed() as index:
            keys = [key for key in index.keys("source", SCOPE) if key.startswith(start)]
        return [json.loads(self.engine.read(ADMIN, self._latest(key))["text"]) for key in keys]

    def _save(self, turn: str, key: str, data: dict) -> None:
        from .cognition import reasoner
        from .interactive import ADMIN

        with exclusive_lock(self.mind.home / "authority.lock"):
            if self.mind.paused.exists():
                raise ValueError("This mind is paused.")
            if retention._visible_turn(self.mind, turn) is None:
                raise ValueError("Use the current turn reference from the trusted prompt hook.")
            self.tz, self.engine = self.mind.open()
            with self.engine.edit(ADMIN, self.engine.revision(ADMIN, SCOPE)) as change:
                change.source(key, SCOPE, json.dumps({**data, "at": exchange._now(), "by": reasoner(self.mind)}, ensure_ascii=False, sort_keys=True), prior=self._latest(key))

    def _stands(self, name: str) -> str | None:
        """How something stands now, so that it is seen when that changes. None if it is not here."""
        if name.startswith("x-"):
            head = exchange._kept(self.tz, self.engine, name)
            return head and str(head["revision"])
        if name.startswith("task-"):
            work = tasks.open_tasks(self.mind) if tasks.begun(self.mind) and tasks.root(self.mind) else None
            return tasks.mark(work.wording(name)) if work and name in work.held["tasks"] else None
        if held := self._memory(name):
            return str(held)
        from .cognition import SCOPE as THINKING

        with self.engine.store.indexed() as index:
            return "here" if name in index.keys("source", THINKING) else None

    def _memory(self, name: str) -> int | None:
        """The revision of a memory as it is held now, or None if this is no memory here."""
        with self.engine.store.indexed() as index:
            return index.held([name]).get(name)

    def _named(self, name: str) -> str:
        """A conversation, task, undertaking or memory by its own key."""
        key = str(name).split("@")[0].rsplit("/", 1)[-1]
        if self._stands(key) is None:
            raise ValueError(f"{str(name)[:80]!r} is nothing that waits here. Use a name that work_find gives.")
        return key

    def _evidence(self, given) -> dict[str, str]:
        """The memories that a judgement rests on, each as it stands now."""
        found = {}
        for text in given or []:
            key = str(text).split("@")[0].rsplit("/", 1)[-1]
            if (held := self._memory(key)) is None:
                raise ValueError(f"{str(text)[:80]!r} is not a memory that this mind holds now.")
            found[key] = str(held)
        return found

    def prefer(self, first: str, then: str, because: str, reasons: list, turn: str, evidence=None, holds_until: str | None = None) -> dict:
        """Judge that one thing goes before another, whatever sorts they are. A later judgement of the same two takes its place."""
        first, then = self._named(first), self._named(then)
        if first == then:
            raise ValueError("Name two different things.")
        if first.startswith("task-") and then.startswith("task-"):  # Jethro keeps what is judged between tasks
            tasks.open_tasks(self.mind).prefer(first, then, because, reasons, turn, evidence=evidence, holds_until=holds_until)
        else:
            from importlib import import_module

            tasks.open_tasks(self.mind)  # so that Jethro can be imported
            checked = import_module("jethro.priority")
            checked.moment(holds_until)
            pair = hashlib.sha256("\n".join(sorted((first, then))).encode()).hexdigest()[:16]
            self._save(turn, f"before-{pair}", {"first": first, "then": then, "because": tasks._text(because, "because"), "reasons": checked.checked_reasons(reasons), "evidence": self._evidence(evidence), "until": holds_until})
        return {"status": "judged", "first": first, "then": then, "note": "It moves these two and nothing else: the second waits for the first, and the first takes its place."}

    def judgements(self, now: float) -> dict[str, list[dict]]:
        """The comparisons that hold now, those that lapsed, and those whose grounds changed. The last still hold, and should be judged again."""
        found: dict[str, list[dict]] = {"hold": [], "lapsed": [], "look_again": []}
        for row in self._rows("before-"):
            if row["until"] and when(row["until"], now) <= now:
                found["lapsed"].append(row)
                continue
            found["hold"].append(row)
            if any(self._stands(key) != stood for key, stood in row["evidence"].items()):
                found["look_again"].append(row)
        if tasks.begun(self.mind) and tasks.root(self.mind):
            work = tasks.open_tasks(self.mind)
            seen, held = work.engine.order(participant=tasks.ME, changed=work._moved_on), work.held["relationships"]
            for group in seen["groups"]:
                for row in group:
                    found["hold"] += [{"first": one["first"], "then": one["then"], "because": one["because"], "at": held[one["judgement"]]["at"]} for one in row["before"] if "judgement" in one]
            for part in ("lapsed", "look_again"):
                found[part] += [{"first": one["first"], "then": one["then"], "because": one["because"]} for one in seen[part]]
        return found

    def decide(self, what: str, decision: str, because: str, turn: str, evidence=None, wakes=None) -> dict:
        """Decide what becomes of one thing that waits."""
        name, because = self._named(what), tasks._text(because, "because")
        if decision not in DECISIONS:
            raise ValueError("decision is one of: " + ", ".join(DECISIONS))
        if decision == "next":
            self._save(turn, f"decided-{name}", {"what": name, "decision": decision, "because": because, "stood": {name: self._stands(name)}})
            return {"status": "decided", "what": name, "decision": decision, "note": "It goes before all that no person waits for."}
        if name.startswith("x-"):
            raise ValueError("A conversation is read, so that it is known what it holds. It can only go next.")
        if name.startswith("task-"):
            work = tasks.open_tasks(self.mind)
            if decision == "settled":
                raise ValueError("Say with task_change that it is realised or still enough, with what shows it.")
            if decision == "rest" and not wakes:
                raise ValueError("Give in wakes what it waits for: the key of a question, or words.")
            return tasks.fitting(work.change(name, *(("release", because) if decision == "let go" else ("wait", because)), turn, **({"awaits": str(wakes[0])} if decision == "rest" else {})))
        if self._memory(name) is None:
            raise ValueError("Use cognition_advance for an undertaking: rest names what wakes it, finish says how it came out, and give_up lets it go.")
        rests_on = self._evidence(evidence)
        if decision == "settled" and not rests_on:
            raise ValueError("Give in evidence the memory that settles it.")
        if decision == "rest" and not wakes:
            raise ValueError("Give in wakes the keys of the memories whose change, or whose answer, would bring it back.")
        watched = self._evidence(wakes) if decision == "rest" else {}
        self._save(turn, f"decided-{name}", {"what": name, "decision": decision, "because": because, "stood": {name: self._stands(name), **rests_on}, "wakes": {key: self._leaning(key) for key in watched}})
        return {"status": "decided", "what": name, "decision": decision, "note": "It is no longer offered, until it is worded anew or what this rests on changes" + (", or something new bears on what wakes it." if watched else ".")}

    def _leaning(self, key: str) -> list[str]:
        with self.engine.store.indexed() as index:
            return [self._stands(key) or "gone", *sorted(index.leaning_on(key))]

    def decided(self, name: str | None = None) -> dict[str, dict]:
        """The decisions that still hold, by what they are about. One no longer does when what it rested on has changed."""
        rows = self._rows(f"decided-{name}" if name else "decided-")
        return {row["what"]: row for row in rows if all(self._stands(key) == stood for key, stood in row["stood"].items()) and all(self._leaning(key) == stood for key, stood in row.get("wakes", {}).items())}


# --- what is known without judging -----------------------------------------------------------------

def of_conversation(mind, row: dict, action: tuple, now: float, expected=()) -> Item:
    """Somebody waits if a person speaks in it. Otherwise it is only known that nobody has read it, and perhaps that it may bring what other work needs."""
    from .expected import may_bring

    held = exchange.loaded(mind, row["key"])
    people = {one["id"] for one in held["participants"] if one["role"] == "human"}
    waits, brings = any(one["by"] in people for one in held["contributions"]), may_bring(mind, row["key"], [one for one in expected if one["holds_up"]])
    return Item("read", row["key"], row["title"] or row["id"], when(row["imported_at"], now), action, facts={**({WAITS: "A person speaks in it."} if waits else {UNREAD: ""}), **({NEEDED: brings[0]["what"]} if brings else {})})


def facts_of(work: tasks.Tasks, task: str, seen: frozenset = frozenset()) -> dict[str, str]:
    """Whether a person asked for a task, and whether other work waits for it. What holds for that work holds for this."""
    found = {ASKED: work.held["tasks"][task]["origin"].get("note") or ""} if work.held["tasks"][task]["basis"] == "stated" else {}
    for rel in work.held["relationships"].values():
        if rel["kind"] == "depends_on" and rel["status"] == "active" and rel["target"] == task and rel["source"] not in seen and work.standing(rel["source"]) == "waiting":
            found |= {NEEDED: work.held["tasks"][rel["source"]]["statement"], **facts_of(work, rel["source"], seen | {task})}
    return found


def since_of(work: tasks.Tasks) -> dict[str, str]:
    """Since when each of her tasks has been pertinent without being worked on."""
    return {row["task_id"]: row["since"] for group in work.engine.order(participant=tasks.ME)["groups"] for row in group}


def of_task(work: tasks.Tasks, task: str, action: tuple, since: dict[str, str], now: float) -> Item:
    """A task of her own. One whose result is in question has waited since that came up, and not since it was first undertaken."""
    asked = work.in_question(task)
    return Item("work", task, work.wording(task), when(min((row["at"] for row in asked.values() if row["at"]), default=None) or since.get(task) or work.held["tasks"][task]["created_at"], now), action,
                facts=facts_of(work, task) | ({RELIED: "What its result rested on has changed."} if asked else {}), own=bool(asked) and all(row["kept_in"] and all(map(by_herself, row["kept_in"])) for row in asked.values()))


def by_herself(kept: dict) -> bool:
    """Whether something was kept in a session of her own thinking or work, in which nobody else said anything. What a person put right by hand still names the session of the earlier wording."""
    return not kept.get("by_hand") and (str(kept.get("session")).startswith("thinking:") or str(kept.get("turn")).startswith("task-"))


def of_matter(mind, matter: dict, name: str, action: tuple, now: float) -> Item:
    """Something to think about. A person asked for it if the question is theirs, or if they asked for the task that it became."""
    names, facts = {key.partition("@")[0] for key in matter["about"]} if len(matter["about"]) == 1 or "undertaking" in matter else set(), {}
    if task := matter.get("task"):
        names.add(task)
        facts = facts_of(tasks.open_tasks(mind), task)
    owner = read_json(mind.profile).get("participant")
    if matter.get("asked_by") and (owner is None or matter["asked_by"].casefold() == owner.casefold()):
        facts[ASKED] = matter["matter"]
    if matter.get("relied_on"):
        facts[RELIED] = f"{len(matter['relied_on'])} rest on how it was put before."
    return Item("think", name, matter["matter"], when(matter.get("since"), now), action, names, facts, own=bool(matter.get("own")))


# --- for Abigail ------------------------------------------------------------------------------------

def look(mind, limit: int | None = 12) -> dict:
    """All that waits, in the order in which it would be taken up if nothing changed, each with why. No model is asked, and nothing is changed."""
    from . import worker

    return worker.Worker(mind).waiting(limit)


GUIDANCE = """
What you do next by yourself is chosen from one pool of conversations, tasks and matters to think about. The record says who waits, what was asked for and what holds up other work. You say what it means.
Ask one question of any two: what is lost, and for whom, if this waits while the other is done? Record the answer with work_prefer, for the few things that you have just understood better, and only where the two
really compete. When the person says what matters most to them, record that. What sort of work it is, how old it is, how much rests on it, that it is easy, or why you once took it on does not decide it. When something is
settled, narrowed or no longer worth doing, say so with work_decide, so that it is not taken up again."""


def tools(capability, mind) -> tuple[list, dict]:
    """The tools with which any session says what goes before what."""
    text = {"type": "string"}
    several = {"type": "array", "items": text}

    def schema(required, **properties):
        return {"type": "object", "properties": properties, "required": required, "additionalProperties": False}

    evidence = {**several, "description": "Keys of the memories it rests on. If one changes, it is to be judged again"}
    named = {"type": "string", "description": "A conversation, a task, an undertaking or the memory that holds a question, by its key"}
    declared = [
        capability("work_find", "All that waits for you, whatever sort it is, in the order in which it would be taken up, with why, how often others were put ahead of it, and which comparisons should be made again.",
                   input_schema=schema([], limit={"type": "integer", "description": "Usually 12"})),
        capability("work_prefer", "Judge that one thing goes before another, of the same sort or not, and why. It moves these two and nothing else. That something is new, often said, ready or affordable is not enough.", input_schema=schema(
            ["first", "then", "because", "reasons", "turn"], first=named, then=named, because={"type": "string", "description": "What is lost, and for whom, if the first waits while the second is done"}, turn=text, evidence=evidence,
            reasons={"type": "array", "items": schema(["tier", "weighs", "because"], tier={"type": "string", "enum": ["foundational", "domain", "intentional", "situational"]},
                                                      weighs={"type": "string", "enum": ["dissonance", "value", "dependency", "consequence", "commitment", "timeliness", "readiness", "repetition", "recency", "capacity"]}, because=text)},
            holds_until={"type": "string", "description": "A time after which it no longer holds"})),
        capability("work_decide", "Decide what becomes of one thing that waits. next: it goes before all that no person waits for. rest: name in wakes what brings it back. settled: name in evidence the memory that settles it. let go: say why. "
                   "If only part of it is worth doing, narrow it first: task_change with reword, or retain the narrower question with relates refines, and decide about that.", input_schema=schema(
                       ["what", "decision", "because", "turn"], what=named, decision={"type": "string", "enum": list(DECISIONS)}, because=text, turn=text, evidence=evidence,
                       wakes={**several, "description": "For rest: keys of memories. For a task, a question it waits for, or words"})),
    ]

    def guarded(act):
        def call(**arguments):
            try:
                return act(**arguments)
            except Exception as error:  # the caller is a model, and needs to know why
                if not isinstance(error, (ValueError, TypeError)) and type(error).__name__ != "JethroError":
                    raise
                return {"status": "refused", "reason": str(error)[:400]}
        return call

    return declared, {"abigail.work_find": guarded(lambda limit=12: look(mind, max(1, limit))), "abigail.work_prefer": guarded(lambda **given: Order(mind).prefer(**given)),
                      "abigail.work_decide": guarded(lambda **given: Order(mind).decide(**given))}
