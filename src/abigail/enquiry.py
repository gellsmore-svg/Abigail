"""A grounded enquiry into the biblical text, conducted inside an ordinary host session.

Ed supplies text, wording and grammar, and keeps its own record of every search. This module
keeps what Abigail makes of it: the question, the exact passages relied on, the position, what
counts against it, and what should reopen it. The records are those of ``research_store``.
No model is called here. The host's own model does the thinking.

Shared wording is a reason to look. It is never enough to support a position.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
from datetime import UTC, datetime

from . import retention
from .agenda import Agenda, received
from .boundary import Unavailable, require
from .files import read_json
from .intent_store import module
from .interactive import ADMIN
from .research_boundary import HARD_LIMITS, validate_candidate
from .research_store import SCOPE, Notebook
from .research_work import _screen_public, _scrutiny

OPERATIONS = ("passages", "stated", "word", "together", "resembling", "parallels")
ACTIONS = ("open", "consult", "conclude", "read")
CONSULTATIONS = 16  # for one enquiry, before it has to be concluded or reopened
VERSES = 60
SHOWN = 40
TEXT = 14_000
SOURCES = {"oshb-wlc": "Westminster Leningrad Codex", "scr1894": "Scrivener 1894"}
REFERENCE = re.compile(r"([1-3]?[A-Z][A-Za-z]+)\.(\d+)(?:\.(\d+)(?:-(\d+))?)?")
RELATED = ("parallel", "aligned", "externally_proposed")  # how Ed knows it, when no verse says it


def configured(mind) -> dict | None:
    """How to reach Ed, as recorded by setup."""
    return read_json(mind.profile).get("ed")


class Ed:
    """Ed's documented command line. It runs as its own program on its own store."""

    def __init__(self, command: str, corpus: str):
        self.command, self.corpus = command, corpus

    def __call__(self, operation, *, given=None, **options):
        command = [self.command, "research", operation]
        for name, value in options.items():
            command += [f"--{name}", value]
        if given is not None:
            command += ["--actor", "abigail", "--file", "-"]
        done = subprocess.run(command, input=json.dumps(given) if given is not None else "", text=True,
                              capture_output=True, timeout=180, env={**os.environ, "ED_CORPUS": self.corpus})
        if done.returncode:
            raise ValueError("Ed refused: " + (done.stderr.strip().splitlines() or ["no reason given"])[-1][:300])
        return json.loads(done.stdout)


def _plain(reference: str) -> str:
    book, _, rest = reference.partition(".")
    return f"{book} {rest.replace('.', ':')}"


def _parse(reference: str):
    match = REFERENCE.fullmatch(reference.strip())
    if not match:
        raise ValueError(f"Write a reference as John.15.4, John.15.1-8 or John.15, not {reference[:40]!r}.")
    book, chapter, first, last = match.groups()
    return book, int(chapter), int(first) if first else None, int(last or first) if first else None


def _verses(reference: str) -> list[str]:
    book, chapter, first, last = _parse(reference)
    if first is None:
        raise ValueError("Name the verses.")
    return [f"{book}.{chapter}.{verse}" for verse in range(first, last + 1)]


