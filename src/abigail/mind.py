"""Abigail's persistent contextual cognitive state, held entirely in Tirzah.

No competing store: every statement, CUV, relation, enquiry and view is a
Tirzah record in Abigail's cognition scope, grounded on exact evidence spans
or exact assertion revisions. Abigail adds only:

* an *index* source (gap G2: the v1 contract has no enumeration or
  latest-revision lookup), revised atomically with each change, and
* *note* sources carrying the typed fields Tirzah entities cannot hold
  (gap G1).

Both are ordinary Abigail-authored sources, versioned and attributable like
everything else, so earlier interpretations stay inspectable.
"""

from __future__ import annotations

import json
import re
from contextlib import contextmanager
from dataclasses import asdict, dataclass, field
from hashlib import sha256

from . import vocabulary

INDEX_KEY = "index"
_SENTENCE = re.compile(r"[^.!?]+[.!?]+")


@dataclass
class Note:
    """Typed content of a CUV, link or enquiry revision."""

    statement: str
    role: str
    adoption: str = "provisional"
    position_of: str = "abigail"
    reason: str = ""
    locus: str | None = None  # for dissonance: premise | warrant | unknown
    uncertainty: str = ""
    extra: dict = field(default_factory=dict)

    def __post_init__(self):
        if self.role not in vocabulary.ROLES + ("enquiry", "link", "understanding"):
            raise ValueError(f"Unknown role {self.role!r}.")
        if self.adoption not in vocabulary.ADOPTION:
            raise ValueError(f"Unknown adoption {self.adoption!r}.")
        if self.locus is not None and self.locus not in vocabulary.LOCI:
            raise ValueError(f"Unknown locus {self.locus!r}.")

    def text(self) -> str:
        return json.dumps(asdict(self), sort_keys=True, ensure_ascii=False)


def _empty_index() -> dict:
    return {
        "documents": {},
        "statements": {},
        "participants": {},
        "cuvs": {},
        "links": {},
        "enquiries": {},
        "understandings": {},
        "declines": {},
        "views": {},
    }


def segment(text: str) -> list[tuple[str, int, int]]:
    """Split evidence into (section, start, end) sentence spans with exact offsets.

    A line of the form ``§ Heading: body`` labels the sentences in its body.
    """
    spans = []
    offset = 0
    for line in text.splitlines(keepends=True):
        body_start = 0
        section = ""
        if line.startswith("§") and ":" in line:
            section = line[1 : line.index(":")].strip()
            body_start = line.index(":") + 1
        for match in _SENTENCE.finditer(line, body_start):
            raw = match.group(0)
            lead = len(raw) - len(raw.lstrip())
            start = offset + match.start() + lead
            end = offset + match.end()
            if end > start:
                spans.append((section, start, end))
        offset += len(line)
    return spans


