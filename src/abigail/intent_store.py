"""A private, deliberately small Tirzah model. Every application read crosses the same grant."""

import json
import os
import re
from functools import cached_property
from pathlib import Path

from . import boundary, discovery, ontology, optional, retention
from .boundary import require
from .interactive import ADMIN, MEMORY, READER, exclusive_lock
from .relations import digest

SCOPE = "cognitive-iomr"
LEX = "cognitive-articulations"
READER_CI = "cognitive-reader"
POLICY = "ci-policy"
INDEX = "ci-index"
TOKEN = re.compile("[a-zA-Z][a-zA-Z0-9_-]{0,47}")
FACETS = (
    "declaration",
    "observation",
    "report",
    "method",
    "organisation",
    "product",
    "constraint",
    "comparison",
    "request",
    "clarification",
    "inference",
)
FIELDS = ("kind", "label", "layer", "standing", "authority", "scope", "lifecycle", "meaning", "logical_id")
AUTHORITY = "Provisional reading only. No adoption or authority to act."
ROLES = ("supports", "undermines", "context")
JOBS = "ci-jobs"
CHECK_LIMITS = (
    "Deterministic checks confirm source identity, revision, span, attribution, role vocabulary, "
    "grant permission and revision integrity. They do not decide whether a role is semantically "
    "correct, whether a proposition is true, or whether the evidence is sufficient. Context is "
    "outside Milcah's contract and is retained in Abigail."
)


def proposed_roles(grounds, standing=None, inherited=None):
    """Keep a ground's existing role. A new inferred correspondence is support for that claim."""
    inherited = inherited or {}
    if standing in ("unsubstantiated", "possible"):
        default = "context"
    elif standing == "contradicted":
        default = "undermines"
    else:
        default = "supports"
    return [{"key": handle, "role": inherited.get(handle, default)} for handle in grounds]


def _history(policy, event=None):
    history = list(policy.get("history", [])) if policy else []
    if event:
        history.append(event)
    return history


def _grant(policy, inputs, revision, enabled, event=None):
    return dict(
        domain=policy["domain"],
        provider=policy["provider"],
        purpose=policy["purpose"],
        inputs=inputs,
        revision=revision,
        enabled=enabled,
        home=policy["home"],
        history=_history(policy, event),
    )


def module(name):
    """Load a pinned supplier module named by the environment."""
    root = Path(os.environ["ABIGAIL_M2_" + name.upper() + "_ROOT"])
    path = {"mahalath": "mahalath.tirzah_intake", "deborah": "deborah.runtime.inquiry"}[name]
    return optional._load(path, root, getattr(optional, name.upper()))


