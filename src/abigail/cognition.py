"""Abigail's own thinking, kept so that it outlasts a session and does not depend on which model does it.

Seven processes say how she integrates, examines, classifies, seeks coherence, enquires and turns understanding into work. They are
Deborah's PLANs, written in words, and a mind can revise its own. An undertaking is one of them applied to one matter. What a
session finds is saved at once, so an interruption loses at most the step in hand.

What does not fit together is first of all her own work. Before a person is asked anything, it is looked up whether it was
settled before, and what was worked out goes with the question.
"""

from __future__ import annotations

import hashlib
import json
import re
import secrets
import time
from importlib import resources
from pathlib import Path

from . import refs, retention, tasks
from .cognition_words import INVESTIGATED
from .files import atomic
from .graph import CATALOGUE, Graph
from .graph import SCOPE as SEMANTICS

SCOPE = "cognition"
PROCESSES = ("semantic_integration", "recursive_assumption_scrutiny", "dynamic_ontology", "dynamic_taxonomy", "global_coherence", "research", "task_projection")
OPEN = ("under way", "resting")
UNRESOLVED = ("question", "dissonance", "reopening")
HAPPENINGS = {  # what can wake an undertaking or give rise to one, in the words that the processes use
    "a dissonance is noticed", "a question is raised", "new understanding was kept", "an understanding changed", "a relationship changed", "a thing hangs from nothing",
    "a thing has no kind", "an examination was finished", "a task is in question"}
WAKING = 400  # saved changes that are looked through for what happened since
UNPLACED = 6  # things without a kind before classifying them is worth a session
ASKS = re.compile(r"\?|^\W*(please |could you |can you |would you )?(tell|say|explain|clarify|justify|confirm|decide|describe|define|specify|answer|state|show|compare|distinguish|choose|identify|"
                  r"consider|reflect|provide|give|set out|articulate|defend|substantiate|elaborate|respond|comment|judge|say)\b", re.IGNORECASE)


def _cognition(mind):
    from .optional import DEBORAH, _load

    root = _root(mind)
    if root is None:
        raise ValueError("This mind has no Deborah. Run 'abigail setup'.")
    return _load("deborah.runtime.cognition", root, DEBORAH)


def _root(mind) -> Path | None:
    import os

    named = os.environ.get("ABIGAIL_M2_DEBORAH_ROOT") or mind.configured().get("suppliers", {}).get("deborah")
    return Path(named) if named else None


def reasoner(mind) -> str:
    """Which model is thinking for Abigail, as far as its host says."""
    unnamed = f"model not named (session {mind.by['run']})" if mind.by.get("run") else "model not named"
    return f"{mind.by.get('host') or 'a host that did not say which'}, {mind.by.get('model') or unnamed}"


def named(mind, text: str) -> str:
    """The same with the model, if the host said only at the end of that session which one it was."""
    if not (found := re.search(r"model not named \(session (\w+)\)", text)):
        return text
    from .worker import Journal

    model = next((row.get("model") for row in Journal(mind).read()["runs"] if row["id"] == found[1]), None)
    return text.replace(found[0], model or "model not named")


def turn(mind, run: str, about, task: str | None = None) -> str:
    """A turn for a session in which Abigail thinks or works by herself. Nobody spoke, so nobody can be quoted. ``task`` is what she carries out, if that came of no conversation."""
    handle, folder = secrets.token_hex(16), mind.home / "turns"
    folder.mkdir(mode=0o700, exist_ok=True)
    atomic(folder / (hashlib.sha256(f"thinking:{run}".encode()).hexdigest()[:24] + ".json"), {
        "handle": handle, "speaker": None, "text": "", "time": time.time(), "session": f"thinking:{run}", "turn": run, "asked": True, "run": run, "about": list(about), **({"task": task} if task else {})})
    return handle


def _alike(one: str, other: str) -> bool:
    """Whether two wordings share most of their telling words. It is a reason to look, and settles nothing."""
    from .attention import words

    one, other = words(one), words(other)
    shared = len(one & other)
    return shared >= 2 and shared / (min(len(one), len(other)) or 1) >= 0.6


