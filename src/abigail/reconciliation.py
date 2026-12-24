"""Revision-pinned, non-destructive identity hearings in a single integration."""

from itertools import combinations

from . import boundary, bridge, ontology
from .boundary import SCOPE, require
from .interactive import ADMIN
from .relations import digest

OUTCOMES = (
    "same identity",
    "overlapping",
    "narrower",
    "broader",
    "analogous",
    "related but distinct",
    "unresolved",
    "merge rejected",
)


def _case(provider, left, right):
    require(left != right)
    return "hearing-" + digest(provider, sorted((left, right)))


def _pair(cards, left, right):
    require(left in cards and right in cards)
    a, b = cards[left], cards[right]
    require(a["kind"] == b["kind"])
    return {left: a, right: b}


def candidates(hub, provider):
    with boundary.locked(hub) as (config, members):
        cards = boundary.snapshot(config, members, provider)
        matches = []
        for left, right in combinations(cards, 2):
            a, b = cards[left], cards[right]
            if a["kind"] == b["kind"] and a["label"].casefold().strip() == b["label"].casefold().strip():
                ref, old = bridge._read(hub, _case(provider, left, right), None)
                current = old and old["cards"] == _pair(cards, left, right)
                matches.append(
                    dict(
                        left=left,
                        right=right,
                        label=a["label"],
                        kind=a["kind"],
                        revision=ref.revision if ref else 0,
                        outcome=old["outcome"] if current else "possible duplicate",
                    )
                )
        return {"matches": matches, "cards": boundary.disclose(cards)}


def inspect(hub, provider, left, right, revision=None):
    with boundary.locked(hub) as (config, members):
        cards = boundary.snapshot(config, members, provider)
        pair = _pair(cards, left, right)
        ref, row = bridge._read(hub, _case(provider, left, right), revision)
        if not ref:
            return {"status": "unexamined", "revision": 0}
        if row["cards"] != pair:
            return {"status": "reconsider", "revision": ref.revision}
        return {**row, "revision": ref.revision, "status": "historical" if revision else "current"}


def decide(hub, provider, left, right, revision, reason, dissent, *, outcome=None, reverse=False):
    require(all(1 <= len(x.strip()) <= 380 for x in (reason, dissent)))
    with boundary.locked(hub) as (config, members):
        pair = _pair(boundary.snapshot(config, members, provider), left, right)
        key = _case(provider, left, right)
        ref, row = bridge._read(hub, key, None)
        require((ref.revision if ref else 0) == revision)
        if reverse or outcome is not None:
            require(row and row["cards"] == pair and row["left"] == left)
            if reverse:
                require(row["outcome"] == "same identity")
                outcome = "reversed"
            else:
                require(row["outcome"] != "same identity" and outcome in OUTCOMES)
        else:
            require(not row or row["cards"] != pair)
            outcome = "nominated"
        # One symmetric, local alias only. No closure, redirect or writes into source minds.
        result = dict(
            left=left,
            right=right,
            previous=ref.data() if ref else None,
            cards=pair,
            purpose=config["purpose"],
            operator="local operator",
            reason=reason,
            dissent=dissent,
            outcome=outcome,
            alias=[left, right] if outcome == "same identity" else [],
        )
        tz, engine = hub.open()
        with engine.edit(ADMIN, engine.revision(ADMIN, SCOPE)) as change:
            new = ontology._put(tz, engine, change, SCOPE, key, result)
        return {"revision": new.revision, "outcome": outcome}