class Store:
    """The records of one cognitive IOMR notebook in a mind."""

    def __init__(self, mind):
        self.mind = mind
        self.tz, self.engine = mind.open()
        self.keturah = json.loads(mind.profile.read_text())["keturah"]

    @cached_property
    def mahalath(self):
        return module("mahalath")

    @cached_property
    def lex(self):
        return self.mahalath.TirzahLexicon(self.engine, ADMIN, LEX)

    def lock(self):
        return exclusive_lock(self.mind.home / "authority.lock")

    def edit(self):
        return self.engine.edit(ADMIN, self.engine.revision(ADMIN, SCOPE))

    def latest(self, key, kind="source"):
        return ontology._latest(self.tz, self.engine, SCOPE, key, kind)

    def read(self, key, revision=None):
        latest = self.latest(key)
        if not latest:
            return None
        require(revision is None or 1 <= revision <= latest.revision)
        return retention._body(self.engine, ADMIN, self.tz.Ref("source", key, revision or latest.revision))

    def put(self, change, key, data):
        return ontology._put(self.tz, self.engine, change, SCOPE, key, data)

    def configure(self, provider, purpose, inputs, revision):
        """Append-only disclosure within one audience. Revocation seals this private model."""
        with self.lock():
            name = boundary.domain(self.mind)
            old = self.read(POLICY)
            require(provider in ("codex", "claude") and 0 < len(purpose.strip()) <= 240)
            require(inputs and len(inputs) <= 12)
            if old:
                self.access()
                require(
                    old["revision"] == revision and old["purpose"] == purpose and old["provider"] == provider
                )
                require(
                    all(state == "current" for state in self.source_states(old).values() if state != "revoked")
                )
            else:
                require(revision == 0)
            approved = dict(old["inputs"]) if old else {}
            for source, version, facet in inputs:
                require(facet in FACETS and TOKEN.fullmatch(source) and version >= 1)
                if old:
                    index = self.read(INDEX)
                    require(
                        "s" + str(len(approved) + 1)
                        not in (index["items"] | index["terms"] | index["references"])
                    )
                require(all(row["ref"][1] != source for row in approved.values()))
                ref = self.tz.Ref("source", source, version)
                self.engine.read_exact(READER, ref, scopes=(MEMORY,), current=True)
                body = retention._body(
                    self.engine, ADMIN, self.tz.Ref("source", retention._record_key(source), version)
                )
                require(body["domain"] == name and len(body["statement"].encode()) <= 1000)
                approved[f"s{len(approved) + 1}"] = {"ref": ref.data(), "facet": facet}
            require(len(approved) <= 12)
            if not old and not ontology._latest(
                self.tz, self.engine, LEX, self.lex.key("meanings"), "contract"
            ):
                self.lex.configure()
            with self.edit() as change:
                if not old:
                    change.grant(READER_CI, LEX, {"read"})
                    contract = change.contract(
                        "ci-contract",
                        SCOPE,
                        tuple(
                            self.tz.Rule(name, "item", "item")
                            for name in ("assessment", "dissonance", "lineage")
                        ),
                        types={
                            "item": {
                                "attributes": {
                                    field: {"type": "string", "required": True} for field in FIELDS
                                }
                            }
                        },
                    )
                    change.adopt_contract(SCOPE, contract)
                    self.put(change, INDEX, {"items": {}, "terms": {}, "references": {}, "events": []})
                policy = dict(
                    domain=name,
                    provider=provider,
                    purpose=purpose,
                    inputs=approved,
                    revision=revision + 1,
                    enabled=True,
                    home=str(self.mind.home),
                    history=_history(old),
                )
                return self.put(change, POLICY, policy).data()

    def revoke(self):
        with self.lock(), self.edit() as change:
            prior = self.read(POLICY)
            require(prior and prior.get("enabled"))
            event = {"event": "notebook-revoked", "grant": prior["revision"]}
            self.put(change, POLICY, _grant(prior, prior["inputs"], prior["revision"] + 1, False, event))
        return {"status": "revoked"}

    def _source_latest(self, key):
        return retention._latest(self.tz, self.engine, READER, MEMORY, "source", key)

    def source_states(self, policy):
        states = {}
        for handle, row in policy["inputs"].items():
            if row.get("status") == "revoked":
                states[handle] = "revoked"
                continue
            granted = row["ref"][2]
            current = self._source_latest(row["ref"][1])
            if current is None:
                states[handle] = "unavailable"
                continue
            if current.revision != granted:
                states[handle] = "superseded" if current.revision > granted else "unavailable"
                continue
            try:
                self.engine.read_exact(READER, current, scopes=(MEMORY,), current=True)
            except (ValueError, OSError):
                states[handle] = "unavailable"
                continue
            states[handle] = "current"
        return states

    def source_stamp(self, policy):
        stamp = {}
        for handle, row in policy["inputs"].items():
            if row.get("status") == "revoked":
                stamp[handle] = "revoked"
                continue
            current = self._source_latest(row["ref"][1])
            stamp[handle] = None if current is None else current.revision
        return stamp

    def _bound(self, grant_revision, purpose, provider):
        policy = self.access()
        require(
            policy["enabled"]
            and policy["purpose"] == purpose
            and policy["provider"] == provider
            and policy["revision"] == grant_revision
        )
        return policy

    def reauthorise(self, handle, grant_revision, old_revision, new_revision, purpose, provider):
        """Authorise one newer revision of a source already granted to this notebook."""
        with self.lock():
            policy = self._bound(grant_revision, purpose, provider)
            require(handle in policy["inputs"])
            row = policy["inputs"][handle]
            require(row.get("status") != "revoked")
            require(row["ref"][2] == old_revision and new_revision > old_revision)
            current = self._source_latest(row["ref"][1])
            require(current is not None and current.key == row["ref"][1] and current.revision == new_revision)
            self.engine.read_exact(READER, current, scopes=(MEMORY,), current=True)
            body = retention._body(
                self.engine, ADMIN, self.tz.Ref("source", retention._record_key(current.key), new_revision)
            )
            require(body["domain"] == policy["domain"] and len(body["statement"].encode()) <= 1000)
            inputs = {**policy["inputs"], handle: {**row, "ref": current.data(), "status": "active"}}
            event = {
                "event": "source-reauthorised",
                "handle": handle,
                "from_revision": old_revision,
                "to_revision": new_revision,
                "grant": grant_revision,
            }
            with self.edit() as change:
                return self.put(
                    change, POLICY, _grant(policy, inputs, grant_revision + 1, True, event)
                ).data()

    def revoke_source(self, handle, grant_revision, purpose, provider):
        """Withdraw one source grant. The notebook and its other sources stay in place."""
        with self.lock():
            policy = self._bound(grant_revision, purpose, provider)
            require(handle in policy["inputs"] and policy["inputs"][handle].get("status") != "revoked")
            row = policy["inputs"][handle]
            inputs = {**policy["inputs"], handle: {**row, "status": "revoked"}}
            event = {
                "event": "source-grant-revoked",
                "handle": handle,
                "grant": grant_revision,
                "source_revision": row["ref"][2],
            }
            with self.edit() as change:
                return self.put(
                    change, POLICY, _grant(policy, inputs, grant_revision + 1, True, event)
                ).data()

    def access(self):
        policy = self.read(POLICY)
        require(
            policy
            and policy["enabled"]
            and policy["home"] == str(self.mind.home)
            and policy["domain"] == boundary.domain(self.mind)
        )
        self.engine.page_latest(READER_CI, LEX, "entity", limit=1)
        states = self.source_states(policy)
        refs = [self.tz.Ref(*policy["inputs"][handle]["ref"]) for handle, state in states.items() if state == "current"]
        if refs:
            self.engine.read_exact(READER, *refs, scopes=(MEMORY,), current=True)
        from .intent_governance import verify

        verify(self, self.read(INDEX))
        return policy

    def evidence(self, policy):
        result = {}
        states = self.source_states(policy)
        for handle, row in policy["inputs"].items():
            if states.get(handle) != "current":
                continue
            ref = self.tz.Ref(*row["ref"])
            source = self.engine.read(READER, ref)
            body = retention._body(
                self.engine, ADMIN, self.tz.Ref("source", retention._record_key(ref.key), ref.revision)
            )
            quote = body["statement"]
            require(body["domain"] == policy["domain"] and quote and source["text"].startswith(quote))
            result[handle] = {
                **row,
                "quote": quote,
                "attribution": body["attribution"],
                "start": 0,
                "end": len(quote),
                "sha256": source["sha256"],
                "key": handle,
                "standing": row["facet"],
            }
        return result

    def meaning(self, reference, current=False):
        ref = self.tz.Ref(*reference)
        self.engine.read_exact(READER_CI, ref, scopes=(LEX,), current=current)
        return self.lex.sense(self.mahalath.DefinitionRef(LEX, ref.key, str(ref.revision)))

    def articulate(self, key, label, sense, ground):
        # A fresh proposal occurrence is attributed to Abigail. Its label is not a participant quote.
        name = "occ-" + digest(key, label, sense, ground)
        occurrence = ontology._latest(self.tz, self.engine, LEX, self.lex.key(name))
        if not occurrence:
            occurrence = self.lex.record_input(name, label, speaker="Abigail")
        grounds = self.lex.occurrences(occurrence, label, key)
        definition = self.lex.admit(label, sense, grounds)
        return ["entity", definition.meaning_id, int(definition.revision)]

    def define(self, key, label, sense, functions, handle, revision, basis=()):
        with self.lock():
            policy = self.access()
            index = self.read(INDEX)
            old = index["terms"].get(key)
            require(key not in (policy["inputs"] | index["items"] | index["references"]))
            require(TOKEN.fullmatch(key) and (old["reference"][2] if old else 0) == revision)
            require(1 <= len(functions) <= 8 and all(0 < len(s.strip()) <= 80 for s in functions))
            require(
                0 < len(label.strip()) <= 80
                and 0 < len(sense.strip()) <= 240
                and (old or len(index["terms"]) < 16)
            )
            require(handle in policy["inputs"] and self.source_states(policy).get(handle) == "current")
            records = self.evidence(policy)
            require(set(basis) <= records.keys() and len(basis) <= 4)
            evidence = records[handle]
            require(label.casefold() in evidence["quote"].casefold())
            if old:
                require(self.meaning(old["reference"], True)["label"] == label)
            source = self.lex.record_input(
                "term-" + digest(key, revision, evidence), evidence["quote"], speaker=evidence["attribution"]
            )
            occurrences = self.lex.occurrences(source, label, policy["domain"])
            require(occurrences)
            event = None
            if old:
                prior = self.mahalath.DefinitionRef(LEX, old["reference"][1], str(revision))
                evolution = self.lex.mature(prior, sense, occurrences)
                event = self.lex.request_reconsideration(evolution).data()
                definition = evolution.current
            else:
                definition = self.lex.admit(label, sense, occurrences)
            entry = {
                "reference": ["entity", definition.meaning_id, int(definition.revision)],
                "functions": functions,
                "ground": evidence,
                "refinement_evidence": [records[h] for h in basis],
                "work": event,
            }
            index["terms"][key] = entry
            with self.edit() as change:
                self.put(change, "ci-term-" + digest(key), entry)
                self.put(change, INDEX, index)
            return {**entry, "affected": self.pending(index)}

    def items(self, index):
        return {key: self.read(row["source"]) for key, row in index["items"].items()}

    def _ground_moved(self, policy, states, ground):
        if not isinstance(ground, dict):
            return False
        handle = ground.get("key")
        if handle not in policy.get("inputs", {}):
            return False
        if states.get(handle) != "current":
            return True
        ref = ground.get("ref")
        return bool(ref) and list(ref) != list(policy["inputs"][handle]["ref"])

    def _term_moved(self, policy, states, index, name):
        term = index["terms"].get(name or "")
        if not term:
            return False
        if self._ground_moved(policy, states, term.get("ground")):
            return True
        return any(
            self._ground_moved(policy, states, extra) for extra in term.get("refinement_evidence") or []
        )

    def pending(self, index):
        policy = self.read(POLICY) or {}
        states = self.source_states(policy) if policy.get("inputs") else {}
        items = self.items(index)
        affected = set()
        for key, row in items.items():
            if row["lifecycle"] != "active":
                continue
            for binding in row.get("articulations", {}).values():
                if binding["reference"] != index["terms"][binding["term"]]["reference"]:
                    affected.add(key)
            if row.get("term") and row["term_ref"] != index["terms"][row["term"]]["reference"]:
                affected.add(key)
            for name, ref in row["dependencies"].items():
                if index["items"][name]["entity"] != ref:
                    affected.add(key)
            if any(self._ground_moved(policy, states, ground) for ground in row.get("evidence") or []):
                affected.add(key)
            elif any(
                handle in policy.get("inputs", {}) and states.get(handle) != "current"
                for handle in row.get("grounds") or []
            ):
                affected.add(key)
            elif self._term_moved(policy, states, index, row.get("term")) or any(
                self._term_moved(policy, states, index, binding.get("term"))
                for binding in row.get("articulations", {}).values()
            ):
                affected.add(key)
        # Closure is bounded by the 32-item notebook, including cycles.
        for _ in items:
            expanded = affected | {
                key
                for key, row in items.items()
                if row["lifecycle"] == "active" and affected.intersection(row["dependencies"])
            }
            if expanded == affected:
                break
            affected = expanded
        return sorted(affected)

    def withheld(self, policy, index):
        states = self.source_states(policy)
        stale = {handle for handle, state in states.items() if state != "current"}
        items = self.items(index)
        affected = set()
        for key, row in items.items():
            if row["lifecycle"] != "active":
                continue
            handles = set(row.get("grounds") or [])
            handles.update(
                ground.get("key") for ground in row.get("evidence") or [] if isinstance(ground, dict)
            )
            names = [row.get("term"), *(binding.get("term") for binding in row.get("articulations", {}).values())]
            for name in names:
                term = index["terms"].get(name or "")
                if not term:
                    continue
                ground = term.get("ground") or {}
                if ground.get("key") in stale:
                    handles.add(ground["key"])
                for extra in term.get("refinement_evidence") or []:
                    if extra.get("key") in stale:
                        handles.add(extra["key"])
            if handles & stale:
                affected.add(key)
        for _ in items:
            expanded = affected | {
                key
                for key, row in items.items()
                if row["lifecycle"] == "active"
                and (
                    affected.intersection(row.get("dependencies", {}))
                    or row.get("left") in affected
                    or row.get("right") in affected
                )
            }
            if expanded == affected:
                break
            affected = expanded
        return sorted(affected)

    def blocked_work(self):
        listed = self.read(JOBS) or {"jobs": []}
        blocked = []
        for job in listed.get("jobs", []):
            if self.read("published-" + job):
                continue
            ref = self.latest(job, "work")
            if not ref:
                continue
            try:
                grounds = [self.tz.Ref(*value) for value in self.engine.read(ADMIN, ref)["payload"]["grounds"]]
                self.engine.read_exact(ADMIN, *grounds, current=True)
            except (ValueError, OSError, KeyError, TypeError):
                blocked.append(job)
        return blocked

    def inspect(self, key=None, revision=None):
        with self.lock():
            policy = self.access()
            index = self.read(INDEX)
            pending = self.pending(index)
            if not key:
                return {
                    "purpose": policy["purpose"],
                    "provider": policy["provider"],
                    "revision": policy["revision"],
                    "pending": pending,
                    "withheld": self.withheld(policy, index),
                    "sources": self.source_states(policy),
                    "history": policy.get("history", []),
                    "blocked_work": self.blocked_work(),
                    "limits": CHECK_LIMITS,
                    **index,
                }
            if key.startswith("cognitive-articulations__meaning-"):
                latest = ontology._latest(self.tz, self.engine, LEX, key, "entity")
                require(latest and (revision is None or 1 <= revision <= latest.revision))
                reference = ["entity", key, revision or latest.revision]
                users = [
                    name
                    for name, item in self.items(index).items()
                    if reference in (item["meaning_ref"], item["term_ref"])
                ]
                terms = [name for name, value in index["terms"].items() if value["reference"][1] == key]
                require(users or terms)
                return {"reference": reference, "users": users, "terms": terms, **self.meaning(reference)}
            if key in policy["inputs"]:
                state = self.source_states(policy)[key]
                granted = policy["inputs"][key]
                require(revision is None or revision == granted["ref"][2])
                if state != "current":
                    return {
                        "key": key,
                        "ref": granted["ref"],
                        "facet": granted["facet"],
                        "status": state,
                        "standing": granted["facet"],
                    }
                row = self.evidence(policy)[key]
                return row
            if key in index["terms"]:
                row = self.read("ci-term-" + digest(key), revision)
                return {**row, **self.meaning(row["reference"], revision is None)}
            if key in index["references"]:
                target = index["references"][key]
                require(revision is None or revision == 1)
                return target
            require(key in index["items"])
            row = self.read(index["items"][key]["source"], revision)
            if revision:
                usage = "historical"
            elif key in self.withheld(policy, index):
                usage = "withheld"
            elif key in pending:
                usage = "reconsider"
            else:
                usage = row["lifecycle"]
            return {
                **row,
                "meaning": self.meaning(row["meaning_ref"], True),
                "term_definition": self.meaning(row["term_ref"]) if row["term"] else None,
                "usage": usage,
                "incoming": [name for name, item in self.items(index).items() if key in item["dependencies"]],
            }

    def views(self, policy, index, process, roles=False):
        evidence = self.evidence(policy)
        items = self.items(index)
        pending = self.pending(index)

        def brief(row):
            data = {
                k: row[k]
                for k in (
                    "key",
                    "kind",
                    "label",
                    "sense",
                    "scope",
                    "uncertainty",
                    "grounds",
                    "lifecycle",
                    "standing",
                    "left",
                    "right",
                    "predicate",
                    "state",
                    "reopen",
                    "distinguish",
                    "articulations",
                    "polarity",
                    "revision",
                )
                if k in row
            }
            if roles:
                for name in ("roles", "milcah_examined", "context_retained"):
                    if name in row:
                        data[name] = row[name]
            return data

        prior = {
            k: {**brief(row), "usage": "reconsider" if k in pending else row["lifecycle"]}
            for k, row in items.items()
        }
        return {
            "evidence": {
                k: {s: v[s] for s in ("quote", "attribution", "facet")} for k, v in evidence.items()
            },
            "prior": prior,
            "dissent": {k: v for k, v in prior.items() if v["kind"] == "dispute"},
            "history": {
                k: brief(self.read(index["items"][k]["source"], v["revision"] - 1))
                for k, v in items.items()
                if v["revision"] > 1
            },
            "semantics": {
                k: {
                    **self.meaning(v["reference"], True),
                    "functions": v["functions"],
                    "revision": v["reference"][2],
                }
                for k, v in index["terms"].items()
            },
            "authority": {"boundary": AUTHORITY, "targets": index["references"]},
            "process": process,
            "scrutiny": {
                k: {"status": v["scrutiny"]["status"], **(
                    {"gaps": v["scrutiny"]["gaps"]} if "gaps" in v["scrutiny"] else {}
                )}
                for k, v in items.items()
            },
        }

    def model_views(self, policy, index, process, *, include_pending):
        views = self.views(policy, index, process, roles=True)
        withheld = set(self.withheld(policy, index))
        pending = set(self.pending(index))
        blocked = withheld if include_pending else withheld | pending
        states = self.source_states(policy)
        for name in ("prior", "dissent", "history", "scrutiny"):
            views[name] = {key: value for key, value in views[name].items() if key not in blocked}
        views["semantics"] = {
            key: value
            for key, value in views["semantics"].items()
            if not self._term_moved(policy, states, index, key)
        }
        return views