class Cognition:
    """The processes and undertakings of one mind."""

    def __init__(self, mind):
        self.mind, self.graph = mind, Graph(mind)
        self.tz, self.engine, self.store = self.graph.tz, self.graph.engine, self.graph.engine.store

    # --- processes -------------------------------------------------------------------------------

    def _kept(self, key):
        ref = self.graph.latest("source", key, SCOPE)
        return (None, None) if ref is None else (ref, json.loads(self.graph.entry(ref)["text"]))

    def process_text(self, name: str) -> tuple[str, dict | None]:
        """The process as this mind has it: its own revision, or else the one that came with Abigail."""
        if name not in PROCESSES:
            raise ValueError("The processes are: " + ", ".join(PROCESSES))
        _, held = self._kept(f"process-{name}")
        return (held["text"], held) if held else (resources.files("abigail").joinpath(f"data/processes/{name}.cairn.md").read_text(encoding="utf-8"), None)

    def processes(self) -> list[dict]:
        module, found = _cognition(self.mind), []
        for name in PROCESSES:
            text, held = self.process_text(name)
            found.append({**module.process(text), "adapted": bool(held), **({"adapted_because": held["because"], "by": held["by"]} if held else {})})
        return found

    # --- undertakings ----------------------------------------------------------------------------

    def listing(self, states=None) -> list[dict]:
        """Every undertaking, the one touched last first."""
        rows = []
        for key in self.store.keys("source", SCOPE):
            if key.startswith("und-"):
                ref, held = self._kept(key)
                rows.append({**held["undertaking"], "saved_at_change": held["change"], "task": held.get("task"), "text": held["text"], "key": f"{key}@{ref.revision}"})
        rows = [row for row in rows if states is None or row["state"] in states]
        return sorted(rows, key=lambda row: row["sessions"][-1]["ended"] if row["sessions"] else row["began"]["at"], reverse=True)

    def _read(self, name: str) -> tuple:
        name = refs.parse(name).id if refs.written(name) else name.partition("@")[0]
        ref, held = self._kept(name) if retention.KEY.fullmatch(name) else (None, None)
        if held is None or "undertaking" not in held:
            raise ValueError(f"There is no undertaking {name[:60]!r}. cognition_find lists them.")
        return ref, held

    def _save(self, turn, key, body, prior) -> str:
        from .interactive import ADMIN, exclusive_lock

        with exclusive_lock(self.mind.home / "authority.lock"):
            if self.mind.paused.exists():
                raise ValueError("This mind is paused.")
            if retention._visible_turn(self.mind, turn) is None:
                raise ValueError("Use the current turn reference from the trusted prompt hook.")
            body = {**body, "change": self.engine.revision(ADMIN, SCOPE) + 1}
            text = json.dumps(body, ensure_ascii=False, sort_keys=True)
            if len(text.encode()) > 60_000:
                raise ValueError("This undertaking has no more room. Finish it or give it up, and begin another for what is left.")
            try:
                with self.engine.edit(ADMIN, body["change"] - 1) as change:
                    ref = change.source(key, SCOPE, text, prior=prior)
            except self.tz.Conflict:
                raise ValueError("Somebody else has gone on with this in the meantime. Read it again first.") from None
        retention._kept(self.mind, turn)
        return f"{ref.key}@{ref.revision}"

    @staticmethod
    def _now() -> str:
        return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())

    def begin(self, turn: str, process: str, matter: str, because: str, about: list | None = None, new_grounds: str | None = None) -> dict:
        """Take up a process for a matter, unless that is under way, or was done and nothing has changed since."""
        from . import execution

        if execution.barrier_held(self.mind):
            raise ValueError("Background work is held for an upgrade, so this was not begun.")
        module, (text, _) = _cognition(self.mind), self.process_text(process)
        definition = module.process(text)
        about = list(dict.fromkeys(f"{ref.key}@{ref.revision}" for ref in (self.graph.ref(item) for item in about or [])))
        for row in self.listing():
            same = row["process"]["id"] == process and (retention.normalise(row["matter"]) == retention.normalise(matter or "") or _alike(row["matter"], matter or "") and (
                not about or bool({key.split("@")[0] for key in about} & {key.split("@")[0] for key in row["about"]})))
            if not same:
                continue
            if row["state"] in OPEN:
                return {"status": "already in hand", "reason": "Go on with that one.", **self._outlook(row)}
            fresh = [key for key in about if key not in row["about"] and key not in _cited(row)]
            if not (fresh and new_grounds):
                return {"status": "was worked out before", "undertaking": row["id"], "came_out": row["end"], "found": [note["found"] for step in row["steps"].values() for note in step["notes"]],
                        "reason": "Begin again only on grounds that it did not have: name them in about, and say in new_grounds what they change."}
        record = module.begin(definition, matter, because=because + (f" New since the last time: {new_grounds}" if new_grounds else ""), by=reasoner(self.mind), at=self._now(), about=about)
        body = {"undertaking": record, "text": text, "task": None}
        key = self._save(turn, record["id"], body, None)
        task = self._project(turn, record, definition)
        if "task" in task:
            body["task"] = task["task"]
            key = self._save(turn, record["id"], body, self._kept(record["id"])[0])
        return {"status": "begun", "key": key, **task, **self._outlook({**record, "text": text})}

    def _project(self, turn, record, definition) -> dict:
        """Make it one of Abigail's own tasks, so that it can be weighed against her other work. Without Jethro it is kept all the same."""
        if not tasks.root(self.mind) or not record["about"]:
            return {}
        try:
            work = tasks.open_tasks(self.mind)
            made = work.suggest(record["matter"][:tasks.TEXT], [tasks.ME], record["began"]["because"][:tasks.TEXT], definition["purpose"], " ".join(definition["may_stop_when"])[:tasks.TEXT],
                                [self._reference(key) for key in record["about"]], turn=turn, distinct_because=f"It is the undertaking {record['id']}.")
            if made.get("task") and work.can(made["task"], "begin", tasks.ME):  # so that it is seen what was taken up ahead of what
                work.change(made["task"], "begin", "It was taken up.", turn)
            return {"task": made["task"]}
        except (ValueError, KeyError) as error:
            return {"task_was_not_recorded": str(error)[:300]}
        except Exception as error:
            if type(error).__name__ != "JethroError":
                raise
            return {"task_was_not_recorded": str(error)[:300]}

    def _reference(self, key: str) -> str:
        ref = self.graph.ref(key, held=False)
        kind = {"source": "memory", "relationship": "relationship"}.get(ref.kind, "thing")
        return refs.of(self.mind, kind, ref.key, ref.revision) if self.graph.entry(ref)["scope"] != self.graph.meanings else refs.of(self.mind, "meaning", ref.key, ref.revision, "mahalath")

    def advance(self, turn: str, undertaking: str, **changes) -> dict:
        """Save what was found. It is kept at once, whatever happens to this session."""
        module = _cognition(self.mind)
        ref, held = self._read(undertaking)
        changes = {name: value for name, value in changes.items() if value not in (None, [], {})}
        for part in ("done", "branches"):
            for row in changes.get(part) or []:
                if isinstance(row, dict) and row.get("refs"):
                    row["refs"] = [f"{one.key}@{one.revision}" for one in (self.graph.ref(item) for item in row["refs"])]
        definition = module.process(held["text"])
        try:
            record = module.advance(held["undertaking"], definition, changes, by=reasoner(self.mind), at=self._now())
        except module.Unsound as error:
            raise ValueError(str(error)) from None
        if record["state"] == "finished" and (unseen := self._unseen(record)):
            raise ValueError("Something that this is about has changed, and no finding takes that into account: " + "; ".join(unseen) + ". Look at it, say what it changes, and give its key in refs.")
        key = self._save(turn, record["id"], {"undertaking": record, "text": held["text"], "task": held.get("task")}, ref)
        found = {"status": record["state"], "key": key, **self._outlook({**record, "text": held["text"]}, short=True), **self._close(turn, record, held.get("task"))}
        if record["state"] == "resting" and (deaf := [item for item in record["rest"]["until"] if not self._can_wake(item)]):
            found["nothing_wakes_it_for"] = {"until": deaf, "note": "Only these wake it by themselves: " + "; ".join(sorted(HAPPENINGS)) + "; or the key of something, when that changes."}
        return found

    def _unseen(self, record) -> list[str]:
        """What this is about and has changed since anybody looked at it here."""
        seen, found = _newest([*record["about"], *_cited(record)]), []
        for key in {key.partition("@")[0] for key in record["about"]}:
            now = self.graph.ref(key, held=False)
            if now.revision > seen[key]:
                found.append(f"{key}@{now.revision}, {self.graph.title(now)}"[:200])
        return found

    def _can_wake(self, item: str) -> bool:
        if " ".join(item.casefold().split()).rstrip(".") in HAPPENINGS:
            return True
        try:
            return bool(self.graph.ref(item, held=False))
        except ValueError:
            return False

    def _close(self, turn, record, task) -> dict:
        """Tell Jethro how the task that stands for this has come out."""
        if not task or record["state"] in OPEN or not tasks.root(self.mind):
            return {}
        try:
            work = tasks.open_tasks(self.mind)
            if record["state"] == "finished":
                evidence = [self._reference(key) for key in (f"{key}@{revision}" for key, revision in _newest([*record["about"], *_cited(record)]).items())][:12]
                work.change(task, "realised", "It was worked out.", turn, found=record["end"]["account"][:tasks.TEXT], evidence=evidence)
            else:
                work.change(task, "not needed", record["end"]["because"][:tasks.TEXT], turn)
        except (ValueError, KeyError, work.errors) as error:
            return {"task_was_not_closed": f"{task}: {error}"[:300]}
        return {"task_closed": task}

    def adapt(self, turn: str, process: str, text: str, because: str, undertaking: str | None = None) -> dict:
        """Give this mind a revised process of its own. The undertakings that are open go on under it, with all that they found."""
        module, (before, _) = _cognition(self.mind), self.process_text(process)
        try:
            was, now = module.process(before), module.process(text)
        except module.Unsound as error:
            raise ValueError(str(error)) from None
        except Exception as error:  # the parser says where the form is wrong
            raise ValueError(f"That is not a PLAN that Deborah can read: {error}"[:400]) from None
        if now["id"] != process:
            raise ValueError(f"The PLAN has to be named {process}.")
        if now["sha256"] != was["sha256"]:
            if now["revision"] <= was["revision"]:
                raise ValueError(f"Give it a later REVISION than {was['revision']}.")
            self._save(turn, f"process-{process}", {"text": text, "because": because, "by": reasoner(self.mind), "at": self._now()}, self._kept(f"process-{process}")[0])
        moved = []
        for row in self.listing(OPEN):
            if row["process"]["id"] == process and row["process"]["sha256"] != now["sha256"]:
                ref, held = self._read(row["id"])
                record = module.adapt(held["undertaking"], module.process(held["text"]), now, because=because, by=reasoner(self.mind), at=self._now())
                self._save(turn, row["id"], {"undertaking": record, "text": text, "task": held.get("task")}, ref)
                moved.append(row["id"])
        return {"status": "adapted", "process": process, "revision": now["revision"], "undertakings_that_go_on_under_it": moved}

    def _outlook(self, row, *, short: bool = False) -> dict:
        module = _cognition(self.mind)
        found = module.outlook({name: value for name, value in row.items() if name not in ("text", "task", "saved_at_change", "key")}, module.process(row["text"]))
        if short:
            return {name: found[name] for name in ("id", "next", "waiting", "open_branches", "getting_nowhere", "resting") if found.get(name)}
        found["about"] = [self.graph.named(self.graph.ref(key, held=False)) for key in found["about"]]
        return found

    # --- what there is to do --------------------------------------------------------------------------

    def happened(self, since: int) -> list[dict]:
        """What has happened in this mind since a change, in the words that wake an undertaking."""
        found = []
        for change in self.store.changes(max(since, self.store.revision() - WAKING)):
            for kind, key, revision in change["refs"]:
                entry = self.store.entry(kind, key, revision)
                if kind == "source" and entry["scope"] == retention.UNDERSTANDING and key.endswith("-record"):
                    body, name = json.loads(entry["text"]), key.removesuffix("-record")
                    before = json.loads(self.store.entry(kind, key, revision - 1)["text"]) if revision > 1 else None
                    if before is None:
                        found.append({"what": {"dissonance": "a dissonance is noticed", "question": "a question is raised"}.get(body["kind"], "new understanding was kept"), "key": name})
                    elif body.get("withdrawn") or before["statement"] != body["statement"]:
                        found.append({"what": "an understanding changed", "key": name})
                elif kind == "relationship" and entry["scope"] == SEMANTICS and revision > 1:
                    found.append({"what": "a relationship changed", "key": key})
                elif kind == "source" and entry["scope"] == SCOPE and key.startswith("exam-") and (json.loads(entry["text"])["result"] or {}).get("finished"):
                    found.append({"what": "an examination was finished", "key": key})
        return found

    def woken(self, row) -> list[dict]:
        """What happened that a resting undertaking was waiting for."""
        module = _cognition(self.mind)
        record = {name: value for name, value in row.items() if name not in ("text", "task", "saved_at_change", "key")}
        return [event for event in self.happened(row["saved_at_change"]) if module.wakes(record, [event["what"], event["key"]]) or any(
            item.partition("@")[0] == event["key"] for item in (record["rest"] or {}).get("until", []))]

    def earlier(self, text: str) -> list[dict]:
        """What was asked, doubted or worked out before in much the same words, and where that stands now."""
        from .attention import read, words

        with self.store.indexed() as index:
            _, rows = index.telling(words(text))
        found = []
        for row in read(self.mind, dict.fromkeys(key for _, key, _ in rows)):
            if row["kind"] in UNRESOLVED and not str(row.get("concept") or "").startswith("decision-") and _alike(row["statement"], text):
                found.append({"key": f"{row['key']}@{row['revision']}", "says": row["statement"], "sort": row["kind"], **self.standing(row)})
        for row in self.listing():
            if _alike(row["matter"], text):
                end = row["end"] or {}
                found.append({"key": row["key"], "says": row["matter"], "sort": f"undertaking: {row['process']['id']}", "standing": row["state"],
                              **({"came_out": end.get("account") or end.get("because"), "remains": end.get("remains")} if end else {})})
        return found[:12]

    def standing(self, row, ended=None, decided=None) -> dict:
        """Whether a question or dissonance is still live, as far as the record shows. ``ended`` and ``decided`` spare reading the undertakings that ended, and what Abigail decided about single matters, again.

        Later understanding of Abigail's own that refines it says how it stands, so that somebody did look into it. Whether that settles it is not known
        from the record. It is not taken up by itself again, and is found among those that were worked on.
        """
        from .attention import read
        from .pool import Order

        own = (Order(self.mind).decided(row["key"]) if decided is None else decided).get(row["key"])
        if own and own["decision"] != "next":
            return {"standing": {"rest": "resting"}.get(own["decision"], own["decision"]), "by": next((key for key in own["stood"] if key != row["key"]), own["by"]), "came_out": own["because"]}
        with self.store.indexed() as index:
            leaning = index.leaning_on(row["key"])
        later, about = None, (row["session"], row["turn"])
        for other in reversed(read(self.mind, leaning)):
            if other["attribution"] == "self" and (other["session"], other["turn"]) != about and other["retained_at"] >= row["retained_at"] and any(relation == "refines" and ref[1] == row["key"] for relation, ref in other["relates"]):
                later = later or other
            if any(relation == "answers" and ref[1] == row["key"] for relation, ref in other["relates"]):
                return {"standing": "answered", "by": f"{other['key']}@{other['revision']}", "came_out": other["statement"]}
            if other.get("concept") == f"decision-{row['key']}" and (other.get("context") or "").startswith("defer"):
                return {"standing": "put off", "until": other["context"]}
        for work in self.listing(("finished", "given up")) if ended is None else ended:
            if row["key"] in {key.partition("@")[0] for key in work["about"]}:
                return {"standing": "worked out" if work["state"] == "finished" else "given up", "by": work["key"], "came_out": work["end"].get("account") or work["end"].get("because"), "remains": work["end"].get("remains")}
        if later:
            return {"standing": "narrowed" if later["kind"] in UNRESOLVED else "worked on", "by": f"{later['key']}@{later['revision']}", "came_out": later["statement"]}
        return {"standing": "live"}

    def pending(self, limit: int = 12) -> list[dict]:
        """What Abigail could go on with or take up now, each with why and since when. No model is asked.

        What is under way comes first, then what has waited longest. That something was said often, or that much rests on it, is no reason:
        what rests on it need not change with the answer. What goes before her other work is judged in ``pool``.
        """
        rows, everything = [], self.listing()
        held = [row for row in everything if row["state"] in OPEN]
        order = self._order(held)
        taken = {key.partition("@")[0] for row in everything for key in row["about"]}
        for row in held:
            woken = self.woken(row) if row["state"] == "resting" else []
            if row["state"] == "resting" and not woken:
                continue
            seen = self._outlook(row, short=True)
            waits = not seen.get("next") and not seen.get("open_branches") and row["state"] == "under way" and bool(seen.get("waiting"))
            if waits:
                continue
            place = order.get(row.get("task"))
            rows.append(((3 if "getting_nowhere" in seen else 0, place if place is not None else 99, 0 if woken else 1, row["sessions"][-1]["ended"] if row["sessions"] else row["began"]["at"]), {
                "do": "go on", "undertaking": row["id"], "task": row.get("task"), "process": row["process"]["id"], "matter": row["matter"], "about": row["about"],
                "since": (row["sessions"] or [{"ended": row["began"]["at"]}])[-1]["ended"],
                "because": "What it waited for has happened: " + "; ".join(f"{event['what']} ({event['key']})" for event in woken[:4]) if woken else "It is under way and not finished.",
                **({"placed_by": "a judgement of what goes first"} if place is not None and len(set(order.values())) > 1 else {}), **({"getting_nowhere": seen["getting_nowhere"]} if "getting_nowhere" in seen else {})}))
        rows += self._new(taken, max(60, limit), [row for row in everything if row["state"] not in OPEN])
        return [row for _, row in sorted(rows, key=lambda one: one[0])][:limit]

    def _order(self, held) -> dict[str, int]:
        """The groups in which Jethro puts the tasks that stand for these, from recorded judgements."""
        if not tasks.root(self.mind) or not tasks.begun(self.mind) or not any(row.get("task") for row in held):
            return {}
        try:
            seen = tasks.open_tasks(self.mind).engine.order(participant=tasks.ME)
        except Exception as error:
            if type(error).__name__ != "JethroError":
                raise
            return {}
        return {row["task_id"]: place for place, group in enumerate(seen["groups"]) for row in group}

    def worked_on(self) -> list[dict]:
        """Questions and dissonances that later understanding refines, though nothing says that they are answered. They are not taken up by themselves."""
        return [{"about": f"{row['key']}@{row['revision']}", "matter": row["statement"], **seen} for row, seen in self._open_matters(2000) if seen["standing"] in ("worked on", "narrowed")]

    def _open_matters(self, recent: int, ended=None) -> list[tuple[dict, dict]]:
        from .attention import lately
        from .pool import Order

        ended, decided = self.listing(("finished", "given up")) if ended is None else ended, Order(self.mind).decided()
        return [(row, self.standing(row, ended, decided)) for row in reversed(lately(self.mind, recent, ("question", "dissonance"))) if not str(row.get("concept") or "").startswith("decision-")]

    def _new(self, taken: set[str], recent: int, ended) -> list[tuple]:
        """Matters that nobody has taken up."""
        from .continuity import relying
        from .pool import Order, by_herself

        found = []
        for row, seen in self._open_matters(recent, ended):  # what is to be reopened waits for its own condition
            if row["key"] in taken or seen["standing"] != "live":
                continue
            found.append(((1, 99, 1, row["retained_at"]), {
                "do": "begin", "process": "recursive_assumption_scrutiny" if row["kind"] == "dissonance" else "research", "matter": row["statement"], "about": [f"{row['key']}@{row['revision']}"], "since": row["retained_at"],
                **({"asked_by": row["attribution"]} if row["kind"] == "question" and row["attribution"] not in (None, "self") else {}), "because": ("It does not fit together" if row["kind"] == "dissonance" else "It was asked") + ", and nobody has looked into it."}))
        with self.store.indexed() as index:
            changed = [row[0] for row in index.db.execute("SELECT memory.key FROM memory JOIN latest ON latest.kind = 'source' AND latest.key = memory.key || '-record' WHERE latest.revision > 1 ORDER BY kept_at DESC LIMIT 60")]
        decided = Order(self.mind).decided()
        for event in {row["key"]: row for row in self.happened(0) if row["what"] == "an understanding changed" and row["key"] in changed}.values():
            if decided.get(event["key"], {"decision": "next"})["decision"] != "next":
                continue  # she decided what becomes of it as it stands
            now = self.graph.latest("source", event["key"], self.graph.memory)
            reached = self.graph.bears_on([now], depth=3, limit=8)["items"]
            if reached and not any(f"{now.key}@{now.revision}" in row["about"] for row in self.listing()):
                rests = [row["key"] for row in relying(self.mind, event["key"])]
                found.append(((1, 99, 1, self._written(now)), {"do": "begin", "process": "global_coherence", "since": self._written(now), "changed": event["key"], "matter": f"What follows from the change to: {self.graph.title(now)}"[:600], "about": [f"{now.key}@{now.revision}"],
                                                           **({"relied_on": rests} if rests else {}), "own": by_herself(self._body(event["key"], now.revision)), "because": "It was put otherwise, and " + (f"{len(rests)} rest{'s' if len(rests) == 1 else ''} on how it was put before: {', '.join(rests[:6])}." if rests else "other things may bear on it.")}))
        found += self._bereft(taken)
        for key in self.store.keys("source", SCOPE):
            if key.startswith("exam-"):
                held = self._kept(key)[1]
                about = [row["memory"] for row in held["positions"].values() if row.get("memory")]
                if not (held["result"] or {}).get("finished") and about and not taken & {name.partition("@")[0] for name in about}:
                    found.append(((1, 98, 1, (at := (held["rounds"] or [{}])[-1].get("at") or "")), {"do": "begin", "process": "recursive_assumption_scrutiny", "since": at or None, "matter": held["request"]["matter"][:600], "about": about,
                                                   "because": f"The examination {key} was begun and is not finished."}))
        found += self._unplaced(taken)
        return found

    def _bereft(self, taken) -> list[tuple]:
        """What Abigail concluded from something that was withdrawn since. It may still hold on other grounds, and somebody has to look."""
        from .continuity import relying

        with self.store.indexed() as index:
            gone = [key for key, _, withdrawn in index.moved() if withdrawn]
        rests: dict[str, dict] = {}
        for key in gone:
            for row in relying(self.mind, key):
                if row["attribution"] == "self" and row["key"] not in taken:
                    rests.setdefault(row["key"], row)
        found = []
        for key, row in rests.items():
            now = self.graph.latest("source", key, self.graph.memory)
            found.append(((1, 99, 1, self._written(now)), {"do": "begin", "process": "recursive_assumption_scrutiny", "since": self._written(now), "matter": f"Whether this still holds without something it rested on: {row['statement']}"[:600],
                                                       "about": [f"{key}@{now.revision}"], "relied_on": [key], "because": f"It rested on {row['revised']}, which was withdrawn."}))
        return found

    def _body(self, key: str, revision: int) -> dict:
        """A memory as it was kept at one revision."""
        from .interactive import ADMIN

        tz, engine = self.mind.open()
        return retention._body(engine, ADMIN, tz.Ref("source", retention._record_key(key), revision))

    def _written(self, ref) -> str:
        """When one revision of something was kept."""
        return self.store.entry(ref.kind, ref.key, ref.revision)["recorded_at"]

    def _played(self, key: str) -> str | None:
        """The part that a thing plays in an examination, such as a premise. What it is of itself is said by that."""
        return self.store.entry("entity", key, self.store.count("entity", key))["attributes"].get("role")

    def _unplaced(self, taken) -> list[tuple]:
        """Things that hang from nothing, and things without a kind once there are several."""
        entries = [self.store.entry("relationship", key, self.store.count("relationship", key)) for key in self.store.keys("relationship", SEMANTICS, limit=2000)]
        live = [row for row in entries if row["status"] != "retired"]
        joined = {ref[1] for row in live for ref in (row["subject"], row["object"])}
        kinds = {row["subject"][1] for row in live if row["object"][1] == "s-kinds"}
        kinded = {row["subject"][1] for row in live if row["object"][1] in kinds} | kinds
        people = {row["subject"][1] for row in live if row["object"][1] == "s-participants"}
        things = [key for key in self.store.keys("entity", SEMANTICS) if key not in CATALOGUE and key not in taken]
        loose, plain, found = [key for key in things if key not in joined], [key for key in things if key not in kinded and key not in people and key in joined and not self._played(key)], []
        for keys, least, process, matter, because in (
                (loose, 1, "semantic_integration", "How these stand to what is understood already: ", "They were kept, and are not related to anything."),
                (plain, UNPLACED, "dynamic_taxonomy", "Whether these are of any kind that helps, and for what: ", f"{len(plain)} things have no kind.")):
            if len(keys) >= least:
                named = [self.graph.ref(key) for key in keys[:8]]
                found.append(((2, 99, 1, ""), {"do": "begin", "since": min(map(self._written, named)), "process": process, "matter": (matter + "; ".join(map(self.graph.title, named)))[:600], "about": [f"{ref.key}@{ref.revision}" for ref in named], "because": because}))
        return found

    def find(self, undertaking: str | None = None, about: str | None = None) -> dict:
        """One undertaking, what was worked out before about something, or what there is to go on with."""
        if undertaking:
            ref, held = self._read(undertaking)
            row = {**held["undertaking"], "text": held["text"], "saved_at_change": held["change"]}
            seen = self._outlook(row)
            for note in seen["found"]:
                note["by"] = named(self.mind, note["by"])
            if seen.get("end"):
                seen["end"] = {**seen["end"], "by": named(self.mind, seen["end"]["by"])}
            return {"key": f"{ref.key}@{ref.revision}", "task": held.get("task"), **seen, "worked_on_by": list(dict.fromkeys(named(self.mind, text) for text in seen["worked_on_by"])), **({"what_happened": woken} if row["state"] == "resting" and (woken := self.woken(row)) else {})}
        if about:
            return {"about": about, "earlier": self.earlier(about), "note": "Found by shared words. Look with recall and graph_look as well before you call something new."}
        held = self.listing()
        return {"to_go_on_with": self.pending(), "in_hand": [{"undertaking": row["id"], "process": row["process"]["id"], "matter": row["matter"], "state": row["state"], "last": (row["sessions"] or [{}])[-1].get("by")} for row in held if row["state"] in OPEN][:12],
                "finished": sum(row["state"] == "finished" for row in held), "worked_on_and_not_settled": len(self.worked_on()), "processes": [{"id": row["id"], "for": row["purpose"], "arises_when": row["arises_when"]} for row in self.processes()]}


