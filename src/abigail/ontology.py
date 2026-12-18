"""Domain-scoped, provisional cognitive entities and relations in Tirzah."""

from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path

from . import discovery, maturation, optional, retention
from .interactive import ADMIN, MEMORY, READER, exclusive_lock
from .quiet_worker import ClaudeRunner, CodexRunner, RateLimited


def _digest(*items):
    return hashlib.sha256(json.dumps(items, sort_keys=True).encode()).hexdigest()[:32]


def _scope(domain):
    return "ontology-" + _digest(domain)


def _latest(tz, engine, scope, key, kind="source"):
    return retention._latest(tz, engine, ADMIN, scope, kind, key)


def _put(tz, engine, change, scope, key, body):
    prior = _latest(tz, engine, scope, key)
    return change.source(key, scope, json.dumps(body, sort_keys=True, ensure_ascii=False), prior=prior)


def changed(tz, engine, change, source, domain):
    scope = _scope(domain)
    _put(tz, engine, change, scope, "input-" + scope, source.data())


def _lexicon(tz, engine):
    try:
        page = engine.page_latest(READER, optional.MEANINGS, "entity", limit=24)
        engine.read_exact(READER, scopes=(optional.MEANINGS,))
    except (tz.Unavailable, tz.Denied):
        return None
    return [ref.data() for ref in page["refs"]]


def _generation(tz, engine, scope):
    revisions = [_latest(tz, engine, scope, prefix + scope) for prefix in ("input-", "rule-")]
    return {"sources": [ref.data() for ref in revisions if ref], "meanings": _lexicon(tz, engine)}


def _constraint(tz, engine, scope):
    ref = _latest(tz, engine, scope, "rule-" + scope)
    if not ref:
        return None
    rule = retention._body(engine, ADMIN, ref)
    if not rule:
        return None
    try:
        engine.read_exact(READER, tz.Ref(*rule["source"]), scopes=(MEMORY,), current=True)
    except tz.Unavailable:
        return None
    return {"standing": "operator-established constraint", "revision": ref.data(), **rule}


def _set_rule(tz, engine, scope, domain, args):
    version = engine.revision(ADMIN, scope)
    rule = None
    if not args.clear:
        if not args.key or not args.revision or not args.purpose or not 1 <= len(args.purpose.strip()) <= 240:
            raise ValueError("Specify a retained source key, revision and bounded purpose.")
        ref = tz.Ref("source", args.key, args.revision)
        record = tz.Ref("source", retention._record_key(args.key), args.revision)
        engine.read_exact(READER, ref, scopes=(MEMORY,), current=True)
        body = retention._body(engine, ADMIN, record)
        if body["domain"] != domain or record != engine.latest(
            ADMIN, retention.UNDERSTANDING, "source", record.key
        ):
            raise tz.Unavailable("Constraint evidence unavailable.")
        rule = {"purpose": args.purpose, "source": ref.data(), "statement": body["statement"]}
    with engine.edit(ADMIN, version) as change:
        if rule:
            change.require_current(ref, record)
        return _put(tz, engine, change, scope, "rule-" + scope, rule).data()


def _identity(scope, decision):
    return "cuv-" + _digest(scope, sorted((decision["subject"], decision["object"])))


def _index(scope, key):
    return "links-" + _digest(scope, key)


def _linked(tz, engine, scope, keys):
    identities = []
    for key in keys:
        ref = _latest(tz, engine, scope, _index(scope, key))
        if ref:
            identities.extend(retention._body(engine, ADMIN, ref))
    return list(dict.fromkeys(identities))


def _read(tz, engine, scope, identity, revision=None):
    ref = _latest(tz, engine, scope, identity)
    if ref is None or not identity.startswith("cuv-"):
        raise tz.Unavailable("Unknown cognitive unit.")
    if revision is not None:
        if not 1 <= revision <= ref.revision:
            raise tz.Unavailable("Unknown cognitive revision.")
        ref = tz.Ref("source", identity, revision)
    return retention._body(engine, ADMIN, ref)


