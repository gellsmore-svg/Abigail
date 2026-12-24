"""Quiet cognitive development using the pinned Tirzah work and source contracts."""

import json
import os
import subprocess
import sys
import time
from pathlib import Path
from types import SimpleNamespace

import pytest

from abigail import maturation, quiet_worker, retention
from abigail.interactive import ADMIN, MEMORY, READER, LocalMind

DOMAIN = "depot terminology"


@pytest.fixture
def mind(tmp_path, monkeypatch):
    roots = [os.getenv(f"ABIGAIL_M2_{product}_ROOT") for product in ("TIRZAH", "KETURAH")]
    if not all(roots):
        pytest.skip("Set the M2 Tirzah and Keturah roots.")
    local = LocalMind(tmp_path / "local")
    local.initialise(*map(Path, roots))
    retention.configure(local, True, DOMAIN)
    monkeypatch.setenv("ABIGAIL_PARTICIPANT", "Ana")
    return local


def save(mind, statement, **kwargs):
    event = {"session_id": "day", "turn_id": "first", "prompt": statement}
    handle = retention.observe(mind, {**event, "hook_event_name": "UserPromptSubmit"})
    result = retention.retain(
        mind,
        statement,
        "experience",
        "speaker",
        {"intentionality": "release"},
        turn=handle,
        quote=statement,
        **kwargs,
    )
    retention.observe(mind, {**event, "hook_event_name": "Stop"})
    return result["reference"]


def cli(mind, action, *args):
    return json.loads(subprocess.check_output([*mind.command(action), *args], text=True))


class Runner:
    name = "deterministic"

    def __init__(self, callback=None, **replace):
        self.seen = []
        self.callback = callback
        self.replace = replace

    def reflect(self, material, cancelled):
        self.seen.append(material)
        if self.callback:
            self.callback()
        return {
            "reading": "Check signatures independently.",
            "disposition": "refinement",
            "reason": "The protocol limits release.",
            "uncertainty": "Await the current log.",
            "alternatives": ["The earlier definition could still apply."],
            "citations": {key: row["statement"] for key, row in material["evidence"].items()},
            **self.replace,
        }


def once(mind, runner):
    return maturation.run(mind, runner, idle=0)[0]


def test_reverse_transitive_reconsideration_history_and_restart(mind):
    base = save(mind, "Green means weighed.", concept="green")
    assert save(mind, "Green means weighed.", concept="green") == base
    second = save(mind, "Protocol follows status.", grounds=[base[1]])
    third = save(mind, "Juniper depends on protocol.", relates=[{"relation": "depends_on", "key": second[1]}])
    save(mind, "Unrelated distractor.")
    runner = Runner()
    assert len(cli(mind, "quiet-history")["items"]) == 3
    assert len(maturation.run(mind, runner, jobs=2, idle=0)) == 2
    assert len(cli(mind, "quiet-history", "--status", "pending")["items"]) == 1
    assert once(LocalMind(mind.home), runner)["status"] == "done"
    assert once(mind, runner)["status"] == "idle"
    assert set(runner.seen[0]["evidence"]) == {base[1], second[1], third[1]}
    assert "Check signatures independently." in retention.pertinent_context(mind, "Juniper", "test")
    changed = save(mind, "Green now means signed.", supersedes=base[1], concept="green")
    assert "Check signatures independently." not in retention.pertinent_context(mind, "Juniper", "test")
    shift = Runner(disposition="meaning-shift")
    outcome = once(mind, shift)
    assert outcome["status"] == "done"
    evidence = shift.seen[0]["evidence"]
    assert evidence[base[1]]["historical"]["ref"] == base
    assert shift.seen[0]["prior_readings"][0]["reading"] == "Check signatures independently."
    assert outcome["result"]["historical"] == [base]
    assert outcome["result"]["reconsiders"]
    assert evidence[base[1]]["ref"] == changed
    assert evidence[second[1]]["links"][0]["current"] is False
    assert third[1] in evidence
    history = cli(mind, "quiet-history")["items"]
    assert [item["trigger"] for item in history] == [base, second, third, changed]
    assert history[0]["result"]["decision"]["disposition"] == "refinement"
    assert history[-1]["result"]["decision"]["disposition"] == "meaning-shift"
    assert len(retention.retained(mind)) == 4


def test_superseded_trigger_no_change_and_quiet_budget(mind):
    old = save(mind, "Clear is pending.", concept="clear")
    new = save(mind, "Clear was withdrawn.", supersedes=old[1])
    runner = Runner(disposition="no-change")
    assert maturation.run(mind, runner)[0]["status"] == "deferred"
    assert once(mind, runner)["result"]["successor"] == new
    assert not runner.seen
    assert once(mind, runner)["status"] == "done"
    assert not maturation.current_readings(mind, [new], DOMAIN)
    assert once(mind, runner)["status"] == "idle"
    for option in ({"jobs": 9}, {"seconds": 0}, {"idle": -1}):
        with pytest.raises(ValueError):
            maturation.run(mind, runner, **option)


