"""Persistent reconsideration for the local interactive mind."""

from __future__ import annotations

import fcntl
import hashlib
import json
import time
from collections import defaultdict, deque

from . import retention
from .interactive import ADMIN, MEMORY, READER, exclusive_lock
from .quiet_worker import ClaudeRunner, CodexRunner, RateLimited

MAX_INPUTS = 8
MAX_VISITED = 64


def _scope(domain):
    return "quiet-" + hashlib.sha256(domain.encode()).hexdigest()[:32]


def enqueue(tz, engine, change, source, record, sequence, dependencies):
    """Queue reconsideration for a changed record and for everything that depends on it."""
    scope = _scope(record["domain"])
    change.work(
        f"{scope}-{sequence:020d}",
        scope,
        {
            "kind": "semantic-intake" if record["concept"] else "reconsideration",
            "concept": record["concept"],
            "retained_at": record["retained_at"],
        },
        trigger=source,
    )
    for key in set(dependencies) - {source.key}:
        if not key.startswith("u-") or len(key) != 18:
            continue
        impact = "impact-" + _index(scope, key)
        prior = retention._latest(tz, engine, ADMIN, scope, "source", impact)
        change.source(impact, scope, str(sequence), prior=prior)


def _page(engine, domain, after=None, limit=32):
    page = engine.page_latest(ADMIN, retention.UNDERSTANDING, "source", limit=limit, after=after)
    records = {}
    for row in engine.read_exact(ADMIN, *page["refs"], current=True):
        record = json.loads(row["text"])
        if record["domain"] == domain:
            records[row["ref"][1].removesuffix("-record")] = (row["ref"][2], record)
    return records, page["next"]


def _dependencies(record):
    for ground in record["grounds"]:
        yield "ground", ground
    yield from record["relates"]


def _material(tz, engine, domain, trigger, cancelled, cursor=None):
    from .ontology import still_current

    cursor = cursor or {}
    after = cursor.get("after")
    offset = cursor.get("offset", 0)
    records, following = _page(engine, domain, after)
    reverse = defaultdict(list)
    for key, (_, record) in records.items():
        for _, target in _dependencies(record):
            reverse[target[1]].append(key)

    pending = deque([trigger.key])
    visited = set()
    ordered = []
    missing = False
    while pending and len(visited) < MAX_VISITED:
        if cancelled():
            raise InterruptedError
        key = pending.popleft()
        if key in visited:
            continue
        visited.add(key)
        if key not in records:
            ref = retention._latest(
                tz, engine, ADMIN, retention.UNDERSTANDING, "source", retention._record_key(key)
            )
            if ref is None or (body := retention._body(engine, ADMIN, ref))["domain"] != domain:
                missing = True
                continue
            records[key] = (ref.revision, body)
        revision, record = records[key]
        ordered.append(tz.Ref("source", key, revision))
        pending.extend(reverse[key])
        pending.extend(target[1] for _, target in _dependencies(record))
    stop = offset + MAX_INPUTS - 1
    selected = {ref.key: ref for ref in ordered[:1] + ordered[1 + offset : 1 + stop]}
    continuation = None
    if len(ordered) > stop + 1:
        continuation = {"after": after, "offset": stop}
    elif following:
        continuation = {"after": following, "offset": 0}
    coverage = {
        "records_considered": len(ordered),
        "after": after,
        "offset": offset,
        "unavailable_dependency": missing,
        "visit_limit": any(key not in visited for key in pending),
        "next": continuation,
    }
    if selected.get(trigger.key) != trigger:
        raise tz.Unavailable("Trigger no longer matches its retained record.")
    rows = engine.read_exact(READER, *selected.values(), scopes=(MEMORY,), current=True)
    evidence = {}
    conflicts = []
    for (key, ref), row in zip(selected.items(), rows, strict=True):
        record = records[key][1]
        if row["scope"] != MEMORY:
            raise tz.Unavailable("Outside interactive memory.")
        links = []
        for relation, target in _dependencies(record):
            if target[1] not in selected:
                continue
            live = selected[target[1]].data() == target
            links.append({"relation": relation, "original": target, "current": live})
            if relation == "contradicts":
                conflicts.append([key, target[1]])
        evidence[key] = {
            "ref": ref.data(),
            "text": row["text"],
            "sha256": row["sha256"],
            "concept": record.get("concept"),
            "links": links,
            "corrects": record.get("corrects"),
            "statement": record["statement"],
            "quote": record.get("quote"),
        }
        if ref == trigger and ref.revision > 1:
            old = tz.Ref("source", key, ref.revision - 1)
            previous = retention._body(
                engine, ADMIN, tz.Ref("source", retention._record_key(key), old.revision)
            )
            if previous["domain"] == domain:
                evidence[key]["historical"] = {"ref": old.data(), "text": engine.read(READER, old)["text"]}
    prior = {}
    scope = _scope(domain)
    for key in selected:
        pointer = retention._latest(tz, engine, ADMIN, scope, "source", _index(scope, key))
        if pointer is None:
            continue
        work = tz.Ref(*retention._body(engine, ADMIN, pointer))
        if work.key in prior:
            continue
        result = engine.read(ADMIN, work)["result"]
        if all(item[1] in selected for item in result["inputs"]) and still_current(
            tz, engine, domain, result.get("ontology")
        ):
            engine.read_exact(READER, *(tz.Ref(*ref) for ref in result["inputs"]), scopes=(MEMORY,))
            prior[work.key] = {
                "work": work.data(),
                "inputs": result["inputs"],
                "reading": result["decision"]["reading"],
                "alternatives": result["decision"]["alternatives"],
            }
        if len(prior) == 2:
            break
    return {
        "domain": domain,
        "trigger": trigger.data(),
        "evidence": evidence,
        "conflicts": conflicts,
        "partial": bool(after or offset or continuation or missing or coverage["visit_limit"]),
        "coverage": coverage,
        "prior_readings": list(prior.values()),
    }


