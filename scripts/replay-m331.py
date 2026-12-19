"""Replay one source correction through the same Cognitive IOMR notebook.

The scripted decisions are the deterministic route. They are not gold wording for a
frontier model. Live routes, when run, use the question in the precommitted scenario
and may revise, defer or leave the graph unchanged.
"""

import json
import os
import runpy
import tempfile
from pathlib import Path

from abigail import intent_governance as governance
from abigail import intent_store as ci
from abigail import intent_surface
from abigail import intent_work as rem
from abigail import retention
from abigail.boundary import Unavailable
from abigail.interactive import LocalMind

HERE = Path(__file__).resolve()
ROOT = HERE.parents[1]
M30 = runpy.run_path(str(HERE.with_name("evaluate-m30.py")))
SCENARIO = json.loads((ROOT / "evidence/2026-12-19-m331/scenarios.json").read_text())
PURPOSE = SCENARIO["purpose"]
QUESTION = SCENARIO["question"]
REOPEN = SCENARIO["reopen"]
ADA = SCENARIO["sources"][0][2]
REVISED = SCENARIO["correction"]["text"]


def ready():
    return all(
        os.environ.get("ABIGAIL_M2_" + name + "_ROOT")
        for name in ("TIRZAH", "KETURAH", "MAHALATH", "MILCAH", "DEBORAH")
    )


class Model:
    name = {"provider": "codex", "requested": "replay-m331"}

    def __init__(self, *answers):
        self.answers = list(answers)
        self.inputs = []

    def structured(self, prompt, data, schema, stop):
        self.inputs.append(json.loads(json.dumps(data)))
        result = self.answers.pop(0)
        if callable(result):
            return result(stop)
        return result


def _text(key, kind, grounds, roles, **extra):
    row = {
        "key": key,
        "label": extra.pop("label"),
        "sense": extra.pop("sense"),
        "scope": "Night duty",
        "uncertainty": extra.pop("uncertainty", "Who decides a live take remains open"),
        "grounds": grounds,
        "roles": [{"key": handle, "role": role} for handle, role in roles],
        "term": "",
    }
    row.update(extra)
    if kind:
        row["kind"] = kind
    return row


def initial_decision():
    silence = _text(
        "silence",
        "constraint",
        ["s1"],
        [("s1", "supports")],
        label="Night silence",
        sense="Ada requires silence on night duty so recordings stay clean.",
    )
    audible = _text(
        "audible",
        "requirement",
        ["s2"],
        [("s2", "supports")],
        label="Audible calls",
        sense="Bo requires urgent calls to stay audible throughout the shift.",
    )
    stores = _text(
        "stores",
        "observed-result",
        ["s4"],
        [("s4", "supports")],
        label="Stores count",
        sense="Pat observed twelve items in stores at eighteen hundred.",
        uncertainty="Unrelated to the duty dispute",
    )
    handover = _text(
        "handover",
        "activity",
        ["s3"],
        [("s3", "context")],
        label="Handover note",
        sense="Lea reports that the handover note uses quiet without defining it.",
        uncertainty="The word supplies scope and does not settle the duty",
    )
    during = _text(
        "during",
        None,
        ["s2"],
        [("s2", "supports")],
        label="Live-take exception",
        sense="An urgent call during a live take is not required to stay silent.",
        left="silence",
        right="audible",
        predicate="qualifies",
        from_role="duty",
        to_role="exception",
        standing="negated",
        polarity="negative",
    )
    duty = _text(
        "duty",
        None,
        ["s1", "s2", "s3"],
        [("s1", "supports"), ("s2", "undermines"), ("s3", "context")],
        label="Duty conflict",
        sense="Ada's silence and Bo's audible-call requirement are in live conflict.",
        left="silence",
        right="audible",
        distinguish="Who decides a live take, and whether an urgent call during a take stays audible.",
        reopen=REOPEN,
        state="open",
    )
    return {
        "decision": "develop",
        "public": "Ada and Bo report conflicting duties. The stores count stays separate.",
        "alternatives": "The revision may narrow silence without deciding a live take.",
        "nodes": [silence, audible, stores, handover],
        "links": [during],
        "disputes": [duty],
    }


