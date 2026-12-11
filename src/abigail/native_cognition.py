"""Opt-in contextual and rational scrutiny for the executing native model."""

from __future__ import annotations

from secrets import token_hex

from .interactive import MEMORY, READER
from .optional import MAHALATH, MEANINGS, MILCAH, _load


class NativeCognition:
    def __init__(self, mind, mahalath_root=None, milcah_root=None):
        self.mind = mind
        self.mahalath_root = mahalath_root
        self.milcah_root = milcah_root
        self.prepared = None
        if mahalath_root is not None:
            _load("mahalath.tirzah_intake", mahalath_root, MAHALATH)
        if milcah_root is not None:
            _load("milcah.consult", milcah_root, MILCAH)

    def context(self, key, revision, start, end):
        tz, engine = self.mind.open()
        span = tz.Span(tz.Ref("source", key, revision), start, end)
        if end - start > 800:
            raise ValueError("Context discovery accepts one bounded excerpt.")
        module = _load("mahalath.tirzah_intake", self.mahalath_root, MAHALATH)
        lexicon = module.TirzahLexicon(engine, READER, MEANINGS)
        return lexicon.discover_context(span, source_scope=MEMORY, context_id="native-inquiry")

    def _disclosures(self, spans):
        if not 2 <= len(spans) <= 5:
            raise ValueError("Choose two to five exact authorised excerpts. Put the candidate last.")
        tz, engine = self.mind.open()
        refs = []
        for item in spans:
            if not isinstance(item, dict) or set(item) != {"key", "revision", "start", "end"}:
                raise ValueError("Each excerpt needs a key, revision, start and end.")
            span = tz.Span(tz.Ref("source", item["key"], item["revision"]), item["start"], item["end"])
            if span.end - span.start > 500:
                raise ValueError("An excerpt may contain up to 500 characters.")
            refs.append(span)
        records = engine.read_exact(READER, *(span.source for span in refs), scopes=(MEMORY,), current=True)
        facts = {}
        for number, (span, record) in enumerate(zip(refs, records, strict=True), 1):
            if record["scope"] != MEMORY or span.end > len(record["text"]):
                raise tz.Unavailable("Requested material is unavailable.")
            facts[f"p{number}"] = {
                "text": record["text"][span.start:span.end],
                "source": {"ref": span.source.data(), "sha256": record["sha256"], "start": span.start, "end": span.end},
            }
        return facts

    def prepare(self, spans):
        milcah = _load("milcah.consult", self.milcah_root, MILCAH)
        facts = self._disclosures(spans)
        items = [{"id": key, "text": value["text"]} for key, value in facts.items()]
        token = token_hex(16)
        request = milcah.bind_disclosures({
            "request_id": token, "scope": MEMORY, "propositions": items[:-1], "candidate": items[-1],
            "max_model_calls": 1,
        }, facts)
        prompt = milcah.prepare_consultation(request)
        self.prepared = (token, spans, request)
        return {"token": token, "instructions": prompt, "candidate": items[-1]["id"]}

    def finish(self, token, response):
        if self.prepared is None or self.prepared[0] != token:
            return {"status": "unavailable"}
        _, spans, request = self.prepared
        self.prepared = None
        self._disclosures(spans)
        milcah = _load("milcah.consult", self.milcah_root, MILCAH)
        scrutiny = _load("milcah.substantiation", self.milcah_root, MILCAH)
        result = milcah.complete_consultation(request, response)
        view = scrutiny.inspect_transitions(result, request, [request["candidate"]["id"]])
        self._disclosures(spans)
        return {
            "status": view["status"], "scope": MEMORY, "supplier": MILCAH, "stop": view["stop"], "coverage": view["coverage"],
            "sources": [{"id": p["id"], **p["source"]} for p in request["propositions"] + [request["candidate"]]],
            "transitions": view["transitions"],
            "unplaced_gaps": view["unplaced_gaps"],
            "relation_usage": "Stated argument role. Applicability and sufficiency remain advisory.",
        }