def validate(result, material):
    fields = {"disposition", "reading", "reason", "uncertainty", "alternatives", "citations"}
    if not isinstance(result, dict) or set(result) != fields:
        raise ValueError("Expected a bounded reading.")
    if result["disposition"] not in ("refinement", "meaning-shift", "dissonance", "no-change"):
        raise ValueError("Unknown disposition.")
    alternatives = result["alternatives"]
    if not isinstance(alternatives, list) or len(alternatives) > 4:
        raise ValueError("Invalid alternatives.")
    if (
        material["conflicts"] or result["disposition"] in ("meaning-shift", "dissonance")
    ) and not alternatives:
        raise ValueError("Preserve the competing reading.")
    for value in [result["reading"], result["reason"], result["uncertainty"], *alternatives]:
        if not isinstance(value, str) or not value.strip() or len(value) > 480:
            raise ValueError("Expected concise text.")
    citations = result["citations"]
    if not isinstance(citations, dict) or citations.keys() != material["evidence"].keys():
        raise ValueError("Cite each supplied evidence record.")
    for key, quote in citations.items():
        item = material["evidence"].get(key)
        if (
            not item
            or not isinstance(quote, str)
            or not quote.strip()
            or len(quote) > 240
            or quote not in item["statement"]
            and quote not in (item["quote"] or "")
        ):
            raise ValueError("Every citation needs an exact excerpt.")
    if len(json.dumps(result, ensure_ascii=False).encode()) > 10000:
        raise ValueError("Reading exceeds the publication budget.")


def _index(scope, key):
    return f"{scope}-{key}"


def _new_dependencies(tz, engine, scope, refs, version):
    for ref in refs:
        impact = retention._latest(tz, engine, ADMIN, scope, "source", "impact-" + _index(scope, ref.key))
        if impact and int(engine.read(ADMIN, impact)["text"]) >= version:
            return True
    return False


def _meaning_change(tz, engine, scope, domain, work, refs):
    """Recover the exact wording behind a shift, including one reconsideration later."""
    for reference in [work["ref"], *work["result"]["reconsiders"][:2]]:
        item = work if reference == work["ref"] else engine.read(ADMIN, tz.Ref(*reference))
        result = item["result"]
        if item["scope"] != scope or result["decision"]["disposition"] != "meaning-shift":
            continue
        current = tz.Ref(*item["trigger"])
        if current not in refs or current.revision < 2:
            continue
        previous = tz.Ref("source", current.key, current.revision - 1)
        if previous.data() not in result["historical"]:
            continue
        pair = (previous, current)
        sources = engine.read_exact(READER, *pair, scopes=(MEMORY,))
        versions = engine.read_exact(
            ADMIN,
            *(tz.Ref("source", retention._record_key(ref.key), ref.revision) for ref in pair),
            scopes=(retention.UNDERSTANDING,),
        )
        records = [json.loads(version["text"]) for version in versions]
        if any(record["domain"] != domain for record in records):
            continue
        change = {"work": reference}
        for label, source, record in zip(("superseded", "current"), sources, records, strict=True):
            change[label] = {
                "ref": source["ref"],
                "sha256": source["sha256"],
                "statement": record["statement"],
                "attribution": record["attribution"],
                "reported_source": record.get("reported_source"),
                "context": record.get("context"),
                "quote": record.get("quote"),
            }
        return change
    return None


