"""Read-only SCL correspondence and explicit, reversible local lifecycle operations."""

import hashlib
import json
import os
import sys
from pathlib import Path

from . import suppliers
from .boundary import require
from .intent_store import AUTHORITY, INDEX, SCOPE, TOKEN, prepare, proposed_roles, publish
from .interactive import supplier
from .relations import digest

SCL = suppliers.revision("scl")


def service(project):
    """Open a project's SCL model through the pinned service, for reading."""
    root = Path(os.environ["ABIGAIL_M2_SCL_ROOT"]).resolve()
    supplier(str(root), SCL)
    runtime = root / "src/tooling"
    sys.path.insert(0, str(runtime))
    try:
        from scl import service as api

        require(Path(api.__file__).resolve().is_relative_to(runtime))
        return api.ModelService(Path(project).resolve())
    finally:
        sys.path.pop(0)


def reference(project, layer, identity, revision):
    """Read one SCL entity at an exact model revision."""
    api = service(project)
    context = api.execute("get_context")
    require(context["status"] == "ok" and context["model_revision"] == revision)
    model = context["data"]["model_id"] or "model-" + revision
    if layer == "metamodel":
        response = api.execute("get_metamodel")
        meta = response["data"]
        require(identity in meta["types"] or identity in meta["relationships"])
        record = {
            "id": identity,
            "version": meta["version"],
            "name": meta["name"],
            "definition": meta["relationships"].get(
                identity, meta.get("record_conventions", {}).get(identity, "declared type")
            ),
        }
    else:
        require(layer == "product")
        response = api.execute("get_record", record_id=identity)
        require(response["status"] == "ok")
        record = response["data"]["record"]
        require(record["id"] == identity)
    require(response["status"] == "ok" and response["model_revision"] == revision)
    encoded = json.dumps(record, sort_keys=True, ensure_ascii=False).encode()
    return dict(
        model=model,
        layer=layer,
        identity=identity,
        revision=revision,
        record_sha256=hashlib.sha256(encoded).hexdigest(),
        authority="SCL canonical record in its own context",
        standing=record.get("status", "declared"),
        label=record.get("name", identity),
        excerpt=record.get("description", record.get("definition", ""))[:500],
    )


def attach(store, key, project, layer, identity, revision):
    """Cite an SCL entity from a notebook. The product model itself is not changed."""
    with store.lock():
        policy = store.access()
        index = store.read(INDEX)
        require(
            TOKEN.fullmatch(key)
            and key not in (index["items"] | index["terms"] | index["references"] | policy["inputs"])
        )
        require(len(index["references"]) < 8)
        target = reference(project, layer, identity, revision)
        with store.edit() as change:
            attributes = {name: target[name] for name in ("label", "layer", "authority", "standing")}
            attributes.update(
                kind="reference",
                scope=policy["purpose"],
                lifecycle="pinned",
                meaning=target["record_sha256"],
                logical_id=key,
            )
            ref = change.entity("ci-target-" + digest(key), SCOPE, "item", attributes=attributes)
            index["references"][key] = {**target, "entity": ref.data()}
            store.put(change, "ci-origin-" + digest(key), {"path": str(Path(project).resolve())})
            store.put(change, INDEX, index)
        return index["references"][key]


def bind(store, key, revision, term, term_revision, role, reason):
    """Attach a reviewed articulation to a named aspect without rewriting the preferred label."""
    with store.lock():
        policy = store.access()
        index = store.read(INDEX)
        require(key in index["items"] and term in index["terms"])
        item = store.items(index)[key]
        require(item["revision"] == revision and item["lifecycle"] == "active")
        pending = set(store.pending(index))
        require(
            all(
                name not in pending
                and index["items"][name]["entity"] == ref
                and index["items"][name]["lifecycle"] == "active"
                for name, ref in item["dependencies"].items()
            )
        )
        reference = index["terms"][term]["reference"]
        require(reference[2] == term_revision and TOKEN.fullmatch(role) and 0 < len(reason.strip()) <= 240)
        store.meaning(reference, True)
        bindings = item.setdefault("articulations", {})
        bindings[role] = {"term": term, "reference": reference, "reason": reason}
        require(len(bindings) <= 12)
        job = "bind-" + digest(key, revision, term, term_revision, role)
        return publish(
            store,
            index,
            {key: item},
            policy,
            job,
            {"provider": "local operator", "reason": reason},
            lambda: store.mind.paused.exists(),
        )