def _disclosable(tz, engine, item):
    try:
        engine.read_exact(READER, *(tz.Ref(*ref) for ref in item["inputs"]), scopes=(MEMORY,))
        meanings = item["generation"]["meanings"]
        if meanings:
            engine.read_exact(READER, *(tz.Ref(*ref) for ref in meanings), scopes=(optional.MEANINGS,))
    except (tz.Unavailable, tz.Denied):
        return False
    return True


def _available(tz, engine, item, generation):
    if item["state"] == "withdrawn" or item["generation"] != generation:
        return False
    try:
        engine.read_exact(READER, *(tz.Ref(*ref) for ref in item["inputs"]), scopes=(MEMORY,), current=True)
        engine.read_exact(ADMIN, tz.Ref(*item["assertion"]), current=True)
    except (tz.Unavailable, tz.Denied):
        return False
    return True


def still_current(tz, engine, domain, units):
    if not units:
        return True
    scope = _scope(domain)
    generation = _generation(tz, engine, scope)
    for identity, revision in units:
        item = _read(tz, engine, scope, identity)
        if item["revision"] != revision or not _available(tz, engine, item, generation):
            return False
    return True


def _summary(item):
    return {
        key: item[key]
        for key in (
            "id",
            "revision",
            "state",
            "standing",
            "subject_label",
            "predicate",
            "object_label",
            "claim",
            "applicability",
            "warrant",
            "uncertainty",
            "alternatives",
            "consonance",
            "grounds",
            "coverage",
        )
    } | ({"constraint": item["constraint"]} if item.get("constraint") else {})


def relevant(mind, keys, domain):
    if mind.paused.exists() or retention.settings(mind) != {"enabled": True, "domain": domain}:
        return []
    tz, engine = mind.open()
    scope = _scope(domain)
    keys = list(keys)
    identities = _linked(tz, engine, scope, keys)
    if not identities:
        return []
    generation = _generation(tz, engine, scope)
    views = []
    for identity in identities[:8]:
        item = _read(tz, engine, scope, identity)
        if not any(row["key"] in keys for row in item["grounds"]):
            continue
        if _available(tz, engine, item, generation):
            views.append(_summary(item))
        if len(views) == 2:
            break
    return views


def _contract(tz, change, scope):
    if change.adopted_contract(scope):
        return
    text = {"type": "string", "required": True}
    contract = change.contract(
        "schema-" + scope,
        scope,
        (tz.Rule("inferred", "concept", "concept"),),
        types={
            "concept": {"attributes": {"label": text, "anchor": text}},
            "cuv": {"attributes": {"claim": text, "predicate": text, "state": text}},
        },
    )
    change.adopt_contract(scope, contract)


