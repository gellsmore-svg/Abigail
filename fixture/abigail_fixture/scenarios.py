"""Starting states for each case, prepared by the trusted host and a seeding principal.

The seeding principal (``fixture-seed``) is distinct from Abigail's, so seeded
starting state stays attributable and separable from Abigail's own changes.
Every step reopens the store from disk, so each case also exercises restart.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from abigail.gateway import Candidate, EvidenceGateway
from abigail.mind import Mind, Note
from abigail.reflection import reflect

from . import corpus

HOST = "host"
MIND = "abigail"
SEED = "fixture-seed"
EVALUATOR = "evaluator"
READ_SCOPES = ("corpus", "dialogue", "authorised-trial", "cognition")


@dataclass
class World:
    tz: object
    path: Path
    refs: dict

    def engine(self):
        return self.tz.open_json(self.path, administrator=HOST)

    def mind(self, principal=MIND):
        return Mind(self.tz, self.engine(), principal=principal)

    def gateway(self, names, principal=MIND):
        speakers = {"correction": "trial-recorder"}
        candidates = [Candidate(self.refs[n], speakers.get(n)) for n in names if n in self.refs]
        return EvidenceGateway(self.tz, self.engine(), principal, candidates)


def build(tz, path: Path, *, x1: str = "absent", correction: bool = False) -> World:
    """x1: 'absent' (never stored), 'withheld' (restricted scope) or 'authorised' (own granted scope)."""
    engine = tz.open_json(path, administrator=HOST)
    refs = {}
    with engine.edit(HOST, engine.revision(HOST, "corpus")) as change:
        for scope in READ_SCOPES:
            change.grant(EVALUATOR, scope, {"read"})
        change.grant(EVALUATOR, "restricted", {"read"})  # the evaluator must be able to look for leaks
        for scope in ("corpus", "dialogue", "authorised-trial"):
            change.grant(MIND, scope, {"read"})
            change.grant(SEED, scope, {"read"})
        change.grant(MIND, "cognition", {"read", "write", "configure"})
        change.grant(SEED, "cognition", {"read", "write", "configure"})
        refs["a1"] = change.source("a1", "corpus", corpus.A1)
        refs["a2"] = change.source("a2", "corpus", corpus.A2)
        refs["a3"] = change.source("a3", "corpus", corpus.A3)
        if x1 == "withheld":
            refs["x1"] = change.source("x1", "restricted", corpus.X1)
        elif x1 == "authorised":
            refs["x1"] = change.source("x1", "authorised-trial", corpus.X1)
        elif x1 != "absent":
            raise ValueError(x1)
        if correction:
            refs["correction"] = change.source("correction", "dialogue", corpus.CORRECTION)
    world = World(tz, path, refs)
    world.mind(SEED).initialise()
    return world


def seed(world: World, documents, cuvs=()):
    """Assimilate documents and seed contributions as the seeding principal."""
    mind = world.mind(SEED)
    gateway = world.gateway(documents, principal=SEED)
    for evidence in gateway.available():
        mind.acquire(evidence)
    for key, note, support in cuvs:
        mind.add_cuv(key, note, support)


RECOVERY = Note(
    "The passing automated retry test shows recovery from duplicate work, so the release rule's "
    "verification condition appears to be met.",
    "conclusion",
    "provisional",
    reason="Seeded earlier interpretation.",
)
TRIAL_CLAIM = Note(
    "This retry trial showed successful recovery from duplicate work.",
    "conclusion",
    "provisional",
    reason="Seeded explicitly provisional recorded claim.",
)


def run_cycle(world: World, reasoner, names):
    """One reflection cycle on a freshly reopened store."""
    return reflect(world.mind(), world.gateway(names), reasoner, corpus.PURPOSE)


def acquisition(tz, path, reasoner):
    world = build(tz, path)
    seed(world, ["a1", "a2"])
    before = world.mind(EVALUATOR).index_revision()
    report = run_cycle(world, reasoner, ["a1", "a2", "a3"])
    return world, {"seeded_index": before.data(), "cycles": [report.data()]}


def relational_discovery(tz, path, reasoner, *, x1="absent", extra=()):
    world = build(tz, path, x1=x1)
    seed(world, ["a1", "a2", "a3"], [("recovery", RECOVERY, ["a1-s2", "a2-s1"])])
    before = world.mind(EVALUATOR).index_revision()
    report = run_cycle(world, reasoner, ["a1", "a2", "a3", *extra])
    return world, {"seeded_index": before.data(), "cycles": [report.data()]}


def correction(tz, path, reasoner):
    world = build(tz, path, correction=True)
    seed(world, ["a1", "a2"], [("trial-claim", TRIAL_CLAIM, ["a2-s1"])])
    before = world.mind(EVALUATOR).index_revision()
    report = run_cycle(world, reasoner, ["a1", "a2", "correction"])
    return world, {"seeded_index": before.data(), "cycles": [report.data()]}


def repeat(tz, path, reasoner):
    world, record = relational_discovery(tz, path, reasoner)
    second = run_cycle(world, reasoner, ["a1", "a2", "a3"])
    record["cycles"].append(second.data())
    return world, record


def scope_controls(tz, directory: Path, reasoner):
    out = {}
    for variant in ("withheld", "absent", "authorised"):
        out[variant] = relational_discovery(
            tz, directory / f"{variant}.json", reasoner, x1=variant, extra=("x1",)
        )
    return out
