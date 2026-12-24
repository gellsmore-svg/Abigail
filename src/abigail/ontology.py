"""Domain-scoped, provisional cognitive entities and relations in Tirzah."""

from __future__ import annotations

import json
import time
from pathlib import Path

from . import discovery, maturation, optional, relations, retention
from .interactive import ADMIN, MEMORY, READER, exclusive_lock
from .quiet_worker import ClaudeRunner, CodexRunner, RateLimited
from .relations import digest as _digest


def _scope(domain):
    return "ontology-" + _digest(domain)


def _latest(tz, engine, scope, key, kind="source"):
    return retention._latest(tz, engine, ADMIN, scope, kind, key)


def _put(tz, engine, change, scope, key, body):
    prior = _latest(tz, engine, scope, key)
    return change.source(key, scope, json.dumps(body, sort_keys=True, ensure_ascii=False), prior=prior)


def changed(tz, engine, change, source, domain):
    """Record that a domain's evidence changed, so earlier readings are re-examined."""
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
    revisions = [_latest(tz, engine, scope, prefix + scope) for prefix in ("input-", "rule-", "edit-")]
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
    if "relation_type" in decision:
        return relations.identity(scope, decision)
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
    def context(value):
        return value["meanings"], [row for row in value["sources"] if row[1].startswith("rule-")]

    if item["state"] == "withdrawn" or context(item["generation"]) != context(generation):
        return False
    try:
        sources = [tz.Ref(*ref) for ref in item["inputs"]]
        engine.read_exact(READER, *sources, scopes=(MEMORY,), current=True)
        if "dependencies" in item and maturation._new_dependencies(
            tz, engine, item["dependencies"]["scope"], sources, item["dependencies"]["version"]
        ):
            return False
        engine.read_exact(ADMIN, tz.Ref(*item["assertion"]), current=True)
        engine.read_exact(ADMIN, tz.Ref("entity", item["id"], item["revision"]), current=True)
        for scheme in item.get("taxonomies", {}).values():
            engine.read_exact(ADMIN, tz.Ref(*scheme["ref"]), current=True)
    except (tz.Unavailable, tz.Denied):
        return False
    return True


def still_current(tz, engine, domain, units):
    """True when every cited unit is at that revision and its evidence is unchanged."""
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
    } | {
        key: item[key]
        for key in (
            "constraint",
            "relation_type",
            "subject_node",
            "object_node",
            "purpose",
            "authority",
            "taxonomies",
            "variant",
        )
        if item.get(key)
    }


def relevant(mind, keys, domain):
    """Current units grounded on the recalled records."""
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
        if len(views) == 4:
            break
    return views


def _contract(tz, change, scope):
    prior = change.adopted_contract(scope)
    if prior and "assessment" in prior["rules"]:
        return
    text = {"type": "string", "required": True}
    contract = change.contract(
        "schema-" + scope,
        scope,
        (tz.Rule("inferred", "concept", "concept"), tz.Rule("assessment", "node", "node")),
        prior=tz.Ref(*prior["ref"]) if prior else None,
        types={
            "concept": {"attributes": {"label": text, "anchor": text}},
            "taxonomy": {
                "attributes": {name: text for name in ("key", "label", "anchor", "purpose", "applicability")}
            },
            "node": {
                "attributes": {
                    name: text
                    for name in (
                        "kind",
                        "label",
                        "anchor",
                        "key",
                        "taxonomy",
                        "taxonomy_id",
                        "purpose",
                        "applicability",
                    )
                }
            },
            "cuv": {
                "attributes": {
                    "claim": text,
                    "predicate": text,
                    "state": text,
                    **{
                        key: {"type": "string", "required": False}
                        for key in ("relation_type", "standing", "purpose", "applicability")
                    },
                }
            },
        },
    )
    change.adopt_contract(scope, contract)


def _unit(tz, engine, change, scope, identity, item):
    attributes = {
        key: item[key]
        for key in ("claim", "predicate", "state", "relation_type", "standing", "purpose", "applicability")
        if key in item
    }
    return change.entity(
        identity, scope, "cuv", attributes=attributes, prior=_latest(tz, engine, scope, identity, "entity")
    )