class Enquiry:
    """One mind's enquiries, with Ed as the source of evidence."""

    def __init__(self, mind, ed: Ed):
        self.mind, self.ed = mind, ed
        self.notebook = Notebook(mind)

    # --- asking -------------------------------------------------------------------

    def open(self, question, purpose, scope, reading, alternative, discriminating, reopen_when, turn,
             quote=None, agenda=None):
        """Record the question and what would tell two readings apart, before any evidence is seen."""
        if self.mind.paused.exists() or retention._visible_turn(self.mind, turn) is None:
            return {"status": "refused", "reason": "Use the current turn reference from the trusted prompt hook."}
        budget = {"queries": CONSULTATIONS, "fetches": 0, "model_calls": 1, "retries": 0, "elapsed_seconds": 600}
        job = self.notebook.open_brief({
            "question": question, "purpose": purpose, "scope": scope, "reading": reading, "alternative": alternative,
            "discriminating": discriminating, "source_kinds": "The biblical text, its wording and grammar, from Ed",
            "stopping": [reopen_when], "private_note": "", "label": "live", "budget": budget,
        }, {**HARD_LIMITS, "queries": CONSULTATIONS})
        if agenda is not None:
            agenda = Agenda(self.mind)._known(agenda) if received(self.mind) else None
        record = self.notebook.job(job)
        if "ed" in record:
            return {"status": "already open", "enquiry": job, **self._summary(record)}
        kept = retention.retain(self.mind, question, "question", "speaker" if quote else "self",
                                {"intentionality": purpose}, turn=turn, quote=quote,
                                context=f"Taken up in enquiry {job}.")
        record["ed"] = {"sessions": []}
        record["agenda"] = agenda
        record["memory"] = {"question": kept["reference"][1] if "reference" in kept else None}
        self.notebook.save(record)
        self._tell_agenda(record, "taken up", "in progress", reopen_when)
        return {"status": "open", "enquiry": job, "question_in_memory": kept,
                "next": "Consult Ed for the passages that bear on each reading, including what could count against yours."}

    def _session(self, record) -> str:
        """The open Ed session for this enquiry. A later search continues the earlier session."""
        sessions = record["ed"]["sessions"]
        if sessions and not sessions[-1]["closed"]:
            return sessions[-1]["id"]
        asked = {"label": self.notebook.public_brief(record["id"])["question"],
                 "external": {"system": "abigail", "inquiry_id": record["id"]}}
        if sessions:
            asked["parent"] = sessions[-1]["id"]
        opened = self.ed("inquiry_open", given=asked)
        sessions.append({"id": opened["session_id"], "closed": False, "data": opened["data"], "tools": opened["tools"]})
        self.notebook.save(record)
        return opened["session_id"]

    def _run(self, session, operation, parameters):
        found = self.ed("inquiry_run", given={"operation": operation, "parameters": parameters}, session=session)
        return found["result"], {"session": session, "number": found["number"], "operation": operation,
                                 "parameters": parameters, "digest": found["kept"]["digest"]}

    # --- evidence -----------------------------------------------------------------

    def consult(self, enquiry, operation, references=None, word=None, roles=None):
        """Put one question about the text to Ed, and keep the answer with its exact source."""
        record = self.notebook.job(enquiry)
        if operation not in OPERATIONS:
            raise ValueError("operation must be one of: " + ", ".join(OPERATIONS))
        if record["status"] == "published" and record["position_standing"] == "current":
            record = self._reopen(record)
        if record["spent"]["queries"] >= record["budget"]["queries"]:
            return {"status": "refused", "reason": "This enquiry has used its consultations. Conclude it, or say what is missing."}
        session = self._session(record)
        kept = []
        for part in self._gather(session, operation, references or [], word, roles or {}):
            kept.append(self._keep(enquiry, part))
        record = self.notebook.job(enquiry)
        record["spent"]["queries"] += 1
        self.notebook.save(record)
        return {"status": "consulted", "documents": kept,
                "consultations_left": record["budget"]["queries"] - record["spent"]["queries"]}

    def _gather(self, session, operation, references, word, roles):
        """Yield one document for each work, so that two works can count as two witnesses."""
        if operation == "passages":
            require(references)
            wanted = {}
            for item in references:
                book, chapter, first, last = _parse(item)
                wanted.setdefault((book, chapter), []).append((first, last))
            for (book, chapter), spans in wanted.items():
                yield self._passage(session, book, chapter, spans)
        elif operation == "stated":
            books = {}
            for item in references:
                for verse in _verses(item):
                    books.setdefault(verse.split(".")[0], []).append(verse)
            require(books and sum(map(len, books.values())) <= 30)
            for verses in books.values():
                yield self._stated(session, verses)
        elif operation == "word":
            require(len(references) == 1 and word)
            yield self._word(session, references[0], word)
        elif operation == "together":
            yield self._together(session, roles)
        elif operation == "resembling":
            yield self._resembling(session, [verse for item in references for verse in _verses(item)])
        else:
            require(len(references) == 1)
            yield self._parallels(session, references[0])

    @staticmethod
    def _part(operation, asked, lines, basis, queries, works, caution=""):
        text = "\n".join([*lines, *([caution] if caution else [])])
        if len(text) > TEXT:
            raise ValueError("That is more than one consultation can hold. Ask for fewer verses.")
        return {"operation": operation, "asked": asked, "text": text, "basis": basis, "queries": queries,
                "works": sorted(set(works))}

    def _passage(self, session, book, chapter, spans):
        english, first_query = self._run(session, "explore chapter", {"edition": "bsb", "reference": f"{book}.{chapter}"})
        rows = [row for row in english["verses"] if any(
            first is None or first <= int(row["reference"].rsplit(".", 1)[1]) <= last for first, last in spans)]
        if not rows or len(rows) > VERSES:
            raise ValueError(f"Ask for 1 to {VERSES} verses that are in {book} {chapter}.")
        places = list(dict.fromkeys(source for row in rows for source in row["source_references"]))
        original, second_query = self._run(session, "verses", {"references": places})
        words = {row["reference"]: row["words"] for row in original["verses"]}
        lines = []
        for row in rows:
            lines.append(f"{_plain(row['reference'])}  {row['text']}  [Berean Standard Bible]")
            for source in row["source_references"]:
                found = words.get(source) or []
                if found:
                    edition = SOURCES.get(found[0]["occurrence_id"].split(":")[1], found[0]["occurrence_id"].split(":")[1])
                    number = "" if source == row["reference"] else f" {_plain(source)},"
                    lines.append(f"    {' '.join(item['surface'] for item in found)}  [{number} {edition}]".replace("[ ", "["))
        asked = {"references": [f"{book}.{chapter}" + ("" if first is None else f".{first}-{last}") for first, last in spans]}
        return self._part("passages", asked, lines, "text", [first_query, second_query], [book])

    def _stated(self, session, verses):
        lines, queries, known = [], [], set()
        for verse in verses:
            found, query = self._run(session, "relationships", {"reference": verse})
            queries.append(query)
            for item in found["relationships"]:
                known.add(item["known_by"])
                who = "; ".join(f"{part['is'].split(':', 1)[-1]} ({part['role']})" for part in item["participants"])
                lines.append(f"{_plain(verse)}: {item['statement']} [{item['known_by'].replace('_', ' ')}; "
                             f"{item['type']}: {who}; {item['acceptance']} in Ed; {item['revision']}]")
        lines = list(dict.fromkeys(lines)) or ["Ed records no relationship stated by " + ", ".join(map(_plain, verses)) + "."]
        return self._part("stated", {"references": verses}, lines,
                          "stated" if known and not known & set(RELATED) else "lexical", queries,
                          [verse.split(".")[0] for verse in verses],
                          "Ed's wording of what the verses say. It is not a second witness beside them.")

    def _word(self, session, reference, word):
        found, first_query = self._run(session, "verses", {"references": [reference]})
        place = next((item for row in found["verses"] for item in row["words"] if item["surface"] == word), None)
        if place is None:
            raise ValueError("Give the Hebrew or Greek word exactly as the passage prints it.")
        result, query = self._run(session, "explore word", {
            "occurrence": place["occurrence_id"], "kinds": ["same_lexical_id"], "limit": SHOWN})
        item = result["occurrences"][0]
        supplied = item["supplied_reference"]
        others = item["related"]["same_lexical_id"]
        lines = [f"{_plain(reference)} {word}: {item['lexical_id']}, {', '.join(item['grammar']['features'])}"]
        lines += [f"Gloss here: {row['gloss']} [{row['source']}]" for row in supplied["contextual_glosses"]]
        lines += [f"Dictionary: {row['headword']}, {row['definition']} [{row['source']}]" for row in supplied["definitions"]]
        places = list(dict.fromkeys(_plain(row["reference"]) for row in others.get("items", [])))
        lines.append(f"The same word in {others.get('total', 0)} other places, of which {len(places)} listed: " + "; ".join(places))
        return self._part("word", {"references": [reference], "word": word}, lines, "lexical", [first_query, query],
                          [reference.split(".")[0]], "The same word can be used in different senses.")

    def _together(self, session, roles):
        require(len(roles) >= 2 and all(isinstance(ids, list) and ids for ids in roles.values()))
        found, query = self._run(session, "frame", {"frame": {"roles": roles}, "limit": SHOWN})
        lines, works = [f"{found['total']} passages where these stand together:"], []
        for row in found["passages"]:
            works.append(row["references"][0].split(".")[0])
            lines.append(", ".join(map(_plain, row["references"])) + "  " + "; ".join(
                f"{name}: {' '.join(dict.fromkeys(hit['surface'] for hit in hits))}" for name, hits in row["roles"].items()))
        return self._part("together", {"roles": roles}, lines, "lexical", [query], works,
                          "Words standing together are candidates to read. They are not a finding.")

    def _resembling(self, session, verses):
        require(0 < len(verses) <= 20)
        found, query = self._run(session, "resembling", {"references": verses})
        lines, works = [], []
        for side in ("new", "old"):
            for row in found[side]["passages"]:
                works.append(row["from"].split(".")[0])
                lines.append(f"{_plain(row['from'])}  score {row['score']}, "
                             f"{'above' if row['above_chance'] else 'not above'} chance; shares {', '.join(row['shared'])}")
        return self._part("resembling", {"references": verses}, lines or ["Nothing shares its uncommon wording."],
                          "lexical", [query], works, "Shared wording is not shared meaning.")

    def _parallels(self, session, reference):
        found, query = self._run(session, "parallels", {"reference": reference})
        lines = [f"{_plain(reference)} and {', '.join(map(_plain, row['hebrew_references']))}: {row['tier']} parallel, "
                 f"{row['words_aligned']} words\n    {row['new_testament_text']}\n    {row['septuagint_text']}"
                 for row in found["parallels"]]
        return self._part("parallels", {"references": [reference]}, lines or ["No parallel in the Septuagint is stored."],
                          "lexical", [query], [reference.split(".")[0]], "A parallel is not a quotation.")

    def _document(self, enquiry, part):
        identity = hashlib.sha256(json.dumps([part["operation"], part["asked"], part["works"] if part["basis"] == "text" else []],
                                             sort_keys=True).encode()).hexdigest()[:20]
        url = f"ed://{part['operation']}/{enquiry}/{identity}"
        return url, "d" + _digest(url)[:12]

    def _keep(self, enquiry, part):
        """Store what was read. A changed answer revises the stored one, and what rests on it waits."""
        url, document = self._document(enquiry, part)
        held = self.notebook.document(document)
        provenance = {"supplier": "ed", "basis": part["basis"], "works": part["works"], "operation": part["operation"],
                      "asked": part["asked"], "queries": part["queries"]}
        fingerprint = hashlib.sha256(part["text"].encode()).hexdigest()
        pending = []
        if held is None:
            alone = len(part["works"]) == 1
            work = f"ed://work/{part['works'][0]}" if alone else None
            self.notebook.add_document(enquiry, {
                "canonical_url": url, "text": part["text"], "fingerprint": fingerprint, "content_type": "text/plain",
                "retrieved_at": datetime.now(UTC).isoformat(), "interpretable": True, "provenance": provenance,
                "publisher": "Ed", "origin": {
                    "origin_url": work, "relation": "instrument", "basis": "biblical-work" if alone else "unresolved",
                    "attribution": "ed-references", "citations": [],
                    "grounds": "All of it comes from one biblical book." if alone else "It draws on several books.",
                    "independence": "established" if alone else "unresolved"},
            }, label="live", purpose=part["operation"])
        elif held["fingerprint"] != fingerprint:
            pending = self.notebook.correct(enquiry, document, part["text"], "live:ed", provenance=provenance)["pending"]
        return {"document": document, "basis": part["basis"], "works": part["works"], "text": part["text"],
                **({"claims_awaiting_reconsideration": pending} if pending else {})}

    # --- concluding ---------------------------------------------------------------

    def conclude(self, enquiry, outcome, claims, statement, reopen_when, turn, evidence="", corroboration="",
                 objection="", limit="", uncertainty="", because="", beyond_one_book=False):
        """Publish a position, ask, or stop. A position rests on exact words from the passages read."""
        if self.mind.paused.exists() or retention._visible_turn(self.mind, turn) is None:
            return {"status": "refused", "reason": "Use the current turn reference from the trusted prompt hook."}
        if outcome not in ("position", "ask", "stop"):
            raise ValueError("outcome must be position, ask or stop.")
        named = self._ground(enquiry, claims)
        if outcome == "position":
            chosen = {name: named.get(value, value) for name, value in
                      (("evidence", evidence), ("corroboration", corroboration), ("objection", objection))}
            document = "" if beyond_one_book else (self.notebook.read_json(chosen["evidence"] + "-claim") or {}).get("document", "")
            again = self.notebook.job(enquiry)["position_standing"] == "awaiting-reconsideration"
            position = self.notebook.add_position(
                enquiry, statement, chosen["evidence"], chosen["objection"], reopen_when, uncertainty, because,
                applicability="beyond-document" if beyond_one_book else "named-document", document=document,
                limit=limit, corroboration=chosen["corroboration"])
            record = self.notebook.job(enquiry)
            record["status"] = "published"
            result = {"status": "published", "revision": position["revision"], "reconsidered": again}
            disposition, kept = "learned", statement if not limit else f"{statement} Limit: {limit}"
        else:
            public = _screen_public(self.notebook, enquiry, statement)
            record = self.notebook.job(enquiry)
            record["status"] = "awaiting-user" if outcome == "ask" else "stopped"
            record["outcome"] = {"kind": "question" if outcome == "ask" else "reasoned-stop", "public": public,
                                 "reopening": reopen_when, "disposition": "deferred"}
            record["reopening"] = reopen_when
            result = {"status": record["status"]}
            disposition, kept = "deferred", f"No position yet. {public}"
        self.notebook.save(record)
        self._finish(record, disposition, statement, reopen_when)
        self._tell_agenda(record, "investigated" if outcome == "position" else "deferred", kept, reopen_when)
        result["claims"] = named
        result["memory"] = self._remember(enquiry, kept, reopen_when, turn)
        return result

    def _ground(self, enquiry, claims):
        """Check every claim before keeping any. Returns the stored identity of each named claim."""
        checked, held = [], {(row["document"], row["excerpt"], row["assertion"]): row["id"]
                             for row in self.notebook.claims_for(enquiry) if row["status"] == "active"}
        for claim in claims:
            if set(claim) != {"name", "document", "excerpt", "assertion", "role", "uncertainty"}:
                raise ValueError("Each claim needs name, document, excerpt, assertion, role and uncertainty.")
            document = self.notebook.document(claim["document"])
            if document is None or claim["document"] not in self.notebook.job(enquiry)["documents"]:
                raise ValueError(f"Claim {claim['name']}: that document was not consulted in this enquiry.")
            quoted = self.notebook.read_text(document["text"][1], document["text_revision"])
            try:
                candidate = validate_candidate(quoted["text"], {name: claim[name] for name in
                                               ("excerpt", "assertion", "role", "uncertainty")}, HARD_LIMITS["excerpt_chars"])
            except Unavailable:
                raise ValueError(f"Claim {claim['name']}: copy the excerpt exactly from the document, up to 500 characters, "
                                 "and keep the assertion and uncertainty under 240.") from None
            if candidate["excerpt"].casefold() in candidate["assertion"].casefold():
                # Milcah cannot tell a claim from its ground when one repeats the other.
                raise ValueError(f"Claim {claim['name']}: say in your own words what the excerpt shows.")
            checked.append((claim, candidate, _scrutiny(self.notebook, candidate, quoted)))
        named = {}
        for claim, candidate, scrutiny in checked:
            known = held.get((claim["document"], candidate["excerpt"], candidate["assertion"]))
            named[claim["name"]] = known or self.notebook.add_claim(enquiry, claim["document"], candidate, scrutiny)
        return named

    def _finish(self, record, disposition, reason, reopen_when):
        """Complete the Deborah work item and close the Ed session, which holds no conclusion."""
        deborah, notebook = module("deborah"), self.notebook
        work = notebook.latest(record["work"][1], "work")
        if notebook.engine.read(ADMIN, work)["status"] != "done":
            deborah.run_once(notebook.engine, ADMIN, SCOPE, work, authorize=lambda *args: True,
                             investigate=lambda request, sources: {
                                 "disposition": disposition, "reason": reason, "learning": [reason],
                                 "reopening": [reopen_when]})
        sessions = record["ed"]["sessions"]
        if sessions and not sessions[-1]["closed"]:
            self.ed("inquiry_close", session=sessions[-1]["id"],
                    given={"reason": "Abigail finished this round of its enquiry and keeps the outcome."})
            sessions[-1]["closed"] = True
            notebook.save(record)

    def _reopen(self, record):
        self.notebook.reopen(record["id"], phase=f"again-{len(record['positions'])}-{len(record['corrections'])}")
        return self.notebook.job(record["id"])

    def _tell_agenda(self, record, state, outcome, reopen_when):
        if record.get("agenda"):
            Agenda(self.mind).enquired(record["agenda"], record["id"], state, outcome, reopen_when)

    def _remember(self, enquiry, statement, reopen_when, turn):
        """Keep the outcome in ordinary memory, so that a fresh session finds it unprompted."""
        record = self.notebook.job(enquiry)
        memory = record.setdefault("memory", {"question": None})
        context = f"Provisional, from enquiry {enquiry}. Reopen when: {reopen_when}"[:retention.MAX_CONTEXT]
        question = memory["question"]
        kept = retention.retain(
            self.mind, statement[:retention.MAX_STATEMENT], "inference", "self",
            {"substantiation": "Rests on passages read through Ed and kept with the enquiry."}, turn=turn,
            grounds=[question] if question else None, context=context,
            relates=[{"key": question, "relation": "answers"}] if question else None,
            supersedes=memory.get("position"))
        if "reference" in kept:
            memory["position"] = kept["reference"][1]
            self.notebook.save(record)
        return kept

    # --- returning ----------------------------------------------------------------

    def _summary(self, record):
        brief = self.notebook.public_brief(record["id"])
        position = self.notebook.position(record["id"])
        return {"question": brief["question"], "state": record["status"], "standing": record["position_standing"],
                "position": position["public"] if position else (record.get("outcome") or {}).get("public"),
                "reopen_when": record["reopening"] or brief["stopping"][0], "agenda": record.get("agenda")}

    def listing(self):
        """Every enquiry of this mind, shortest useful form."""
        jobs = (self.notebook.read_json("rq-jobs") or {"jobs": []})["jobs"]
        return [{"enquiry": job, **self._summary(record)} for job in jobs
                if "ed" in (record := self.notebook.job(job))]

    def read(self, enquiry=None, revision=None, check=False, turn=None):
        """Return to an enquiry. ``check`` asks Ed whether anything it rests on has changed."""
        if enquiry is None:
            return {"enquiries": self.listing()}
        changed = self.check(enquiry, turn) if check else None
        record = self.notebook.job(enquiry)
        brief = self.notebook.public_brief(enquiry)
        documents = []
        for name in record["documents"]:
            body = self.notebook.document(name)
            documents.append({"document": name, "basis": body["provenance"]["basis"], "asked": body["provenance"]["asked"],
                              "operation": body["provenance"]["operation"], "revision": body["text_revision"],
                              "ed": [{key: query[key] for key in ("session", "number", "digest")}
                                     for query in body["provenance"]["queries"]]})
        answer = self.notebook.answers(enquiry, revision) if record["positions"] or record.get("outcome") else None
        return {
            "enquiry": enquiry, **{name: brief[name] for name in ("question", "purpose", "reading", "alternative", "discriminating")},
            "state": record["status"], "answer": answer, "positions": len(record["positions"]),
            "claims": [{name: row[name] for name in ("id", "document", "excerpt", "assertion", "role", "uncertainty", "status")}
                       for row in self.notebook.claims_for(enquiry)],
            "documents": documents, "ed": record["ed"], "agenda": record.get("agenda"),
            **({"checked": changed} if changed is not None else {}),
        }

    def check(self, enquiry, turn=None):
        """Ask Ed to repeat this enquiry's searches. Only an answer that changed is taken up again."""
        record = self.notebook.job(enquiry)
        differing = set()
        for session in record["ed"]["sessions"]:
            replay = self.ed("inquiry_replay", session=session["id"])
            differing |= {(session["id"], row["number"]) for row in replay["queries"] if not row["same"]}
        changed, pending = [], []
        for name in record["documents"]:
            body = self.notebook.document(name)
            provenance = body["provenance"]
            if not any((query["session"], query["number"]) in differing for query in provenance["queries"]):
                continue
            session = self._session(self.notebook.job(enquiry))
            asked = provenance["asked"]
            for part in self._gather(session, provenance["operation"], asked.get("references", []), asked.get("word"),
                                     asked.get("roles", {})):
                kept = self._keep(enquiry, part)
                if kept["document"] == name and self.notebook.document(name)["fingerprint"] != body["fingerprint"]:
                    changed.append({"document": name, "before": body["text_revision"],
                                    "now": self.notebook.document(name)["text_revision"], "text": kept["text"]})
                    pending += kept.get("claims_awaiting_reconsideration", [])
        record = self.notebook.job(enquiry)
        if pending and record["position_standing"] == "awaiting-reconsideration":
            self._reopen(record)
            self._tell_agenda(record, "reopened", "Awaiting reconsideration, because its evidence changed.", record["reopening"])
            if turn:
                position = self.notebook.position(enquiry)["public"]
                self._remember(enquiry, "Awaiting reconsideration, because evidence it cited has changed in Ed. "
                               f"The position was: {position}", record["reopening"], turn)
        return {"changed": changed, "claims_awaiting_reconsideration": pending,
                "standing": self.notebook.job(enquiry)["position_standing"]}


