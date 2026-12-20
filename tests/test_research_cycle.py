"""Fixture-backed research cycle, manifest separation and the operator commands."""

import hashlib
import json
import os
import runpy
import subprocess
from pathlib import Path

import pytest

from abigail.intent_surface import contracts as cognitive
from abigail.research_fixture import SI_EAST, SI_EAST_URL, resolver
from abigail.research_store import BEYOND_PREMISE, Notebook
from abigail.research_surface import contracts as research
from abigail.research_work import (
    PUBLIC_BUDGET,
    PUBLIC_PROVIDER,
    GrokInterpreter,
    _blank,
    grok_command,
    reconsider_pending,
    run,
    synthesis_schema,
    synthesize,
)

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
    return document, support, context


def _page(notebook, job, url, text, excerpt, assertion, role="supports", cites=None):
    fetched = {
        "canonical_url": url,
        "requested_url": url,
        "fingerprint": hashlib.sha256(text.encode()).hexdigest(),
        "retrieved_at": "2026-12-20T00:00:00Z",
        "content_type": "text/plain",
        "text": text,
        "interpretable": True,
    }
    if cites:
        fetched["cites"] = cites
    document = notebook.add_document(job, fetched, label="fixture")
    start = text.index(excerpt)
    claim = notebook.add_claim(
        job,
        document,
        {
            "excerpt": excerpt,
            "assertion": assertion,
            "role": role,
            "uncertainty": "The excerpt is one passage.",
            "start": start,
            "end": start + len(excerpt),
        },
        {"status": "fixture"},
    )
    return document, claim