def _cited(row) -> list[str]:
    return [ref for part in ("steps", "branches") for place in row[part].values() for note in place["notes"] for ref in note["refs"]]


def _newest(keys) -> dict[str, int]:
    """The latest revision of each that was looked at."""
    found: dict[str, int] = {}
    for key, _, revision in (text.partition("@") for text in keys):
        found[key] = max(found.get(key, 0), int(revision))
    return found


# --- before a person is asked ---------------------------------------------------------------------------------------

def before_asking(mind, what: str, investigated: dict | None) -> str | None:
    """Why this should not be put to a person yet, or None. Only the outer signs are checked: whether the work was good is not."""
    if not ASKS.search(what):
        return None
    investigated = investigated or {}
    if not isinstance(investigated, dict) or set(investigated) - {*INVESTIGATED, "considered"}:
        raise ValueError("investigated has these parts: " + ", ".join([*INVESTIGATED, "considered"]))
    considered = {str(key).partition("@")[0] for key in investigated.get("considered") or []}
    settled = [row for row in Cognition(mind).earlier(what) if row["standing"] in ("answered", "worked out", "finished", "put off", "given up", "settled", "let go") and row["key"].partition("@")[0] not in considered]
    if settled:
        return ("This was dealt with before, so do not ask it as if it were new. " + " ".join(f"{row['key']} “{row['says'][:120]}” is {row['standing']}: {str(row.get('came_out') or row.get('until') or '')[:200]}" for row in settled[:3])
                + " If something new makes it worth asking all the same, name these in considered and say in worked_out what is new.")
    if lacking := [name for name in INVESTIGATED if not isinstance(investigated.get(name), str) or len(investigated[name].split()) < 3]:
        return ("What does not fit is your own work first. Work on it now, or take it up with cognition_begin. If it still needs a person, give in investigated: "
                + "; ".join(f"{name}: {INVESTIGATED[name]}" for name in lacking) + ".")
    return None


