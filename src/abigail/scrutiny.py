"""Examining what every side of something that does not fit takes for granted, over as many sessions as it takes.

Milcah says what such an examination has to contain, and refuses one that is uneven, puts a premise down to somebody who did not state it, or
concludes from numbers, consensus or wishes. The model thinks. Here the rounds are kept, and what they find goes into the graph: each
position, premise and standard as a thing, and the tension between the positions as a relationship whose meaning changes as it is understood
better. So a premise that two disputes share is one premise, and what a change to it bears on can be followed.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from . import refs, retention
from .cognition import SCOPE, named, reasoner
from .graph import MOST_RELATIONS, MOST_THINGS, Graph, made, normalised

METAPHYSICAL = ("existence", "access")  # what there is and what can be reached. The rest is about knowing, meaning and worth
KNOWING = ("inference", "method", "proof", "local support", "regional coherence", "global coherence")
TENSION = {"distinguished": "speaks of something else than", "reconciled": "is held together with", "one side better supported": "is at odds with", "both undermined": "is at odds with", "open": "is at odds with"}


def _milcah(mind):
    import os

    from .optional import MILCAH, _load

    named = os.environ.get("ABIGAIL_M2_MILCAH_ROOT") or mind.configured().get("suppliers", {}).get("milcah")
    if not named:
        raise ValueError("This mind has no Milcah. Run 'abigail setup'.")
    return _load("milcah.scrutiny", Path(named), MILCAH)

OWN = "usual answer of a language model"


class Examinations:
    def __init__(self, mind):
        self.mind, self.graph = mind, Graph(mind)
        self.tz, self.engine, self.store = self.graph.tz, self.graph.engine, self.graph.engine.store

    def _read(self, key: str) -> tuple:
        key = refs.parse(key).id if refs.written(key) else key.partition("@")[0]
        ref = self.graph.latest("source", key, SCOPE) if retention.KEY.fullmatch(key) and key.startswith("exam-") else None
        if ref is None:
            raise ValueError(f"There is no examination {key[:60]!r}.")
        return ref, json.loads(self.graph.entry(ref)["text"])

    def listing(self) -> list[dict]:
        found = []
        for key in self.store.keys("source", SCOPE):
            if key.startswith("exam-"):
                ref, held = self._read(key)
                result = held["result"]
                found.append({"examination": f"{key}@{ref.revision}", "matter": held["request"]["matter"], "finished": bool(result and result["finished"]), "outcome": (result["judgement"].get("outcome") or {}).get("state") if result else None,
                              "rounds": [{**row, "by": named(self.mind, row["by"])} for row in held["rounds"]], "missing": result["missing"] if result else ["all of it"], "deferred": len(result["deferred"]) if result else 0})
        return found

    def show(self, key: str) -> dict:
        ref, held = self._read(key)
        return {"examination": f"{ref.key}@{ref.revision}", **held, "rounds": [{**row, "by": named(self.mind, row["by"])} for row in held["rounds"]]}

    def examine(self, turn: str, matter: str | None = None, sides: list | None = None, examination: str | None = None, judgement: dict | None = None, depth: int = 3) -> dict:
        """Without a judgement: what the examination has to contain. With one: a round of it, checked, kept, and put into the graph."""
        milcah = _milcah(self.mind)
        if examination:
            prior, held = self._read(examination)
            request, positions, earlier, rounds = held["request"], held["positions"], held["result"], held["rounds"]
        else:
            request, positions = self._request(matter, sides, depth)
            if errors := milcah.check_request(request):
                raise ValueError(" ".join(errors))
            key = "exam-" + hashlib.sha256(json.dumps([normalised(request["matter"]), *sorted(normalised(side["claims"]) for side in request["sides"])]).encode()).hexdigest()[:16]
            prior, earlier, rounds = self.graph.latest("source", key, SCOPE), None, []
            if prior is not None:
                held = json.loads(self.graph.entry(prior)["text"])
                if held["request"] != request:
                    request, positions = held["request"], held["positions"]
                earlier, rounds = held["result"], held["rounds"]
        name = prior.key if prior is not None else key
        if judgement is None:
            if prior is None:  # it can be gone on with by its key from here on, also by another session
                self._save(turn, key, {"request": request, "positions": positions, "result": None, "rounds": []}, None)
            guide = milcah.guide(request, earlier)
            return {"examination": name, "status": "finished before" if earlier and earlier["finished"] else "carry on" if earlier else "begin", "sides": request["sides"], **guide,
                    "then": "Work it out, and send it as judgement with this examination or the same matter and sides. It can be done in several rounds. Each sound round is kept."}
        result = milcah.examine(request, judgement, earlier)
        if not result["accepted"]:
            return {"examination": name, "status": "put right first", "problems": result["problems"][:12], "note": "Nothing of this round was kept."}
        rounds = [*rounds, {"by": reasoner(self.mind), "at": _now(), "finished": result["finished"], "outcome": (result["judgement"].get("outcome") or {}).get("state")}]
        body = {"request": request, "positions": positions, "result": result, "rounds": rounds}
        kept = self._save(turn, name, body, prior)
        placed = self._into_graph(turn, name, kept, body)
        return {"examination": kept, "status": "finished" if result["finished"] else "kept, and not finished", "missing": result["missing"], "deferred": result["deferred"], "notes": result["notes"],
                "coverage": result["coverage"], "distinct_sources": result["distinct_sources"], "standing": result["standing"], "in_the_graph": placed}

    def _request(self, matter, sides, depth) -> tuple[dict, dict]:
        if not isinstance(sides, list):
            raise ValueError("Give matter and sides, or the examination to go on with.")
        plain, positions = [], {}
        for side in sides:
            if not isinstance(side, dict) or set(side) - {"id", "holder", "claims", "memory"}:
                raise ValueError("Each side has id and claims, and may have holder and memory.")
            row = {name: side[name] for name in ("id", "holder", "claims") if side.get(name)}
            about: dict = {}
            if side.get("memory"):
                ref = self.graph.ref(side["memory"])
                record = self.graph.latest("source", retention._record_key(ref.key), retention.UNDERSTANDING)
                if ref.kind != "source" or record is None:
                    raise ValueError("memory names a retained memory.")
                body = retention._body(self.engine, self.graph.admin, record)
                row.setdefault("claims", body.get("quote") or body["statement"])
                about = {"memory": f"{ref.key}@{record.revision}", "said_by": None if body["attribution"] == "self" else body["attribution"]}
                if about["said_by"]:
                    row.setdefault("holder", about["said_by"])
            elif row.get("claims"):
                about = self._told_in(row["claims"], row.get("holder"))
            plain.append(row)
            positions[row.get("id")] = {**about, "holder": row.get("holder")}
        return {"matter": matter, "sides": plain, "depth": depth}, positions

    def _told_in(self, claims: str, holder: str | None) -> dict:
        """The memory whose exact words a side repeats, if there is one. It is the side's own only if it was said by its holder, and not told of them."""
        from .attention import lately

        said = normalised(claims).rstrip(".")
        for row in lately(self.mind, 40):
            if row["attribution"] != "self" and said and said in normalised(row.get("quote") or ""):
                own = not row.get("reported_source") and holder and holder.casefold() == row["attribution"].casefold()
                return {"memory": f"{row['key']}@{row['revision']}", "said_by": row["attribution"] if own else None}
        return {}

    def _save(self, turn, key, body, prior) -> str:
        from .interactive import ADMIN, exclusive_lock

        with exclusive_lock(self.mind.home / "authority.lock"):
            if self.mind.paused.exists():
                raise ValueError("This mind is paused.")
            if retention._visible_turn(self.mind, turn) is None:
                raise ValueError("Use the current turn reference from the trusted prompt hook.")
            text = json.dumps(body, ensure_ascii=False, sort_keys=True)
            if len(text.encode()) > 60_000:
                raise ValueError("This examination has no more room. Finish it with what it has, and examine what is left as a matter of its own.")
            try:
                with self.engine.edit(ADMIN, self.engine.revision(ADMIN, SCOPE)) as change:
                    ref = change.source(key, SCOPE, text, prior=prior)
            except self.tz.Conflict:
                raise ValueError("Somebody else has gone on with this in the meantime. Read it again first.") from None
        retention._kept(self.mind, turn)
        return f"{ref.key}@{ref.revision}"

    # --- into the graph --------------------------------------------------------------------------

    def _into_graph(self, turn, name, kept, body) -> dict:
        """The positions, premises, standards and distinctions as things, joined by relationships that say what they are to each other."""
        request, judgement, positions = body["request"], body["result"]["judgement"], body["positions"]
        things, relations, because = [], [], f"Found in the examination {kept}."
        grounds = [row["memory"] for row in positions.values() if row.get("memory")]
        for side in request["sides"]:
            about = positions[side["id"]]
            things.append({"as": side["id"], "_key": made("s", name, "side", side["id"]), "_role": "position", "name": f"Position: {side['claims']}"[:160], "description": side["claims"][:1500], "because": f"A side of: {request['matter']}"[:600],
                           "grounds": [about["memory"]] if about.get("memory") else [], "distinct_because": f"It is a side in {name}."})
            if side.get("holder"):
                relations.append(self._held_by(name, side, about, because))
        by_id = {row["id"]: row for row in judgement["premises"]}
        for row in judgement["premises"]:
            things.append({"as": row["id"], "_key": made("s", "premise", normalised(row["says"])), "_role": "premise", "name": row["says"][:160], "description": row["says"][:1500],
                           "because": f"Something that was examined needs it. {because}", "grounds": grounds, "distinct_because": "It is a premise in these words."})
            under = row["under"]
            relations.append({"_key": made("r", name, "under", row["id"], under), "from": row["id"], "to": under, "label": "is taken for granted by" if under in positions else "is what this rests on:",
                              "meaning": f"It is about {row['about']}. If it is not so: {row['otherwise']}", "because": because, "carries": "to the second", "grounds": grounds,
                              "standing": "held" if row["basis"] == "stated" else "inferred", **({} if row["basis"] == "stated" else {"how_sure": row["how_sure"][:600]})})
            entry = "s-premises" if row["about"] in METAPHYSICAL else "s-standards" if row["about"] in KNOWING else None
            if entry:
                relations.append({"_key": made("r", made("s", "premise", normalised(row["says"])), entry), "from": row["id"], "to": entry, "label": f"is a premise about {row['about']}, listed among",
                                  "meaning": "It was found to be taken for granted somewhere. That says nothing of whether it is so.", "because": "It is about " + row["about"] + ".", "standing": "held", "grounds": grounds})
            if row["end"] == "repeats" and row["repeats"] in by_id:
                relations.append({"_key": made("r", name, "repeats", row["id"]), "from": row["id"], "to": row["repeats"], "label": "comes round again to", "meaning": row["because"], "because": because, "carries": "both ways", "standing": "held", "grounds": grounds})
        for row in judgement["standards"]:
            key = f"standard of {row['side']}"
            things.append({"as": key, "_key": made("s", "standard", normalised(row["standard"])), "_role": "standard", "name": row["standard"][:160], "description": f"It can establish: {row['establishes']} It cannot: {row['cannot']}"[:1500], "because": because, "grounds": grounds,
                           "distinct_because": "It is a standard in these words."})
            relations += [{"_key": made("r", name, "standard", row["side"]), "from": row["side"], "to": key, "label": "judges by", "meaning": f"Applied to itself: {row['on_itself']} Applied to the others: {row['on_the_others']}"[:3900], "because": because,
                           "standing": "inferred", "how_sure": "It is drawn from how the position argues.", "grounds": grounds},
                          {"_key": made("r", made("s", "standard", normalised(row["standard"])), "s-standards"), "from": key, "to": "s-standards", "label": "is a standard listed among", "meaning": "Something was judged by it here.", "because": because, "standing": "held", "grounds": grounds}]
        for row in judgement["distinctions"]:
            names = [f"distinct: {text}" for text in row["between"]]
            things += [{"as": as_, "_key": made("s", "concept", normalised(text)), "_role": "distinction", "name": text[:160], "description": text[:1500], "because": because, "grounds": grounds, "distinct_because": "It is told apart in these words."} for as_, text in zip(names, row["between"], strict=False)]
            relations.append({"_key": made("r", name, "distinct", *sorted(map(normalised, row["between"]))), "from": names[0], "to": names[1], "label": "is not the same as", "meaning": row["why"], "standing": "held", "grounds": grounds,
                              "because": because + (f" They were run together in “{row['run_together_in']}”." if row.get("run_together_in") else "")})
        relations += self._tension(name, kept, request, judgement, grounds)
        return self._keep(turn, things, relations)

    def _held_by(self, name, side, about, because) -> dict:
        """Whose position it is. It is theirs only if a memory holds their words. Otherwise it is how Abigail understands them."""
        who = OWN if side["holder"].casefold().split()[0] in ("i", "me", "my", "mine", "own") else side["holder"]  # a model speaking of itself
        row = {"_key": made("r", name, "holder", side["id"]), "from": side["id"], "to": f"who:{who}", "label": "is put forward by", "because": because}
        if about.get("said_by") and about["said_by"].casefold() == side["holder"].casefold():
            return {**row, "meaning": f"They said: {side['claims']}"[:3900], "holder": about["said_by"], "grounds": [about["memory"]]}
        return {**row, "meaning": "This is how the position is understood here. It is not a quotation, and they have not confirmed it.", "standing": "candidate", "how_sure": "Only as sure as this account of the position is faithful."}

    def _tension(self, name, kept, request, judgement, grounds) -> list[dict]:
        """How the sides stand to each other. Its meaning is revised as the examination goes on, and every earlier meaning stays readable."""
        outcome, found = judgement.get("outcome"), []
        first, *others = [side["id"] for side in request["sides"]]
        state = outcome["state"] if outcome else "open"
        meaning = f"{request['matter']} " + (f"As examined so far ({state}): {outcome['account']}" + (f" Open: {outcome['remains']}" if outcome.get("remains") else "") + (f" It would be settled by: {outcome['would_settle']}" if outcome.get("would_settle") else "")
                                             if outcome else "It is being examined.")
        for other in others:
            tension = f"tension {first} {other}"
            found.append({"as": tension, "_key": made("r", name, "tension", first, other), "from": first, "to": other, "label": TENSION[state], "meaning": meaning[:3900], "because": f"Round kept as {kept}.", "carries": "both ways",
                          "standing": "unresolved" if state == "open" else "held", "grounds": grounds})
            found.append({"_key": made("r", name, "dissonance", first, other), "from": tension, "to": "s-dissonance", "label": "is listed among", "meaning": f"It was taken up as something that does not fit: {request['matter']}"[:3900], "because": "It was examined.", "standing": "held", "grounds": grounds})
        return found

    def _keep(self, turn, things, relations) -> dict:
        """In as many changes as it takes, each whole in itself. Keys are the same each time, so a further round revises and does not repeat."""
        unique = list({row["_key"]: row for row in things}.values())
        named = {row["as"]: row["_key"] for row in things}
        kept: dict[str, str] = {}
        for at in range(0, len(unique), MOST_THINGS):
            done = self.graph.keep(turn, unique[at:at + MOST_THINGS])
            kept |= {key.partition("@")[0]: key for key in done["keys"].values()}
        for at in range(0, len(relations), MOST_RELATIONS):
            batch = relations[at:at + MOST_RELATIONS]
            # A tension may have been kept with the last batch, so whatever this one names is given by its key.
            local = {row["as"]: row["_key"] for row in relations[:at] if row.get("as")}
            here = {row.get("as") for row in batch}
            self.graph.keep(turn, [], [{**row, **{end: named.get(row[end]) or (row[end] if row[end] in here else local.get(row[end], row[end])) for end in ("from", "to")}} for row in batch])
        return {"things": len(unique), "relationships": len({row["_key"] for row in relations}), "look_at": [f"{row['_key']}" for row in relations if row.get("as")][:3]}