def _default_standing(row):
    if "standing" in row:
        return row["standing"]
    if row["kind"] == "dispute":
        return "competing"
    if row["kind"] in ("inferred-intent", "interpretation", "structure-proposal", "metamodel-question"):
        return "inferred"
    return "reported"


def _accept_standing(row, standing, roles):
    bearing = set(roles) - {"context"}
    if standing == "inferred":
        require(bearing == {"supports"})
    elif standing == "contradicted":
        require("undermines" in bearing)
    elif standing in ("unsubstantiated", "possible"):
        require(not bearing)
    elif standing in ("negated", "inapplicable"):
        require(row.get("polarity") == "negative")


def _assessment(row, decision, bearing):
    identity = {key: value for key, value in row.items() if key != "roles"}
    if not bearing:
        return {"status": "no bearing claimed", "adopted": False}
    return discovery.scrutinise(
        Path(os.environ["ABIGAIL_M2_MILCAH_ROOT"]),
        "ci-" + digest(identity),
        dict(
            claim=row["sense"],
            warrant=decision["public"],
            applicability=row["scope"],
            uncertainty=row["uncertainty"],
        ),
        bearing,
    )


def prepare(store, decision, policy, index, visible):
    """Fail closed on structure, exact provenance and scope. Never promote a hypothesis."""
    from .intent_surface import schema

    legacy = bool(decision.get("_legacy"))
    checked = {key: value for key, value in decision.items() if key != "_legacy"}
    discovery._check(checked, schema(policy["inputs"], index["terms"]))
    rows = [
        *checked["nodes"],
        *({**x, "kind": "relationship"} for x in checked["links"]),
        *({**x, "kind": "dispute"} for x in checked["disputes"]),
    ]
    require(
        checked["public"].strip() and (checked["decision"] == "develop") == bool(rows) and len(rows) <= 8
    )
    evidence = store.evidence(policy)
    existing = store.items(index)
    pending = set(store.pending(index))
    keys = {row["key"] for row in rows}
    require(len(keys) == len(rows) and len(keys | existing.keys()) <= 32)
    require(not keys.intersection(evidence.keys() | index["terms"].keys() | index["references"].keys()))
    prepared = {}
    for row in rows:
        key = row["key"]
        require(
            TOKEN.fullmatch(key)
            and not key.startswith("cognitive-articulations__")
            and all(v.strip() for k, v in row.items() if isinstance(v, str) and k != "term")
        )
        require(re.search("[a-zA-Z0-9]", row["label"]))
        old = existing.get(key)
        if old:
            require(
                "prior" in visible
                and old["lifecycle"] == "active"
                and all(row.get(k) == old.get(k) for k in ("kind", "left", "right", "predicate"))
            )
        ids = row["grounds"]
        require("evidence" in visible and ids and len(set(ids)) == len(ids) and all(h in evidence for h in ids))
        grounds = [evidence[h] for h in ids]
        if row["kind"] in (
            "participant-intent",
            "organisation-intent",
            "product-intent",
            "inferred-intent",
            "desired-outcome",
            "requirement",
            "constraint",
        ):
            require(any(g["facet"] not in ("observation", "method") for g in grounds))
        if "left" in row:
            require(not {row["left"], row["right"]} <= index["references"].keys())
            for name in (row["left"], row["right"]):
                require(
                    name in keys
                    or (
                        "prior" in visible
                        and name in existing
                        and name not in pending
                        and existing[name]["lifecycle"] == "active"
                    )
                    or ("authority" in visible and name in index["references"])
                )
            if row["kind"] == "dispute":
                require(row["left"] != row["right"])
                require(not {row["left"], row["right"]}.intersection(index["references"]))
            if row.get("standing") in ("negated", "inapplicable"):
                require(row["polarity"] == "negative")
        if row["term"]:
            require("semantics" in visible)
        standing = _default_standing(row)
        stable = {name: value for name, value in row.items() if name != "roles"}
        if legacy:
            bearing = [{**ground, "polarity": "supports"} for ground in grounds]
            stored = grounds
            assessment = _assessment(stable, checked, bearing)
            extra = {}
        else:
            proposed = row["roles"]
            require(isinstance(proposed, list) and len(proposed) == len(ids))
            role_of = {}
            for entry in proposed:
                require(entry["key"] not in role_of and entry["key"] in ids and entry["role"] in ROLES)
                role_of[entry["key"]] = entry["role"]
            require(set(role_of) == set(ids))
            _accept_standing(stable, standing, set(role_of.values()))
            bearing = [
                {**ground, "polarity": role_of[ground["key"]]}
                for ground in grounds
                if role_of[ground["key"]] != "context"
            ]
            stored = [{**ground, "role": role_of[ground["key"]]} for ground in grounds]
            assessment = _assessment(stable, checked, bearing)
            extra = {
                "milcah_examined": [ground["key"] for ground in bearing],
                "context_retained": [handle for handle in ids if role_of[handle] == "context"],
                "check_limits": CHECK_LIMITS,
            }
        prepared[key] = {
            **stable,
            **({"roles": row["roles"]} if not legacy else {}),
            "evidence": stored,
            "scrutiny": assessment,
            "objections": checked["alternatives"],
            "standing": standing,
            "term_ref": index["terms"][row["term"]]["reference"] if row["term"] else None,
            **extra,
        }
    return prepared


