"""Executable assessments over real Tirzah, Mahalath and Milcah fixtures."""

import os
import subprocess
import sys
from copy import deepcopy
from pathlib import Path

import pytest
from test_maturation import DOMAIN, cli, save

from abigail import maturation, ontology, retention
from abigail.interactive import ADMIN, LocalMind

pytest_plugins = ["test_maturation"]


@pytest.fixture
def roots():
    paths = [os.getenv(f"ABIGAIL_M2_{name}_ROOT") for name in ("MAHALATH", "MILCAH")]
    if not all(paths):
        pytest.skip("Supply the pinned Mahalath and Milcah roots.")
    return list(map(Path, paths))


class Batch:
    name = "deterministic"

    def __init__(self, assessments):
        self.assessments = assessments

    def structured(self, instructions, material, schema, cancelled):
        assert "assessments" in schema["properties"]
        schemes = {}
        for item in self.assessments:
            for side in ("subject_node", "object_node"):
                endpoint = item[side]
                if key := endpoint["taxonomy"]:
                    schemes.setdefault(
                        key,
                        {
                            "key": key,
                            "label": key,
                            "anchor": endpoint["anchor"],
                            "purpose": endpoint["purpose"],
                            "applicability": endpoint["applicability"],
                        },
                    )
        return {
            "assessments": self.assessments,
            "taxonomies": list(schemes.values()),
            "warrant": "Review each question separately.",
        }


def examine(mind, roots, focus, *assessments):
    worker = ontology.Discovery(*roots, focus=focus)
    return maturation.run(LocalMind(mind.home), Batch(list(assessments)), step=worker.step, idle=0)[0]


def node(anchor, key, kind="instance", **scheme):
    return {
        "anchor": anchor,
        "key": key,
        "label": key,
        "kind": kind,
        "taxonomy": "",
        "purpose": "",
        "applicability": "",
        **scheme,
    }


def assessment(left, right, relation_type, claim, reports, standing="inferred"):
    return {
        "subject_node": left,
        "object_node": right,
        "relation_type": relation_type,
        "predicate": relation_type,
        "claim": claim,
        "standing": standing,
        "purpose": "Catalogue displayed artefacts",
        "applicability": "Main gallery",
        "warrant": "Compare the named artefacts in the gallery records.",
        "uncertainty": "Verify against the original inventory.",
        "alternatives": ["The display may have changed."] if standing == "contradicted" else [],
        "consonance": "contested" if standing == "contradicted" else "unresolved",
        "citations": [{"key": key, "quote": quote, "polarity": role} for key, quote, role in reports],
    }


@pytest.fixture
def exhibits(mind):
    first = "The red map of Delta is on the west wall."
    second = "The model of Delta occupies the west wall."
    left = node(save(mind, first)[1], "map")
    right = node(save(mind, second)[1], "model")
    sources = [(left["anchor"], first, "supports"), (right["anchor"], second, "supports")]
    return left, right, sources