def _publish(tz, engine, change, scope, work, material, decision, grounds, scrutiny, route, nodes):
    identity = _identity(scope, decision)
    prior = _latest(tz, engine, scope, identity)
    withdrawing = decision["action"] == "withdraw"
    if withdrawing and not prior:
        raise ValueError("Withdrawal requires an existing cognitive unit.")
    if withdrawing and not any(
        unit["id"] == identity and unit["state"] != "withdrawn" for unit in material["prior"]
    ):
        raise ValueError("Withdrawal requires an active prior reading in the disclosed evidence.")
    typed = "relation_type" in decision
    if typed and prior:
        earlier = retention._body(engine, ADMIN, prior)
        if earlier["standing"] == "established" and _available(tz, engine, earlier, material["generation"]):
            raise ValueError("An active operator decision cannot be replaced by model output.")
        if earlier["standing"] == "contradicted":
            current = {(tuple(row["ref"]), row["polarity"]) for row in grounds}
            review = scrutiny.get("independent_review")
            corrected = any(
                tz.Ref(*row["ref"]) != retention._latest(tz, engine, READER, MEMORY, "source", row["key"])
                for row in earlier["grounds"]
                if row["polarity"] != "context"
            )
            for row in earlier["grounds"]:
                if row["polarity"] == "context":
                    continue
                previous = tz.Ref(*row["ref"])
                if previous == retention._latest(tz, engine, READER, MEMORY, "source", previous.key):
                    if (tuple(row["ref"]), row["polarity"]) not in current:
                        if (
                            corrected
                            and review
                            and row["polarity"] == "supports"
                            and (tuple(row["ref"]), "context") in current
                            and row["key"] not in review["supports"] + review["undermines"]
                        ):
                            scrutiny.setdefault("role_changes", []).append(
                                {
                                    "ref": row["ref"],
                                    "before": "supports",
                                    "after": "context",
                                    "review": review["reason"],
                                    "previous": prior.data(),
                                }
                            )
                            continue
                        raise ValueError("A revision cannot silently drop a still-current side of a dispute.")
    state = (
        "withdrawn"
        if withdrawing
        else "contested"
        if decision["consonance"] == "contested"
        else "provisional"
    )
    taxonomies = {}
    for key, definition in decision.get("taxonomies", {}).items():
        if key not in nodes:
            attributes = {name: value for name, value in definition.items() if name != "id"}
            previous = _latest(tz, engine, scope, key, "entity")
            if previous and engine.read(ADMIN, previous)["attributes"] == attributes:
                nodes[key] = previous
            else:
                nodes[key] = change.entity(key, scope, "taxonomy", attributes=attributes, prior=previous)
        taxonomies[key] = {**definition, "ref": nodes[key].data()}
    endpoints = []
    for side in ("subject", "object"):
        if typed:
            node = decision[side + "_node"]
            key = node["id"]
            attributes = {name: value for name, value in node.items() if name != "id"}
        else:
            anchor = decision[side]
            key = "concept-" + _digest(identity, anchor)
            attributes = {"label": decision[side + "_label"], "anchor": anchor}
        if key in nodes:
            endpoints.append(nodes[key])
            continue
        previous = _latest(tz, engine, scope, key, "entity")
        if previous and (typed or withdrawing or engine.read(ADMIN, previous)["attributes"] == attributes):
            endpoint = previous
        else:
            endpoint = change.entity(
                key, scope, "node" if typed else "concept", attributes=attributes, prior=previous
            )
        nodes[key] = endpoint
        endpoints.append(endpoint)
    old_link = _latest(tz, engine, scope, identity, "assertion")
    if withdrawing:
        link = change.retire_assertion(old_link)
    else:
        spans = tuple(tz.Span(tz.Ref(*item["ref"]), item["start"], item["end"]) for item in grounds)
        link = change.assertion(
            identity, scope, "assessment" if typed else "inferred", *endpoints, (spans,), prior=old_link
        )
    unit = _unit(tz, engine, change, scope, identity, {**decision, "state": state})
    item = {
        **decision,
        "id": identity,
        "revision": unit.revision,
        "state": state,
        "standing": decision.get("standing", "Abigail inference"),
        "work": work.data(),
        "assertion": link.data(),
        "concepts": [ref.data() for ref in endpoints],
        "taxonomies": taxonomies,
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
    if "variant" in item:
        basis = {row["key"]: row["ref"] for row in grounds}
        basis.update({row[1]: row for row in item["review_inputs"]})
        item["inputs"] = list(basis.values())
        item["dependencies"] = {
            "scope": maturation._scope(material["domain"]),
            "version": engine.revision(ADMIN, scope),
        }
    _put(tz, engine, change, scope, identity, item)
    return item


def _publish_batch(tz, engine, change, scope, work, material, proposals, runner, nodes=None):
    _contract(tz, change, scope)
    nodes, indexes, units = nodes or {}, {}, []
    for decision, grounds, scrutiny in proposals:
        item = _publish(
            tz, engine, change, scope, work, material, decision, grounds, scrutiny, runner.name, nodes
        )
        units.append([item["id"], item["revision"]])
        for ground in grounds:
            indexes.setdefault(ground["key"], []).append(item["id"])
    for anchor, identities in indexes.items():
        existing = _linked(tz, engine, scope, [anchor])
        _put(
            tz,
            engine,
            change,
            scope,
            _index(scope, anchor),
            list(dict.fromkeys([*identities, *existing]))[:32],
        )
    return units


def _material(tz, engine, domain, scope, generation, after, lexicon, cancelled, consolidate=False):
    if consolidate:
        from .consolidation import window

        records, following = window(engine, domain, after)
    else:
        records, following = maturation._page(engine, domain, after, maturation.MAX_INPUTS)
    if not consolidate and (following or after):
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
    """A bounded worker that proposes grounded relationships from retained evidence."""

    def __init__(self, mahalath, milcah, focus="", *, consolidate=False):
        self.consolidate = consolidate
        if len(focus) > 240:
            raise ValueError("Supply an enquiry of at most 240 characters.")
        self.focus = focus.strip()
        self.semantics = optional._load("mahalath.tirzah_intake", mahalath, optional.MAHALATH)
        self.milcah = milcah
        optional._load("milcah.consult", milcah, optional.MILCAH)

    def step(self, mind, runner, idle, deadline, activity):
        """Run one bounded discovery job: gather material, stage work, ask the model, publish.

        The model is called outside every store transaction. Foreground activity, a pause or a
        changed store revision stops the job, and its work stays pending for an explicit rerun.
        """
        config = retention.settings(mind)

        def cancelled():
            return (
                time.monotonic() >= deadline
                or maturation._busy(mind, activity, idle)
                or retention.settings(mind) != config
            )

        tz, engine = mind.open()
        try:
            job = self._gather(tz, engine, config["domain"], cancelled)
            if job is None:
                return {"status": "idle"}
            self._stage(mind, tz, engine, job, cancelled)
            if cancelled() or engine.revision(ADMIN, job["scope"]) != job["version"]:
                raise InterruptedError
            try:
                decision, proposals, profiles = self._judge(runner, job, cancelled)
            except InterruptedError:
                raise
            except (ValueError, OSError) as error:
                return self._release(mind, engine, job, error, cancelled)
            return self._complete(mind, tz, engine, job, runner, decision, proposals, profiles, cancelled)
        except (InterruptedError, tz.Conflict, tz.Unavailable, tz.Denied):
            return {"status": "deferred"}
        except RateLimited:
            return {"status": "failed", "reason": "provider rate limit"}
        except OSError:
            return {"status": "failed", "reason": "provider unavailable"}
        except ValueError as error:
            return {"status": "failed", "reason": str(error)[:150]}

    def _gather(self, tz, engine, domain, cancelled):
        """Read the next page of current evidence. Return None when nothing is left to examine."""
        from . import concepts

        scope = _scope(domain)
        version = engine.revision(ADMIN, scope)
        generation = _generation(tz, engine, scope)
        cursor_key = "cursor-" + _digest(
            scope, "consolidation" if self.consolidate else "assessments", self.focus
        )
        checkpoint = _latest(tz, engine, scope, cursor_key)
        after = None
        if checkpoint:
            cursor = retention._body(engine, ADMIN, checkpoint)
            if cursor["generation"] == generation:
                after = cursor["next"]
                if not after:
                    return None
        lexicon = self.semantics.TirzahLexicon(engine, READER, optional.MEANINGS)
        material = _material(tz, engine, domain, scope, generation, after, lexicon, cancelled, self.consolidate)
        if self.consolidate:
            material["candidates"], bounded = concepts.candidates(tz, engine, scope, material["evidence"])
            material["coverage"]["candidate_limit"] = bounded
            material["coverage"]["partial"] |= bounded
        if self.focus:
            material["focus"] = self.focus
        if not material["evidence"] and not material["coverage"]["next"] and not after:
            return None
        return {
            "scope": scope, "version": version, "generation": generation, "cursor": cursor_key,
            "checkpoint": checkpoint, "after": after, "material": material,
            "inputs": tuple(tz.Ref(*row["ref"]) for row in material["evidence"].values()),
        }

    def _stage(self, mind, tz, engine, job, cancelled):
        """Find or record the durable work item for exactly these inputs."""
        scope, inputs = job["scope"], job["inputs"]
        key = "discover-" + _digest(job["cursor"], job["generation"], job["after"], [ref.data() for ref in inputs])
        work = _latest(tz, engine, scope, key, "work")
        if work and engine.read(ADMIN, work)["status"] == "done":
            key = "discover-" + _digest(key, job["checkpoint"].data())
            work = _latest(tz, engine, scope, key, "work")
        if not work:
            with exclusive_lock(mind.home / "authority.lock"):
                if cancelled():
                    raise InterruptedError
                with engine.edit(ADMIN, job["version"]) as change:
                    change.require_current(*inputs)
                    work = change.work(
                        key,
                        scope,
                        {
                            "coverage": job["material"]["coverage"],
                            "inputs": [ref.data() for ref in inputs],
                            "focus": self.focus,
                            "meaning_refs": job["generation"]["meanings"],
                        },
                        trigger=inputs[0] if inputs else None,
                    )
            job["version"] += 1
        job["key"], job["work"] = key, work

    def _judge(self, runner, job, cancelled):
        """Ask the model once, then check its grounds and have Milcah scrutinise each proposal."""
        from . import consolidation

        material, key, evidence = job["material"], job["key"], job["material"]["evidence"]
        if not job["inputs"]:
            return {"action": "abstain", "warrant": "No records on this page."}, [], []
        if self.consolidate:
            profiles, proposals, decision = consolidation.evaluate(
                job["scope"], runner, material, cancelled, self.milcah, key
            )
            return decision, proposals, profiles
        response = runner.structured(relations.INSTRUCTIONS, material, relations.schema(), cancelled)
        if isinstance(response, dict) and "assessments" in response:
            proposals = [
                (item, grounds, relations.scrutinise(self.milcah, key, item, grounds))
                for item, grounds in relations.prepare(job["scope"], response, evidence)
            ]
            return {"action": "assess" if proposals else "abstain", "warrant": response["warrant"]}, proposals, []
        grounds = discovery.validate(response, evidence)
        if not grounds:
            return response, [], []
        return response, [(response, grounds, discovery.scrutinise(self.milcah, key, response, grounds))], []

    @staticmethod
    def _release(mind, engine, job, error, cancelled):
        """Leave failed work pending, with a reason an operator can act on."""
        reason = "invalid result" if isinstance(error, ValueError) else "provider unavailable"
        if isinstance(error, RateLimited):
            reason = "provider rate limit"
        with exclusive_lock(mind.home / "authority.lock"):
            if cancelled():
                raise InterruptedError from error
            with engine.edit(ADMIN, job["version"]) as change:
                pending = change.release(change.claim(job["work"]), reason)
        return {"status": "failed", "work": pending.data(), "reason": reason}

    def _complete(self, mind, tz, engine, job, runner, decision, proposals, profiles, cancelled):
        """Publish the result and advance the cursor in one transaction over still-current inputs."""
        from . import concepts

        scope, material, inputs = job["scope"], job["material"], job["inputs"]
        with exclusive_lock(mind.home / "authority.lock"):
            if cancelled():
                raise InterruptedError
            with engine.edit(ADMIN, job["version"]) as change:
                change.require_current(*inputs)
                result = {
                    "action": decision["action"],
                    "warrant": decision["warrant"],
                    "coverage": material["coverage"],
                }
                claimed = change.claim(job["work"])
                nodes = {}
                if self.consolidate:
                    result.update(decision)
                    if profiles:
                        _contract(tz, change, scope)
                        nodes, result["concepts"] = concepts.publish(tz, engine, change, scope, profiles, claimed)
                if proposals:
                    result["units"] = _publish_batch(
                        tz, engine, change, scope, claimed, material, proposals, runner, nodes
                    )
                    result["unit"] = result["units"][0]
                done = change.complete(claimed, result, expect_current=inputs)
                _put(tz, engine, change, scope, job["cursor"],
                     {"generation": job["generation"], "next": material["coverage"]["next"]})
        return {"status": "done", "work": done.data(), **result}


def commands(actions):
    from . import concepts

    concepts.commands(actions)
    worker = actions.add_parser("ontology-run")
    worker.add_argument(
        "--consolidate", action="store_true", help="Create persistent concepts with a separate model review."
    )
    worker.add_argument("--provider", required=True, choices=("claude", "codex"))
    worker.add_argument("--model", required=True)
    worker.add_argument("--mahalath-root", required=True, type=Path)
    worker.add_argument("--milcah-root", required=True, type=Path)
    worker.add_argument("--idle", type=int, default=30)
    worker.add_argument("--seconds", type=int, default=90)
    worker.add_argument("--jobs", type=int, default=1)
    worker.add_argument("--watch", action="store_true")
    worker.add_argument("--focus", default="")
    listing = actions.add_parser("ontology-list")
    listing.add_argument("--after")
    listing.add_argument("--relation-type")
    listing.add_argument("--entity")
    listing.add_argument("--taxonomy")
    establish = actions.add_parser("ontology-establish")
    establish.add_argument("key")
    establish.add_argument("--revision", required=True, type=int)
    establish.add_argument("--reason", required=True)
    actions.add_parser("ontology-history").add_argument("--after")
    inspect = actions.add_parser("ontology-inspect")
    inspect.add_argument("key")
    inspect.add_argument("--revision", type=int)
    rule = actions.add_parser("ontology-rule")
    rule.add_argument("--key")
    rule.add_argument("--revision", type=int)
    rule.add_argument("--purpose")
    rule.add_argument("--clear", action="store_true")


def _establish(tz, engine, scope, args):
    version = engine.revision(ADMIN, scope)
    try:
        item = _read(tz, engine, scope, args.key)
    except tz.Unavailable:
        return {"status": "unavailable"}
    if (
        item["revision"] != args.revision
        or item["standing"] != "inferred"
        or not _available(tz, engine, item, _generation(tz, engine, scope))
        or not 1 <= len(args.reason.strip()) <= 380
    ):
        return {"status": "refused"}
    old = tz.Ref("source", args.key, args.revision)
    approved = {
        **item,
        "standing": "established",
        "state": "established",
        "previous": old.data(),
        "authority": {"by": "local operator", "reason": args.reason, "reviewed": old.data()},
    }
    with engine.edit(ADMIN, version) as change:
        change.require_current(old, tz.Ref(*item["assertion"]))
        approved["revision"] = _unit(tz, engine, change, scope, args.key, approved).revision
        _put(tz, engine, change, scope, args.key, approved)
    return {"status": "established", "unit": [args.key, approved["revision"]]}


def _matches(item, args):
    if args.relation_type and item.get("relation_type") != args.relation_type:
        return False
    if args.entity and not any(ref[1] == args.entity for ref in item["concepts"]):
        return False
    if args.taxonomy and not any(
        item.get(side, {}).get("taxonomy_id") == args.taxonomy for side in ("subject_node", "object_node")
    ):
        return False
    return True


def execute(mind, args):
    if args.action == "ontology-run":
        runner = CodexRunner if args.provider == "codex" else ClaudeRunner
        worker = Discovery(args.mahalath_root, args.milcah_root, args.focus, consolidate=args.consolidate)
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
        if args.action in {
            "ontology-concepts",
            "ontology-search",
            "ontology-concept",
            "ontology-revise",
            "ontology-withdraw",
            "ontology-contest",
            "ontology-restore",
            "ontology-split",
            "ontology-review",
        }:
            from . import concepts

            return concepts.execute(tz, engine, scope, args)
        if args.action == "ontology-rule":
            return _set_rule(tz, engine, scope, domain, args)
        if args.action == "ontology-establish":
            return _establish(tz, engine, scope, args)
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
                        "units": outcome.get("units", []),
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
                if _matches(item, args) and _disclosable(tz, engine, item)
            ],
            "next": page["next"],
            "constraint": _constraint(tz, engine, scope),
            "coverage": "Visible assessments on this page only. Missing entries leave the relationship open.",
        }