def keep_investigation(mind, task: str, investigated: dict) -> None:
    """Keep what was worked out beside the task that asks a person for the rest. The caller holds the lock of the mind."""
    from .interactive import ADMIN

    _, engine = mind.open()
    key = f"asked-{task}"[:80]
    with engine.edit(ADMIN, engine.revision(ADMIN, SCOPE)) as change:
        change.source(key, SCOPE, json.dumps({**investigated, "by": reasoner(mind)}, ensure_ascii=False), prior=retention._latest(mind.open()[0], engine, ADMIN, SCOPE, "source", key))


def investigation(mind, task: str) -> dict | None:
    from .interactive import ADMIN

    tz, engine = mind.open()
    ref = retention._latest(tz, engine, ADMIN, SCOPE, "source", f"asked-{task}"[:80])
    return json.loads(engine.read(ADMIN, ref)["text"]) if ref else None


def bearing(mind, message: str, near: set[str]) -> list[str]:
    """Thinking that bears on a message: what is in hand, and what was worked out before."""
    if _root(mind) is None:
        return []
    from .attention import words

    asked, lines = words(message), []
    for row in Cognition(mind).listing():
        if len(asked & words(row["matter"])) < 2 and not {key.partition("@")[0] for key in row["about"]} & near:
            continue
        end = row["end"] or {}
        lines.append(f"- {row['id']} [{row['process']['id'].replace('_', ' ')}, {row['state']}] {row['matter'][:200]}" + (f" It came out so: {(end.get('account') or end.get('because'))[:300]}" if end else ""))
        if len(lines) == 3:
            break
    return ["Your own thinking that bears on this. What is finished is not to be raised again without new grounds. cognition_find shows one in full.", *lines] if lines else []