class Mind:
    def __init__(self, tz, engine, *, principal: str = "abigail", scope: str = "cognition"):
        self.tz = tz
        self.engine = engine
        self.principal = principal
        self.scope = scope

    # ----- Tirzah plumbing -------------------------------------------------

    def _latest(self, kind: str, key: str):
        """Probe for the latest readable revision (gap G2)."""
        revision = 0
        while True:
            try:
                self.engine.read(self.principal, self.tz.Ref(kind, key, revision + 1))
            except self.tz.Unavailable:
                return None if revision == 0 else self.tz.Ref(kind, key, revision)
            revision += 1

    def _ref(self, data):
        return self.tz.Ref(*data)

    def index(self) -> dict:
        ref = self._latest("source", INDEX_KEY)
        return _empty_index() if ref is None else json.loads(self.engine.read(self.principal, ref)["text"])

    def index_revision(self):
        return self._latest("source", INDEX_KEY)

    @contextmanager
    def _change(self):
        prior = self._latest("source", INDEX_KEY)
        index = (
            _empty_index() if prior is None else json.loads(self.engine.read(self.principal, prior)["text"])
        )
        before = json.dumps(index, sort_keys=True)
        with self.engine.edit(self.principal, self.engine.revision(self.principal, self.scope)) as change:
            yield change, index
            after = json.dumps(index, sort_keys=True)
            if after != before:
                change.source(INDEX_KEY, self.scope, after, prior=prior)

    def initialise(self) -> None:
        """Declare and adopt the cognitive contract (idempotent)."""
        if self._latest("contract", "cognition") is not None:
            return
        with self.engine.edit(self.principal, self.engine.revision(self.principal, self.scope)) as change:
            contract = change.contract("cognition", self.scope, vocabulary.rules(self.tz))
            change.adopt_contract(self.scope, contract)

    def _note_source(self, change, key: str, note: Note, index_entry: dict | None):
        prior = self._ref(index_entry["note"]) if index_entry else None
        text = note.text()
        source = change.source(f"note-{key}", self.scope, text, prior=prior)
        return source, self.tz.Span(source, 0, len(text))

    def support_ref(self, index: dict, handle: str):
        """Exact assertion revision a handle currently denotes."""
        for table, field_name in (("statements", "states"), ("cuvs", "content"), ("links", "assertion")):
            if handle in index[table]:
                return self._ref(index[table][handle][field_name])
        raise KeyError(handle)

    def _participant(self, change, index: dict, key: str):
        if key not in index["participants"]:
            ref = change.entity(f"participant-{key}", self.scope, "participant")
            index["participants"][key] = ref.data()
        return self._ref(index["participants"][key])

    # ----- acquisition -----------------------------------------------------

    def acquired(self) -> set[tuple]:
        return {tuple(entry["source"]) for entry in self.index()["documents"].values()}

    def acquire(self, evidence) -> list[str]:
        """Assimilate one authorised source as exactly grounded statements."""
        if tuple(evidence.ref.data()) in self.acquired():
            return []
        source_key = evidence.ref.key
        keys = []
        with self._change() as (change, index):
            document = change.entity(f"doc-{source_key}-r{evidence.ref.revision}", self.scope, "document")
            entry = {"source": evidence.ref.data(), "entity": document.data(), "statements": []}
            speaker = self._participant(change, index, evidence.speaker) if evidence.speaker else None
            for number, (section, start, end) in enumerate(segment(evidence.text), 1):
                key = f"{source_key}-s{number}"
                statement = change.entity(f"stmt-{key}", self.scope, "statement")
                span = self.tz.Span(evidence.ref, start, end)
                states = change.assertion(
                    f"states-{key}", self.scope, "states", statement, document, ((span,),)
                )
                record = {
                    "entity": statement.data(),
                    "states": states.data(),
                    "document": source_key,
                    "section": section,
                    "speaker": evidence.speaker,
                    "text": evidence.text[start:end],
                }
                if speaker is not None:
                    expressed = change.assertion(
                        f"expressed-{key}", self.scope, "expressed_by", statement, speaker, ((span,),)
                    )
                    record["expressed_by"] = expressed.data()
                index["statements"][key] = record
                entry["statements"].append(key)
                keys.append(key)
            index["documents"][source_key] = entry
        return keys

    # ----- conceptual contributions ---------------------------------------

    def add_cuv(self, key: str, note: Note, support: list[str]) -> str:
        with self._change() as (change, index):
            if key in index["cuvs"]:
                raise ValueError(f"CUV {key} already exists; revise it instead.")
            entity = change.entity(f"cuv-{key}", self.scope, "cuv")
            source, span = self._note_source(change, key, note, None)
            grounds = ((span, *(self.support_ref(index, handle) for handle in support)),)
            content = change.assertion(f"content-{key}", self.scope, "formulated_as", entity, entity, grounds)
            index["cuvs"][key] = {
                "entity": entity.data(),
                "content": content.data(),
                "note": source.data(),
                "support": list(support),
            }
        return key

    def revise_cuv(self, key: str, note: Note, support: list[str]) -> None:
        """New revision of meaning; the earlier revision and its grounds are retained."""
        with self._change() as (change, index):
            entry = index["cuvs"][key]
            entity = self._ref(entry["entity"])
            source, span = self._note_source(change, key, note, entry)
            grounds = ((span, *(self.support_ref(index, handle) for handle in support)),)
            content = change.assertion(
                f"content-{key}",
                self.scope,
                "formulated_as",
                entity,
                entity,
                grounds,
                prior=self._ref(entry["content"]),
            )
            entry.update(content=content.data(), note=source.data(), support=list(support))

    def link(self, key: str, relation: str, subject: str, object_: str, note: Note) -> str:
        if relation not in vocabulary.LINKS:
            raise ValueError(f"{relation} is not a CUV link.")
        with self._change() as (change, index):
            if key in index["links"]:
                raise ValueError(f"Link {key} already exists.")
            source, span = self._note_source(change, f"link-{key}", note, None)
            subject_entry, object_entry = index["cuvs"][subject], index["cuvs"][object_]
            grounds = ((span, self._ref(subject_entry["content"]), self._ref(object_entry["content"])),)
            assertion = change.assertion(
                f"link-{key}",
                self.scope,
                relation,
                self._ref(subject_entry["entity"]),
                self._ref(object_entry["entity"]),
                grounds,
            )
            index["links"][key] = {
                "assertion": assertion.data(),
                "note": source.data(),
                "relation": relation,
                "subject": subject,
                "object": object_,
            }
        return key

    def pose_enquiry(self, key: str, note: Note, about: list[str]) -> str:
        with self._change() as (change, index):
            if key in index["enquiries"]:
                raise ValueError(f"Enquiry {key} already exists.")
            entity = change.entity(f"enquiry-{key}", self.scope, "enquiry")
            source, span = self._note_source(change, f"enquiry-{key}", note, None)
            grounds = ((span, *(self.support_ref(index, handle) for handle in about)),)
            posed = change.assertion(f"posed-{key}", self.scope, "posed_as", entity, entity, grounds)
            index["enquiries"][key] = {
                "entity": entity.data(),
                "posed": posed.data(),
                "note": source.data(),
                "about": list(about),
            }
        return key

    def update_understanding(self, participant: str, cuv: str, status: str, ground: str, reason: str) -> bool:
        """Record the current assessment without replacing the participant or the CUV."""
        if status not in ("assumed", "demonstrated", "clarification-needed"):
            raise ValueError(f"Unknown understanding status {status!r}.")
        key = sha256(f"{participant}:{cuv}".encode()).hexdigest()[:24]
        with self._change() as (change, index):
            prior = index["understandings"].get(key)
            statement = index["statements"][ground]
            if status != "assumed" and statement["speaker"] != participant:
                raise ValueError("A participant assessment requires their own dialogue.")
            if prior and (status == "assumed" or ground in prior["grounds"]):
                return False
            grounds = [*prior["grounds"], ground] if prior else [ground]
            cuv_entry = index["cuvs"][cuv]
            note = Note(reason, "understanding", "provisional", extra={"status": status})
            source, span = self._note_source(change, f"understanding-{key}", note, prior)
            evidence = [
                self._ref(index["statements"][h].get("expressed_by", index["statements"][h]["states"]))
                for h in grounds
            ]
            assertion = change.assertion(
                f"understanding-{key}",
                self.scope,
                "understands",
                self._participant(change, index, participant),
                self._ref(cuv_entry["entity"]),
                ((span, self._ref(cuv_entry["content"]), *evidence),),
                prior=self._ref(prior["assertion"]) if prior else None,
            )
            index["understandings"][key] = {
                "participant": participant,
                "cuv": cuv,
                "status": status,
                "grounds": grounds,
                "note": source.data(),
                "assertion": assertion.data(),
            }
        return True

    def record_decline(self, participant: str, enquiry: str, ground: str) -> bool:
        """Record a host-identified response to an enquiry directed to this participant."""
        with self._change() as (change, index):
            entry = index["enquiries"][enquiry]
            statement = index["statements"][ground]
            if self.note(entry["note"])["extra"]["direction"] != f"ask {participant}":
                raise ValueError("The enquiry was not directed to this participant.")
            if statement["speaker"] != participant:
                raise ValueError("A decline requires the participant's own response.")
            if enquiry in index["declines"]:
                return False
            assertion = change.assertion(
                f"declined-{enquiry}",
                self.scope,
                "declined",
                self._ref(index["participants"][participant]),
                self._ref(entry["entity"]),
                ((self._ref(statement["expressed_by"]), self._ref(entry["posed"])),),
            )
            index["declines"][enquiry] = {
                "participant": participant,
                "about": entry["about"],
                "ground": ground,
                "assertion": assertion.data(),
            }
        return True

    def save_view(self, participant: str, view: dict) -> bool:
        """Revisable presentation with an exact Tirzah mapping to its basis."""
        with self._change() as (change, index):
            prior = index["views"].get(participant)
            handles = dict.fromkeys([view["focus"], *view["sequence"], *view["grounds"]])
            refs = [self.support_ref(index, handle) for handle in handles]
            refs.extend(
                self._ref(entry["assertion"])
                for entry in index["understandings"].values()
                if entry["participant"] == participant and entry["cuv"] in handles
            )
            if prior:
                previous = self.engine.read(self.principal, self._ref(prior["mapping"]))
                if self.note(prior["note"]) == view and previous["assertions"] == [r.data() for r in refs]:
                    return False
            mapping = change.mapping(
                f"view-{participant}",
                self.scope,
                tuple(refs),
                prior=self._ref(prior["mapping"]) if prior else None,
            )
            source = change.source(
                f"note-view-{participant}",
                self.scope,
                json.dumps(view, sort_keys=True),
                prior=self._ref(prior["note"]) if prior else None,
            )
            index["views"][participant] = {"note": source.data(), "mapping": mapping.data()}
        return True

    # ----- inspection ------------------------------------------------------

    def note(self, ref_data) -> dict:
        return json.loads(self.engine.read(self.principal, self._ref(ref_data))["text"])

    def history(self, cuv_key: str) -> list[dict]:
        """Every revision of a CUV's meaning, earliest first, with exact grounds."""
        current = self._ref(self.index()["cuvs"][cuv_key]["content"])
        revisions = []
        for number in range(1, current.revision + 1):
            record = self.engine.read(self.principal, self.tz.Ref("assertion", current.key, number))
            grounds = record["ground_groups"][0]
            note_ref = next(item["ref"] for item in grounds if item["ref"][0] == "source")
            revisions.append(
                {
                    "assertion": record["ref"],
                    "recorded_at": record["recorded_at"],
                    "recorded_by": record["recorded_by"],
                    "note": self.note(note_ref),
                    "grounds": [item["ref"] for item in grounds],
                }
            )
        return revisions

    def state(self) -> dict:
        """Current inspectable understanding, as handles plus content."""
        index = self.index()
        statements = {
            key: {
                "document": entry["document"],
                "section": entry["section"],
                "speaker": entry["speaker"],
                "text": entry["text"],
            }
            for key, entry in index["statements"].items()
        }
        cuvs = {
            key: {**self.note(entry["note"]), "support": entry["support"], "revision": entry["content"][2]}
            for key, entry in index["cuvs"].items()
        }
        links = {
            key: {
                "relation": entry["relation"],
                "subject": entry["subject"],
                "object": entry["object"],
                **self.note(entry["note"]),
            }
            for key, entry in index["links"].items()
        }
        enquiries = {
            key: {**self.note(entry["note"]), "about": entry["about"]}
            for key, entry in index["enquiries"].items()
        }
        return {
            "documents": sorted(index["documents"]),
            "statements": statements,
            "cuvs": cuvs,
            "links": links,
            "enquiries": enquiries,
            "understandings": index["understandings"],
            "declines": index["declines"],
            "views": {key: self.note(entry["note"]) for key, entry in index["views"].items()},
        }
