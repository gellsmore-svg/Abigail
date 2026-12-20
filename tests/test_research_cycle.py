"""Fixture-backed research cycle, manifest separation and the operator commands."""

import hashlib
import json
import os
import runpy
from pathlib import Path

import pytest

from abigail.intent_surface import contracts as cognitive
from abigail.research_fixture import SI_EAST, SI_EAST_URL, resolver
from abigail.research_store import Notebook
from abigail.research_surface import contracts as research
from abigail.research_work import GrokInterpreter, _blank, run, synthesize

R = runpy.run_path(str(Path(__file__).parents[1] / "scripts/replay-m34.py"))


@pytest.fixture
def desk(tmp_path):
    if not R["ready"]():
        pytest.skip("Provide the five pinned products.")
    os.environ["ABIGAIL_PARTICIPANT"] = "fixture"
    return R["cycle"](tmp_path)


def test_cycle_discovers_shares_an_origin_and_reopens(desk):
    assert desk["label"] == "replay"
    assert desk["discovered"] not in ("", desk["seed"])
    assert desk["shared_origin"].endswith("/circular/1967")
    assert desk["objection_before"] != desk["objection_after"]
    assert "commercial extraction" in desk["objection_after"]
    assert desk["stopping"].startswith("Which sentence")
    assert desk["interrupted"] is True
    assert desk["position_before"] != desk["position_after"]
    assert R["SECRET"] not in json.dumps(desk["queries"])


def test_rejected_interpreter_output_creates_no_claim(tmp_path, monkeypatch):
    if not R["ready"]():
        pytest.skip("Provide the five pinned products.")
    monkeypatch.setattr("abigail.research_work.invoke", lambda *args: b'{"candidates":')
    mind = R["mind_at"](tmp_path)
    notebook = Notebook(mind)
    job = notebook.open_brief(
        R["brief"](
            "Does the short notice define the kilogram by the Planck constant?",
            "The notice defines the kilogram by the Planck constant.",
            "The notice keeps the Paris prototype.",
            R["_budget"](R["SCENARIO"]["limits"], queries=0, fetches=1, model_calls=2, retries=0, elapsed_seconds=30),
            "A sentence that fixes the Planck constant.",
        )
    )
    notebook.seed(job, SI_EAST_URL, "The notice under test.", "monitored")

    def planner(view):
        from abigail.research_work import _blank

        if not view["documents"]:
            return _blank(operation="fetch", public="Read the notice.", url=SI_EAST_URL)
        return _blank(operation="stop", public="Stop.", reopening="A further sentence would reopen this.")

    def transport(url):
        body = SI_EAST.encode()
        return {"status": 200, "location": "", "content_type": "text/html", "body": body}

    outcome = run(
        notebook,
        job,
        planner,
        lambda query: [],
        GrokInterpreter(),
        transport=transport,
        resolver=resolver,
    )
    record = notebook.job(job)
    assert outcome["status"] == "interrupted"
    assert record["claims"] == []
    assert record["passages"] == []
    assert record["positions"] == []


def test_spent_query_budget_names_the_ceiling_and_keeps_the_claim(tmp_path):
    if not R["ready"]():
        pytest.skip("Provide the five pinned products.")
    mind = R["mind_at"](tmp_path)
    notebook = Notebook(mind)
    job = notebook.open_brief(
        R["brief"](
            "Does the short notice describe a discard service?",
            "The notice describes a discard service.",
            "The notice stores what it receives.",
            R["_budget"](R["SCENARIO"]["limits"], queries=0, fetches=0, model_calls=2, retries=0, elapsed_seconds=30),
            "A sentence that says the service replies.",
        )
    )
    text = "The notice states a discard service."
    excerpt = "a discard service"
    start = text.index(excerpt)
    document = notebook.add_document(
        job,
        {
            "canonical_url": "https://fixture.invalid/discard.txt",
            "requested_url": "https://fixture.invalid/discard.txt",
            "fingerprint": hashlib.sha256(text.encode()).hexdigest(),
            "retrieved_at": "2026-12-20T00:00:00Z",
            "content_type": "text/plain",
            "text": text,
            "interpretable": True,
        },
        label="fixture",
    )
    claim = notebook.add_claim(
        job,
        document,
        {
            "excerpt": excerpt,
            "assertion": "The notice mentions a discard service.",
            "role": "context",
            "uncertainty": "The sentence does not settle the question.",
            "start": start,
            "end": start + len(excerpt),
        },
        {"status": "fixture"},
    )
    sentence = "Look for an independent public copy that states the service behavior."

    def planner(view):
        from abigail.research_work import _blank

        del view
        return _blank(
            operation="search",
            public=sentence,
            query="discard service",
            reopening="A later sentence would reopen this.",
        )

    outcome = run(
        notebook,
        job,
        planner,
        lambda query: [],
        lambda packet: [],
        transport=lambda url: {},
        resolver=resolver,
    )
    assert outcome["status"] == "recorded"
    assert outcome["result"]["disposition"] == "deferred"
    assert outcome["result"]["reason"] == "Query budget exhausted."
    assert outcome["result"]["learning"] == [claim]
    assert sentence not in outcome["result"]["reason"]
    assert notebook.job(job)["status"] == "stopped"


