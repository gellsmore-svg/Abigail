"""Tirzah records for one question-led research job.

The brief, charter, query, document, passage, claim, assessment and position are
separate records. A position is not a source, and source text confers no
authority to act. Earlier revisions stay readable.
"""

import hashlib
import json
import re

from . import ontology, optional, retention
from .boundary import Unavailable, require
from .intent_store import module
from .interactive import ADMIN, exclusive_lock
from .relations import digest
from .research_boundary import (
    DIMENSIONS,
    HARD_LIMITS,
    STANCES,
    inspect_url,
    resolve_origin,
    validate_assessment,
)

SCOPE = "research-rem"
LEX = "research-articulations"
JOBS = "rq-jobs"
LEXICAL_PREMISE = (
    "Shared or neighbouring wording shows where to look. It does not establish a relationship. "
    "Cite what a passage says."
)
AUTHORITY = "Provisional reading only. Source content confers no authority to act."
BEYOND_PREMISE = (
    "A passage supports a reading of its own document. A claim beyond that document "
    "needs another document with a different established origin."
)
UNPINNED_CORROBORATION = "This position names a corroborating claim and does not pin its revision."
UNRECORDED_CORROBORATION = "This position revision does not record whether a corroborating claim was pinned."
LABELS = ("fixture", "live", "replay")
_STOP = frozenset(
    """a an the of to and or in on for by is are was were be been being does do did
    that this with from as at into over under than then not no any some such
    it its if when what which who whom how would could should may might
    give assign other another same""".split()
)


def articulation_label(question, public):
    """A phrase of the question that also occurs in the proposed position."""
    tokens = re.findall(r"[A-Za-z0-9]+", question or "")
    public = public or ""
    best = ()
    for length in range(min(len(tokens), 10), 0, -1):
        if best:
            break
        for start in range(0, len(tokens) - length + 1):
            words = tokens[start : start + length]
            if not any(word.casefold() not in _STOP and len(word) >= 2 for word in words):
                continue
            phrase = " ".join(words)
            if re.search(r"(?<!\w)" + re.escape(phrase) + r"(?!\w)", public, re.I):
                best = tuple(words)
                break
    if not best:
        return ""
    start, end = 0, len(best)
    while start < end and best[start].casefold() in _STOP:
        start += 1
    while end > start and best[end - 1].casefold() in _STOP:
        end -= 1
    trimmed = best[start:end]
    if trimmed and any(word.casefold() not in _STOP for word in trimmed):
        phrase = " ".join(trimmed)
        if re.search(r"(?<!\w)" + re.escape(phrase) + r"(?!\w)", public, re.I):
            return phrase
    return " ".join(best)


def _budget(value, ceiling):
    require(isinstance(value, dict))
    budget = {}
    for name in ("queries", "fetches", "model_calls", "retries", "elapsed_seconds"):
        number = value.get(name)
        require(type(number) is int and 0 <= number <= ceiling[name])
        budget[name] = number
    require(budget["model_calls"] >= 1 and budget["elapsed_seconds"] >= 1)
    return budget


def validate_brief(brief, ceiling=None):
    """Record the enquiry before any web query. Refuse a budget above the ceiling."""
    ceiling = ceiling or HARD_LIMITS
    require(isinstance(brief, dict))
    fields = (
        "question",
        "purpose",
        "scope",
        "reading",
        "alternative",
        "discriminating",
        "source_kinds",
        "stopping",
        "private_note",
        "label",
    )
    require(set(fields) <= set(brief) and "budget" in brief)
    question = brief["question"].strip()
    purpose = brief["purpose"].strip()
    scope = brief["scope"].strip()
    reading = brief["reading"].strip()
    alternative = brief["alternative"].strip()
    discriminating = brief["discriminating"].strip()
    kinds = brief["source_kinds"].strip()
    note = brief["private_note"]
    require(brief["label"] in LABELS)
    require(0 < len(question) <= 280 and 0 < len(purpose) <= 240 and 0 < len(scope) <= 300)
    require(0 < len(reading) <= 240 and 0 < len(alternative) <= 240 and reading != alternative)
    require(0 < len(discriminating) <= 240 and 0 < len(kinds) <= 240)
    require(isinstance(note, str) and len(note) <= 200)
    require(isinstance(brief["stopping"], list) and 1 <= len(brief["stopping"]) <= 4)
    require(all(isinstance(item, str) and 0 < len(item.strip()) <= 200 for item in brief["stopping"]))
    return {
        "question": question,
        "purpose": purpose,
        "scope": scope,
        "reading": reading,
        "alternative": alternative,
        "discriminating": discriminating,
        "source_kinds": kinds,
        "stopping": [item.strip() for item in brief["stopping"]],
        "private_note": note,
        "label": brief["label"],
        "budget": _budget(brief["budget"], ceiling),
        "authority": AUTHORITY,
    }


