"""Opt-in contextual and rational scrutiny for the executing native model."""

from __future__ import annotations

import json
from secrets import token_hex

from .interactive import MEMORY, READER
from .optional import MAHALATH, MEANINGS, MILCAH, _load


class NativeCognition:
    """Optional meaning and scrutiny tools used inside the host's own model session."""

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


def visible_meanings(mind, root, text, turn):
    """Show scoped candidate definitions without persisting the visible prompt."""
    import subprocess

    from .retention import MAX_TEXT

    tz, engine = mind.open()
    try:
        engine.read_exact(READER, scopes=(MEMORY, MEANINGS))
        module = _load("mahalath.tirzah_intake", root, MAHALATH)
        lexicon = module.TirzahLexicon(engine, READER, MEANINGS)
        candidates = lexicon.discover_visible(text[:MAX_TEXT], context_id=turn, limit=3)["candidates"]
    except (tz.Unavailable, tz.Denied, tz.Bounds, ValueError, ImportError, OSError, subprocess.SubprocessError):
        return None
    if not candidates:
        return None
    lines = []
    for candidate in candidates:
        line = json.dumps(candidate, ensure_ascii=False)
        if sum(map(len, lines)) + len(line) <= 1700:
            lines.append(line)
    if lines:
        return ("Visible-turn semantic candidates. Check contextual applicability. Keep a grounded interpretation "
                "or unresolved ambiguity only when pertinent, quoting the visible occurrence.\n" + "\n".join(lines))
    return None


def define(mind, root, term, sense, quote, turn, refines=None):
    """Keep one sense of a term in Mahalath, grounded in words the person just used."""
    import hashlib

    from . import retention
    from .exchange import heard
    from .interactive import ADMIN, exclusive_lock

    term, sense = term.strip(), sense.strip()
    if not 1 <= len(term) <= 80 or not 1 <= len(sense) <= 400:
        raise ValueError("Give a term of at most 80 characters and a sense of at most 400.")
    with exclusive_lock(mind.home / "authority.lock"):
        visible = retention._visible_turn(mind, turn)
        if mind.paused.exists() or visible is None:
            return {"status": "refused", "reason": "Use the current turn reference from the trusted prompt hook."}
        visible = heard(visible, quote)
        if quote not in visible["text"] or term.casefold() not in quote.casefold():
            return {"status": "refused", "reason": "Quote the exact words of this prompt that contain the term."}
        tz, engine = mind.open()
        lexicon = _load("mahalath.tirzah_intake", root, MAHALATH).TirzahLexicon(engine, ADMIN, MEANINGS)
        known = lexicon.meanings_for(term)
        for meaning in known:
            if retention.normalise(lexicon.sense(meaning)["sense"]) == retention.normalise(sense):
                return {"status": "unchanged", "reference": [meaning.meaning_id, int(meaning.revision)]}
        current = next((item for item in known if item.meaning_id == refines), None)
        if refines is not None and current is None:
            return {"status": "refused", "reason": "That is not a current meaning of this term."}
        name = "said-" + hashlib.sha256(json.dumps([quote, visible["session"], visible["turn"]]).encode()).hexdigest()[:16]
        source = retention._latest(tz, engine, ADMIN, MEANINGS, "source", lexicon.key(name))
        source = source or lexicon.record_input(name, quote, speaker=visible["speaker"])
        grounds = lexicon.occurrences(source, term, "conversation")
        if current is None:
            meaning = lexicon.admit(term, sense, grounds)
        else:
            event = lexicon.mature(current, sense, grounds)
            lexicon.request_reconsideration(event)
            meaning = event.current
    return {"status": "refined" if current else "defined", "reference": [meaning.meaning_id, int(meaning.revision)],
            "other_senses": len(known) - bool(current)}


def select_inquiry(mind, root, *, key, judgement, capacity, turn, grounds, quote):
    """Check and keep a single disposition in the ordinary memory transaction."""
    from . import retention
    from .interactive import ADMIN, exclusive_lock
    from .optional import DEBORAH

    if not isinstance(key, str) or not retention.KEY.fullmatch(key) or len(grounds) > 5:
        raise ValueError("Supply a retained question key and at most five additional grounds.")
    if not all(isinstance(ground, str) for ground in grounds):
        raise ValueError("Additional grounds must be exact source keys or revisions.")
    module = _load("deborah.runtime.pertinence", root, DEBORAH)
    selected, = module.assess({"inquiries": [{"id": key, **judgement}]}, [key], capacity)
    if selected["plan"] == "no-change":
        return {"status": "unchanged", "decision": selected}
    tz, engine = mind.open()
    concept = f"decision-{key}"
    with exclusive_lock(mind.home / "authority.lock"):
        try:
            question = engine.latest(READER, MEMORY, "source", key)
            record_ref = engine.latest(ADMIN, retention.UNDERSTANDING, "source", retention._record_key(key))
            record = retention._body(engine, ADMIN, record_ref)
        except tz.Unavailable:
            return {"status": "unavailable"}
        if record["kind"] != "question":
            return {"status": "refused", "reason": "Choose a retained question."}
        statement = "Inquiry disposition for " + record["statement"][:550]
        disposition_key = retention._identity(statement, "question", "self", None, concept)
        previous = retention._latest(tz, engine, ADMIN, retention.UNDERSTANDING,
                                     "source", retention._record_key(disposition_key))
        if selected["decision"] == "reopen":
            prior = retention._body(engine, ADMIN, previous) if previous else {}
            new_keys = [ground.split("@", 1)[0] for ground in grounds]
            known = {tuple(ref) for ref in prior.get("grounds", [])}
            exact = [retention._latest(tz, engine, READER, MEMORY, "source", candidate)
                     for candidate in new_keys if candidate != key]
            additional = any(ref and tuple(ref.data()) not in known for ref in exact)
            new_quote = bool(quote and quote not in prior.get("quotes", []))
            if not (prior.get("context") or "").startswith("defer") or not (additional or new_quote):
                return {"status": "refused", "reason": "Reopening needs a prior deferral and distinct current grounds."}
        note = selected["reopen_when"] or selected["trigger"]
        context = selected["plan"] + (f" — {note}" if note else "")
        pertinence = selected["dimensions"] or {"intentionality": "Preserve the stated condition for reconsideration."}
        result = retention._retain(
            mind, statement, "question", "self", pertinence, turn, quote or None,
            [f"{key}@{question.revision}", *grounds],
            [{"key": key, "relation": "reopens_when" if selected["reopen_when"] else "refines"}],
            None, None, context, concept,
        )
        return {**result, "decision": selected}
