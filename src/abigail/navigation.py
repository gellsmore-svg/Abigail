"""Going from one thing to the next: what it is, why it is here, and what it is tied to.

A read-only contract, ``abigail.navigation.v1``. Each thing is asked for by reference at the service that owns it.
What comes back is a view of it and of its links, made when it is asked for. Nothing is stored here, so nothing here
can disagree with its owner. A link says who recorded it and on what basis. Following a link gives no permission.

Every node has the same parts, whoever owns the thing:

    ref, service, kind, title, current      which thing, whose, and whether this is how it now stands
    about                                   the owner's own particulars
    links: type, to, title, basis, standing where it leads. ``type`` reads from this thing to the other
    more                                    how many links were left out by the limit
"""

from __future__ import annotations

import json
import re
from contextlib import nullcontext

from . import refs, retention, tasks
from .interactive import ADMIN, MEMORY, READER, LocalMind

SCHEMA = "abigail.navigation.v1"
LINKS = 40
HELD_ELSEWHERE = {
    "ed": "Ed holds the text. Consult it in an enquiry, or with its own commands.",
    "scl": "SCL holds the model. Read the record with its own service.",
    "deborah": "Deborah holds the process. Jethro keeps the exact definition that a task was bound to.",
    "milcah": "Milcah holds no records of its own. Its assessment is kept with the enquiry that asked for it.",
    "keturah": "Keturah describes what a service can do.",
}


