"""Contract, lifecycle and failure checks against the pinned local suppliers."""

import json
import os
import runpy
from pathlib import Path

import pytest

from abigail import intent_governance as governance
from abigail import intent_store as ci
from abigail import intent_work as rem
from abigail.boundary import Unavailable
from abigail.interactive import READER, LocalMind

E = runpy.run_path(str(Path(__file__).parents[1] / "scripts/evaluate-m33.py"))


@pytest.fixture
def trial(tmp_path, monkeypatch):
    if not all(
        os.environ.get("ABIGAIL_M2_" + p + "_ROOT")
        for p in ("TIRZAH", "MAHALATH", "DEBORAH", "KETURAH", "MILCAH")
    ):
        pytest.skip("Provide the five pinned products.")
    monkeypatch.setenv("ABIGAIL_PARTICIPANT", "fixture")
    t = E["Trial"](tmp_path, "codex", E["cases"]()[1])
    t.load(0)
    return t


def item(key, kind="participant-intent", grounds=("s1",), term=""):
    grounds = list(grounds)
    return dict(
        key=key,
        kind=kind,
        label="Reading " + key,
        sense="Articulation of " + key,
        scope="Live takes",
        grounds=grounds,
        roles=ci.proposed_roles(grounds),
        term=term,
        uncertainty="Timing unresolved",
    )


def link(key, left, right, standing="inferred", predicate="corresponds", polarity="positive"):
    data = item(key)
    data.pop("kind")
    data = dict(
        data,
        left=left,
        right=right,
        predicate=predicate,
        standing=standing,
        polarity=polarity,
        from_role="reading",
        to_role="target",
    )
    data["roles"] = ci.proposed_roles(data["grounds"], standing)
    return data


def decision(nodes=(), links=(), disputes=()):
    return dict(
        decision="develop",
        public="The accounts suggest scoped interpretations",
        alternatives="Other explanations remain possible",
        nodes=list(nodes),
        links=list(links),
        disputes=list(disputes),
    )


def choose(*operations):
    return {"operations": list(operations), "public": "Examine what is warranted"}


class Model:
    name = {"provider": "codex", "requested": "fixture"}

    def __init__(self, *answers):
        self.answers = list(answers)
        self.inputs = []

    def structured(self, prompt, data, schema, stop):
        self.inputs.append(json.loads(json.dumps(data)))
        result = self.answers.pop(0)
        if callable(result):
            return result(stop)
        return result


def run(trial, proposal):
    job = trial.job("fixed", 0)
    return rem.run(trial.store, job, Model(proposal), idle=0)


def test_exact_objects_links_about_links_and_negative_meanings(trial):
    nodes = [
        item("intent", term="quiet"),
        item("aim", "organisation-intent", ["s2"]),
        item("applies", "relation-type"),
        item("intentional", "classification"),
        item("contextual", "classification"),
    ]
    links = [
        link("a", "intent", "aim", "negated", "applies", "negative"),
        link("b", "intent", "aim", "unsubstantiated", "causes", "open"),
        link("challenge", "a", "b", "competing"),
    ]
    outcome = run(trial, decision(nodes, links))
    fresh = ci.Store(LocalMind(trial.mind.home))
    row = fresh.inspect("a")
    assert row["meaning"]["sense"] == row["sense"] and row["polarity"] == "negative"
    assert row["authority"] == ci.AUTHORITY and row["standing"] == "negated"
    assert row["evidence"][0]["attribution"] == "Ada"
    assert row["incoming"] == ["challenge"] and "applies" in row["dependencies"]
    assert fresh.inspect("b")["standing"] == "unsubstantiated"
    job = outcome["publication"]["work"]
    assert rem.inspect(fresh, job)["state"]["status"] == "done"
    assert rem.run(fresh, job, Model(), idle=0)["status"] == "already published"
    assert fresh.inspect("intent")["term_definition"]["label"] == "quiet"
    with pytest.raises(Unavailable):
        fresh.inspect("missing")