def _now() -> str:
    from .exchange import _now

    return _now()


GUIDANCE = """
When something material does not fit, and also when something only seems odd against what you were trained on, look at what is taken for granted on every side: about what there is, what can be reached or observed, what may be
concluded, and what would count as showing it. Your own usual answer is a side, and so is the objection. Use scrutiny_examine: first without a judgement, to be told what it needs, and then with your work. That something was not
observed is not that it cannot be, nor that it is not there. That a method leaves something out does not show that it is not. A proof holds given its axioms, and support in some cases is not support in all. No finite
examination shows that everything holds together, so do not ask that of anyone. How many hold something, and what someone would like, settle nothing."""


def tools(capability, mind) -> tuple[list, dict]:
    text = {"type": "string"}
    side = {"type": "object", "properties": {"id": text, "holder": {"type": "string", "description": "Whose position it is, such as a name or 'usual answer of a language model'"}, "claims": {"type": "string", "description": "In their own words where there are any"},
                                             "memory": {"type": "string", "description": "The key of a memory that holds it"}}, "required": ["id"], "additionalProperties": False}
    declared = [capability("scrutiny_examine", "Examine what each side of something that does not fit takes for granted, all by the same measures. Without judgement it says what is needed, and how far an earlier session got. With judgement it checks and keeps a round. "
                           "Premises, standards and distinctions go into the graph.", input_schema={"type": "object", "properties": {
                               "turn": text, "matter": {"type": "string", "description": "What does not fit, put exactly"}, "sides": {"type": "array", "items": side}, "examination": {"type": "string", "description": "To go on with one"},
                               "judgement": {"type": "object", "description": "premises, standards, distinctions, assessments and outcome, in the form that was given"}, "depth": {"type": "integer"}}, "required": ["turn"], "additionalProperties": False})]

    def examine(**arguments):
        try:
            return Examinations(mind).examine(**arguments)
        except (ValueError, TypeError) as error:
            return {"status": "refused", "reason": str(error)[:600]}
        except Exception as error:
            if type(error).__name__ not in ("Bounds", "ContractViolation", "Unavailable", "Conflict"):
                raise
            return {"status": "refused", "reason": f"{type(error).__name__}: {error}"[:600]}

    return declared, {"abigail.scrutiny_examine": examine}
