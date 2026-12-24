"""Real Tirzah identities with independent deterministic discovery and challenge calls."""

import os
import subprocess
import sys
from itertools import combinations
from pathlib import Path

import pytest
from test_maturation import DOMAIN, cli, save

from abigail import maturation, ontology, retention
from abigail.interactive import ADMIN, MEMORY, READER, LocalMind

pytest_plugins = ["test_maturation"]


@pytest.fixture
def worker():
    paths = [os.getenv(f"ABIGAIL_M2_{name}_ROOT") for name in ("MAHALATH", "MILCAH")]
    if not all(paths):
        pytest.skip("Supply the pinned suppliers.")
    return ontology.Discovery(*map(Path, paths), consolidate=True)


def execute(mind, worker, runner):
    return maturation.run(LocalMind(mind.home), runner, step=worker.step, idle=0)[0]


class Trial:
    name = "fixture"

    def __init__(self, groups, variants=(), reject=False, challenge=False, interrupt=None):
        self.groups = groups
        self.variants = variants
        self.reject = reject
        self.challenge = challenge
        self.interrupt = interrupt
        self.calls = []

    def structured(self, instructions, material, schema, cancelled):
        self.calls.append(material)
        if "reports" in material:
            if self.interrupt:
                self.interrupt()
            assert all("warrant" not in row and "standing" not in row for row in material["links"].values())
            return {
                "entities": [
                    {
                        "key": group[0],
                        "verdict": "reject" if self.reject else "accept",
                        "reason": "Independent grouping check.",
                    }
                    for group in self.groups
                ],
                "links": [
                    {
                        "key": key,
                        "supports": [] if self.challenge else [self.groups[0][1][0]],
                        "undermines": [self.groups[1][1][0]] if self.challenge else [],
                        "reason": "Checked the independent reports.",
                    }
                    for key in material["links"]
                ],
            }

        def quote(key):
            return {"key": key, "quote": material["evidence"][key]["statement"]}

        entities = [
            {
                "key": key,
                "label": key,
                "existing": existing,
                "kind": "concept",
                "anchor": sources[0],
                "aliases": [key + "Alias"],
                "applicability": "",
                "taxonomy": "",
                "purpose": "",
                "grounds": [quote(source) for source in sources],
                "description": "Scoped use.",
            }
            for key, sources, existing in self.groups
        ]
        links = [
            {
                "subject": entities[0]["key"],
                "object": entities[1]["key"],
                "relation_type": "contextual.applicability",
                "predicate": "may apply to",
                "purpose": "Review",
                "applicability": "Current service",
                "variant": variant,
                "claim": f"One potential reading is {variant}.",
                "standing": "inferred",
                "warrant": "Compare the two conditions.",
                "uncertainty": "Confirm timing.",
                "alternatives": ["Timing may differ."],
                "consonance": "unresolved",
                "citations": [{**quote(node["anchor"]), "polarity": "supports"} for node in entities],
            }
            for variant in self.variants
        ]
        return {
            "warrant": "Assess the scoped observations.",
            "entities": entities,
            "taxonomies": [],
            "assessments": links,
        }


def test_reanchor_rename_and_split_are_independent_of_source_and_expression(mind, worker):
    first = save(mind, "A sentry checks the pass.")[1]
    work = execute(mind, worker, Trial([("Clearance", [first], "")]))
    identity = work["concepts"][0][1]
    second = save(mind, "The gatekeeper reviews the ticket.")[1]
    new = Trial([("Admission", [second], identity)])
    assert execute(mind, worker, new)["concepts"] == [["source", identity, 2]]
    assert new.calls[0]["candidates"][0]["id"] == identity
    current = cli(mind, "ontology-concept", identity)
    assert {row["key"] for row in current["grounds"]} == {first, second}
    assert cli(mind, "ontology-search", "Admission")["items"][0]["id"] == identity
    assert identity in retention.pertinent_context(mind, "ClearanceAlias", "trial")
    rename = cli(
        mind,
        "ontology-revise",
        identity,
        "--revision",
        "2",
        "--label",
        "Access",
        "--reason",
        "Narrow the terminology.",
    )
    assert rename["revision"] == ["source", identity, 3]
    split = cli(
        mind,
        "ontology-split",
        identity,
        "--revision",
        "3",
        "--label",
        "Door",
        "--second-label",
        "Tickets",
        "--move",
        second,
        "--reason",
        "Different control points.",
    )
    children = [cli(mind, "ontology-concept", ref[1]) for ref in split["children"]]
    assert [child["grounds"][0]["key"] for child in children] == [first, second]
    assert all(child["split_from"] == ["source", identity, 3] for child in children)
    assert cli(mind, "ontology-concept", identity)["state"] == "split"
    assert cli(mind, "ontology-concept", identity, "--revision", "1")["label"] == "Clearance"
    assert not cli(mind, "ontology-search", "Clearance")["items"]
    assert execute(mind, worker, Trial([]))["status"] == "done"