def test_split_and_reversible_reconciliation_preserve_history(trial):
    store = trial.store
    run(trial, decision([item("mixed", "interpretation", ["s1", "s3"])]))
    first = store.inspect("mixed")
    governance.edit(store, "mixed", 1, "rename", "A wording change", label="Competing meanings")
    assert store.inspect("mixed")["meaning_ref"] == first["meaning_ref"]
    children = [
        dict(key=k, grounds=[h], label="Child " + k, sense="Separate reading " + k)
        for k, h in (("ada", "s1"), ("lea", "s3"))
    ]
    governance.edit(store, "mixed", 2, "split", "Different readings", children=children)
    assert store.inspect("mixed")["lifecycle"] == "split"
    assert store.inspect("mixed", 1)["label"] == first["label"]
    assert store.inspect("ada")["lineage"][0][2] == 2
    (alias,) = governance.edit(store, "ada", 1, "reconcile", "Related for this inquiry", other="lea")["items"]
    assert store.inspect(alias)["left"] == "ada"
    governance.edit(store, alias, 1, "withdraw", "Distinct application")
    assert store.inspect(alias)["lifecycle"] == "withdrawn"
    assert store.inspect(alias, 1)["lifecycle"] == "active"
    assert store.inspect("ada")["revision"] == 1


def test_semantic_reconsideration_and_old_revisions(trial):
    store = trial.store
    run(trial, decision([item("a", term="quiet"), item("b")], [link("c", "a", "b"), link("d", "b", "c")]))
    trial.load(1)
    assert store.inspect()["pending"] == ["a", "c", "d"]
    assert store.inspect("quiet", 1)["reference"][1] == store.inspect("quiet")["reference"][1]
    assert store.inspect("quiet")["refinement_evidence"][0]["key"] == "s5"
    assert store.inspect("quiet")["work"][0] == "work"
    assert store.inspect("b")["usage"] == "active"
    assert store.inspect("c")["usage"] == "reconsider"
    with pytest.raises(Unavailable):
        governance.edit(store, "a", 1, "rename", "Attempt to bypass stale semantics", label="Rename")


@pytest.mark.parametrize(
    "bad",
    [
        item("intent", grounds=["s4"]),
        item("goal", "desired-outcome", ["s4"]),
        item("rule", "requirement", ["s4"]),
        item("goal", grounds=[]),
        item("goal", grounds=["s99"]),
        item("goal", term="absent"),
    ],
)
def test_reject_insufficient_inputs_before_publication(trial, bad):
    with pytest.raises(ValueError):
        run(trial, decision([bad]))
    assert not trial.store.inspect()["items"]


def test_no_change_and_deferral_are_not_failure(trial):
    for i, operation in enumerate(("defer", "question", "no_change"), 1):
        job = rem.stage(trial.store, "hybrid", "s1", f"Consider {i}")
        result = rem.run(trial.store, job, Model(choose("evidence"), choose(operation)), idle=0)
        assert result["status"] == operation and not result["publication"]["items"]
        assert rem.inspect(trial.store, job)["state"]["status"] == "done"
    assert not trial.store.inspect()["items"]


def test_foreground_yield_reopens_latest_claim_without_repeating_selection(trial):
    def interrupt(stop):
        trial.mind.pause(True)
        assert stop()
        raise InterruptedError

    job = trial.job("hybrid", 0)
    model = Model(choose("evidence"), interrupt)
    result = rem.run(trial.store, job, model, idle=0)
    assert result["status"] == "yielded"
    trial.mind.pause(False)
    assert rem.inspect(trial.store, job)["state"]["status"] == "claimed"
    again = Model(choose("develop"), decision([item("i")]))
    assert rem.run(ci.Store(trial.mind), job, again, idle=0)["status"] == "develop"
    assert "evidence" in again.inputs[0]["views"] and len(again.inputs) == 2
    assert rem.inspect(trial.store, job)["state"]["attempt"] == 2


