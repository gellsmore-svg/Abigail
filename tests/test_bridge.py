"""M3.2 tests with real Tirzah minds and deterministic, separately challenged proposals."""

import json
import os
import runpy
from pathlib import Path

import pytest

from abigail import boundary, bridge, ontology, reconciliation
from abigail.interactive import ADMIN

EVAL = runpy.run_path(str(Path(__file__).parents[1] / "scripts/evaluate-m32.py"))
command = EVAL["BASE"]["command"]
DENIED = boundary.Unavailable


@pytest.fixture
def trial(tmp_path, monkeypatch):
    if not all(os.getenv("ABIGAIL_M2_" + name + "_ROOT") for name in ("TIRZAH", "MAHALATH", "KETURAH")):
        pytest.skip("Supply the pinned suppliers.")
    monkeypatch.setenv("ABIGAIL_PARTICIPANT", "fixture")

    def make(scenario="echo"):
        case = next(case for case in EVAL["cases"]() if case["id"] == scenario)
        item = EVAL["Fixture"](tmp_path, case, "codex")
        item.advance("initial")
        return item

    return make


class Model:
    name = {"provider": "codex"}

    def __init__(self, callback=None, dispute=False):
        self.callback = callback
        self.dispute = dispute
        self.calls = []

    def structured(self, instructions, material, schema, cancelled):
        self.calls.append(material)
        if "hypotheses" in material:
            assert all("warrant" not in row for row in material["hypotheses"].values())
            return {
                "reviews": [
                    dict(
                        index=i,
                        verdict="disputed" if self.dispute and i == "0" else "supported",
                        reason="Test second reading",
                    )
                    for i in material["hypotheses"]
                ]
            }
        if self.callback:
            self.callback()
        a, *_, b = material["reports"]

        def link(source, target, relation, standing="inferred"):
            return dict(
                source=source,
                target=target,
                relation=relation,
                standing=standing,
                claim="Limited mapping",
                warrant="Separate warrant for " + relation,
                limits="Within case",
                grounds=[a, b],
            )

        return {
            "patterns": [
                dict(id=key, label="Reading " + key, description="Separate scope", limits="Scoped")
                for key in ("p1", "p2")
            ],
            "links": [
                link(a, "p1", "instantiation"),
                link(b, "p1", "instantiation"),
                link(a, "p2", "application"),
                link(b, "p2", "specialisation"),
                link(a, b, "analogy"),
                link(a, b, "practical-transfer", "contradicted"),
                link(a, b, "evidential-contribution", "possible"),
                link(a, b, "causal-relationship", "unsubstantiated"),
            ],
            "alternatives": "A different reading",
        }


def publish(item, model=None):
    return bridge.run(item.hub, "codex", model or Model())


def test_typed_plurality_dissent_and_history(trial):
    item = trial("analogy")
    publish(item)
    frame = bridge.view(item.hub, "codex")
    links = frame["result"]["links"]
    assert len({link["assertion"][1] for link in links}) == 8
    assert [link["standing"] for link in links[-4:]] == [
        "inferred",
        "contradicted",
        "possible",
        "unsubstantiated",
    ]
    assert {row["state"] for row in frame["result"]["patterns"]} == {"hypothesis"}
    assert all(link["relation"] != "semantic-identity" for link in links)
    publish(item, Model(dispute=True))
    later = bridge.view(item.hub, "codex")
    assert later["previous"] == ["source", "integration-codex", 1]
    assert later["result"]["patterns"][0]["state"] == "insufficient independent domains"
    assert later["result"]["links"][0]["review"]["verdict"] == "disputed"
    assert bridge.view(item.hub, "codex", 1)["result"] == frame["result"]