def _publish(tz, engine, change, scope, work, material, decision, grounds, scrutiny, route):
    identity = _identity(scope, decision)
    prior = _latest(tz, engine, scope, identity)
    withdrawing = decision["action"] == "withdraw"
    if withdrawing and not prior:
        raise ValueError("Withdrawal requires an existing cognitive unit.")
    if withdrawing and not any(
        unit["id"] == identity and unit["state"] != "withdrawn" for unit in material["prior"]
    ):
        raise ValueError("Withdrawal requires an active prior reading in the disclosed evidence.")
    _contract(tz, change, scope)
    state = (
        "withdrawn"
        if withdrawing
        else "contested"
        if decision["consonance"] == "contested"
        else "provisional"
    )
    endpoints = []
    for side in ("subject", "object"):
        anchor = decision[side]
        key = "concept-" + _digest(identity, anchor)
        previous = _latest(tz, engine, scope, key, "entity")
        attributes = {"label": decision[side + "_label"], "anchor": anchor}
        if previous and (withdrawing or engine.read(ADMIN, previous)["attributes"] == attributes):
            endpoint = previous
        else:
            endpoint = change.entity(key, scope, "concept", attributes=attributes, prior=previous)
        endpoints.append(endpoint)
    old_link = _latest(tz, engine, scope, identity, "assertion")
    if withdrawing:
        link = change.retire_assertion(old_link)
    else:
        spans = tuple(tz.Span(tz.Ref(*item["ref"]), item["start"], item["end"]) for item in grounds)
        link = change.assertion(identity, scope, "inferred", *endpoints, (spans,), prior=old_link)
    unit = change.entity(
        identity,
        scope,
        "cuv",
        attributes={"claim": decision["claim"], "predicate": decision["predicate"], "state": state},
        prior=_latest(tz, engine, scope, identity, "entity"),
    )
    item = {
        **decision,
        "id": identity,
        "revision": unit.revision,
        "state": state,
        "standing": "Abigail inference",
        "work": work.data(),
        "assertion": link.data(),
        "concepts": [ref.data() for ref in endpoints],
        "grounds": grounds,
        "scrutiny": scrutiny,
        "inputs": [entry["ref"] for entry in material["evidence"].values()],
        "coverage": material["coverage"],
        "generation": material["generation"],
        "route": route,
        "constraint": material["constraint"],
        "previous": prior.data() if prior else None,
        "semantic_context": {
            key: entry["meanings"] for key, entry in material["evidence"].items() if entry["meanings"]
        },
    }
    _put(tz, engine, change, scope, identity, item)
    for ground in grounds:
        key = _index(scope, ground["key"])
        existing = _linked(tz, engine, scope, [ground["key"]])
        _put(tz, engine, change, scope, key, list(dict.fromkeys([identity, *existing]))[:8])
    return item


def _material(tz, engine, domain, scope, generation, after, lexicon, cancelled):
    records, following = maturation._page(engine, domain, after, maturation.MAX_INPUTS)
    if following or after:
        records, following = maturation._page(engine, domain, after, maturation.MAX_INPUTS - 1)
        latest = _latest(tz, engine, scope, "input-" + scope)
        if latest:
            focus = tz.Ref(*retention._body(engine, ADMIN, latest))
            retained = tz.Ref("source", retention._record_key(focus.key), focus.revision)
            record = retention._body(engine, ADMIN, retained)
            if record["domain"] == domain:
                records[focus.key] = (focus.revision, record)
    refs = [tz.Ref("source", key, revision) for key, (revision, _) in records.items()]
    sources = engine.read_exact(READER, *refs, scopes=(MEMORY,), current=True)
    evidence = {}
    bounded = generation["meanings"] is None
    for (key, (_, record)), source in zip(records.items(), sources, strict=True):
        if cancelled():
            raise InterruptedError
        if source["scope"] != MEMORY or not source["text"].startswith(record["statement"] + "\n["):
            raise tz.Unavailable("Evidence differs from retained understanding.")
        meaning = {"candidates": [], "bounded": False}
        if generation["meanings"] is not None:
            span = tz.Span(tz.Ref(*source["ref"]), 0, len(record["statement"]))
            meaning = lexicon.discover_context(span, source_scope=MEMORY, context_id=scope, limit=3)
        bounded |= meaning["bounded"]
        standing = "reported assertion" if record["attribution"] != "self" else record["kind"]
        evidence[key] = {
            name: record.get(name)
            for name in (
                "statement",
                "attribution",
                "reported_source",
                "quote",
                "context",
                "kind",
                "concept",
            )
        }
        evidence[key].update(
            ref=source["ref"], sha256=source["sha256"], standing=standing, meanings=meaning["candidates"]
        )
        if record["relates"]:
            evidence[key]["relationships"] = record["relates"]
    prior = []
    linked = _linked(tz, engine, scope, evidence)
    for identity in linked[:3]:
        item = _read(tz, engine, scope, identity)
        if all(ground["key"] in evidence for ground in item["grounds"]) and _disclosable(tz, engine, item):
            prior.append(_summary(item))
    return {
        "domain": domain,
        "evidence": evidence,
        "generation": generation,
        "prior": prior,
        "constraint": _constraint(tz, engine, scope),
        "coverage": {
            "partial": bool(after or following or bounded or len(linked) > len(prior)),
            "after": after,
            "next": following,
            "lexicon_available": generation["meanings"] is not None,
            "semantic_limit": bounded,
            "prior_omitted": len(linked) - len(prior),
        },
    }


