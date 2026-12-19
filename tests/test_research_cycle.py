"""Fixture-backed research cycle, manifest separation and the operator commands."""

import json
import os
import runpy
from pathlib import Path

import pytest

from abigail.intent_surface import contracts as cognitive
from abigail.research_surface import contracts as research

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