class Navigator:
    """One mind's things, and what its suppliers hold for it."""

    def __init__(self, mind: LocalMind):
        self.mind = mind
        self.tz, self.engine = mind.open()
        self.tasks = tasks.open_tasks(mind) if tasks.begun(mind) and tasks.root(mind) else None

    def look(self, text: str, limit: int = LINKS) -> dict:
        """One thing and its links."""
        ref = refs.parse(self._full(text))
        ours = refs.mine(self.mind, str(ref), service=ref.service)
        if ours is None:
            return self._elsewhere(ref, "It belongs to another mind. Ask that one.")
        ref = ours
        serve = getattr(self, f"_{ref.service}_{ref.kind.replace('-', '_')}", None)
        if serve is None:
            return self._elsewhere(ref, HELD_ELSEWHERE.get(ref.service, "No service here knows that kind of thing."))
        with self.engine.store.reading(), self.tasks.still() if self.tasks else nullcontext():
            title, current, about, links = serve(ref)
        links = [link for link in links if link["to"] != str(ref)]
        links = list({(link["type"], link["to"]): link for link in links}.values())
        return {"schema": SCHEMA, "ref": str(ref), "service": ref.service, "kind": ref.kind, "title": title, "current": current,
                "about": {name: value for name, value in about.items() if value not in (None, [], {}, "")},
                "links": links[:limit], "more": max(0, len(links) - limit)}

    def walk(self, text: str, depth: int = 2, limit: int = 30) -> dict:
        """Everything within a few steps, nearest first, each with the way it was reached."""
        if not 1 <= depth <= 4 or not 1 <= limit <= 200:
            raise ValueError("Walk one to four steps, and at most 200 things.")
        ref = refs.parse(self._full(text))
        start = str(refs.mine(self.mind, str(ref), service=ref.service) or ref)
        reached, ahead, nodes, cut = {start: []}, [start], [], False
        while ahead:
            here = ahead.pop(0)
            node = self.look(here)
            nodes.append({**{name: node.get(name) for name in ("ref", "kind", "title", "current")}, "path": reached[here]})
            cut = cut or bool(node.get("more"))
            if len(reached[here]) == depth:
                continue
            for link in node.get("links", []):
                if link["to"] not in reached:
                    if len(reached) == limit:
                        cut = True
                        break
                    reached[link["to"]] = [*reached[here], {"type": link["type"], "to": link["to"]}]
                    ahead.append(link["to"])
        return {"schema": SCHEMA, "from": start, "depth": depth, "things": nodes, "complete": not cut}

    # --- shared -------------------------------------------------------------------

    def _full(self, text: str) -> str:
        """Accept the short names that people see: a memory key, a task, an agenda item, an enquiry."""
        if refs.written(text):
            return text
        key, _, revision = text.partition("@")
        if key.startswith("task-"):
            return refs.of(self.mind, "task", key, service="jethro")
        if key.startswith("agenda:"):
            return refs.of(self.mind, "question", key)
        for start, kind in (("s-", "thing"), ("r-", "relationship"), ("und-", "undertaking"), ("exam-", "examination")):
            if key.startswith(start):
                return refs.of(self.mind, kind, key, revision or None)
        if key.startswith("meanings__"):
            return refs.of(self.mind, "meaning", key, revision or None, service="mahalath")
        if re.fullmatch("rq[0-9a-f]{24}", key):
            return refs.of(self.mind, "enquiry", key)
        return refs.of(self.mind, "memory", key, revision or None)

    def _elsewhere(self, ref, note) -> dict:
        links = self._used_in(str(ref)) if ref.service == "ed" else []
        return {"schema": SCHEMA, "ref": str(ref), "service": ref.service, "kind": ref.kind, "title": ref.id, "current": None,
                "about": {"held_elsewhere": note}, "links": links, "more": 0}

    def _link(self, kind, to, title, basis, standing="supplied") -> dict:
        return {"type": kind, "to": to, "title": title, "basis": basis, "standing": standing}

    def _memory_link(self, kind, key, revision, basis, standing="supplied"):
        with self.engine.store.indexed() as index:
            now = index.held([key]).get(key)
        try:
            body = retention._body(self.engine, ADMIN, self.tz.Ref("source", retention._record_key(key), revision or now or 1))
            title = body["statement"]
        except (self.tz.Unavailable, ValueError):
            title = "a source that was captured by hand"
        return self._link(kind, refs.of(self.mind, "memory", key, revision or now), title, basis,
                          standing if now == (revision or now) else "supplied, and changed since")

    # --- Abigail ------------------------------------------------------------------

    def _abigail_memory(self, ref):
        tz, engine = self.tz, self.engine
        try:
            latest = engine.latest(READER, MEMORY, "source", ref.id).revision
            record = tz.Ref("source", retention._record_key(ref.id), ref.number or latest)
            body = retention._body(engine, ADMIN, record)
        except tz.Unavailable:
            raise ValueError(f"No memory {ref.id}@{ref.revision or 'latest'}.") from None
        links = [self._memory_link("rests on", key, revision, "named as its ground") for _, key, revision in body["grounds"]]
        links += [self._memory_link(relation.replace("_", " "), key, revision, "recorded when it was kept")
                  for relation, (_, key, revision) in body["relates"]]
        with engine.store.indexed() as index:
            leaning = index.leaning_on(ref.id)
        links += [self._memory_link("is relied on by", key, None, "named there") for key in leaning]
        links += self._in_the_graph(tz.Ref("source", ref.id, latest))
        if record.revision > 1:
            links.append(self._memory_link("follows", ref.id, record.revision - 1, "its earlier revision"))
        if record.revision < latest:
            links.append(self._memory_link("is followed by", ref.id, record.revision + 1, "its later revision"))
        kept = engine.store.log.get_entity("mind", f"source:{record.key}@{record.revision:06d}")["provenance"]["mind_revision"]
        links.append(self._link("was kept in", refs.of(self.mind, "change", str(kept)), f"change {kept} of this mind", "the record log"))
        if self.tasks:
            links += self._citing(ref.id)
            if body["attribution"] not in (None, "self") and (
                    who := self.tasks.identify(body["attribution"])) in self.tasks.held["participants"]:
                links.append(self._jethro_link("was said by", "participant", who, "its attribution"))
        about = {name: body.get(name) for name in ("kind", "attribution", "quote", "context", "useful_when", "pertinence", "concept", "heard_in",
                                                   "retained_at", "by_hand", "withdrawn")}
        return body["statement"], record.revision == latest and not body.get("withdrawn"), about, links

    def _graph(self):
        from .graph import Graph

        return Graph(self.mind)

    def _to(self, ref) -> str:
        """The reference of something that the graph joins."""
        if self.engine.read(ADMIN, ref)["scope"] == "meanings":
            return refs.of(self.mind, "meaning", ref.key, ref.revision, service="mahalath")
        return refs.of(self.mind, {"source": "memory", "relationship": "relationship"}.get(ref.kind, "thing"), ref.key, ref.revision)

    def _in_the_graph(self, ref) -> list[dict]:
        """The relationships that something plays a part in: each as a step to the other end, and as a thing to look at itself."""
        graph, found = self._graph(), []
        for row in graph.relationships(ref)["rows"]:
            mine = "subject" if row["subject"][1] == ref.key else "object" if row["object"][1] == ref.key else None
            whole = refs.of(self.mind, "relationship", row["ref"][1], row["ref"][2])
            if mine:
                other = self.tz.Ref(*row["object" if mine == "subject" else "subject"])
                for account in row["accounts"]:
                    if account["standing"] != "withdrawn":
                        found.append(self._link(account["label"] if mine == "subject" else f"← {account['label']}", self._to(other), graph.title(other), account["meaning"] + (f" (in {account['context']})" if account["context"] else ""),
                                                f"{account['standing']}, as {account['perspective'] or 'nobody in particular'} understands it"))
            found.append(self._link("is an end of" if mine else "is cited by", whole, graph.title(self.tz.Ref(*row["ref"])), "the graph"))
        return found

    def _about_entry(self, kind, ref):
        graph = self._graph()
        now = graph.latest(kind, ref.id)
        if now is None or ref.revision and not (ref.number and ref.number <= now.revision):
            raise ValueError(f"This mind holds no {ref.kind} {ref.id}@{ref.revision or 'latest'}.")
        here = self.tz.Ref(kind, ref.id, ref.number or now.revision)
        steps = [self._link(name, refs.of(self.mind, ref.kind, ref.id, number), f"revision {number}", "the record log")
                 for name, number in (("follows", here.revision - 1), ("is followed by", here.revision + 1)) if 1 <= number <= now.revision]
        return graph, here, here == now, self.engine.read(ADMIN, here), steps

    def _abigail_thing(self, ref):
        graph, here, current, entry, steps = self._about_entry("entity", ref)
        said = entry["attributes"]
        links = self._in_the_graph(here) + steps + [self._memory_link("rests on", *(part if place == 0 else int(part) for place, part in enumerate(text.split("@"))), "named as its ground")
                                                    for text in (said.get("grounds") or "").split("\n") if text.startswith("u-")]
        return said["name"], current, {name: said.get(name) for name in ("description", "aliases", "because", "distinct")}, links

    def _abigail_relationship(self, ref):
        graph, here, current, entry, steps = self._about_entry("relationship", ref)
        ends = [self.tz.Ref(*entry[side]) for side in ("subject", "object")]
        links = [self._link(name, self._to(end), graph.title(end), "the relationship") for name, end in zip(("leads from", "leads to"), ends, strict=False)]
        links += [self._link("rests on" if part == "grounds" else "uses the sense of", self._to(other), graph.title(other), row["label"]) for row in entry["accounts"]
                  for part in ("grounds", "uses") for other in (self.tz.Ref(*(one["ref"] if part == "grounds" else one)) for one in row[part])]
        told = graph.told(entry)
        return graph.title(here), current and entry["status"] != "retired", {"means": told["means"], "retired_because": told.get("retired_because"), "last_change": entry["change"]["because"]}, links + self._in_the_graph(here) + steps

    def _abigail_undertaking(self, ref):
        from .cognition import Cognition

        seen = Cognition(self.mind).find(ref.id)
        links = [self._link("is about", self._to(one), row["is"], "named when it was begun") for row in seen["about"] for one in [self._graph().ref(row["key"], held=False)]]
        links += [self._link("found", self._to(one), self._graph().title(one), row["found"]) for row in seen["found"] for one in (self._graph().ref(key, held=False) for key in row["refs"])]
        if seen.get("task") and self.tasks:
            links.append(self._jethro_link("is weighed as", "task", seen["task"], "it was made one of Abigail's tasks"))
        about = {name: seen.get(name) for name in ("process", "purpose", "state", "found", "next", "waiting", "open_branches", "put_off", "resting", "end", "worked_on_by")}
        return seen["matter"], seen["state"] in ("under way", "resting"), about, links

    def _abigail_examination(self, ref):
        from .scrutiny import Examinations

        held = Examinations(self.mind).show(ref.id)
        links = [self._link("examined", self._to(one), self._graph().title(one), f"the side {name}") for name, row in held["positions"].items() if row.get("memory") for one in [self._graph().ref(row["memory"], held=False)]]
        return held["request"]["matter"], True, {"sides": held["request"]["sides"], **held["result"]["judgement"], "missing": held["result"]["missing"], "deferred": held["result"]["deferred"], "rounds": held["rounds"],
                                                 "standing": held["result"]["standing"]}, links

    def _citing(self, key):
        found = []
        for task in self.tasks.held["tasks"]:
            for text in self.tasks.cited(task):
                named = refs.mine(self.mind, text, "memory")
                if named and named.id == key:
                    found.append(self._jethro_link("gives grounds for", "task", task, "the task cites it"))
        return found

    def _abigail_change(self, ref):
        change = self.engine.store.log.get_entity("mind", f"change:{int(ref.id) if ref.id.isdigit() else 0:012d}")
        if change is None:
            raise ValueError(f"This mind has no change {ref.id}.")
        links = [self._memory_link("wrote", key.removesuffix("-record"), revision, "the record log")
                 for kind, key, revision in change["payload"]["refs"] if kind == "source" and key.endswith("-record")]
        about = {"records_written": len(change["payload"]["refs"]), "moved_from": change["payload"].get("moved_from")}
        for step, name in ((-1, "follows"), (1, "is followed by")):
            number = int(ref.id) + step
            if 0 < number <= self.engine.store.revision():
                links.append(self._link(name, refs.of(self.mind, "change", str(number)), f"change {number}", "the record log"))
        return f"change {ref.id} of this mind", True, about, links

    def _abigail_question(self, ref):
        from .agenda import Agenda, received

        if not received(self.mind):
            raise ValueError("No agenda has been loaded.")
        agenda = Agenda(self.mind)
        item = agenda._known(ref.id)
        shown = agenda.view(item, full=True)
        links = [self._question_link("waits for", other, agenda) for other in shown.get("depends_on") or []]
        links += [self._question_link("is connected to", other, agenda) for other in agenda._connected(item)]
        links += [self._link("was taken up in", refs.of(self.mind, "enquiry", row["enquiry"]), row["outcome"], "the agenda")
                  for row in shown.get("enquiries") or []]
        links += [self._jethro_link("gave rise to", "task", row["task"], "the task names it") for row in shown["work_arising"]]
        about = {name: shown.get(name) for name in ("nature", "state", "reasons", "reopen_when", "source_standing")}
        about["decisions"] = len(agenda.history(item))
        return agenda.items[item]["statement"], True, about, links

    def _question_link(self, kind, item, agenda):
        return self._link(kind, refs.of(self.mind, "question", item), agenda.items[item]["statement"], "the agenda")

    def _enquiries(self):
        from .enquiry import Ed, Enquiry, configured

        return Enquiry(self.mind, Ed(**(configured(self.mind) or {"command": "", "corpus": ""})))

    def _abigail_enquiry(self, ref):
        found = self._enquiries().read(ref.id)
        record = self._enquiries().notebook.job(ref.id)
        links = [self._link("consulted", f"ed:passage:{place}", f"{place}, for “{row['operation']}”", "Ed's own record of the search")
                 for row in found["documents"] for place in row["asked"].get("references", [])]
        if found.get("agenda"):
            links.append(self._link("takes up", refs.of(self.mind, "question", found["agenda"]), found["agenda"], "the enquiry"))
        links += [self._memory_link(f"is remembered as its {part}", key, None, "the enquiry")
                  for part, key in (record.get("memory") or {}).items() if key]
        about = {name: found.get(name) for name in ("purpose", "reading", "alternative", "discriminating", "state", "answer")}
        return found["question"], True, {**about, "claims": found["claims"]}, links

    def _used_in(self, passage: str) -> list[dict]:
        desk = self._enquiries()
        return [self._link("was consulted in", refs.of(self.mind, "enquiry", row["enquiry"]), row["question"], "the enquiry")
                for row in desk.listing() if any(passage == f"ed:passage:{place}" for document in desk.read(row["enquiry"])["documents"]
                                                 for place in document["asked"].get("references", []))]

    # --- Mahalath, over this mind's meanings ----------------------------------------

    def _mahalath_meaning(self, ref):
        try:
            latest = self.engine.latest(READER, "meanings", "entity", ref.id).revision
            row = self.engine.read(READER, self.tz.Ref("entity", ref.id, ref.number or latest))
        except self.tz.Unavailable:
            raise ValueError(f"No meaning {ref.id}.") from None
        number = row["ref"][2]
        links = [self._link(name, refs.of(self.mind, "meaning", ref.id, number + step, service="mahalath"), f"revision {number + step}", "Mahalath")
                 for step, name in ((-1, "follows"), (1, "is followed by")) if 1 <= number + step <= latest]
        attributes = row.get("attributes") or {}
        return attributes.get("label", ref.id), number == latest, attributes, links

    # --- Jethro ---------------------------------------------------------------------

    def _held(self, collection, identifier) -> dict:
        found = self.tasks.held[collection].get(identifier) if self.tasks else None
        if found is None:
            raise ValueError(f"Jethro holds no such record: {identifier}.")
        return found

    def _jethro_link(self, kind, what, identifier, basis, standing="supplied"):
        held = self.tasks.held
        title = {
            "task": lambda: held["tasks"][identifier]["statement"], "intent": lambda: held["intents"][identifier]["statement"],
            "outcome": lambda: held["outcomes"][identifier]["statement"],
            "participant": lambda: held["participants"][identifier]["name"],
            "result": lambda: (held["results"].get(identifier) or held["runs"].get(identifier))["summary"],
            "process": lambda: held["definitions"][identifier].get("process_name") or identifier,
        }[what]()
        return self._link(kind, refs.of(self.mind, what, identifier, service="jethro"), title, basis, standing)

    def _cites(self, text, basis, kind="rests on"):
        named = refs.mine(self.mind, text, "memory")
        if named:
            return self._memory_link(kind, named.id, named.number, basis)
        state, why = refs.verify(self.mind, text)
        title = refs.parse(text).id
        if refs.mine(self.mind, text, "question"):
            from .agenda import Agenda, received

            title = Agenda(self.mind).items.get(title, {}).get("statement", title) if received(self.mind) else title
        return self._link(kind, str(refs.parse(text)), title, basis, "supplied" if state == refs.VERIFIED else f"{state}: {why}")

    def _jethro_task(self, ref):
        task = self._held("tasks", ref.id)
        card, held = self.tasks.engine.navigate(ref.id, history_limit=30), self.tasks.held
        links = [self._cites(text, "cited by the task") for text in self.tasks.cited(ref.id)]
        links += [self._cites(text, "named when it was suggested", "arose from") for text in self.tasks.arose_from(ref.id)]
        for question in self.tasks.questions(ref.id):
            links += [self._cites(text, row["because"], "is in question because of") for row in question["reasons"] for text in row["evidence"]
                      if refs.written(text)]
        for row in card["purpose"]:
            what = "intent" if "intent_id" in row else "outcome"
            links.append(self._jethro_link("serves" if what == "intent" else "is enough when", what, row[f"{what}_id"], row["reason"]))
        links += [self._jethro_link("is undertaken by" if row["role"] == "undertaken" else "is suggested to", "participant",
                                    row["participant_id"], row["reason"],
                                    "supplied" if row["role"] == "undertaken" else "a suggestion, and not a commitment")
                  for row in card["participants"]]
        names = {("depends_on", "out"): "waits for", ("depends_on", "in"): "is waited for by", ("part_of", "out"): "is part of",
                 ("part_of", "in"): "has the part", ("succeeds", "out"): "follows", ("succeeds", "in"): "is followed by"}
        links += [self._jethro_link(names.get((row["kind"], row["direction"]), row["kind"].replace("_", " ")), "task", row["task_id"],
                                    row["reason"]) for row in card["related_tasks"]]
        links += [self._jethro_link("produced", "result", row["id"], row["reason"], "supplied" if row["establishes_outcome"]
                                    else "carried out, which does not say that it was enough")
                  for row in card["evidence"] if row["kind"] != "understanding"]
        links += [self._jethro_link("is realised by the process", "process", row["definition_id"], row["reason"])
                  for row in card["realising_processes"]]
        about = {"standing": self.tasks.standing(ref.id), "basis": task["basis"], "origin": task["origin"]["note"],
                 "why": [{"to": row["context"]["participant"], "status": row["status"], "because": row["because"], "respects": row["respects"]}
                         for row in card["pertinence"]],
                 "reconsider": [{"because": note["because"], "evidence": note["evidence"], "path": note["path"]} for note in card["reconsiderations"]],
                 "aspects": [row["aspect"] for row in card["aspects"]], "worded_before": self.tasks.wordings(ref.id)[1:],
                 "enough_for": [row["scope"] for row in card["sufficiency"] if row["status"] == "realised"],
                 "executions": [{"by": held["participants"][row["participant_id"]]["name"], "status": row["status"], "at": row["at"]}
                                for row in card["executions"]],
                 "history": [{"at": row["at"], "what": row["kind"], "because": row["reason"]} for row in card["history"]]}
        return task["statement"], self.tasks.standing(ref.id) not in ("set aside", "declined"), about, links

    def _related(self, kind, identifier, name, what="task"):
        return [self._jethro_link(name, what, rel["source"], rel["reason"]) for rel in self.tasks.held["relationships"].values()
                if rel["kind"] == kind and rel["target"] == identifier and rel["status"] == "active"]

    def _jethro_intent(self, ref):
        intent = self._held("intents", ref.id)
        links = [self._jethro_link("is fulfilled when", "outcome", key, "the outcome names it")
                 for key, row in self.tasks.held["outcomes"].items() if row["intent_id"] == ref.id]
        links += self._related("serves_intent", ref.id, "is served by")
        return intent["statement"], True, {"holder": intent.get("holder")}, links

    def _jethro_outcome(self, ref):
        outcome = self._held("outcomes", ref.id)
        links = [self._jethro_link("fulfils", "intent", outcome["intent_id"], "the outcome names it")]
        return outcome["statement"], True, {}, links + self._related("contributes_to_outcome", ref.id, "is brought about by")

    def _jethro_participant(self, ref):
        who = self._held("participants", ref.id)
        links = self._related("undertaken_by", ref.id, "has undertaken") + self._related("proposed_for", ref.id, "has been offered")
        return who["name"], True, {"kind": who["kind"]}, links

    def _jethro_result(self, ref):
        kind = "results" if self.tasks and ref.id in self.tasks.held["results"] else "runs"
        row = self._held(kind, ref.id)
        links = [self._jethro_link("came from", "task", row["task_id"], "Jethro")]
        seen = next((item for item in self.tasks.results(row["task_id"]) if item["id"] == ref.id), None)
        links += [self._cites(text, "named when it was reported") for text in (seen or row).get("evidence") or [] if refs.written(text)]
        if row.get("reported_by"):
            links.append(self._jethro_link("was reported by", "participant", row["reported_by"], "Jethro"))
        return row["summary"], seen is not None, {"at": row["at"], "judged": seen["status"] if seen else "taken back, as a mistake"}, links

    def _jethro_process(self, ref):
        row = self._held("definitions", ref.id)
        about = {"plan": row.get("plan_id"), "revision": row.get("plan_revision"),
                 "steps": [step.get("name") or step.get("id") for step in row.get("steps") or []], "owner": "Deborah defines it"}
        return row.get("process_name") or ref.id, True, about, self._related("realised_by", ref.id, "realises")


def shown(node: dict) -> str:
    """A node for a person to read in a terminal."""
    if "things" in node:
        lines = [f"Within {node['depth']} steps of {node['from']}"]
        for thing in node["things"]:
            way = " > ".join(step["type"] for step in thing["path"])
            lines.append(f"{'  ' * len(thing['path'])}{thing['title']}" + (f"   [{way}]" if way else ""))
            lines.append(f"{'  ' * len(thing['path'])}  {thing['ref']}")
        return "\n".join(lines + ([] if node["complete"] else ["There is more. Raise --limit, or start from one of these."]))
    lines = [node["title"], f"  {node['ref']}" + ("" if node["current"] is not False else "   (no longer current)")]
    for name, value in node["about"].items():
        lines.append(f"  {name.replace('_', ' ')}: {value if isinstance(value, (str, int)) else json.dumps(value, ensure_ascii=False)}")
    for link in node["links"]:
        doubt = "" if link["standing"] == "supplied" else f"   ({link['standing']})"
        lines += [f"- {link['type']}: {link['title']}{doubt}", f"    {link['to']}"]
    return "\n".join(lines + ([f"and {node['more']} more"] if node["more"] else []))