def current_readings(mind, candidates, domain):
    """Quiet readings of the recalled records that are still based on current evidence."""
    from .ontology import still_current

    if mind.paused.exists() or retention.settings(mind) != {"enabled": True, "domain": domain}:
        return []
    tz, engine = mind.open()
    scope = _scope(domain)
    found = {}
    for _, key, revision in candidates:
        if not key.startswith("u-") or len(key) != 18:
            continue
        try:
            pointer = engine.latest(ADMIN, scope, "source", _index(scope, key))
            work = tz.Ref(*retention._body(engine, ADMIN, pointer))
            if work.key in found:
                continue
            row = engine.read(ADMIN, work)
            result = row["result"]
            refs = [tz.Ref(*ref) for ref in result["inputs"]]
            if row["scope"] != scope or tz.Ref("source", key, revision) not in refs:
                continue
            engine.read_exact(READER, *refs, scopes=(MEMORY,), current=True)
            if _new_dependencies(tz, engine, scope, refs, result["observed_version"]):
                continue
            if not still_current(tz, engine, domain, result.get("ontology")):
                continue
            change = _meaning_change(tz, engine, scope, domain, row, refs)
        except tz.Unavailable:
            continue
        found[work.key] = {"work": work.data(), **result}
        if change:
            found[work.key]["meaning_change"] = change
        if len(found) == 2:
            break
    return list(found.values())


def _activity(mind):
    try:
        return (mind.home / "authority.lock").stat().st_mtime_ns
    except FileNotFoundError:
        return 0


def _busy(mind, activity, idle):
    now = time.time()
    if mind.paused.exists() or _activity(mind) != activity or (idle and now - activity / 1e9 < idle):
        return True
    try:
        return any(
            now - path.stat().st_mtime <= retention.TURN_TTL for path in (mind.home / "turns").glob("*.json")
        )
    except FileNotFoundError:
        return True


def _step(mind, runner, idle, deadline, activity):
    config = retention.settings(mind)

    def cancelled():
        return (
            time.monotonic() >= deadline or _busy(mind, activity, idle) or retention.settings(mind) != config
        )

    if not config["enabled"] or cancelled():
        return {"status": "deferred"}
    tz, engine = mind.open()
    domain = config["domain"]
    scope = _scope(domain)
    version = engine.revision(ADMIN, scope)
    page = engine.page_latest(ADMIN, scope, "work", status="pending", limit=1)
    if not page["refs"]:
        return {"status": "idle"}
    work = page["refs"][0]
    job = engine.read(ADMIN, work)
    trigger = tz.Ref(*job["trigger"])
    try:
        latest = engine.latest(READER, MEMORY, "source", trigger.key)
        if trigger != latest:
            result = {"disposition": "superseded", "successor": latest.data()}
            refs = [latest]
        else:
            material = _material(tz, engine, domain, trigger, cancelled, job["payload"].get("cursor"))
            from .ontology import relevant

            material["ontology"] = relevant(mind, material["evidence"].keys(), domain)
            if cancelled() or engine.revision(ADMIN, scope) != version:
                return {"status": "deferred"}
            try:
                decision = runner.reflect(material, cancelled)
                validate(decision, material)
            except InterruptedError:
                return {"status": "deferred"}
            except (ValueError, OSError) as error:
                with exclusive_lock(mind.home / "authority.lock"):
                    if cancelled():
                        return {"status": "deferred"}
                    with engine.edit(ADMIN, version) as change:
                        reason = "invalid result" if isinstance(error, ValueError) else "provider unavailable"
                        if isinstance(error, RateLimited):
                            reason = "provider rate limit"
                        failed = change.fail(change.claim(work), reason)
                return {"status": "failed", "work": failed.data(), "reason": reason}
            refs = [tz.Ref(*item["ref"]) for item in material["evidence"].values()]
            result = {
                "decision": decision,
                "route": runner.name,
                "inputs": [ref.data() for ref in refs],
                "observed_version": version,
                "reconsiders": [prior["work"] for prior in material["prior_readings"]],
                "historical": [
                    row["historical"]["ref"] for row in material["evidence"].values() if "historical" in row
                ],
                "conflicts": material["conflicts"],
                "partial": material["partial"],
                "coverage": material["coverage"],
                "ontology": [[item["id"], item["revision"]] for item in material["ontology"]],
            }
            if decision["disposition"] == "no-change" and not material["partial"] and result["reconsiders"]:
                result["revalidated"] = result["reconsiders"]
        with exclusive_lock(mind.home / "authority.lock"):
            if cancelled():
                return {"status": "deferred"}
            with engine.edit(ADMIN, version) as change:
                change.require_current(*refs)
                done = change.complete(change.claim(work), result, expect_current=tuple(refs))
                if cursor := result.get("coverage", {}).get("next"):
                    suffix = hashlib.sha256(json.dumps([work.data(), cursor]).encode()).hexdigest()[:12]
                    root = job["payload"].get("root", work.key)
                    change.work(
                        f"{root}-{suffix}",
                        scope,
                        {"kind": "reconsideration", "cursor": cursor, "root": root, "previous": done.data()},
                        trigger=trigger,
                    )
                if "decision" in result and (
                    result["decision"]["disposition"] != "no-change" or result.get("revalidated")
                ):
                    for key in result["decision"]["citations"]:
                        index = _index(scope, key)
                        prior = retention._latest(tz, engine, ADMIN, scope, "source", index)
                        change.source(index, scope, json.dumps(done.data()), prior=prior)
        return {"status": "done", "work": done.data(), "result": result}
    except (InterruptedError, tz.Unavailable, tz.Conflict):
        return {"status": "deferred"}