def test_no_change_can_revalidate_a_previous_reading(mind):
    old = save(mind, "Green means counted.", concept="green")
    first = once(mind, Runner())
    new = save(mind, "Green means counted at entry.", supersedes=old[1])
    assert not maturation.current_readings(mind, [new], DOMAIN)
    result = once(LocalMind(mind.home), Runner(disposition="no-change"))
    assert result["result"]["revalidated"] == [first["work"]]
    (current,) = maturation.current_readings(mind, [new], DOMAIN)
    assert current["work"] == result["work"]
    assert current["inputs"] == [new]


def test_bounded_continuations_cover_large_reverse_fanout(mind):
    root = save(mind, "Azure needs clearance.", concept="azure")
    leaves = {
        save(mind, f"Vehicle number {number} needs azure.", grounds=[root[1]])[1] for number in range(36)
    }
    runner = Runner(disposition="no-change")
    for _ in range(8):
        result = once(LocalMind(mind.home), runner)["result"]
        assert result["partial"] and not result.get("revalidated")
        assert 1 <= len(result["inputs"]) <= maturation.MAX_INPUTS
        if not result["coverage"]["next"]:
            break
    assert not result["coverage"]["next"]
    assert {key for page in runner.seen for key in page["evidence"]} == leaves | {root[1]}


def test_shift_brings_both_attributed_revisions_to_fresh_hooks(mind, monkeypatch):
    old = save(mind, "Green once meant weighed.", concept="green")
    topic = save(mind, "Oriole follows the signal.", grounds=[old[1]])
    assert len(maturation.run(mind, Runner(), jobs=2, idle=0)) == 2
    current = save(mind, "Green now means signed.", supersedes=old[1], concept="green")
    shifted = once(mind, Runner(disposition="meaning-shift"))
    reading = maturation.current_readings(mind, [topic], DOMAIN)[0]
    change = reading["meaning_change"]
    assert change["work"] == shifted["work"]
    assert change["superseded"]["ref"] == old
    assert change["current"]["ref"] == current
    assert change["superseded"]["attribution"] == change["current"]["attribution"] == "Ana"
    assert change["superseded"]["sha256"] != change["current"]["sha256"]
    monkeypatch.setenv("ABIGAIL_PARTICIPANT", "Ben")
    save(mind, "The signature is disputed.", relates=[{"relation": "contradicts", "key": old[1]}])
    assert not maturation.current_readings(mind, [topic], DOMAIN)
    assert once(mind, Runner(disposition="dissonance"))["status"] == "done"
    event = {
        "hook_event_name": "UserPromptSubmit",
        "session_id": "fresh",
        "turn_id": "1",
        "prompt": "Oriole?",
    }
    response = subprocess.check_output(mind.command("hook"), input=json.dumps(event), text=True)
    context = json.loads(response)["hookSpecificOutput"]["additionalContext"]
    assert "Green once meant weighed." in context and "Green now means signed." in context
    assert "The signature is disputed." in context
    assert "earlier and current" in context
    reading = maturation.current_readings(mind, [topic], DOMAIN)[0]
    assert reading["meaning_change"] == change
    assert "meaning_change" not in retention.pertinent_context(mind, "Unrelated", "unused")
    _, engine = mind.open()
    with engine.edit(ADMIN, engine.revision(ADMIN, MEMORY)) as transaction:
        transaction.grant(READER, MEMORY, set())
    assert not maturation.current_readings(mind, [topic], DOMAIN)


def test_refinement_does_not_imply_a_change_of_meaning(mind):
    original = save(mind, "Ready.", concept="signal")
    current = save(mind, "Ready.", concept="signal", context="Bay two")
    assert current[2] == original[2] + 1
    maturation.run(mind, Runner(), jobs=2, idle=0)
    reading = maturation.current_readings(mind, [current], DOMAIN)[0]
    assert reading["historical"] == [original]
    assert "meaning_change" not in reading


def test_historical_evidence_is_restricted_to_the_same_domain(mind):
    original = save(mind, "Earlier private account.", concept="scope")
    retention.configure(mind, True, "other")
    current = save(mind, "Separate account.", supersedes=original[1], concept="scope")
    runner = Runner(disposition="meaning-shift")
    assert once(mind, runner)["status"] == "done"
    assert "Earlier private account." not in json.dumps(runner.seen)
    reading = maturation.current_readings(mind, [current], "other")[0]
    assert reading["historical"] == []
    assert "meaning_change" not in reading