def test_parallel_types_operator_boundary_and_type_specific_unknowns(mind, roots, exhibits):
    left, right, sources = exhibits
    shared = assessment(left, right, "spatial.same-wall", "The exhibits share a wall.", sources)
    context = [(key, quote, "context") for key, quote, _ in sources]
    possible = assessment(
        left, right, "intentional.joint-design", "A joint design was intended.", context, "possible"
    )
    possible["warrant"] = "Joint design is an unexamined question for the curator."
    failed = assessment(
        left, right, "causal.inspired", "The map inspired the model.", context, "unsubstantiated"
    )
    failed["warrant"] = "Review found no dated production records."
    outcome = examine(mind, roots, "Display review", shared, possible, failed)
    assert outcome["status"] == "done"
    assert len({key for key, _ in outcome["units"]}) == 3
    current = cli(mind, "ontology-list")["items"]
    assert {item["standing"] for item in current} == {"possible", "unsubstantiated", "inferred"}
    assert len({item["subject_node"]["id"] for item in current}) == 1
    assert len({item["object_node"]["id"] for item in current}) == 1
    assert not cli(mind, "ontology-list", "--relation-type", "semantic.equivalent")["items"]
    for key, _ in outcome["units"][1:]:
        assert (
            cli(mind, "ontology-establish", key, "--revision", "1", "--reason", "Attempt")["status"]
            == "refused"
        )
    identity = outcome["unit"][0]
    approval = cli(
        mind, "ontology-establish", identity, "--revision", "1", "--reason", "Curator verified the wall."
    )
    assert approval["unit"] == [identity, 2]
    old = cli(mind, "ontology-inspect", identity, "--revision", "1")
    assert not old["available"] and old["standing"] == "inferred"
    approved = cli(mind, "ontology-inspect", identity)
    assert approved["authority"]["reviewed"] == ["source", identity, 1]
    assert approved["standing"] == "established" and approved["available"]
    assert examine(mind, roots, "Second review", shared)["status"] == "failed"
    assert cli(mind, "ontology-inspect", identity)["standing"] == "established"
    assert {item["standing"] for item in ontology.relevant(mind, [left["anchor"]], DOMAIN)} == {
        "possible",
        "unsubstantiated",
        "established",
    }
    assert "causal.inspired" in retention.pertinent_context(mind, "Delta", "next")
    revised = {
        **possible,
        "standing": "unsubstantiated",
        "warrant": "No design brief in the inspected records.",
    }
    assert examine(mind, roots, "Review design brief", revised)["unit"] == [outcome["units"][1][0], 2]
    assert cli(mind, "ontology-inspect", identity)["available"]
    save(mind, "The map moved to the east wall.", supersedes=left["anchor"])
    assert not cli(mind, "ontology-inspect", identity)["available"]


def test_typed_context_direction_and_concept_identity(mind, roots, exhibits):
    left, right, sources = exhibits
    base = assessment(left, right, "catalogue:display-neighbour", "Both displays occupy one wall.", sources)
    reversed_link = {**base, "subject_node": right, "object_node": left}
    separate_use = {**base, "purpose": "Plan gallery lighting"}
    result = examine(mind, roots, "Different uses", base, reversed_link, separate_use)
    assert len({unit[0] for unit in result["units"]}) == 3
    idea = node(right["anchor"], "model", "concept")
    represents = assessment(left, idea, "representational.depicts", "The map depicts Delta.", sources)
    represents["object_node"]["label"] = "Delta as depicted"
    unit = examine(mind, roots, "Depiction", represents)["unit"][0]
    inspected = cli(mind, "ontology-inspect", unit)
    assert inspected["object_node"]["kind"] == "concept"
    assert (
        inspected["object_node"]["id"]
        != cli(mind, "ontology-inspect", result["unit"][0])["object_node"]["id"]
    )
    tz, engine = mind.open()
    edge = engine.read(ADMIN, tz.Ref(*inspected["assertion"]))
    assert edge["relation"] == "assessment"
    assert engine.read(ADMIN, tz.Ref(*edge["object"]))["attributes"]["kind"] == "concept"
    assert len(cli(mind, "ontology-list", "--entity", inspected["subject_node"]["id"])["items"]) == 4


def test_contradiction_is_local_and_does_not_erase_the_competing_account(mind, roots, exhibits):
    left, right, sources = exhibits
    objection = "The model is in storage, absent from the gallery."
    contrary = save(mind, objection, relates=[{"relation": "contradicts", "key": right["anchor"]}])[1]
    contested = assessment(
        left,
        right,
        "spatial.same-wall",
        "The map and model share a wall.",
        [*sources, (contrary, objection, "undermines")],
        "contradicted",
    )
    contested["alternatives"] = ["The model may have been moved after the inventory."]
    other = assessment(
        left,
        right,
        "lexical.shared-name",
        "Both descriptions use Delta.",
        [*sources, (contrary, objection, "context")],
    )
    result = examine(mind, roots, "Reconcile", contested, other)
    assert result["status"] == "done"
    disputed, lexical = [cli(mind, "ontology-inspect", key) for key, _ in result["units"]]
    assert disputed["standing"] == "contradicted" and disputed["scrutiny"]["defeaters"] == 1
    assert disputed["alternatives"] and {row["polarity"] for row in disputed["grounds"]} == {
        "supports",
        "undermines",
    }
    assert lexical["available"] and lexical["standing"] == "inferred"
    assert lexical["grounds"][-1]["source_contradicts"] == [["source", right["anchor"], 1]]
    assert lexical["scrutiny"]["defeaters"] == 0
    assert len(cli(mind, "ontology-list")["items"]) == 2
    selective = assessment(left, right, "spatial.same-wall", "The exhibits share a wall.", sources)
    assert examine(mind, roots, "Ignore the objection", selective)["status"] == "failed"
    assert cli(mind, "ontology-inspect", disputed["id"])["standing"] == "contradicted"
    save(mind, "The inventory has been checked again and the model is back.", supersedes=contrary)
    assert examine(mind, roots, "After correction", selective)["unit"] == [disputed["id"], 2]
    earlier = cli(mind, "ontology-inspect", disputed["id"], "--revision", "1")
    assert earlier["standing"] == "contradicted" and not earlier["available"]