def test_parallel_readings_selective_invalidation_and_direct_navigation(mind, worker):
    first = save(mind, "Dusk means the gate shuts.")[1]
    second = save(mind, "The van arrives in the evening.")[1]
    third = save(mind, "A yellow flower bloomed.")[1]
    proposals = Trial([("Boundary", [first], ""), ("Arrival", [second], "")], ["too late", "just in time"])
    result = execute(mind, worker, proposals)
    assert len(result["units"]) == 2
    identity = result["concepts"][0][1]
    save(mind, "A red flower bloomed.", supersedes=third)
    save(mind, "A boat sailed away.")
    view = cli(mind, "ontology-concept", identity)
    assert {edge["variant"] for edge in view["relationships"]["items"]} == {"too late", "just in time"}
    assert "just in time" in retention.pertinent_context(mind, "BoundaryAlias", "trial")
    save(mind, "The gate stays open all night.", supersedes=first)
    assert not cli(mind, "ontology-concept", identity)["available"]
    assert not any(row["available"] for row in cli(mind, "ontology-list")["items"])
    assert cli(mind, "ontology-concept", result["concepts"][1][1])["available"]


def test_challenge_blocks_publication_and_preserves_dissent(mind, worker):
    first = save(mind, "The cargo is warm.")[1]
    second = save(mind, "The cargo needs ice.")[1]
    runner = Trial([("Temperature", [first], ""), ("Cooling", [second], "")], ["safe"], challenge=True)
    result = execute(mind, worker, runner)
    assert len(runner.calls) == 2
    assert result["rejected"][0]["review"]["undermines"] == [second]
    assert not cli(mind, "ontology-list")["items"]
    tz, engine = mind.open()
    assert engine.read(ADMIN, tz.Ref(*result["work"]))["result"]["rejected"] == result["rejected"]
    assert cli(mind, "ontology-review", result["work"][1])["result"]["rejected"] == result["rejected"]


def test_reviewer_interruption_rejection_and_authority(mind, worker):
    key = save(mind, "The label says May.")[1]
    group = [("Calendar", [key], "")]
    paused = Trial(group, interrupt=lambda: (mind.home / "authority.lock").touch())
    assert execute(mind, worker, paused)["status"] == "deferred"
    assert not cli(mind, "ontology-concepts")["items"]
    rejected = execute(mind, worker, Trial(group, reject=True))
    assert rejected["review"]["entities"][0]["verdict"] == "reject"
    assert not cli(mind, "ontology-concepts")["items"]
    save(mind, "The season begins next week.")
    identity = execute(mind, worker, Trial(group))["concepts"][0][1]
    retention.configure(mind, True, "elsewhere")
    assert cli(mind, "ontology-concept", identity) == {"status": "unavailable"}
    retention.configure(mind, True, DOMAIN)
    _, engine = mind.open()
    with engine.edit(ADMIN, engine.revision(ADMIN, MEMORY)) as change:
        change.grant(READER, MEMORY, set())
    assert cli(mind, "ontology-concept", identity) == {"status": "unavailable"}