@pytest.mark.parametrize(
    "invalid",
    [
        {"citations": {}},
        {"alternatives": []},
        {"reason": 7},
        {"authority": "adopted"},
        {"reading": " "},
        {"disposition": "approved"},
    ],
)
def test_conflicts_invalid_retry_and_inspect(mind, invalid):
    base = save(mind, "Clear is permitted.")
    challenge = save(mind, "Clear is prohibited.", relates=[{"relation": "contradicts", "key": base[1]}])
    failed = once(mind, Runner(**invalid))
    assert failed["status"] == "failed"
    assert not maturation.current_readings(mind, [challenge], DOMAIN)
    cli(mind, "quiet-retry", failed["work"][1])
    done = once(mind, Runner(disposition="dissonance"))
    assert done["result"]["conflicts"] == [[challenge[1], base[1]]]
    assert done["result"]["decision"]["alternatives"]
    assert cli(mind, "quiet-history")["items"][0]["attempt"] == 2
    assert cli(mind, "quiet-inspect", failed["work"][1], "3")["reason"] == "invalid result"


def test_quotes_are_checked_per_record(mind):
    base = save(mind, "Clear is permitted.", concept="clear")
    assert once(mind, Runner(citations={base[1]: "invented"}))["status"] == "failed"


def test_new_challenge_suspends_a_reading_until_reconsidered(mind):
    source = save(mind, "Weighed.")
    inference = save(mind, "Assessed.", grounds=[source[1]])
    assert once(mind, Runner())["status"] == "done"
    assert maturation.current_readings(mind, [inference], DOMAIN)
    save(mind, "Scale offline.", relates=[{"relation": "contradicts", "key": source[1]}])
    assert not maturation.current_readings(mind, [inference], DOMAIN)
    assert once(mind, Runner(disposition="dissonance"))["status"] == "done"
    assert maturation.current_readings(mind, [inference], DOMAIN)[0]["conflicts"]


def test_concurrency_foreground_and_revoke(mind):
    source = save(mind, "Signed.", concept="meaning")
    event = {"session_id": "interrupt", "turn_id": "1", "prompt": "Busy"}

    def interrupt():
        assert once(mind, Runner())["status"] == "busy"
        retention.observe(mind, {**event, "hook_event_name": "UserPromptSubmit"})

    assert once(mind, Runner(interrupt))["status"] == "deferred"
    runner = Runner()
    assert once(mind, runner)["status"] == "deferred"
    assert not runner.seen
    retention.observe(mind, {**event, "hook_event_name": "Stop"})
    assert once(mind, Runner(lambda: cli(mind, "quiet-stop")))["status"] == "deferred"
    assert once(mind, Runner(lambda: mind.pause(True)))["status"] == "deferred"
    assert cli(mind, "quiet-history")["status"] == "unavailable"
    mind.pause(False)
    assert once(mind, Runner(lambda: retention.configure(mind, False)))["status"] == "deferred"
    retention.configure(mind, True, "another domain")
    assert not cli(mind, "quiet-history")["items"]
    assert once(mind, runner)["status"] == "idle"
    retention.configure(mind, True, DOMAIN)
    assert once(mind, runner)["status"] == "done"
    assert maturation.current_readings(mind, [source], DOMAIN)
    _, engine = mind.open()
    with engine.edit(ADMIN, engine.revision(ADMIN, MEMORY)) as change:
        change.grant(READER, MEMORY, set())
    assert not maturation.current_readings(mind, [source], DOMAIN)


def test_stale_result_cannot_publish(mind):
    base = save(mind, "Checked.", concept="clear")
    assert once(mind, Runner(lambda: save(mind, "Rejected.", supersedes=base[1])))["status"] == "deferred"
    assert len(cli(mind, "quiet-history", "--status", "pending")["items"]) == 2
    assert not maturation.current_readings(mind, [base], DOMAIN)


def test_interrupt_real_subprocess():
    start = time.monotonic()
    with pytest.raises(InterruptedError):
        quiet_worker.invoke(
            [sys.executable, "-c", "import time; time.sleep(10)"],
            "test",
            lambda: time.monotonic() - start > 0.1,
        )
    assert time.monotonic() - start < 3


def test_watch_waits_for_quiet_and_respects_stop(mind, monkeypatch):
    save(mind, "Ready.", concept="ready")
    event = {"session_id": "active", "turn_id": "1", "prompt": "Busy"}
    retention.observe(mind, {**event, "hook_event_name": "UserPromptSubmit"})
    runner = Runner()

    def finish_turn(delay):
        assert not runner.seen
        retention.observe(mind, {**event, "hook_event_name": "Stop"})

    # Replace the module's own clock, and not time.sleep itself, which libraries call while a step runs.
    clock = SimpleNamespace(monotonic=time.monotonic, time=time.time, sleep=finish_turn)
    monkeypatch.setattr(maturation, "time", clock)
    assert maturation.run(mind, runner, watch=True, idle=0, seconds=5)[0]["status"] == "done"
    clock.sleep = lambda delay: cli(mind, "quiet-stop")
    assert maturation.run(mind, runner, watch=True, idle=0, seconds=5)[0]["status"] == "deferred"
    assert len(runner.seen) == 1