def _publication_current(store, policy, prepared, job):
    states = store.source_states(policy)
    for row in prepared.values():
        for ground in row.get("evidence") or []:
            handle = ground.get("key")
            require(handle in policy["inputs"] and states.get(handle) == "current")
            require(list(ground.get("ref")) == list(policy["inputs"][handle]["ref"]))
    ref = store.latest(job, "work")
    if ref:
        grounds = [store.tz.Ref(*value) for value in store.engine.read(ADMIN, ref)["payload"]["grounds"]]
        store.engine.read_exact(ADMIN, *grounds, current=True)


def publish(store, index, prepared, policy, job, route, cancelled):
    """Publish prepared items atomically, reusing a meaning only when its sense is unchanged."""
    # New semantic candidates are private staging records until the atomic graph publication.
    old = store.items(index)
    for key, row in prepared.items():
        prior = old.get(key)
        if prior and "articulations" in prior:
            row.setdefault("articulations", prior["articulations"])
        if prior and prior["sense"] == row["sense"]:
            meaning = prior["meaning_ref"]
        else:
            meaning = store.articulate(key, row["label"], row["sense"], [job, key, row["grounds"]])
        row.update(
            meaning_ref=meaning,
            layer="cognitive",
            purpose=policy["purpose"],
            authority=AUTHORITY,
            lifecycle=row.pop("next_state", "active"),
            route=route,
            work=job,
            revision=prior["revision"] + 1 if prior else 1,
        )
    require(not cancelled() and store.access() == policy)
    _publication_current(store, policy, prepared, job)
    with store.edit() as change:
        for key, row in prepared.items():
            logical = "item-" + digest(key)
            prior = store.latest(logical, "entity")
            attributes = {field: row[field] for field in FIELDS if field in row}
            attributes.update(meaning=json.dumps(row["meaning_ref"]), logical_id=key)
            ref = change.entity(logical, SCOPE, "item", attributes=attributes, prior=prior)
            index["items"][key] = {
                "entity": ref.data(),
                "source": "record-" + digest(key),
                "kind": row["kind"],
                "label": row["label"],
                "lifecycle": row["lifecycle"],
            }
        for key, row in prepared.items():
            row["dependencies"] = {}
            if (
                row.get("predicate") in index["items"]
                and index["items"][row["predicate"]]["kind"] == "relation-type"
            ):
                row["dependencies"][row["predicate"]] = index["items"][row["predicate"]]["entity"]
            if "left" in row:
                ends = []
                for role in ("left", "right"):
                    name = row[role]
                    if name in index["references"]:
                        target = index["references"][name]
                        row.setdefault("correspondence", {})[role] = target
                    else:
                        target = index["items"][name]
                        row["dependencies"][name] = target["entity"]
                    ends.append(store.tz.Ref(*target["entity"]))
                spans = tuple(
                    store.tz.Span(store.tz.Ref(*g["ref"]), g["start"], g["end"]) for g in row["evidence"]
                )
                link = "edge-" + digest(key)
                assertion = change.assertion(
                    link,
                    SCOPE,
                    "assessment" if row["kind"] == "relationship" else "dissonance",
                    *ends,
                    (spans,),
                    prior=store.latest(link, "assertion"),
                )
                row["assertion"] = assertion.data()
            if row.get("lineage") and not old.get(key):
                spans = tuple(
                    store.tz.Span(store.tz.Ref(*g["ref"]), g["start"], g["end"]) for g in row["evidence"]
                )
                for i, ref in enumerate(row["lineage"]):
                    change.assertion(
                        "lineage-" + digest(key, i),
                        SCOPE,
                        "lineage",
                        store.tz.Ref(*index["items"][key]["entity"]),
                        store.tz.Ref(*ref),
                        (spans,),
                    )
            store.put(change, index["items"][key]["source"], row)
        index["events"] = (index["events"] + [job])[-32:]
        ref = store.put(change, INDEX, index)
        store.put(change, "published-" + job, {"index": ref.data(), "items": list(prepared), "work": job})
        _publication_current(store, policy, prepared, job)
        require(not cancelled())
    return store.read("published-" + job)