class Discovery:
    def __init__(self, mahalath, milcah):
        self.semantics = optional._load("mahalath.tirzah_intake", mahalath, optional.MAHALATH)
        self.milcah = milcah
        optional._load("milcah.consult", milcah, optional.MILCAH)

    def step(self, mind, runner, idle, deadline, activity):
        config = retention.settings(mind)
        domain = config["domain"]
        scope = _scope(domain)

        def cancelled():
            return (
                time.monotonic() >= deadline
                or maturation._busy(mind, activity, idle)
                or retention.settings(mind) != config
            )

        tz, engine = mind.open()
        try:
            version = engine.revision(ADMIN, scope)
            generation = _generation(tz, engine, scope)
            checkpoint = _latest(tz, engine, scope, "cursor-" + scope)
            after = None
            if checkpoint:
                cursor = retention._body(engine, ADMIN, checkpoint)
                if cursor["generation"] == generation:
                    after = cursor["next"]
                    if not after:
                        return {"status": "idle"}
            lexicon = self.semantics.TirzahLexicon(engine, READER, optional.MEANINGS)
            material = _material(tz, engine, domain, scope, generation, after, lexicon, cancelled)
            evidence = material["evidence"]
            if not evidence and not material["coverage"]["next"] and not after:
                return {"status": "idle"}
            inputs = tuple(tz.Ref(*row["ref"]) for row in evidence.values())
            key = "discover-" + _digest(scope, generation, after, [ref.data() for ref in inputs])
            work = _latest(tz, engine, scope, key, "work")
            if work and engine.read(ADMIN, work)["status"] == "done":
                key = "discover-" + _digest(key, checkpoint.data())
                work = _latest(tz, engine, scope, key, "work")
            if not work:
                with exclusive_lock(mind.home / "authority.lock"):
                    if cancelled():
                        raise InterruptedError
                    with engine.edit(ADMIN, version) as change:
                        change.require_current(*inputs)
                        work = change.work(
                            key,
                            scope,
                            {"coverage": material["coverage"], "inputs": [ref.data() for ref in inputs]},
                            trigger=inputs[0] if inputs else None,
                        )
                version += 1
            if cancelled() or engine.revision(ADMIN, scope) != version:
                raise InterruptedError
            try:
                if len(inputs) < 2:
                    decision = {"action": "abstain", "warrant": "Fewer than two records on this page."}
                    grounds = []
                else:
                    decision = runner.structured(
                        discovery.INSTRUCTIONS, material, discovery.schema(), cancelled
                    )
                    grounds = discovery.validate(decision, evidence)
                scrutiny = discovery.scrutinise(self.milcah, key, decision, grounds) if grounds else None
            except InterruptedError:
                raise
            except (ValueError, OSError) as error:
                reason = "invalid result" if isinstance(error, ValueError) else "provider unavailable"
                if isinstance(error, RateLimited):
                    reason = "provider rate limit"
                with exclusive_lock(mind.home / "authority.lock"):
                    if cancelled():
                        raise InterruptedError from error
                    with engine.edit(ADMIN, version) as change:
                        pending = change.release(change.claim(work), reason)
                return {"status": "failed", "work": pending.data(), "reason": reason}
            with exclusive_lock(mind.home / "authority.lock"):
                if cancelled():
                    raise InterruptedError
                with engine.edit(ADMIN, version) as change:
                    change.require_current(*inputs)
                    result = {
                        "action": decision["action"],
                        "warrant": decision["warrant"],
                        "coverage": material["coverage"],
                    }
                    claimed = change.claim(work)
                    if grounds:
                        item = _publish(
                            tz,
                            engine,
                            change,
                            scope,
                            claimed,
                            material,
                            decision,
                            grounds,
                            scrutiny,
                            runner.name,
                        )
                        result["unit"] = [item["id"], item["revision"]]
                    done = change.complete(claimed, result, expect_current=inputs)
                    _put(
                        tz,
                        engine,
                        change,
                        scope,
                        "cursor-" + scope,
                        {"generation": generation, "next": material["coverage"]["next"]},
                    )
            return {"status": "done", "work": done.data(), **result}
        except (InterruptedError, tz.Conflict, tz.Unavailable, tz.Denied):
            return {"status": "deferred"}
        except RateLimited:
            return {"status": "failed", "reason": "provider rate limit"}
        except OSError:
            return {"status": "failed", "reason": "provider unavailable"}
        except ValueError as error:
            return {"status": "failed", "reason": str(error)[:150]}


