"""Optional cognitive capabilities over explicitly disclosed Tirzah material."""

from __future__ import annotations

from dataclasses import asdict
from importlib import import_module
from pathlib import Path

from .interactive import ADMIN, MEMORY, READER, LocalMind, supplier

MAHALATH = "f63d4ad350fe3f0be2151f3976aaa880620e0537"
MILCAH = "9118416f3684a3aa5af5153934c5bceccbf588fd"
MEANINGS = "meanings"


def _load(module: str, root: Path, revision: str):
    root = root.resolve()
    supplier(str(root), revision)
    imported = import_module(module)
    if not Path(imported.__file__).resolve().is_relative_to(root / "src"):
        raise ValueError(f"Expected {module} from the pinned supplier checkout.")
    return imported


def contextual_read(mind: LocalMind, root: Path, span, context_id: str, *, applicable=None):
    """Interpret a disclosed span under the separate meanings grant."""
    _, engine = mind.open()
    module = _load("mahalath.tirzah_intake", root, MAHALATH)
    lexicon = module.TirzahLexicon(engine, READER, MEANINGS)
    return asdict(lexicon.resolve_span(span, source_scope=MEMORY, context_id=context_id, applicable=applicable))


def consult(mind: LocalMind, root: Path, request: dict, spans: dict, transition_ids: list[str], submit=None):
    """Deliver only checked disclosures to a caller-owned, optional frontier route."""
    tz, engine = mind.open()
    milcah = _load("milcah.consult", root, MILCAH)
    scrutiny = _load("milcah.substantiation", root, MILCAH)
    errors = milcah.validate_request(request)
    if errors:
        raise ValueError("Invalid Milcah consultation request.")
    originals = request["propositions"] + [request["candidate"]]
    if set(spans) != {item["id"] for item in originals}:
        raise ValueError("Supply an exact authorised span for each proposition.")

    def check_disclosure():
        records = engine.read_exact(READER, *(spans[item["id"]].source for item in originals), scopes=(MEMORY,))
        checked = []
        for item, record in zip(originals, records, strict=True):
            span = spans[item["id"]]
            text = record["text"]
            if record["scope"] != MEMORY or span.end > len(text) or text[span.start:span.end] != item["text"]:
                raise tz.Unavailable("Requested material is unavailable.")
            checked.append({
                "proposition": item["id"], "source": span.source.data(), "sha256": record["sha256"],
                "start": span.start, "end": span.end,
            })
        return checked

    check_disclosure()
    result = milcah.consult(request, submit)
    view = scrutiny.inspect_transitions(result, request, transition_ids)
    evidence = check_disclosure()
    return {"supplier": MILCAH, "evidence": evidence, "consultation": result, "scrutiny": view}


DEBORAH = "06cccc941a0e69e9ac060bd7c9391ed2a0154a87"
REFLECTIONS = "reflections"


def _disclosed_sources(engine, grounds):
    records = engine.read_exact(READER, *grounds, scopes=(MEMORY,))
    if any(record["scope"] != MEMORY for record in records):
        from tirzah.experimental.consumer import Unavailable

        raise Unavailable("Requested material is unavailable.")
    return records


def stage_reflection(mind: LocalMind, root: Path, key: str, *, purpose, question, context, alternatives, grounds):
    """Stage one explicitly bounded investigation over the local disclosed sources."""
    _, engine = mind.open()
    module = _load("deborah.runtime.inquiry", root, DEBORAH)
    expected = engine.revision(ADMIN, REFLECTIONS)
    _disclosed_sources(engine, grounds)
    request = module.Inquiry(purpose, question, context, alternatives, grounds, max_attempts=1)
    with engine.edit(ADMIN, expected) as change:
        change.require_current(*grounds)
        change.grant(READER, REFLECTIONS, {"read", "write"})
        return change.work(key, REFLECTIONS, request.payload(), trigger=grounds[0])


def reflect_once(mind: LocalMind, root: Path, work, *, authorize, investigate):
    """Run one named work item through a caller-owned route and explicit authority check."""
    tz, engine = mind.open()
    module = _load("deborah.runtime.inquiry", root, DEBORAH)

    def allowed(principal, scope, reference, request):
        if mind.paused.exists() or authorize(reference, request) is not True:
            return False
        try:
            _disclosed_sources(engine, request.grounds)
        except tz.Unavailable:
            return False
        return True

    return module.run_once(engine, READER, REFLECTIONS, work, authorize=allowed, investigate=investigate)