def test_closed_on_stale_revoked_and_mismatched_routes(trial):
    job = trial.job("hybrid", 0)
    model = Model()
    model.name = {"provider": "claude"}
    with pytest.raises(Unavailable):
        rem.run(trial.store, job, model, idle=0)
    trial.load(1)
    with pytest.raises(ValueError):
        rem.run(trial.store, job, Model(), idle=0)
    trial.store.revoke()
    for read in (
        lambda: trial.store.inspect(),
        lambda: trial.store.inspect("s1"),
        lambda: rem.inspect(trial.store, job),
    ):
        with pytest.raises(Unavailable):
            read()


def test_revocation_mid_call(trial):
    def revoke(stop):
        trial.store.revoke()
        assert stop()
        return choose("develop")

    job = trial.job("directed", 0)
    with pytest.raises((Unavailable, InterruptedError)):
        rem.run(trial.store, job, Model(revoke), idle=0)
    assert not trial.store.latest("published-" + job)


def test_semantic_access_and_direct_reader_fail_closed(trial):
    run(trial, decision([item("i", term="quiet")]))
    store = trial.store
    with pytest.raises(ValueError):
        store.engine.read(READER, store.latest(ci.INDEX))
    with store.edit() as change:
        change.grant(ci.READER_CI, ci.LEX, set())
    with pytest.raises(ValueError):
        store.inspect("i")


def test_canonical_layers_are_pinned_and_read_only(trial):
    if not os.environ.get("ABIGAIL_M2_SCL_ROOT"):
        pytest.skip("Provide the reviewed SCL checkout")
    root = Path(os.environ["ABIGAIL_M2_SCL_ROOT"])
    revision = "ea35d4086e97303e862e32cfa5b1794f2d4f06d00a397bfaa10bf7828de2449c"
    store = trial.store
    governance.attach(store, "meta", root, "metamodel", "Intent", revision)
    governance.attach(store, "product", root, "product", "intent-govern-framework", revision)
    with pytest.raises(Unavailable):
        governance.attach(store, "forged", root, "product", "intent-govern-framework", "stale")
    run(
        trial,
        decision(
            [item("i")], [link("x", "i", "meta", "possible"), link("y", "product", "i", "unsubstantiated")]
        ),
    )
    assert store.inspect("x")["correspondence"]["right"]["layer"] == "metamodel"
    assert store.inspect("y")["correspondence"]["left"]["layer"] == "product"
    assert store.inspect("y")["layer"] == "cognitive"
    assert governance.service(root).execute("get_context")["model_revision"] == revision


def test_directed_can_attempt_premature_development_hybrid_withholds(trial):
    for mode in ("directed", "hybrid"):
        job = trial.job(mode, 0)
        trace = {}
        with pytest.raises(ValueError):
            rem.run(trial.store, job, Model(choose("develop")), trace=trace, idle=0)
        assert ("develop" in trace["offers"][0]) == (mode == "directed")
        assert not trial.store.inspect()["items"]


def test_stage_no_recursion_and_bounded_recovery(trial):
    store = trial.store
    job = trial.job("fixed", 0)

    def offline(stop):
        raise OSError("provider offline")

    for _ in range(3):
        assert rem.run(store, job, Model(offline), idle=0)["status"] == "provider-unavailable"
    assert rem.run(store, job, Model(), idle=0)["status"] == "budget-exhausted"
    assert trial.job("fixed", 0) == job
    assert rem.inspect(store, job)["state"]["attempt"] == 3


def test_multiple_classifications_and_evolvable_type(trial):
    nodes = [
        item("serves", "relation-type"),
        item("semantic", "classification"),
        item("intentional", "classification"),
        item("draft", "metamodel-question"),
    ]
    links = [
        link("membership", "serves", "semantic", predicate="classified-by"),
        link("other", "serves", "intentional", predicate="also-classified-by"),
        link("peer", "semantic", "intentional", "possible", "overlap", "open"),
    ]
    run(trial, decision(nodes, links))
    assert set(trial.store.inspect("serves")["incoming"]) == {"membership", "other"}
    assert trial.store.inspect("draft")["authority"] == ci.AUTHORITY
    governance.edit(trial.store, "serves", 1, "rename", "Clarified preferred wording", label="Contributes to")
    assert trial.store.inspect("serves")["meaning"] == trial.store.inspect("serves", 1)["meaning"]
    assert trial.store.inspect()["pending"] == ["membership", "other"]