def verify(store, index):
    """Refuse a notebook whose cited SCL entities no longer match their source."""
    for key, target in index["references"].items():
        project = store.read("ci-origin-" + digest(key))["path"]
        fresh = reference(project, target["layer"], target["identity"], target["revision"])
        require(all(target[k] == v for k, v in fresh.items()))


def edit(store, key, revision, operation, reason, *, label=None, children=None, other=None):
    """An operator may qualify local understanding. No SCL write or automatic equivalence."""
    with store.lock():
        policy = store.access()
        index = store.read(INDEX)
        old = store.items(index)
        require(
            key in old
            and 0 < len(reason.strip()) <= 240
            and operation in ("rename", "withdraw", "split", "reconcile")
        )
        prior = old[key]
        require(
            prior["lifecycle"] == "active"
            and prior["revision"] == revision
            and (operation == "withdraw" or key not in store.pending(index))
        )
        job = "edit-" + digest(key, revision, operation, reason)
        row = {**prior, "amendment": reason}
        rows = {key: row}
        if operation == "rename":
            require(label and 0 < len(label.strip()) <= 80)
            row["label"] = label
        if operation == "withdraw":
            row["next_state"] = "withdrawn"
        if operation in ("split", "reconcile"):
            candidate = dict(
                decision="develop",
                public=reason,
                alternatives=prior["objections"],
                nodes=[],
                links=[],
                disputes=[],
            )
            if operation == "split":
                require(prior["kind"] not in ("relationship", "dispute") and children and len(children) == 2)
                require(
                    all(
                        set(child) == {"key", "label", "sense", "grounds"} and child["key"] not in old
                        for child in children
                    )
                )
                require(set.union(*(set(c["grounds"]) for c in children)) == set(prior["grounds"]))
                inherited = {
                    ground["key"]: ground["role"]
                    for ground in prior.get("evidence") or []
                    if isinstance(ground, dict) and ground.get("role")
                }
                for child in children:
                    candidate["nodes"].append(
                        {
                            **child,
                            "kind": prior["kind"],
                            "term": "",
                            "scope": prior["scope"],
                            "uncertainty": prior["uncertainty"],
                            "roles": proposed_roles(child["grounds"], inherited=inherited),
                        }
                    )
                row["next_state"] = "split"
                row["children"] = [c["key"] for c in children]
            else:
                require(other in old and other != key and old[other]["kind"] == prior["kind"])
                require(other not in store.pending(index))
                grounds = list(dict.fromkeys(prior["grounds"] + old[other]["grounds"]))
                require(len(grounds) <= 4)
                candidate["links"].append(
                    dict(
                        key="alias-" + digest(job, other),
                        left=key,
                        right=other,
                        predicate="local-reconciliation",
                        from_role="first reading",
                        to_role="second reading",
                        label="Local reconciliation",
                        scope=prior["scope"],
                        sense=reason,
                        term="",
                        grounds=grounds,
                        standing="inferred",
                        polarity="positive",
                        uncertainty="Revocable operator reading",
                        roles=proposed_roles(grounds, "inferred"),
                    )
                )
                rows = {}
            new = prepare(store, candidate, policy, index, {"evidence", "prior"})
            for item in new.values():
                item["lineage"] = [index["items"][key]["entity"]]
                if other:
                    item["lineage"].append(index["items"][other]["entity"])
            rows.update(new)
        return publish(
            store,
            index,
            rows,
            policy,
            job,
            {"provider": "local operator", "reason": reason, "authority": AUTHORITY},
            lambda: store.mind.paused.exists(),
        )