def test_route_minimisation_and_revocation(trial):
    item = trial("split")
    mind, key, grounds, revision = item.inputs[0]
    with pytest.raises(DENIED):
        boundary.share(
            mind, item.hub, key, revision, grounds, "custodian", "partial", ["codex"], "other purpose"
        )
    boundary.share(
        mind, item.hub, key, revision, grounds[:1], "custodian", "partial", ["codex"], EVAL["PURPOSE"]
    )
    model = Model()
    with pytest.raises(DENIED):
        bridge.run(item.hub, "claude", model)
    assert not model.calls
    publish(item, model)
    sent = json.dumps(model.calls)
    assert "formatting" not in sent and key not in sent and str(mind.home) not in sent
    assert "formatting" not in json.dumps(item.context())
    assert command(mind, "bridge-revoke", key, "--hub", str(item.hub.home))["status"] == "revoked"
    for revision in (None, 1):
        assert bridge.view(item.hub, "codex", revision) == {"status": "reconsider"}
    with pytest.raises(DENIED):
        item.context()


def test_concurrent_revocation_stops_review_and_commit(trial):
    item = trial()
    mind, key, *_ = item.inputs[0]
    model = Model(lambda: boundary.revoke(mind, item.hub, key))
    with pytest.raises(DENIED):
        publish(item, model)
    assert len(model.calls) == 1 and bridge.view(item.hub, "codex") == {"status": "empty"}


@pytest.mark.slow
@pytest.mark.parametrize("action", ["contest", "withdraw", "revise"])
def test_lifecycle(trial, action):
    item = trial()
    publish(item)
    mind, key, *_ = item.inputs[0]
    extra = ["--label", "Changed"] if action == "revise" else []
    event = command(mind, "ontology-" + action, key, "--revision", "1", "--reason", "new evidence", *extra)
    assert event["revision"][-1] == 2
    assert bridge.view(item.hub, "codex") == {"status": "reconsider"}
    assert command(mind, "ontology-concept", key, "--revision", "1")["state"] == "active"
    if action != "revise":
        restored = command(mind, "ontology-restore", key, "--revision", "2", "--reason", "Resolved on review")
        assert restored["revision"][-1] == 3
        assert bridge.view(item.hub, "codex") == {"status": "reconsider"}
        assert not any(
            card["domain"] == boundary.domain(mind)
            for card in reconciliation.candidates(item.hub, "codex")["cards"].values()
        )


@pytest.mark.slow
@pytest.mark.parametrize("scenario,stage,count", [("checks", "corrected", 3), ("split", "split", 1)])
def test_reauthorised_revision_keeps_other_sources(trial, scenario, stage, count):
    item = trial(scenario)
    publish(item)
    item.advance(stage)
    assert len(item.transitions[0]["unchanged"]) == count
    assert bridge.view(item.hub, "codex") == {"status": "reconsider"}
    publish(item)
    assert stage != "split" or "formatting" not in json.dumps(item.context())
    assert bridge.view(item.hub, "codex", 1) == {"status": "reconsider"}


def test_overlapping_extensible_type_catalogue(trial):
    item = trial()
    hub = item.hub
    publish(item)
    before = bridge.catalogue(hub)["analogy"]
    ref = bridge.define(hub, "analogy", "Comparison of roles", ["semantic", "functional"], 1)
    assert ref[:2] == before["id"][:2] and ref[2] == 2
    assert bridge.catalogue(hub, "analogy", 1)["analogy"] == before
    assert bridge.view(hub, "codex")["status"] == "reconsider"
    assert bridge.view(hub, "codex", 1)["types"]["analogy"] == before
    with pytest.raises(DENIED):
        bridge.define(hub, "analogy", "overwrite", ["semantic"], 1)
    bridge.define(hub, "nearby", "Within one district", ["spatial", "contextual", "local"], 0)
    assert command(hub, "bridge-types", "--name", "nearby")["nearby"]["classes"] == [
        "contextual",
        "local",
        "spatial",
    ]