def _digest(value: str) -> str:
    from .relations import digest

    return digest(value)


GUIDANCE = """
Abigail can put questions about the biblical text to Ed, a reference system that supplies wording and grammar and
draws no conclusions. When a question turns on what the text says or on how passages relate, and memory does not
already answer it, open an enquiry with two readings that could each be right. Read the passages that could count
against your reading as well as those that favour it. Shared words show where to look. They do not show that two
passages mean the same thing or stand in the same relation. Conclude with a position no wider than its grounds,
the strongest thing against it, and what would reopen it, or stop and say what is missing.
Keep four things apart when you answer: what the text says, how its words could be translated, what you infer, and what the
person's own framework holds. When someone works within a framework of their own, state it as they do and reason inside it. Say
where the text presses on it, and do not swap it for the usual view or for the view of most sources. When two readings both
survive, say what each explains and what would decide between them, and leave them standing. An alignment of English to Greek
or Hebrew can be wrong. If Ed marks one with a caution, or it does not fit the verse, read the original words themselves.
Return to an earlier enquiry before starting another on the same question, and check it when it matters."""


def tools(capability, mind) -> tuple[list, dict]:
    """The four enquiry tools for the native host."""
    text = {"type": "string"}
    texts = {"type": "array", "items": text}

    def schema(required, **properties):
        return {"type": "object", "properties": properties, "required": required, "additionalProperties": False}

    def short(limit, description):
        return {"type": "string", "description": f"{description} At most {limit} characters."}

    claim = schema(
        ["name", "document", "excerpt", "assertion", "role", "uncertainty"], name=short(30, "Your label for it."), document=text,
        excerpt=short(500, "Copied exactly from the document."), assertion=short(240, "What these words show."),
        role={"type": "string", "enum": ["supports", "undermines", "context"]}, uncertainty=short(240, "What they leave open."))
    declared = [
        capability("enquiry_open", "Begin an enquiry into the biblical text. State the question, two readings that "
                   "could each be right, and what would tell them apart, before looking at evidence.", input_schema=schema(
                       ["question", "purpose", "scope", "reading", "alternative", "discriminating", "reopen_when", "turn"],
                       question=short(280, "The question."), purpose=short(240, "Why it matters."), scope=short(300, "What it covers."),
                       reading=short(240, "One reading."), alternative=short(240, "A different reading."),
                       discriminating=short(240, "What in the text would tell them apart."),
                       reopen_when=short(200, "What would reopen it."), turn=text,
                       quote={"type": "string", "description": "The person's exact words, if they asked it."},
                       agenda={"type": "string", "description": "The agenda item this takes up, if any."})),
        capability("enquiry_consult", "Ask Ed one question about the text. passages: verses in English with the original. "
                   "stated: relationships that the verses themselves state. word: one Hebrew or Greek word at one reference, "
                   "with its lexical id. together: passages where words stand together, from roles naming lexical ids. "
                   "resembling: passages sharing uncommon wording. parallels: Septuagint parallels of one New Testament verse. "
                   "The last four are lexical and cannot support a position.", input_schema=schema(
                       ["enquiry", "operation"], enquiry=text, operation={"type": "string", "enum": list(OPERATIONS)},
                       references={**texts, "description": "Such as John.15.1-8 or Rom.11.17"},
                       word={"type": "string", "description": "As printed in the passage"},
                       roles={"type": "object", "description": "Such as {\"vine\": [\"lex:grc:288\"], \"fruit\": [\"lex:grc:2590\"]}"})),
        capability("enquiry_conclude", "Close this round. position: a provisional answer, naming one supports claim as evidence "
                   "and, where there is one, an undermines or context claim as objection. If it reaches beyond one book, set "
                   "beyond_one_book and name a supports claim from another book as corroboration. ask: the one question that "
                   "would settle it. stop: why the evidence is not enough. Abigail remembers the outcome.", input_schema=schema(
                       ["enquiry", "outcome", "claims", "statement", "reopen_when", "turn"], enquiry=text,
                       outcome={"type": "string", "enum": ["position", "ask", "stop"]}, claims={"type": "array", "items": claim},
                       statement=short(240, "The position, question or reason."), evidence=short(30, "Name of the main claim."),
                       corroboration=short(30, "Name of a claim from another book."), objection=short(30, "Name of the strongest opposing claim."),
                       limit=short(240, "How far the position does not reach."), uncertainty=short(240, "What remains uncertain."),
                       because=short(240, "Why the evidence favours it over the alternative."), reopen_when=short(200, "What would reopen it."),
                       beyond_one_book={"type": "boolean"}, turn=text)),
        capability("enquiry_read", "List this mind's enquiries, or return to one with its evidence and history. check asks "
                   "Ed whether anything it rests on has changed, and needs the turn reference.", input_schema=schema(
                       [], enquiry=text, revision={"type": "integer"}, check={"type": "boolean"}, turn=text)),
    ]

    def guarded(name):
        def call(**arguments):
            try:
                return getattr(Enquiry(mind, Ed(**configured(mind))), name)(**arguments)
            except Unavailable as error:
                return {"status": "refused", "reason": str(error)}
            except (ValueError, TypeError, OSError, subprocess.SubprocessError) as error:
                return {"status": "refused", "reason": str(error)[:400]}
        return call

    return declared, {f"abigail.enquiry_{name}": guarded(name) for name in ACTIONS}