def commands(actions):
    worker = actions.add_parser("ontology-run")
    worker.add_argument("--provider", required=True, choices=("claude", "codex"))
    worker.add_argument("--model", required=True)
    worker.add_argument("--mahalath-root", required=True, type=Path)
    worker.add_argument("--milcah-root", required=True, type=Path)
    worker.add_argument("--idle", type=int, default=30)
    worker.add_argument("--seconds", type=int, default=90)
    worker.add_argument("--jobs", type=int, default=1)
    worker.add_argument("--watch", action="store_true")
    actions.add_parser("ontology-list").add_argument("--after")
    actions.add_parser("ontology-history").add_argument("--after")
    inspect = actions.add_parser("ontology-inspect")
    inspect.add_argument("key")
    inspect.add_argument("--revision", type=int)
    rule = actions.add_parser("ontology-rule")
    rule.add_argument("--key")
    rule.add_argument("--revision", type=int)
    rule.add_argument("--purpose")
    rule.add_argument("--clear", action="store_true")


def execute(mind, args):
    if args.action == "ontology-run":
        runner = CodexRunner if args.provider == "codex" else ClaudeRunner
        worker = Discovery(args.mahalath_root, args.milcah_root)
        return maturation.run(
            mind,
            runner(args.model),
            jobs=args.jobs,
            seconds=args.seconds,
            idle=args.idle,
            watch=args.watch,
            step=worker.step,
        )
    with exclusive_lock(mind.home / "authority.lock"):
        config = retention.settings(mind)
        if mind.paused.exists() or not config["enabled"]:
            return {"status": "unavailable"}
        domain = config["domain"]
        scope = _scope(domain)
        tz, engine = mind.open()
        if args.action == "ontology-rule":
            return _set_rule(tz, engine, scope, domain, args)
        if args.action == "ontology-history":
            page = engine.page_latest(ADMIN, scope, "work", limit=16, after=args.after)
            items = []
            for work in engine.read_exact(ADMIN, *page["refs"]):
                record = {name: work[name] for name in ("ref", "attempt", "status", "reason")}
                outcome = work["result"] or {}
                items.append(
                    {
                        **record,
                        "coverage": work["payload"]["coverage"],
                        "action": outcome.get("action"),
                        "unit": outcome.get("unit"),
                    }
                )
            return {"items": items, "next": page["next"]}
        generation = _generation(tz, engine, scope)
        if args.action == "ontology-inspect":
            try:
                item = _read(tz, engine, scope, args.key, args.revision)
            except tz.Unavailable:
                return {"status": "unavailable"}
            if not _disclosable(tz, engine, item):
                return {"status": "unavailable"}
            return {**item, "available": _available(tz, engine, item, generation)}
        page = engine.page_latest(ADMIN, scope, "assertion", limit=16, after=args.after)
        items = [_read(tz, engine, scope, ref.key) for ref in page["refs"]]
        return {
            "items": [
                {**_summary(item), "available": _available(tz, engine, item, generation)}
                for item in items
                if _disclosable(tz, engine, item)
            ],
            "next": page["next"],
            "constraint": _constraint(tz, engine, scope),
        }