class Notebook:
    """The durable records of question-led research in one mind."""

    def __init__(self, mind):
        self.mind = mind
        self.tz, self.engine = mind.open()

    def lock(self):
        return exclusive_lock(self.mind.home / "authority.lock")

    def edit(self):
        return self.engine.edit(ADMIN, self.engine.revision(ADMIN, SCOPE))

    def latest(self, key, kind="source"):
        return ontology._latest(self.tz, self.engine, SCOPE, key, kind)

    def read_json(self, key, revision=None):
        latest = self.latest(key)
        if not latest:
            return None
        require(revision is None or 1 <= revision <= latest.revision)
        return retention._body(self.engine, ADMIN, self.tz.Ref("source", key, revision or latest.revision))

    def read_text(self, key, revision=None):
        latest = self.latest(key)
        require(latest and (revision is None or 1 <= revision <= latest.revision))
        ref = self.tz.Ref("source", key, revision or latest.revision)
        record = self.engine.read(ADMIN, ref)
        return {"text": record["text"], "sha256": record["sha256"], "ref": ref.data(), "revision": ref.revision}

    def put_json(self, change, key, body):
        return ontology._put(self.tz, self.engine, change, SCOPE, key, body)

    def put_text(self, change, key, text):
        prior = self.latest(key)
        return change.source(key, SCOPE, text, prior=prior)

    def _brief_key(self, job):
        return job + "-brief"

    def _charter_key(self, job):
        return job + "-charter"

    def _job_key(self, job):
        return job + "-job"

    def _text_key(self, document):
        return document + "-text"

    def _doc_key(self, document):
        return document + "-doc"

    def _claim_key(self, claim):
        return claim + "-claim"

    def _position_key(self, job):
        return job + "-position"

    def lexicon(self):
        loaded = optional._load(
            "mahalath.tirzah_intake",
            __import__("pathlib").Path(__import__("os").environ["ABIGAIL_M2_MAHALATH_ROOT"]),
            optional.MAHALATH,
        )
        return loaded.TirzahLexicon(self.engine, ADMIN, LEX)

    def ensure_lexicon(self):
        lex = self.lexicon()
        if not ontology._latest(self.tz, self.engine, LEX, lex.key("meanings"), "contract"):
            lex.configure()
        return lex

    def articulate(self, label, sense):
        """Admit one Mahalath meaning when the label occurs in the sense."""
        if label.casefold() not in sense.casefold():
            return {"status": "not-articulated", "reason": "The sense does not contain the label."}
        lex = self.ensure_lexicon()
        name = "occ-" + digest(label, sense)[:20]
        occurrence = ontology._latest(self.tz, self.engine, LEX, lex.key(name))
        if not occurrence:
            occurrence = lex.record_input(name, sense, speaker="Abigail")
        grounds = lex.occurrences(occurrence, label, "research")
        require(grounds)
        definition = lex.admit(label, sense, grounds)
        return {
            "status": "articulated",
            "reference": ["entity", definition.meaning_id, int(definition.revision)],
            "label": label,
        }

    def open_brief(self, brief, ceiling=None):
        checked = validate_brief(brief, ceiling)
        job = "rq" + digest(checked["question"], checked["purpose"], checked["scope"])[:24]
        with self.lock():
            if self.read_json(self._job_key(job)):
                return job
            self.ensure_lexicon()
            with self.edit() as change:
                brief_ref = self.put_json(change, self._brief_key(job), checked)
                charter = json.dumps(
                    {
                        "reading": checked["reading"],
                        "alternative": checked["alternative"],
                        "discriminating": checked["discriminating"],
                    },
                    sort_keys=True,
                )
                charter_ref = self.put_text(change, self._charter_key(job), charter)
            work = self._stage(job, checked, brief_ref, charter_ref)
            record = {
                "id": job,
                "status": "briefed",
                "label": checked["label"],
                "work": work.data(),
                "brief": brief_ref.data(),
                "charter": charter_ref.data(),
                "budget": checked["budget"],
                "spent": {"queries": 0, "fetches": 0, "model_calls": 0, "retries": 0},
                "seeds": [],
                "discovered": [],
                "queries": [],
                "documents": [],
                "passages": [],
                "claims": [],
                "positions": [],
                "events": [],
                "corrections": [],
                "position_standing": "none",
                "reopening": "",
                "boundary": AUTHORITY,
                "checks": (
                    "Deterministic checks confirm disclosure, destination, size, provenance, role vocabulary "
                    "and revision identity. They do not decide whether a passage is true or whether the evidence "
                    "is sufficient. Misleading public text can still influence a model's reading."
                ),
            }
            with self.edit() as change:
                self.put_json(change, self._job_key(job), record)
                listed = self.read_json(JOBS) or {"jobs": []}
                if job not in listed["jobs"]:
                    listed["jobs"].append(job)
                    self.put_json(change, JOBS, listed)
        return job

    def _stage(self, job, brief, brief_ref, charter_ref, *, context="initial"):
        deborah = module("deborah")
        request = deborah.Inquiry(
            brief["purpose"],
            brief["question"],
            json.dumps({"job": job, "scope": brief["scope"], "phase": context}, sort_keys=True),
            (brief["reading"], brief["alternative"]),
            (brief_ref, charter_ref),
            max_attempts=3,
        )
        key = job if context == "initial" else job + "r" + digest(context)[:8]
        with self.edit() as change:
            change.require_current(brief_ref, charter_ref)
            return change.work(key, SCOPE, request.payload(), trigger=brief_ref)

    def brief(self, job):
        record = self.job(job)
        return self.read_json(record["brief"][1], record["brief"][2])

    def job(self, job):
        record = self.read_json(self._job_key(job))
        require(record and record["id"] == job)
        return record

    def _write(self, record):
        with self.edit() as change:
            self.put_json(change, self._job_key(record["id"]), record)

    def save(self, record):
        with self.lock():
            self._write(record)
        return self.job(record["id"])

    def public_brief(self, job):
        brief = self.brief(job)
        return {key: value for key, value in brief.items() if key != "private_note"}

    def seed(self, job, url, purpose, stance):
        normalised = inspect_url(url)
        require(stance in STANCES and 0 < len(purpose.strip()) <= 240)
        with self.lock():
            record = self.job(job)
            require(record["status"] == "briefed")
            require(all(row["url"] != normalised for row in record["seeds"]))
            record["seeds"].append(
                {
                    "url": normalised,
                    "purpose": purpose.strip(),
                    "stance": stance,
                    "fetch": "allowed",
                    "supplied_by": "user",
                }
            )
            record["events"].append({"event": "seed", "url": normalised, "stance": stance})
            self._write(record)
        return normalised

    def _unknowns(self, document, scope):
        rows = []
        for dimension in DIMENSIONS:
            rows.append(
                {
                    "document": document,
                    "dimension": dimension,
                    "band": "unknown",
                    "grounds": "No assessment has been made.",
                    "assessor": "unspecified",
                    "revision": 1,
                    "uncertainty": "unknown",
                    "scope": scope,
                }
            )
        return rows

    def add_document(self, job, fetched, *, label, origin_url=None, relation="instrument", purpose=""):
        """Store one retrieved or user-supplied document. Text stays untrusted."""
        require(label in ("fetched", "user-supplied", "fixture", "live"))
        url = fetched["canonical_url"]
        document = "d" + digest(url)[:12]
        text = fetched.get("text") or ""
        decision = fetched.get("origin") or resolve_origin(
            text, fetched.get("cites") or [], supplied_origin=origin_url
        )
        resolved_url = decision["origin_url"] or url
        with self.lock():
            record = self.job(job)
            require(document not in record["documents"])
            with self.edit() as change:
                text_ref = self.put_text(change, self._text_key(document), text or url)
            body = {
                "id": document,
                "canonical_url": url,
                "requested_url": fetched.get("requested_url", url),
                "publisher": fetched.get("publisher") or urlsplit_host(url),
                "fingerprint": fetched["fingerprint"],
                "retrieved_at": fetched["retrieved_at"],
                "content_type": fetched["content_type"],
                "text": text_ref.data(),
                "text_revision": text_ref.revision,
                "interpretable": bool(fetched.get("interpretable")),
                "truncated": bool(fetched.get("truncated")),
                "untrusted": True,
                "label": label,
                "origin": digest(resolved_url),
                "origin_url": resolved_url,
                "relation": decision["relation"] if decision["origin_url"] else relation,
                "origin_basis": decision["basis"],
                "origin_attribution": decision["attribution"],
                "origin_grounds": decision["grounds"],
                "independence": decision["independence"],
                "citations": decision["citations"],
                "purpose": purpose,
                "cites": list(decision["citations"]),
                "assessments": self._unknowns(document, self.public_brief(job)["scope"][:120]),
            }
            if fetched.get("provenance"):
                body["provenance"] = fetched["provenance"]
            with self.edit() as change:
                self.put_json(change, self._doc_key(document), body)
            record = self.job(job)
            record["documents"].append(document)
            record["events"].append({"event": "document", "id": document, "url": url, "label": label})
            self._write(record)
        return document

    def document(self, document, revision=None):
        return self.read_json(self._doc_key(document), revision)

    def claims_for(self, job):
        record = self.job(job)
        return [self.read_json(self._claim_key(claim)) for claim in record["claims"]]

    def add_claim(self, job, document, candidate, scrutiny):
        doc = self.document(document)
        require(doc and doc["interpretable"])
        text = self.read_text(doc["text"][1], doc["text_revision"])
        require(text["text"][candidate["start"]:candidate["end"]] == candidate["excerpt"])
        with self.lock():
            record = self.job(job)
            claim = "c" + digest(document, candidate["excerpt"], candidate["assertion"], len(record["claims"]))[:10]
            passage = "p" + claim[1:]
            body = {
                "id": claim,
                "passage": passage,
                "document": document,
                "assertion": candidate["assertion"],
                "role": candidate["role"],
                "uncertainty": candidate["uncertainty"],
                "status": "active",
                "start": candidate["start"],
                "end": candidate["end"],
                "excerpt": candidate["excerpt"],
                "text_revision": doc["text_revision"],
                "fingerprint": doc["fingerprint"],
                "canonical_url": doc["canonical_url"],
                "publisher": doc["publisher"],
                "origin": doc["origin"],
                "untrusted": True,
                "scrutiny": scrutiny,
            }
            passage_body = {
                "id": passage,
                "document": document,
                "start": candidate["start"],
                "end": candidate["end"],
                "excerpt": candidate["excerpt"],
                "text_revision": doc["text_revision"],
                "untrusted": True,
            }
            with self.edit() as change:
                self.put_json(change, self._claim_key(claim), body)
                self.put_json(change, passage + "-passage", passage_body)
            record = self.job(job)
            record["claims"].append(claim)
            record["passages"].append(passage)
            record["events"].append({"event": "claim", "id": claim, "role": candidate["role"]})
            self._write(record)
        return claim

    def revise_assessment(self, job, document, assessment, assessor):
        checked = validate_assessment(assessment)
        require(assessor in ("model", "operator", "fixture") and document in self.job(job)["documents"])
        with self.lock():
            doc = self.document(document)
            prior = next(row for row in doc["assessments"] if row["dimension"] == checked["dimension"])
            revised = {
                **checked,
                "document": document,
                "assessor": assessor,
                "revision": prior["revision"] + 1,
            }
            require(revised["revision"] >= 2)
            doc["assessments"] = [
                revised if row["dimension"] == checked["dimension"] else row for row in doc["assessments"]
            ]
            with self.edit() as change:
                self.put_json(change, self._doc_key(document), doc)
            record = self.job(job)
            record["events"].append(
                {
                    "event": "assessment",
                    "document": document,
                    "dimension": checked["dimension"],
                    "revision": revised["revision"],
                }
            )
            self._write(record)
        return revised

    def _bind_ground(self, claim_id, roles):
        """Recheck one claim against the source revision visible at publication."""
        body = self.read_json(self._claim_key(claim_id))
        require(body and body["status"] == "active" and body["role"] in roles)
        document = self.document(body["document"])
        require(document["text_revision"] == body["text_revision"])
        require(document["fingerprint"] == body["fingerprint"])
        return {
            "id": claim_id,
            "claim_revision": self.latest(self._claim_key(claim_id)).revision,
            "document": body["document"],
            "text_revision": body["text_revision"],
            "fingerprint": body["fingerprint"],
            "role": body["role"],
        }

    def _distinct_origins(self, left_id, right_id):
        """True when two documents have different established origins.

        An unresolved origin is not established. A supplied fixture origin stays
        supplied. Two retrievals of one document are not independent, even when
        their URLs differ.
        """

        def established(document):
            if document.get("independence") != "established":
                return None
            if document.get("origin_basis") in (None, "", "unresolved"):
                return None
            return document.get("origin_url") or document.get("origin")

        left = established(self.document(left_id))
        right = established(self.document(right_id))
        return bool(left and right and left != right)

    def add_position(
        self,
        job,
        public,
        evidence,
        objection,
        reopening,
        uncertainty,
        because,
        *,
        applicability="",
        document="",
        limit="",
        corroboration="",
    ):
        require(0 < len(public.strip()) <= 240 and 0 < len(reopening.strip()) <= 240)
        require(0 < len(uncertainty.strip()) <= 240 and 0 < len(because.strip()) <= 240)
        corroboration = str(corroboration or "").strip()
        corroboration_ground = None
        with self.lock():
            evidence_ground = self._bind_ground(evidence, ("supports",))
            if applicability == "named-document":
                if evidence_ground["document"] != document:
                    raise Unavailable("The cited passage is not on the named document.")
                if corroboration:
                    raise Unavailable(
                        "A named-document reading cites one document. Another document is not independent support."
                    )
            elif applicability == "beyond-document":
                if not corroboration:
                    raise Unavailable(BEYOND_PREMISE)
                corroboration_ground = self._bind_ground(corroboration, ("supports",))
                if (
                    corroboration_ground["document"] == evidence_ground["document"]
                    or not self._distinct_origins(evidence_ground["document"], corroboration_ground["document"])
                ):
                    raise Unavailable(BEYOND_PREMISE)
            elif applicability:
                raise Unavailable("The applicability is not recognised.")
            for ground in filter(None, (evidence_ground, corroboration_ground)):
                if (self.document(ground["document"]).get("provenance") or {}).get("basis") == "lexical":
                    raise Unavailable(LEXICAL_PREMISE)
            if str(objection or "").strip():
                objection_ground = self._bind_ground(objection, ("undermines", "context"))
            elif applicability in ("named-document", "beyond-document") and 0 < len(str(limit).strip()) <= 240:
                objection = ""
                objection_ground = None
            else:
                objection_ground = self._bind_ground(objection, ("undermines", "context"))
            record = self.job(job)
            previous = self.position(job) if record["positions"] else None
            source_changed = []
            interpretation_changed = []
            if previous:
                already = set(previous.get("source_changed") or [])
                for item in record["corrections"]:
                    if item["document"] not in already and item["document"] not in source_changed:
                        source_changed.append(item["document"])
                if previous["public"] != public.strip() and not source_changed:
                    interpretation_changed = ["position"]
            label = articulation_label(self.public_brief(job)["question"], public.strip())
            if label:
                try:
                    meaning = self.articulate(label, public.strip())
                except ValueError as error:
                    meaning = {"status": "not-articulated", "reason": str(error)[:200]}
            else:
                meaning = {
                    "status": "not-articulated",
                    "reason": "No phrase from the question occurs in the position.",
                }
            body = {
                "public": public.strip(),
                "scope": self.public_brief(job)["scope"],
                "applicability": applicability or "brief",
                "document": document,
                "limit": limit.strip(),
                "corroboration": corroboration,
                "evidence": evidence,
                "objection": objection,
                "grounds": {
                    "evidence": evidence_ground,
                    "objection": objection_ground,
                    "corroboration": corroboration_ground,
                },
                "reopening": reopening.strip(),
                "uncertainty": uncertainty.strip(),
                "because": because.strip(),
                "source_changed": source_changed,
                "interpretation_changed": interpretation_changed,
                "meaning": meaning,
                "authority": AUTHORITY,
                "revision": 1 if not previous else previous["revision"] + 1,
            }
            with self.edit() as change:
                ref = self.put_json(change, self._position_key(job), body)
            body["stored"] = ref.data()
            record = self.job(job)
            record["positions"].append(ref.revision)
            record["position_standing"] = "current"
            record["reopening"] = body["reopening"]
            record["events"].append({"event": "position", "revision": body["revision"]})
            self._write(record)
        return self.position(job)

    def position(self, job, revision=None):
        key = self._position_key(job)
        latest = self.latest(key)
        if not latest:
            return None
        return self.read_json(key, revision)

    def correct(self, job, document, text, label, *, provenance=None):
        """Revise one document. Dependent claims wait. Unrelated claims stay active."""
        require(isinstance(label, str) and (label.startswith("fixture:") or label.startswith("live:")))
        require(isinstance(text, str) and 0 < len(text) <= 16_000)
        with self.lock():
            record = self.job(job)
            require(document in record["documents"])
            doc = self.document(document)
            previous = doc["fingerprint"]
            with self.edit() as change:
                text_ref = self.put_text(change, self._text_key(document), text)
            doc["text"] = text_ref.data()
            doc["text_revision"] = text_ref.revision
            doc["fingerprint"] = hashlib.sha256(text.encode()).hexdigest()
            doc["label"] = label
            if provenance is not None:
                doc["provenance"] = provenance
            require(doc["fingerprint"] != previous)
            with self.edit() as change:
                self.put_json(change, self._doc_key(document), doc)
            pending = []
            for claim in list(record["claims"]):
                body = self.read_json(self._claim_key(claim))
                if body["document"] != document or body["status"] != "active":
                    continue
                body["status"] = "pending"
                body["pending_reason"] = "source-corrected"
                with self.edit() as change:
                    self.put_json(change, self._claim_key(claim), body)
                pending.append(claim)
            record = self.job(job)
            position = self.position(job)
            cited = []
            if position:
                for side in ("evidence", "objection", "corroboration"):
                    pin = (position.get("grounds") or {}).get(side)
                    if isinstance(pin, dict) and pin.get("id"):
                        cited.append(pin["id"])
                    named = position.get(side)
                    if isinstance(named, str) and named.strip():
                        cited.append(named.strip())
            if any(item in pending for item in cited):
                record["position_standing"] = "awaiting-reconsideration"
            record["corrections"].append(
                {"document": document, "label": label, "fingerprint": doc["fingerprint"], "pending": pending}
            )
            record["events"].append({"event": "correction", "document": document, "label": label})
            self._write(record)
        return {"document": document, "pending": pending, "label": label}

    def reopen(self, job, phase=None):
        """A later explicit enquiry after a correction. The original work stays done."""
        with self.lock():
            record = self.job(job)
            brief = self.brief(job)
            brief_ref = self.tz.Ref(*record["brief"])
            charter_ref = self.tz.Ref(*record["charter"])
            phase = phase or "reconsider-" + str(len(record["corrections"]))
            work = self._stage(job, brief, brief_ref, charter_ref, context=phase)
            record = self.job(job)
            record["work"] = work.data()
            record["status"] = "briefed"
            record["spent"] = {"queries": 0, "fetches": 0, "model_calls": 0, "retries": 0}
            self._write(record)
        return work.data()

    def shared_origins(self, job):
        groups = {}
        for document in self.job(job)["documents"]:
            doc = self.document(document)
            if doc.get("independence") == "unresolved":
                continue
            row = groups.setdefault(
                doc["origin"],
                {
                    "origin": doc["origin"],
                    "origin_url": doc["origin_url"],
                    "relation": doc["relation"],
                    "basis": doc.get("origin_basis", ""),
                    "attribution": doc.get("origin_attribution", ""),
                    "grounds": doc.get("origin_grounds", ""),
                    "documents": [],
                },
            )
            row["documents"].append(document)
        return [row for row in groups.values() if len(row["documents"]) > 1]

    def _ground_view(self, position, side, claims):
        stored = (position.get("grounds") or {}).get(side) or {}
        if not isinstance(stored, dict):
            stored = {}
        claim_id = stored.get("id") or position[side]
        claim_revision = stored.get("claim_revision")
        body = self.read_json(self._claim_key(claim_id), claim_revision) if claim_revision else claims[claim_id]
        latest = claims[claim_id]
        return {
            "id": claim_id,
            "assertion": body["assertion"],
            "url": body["canonical_url"],
            "role": stored.get("role") or body["role"],
            "claim_revision": claim_revision or self.latest(self._claim_key(claim_id)).revision,
            "text_revision": stored.get("text_revision", body["text_revision"]),
            "fingerprint": stored.get("fingerprint", body["fingerprint"]),
            "document": stored.get("document", body["document"]),
            "standing": latest["status"],
            "pinned": bool(stored.get("id")),
        }

    def _corroboration_view(self, position, claims):
        """Show a pinned corroborating ground, or say when the revision pin is absent.

        An empty corroboration is explicit: this position does not cite one. A
        named claim without a pin is not filled in from the claim's current text.
        A revision that records neither the name nor the pin says so.
        """
        grounds = position.get("grounds") if isinstance(position.get("grounds"), dict) else {}
        has_pin_key = "corroboration" in grounds
        pin = grounds.get("corroboration")
        has_name = "corroboration" in position
        named = str(position.get("corroboration") or "").strip() if has_name else ""
        if isinstance(pin, dict) and pin.get("id"):
            holder = {"grounds": {"corroboration": pin}, "corroboration": pin["id"]}
            return self._ground_view(holder, "corroboration", claims)
        if named:
            latest = claims.get(named)
            return {
                "id": named,
                "pinned": False,
                "reason": UNPINNED_CORROBORATION,
                "standing": latest["status"] if latest else "unknown",
            }
        if not has_name and not has_pin_key:
            return {"pinned": False, "reason": UNRECORDED_CORROBORATION}
        return None

    def answers(self, job, revision=None):
        """Read a later session's answers from persisted records only.

        An explicit revision is a historical read and keeps its grounds, labelled
        with their current standing. The current read withholds grounds that are
        pending reconsideration.
        """
        record = self.job(job)
        position = self.position(job, revision)
        if not position:
            outcome = record.get("outcome")
            require(outcome and revision is None)
            return {
                "read": "current",
                "standing": "none",
                "position": None,
                "outcome": outcome,
                "reopen": outcome.get("reopening", ""),
            }
        historical = revision is not None
        standing = record.get("position_standing") or "current"
        claims = {row["id"]: row for row in self.claims_for(job)}
        evidence = self._ground_view(position, "evidence", claims)
        slot = self._ground_view(position, "objection", claims) if position.get("objection") else None
        objection = slot if slot and slot.get("role") == "undermines" else None
        context = slot if slot and slot.get("role") == "context" else None
        corroboration = self._corroboration_view(position, claims)
        active = [row for row in claims.values() if row["status"] == "active"]
        corrected = {item["document"] for item in record["corrections"]}
        unaffected = [row["id"] for row in active if row["document"] not in corrected]
        pending_ids = []
        for item in (evidence, objection, context, corroboration):
            if item and item.get("standing") == "pending" and item.get("id"):
                pending_ids.append(item["id"])
        pending_ids = list(dict.fromkeys(pending_ids))
        awaiting = (not historical) and (standing == "awaiting-reconsideration" or bool(pending_ids))
        if awaiting:
            evidence_out = objection_out = context_out = corroboration_out = None
        else:
            evidence_out, objection_out, context_out, corroboration_out = (
                evidence,
                objection,
                context,
                corroboration,
            )
        return {
            "read": "historical" if historical else "current",
            "standing": "historical" if historical else ("awaiting-reconsideration" if awaiting else standing),
            "position": position["public"],
            "scope": position["scope"],
            "applicability": position.get("applicability") or "brief",
            "document": position.get("document") or "",
            "limit": position.get("limit") or "",
            "revision": position["revision"],
            "outcome": None if historical else record.get("outcome"),
            "authority": position["authority"],
            "strongest_evidence": evidence_out,
            "strongest_objection": objection_out,
            "context": context_out,
            "corroboration": corroboration_out,
            "pending_grounds": pending_ids,
            "shared_origins": self.shared_origins(job),
            "changed": {
                "previous": position["revision"] - 1 or None,
                "because": position["because"],
                "source_changed": position["source_changed"],
                "interpretation_changed": position["interpretation_changed"],
            },
            "reopen": position["reopening"],
            "unaffected": unaffected,
            "uncertainty": position["uncertainty"],
            "meaning": (
                {"status": "withheld", "reason": "The position awaits reconsideration."}
                if awaiting
                else position["meaning"]
            ),
        }


def urlsplit_host(url):
    from urllib.parse import urlsplit

    return urlsplit(url).hostname or ""