def test_unavailable_route_and_interrupted_runner(mind):
    save(mind, "Ready.", concept="ready")

    def interrupt():
        raise InterruptedError

    def unavailable():
        raise FileNotFoundError

    assert once(mind, Runner(interrupt))["status"] == "deferred"
    assert cli(mind, "quiet-history")["items"][0]["attempt"] == 0
    assert once(mind, Runner(unavailable))["reason"] == "provider unavailable"


def test_partial_neighbourhood_and_distinct_domain(mind):
    base = save(mind, "Criteria.", concept="clear")
    for number in range(9):
        save(mind, f"Consequence {number}.", grounds=[base[1]])
    runner = Runner()
    assert once(mind, runner)["result"]["partial"] is True
    assert len(runner.seen[0]["evidence"]) == maturation.MAX_INPUTS
    retention.configure(mind, True, "other")
    assert not maturation.current_readings(mind, [base], DOMAIN)
    other = save(mind, "Unrelated.", concept="separate")
    next_runner = Runner()
    assert once(mind, next_runner)["status"] == "done"
    assert list(next_runner.seen[0]["evidence"]) == [other[1]]


def test_background_cli_restricts_tools_and_models(monkeypatch):
    def fake(command, prompt, cancelled):
        assert "--safe-mode" in command and "--strict-mcp-config" in command
        assert command[command.index("--tools") + 1] == ""
        schema = json.loads(command[command.index("--json-schema") + 1])
        assert schema["properties"]["citations"]["required"] == ["supplied"]
        return json.dumps({"modelUsage": {"opus": {}}, "structured_output": {"example": True}})

    monkeypatch.setattr(quiet_worker, "invoke", fake)
    runner = quiet_worker.ClaudeRunner("opus")
    assert runner.reflect({"evidence": {"supplied": {}}}, lambda: False) == {"example": True}
    with pytest.raises(ValueError):
        quiet_worker.ClaudeRunner("--dangerous")


def test_codex_route_scopes_schema_and_turns_off_hooks(mind, monkeypatch):
    source = save(mind, "One signature.", concept="clear")
    calls = []

    def fake(command, prompt, cancelled):
        assert command[:2] == ["codex", "exec"]
        assert command[command.index("--sandbox") + 1] == "read-only"
        assert "--ephemeral" in command and "--ignore-user-config" in command
        disabled = {command[index + 1] for index, flag in enumerate(command) if flag == "--disable"}
        assert {"hooks", "shell_tool", "apps", "plugins", "multi_agent_v2"} <= disabled
        schema = Path(command[command.index("--output-schema") + 1])
        assert json.loads(schema.read_text())["properties"]["citations"]["required"] == [source[1]]
        calls.append(schema)
        material = json.loads(prompt.removeprefix(quiet_worker.INSTRUCTIONS))
        return json.dumps(Runner().reflect(material, cancelled)).encode()

    monkeypatch.setattr(quiet_worker, "invoke", fake)
    result = once(mind, quiet_worker.CodexRunner("gpt-6.3-astra"))
    assert result["result"]["route"] == {"provider": "codex", "requested": "gpt-6.3-astra"}
    assert len(calls) == 1 and not calls[0].exists()
    with pytest.raises(ValueError):
        quiet_worker.CodexRunner("--config")


def test_rate_limit_is_inspectable_without_disclosing_diagnostics(mind, monkeypatch):
    source = save(mind, "Held.", concept="hold")

    invoke = quiet_worker.invoke

    def denied(command, prompt, cancelled):
        return invoke(
            [sys.executable, "-c", "import sys; sys.exit('rate_limit_error private detail')"],
            prompt,
            cancelled,
        )

    monkeypatch.setattr(quiet_worker, "invoke", denied)
    result = once(mind, quiet_worker.ClaudeRunner("opus"))
    assert result["reason"] == "provider rate limit"
    assert "private detail" not in json.dumps(cli(mind, "quiet-history"))
    assert not maturation.current_readings(mind, [source], DOMAIN)
    assert once(mind, Runner())["status"] == "idle"


@pytest.mark.slow
def test_expired_job_leaves_work_pending(mind):
    save(mind, "Held.", concept="hold")
    runner = Runner(lambda: time.sleep(1.05))
    assert maturation.run(mind, runner, idle=0, seconds=1)[0]["status"] == "deferred"
    assert len(cli(mind, "quiet-history", "--status", "pending")["items"]) == 1
    assert once(mind, Runner())["status"] == "done"