def test_bad_batches_are_atomic_and_cannot_adopt_or_fabricate_standing(mind, roots, exhibits):
    left, right, sources = exhibits
    base = assessment(left, right, "spatial.same-wall", "The exhibits share a wall.", sources)
    for changes in (
        {"standing": "established"},
        {"standing": "contradicted", "consonance": "contested"},
        {"standing": "possible"},
        {"standing": "unsubstantiated"},
        {"subject_node": {**left, "kind": "classification"}},
        {"relation_type": " "},
        {"citations": []},
        {"citations": [{**row, "polarity": "context"} for row in base["citations"]]},
    ):
        modified = {**deepcopy(base), "relation_type": "new-type", **changes}
        assert examine(mind, roots, "Malformed", base, modified)["status"] == "failed"
    assert not cli(mind, "ontology-list")["items"]


def test_multiple_taxonomies_and_nonhierarchical_class_relationship(mind, roots, exhibits):
    left, right, sources = exhibits
    exhibit = node(
        right["anchor"],
        "fragile",
        "classification",
        taxonomy="Exhibits",
        purpose="Plan display",
        applicability="Main gallery",
    )
    care = {
        **exhibit,
        "taxonomy": "Conservation",
        "purpose": "Plan handling",
        "applicability": "All galleries",
    }
    peer = {**care, "key": "oversized", "label": "Oversized", "purpose": "Protect long edges"}
    policy = "The map is fragile for display and conservation. In conservation fragile overlaps oversized."
    evidence = save(mind, policy)[1]
    exhibit = {**exhibit, "anchor": evidence}
    care = {**care, "anchor": evidence}
    peer = {**peer, "anchor": evidence}
    grounds = [sources[0], (evidence, policy, "supports")]
    display = assessment(left, exhibit, "classification.member", "The map is fragile for display.", grounds)
    handling = assessment(
        left, care, "classification.member", "The map is fragile for conservation.", grounds
    )
    overlap = assessment(care, peer, "classification.overlap", "The two care classes overlap.", grounds[1:])
    outcome = examine(mind, roots, "Classify", display, handling, overlap)
    assert outcome["status"] == "done"
    first, second, third = [cli(mind, "ontology-inspect", key) for key, _ in outcome["units"]]
    assert first["subject_node"]["id"] == second["subject_node"]["id"]
    assert first["object_node"]["id"] != second["object_node"]["id"]
    assert third["subject_node"] == second["object_node"]
    scheme = second["object_node"]["taxonomy_id"]
    assert third["object_node"]["taxonomy_id"] == scheme
    assert third["taxonomies"][scheme]["ref"] == second["taxonomies"][scheme]["ref"]
    assert first["object_node"]["taxonomy_id"] != scheme
    assert {row["id"] for row in cli(mind, "ontology-list", "--taxonomy", scheme)["items"]} == {
        second["id"],
        third["id"],
    }
    assert len(cli(mind, "ontology-list", "--entity", third["object_node"]["id"])["items"]) == 1
    assert {row["relation_type"] for row in cli(mind, "ontology-list")["items"]} == {
        "classification.member",
        "classification.overlap",
    }


@pytest.mark.slow
def test_replay_relational_cases(mind, roots):
    script = Path(__file__).resolve().parents[1] / "scripts/evaluate-relations.py"
    subprocess.run([sys.executable, str(script), "--replay"], check=True)
    subprocess.run([sys.executable, str(script), "--replay", "--follow-up"], check=True)