def test_inspect_meaning_and_subsequent_question(trial):
    run(trial, decision([item("a", term="quiet")]))
    row = trial.store.inspect("a")
    assert trial.store.inspect(row["meaning_ref"][1], 1)["users"] == ["a"]
    answer = Model({"views": ["semantics", "prior"]}, {"answer": "A reported purpose with unclear timing."})
    result = rem.ask(ci.Store(trial.mind), answer, "Whose aim is this?")
    assert "quote" not in json.dumps(answer.inputs[0])
    assert set(answer.inputs[1]["views"]) == set(result["selected"]) == {"semantics", "prior"}
    trial.load(1)
    with pytest.raises(Unavailable):
        rem.ask(trial.store, Model(), "Reuse stale conclusions?")


def test_semantic_reconsideration_trigger_and_cli(trial):
    run(trial, decision([item("a", term="quiet")]))
    trial.load(1)
    job = rem.stage(trial.store, "hybrid", "a", "Check changed articulation")
    work = rem.inspect(trial.store, job)
    assert work["state"]["trigger"] == trial.store.inspect()["items"]["a"]["entity"]
    cmd = E["BASE"]["command"]
    assert cmd(trial.mind, "ci-inspect", "a")["usage"] == "reconsider"
    assert cmd(trial.mind, "ci-work", job)["state"]["status"] == "pending"
    assert cmd(trial.mind, "ci-revoke")["status"] == "revoked"
    assert cmd(trial.mind, "ci-inspect", "a") == {"status": "unavailable"}


def test_interruption_after_deborah_completion_defers_graph_until_resume(trial, monkeypatch):
    original = rem.publish

    def interrupt(*args, **kwargs):
        raise InterruptedError()

    monkeypatch.setattr(rem, "publish", interrupt)
    job = trial.job("fixed", 0)
    with pytest.raises(InterruptedError):
        rem.run(trial.store, job, Model(decision([item("i")])), idle=0)
    assert rem.inspect(trial.store, job)["state"]["status"] == "done"
    assert not trial.store.inspect()["items"]
    monkeypatch.setattr(rem, "publish", original)
    assert rem.run(ci.Store(trial.mind), job, Model(), idle=0)["publication"]["items"] == ["i"]


def test_named_roles_change_only_by_pinned_revision(trial):
    store = trial.store
    store.define("bar", "no", "Exclusion within a named scope", ["modal", "negative"], "s1", 0)
    run(trial, decision([item("a"), item("b")], [link("x", "a", "b")]))
    governance.bind(store, "x", 1, "bar", 1, "modality", "Scope of exclusion")
    store.define("bar", "no", "Excludes audible alerts only", ["modal", "negative"], "s1", 1)
    assert store.inspect()["pending"] == ["x"]
    with pytest.raises(Unavailable):
        governance.bind(store, "x", 2, "bar", 1, "modality", "Use stale definition")
    governance.bind(store, "x", 2, "bar", 2, "modality", "Review of revised modality")
    assert not store.inspect()["pending"]
    assert store.inspect("x", 2)["articulations"]["modality"]["reference"][2] == 1
    assert store.inspect("x")["articulations"]["modality"]["reference"][2] == 2
    governance.edit(store, "a", 1, "withdraw", "Invalid reading")
    assert store.inspect()["pending"] == ["x"]
    with pytest.raises(Unavailable):
        governance.bind(store, "x", 3, "bar", 2, "modality", "Should not restore a stale relationship")
    governance.edit(store, "x", 3, "withdraw", "Withdraw dependent reading")
    assert not store.inspect()["pending"]