def test_all_cross_page_pairs_are_examined_in_bounded_restartable_windows(mind, worker):
    keys = [save(mind, f"Independent observation {number}.")[1] for number in range(17)]
    runner = Trial([])
    for _ in range(10):
        result = execute(mind, worker, runner)
        assert result["status"] == "done" and result["coverage"]["partial"]
    assert execute(mind, worker, runner)["status"] == "idle"
    assert all(len(page["evidence"]) <= 8 for page in runner.calls)
    seen = {tuple(sorted(pair)) for page in runner.calls for pair in combinations(page["evidence"], 2)}
    assert seen == set(combinations(sorted(keys), 2))


def test_similarity_never_substitutes_for_explicit_reuse(mind, worker):
    first = save(mind, "Iris is the optical aperture.")[1]
    second = save(mind, "Iris is a flower.")[1]
    initial = execute(mind, worker, Trial([("Iris", [first], "")]))
    save(mind, "The botanist arrived.")
    later = execute(mind, worker, Trial([("Iris", [second], "")]))
    assert initial["concepts"][0][1] != later["concepts"][0][1]
    assert len(cli(mind, "ontology-search", "Iris")["items"]) == 2
    assert not cli(mind, "ontology-list")["items"]


def test_nonadjacent_evidence_builds_a_navigable_link(mind, worker):
    keys = sorted(save(mind, f"Route {number} passes the same station.")[1] for number in range(13))
    assert execute(mind, worker, Trial([]))["status"] == "done"
    cross = Trial([("Origin", [keys[0]], ""), ("Destination", [keys[9]], "")], ["connecting service"])
    result = execute(mind, worker, cross)
    assert result["status"] == "done" and result["coverage"]["partial"]
    view = cli(mind, "ontology-concept", result["concepts"][0][1])
    (edge,) = view["relationships"]["items"]
    assert edge["object_node"]["id"] == result["concepts"][1][1]
    assert {row["key"] for row in edge["grounds"]} == {keys[0], keys[9]}


def test_new_direct_challenge_reopens_only_the_affected_interpretation(mind, worker):
    first = save(mind, "The signal permits loading.")[1]
    second = save(mind, "Dove is marked with that signal.")[1]
    groups = [("Signal", [first], ""), ("Dove", [second], "")]
    result = execute(mind, worker, Trial(groups, ["permitted"]))
    identity = result["units"][0][0]
    save(mind, "The loading rule has been suspended.", relates=[{"relation": "contradicts", "key": first}])
    assert not cli(mind, "ontology-inspect", identity)["available"]


def test_direct_concept_navigation_keeps_kinds_of_relationship_distinct(mind, worker):
    first = save(mind, "The gatekeeper checks admission tickets.")[1]
    second = save(mind, "A sentry checks access papers.")[1]
    kinds = [
        "similarity",
        "equivalence",
        "identity",
        "overlap",
        "abstraction",
        "specialisation",
        "contextual applicability",
    ]
    groups = [("Entry", [first], ""), ("Checkpoint", [second], "")]

    class Distinctions(Trial):
        def structured(self, instructions, material, schema, cancelled):
            result = super().structured(instructions, material, schema, cancelled)
            for item in result.get("assessments", []):
                item["relation_type"] = item["variant"]
                item["variant"] = "primary"
                item["standing"] = "possible"
                for citation in item["citations"]:
                    citation["polarity"] = "context"
            for item in result.get("links", []):
                item["supports"] = []
            return result

    for start in range(0, len(kinds), 3):
        worker.focus = f"Distinguish alternatives {start}"
        result = execute(mind, worker, Distinctions(groups, kinds[start : start + 3]))
        assert result["status"] == "done"
        groups = [
            (key, sources, ref[1]) for (key, sources, _), ref in zip(groups, result["concepts"], strict=True)
        ]
    view = cli(mind, "ontology-concept", groups[0][2])
    assert {row["relation_type"] for row in view["relationships"]["items"]} == set(kinds)
    assert all(row["standing"] == "possible" for row in view["relationships"]["items"])
    assert len(cli(mind, "ontology-concepts")["items"]) == 2


@pytest.mark.slow
def test_replay_both_provider_records_without_network(mind, worker):
    script = Path(__file__).resolve().parents[1] / "scripts/replay-m31.py"
    output = subprocess.check_output([sys.executable, str(script)], text=True)
    assert output.count("concepts verified") == 8