def reconsideration():
    silence = _text(
        "silence",
        "constraint",
        ["s1"],
        [("s1", "supports")],
        label="Night silence",
        sense="Ada's revision limits silence to live takes.",
    )
    duty = _text(
        "duty",
        None,
        ["s1", "s2", "s3"],
        [("s1", "supports"), ("s2", "undermines"), ("s3", "context")],
        label="Duty conflict",
        sense="Ada's revision limits silence to live takes and leaves the dispute open.",
        left="silence",
        right="audible",
        distinguish="Who decides a live take, and whether an urgent call during a take stays audible.",
        reopen=REOPEN,
        state="open",
    )
    return {
        "decision": "develop",
        "public": "The revised duty text does not settle who decides a live take.",
        "alternatives": "A studio lead could still state that live takes are exempt.",
        "nodes": [silence],
        "links": [],
        "disputes": [duty],
    }


def correct(mind, person, text, key):
    os.environ["ABIGAIL_PARTICIPANT"] = person
    event = {"session_id": person, "turn_id": text[:30], "prompt": text}
    handle = retention.observe(mind, {**event, "hook_event_name": "UserPromptSubmit"})
    outcome = retention.retain(
        mind,
        text,
        "experience",
        "speaker",
        {"consequentiality": "Determines release readiness."},
        turn=handle,
        quote=text,
        supersedes=key,
    )
    retention.observe(mind, {**event, "hook_event_name": "Stop"})
    return outcome


def build(home, provider="codex"):
    mind = LocalMind(Path(home) / "mind")
    M30["initialise"](mind)
    store = ci.Store(mind)
    handles = []
    keys = {}
    for index, (person, facet, _text) in enumerate(SCENARIO["sources"], 1):
        key = M30["BASE"]["record"](mind, person, _text)
        handles.append((key, 1, facet))
        keys[f"s{index}"] = key
    policy = store.configure(provider, PURPOSE, handles, 0)
    return {"mind": mind, "store": store, "keys": keys, "policy": policy}


def publish_initial(desk):
    store = desk["store"]
    job = rem.stage(
        store,
        "fixed",
        "s1",
        "Model the night-duty constraint and keep the stores count separate.",
    )
    outcome = rem.run(store, job, Model(initial_decision()), idle=0)
    desk["initial_job"] = job
    desk["initial"] = outcome
    return desk


def _fail(store, job, model):
    try:
        rem.run(store, job, model, idle=0)
    except (Unavailable, ValueError, OSError, InterruptedError) as error:
        assert not rem.inspect(store, job)["publication"]
        return type(error).__name__
    raise AssertionError("pinned job published")