def _cli_json(mind, *args):
    completed = subprocess.run(
        [*mind.command(args[0]), *map(str, args[1:])],
        check=True,
        capture_output=True,
        text=True,
    )
    return json.loads(completed.stdout)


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
    document, support, context = _notice(notebook, job)
    calls = {"n": 0, "prompts": []}

    def complete(prompt, schema):
        calls["n"] += 1
        calls["prompts"].append(prompt)
        assert schema["properties"]["operation"]["enum"] == ["position", "ask", "stop"]
        assert "search" not in schema["properties"]["operation"]["enum"]
        assert schema["properties"]["applicability"]["enum"] == ["named-document", "beyond-document", "unspecified"]
        assert "notebook-secret-token-do-not-query" not in prompt
        if calls["n"] == 1:
            raise OSError("Frontier CLI failed.: Error: max turns reached")
        return _blank(
            operation="position",
            applicability="named-document",
            document=document,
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


def test_document_reading_broader_claim_and_persisted_stop(tmp_path):
    if not R["ready"]():
        pytest.skip("Provide the five pinned products.")
    mind = R["mind_at"](tmp_path)
    notebook = Notebook(mind)
    reading = notebook.open_brief(
        R["brief"](
            "Does the notice describe a discard service?",
            "The notice describes a discard service.",
            "The notice stores what it receives.",
            R["_budget"](R["SCENARIO"]["limits"], queries=0, fetches=0, model_calls=4, retries=0, elapsed_seconds=30),
            "A sentence that says the service replies.",
        )
    )
    document, support, _context = _notice(notebook, reading)
    annex_text = "The annex gives the publication date."
    annex = notebook.add_document(
        reading,
        {
            "canonical_url": "https://fixture.invalid/annex.txt",
            "requested_url": "https://fixture.invalid/annex.txt",
            "fingerprint": hashlib.sha256(annex_text.encode()).hexdigest(),
            "retrieved_at": "2026-12-20T00:00:00Z",
            "content_type": "text/plain",
            "text": annex_text,
            "interpretable": True,
        },
        label="fixture",
    )
    annex_claim = notebook.add_claim(
        reading,
        annex,
        {
            "excerpt": "publication date",
            "assertion": "The annex gives the publication date.",
            "role": "context",
            "uncertainty": "The date is not the service behaviour.",
            "start": annex_text.index("publication date"),
            "end": annex_text.index("publication date") + len("publication date"),
        },
        {"status": "fixture"},
    )
    schema = synthesis_schema()
    assert schema["additionalProperties"] is False
    assert schema["properties"]["operation"]["enum"] == ["position", "ask", "stop"]
    assert "search" not in schema["properties"]["operation"]["enum"]
    assert "fetch" not in schema["properties"]["operation"]["enum"]
    for field in ("applicability", "document", "limit", "corroboration"):
        assert field in schema["required"]
    command = grok_command(str(tmp_path), schema, search=False)
    outgoing = json.loads(command[command.index("--json-schema") + 1])
    assert outgoing["properties"]["operation"]["enum"] == ["position", "ask", "stop"]
    assert "search" not in outgoing["properties"]["operation"]["enum"]
    assert "fetch" not in outgoing["properties"]["operation"]["enum"]
    assert command[command.index("--max-turns") + 1] == "2"
    assert command[command.index("--tools") + 1] == ""
    assert "--disable-web-search" in command
    assert "shell" not in command and "browser" not in command

    def publish(prompt, received):
        assert received == schema
        assert "RFC 863" not in prompt.split("{", 1)[0]
        return _blank(
            operation="position",
            applicability="named-document",
            document=document,
            public="The notice describes a discard service.",
            evidence=support,
            limit="The reviewed material identifies no opposing evidence.",
            reopening="A sentence that says the service replies.",
            uncertainty="The notice does not describe a second document.",
            grounds="The supports claim is a passage of the named notice.",
        )

    published = synthesize(notebook, reading, publish, retries=0)
    assert published["status"] == "published"
    current = Notebook(mind).answers(reading)
    assert current["standing"] == "current"
    assert current["applicability"] == "named-document"
    assert current["document"] == document
    assert current["strongest_evidence"]["id"] == support
    assert current["strongest_objection"] is None
    assert current["limit"] == "The reviewed material identifies no opposing evidence."
    assert current["scope"] == notebook.public_brief(reading)["scope"]
    reread = _cli_json(mind, "rq-answer", reading)
    assert reread["standing"] == "current"
    assert reread["strongest_evidence"]["id"] == support
    assert reread["strongest_objection"] is None

    broader = notebook.open_brief(
        R["brief"](
            "Does every network drop the received payload?",
            "Every network drops the received payload.",
            "The notice only describes itself.",
            R["_budget"](R["SCENARIO"]["limits"], queries=0, fetches=0, model_calls=4, retries=0, elapsed_seconds=30),
            "A passage about a network other than the notice.",
            purpose="Separate a document reading from a broader claim.",
            scope="Whether the notice's sentence establishes a claim beyond that notice.",
        )
    )
    second_document, second_support, _second_context = _notice(notebook, broader)
    copy_text = "The other rendering describes a discard service and then stops."
    copy_document, copy_support = _page(
        notebook,
        broader,
        "https://fixture.invalid/notice-copy.txt",
        copy_text,
        "a discard service",
        "The other rendering describes a discard service.",
    )
    left = notebook.document(second_document)
    right = notebook.document(copy_document)
    assert left["independence"] == "unresolved" and right["independence"] == "unresolved"
    assert left["origin_url"] != right["origin_url"]
    assert notebook._distinct_origins(second_document, copy_document) is False
    calls = {"n": 0}

    def judge(prompt, received):
        del received
        calls["n"] += 1
        if calls["n"] == 1:
            return _blank(
                operation="position",
                applicability="beyond-document",
                document=second_document,
                corroboration=copy_support,
                public="Every network drops the received payload.",
                evidence=second_support,
                reopening="A passage about a network other than the notice.",
                uncertainty="The notice is one document.",
                grounds="The passage does not leave the notice.",
            )
        assert "The previous operation was refused: " + BEYOND_PREMISE in prompt
        return _blank(
            operation="stop",
            public="The passage reads one notice. A claim beyond that notice needs another established origin.",
            reopening="A passage about a network other than the notice.",
        )

    stopped = synthesize(notebook, broader, judge)
    assert calls["n"] == 2
    assert stopped["kind"] == "reasoned-stop"
    assert stopped["status"] == "stopped"
    assert notebook.position(broader) is None
    assert notebook.document(second_document)["independence"] == "unresolved"
    assert notebook.document(copy_document)["independence"] == "unresolved"
    assert {row["id"]: row["status"] for row in notebook.claims_for(broader)} == {
        second_support: "active",
        copy_support: "active",
        _second_context: "active",
    }
    recovered = Notebook(mind).answers(broader)
    assert recovered["standing"] == "none"
    assert recovered["position"] is None
    assert recovered["outcome"]["kind"] == "reasoned-stop"
    assert recovered["outcome"]["public"] == stopped["reason"]
    assert recovered["outcome"]["work_revision"] == notebook.job(broader)["work"][-1]
    assert isinstance(recovered["outcome"]["work_revision"], int)
    assert "max turns" not in recovered["outcome"]["public"]
    inspected = _cli_json(mind, "rq-inspect", broader)
    assert inspected["outcome"]["kind"] == "reasoned-stop"
    assert inspected["outcome"]["public"] == recovered["outcome"]["public"]
    answered = _cli_json(mind, "rq-answer", broader)
    assert answered["outcome"]["kind"] == "reasoned-stop"
    assert answered["position"] is None

    failed = notebook.open_brief(
        R["brief"](
            "Is the annex dated?",
            "The annex is dated.",
            "The annex gives no date.",
            R["_budget"](R["SCENARIO"]["limits"], queries=0, fetches=0, model_calls=2, retries=0, elapsed_seconds=30),
            "A sentence that states the date.",
            purpose="Record a provider failure without its diagnostic.",
            scope="The annex date only.",
        )
    )

    def explode(prompt, received):
        del prompt, received
        raise OSError("Frontier CLI failed.: Error: max turns reached")

    failure = synthesize(notebook, failed, explode, retries=0)
    assert failure["kind"] == "provider-failure"
    assert failure["status"] == "interrupted"
    assert failure["reason"] == PUBLIC_PROVIDER
    assert "Frontier" not in failure["reason"]
    assert "max turns" not in failure["reason"]
    diagnosed = [row for row in notebook.job(failed)["events"] if row["event"] == "model-refused"]
    assert diagnosed and "max turns" in diagnosed[-1]["reason"]
    assert Notebook(mind).answers(failed)["outcome"]["kind"] == "provider-failure"
    assert Notebook(mind).answers(failed)["outcome"]["public"] == PUBLIC_PROVIDER

    empty = notebook.open_brief(
        R["brief"](
            "Is the budget already spent?",
            "The budget is spent.",
            "The budget remains.",
            R["_budget"](R["SCENARIO"]["limits"], queries=0, fetches=0, model_calls=1, retries=0, elapsed_seconds=30),
            "A later model call.",
            purpose="Record an exhausted budget without a model call.",
            scope="The call ceiling only.",
        )
    )
    spent = notebook.job(empty)
    spent["spent"]["model_calls"] = spent["budget"]["model_calls"]
    notebook._write(spent)
    called = {"n": 0}

    def untouched(prompt, received):
        del prompt, received
        called["n"] += 1
        raise AssertionError("exhausted budget still called the model")

    ceiling = synthesize(notebook, empty, untouched, retries=0)
    assert called["n"] == 0
    assert ceiling["kind"] == "budget"
    assert ceiling["status"] == "interrupted"
    assert ceiling["calls"] == 0
    assert ceiling["reason"] == PUBLIC_BUDGET
    assert Notebook(mind).answers(empty)["outcome"]["public"] == PUBLIC_BUDGET

    leaked = notebook.open_brief(
        R["brief"](
            "Does the note stay private?",
            "The note stays private.",
            "The note is quoted.",
            R["_budget"](R["SCENARIO"]["limits"], queries=0, fetches=0, model_calls=2, retries=0, elapsed_seconds=30),
            "A public sentence that omits the note.",
            purpose="Keep a private note and a provider diagnostic out of the public reason.",
            scope="The public reason only.",
        )
    )

    def leak(prompt, received):
        del prompt, received
        return _blank(
            operation="stop",
            public="Stop because " + R["SECRET"] + " after max turns reached.",
            reopening="A public sentence that omits the note.",
        )

    hidden = synthesize(notebook, leaked, leak, retries=0)
    assert hidden["kind"] == "refused"
    assert R["SECRET"] not in hidden["reason"]
    assert "max turns" not in hidden["reason"]
    assert Notebook(mind).answers(leaked)["outcome"]["public"] == hidden["reason"]

    corroborated = notebook.open_brief(
        R["brief"](
            "Do two circulars describe the same service?",
            "Two circulars describe the same service.",
            "One circular describes the service.",
            R["_budget"](R["SCENARIO"]["limits"], queries=0, fetches=0, model_calls=4, retries=0, elapsed_seconds=30),
            "A third circular with another origin.",
            purpose="Accept corroboration only from a different established origin.",
            scope="Two public circulars and their copies.",
        )
    )
    east_text = "This page copies the circular. The east circular describes a discard service."
    west_text = "This page copies the circular. The west circular describes a discard service."
    east, east_claim = _page(
        notebook,
        corroborated,
        "https://fixture.invalid/east.txt",
        east_text,
        "a discard service",
        "The east circular describes a discard service.",
        cites=["https://fixture.invalid/circular-east"],
    )
    west, west_claim = _page(
        notebook,
        corroborated,
        "https://fixture.invalid/west.txt",
        west_text,
        "a discard service",
        "The west circular describes a discard service.",
        cites=["https://fixture.invalid/circular-west"],
    )
    twin_text = "This page copies the circular. The east twin describes a discard service."
    twin, twin_claim = _page(
        notebook,
        corroborated,
        "https://fixture.invalid/east-twin.txt",
        twin_text,
        "a discard service",
        "The east twin describes a discard service.",
        cites=["https://fixture.invalid/circular-east"],
    )
    assert notebook.document(east)["independence"] == "established"
    assert notebook.document(west)["independence"] == "established"
    assert notebook._distinct_origins(east, west) is True
    assert notebook._distinct_origins(east, twin) is False
    shared = notebook.shared_origins(corroborated)
    assert any(east in row["documents"] and twin in row["documents"] for row in shared)
    try:
        notebook.add_position(
            corroborated,
            "Two renderings of one circular describe every network.",
            east_claim,
            "",
            "A third circular with another origin.",
            "The twin is the same circular.",
            "The same origin is not a second document.",
            applicability="beyond-document",
            document=east,
            limit="The reviewed material identifies no opposing evidence.",
            corroboration=twin_claim,
        )
    except Exception as error:
        assert type(error).__name__ == "Unavailable"
        assert "different established origin" in str(error)
    else:
        raise AssertionError("same origin counted as independent")

    def accept(prompt, received):
        del prompt, received
        return _blank(
            operation="position",
            applicability="beyond-document",
            document=east,
            corroboration=west_claim,
            public="The east and west circulars describe a discard service.",
            evidence=east_claim,
            limit="The reviewed material identifies no opposing evidence.",
            reopening="A third circular with another origin.",
            uncertainty="The two circulars do not describe every network.",
            grounds="Each passage establishes a different origin.",
        )

    accepted = synthesize(notebook, corroborated, accept, retries=0)
    assert accepted["status"] == "published"
    assert accepted["applicability"] == "beyond-document"
    assert notebook.position(corroborated)["corroboration"] == west_claim
    fresh = Notebook(mind).answers(corroborated)
    assert fresh["standing"] == "current"
    assert fresh["strongest_evidence"]["id"] == east_claim
    assert fresh["strongest_objection"] is None
    assert twin_claim in fresh["unaffected"]

    notebook.correct(reading, document, "The notice withdraws the service sentence.", "fixture:notice-withdrawn")
    pending = Notebook(mind).answers(reading)
    assert pending["standing"] == "awaiting-reconsideration"
    assert pending["position"] == "The notice describes a discard service."
    assert pending["strongest_evidence"] is None
    assert pending["strongest_objection"] is None
    assert support in pending["pending_grounds"]
    assert annex_claim in pending["unaffected"]
    historical = notebook.answers(reading, 1)
    assert historical["read"] == "historical"
    assert historical["position"] == pending["position"]
    assert historical["strongest_evidence"]["id"] == support
    assert historical["strongest_evidence"]["assertion"]
    assert notebook.read_json(notebook._claim_key(support), 1)["status"] == "active"
    try:
        notebook.add_position(
            reading,
            pending["position"],
            support,
            "",
            pending["reopen"],
            "The old passage is pending.",
            "A stale ground cannot be published as current.",
            applicability="named-document",
            document=document,
            limit="The reviewed material identifies no opposing evidence.",
        )
    except Exception as error:
        assert type(error).__name__ == "Unavailable"
    else:
        raise AssertionError("stale position published")
    assert notebook.position(reading)["revision"] == 1
    reconsidered = reconsider_pending(notebook, reading)
    assert reconsidered["standing"] == "awaiting-reconsideration"
    assert reconsidered["outcome"]["kind"] == "reconsideration"
    assert reconsidered["strongest_evidence"] is None
    assert annex_claim in reconsidered["unaffected"]
    assert notebook.position(reading)["revision"] == 1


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