GUIDANCE = """
You own your thinking. Something that does not fit, a doubt or an open question is work for you, and not a question for the person. Look up what was worked out before (cognition_find with about), put the
matter exactly, look at what each side takes for granted, weigh alternatives, and keep what you find. When it needs more than this answer allows, take it up with cognition_begin and save each finding
with cognition_advance: another session, or another model, then goes on from there. Let it rest when you cannot go on, and name what should wake it.
Ask a person only for what they alone know, have experienced, intend or decide, or when thinking it through with them would take it further. Then say exactly what is at issue, what you worked out, why it matters
and what remains. Never ask somebody to justify, define, prove or compare something without a definite comparison and something that turns on it. Do not hold a view to a standard that you would not hold the
objection to, or that no view of that sort could meet. That something is unusual, or differs from what you were trained on, is a reason to look and not an objection."""


def tools(capability, mind) -> tuple[list, dict]:
    """The tools with which any model carries on Abigail's thinking."""
    text = {"type": "string"}
    several = {"type": "array", "items": text}

    def schema(required, **properties):
        return {"type": "object", "properties": properties, "required": required, "additionalProperties": False}

    def rows(required, **properties):
        return {"type": "array", "items": schema(required, **properties)}

    declared = [
        capability("cognition_find", "Abigail's own thinking. Without arguments: what there is to go on with, and the processes. about: what was asked, doubted or worked out before, and where it stands. undertaking: one in full, so that you can go on with it.",
                   input_schema=schema([], undertaking=text, about=text)),
        capability("cognition_begin", "Take up a process for a matter that needs more than one answer. It says so if that is in hand, or was worked out before.", input_schema=schema(
            ["turn", "process", "matter", "because"], turn=text, process={"type": "string", "enum": list(PROCESSES)}, matter={"type": "string", "description": "What is to be thought through, put exactly"}, because=text,
            about={**several, "description": "Keys of what it concerns"}, new_grounds={"type": "string", "description": "When it was worked out before: what is new, and what that changes"})),
        capability("cognition_advance", "Save what you found in an undertaking. Do it after each step, since what is not saved is lost with the session.", input_schema=schema(
            ["turn", "undertaking"], turn=text, undertaking=text, done=rows(["step", "found"], step=text, found=text, refs=several), waiting=rows(["step", "needs"], step=text, needs=text),
            set_aside=rows(["step", "because"], step=text, because=text), again=rows(["step", "because"], step=text, because=text),
            branches={**rows(["id"], id=text, what=text, **{"from": text}, found=text, refs=several, reopen_when=text, because=text), "description": "A further line of enquiry: id and what open it, found closes it, reopen_when with because puts it off"},
            rest={**schema(["because", "until"], because=text, until=several), "description": "Stop for now. until: what wakes it, as " + "; ".join(sorted(HAPPENINGS)) + "; or the key of something, when it changes"},
            finish={**schema(["account", "remains"], account=text, remains=text), "description": "How it came out, and what stays open"}, give_up=schema(["because"], because=text))),
        capability("cognition_adapt", "Revise one of your processes for this mind, as a whole PLAN with a later REVISION. What is under way goes on under it.", input_schema=schema(
            ["turn", "process", "text", "because"], turn=text, process={"type": "string", "enum": list(PROCESSES)}, text=text, because=text)),
    ]

    def call(name):
        def act(**arguments):
            try:
                return getattr(Cognition(mind), name)(**arguments)
            except (ValueError, TypeError) as error:
                return {"status": "refused", "reason": str(error)[:600]}
        return act

    return declared, {f"abigail.cognition_{name}": call(name) for name in ("find", "begin", "advance", "adapt")}