def cycle(home):
    """One notebook: model, supersede, withhold, reauthorise, reconsider."""
    desk = publish_initial(build(home))
    mind, store, keys = desk["mind"], desk["store"], desk["keys"]
    command = M30["command"]
    during = store.inspect("during")
    duty = store.inspect("duty")
    handover = store.inspect("handover")
    assert during["polarity"] == "negative" and during["evidence"][0]["role"] == "supports"
    assert {entry["role"] for entry in duty["roles"]} == {"supports", "undermines", "context"}
    assert duty["context_retained"] == ["s3"] and duty["milcah_examined"] == ["s1", "s2"]
    assert handover["scrutiny"]["status"] == "no bearing claimed" and handover["milcah_examined"] == []
    assert store.inspect("audible")["evidence"][0]["role"] == "supports"
    assert duty["evidence"][1]["role"] == "undermines"
    assert "supports" not in intent_surface.contracts(
        store.keturah, store.model_views(store.access(), store.read(ci.INDEX), {}, include_pending=True)
    )
    pinned = rem.stage(store, "fixed", "s4", "Leave the stores count unchanged.")
    stores_revision = store.inspect("stores")["revision"]
    outcome = correct(mind, "Ada", REVISED, keys["s1"])
    assert outcome["status"] == "corrected" and outcome["reference"][2] == 2
    before = command(mind, "ci-inspect")
    assert before["sources"]["s1"] == "superseded"
    assert {"silence", "duty", "during"} <= set(before["withheld"])
    assert "stores" not in before["withheld"] and "handover" not in before["withheld"]
    assert ADA not in json.dumps(command(mind, "ci-inspect", "s1"))
    follow = Model(
        {"views": ["evidence", "prior"]},
        {"answer": "The stores count remains a separate observation."},
    )
    rem.ask(store, follow, "What can still be inspected?")
    seen = json.dumps(follow.inputs)
    assert ADA not in seen and REVISED not in seen and "twelve" in seen
    assert "stores" in follow.inputs[0]["items"] and "silence" not in follow.inputs[0]["items"]
    try:
        store.configure("codex", PURPOSE, [(keys["s1"], 2, "declaration")], before["revision"])
    except Unavailable:
        grant_rejected = True
    else:
        grant_rejected = False
    denied = command(
        mind,
        "ci-reauthorise",
        "s1",
        "--revision",
        str(before["revision"]),
        "--from-revision",
        "1",
        "--to-revision",
        "2",
        "--purpose",
        "A different purpose",
        "--provider",
        "codex",
    )
    blocked = _fail(store, pinned, Model(reconsideration()))
    command(
        mind,
        "ci-reauthorise",
        "s1",
        "--revision",
        str(before["revision"]),
        "--from-revision",
        "1",
        "--to-revision",
        "2",
        "--purpose",
        PURPOSE,
        "--provider",
        "codex",
    )
    current = store.read(ci.POLICY)
    previous = store.read(ci.POLICY, 1)
    after = command(mind, "ci-inspect")
    assert previous["inputs"]["s1"]["ref"][2] == 1 and previous["enabled"]
    assert current["inputs"]["s1"]["ref"][2] == 2
    assert current["history"][-1]["event"] == "source-reauthorised"
    assert after["sources"]["s1"] == "current"
    assert "silence" in after["pending"] and "duty" in after["pending"]
    assert store.inspect("silence")["usage"] == "reconsider"
    assert store.inspect("stores")["usage"] == "active"
    assert store.inspect("stores")["revision"] == stores_revision
    still_blocked = _fail(store, pinned, Model(reconsideration()))
    opened = rem.stage(store, "fixed", "s4", QUESTION, "duty")
    published = rem.run(store, opened, Model(reconsideration()), idle=0)
    final_duty = store.inspect("duty")
    final_stores = store.inspect("stores")
    assert published["status"] == "develop"
    assert final_duty["state"] == "open" and final_duty["reopen"] == REOPEN
    assert final_duty["evidence"][1]["role"] == "undermines"
    assert final_duty["context_retained"] == ["s3"]
    assert final_stores["revision"] == stores_revision
    assert final_stores["sense"] == store.inspect("stores", stores_revision)["sense"]
    assert ci.CHECK_LIMITS in final_duty["check_limits"]
    return {
        "grant_rejected": grant_rejected,
        "denied": denied["status"],
        "blocked_before": blocked,
        "blocked_after": still_blocked,
        "withheld": before["withheld"],
        "pending": after["pending"],
        "stores_revision": final_stores["revision"],
        "duty_revision": final_duty["revision"],
        "duty_state": final_duty["state"],
        "history": current["history"][-1]["event"],
        "examined": final_duty["milcah_examined"],
        "context": final_duty["context_retained"],
    }


def main():
    if not ready():
        raise SystemExit("Provide the five pinned products.")
    with tempfile.TemporaryDirectory() as directory:
        print(json.dumps(cycle(Path(directory)), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
