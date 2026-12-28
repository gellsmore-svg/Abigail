"""What may leave this mind for one place, and what has to stay.

Some things must stay: what came of a conversation whose file says so, what a person names, and, if only what was exchanged there may
go back, everything that was heard elsewhere. Whatever rests on one of these stays too, however many steps lie between, and
whether or not things rest on each other in a circle.

A memory rests on the grounds of every revision it ever had, since a correction can still say what the first wording said. What
Abigail concluded for herself also rests on what she related it to. A task rests on all it ever cited, came from, found or waited for.
Where something cannot be read, it stays. What she concluded in a session of her own thinking was never exchanged with anybody, and may go
wherever all that it rests on may go. If it names nothing that it rests on, it stays. What Abigail wrote herself also stays if its words are much like those of something that has to,
with all that rests on it. That is a safety net: it compares words, and does not find the same meaning in other words.
"""

from __future__ import annotations

from . import exchange, refs, retention, tasks

EXCHANGED, RELATED = "exchanged", "related"


def _thought(body: dict) -> bool:
    """Whether Abigail worked this out in a session in which nobody spoke, and says what it rests on. Whether it may go is then decided by that."""
    return body["attribution"] == "self" and str(body.get("session")).startswith("thinking:") and bool(body["grounds"])


class Bounds:
    """One look at what may leave. It is made afresh for each briefing, since boundaries can change."""

    def __init__(self, mind, without=(), only_from: str | None = None):
        """``only_from`` names an exchange: then only what was heard there may go."""
        self.mind, self.without = mind, {str(key).split("@")[0].rsplit("/", 1)[-1] for key in without}
        self.tz, self.engine = mind.open()
        rows = exchange.conversations(mind)
        self.closed = {row["key"] for row in rows if not exchange.open_to_others(mind, row["key"])}
        self.seeds = set(self.without)
        self.kept_tasks: set[str] = set()
        for key in self.closed:
            self.seeds |= set(exchange.drawn(mind, key))
            self.kept_tasks |= set(exchange.worked(mind, key))
        self.from_there: set[str] | None = None
        self.sessions: set[str] = set()
        self.tasks_from_there: set[str] = set()
        if only_from:
            self.from_there = set()
            for row in rows:
                if row["exchange"] == only_from:
                    self.sessions.add(f"exchange:{row['key']}")
                    self.from_there |= set(exchange.drawn(mind, row["key"]))
                    self.tasks_from_there |= set(exchange.worked(mind, row["key"]))
        self._stays: dict[str, bool] = {}
        self._read: dict[str, tuple[bool, set[str], list[dict]]] = {}
        self._work: dict[str, bool] = {}
        self._words: list[set[str]] | None = None

    # --- memories -----------------------------------------------------------------------

    def _seen(self, key: str) -> tuple[bool, set[str], list[dict]]:
        """One memory: whether it has to stay in its own right, what it rests on, and every wording it had."""
        if key not in self._read:
            from .interactive import ADMIN

            own, behind, bodies = key in self.seeds, set(), []
            latest = exchange._latest_record(self.tz, self.engine, key)
            if latest is not None:
                try:
                    bodies = [retention._body(self.engine, ADMIN, self.tz.Ref("source", latest.key, number)) for number in range(latest.revision, 0, -1)]
                except (self.tz.Unavailable, KeyError, ValueError):
                    own = True
            if self.from_there is not None:  # words that were put right elsewhere were never exchanged there
                own |= key not in self.from_there and not (bodies and all(map(_thought, bodies)))
                own |= bool(bodies) and bodies[0]["statement"] not in {body["statement"] for body in bodies if self.said_there(body)}
            for body in bodies:
                own |= any(place["key"] in self.closed for place in body.get("heard_in", []))
                behind |= {ground[1] for ground in body["grounds"]}
                if body["attribution"] == "self":  # what somebody else said is their own word, whatever it was linked to
                    behind |= {target[1] for _, target in body["relates"]}
            self._read[key] = own, behind - {key}, bodies
        return self._read[key]

    def stays(self, key: str) -> bool:
        """Whether this memory has to stay, or anything that it rests on at any distance.

        A memory that repeats what has to stay counts like one that says so, and is looked at in the same walk. So the answer does not
        depend on what was asked about before. It is kept only when it is final: if nothing within reach has to stay, that holds
        for everything within reach. If something does, it is known for this memory alone.
        """
        if key not in self._stays:
            reached, waiting, found = {key}, [key], False
            while waiting and not found:
                own, behind, _ = self._seen(here := waiting.pop())
                found = own or self._stays.get(here, False) or self._echoes(here)
                for other in behind - reached:
                    if self._stays.get(other) is not False:
                        reached.add(other)
                        waiting.append(other)
            self._stays.update({key: True} if found else dict.fromkeys(reached, False))
        return self._stays[key]

    def _echoes(self, key: str) -> bool:
        """Whether Abigail's own words, now or before, say much the same as something that has to stay, though she did not say that they rest on it."""
        return any(body["attribution"] == "self" and self._repeats(body["statement"]) for body in self._seen(key)[2])

    def _repeats(self, text: str) -> bool:
        """Whether a text has most of the telling words of something that has to stay in its own right.

        This finds likeness of words and not of meaning. It is compared only with what was marked, and not with what was found to
        rest on it: otherwise what Abigail words anew so that it can be told would be held back for being about the same.
        """
        from .attention import words

        if self._words is None:
            self._words = [found for seed in self.seeds for body in self._seen(seed)[2] if len(found := words(body["statement"])) >= 3]
        said = words(text) if self._words else set()
        return any(len(said & other) / len(other) >= exchange.SAME for other in self._words)

    def said_there(self, body: dict) -> bool:
        """Whether this wording may be repeated. One from elsewhere may not, if only what was exchanged there goes back."""
        return self.from_there is None or body.get("session") in self.sessions or _thought(body)

    def heard(self, row: dict) -> list[dict]:
        """Where a memory was heard, without the names of conversations that went another way."""
        return [place for place in row.get("heard_in", []) if self.from_there is None or f"exchange:{place['key']}" in self.sessions]

    # --- the graph ----------------------------------------------------------------------

    def leaves(self, graph, ref, people: set[str], seen=frozenset()) -> bool:
        """Whether a thing or relationship may leave.

        It may if it says itself what it rests on, and nothing of that, in any revision, has to stay. What names no memory stays, since nobody can tell where it came from.
        A person is named only if they are already named in what goes. Both ends of a relationship have to be able to go.
        """
        if ref in seen:
            return True
        if ref.kind == "source":
            return not self.stays(ref.key)
        if ref.key.startswith("s-") and ref.key in graph.fixed:
            return True
        entries = [graph.entry(self.tz.Ref(ref.kind, ref.key, number)) for number in range(1, ref.revision + 1)]
        if ref.kind == "relationship":
            ends = [self.tz.Ref(*entries[-1][side]) for side in ("subject", "object")]
            if not all(self.leaves(graph, end, people, seen | {ref}) for end in ends):
                return False
            accounts = [row for entry in entries for row in entry["accounts"]]
            grounds = [self.tz.Ref(*one["ref"]) for row in accounts for one in row["grounds"]]
            said = [text for row in accounts for text in (row["label"], row["meaning"], row.get("context")) if text]
        else:
            held = [entry.get("attributes") or {} for entry in entries]
            if held[-1].get("role") == "participant":
                return held[-1]["name"].casefold() in people
            grounds = [graph.ref(text, held=False) for row in held for text in (row.get("grounds") or "").split("\n") if text]
            said = [text for row in held for name in ("name", "description", "aliases") if (text := row.get(name))]
        return bool(grounds) and all(self.leaves(graph, one, people, seen | {ref}) for one in set(grounds)) and not any(self._repeats(text) for text in said)

    # --- tasks --------------------------------------------------------------------------

    def task_stays(self, work: tasks.Tasks, task: str) -> bool:
        """The same for a task."""
        if task not in self._work:
            reached, waiting, found = {task}, [task], False
            while waiting and not found:
                here = waiting.pop()
                cited, others = work.behind_task(here)
                keys = {ref.id for ref in (refs.mine(self.mind, text, "memory") for text in cited) if ref}
                found = here in self.kept_tasks or self.from_there is not None and here not in self.tasks_from_there or any(self.stays(key) for key in keys) or any(
                    self._repeats(text) for text in work.said_of(here))
                waiting += [other for other in others if other not in reached]
                reached |= others
            self._work[task] = found
        return self._work[task]

    def purposes(self, work: tasks.Tasks, task: str) -> dict[str, list[str]]:
        """What a task serves and when it is enough, in words that were first used for something that may leave."""
        found = {}
        for name, kind, held in (("serves", "serves_intent", "intents"), ("enough_when", "contributes_to_outcome", "outcomes")):
            found[name] = []
            for rel in work._active(kind, task):
                first = next(other for other in work.held["tasks"] if any(row["kind"] == kind and row["target"] == rel["target"] for row in work._ever(other)))
                if not self.task_stays(work, first):
                    found[name].append(work.held[held][rel["target"]]["statement"])
        return found