def run(mind, runner, *, jobs=1, seconds=90, idle=30, watch=False, step=_step):
    """Run a few bounded jobs while the mind is quiet, and stop when someone uses it."""
    if not 1 <= jobs <= 8 or not 1 <= seconds <= 600 or not 0 <= idle <= 3600:
        raise ValueError("Use 1-8 jobs, 1-600 seconds and 0-3600 quiet seconds.")
    deadline = time.monotonic() + seconds
    outcomes = []
    config = retention.settings(mind)
    with (mind.home / "quiet.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return [{"status": "busy"}]
        started = (mind.home / "quiet.lock").stat().st_mtime_ns
        while len(outcomes) < jobs:
            activity = _activity(mind)
            if (
                time.monotonic() >= deadline
                or mind.paused.exists()
                or not config["enabled"]
                or retention.settings(mind) != config
                or (mind.home / "quiet.lock").stat().st_mtime_ns != started
            ):
                outcomes.append({"status": "deferred"})
                break
            if watch and _busy(mind, activity, idle):
                time.sleep(0.2)
                continue
            outcome = step(mind, runner, idle, deadline, activity)
            if watch and outcome["status"] == "idle":
                time.sleep(0.5)
                continue
            outcomes.append(outcome)
            if outcome["status"] != "done":
                break
    return outcomes


def commands(actions):
    worker = actions.add_parser("quiet-run")
    worker.add_argument("--provider", choices=("claude", "codex"), default="claude")
    worker.add_argument("--model", required=True)
    worker.add_argument("--jobs", type=int, default=1)
    worker.add_argument("--seconds", type=int, default=90)
    worker.add_argument("--idle", type=int, default=30)
    worker.add_argument(
        "--watch", action="store_true", help="Wait for quiet work within the same time budget."
    )
    history = actions.add_parser("quiet-history")
    history.add_argument("--after")
    history.add_argument("--status", choices=("pending", "done", "failed"))
    inspect = actions.add_parser("quiet-inspect")
    inspect.add_argument("key")
    inspect.add_argument("revision", type=int)
    actions.add_parser("quiet-retry").add_argument("key")
    actions.add_parser("quiet-stop")


def execute(mind, args):
    if args.action == "quiet-run":
        runner = CodexRunner if args.provider == "codex" else ClaudeRunner

        return run(
            mind,
            runner(args.model),
            jobs=args.jobs,
            seconds=args.seconds,
            idle=args.idle,
            watch=args.watch,
        )
    with exclusive_lock(mind.home / "authority.lock"):
        if args.action == "quiet-stop":
            (mind.home / "quiet.lock").touch(mode=0o600)
            (mind.home / "authority.lock").touch()
            return {"status": "interrupted"}
        config = retention.settings(mind)
        if not config["enabled"] or mind.paused.exists():
            return {"status": "unavailable"}
        tz, engine = mind.open()
        scope = _scope(config["domain"])
        if args.action == "quiet-inspect":
            try:
                latest = engine.latest(ADMIN, scope, "work", args.key)
                if not 1 <= args.revision <= latest.revision:
                    return {"status": "unavailable"}
                return engine.read(ADMIN, tz.Ref("work", args.key, args.revision))
            except tz.Unavailable:
                return {"status": "unavailable"}
        if args.action == "quiet-retry":
            version = engine.revision(ADMIN, scope)
            ref = engine.latest(ADMIN, scope, "work", args.key)
            with engine.edit(ADMIN, version) as change:
                return change.retry(ref).data()
        page = engine.page_latest(ADMIN, scope, "work", after=args.after, status=args.status, limit=16)
        return {"items": engine.read_exact(ADMIN, *page["refs"]), "next": page["next"]}
