import json
import os
from pathlib import Path

import pytest

from abigail.interactive import ADMIN, EVENTS, MEMORY, READER, LocalMind


def test_install_is_repeatable_and_removes_only_its_entries(tmp_path):
    mind = LocalMind(tmp_path / "mind with spaces")
    project = tmp_path / "project with spaces"
    config = project / ".codex"
    config.mkdir(parents=True)
    existing = {"hooks": {"SessionStart": [{"hooks": [{"type": "command", "command": "existing"}]}]}}
    config_file = config / "hooks.json"
    config_file.write_text(json.dumps(existing))
    mind.install(project)
    previous = config_file.read_bytes()
    mind.install(project)
    assert config_file.read_bytes() == previous
    data = json.loads(previous)
    old = mind.entries()["SessionStart"]
    old["hooks"][0]["command"] = old["hooks"][0]["command"].replace(mind.command("hook")[0], "/old/bin/python")
    data["hooks"]["SessionStart"].append(old)
    config_file.write_text(json.dumps(data))
    mind.install(project)
    assert config_file.read_bytes() == previous
    mind.install(project, remove=True)
    assert json.loads(config_file.read_text()) == existing


def test_scoped_continuity_and_lifecycle(tmp_path):
    tirzah = os.environ.get("ABIGAIL_M2_TIRZAH_ROOT")
    keturah = os.environ.get("ABIGAIL_M2_KETURAH_ROOT")
    if not tirzah or not keturah:
        pytest.skip("set ABIGAIL_M2_TIRZAH_ROOT and ABIGAIL_M2_KETURAH_ROOT to the exact supplier pins")
    mind = LocalMind(tmp_path / "mind")
    mind.initialise(Path(tirzah), Path(keturah))
    first = mind.capture("runbook", "The quartz calibration interval is 37 minutes.")
    _, engine = mind.open()
    with engine.edit(ADMIN, engine.revision(ADMIN, MEMORY)) as change:
        change.source("decoy", "private", "The quartz calibration interval is 99 minutes.")
    fresh = LocalMind(mind.home)
    assert [hit["source"] for hit in fresh.recall("quartz calibration")["candidates"]] == [first]
    second = fresh.capture("runbook", "The quartz calibration interval is 52 minutes.", replace=True)
    assert fresh.propose("runbook", 2, 0, 10, "No grant.") == {"status": "unavailable"}
    fresh.set_grant("test", True)
    assert fresh.proposes("test")
    assert fresh.propose("runbook", 1, 0, 10, "Use the older value.", session="test") == {"status": "unavailable"}
    assert fresh.propose("decoy", 1, 0, 10, "Use the restricted value.", session="test") == {"status": "unavailable"}
    proposed = fresh.propose("runbook", 2, 0, 10, "Retain the revised interval.", session="test")
    assert proposed["status"] == "proposed"
    assert proposed == fresh.propose("runbook", 2, 0, 10, "Retain the revised interval.", session="test")
    fresh.set_grant("test", False)
    assert not fresh.proposes("test")
    assert fresh.propose("runbook", 2, 0, 10, "Revoked.", session="test") == {"status": "unavailable"}
    assert [hit["source"] for hit in fresh.recall("quartz calibration")["candidates"]] == [second]
    event = dict(hook_event_name="UserPromptSubmit", session_id="one", turn_id="two", prompt="not retained")
    mind.event(event)
    fresh.event(event)
    _, engine = fresh.open()
    (ref,) = engine.list_latest(ADMIN, EVENTS, "work")
    assert engine.read(ADMIN, ref)["payload"] == {
        "event": "UserPromptSubmit",
        "session": "one",
        "turn": "two",
    }
    with pytest.raises(ValueError):
        fresh.event({"hook_event_name": "Stop", "session_id": "one"})
    fresh.paused.touch()
    assert mind.recall("quartz calibration") == {"status": "paused", "candidates": []}

    fresh.pause(False)
    assert fresh.allows_mcp("abigail.recall", None)
    assert not fresh.allows_mcp("abigail.propose", None)
    fresh.set_grant("one-launch", True)
    token = fresh.claim_grant("one-launch")
    assert not fresh.proposes("one-launch")
    assert fresh.allows_mcp("abigail.propose", "one-launch", token)
    with pytest.raises(ValueError, match="already used"):
        mind.claim_grant("one-launch")
    fresh.set_grant("one-launch", True)
    assert not mind.allows_mcp("abigail.propose", "one-launch", token)
    fresh.set_grant("another-session", True)
    assert fresh.allows_mcp("abigail.propose", "another-session")
    with engine.edit(ADMIN, engine.revision(ADMIN, MEMORY)) as change:
        change.grant(READER, MEMORY, set())
    assert not fresh.allows_mcp("abigail.recall", None)
    assert not fresh.allows_mcp("abigail.propose", "another-session")


def test_install_rejects_redirected_hook_file_and_lock(tmp_path):
    mind = LocalMind(tmp_path / "mind")
    config = tmp_path / ".codex"
    config.mkdir()
    target = tmp_path / "external.json"
    target.write_text("{}")
    path = config / "hooks.json"
    path.symlink_to(target)
    with pytest.raises(ValueError, match="symlinked hooks"):
        mind.install(tmp_path)
    path.unlink()
    lock = config / ".abigail-install.lock"
    lock.unlink()
    lock.symlink_to(target)
    with pytest.raises(OSError):
        mind.install(tmp_path)
    assert target.read_text() == "{}"
    assert not path.exists()
