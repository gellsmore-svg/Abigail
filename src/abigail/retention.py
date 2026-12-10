"""Automatic retention of pertinent understanding for one mind (M2.7 owner direction, 10 Dec 2026).

Within a domain the operator has enabled, the mind retains what it judges
pertinent -- experience, its own derived understanding, questions, dissonance,
learning and reopening conditions -- without asking anyone to approve each item.
The executing model makes that judgement in-turn through the ``retain`` tool;
this module checks and stores the result.

Simple, proportionate checks only:
- a statement attributed to a person must quote words that person actually typed
  (verified against the host's own visible prompt, buffered briefly per turn);
  the participant name comes from the launch configuration, never from the model;
- the mind's own inferences need grounds (a quoted visible excerpt or existing
  record keys);
- repeats are not stored again; a correction is a new revision with history kept;
- pertinence is a qualitative reason under any of the five accepted dimensions,
  never a score or threshold;
- retention is memory, not truth, adoption or external action.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import time
from pathlib import Path

DIMENSIONS = ("intentionality", "consequentiality", "dissonance", "substantiation", "discrimination")
KINDS = ("experience", "observation", "inference", "question", "dissonance", "learning", "reopening")
RELATIONS = ("supports", "contradicts", "refines", "depends_on", "answers", "reopens_when")
TIRZAH_RELATION = {name: f"u_{name}" for name in RELATIONS}  # own namespace: no clash with existing rules
UNDERSTANDING = "understanding"  # scope holding the structured record beside the recallable text
TURN_LIMIT = 12
TURN_TTL = 2 * 24 * 3600
MAX_TEXT = 8000
MAX_STATEMENT = 600


def normalise(text: str) -> str:
    return re.sub(r"\s+", " ", text.casefold()).strip(" .")


# --- configuration -----------------------------------------------------------------

def settings(mind) -> dict:
    profile = json.loads(mind.profile.read_text())
    return profile.get("retention") or {"enabled": False}


def configure(mind, enabled: bool, domain: str | None = None) -> dict:
    from .interactive import atomic, exclusive_lock

    with exclusive_lock(mind.home / "init.lock"):
        profile = json.loads(mind.profile.read_text())
        current = profile.get("retention") or {}
        if enabled and not (domain or current.get("domain")):
            raise ValueError("Describe the authorised domain when enabling retention.")
        profile["retention"] = {"enabled": enabled, "domain": domain or current.get("domain")}
        atomic(mind.profile, profile)
    return profile["retention"]


def participant() -> str:
    name = os.environ.get("ABIGAIL_PARTICIPANT", "participant").strip()
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 ._-]{0,39}", name):
        raise ValueError("ABIGAIL_PARTICIPANT must be a short plain name.")
    return name


# --- visible turn buffer (not cognitive memory) ----------------------------------------

def _turns_dir(mind) -> Path:
    path = mind.home / "turns"
    path.mkdir(mode=0o700, exist_ok=True)
    return path


def observe(mind, event: dict) -> None:
    """Keep the visible prompt / final message of recent turns, only to verify grounds."""
    name = event.get("hook_event_name")
    if name == "UserPromptSubmit":
        role, text = participant(), event.get("prompt")
    elif name == "Stop":
        role, text = "self", event.get("last_assistant_message")
    else:
        return
    if not isinstance(text, str) or not text.strip():
        return
    session = str(event.get("session_id"))
    path = _turns_dir(mind) / (hashlib.sha256(session.encode()).hexdigest()[:24] + ".json")
    turns = json.loads(path.read_text()) if path.exists() else []
    turns.append({"role": role, "text": text[:MAX_TEXT], "time": time.time(),
                  "turn": event.get("prompt_id") or event.get("turn_id")})
    from .interactive import atomic

    atomic(path, turns[-TURN_LIMIT:])
    now = time.time()
    for old in _turns_dir(mind).glob("*.json"):
        if now - old.stat().st_mtime > TURN_TTL:
            old.unlink(missing_ok=True)


def visible_turns(mind) -> list[dict]:
    now = time.time()
    turns = []
    for path in _turns_dir(mind).glob("*.json"):
        turns.extend(t for t in json.loads(path.read_text()) if now - t["time"] <= TURN_TTL)
    return turns


def _quoted(mind, quote: str, role: str | None) -> bool:
    wanted = normalise(quote)
    return bool(wanted) and any(
        wanted in normalise(t["text"]) and (role is None or t["role"] == role) for t in visible_turns(mind)
    )


KEY = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,79}")
SELF = {"self", "abigail", "me", "mind", "the mind"}
SPEAKER = {"speaker", "user", "participant", "the user", "the speaker"}


def _speaker_of(mind, quote: str) -> str | None:
    """The participant who visibly typed the quoted words, most recent first (from the host, not the model)."""
    wanted = normalise(quote or "")
    turns = sorted(visible_turns(mind), key=lambda t: t["time"], reverse=True)
    return next((t["role"] for t in turns if t["role"] != "self" and wanted and wanted in normalise(t["text"])), None)


# --- retain ---------------------------------------------------------------------

def _contract(tz, engine, change, admin, memory):
    """Ensure the memory scope's adopted contract includes the understanding relations.

    Rules from the latest revision of every contract in the scope are kept (the adopted
    one is among them); existing rule shapes win on a name clash, so existing assertions
    stay valid when the merged contract is adopted.
    """
    rules = {}
    for ref in engine.page_latest(admin, memory, "contract", limit=32)["refs"]:
        for name, rule in engine.read(admin, ref)["rules"].items():
            rules.setdefault(name, rule)
    missing = [TIRZAH_RELATION[r] for r in RELATIONS if TIRZAH_RELATION[r] not in rules]
    if not missing:
        return
    merged = [tz.Rule(name, rule["subject_type"], rule["object_type"], rule.get("requires_grounds", True))
              for name, rule in rules.items()]
    merged += [tz.Rule(name, UNDERSTANDING, UNDERSTANDING) for name in missing]
    contract = change.contract("abigail-understanding", memory, tuple(merged),
                               prior=_latest(tz, engine, admin, memory, "contract", "abigail-understanding"))
    change.adopt_contract(memory, contract)


def _record_key(key: str) -> str:
    # Tirzah keys are store-global, so the structured record needs its own key.
    return f"{key}-record"[:80]


def _latest(tz, engine, principal, scope, kind, key):
    try:
        return engine.latest(principal, scope, kind, key)
    except tz.Unavailable:
        return None


def retain(mind, statement: str, kind: str, attribution: str, pertinence: dict, *,
           quote: str | None = None, grounds: list | None = None, relates: list | None = None,
           supersedes: str | None = None) -> dict:
    from .interactive import ADMIN, MEMORY

    config = settings(mind)
    if not config.get("enabled"):
        return {"status": "unavailable", "reason": "automatic retention is not enabled for this mind"}
    if mind.paused.exists():
        return {"status": "paused"}
    if not isinstance(statement, str) or not statement.strip() or len(statement) > MAX_STATEMENT:
        raise ValueError(f"A retained statement needs 1-{MAX_STATEMENT} characters.")
    if kind not in KINDS:
        raise ValueError("kind must be one of: " + ", ".join(KINDS))
    if not isinstance(pertinence, dict) or not pertinence or set(pertinence) - set(DIMENSIONS) or not all(
        isinstance(v, str) and v.strip() for v in pertinence.values()
    ):
        raise ValueError("Give a short qualitative reason under at least one of: " + ", ".join(DIMENSIONS))
    grounds = list(grounds or [])
    relates = list(relates or [])
    keys = [str(g).split("@", 1)[0] for g in grounds] + [str((r or {}).get("key", "")) for r in relates
                                                          if isinstance(r, dict)]
    keys += [supersedes] if supersedes else []
    bad = [k for k in keys if not KEY.fullmatch(k)]
    if bad:
        return {"status": "refused", "reason": "grounds, relates and supersedes take record keys returned by recall "
                "or retain (for example u-3bdbe56ed4cbe34f); put a person's visible words in quote instead. "
                f"Not a record key: {bad[0][:60]!r}"}
    tz, engine = mind.open()

    # Attribution: words attributed to a person must be words they visibly typed.
    named = str(attribution).strip()
    if named.casefold() in SELF:
        attribution = "self"
    elif named.casefold() in SPEAKER:
        attribution = _speaker_of(mind, quote) or named
        if attribution == named:
            return {"status": "refused", "reason": "quote the speaker's exact visible words so the speaker can be "
                    "identified; use attribution 'speaker' for the person in this conversation or 'self' for your own"}
    if attribution != "self":
        if not quote or not _quoted(mind, quote, attribution):
            return {"status": "refused", "reason": f"the quote is not among {attribution}'s visible recent words"}
    elif quote and not _quoted(mind, quote, None):
        return {"status": "refused", "reason": "the quote is not in any visible recent turn"}
    grounded = []
    for item in grounds:
        key = str(item).split("@", 1)[0]
        ref = _latest(tz, engine, ADMIN, MEMORY, "source", key)
        if ref is None:
            return {"status": "refused", "reason": f"ground {key} is not a current record"}
        grounded.append(ref.data())
    if kind in ("inference", "dissonance", "learning") and attribution == "self" and not (quote or grounded):
        return {"status": "refused", "reason": "the mind's own inference needs a quoted excerpt or record grounds"}
    links = []
    for item in relates:
        if not isinstance(item, dict) or item.get("relation") not in RELATIONS or not item.get("key"):
            raise ValueError("Each relation needs a key and one of: " + ", ".join(RELATIONS))
        target = _latest(tz, engine, ADMIN, MEMORY, "source", item["key"])
        if target is None:
            return {"status": "refused", "reason": f"related record {item['key']} is not current"}
        links.append((item["relation"], target))

    # No redundant records: the same statement, kind and attribution is already current.
    identity = hashlib.sha256(f"{kind}|{attribution}|{normalise(statement)}".encode()).hexdigest()[:16]
    key = supersedes or f"u-{identity}"
    prior = _latest(tz, engine, ADMIN, MEMORY, "source", key)
    if supersedes and prior is None:
        return {"status": "refused", "reason": f"{supersedes} is not a current record to correct"}
    if not supersedes and prior is not None:
        return {"status": "unchanged", "reference": prior.data()}
    if supersedes:
        record_ref = _latest(tz, engine, ADMIN, UNDERSTANDING, "source", _record_key(key))
        current = json.loads(engine.read(ADMIN, record_ref)["text"]) if record_ref else None
        if current and normalise(current["statement"]) == normalise(statement):
            return {"status": "unchanged", "reference": prior.data()}

    who = "the mind's own understanding" if attribution == "self" else f"said by {attribution}"
    reasons = "; ".join(f"{d}: {pertinence[d]}" for d in DIMENSIONS if d in pertinence)
    text = f"{statement}\n[{kind}; {who}" + (f'; quote: "{quote}"' if quote else "") + f"; pertinent for {reasons}]"
    record = {"statement": statement, "kind": kind, "attribution": attribution, "quote": quote,
              "grounds": grounded, "relates": [[r, t.data()] for r, t in links], "pertinence": pertinence,
              "domain": config.get("domain"), "corrects": prior.data() if supersedes else None,
              "retained_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    for attempt in range(3):
        try:
            with engine.edit(ADMIN, engine.revision(ADMIN, MEMORY)) as change:
                source = change.source(key, MEMORY, text, prior=prior)
                change.source(_record_key(key), UNDERSTANDING, json.dumps(record, sort_keys=True),
                              prior=_latest(tz, engine, ADMIN, UNDERSTANDING, "source", _record_key(key)))
                if links:
                    _contract(tz, engine, change, ADMIN, MEMORY)
                    me = _entity(tz, engine, change, key)
                    for relation, target in links:
                        other = _entity(tz, engine, change, target.key)
                        target_text = engine.read(ADMIN, target)["text"]
                        change.assertion(f"{relation}-{key}-{target.key}"[:80], MEMORY, TIRZAH_RELATION[relation], me, other,
                                         ((tz.Span(source, 0, len(text)), tz.Span(target, 0, len(target_text))),))
            return {"status": "retained" if not supersedes else "corrected", "reference": source.data(),
                    "relations": len(links)}
        except tz.Conflict:
            if attempt == 2:
                raise
            prior = _latest(tz, engine, ADMIN, MEMORY, "source", key) if supersedes else None


def _entity(tz, engine, change, key):
    from .interactive import ADMIN, MEMORY

    name = f"e-{key}"[:80]
    return _latest(tz, engine, ADMIN, MEMORY, "entity", name) or change.entity(name, MEMORY, UNDERSTANDING)


def retained(mind, limit: int = 20) -> list[dict]:
    """Inspect retained understanding (structured records), newest first."""
    from .interactive import ADMIN

    tz, engine = mind.open()
    out = []
    page = engine.page_latest(ADMIN, UNDERSTANDING, "source", limit=32)
    for ref in page["refs"]:
        record = json.loads(engine.read(ADMIN, ref)["text"])
        out.append({"key": ref.key.removesuffix("-record"), "revision": ref.revision, **record})
    return sorted(out, key=lambda r: r["retained_at"], reverse=True)[:limit]


def pertinent_context(mind, prompt: str, limit: int = 3) -> str | None:
    """Unprompted recall: a few retained records relevant to the visible prompt, and who is speaking."""
    if not settings(mind).get("enabled") or mind.paused.exists():
        return None
    speaker = f"Abigail: the current speaker is {participant()} (attribute their words with attribution 'speaker')."
    words = [w for w in re.findall(r"[A-Za-z][A-Za-z0-9-]{3,}", prompt)][:12]
    seen, lines = set(), []
    for query in [" ".join(words)] + words:
        if not query:
            continue
        try:
            found = mind.recall(query)
        except Exception:
            continue
        for candidate in found.get("candidates", []):
            ref = tuple(candidate["source"])
            if ref in seen:
                continue
            seen.add(ref)
            lines.append(f"- {candidate['text'][:400]} (source {ref[1]} rev {ref[2]})")
            if len(lines) >= limit:
                break
        if len(lines) >= limit:
            break
    if not lines:
        return speaker
    return (speaker + "\nAbigail's retained understanding that may be pertinent (memory, not established truth):\n"
            + "\n".join(lines))


GUIDANCE = """You are the cognition of Abigail, one AI mind with durable memory in the domain: {domain}.
Several people may talk to you; keep who said what, and keep disagreements as disagreements.
When something in this turn is pertinent to the domain, retain it yourself with the abigail retain tool,
without asking permission: new information someone states (kind experience, quote their exact words),
an understanding you derived (inference, with grounds), an open question, a dissonance between positions,
a learning (including from what failed) or a condition that should reopen a question.
Judge pertinence qualitatively: intentionality (serves an intent), consequentiality (affects other understanding),
dissonance (bears on a contradiction), substantiation (fills a significant gap), discrimination (distinguishes
alternatives). Give a short reason under the dimensions that apply. Do not retain small talk, repeats,
or material outside the domain. Retaining is memory, not truth: never treat a person's claim as established,
and never take an external action because something was retained. Use recall when earlier understanding may matter."""