def test_duplicate_distinct_pending_hearing_and_rejection(trial):
    item = trial()
    (row,) = reconciliation.candidates(item.hub, "codex")["matches"]
    assert row["outcome"] == "possible duplicate"
    pair = item.hub, "codex", row["left"], row["right"]
    with pytest.raises(DENIED):
        reconciliation.decide(*pair, 0, "word", "different senses", outcome="same identity")
    reconciliation.decide(*pair, 0, "word", "different senses")
    assert not reconciliation.inspect(*pair)["alias"]
    reconciliation.decide(*pair, 1, "Unrelated meanings", "One spelling", outcome="merge rejected")
    assert reconciliation.inspect(*pair)["outcome"] == "merge rejected"
    assert len(reconciliation.inspect(*pair)["cards"]) == 2
    mind, key, *_ = item.inputs[0]
    boundary.revoke(mind, item.hub, key)
    with pytest.raises(DENIED):
        reconciliation.inspect(*pair, 1)


def test_taxonomy_alias_reversible_without_source_mutation(trial):
    item = trial()
    for mind, _, grounds, _ in item.inputs:
        tz, engine = mind.open()
        scope = ontology._scope(boundary.domain(mind))
        key = "taxonomy-" + scope
        with engine.edit(ADMIN, engine.revision(ADMIN, scope)) as change:
            change.entity(
                key,
                scope,
                "taxonomy",
                attributes=dict(
                    key=key, label="Index", anchor=grounds[0], purpose="Methods", applicability="Examples"
                ),
            )
        item.grant((mind, key, grounds, 1))
    (row,) = [x for x in reconciliation.candidates(item.hub, "codex")["matches"] if x["kind"] == "taxonomy"]
    pair = item.hub, "codex", row["left"], row["right"]
    before = [(mind.log / "records.jsonl").read_bytes() for mind in item.members.values()]
    reconciliation.decide(*pair, 0, "Check indexing scheme", "Independent owners")
    reconciliation.decide(
        *pair, 1, "Shared scheme confirmed for this task", "Different scopes", outcome="same identity"
    )
    assert reconciliation.inspect(*pair)["alias"] == list(pair[2:])
    reconciliation.decide(*pair, 2, "Different scope", "Same labels", reverse=True)
    assert not reconciliation.inspect(*pair)["alias"]
    assert reconciliation.inspect(*pair, 2)["dissent"] == "Different scopes"
    assert before == [(mind.log / "records.jsonl").read_bytes() for mind in item.members.values()]


def test_followup_rechecks_route_and_grants(trial):
    item = trial()
    publish(item)
    mind, key, *_ = item.inputs[0]

    class Reader:
        name = {"provider": "codex"}
        revoke = False

        def structured(self, instructions, material, schema, cancelled):
            assert material["memory"] == item.context()
            if self.revoke:
                boundary.revoke(mind, item.hub, key)
                assert cancelled()
            return {"answer": "Answer within the seminar"}

    reader = Reader()
    with pytest.raises(DENIED):
        bridge.ask(item.hub, "claude", reader, "Which reports?")
    assert "seminar" in bridge.ask(item.hub, "codex", reader, "Which reports?")["answer"]
    reader.revoke = True
    with pytest.raises(DENIED):
        bridge.ask(item.hub, "codex", reader, "Which reports?")


def test_invalid_citation_never_publishes(trial):
    item = trial()

    class Invalid(Model):
        def structured(self, *args):
            result = super().structured(*args)
            result["links"][0]["grounds"] = []
            return result

    with pytest.raises(DENIED):
        publish(item, Invalid())
    assert bridge.view(item.hub, "codex") == {"status": "empty"}


def test_local_reader_cannot_bypass_projection(trial):
    from abigail.interactive import READER

    item = trial()
    ref = publish(item)
    tz, engine = item.hub.open()
    with pytest.raises((tz.Denied, tz.Unavailable)):
        engine.read(READER, tz.Ref(*ref))
    item.hub.pause(True)
    with pytest.raises(DENIED):
        item.context()
    mind, key, *_ = item.inputs[0]
    boundary.revoke(mind, item.hub, key)
    item.hub.pause(False)
    assert bridge.view(item.hub, "codex") == {"status": "reconsider"}