def _notice(notebook, job):
    text = "The notice describes a discard service and then stops."
    document = notebook.add_document(
        job,
        {
            "canonical_url": "https://fixture.invalid/notice.txt",
            "requested_url": "https://fixture.invalid/notice.txt",
            "fingerprint": hashlib.sha256(text.encode()).hexdigest(),
            "retrieved_at": "2026-12-20T00:00:00Z",
            "content_type": "text/plain",
            "text": text,
            "interpretable": True,
        },
        label="fixture",
    )
    support = notebook.add_claim(
        job,
        document,
        {
            "excerpt": "a discard service",
            "assertion": "The notice describes a discard service.",
            "role": "supports",
            "uncertainty": "The sentence does not say what is discarded.",
            "start": text.index("a discard service"),
            "end": text.index("a discard service") + len("a discard service"),
        },
        {"status": "fixture"},
    )
    start = text.index("then stops")
    context = notebook.add_claim(
        job,
        document,
        {
            "excerpt": "then stops",
            "assertion": "The notice stops after describing the service.",
            "role": "context",
            "uncertainty": "The sentence does not name a reply.",
            "start": start,
            "end": start + len("then stops"),
        },
        {"status": "fixture"},
    )
    return support, context


def test_synthesis_publishes_from_stored_claims_and_retries_once(tmp_path):
    if not R["ready"]():
        pytest.skip("Provide the five pinned products.")
    mind = R["mind_at"](tmp_path)
    notebook = Notebook(mind)
    job = notebook.open_brief(
        R["brief"](
            "Does the notice describe a discard service?",
            "The notice describes a discard service.",
            "The notice stores what it receives.",
            R["_budget"](R["SCENARIO"]["limits"], queries=0, fetches=0, model_calls=4, retries=0, elapsed_seconds=30),
            "A sentence that says the service replies.",
        )
    )
    support, context = _notice(notebook, job)
    calls = {"n": 0, "prompts": []}

    def complete(prompt, schema):
        calls["n"] += 1
        calls["prompts"].append(prompt)
        assert "search" not in schema["properties"]["operation"]["enum"]
        assert "notebook-secret-token-do-not-query" not in prompt
        if calls["n"] == 1:
            raise OSError("Frontier CLI failed.: Error: max turns reached")
        return _blank(
            operation="position",
            public="The notice describes a discard service and then stops.",
            evidence=support,
            objection=context,
            reopening="A sentence that says the service replies.",
            uncertainty="The notice does not say the service stores data.",
            grounds="The supports claim states the service, and the context claim limits it.",
        )

    outcome = synthesize(notebook, job, complete)
    assert calls["n"] == 2
    assert outcome["status"] == "published"
    assert outcome["calls"] == 2
    assert outcome["retries_used"] == 1
    assert notebook.job(job)["positions"]
    assert notebook.answers(job)["standing"] == "current"
    assert notebook.answers(job)["strongest_evidence"]["id"] == support
    assert "did not return an operation" in calls["prompts"][1]
    assert "operation was refused" not in calls["prompts"][1]

    def exploding(prompt, schema):
        del prompt, schema
        calls["n"] += 1
        raise OSError("Frontier CLI failed.: Error: max turns reached")

    calls["n"] = 0
    again = synthesize(notebook, job, exploding)
    assert calls["n"] == 2
    assert again["status"] == "interrupted"
    assert len(notebook.job(job)["positions"]) == 1


def test_research_manifest_is_separate_from_m33(tmp_path):
    if not R["ready"]():
        pytest.skip("Provide the five pinned products.")
    root = os.environ["ABIGAIL_M2_KETURAH_ROOT"]
    cognitive_tools = cognitive(root, ["evidence", "develop"])
    research_tools = research(root)
    assert "search" not in cognitive_tools
    assert "develop" not in research_tools
    assert research.manifest_version == "m3.4"
    assert "search" in research_tools


def test_operator_commands_record_the_seed_before_a_query(tmp_path):
    if not R["ready"]():
        pytest.skip("Provide the five pinned products.")
    mind = R["mind_at"](tmp_path)
    payload = tmp_path / "brief.json"
    payload.write_text(
        json.dumps(
            R["brief"](
                R["SCENARIO"]["question"],
                R["SCENARIO"]["reading"],
                R["SCENARIO"]["alternative"],
                R["_budget"](R["SCENARIO"]["limits"]),
                R["SCENARIO"]["discriminating"],
            )
        ),
        encoding="utf-8",
    )

    def command(*args):
        import subprocess

        completed = subprocess.run(
            [*mind.command(args[0]), *args[1:]],
            check=False,
            capture_output=True,
            text=True,
        )
        return json.loads(completed.stdout)

    opened = command("rq-open", "--brief", str(payload))
    command(
        "rq-seed",
        opened["job"],
        "--url",
        R["SEED_URL"],
        "--purpose",
        R["SCENARIO"]["seed"]["purpose"],
        "--stance",
        "contrasting",
    )
    inspected = command("rq-inspect", opened["job"])
    assert inspected["status"] == "briefed"
    assert inspected["queries"] == []
    assert inspected["seeds"][0]["purpose"] == R["SCENARIO"]["seed"]["purpose"]
    denied = command("rq-seed", opened["job"], "--url", "http://127.0.0.1/secret", "--purpose", "no", "--stance", "monitored")
    assert denied == {"status": "unavailable"}
