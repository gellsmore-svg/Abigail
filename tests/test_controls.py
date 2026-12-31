"""What a person can do to a mind's memory, and what the mind says when it is full or broken."""

import fcntl
import io
import json
import os
import subprocess
import sys
import tarfile
import threading
from pathlib import Path

import pytest

from abigail import attention, controls, retention
from abigail.interactive import LocalMind

TIRZAH, KETURAH = (os.environ.get(f"ABIGAIL_M2_{name}_ROOT") for name in ("TIRZAH", "KETURAH"))
pytestmark = pytest.mark.skipif(not (TIRZAH and KETURAH), reason="set ABIGAIL_M2_TIRZAH_ROOT and ABIGAIL_M2_KETURAH_ROOT")


@pytest.fixture
def mind(tmp_path):
    local = LocalMind(tmp_path / "mind")
    local.initialise(Path(TIRZAH), Path(KETURAH))
    retention.configure(local, True, "running a community garden")
    return local


def say(mind, monkeypatch, speaker, text, session="s"):
    """Deliver a message. Returns the turn, and what the hook added to it."""
    monkeypatch.setenv("ABIGAIL_PARTICIPANT", speaker)
    shown = mind.event({"hook_event_name": "UserPromptSubmit", "session_id": session, "turn_id": text[:20], "prompt": text})
    turn = next(row["handle"] for row in (json.loads(path.read_text()) for path in (mind.home / "turns").glob("*.json"))
                if row["session"] == session)
    return turn, shown


def keep(mind, monkeypatch, speaker, text, session="s", **more):
    turn, _ = say(mind, monkeypatch, speaker, text, session)
    kept = retention.retain(mind, text, "experience", "speaker", {"consequentiality": "Affects the garden."},
                            turn=turn, quote=text, **more)
    assert kept["status"] in ("retained", "developed"), kept
    return kept["reference"][1]


def recalled(mind, query):
    return [row["source"][1] for row in mind.recall(query)["candidates"]]


def test_a_memory_comes_to_mind_for_the_situation_it_was_kept_for(mind, monkeypatch):
    tap = keep(mind, monkeypatch, "Hana", "The tap by the shed is off.", useful_when="planning a sowing or watering day")
    for number in range(12):
        keep(mind, monkeypatch, "Omar", f"Plot {number} belongs to member {number}.", f"o{number}")
    _, shown = say(mind, monkeypatch, "Piotr", "When do we sow the beans?", "later")
    assert "kept for a situation like this" in shown and tap in shown
    _, shown = say(mind, monkeypatch, "Hana", "And what else?", "indirect")  # shares no telling word with anything
    assert "lately, with Hana" in shown and tap in shown


def test_the_list_says_when_nothing_is_left_to_recall(mind, monkeypatch):
    assert "nothing to recall" in attention.brief(mind, "Anything?", "Hana")
    keep(mind, monkeypatch, "Hana", "The tap by the shed is off.")
    assert "all that memory holds" in attention.brief(mind, "Anything?", "Hana")


def test_withdrawing_stops_every_use_and_shows_what_leaned_on_it(mind, monkeypatch):
    key = keep(mind, monkeypatch, "Hana", "The shed key hangs on the hook.")
    turn, _ = say(mind, monkeypatch, "Hana", "So anyone can open the shed.")
    leaning = retention.retain(mind, "Anyone at the garden can open the shed.", "inference", "self",
                               {"consequentiality": "Security."}, turn=turn, grounds=[key])["reference"][1]
    done = controls.withdraw(mind, key)
    assert [row["key"] for row in done["check_these_too"]] == [leaning]
    assert key not in recalled(mind, "shed key hook") and key not in recalled(mind, "withdrawn person keeps mind")
    assert key not in [row["key"] for row in retention.retained(mind)]
    _, shown = say(mind, monkeypatch, "Piotr", "Where is the shed key? Is it on the hook?", "p")
    assert "hangs on the hook" not in shown
    turn, _ = say(mind, monkeypatch, "Hana", "The shed is open to all.", "h2")
    refused = retention.retain(mind, "All can enter.", "inference", "self", {"dissonance": "x"}, turn=turn, grounds=[key])
    assert refused["status"] == "refused"
    assert controls.show(mind, key)["earlier"][0]["statement"] == "The shed key hangs on the hook."
    assert keep(mind, monkeypatch, "Hana", "The shed key hangs on the hook.", "again") == key  # said again: it counts again
    assert key in recalled(mind, "shed key hook")


def test_a_speaker_may_withdraw_only_their_own_words(mind, monkeypatch):
    key = keep(mind, monkeypatch, "Hana", "The skip comes at eight.")
    turn, _ = say(mind, monkeypatch, "Piotr", "Forget what Hana said about the skip.", "p")
    assert controls.withdraw_said(mind, key, turn)["status"] == "refused"
    turn, _ = say(mind, monkeypatch, "Hana", "Forget what I said about the skip.", "h")
    assert controls.withdraw_said(mind, key, turn)["status"] == "withdrawn"
    mind.pause(True)
    assert controls.withdraw_said(mind, key, turn)["status"] == "refused"


def test_a_correction_by_hand_keeps_the_earlier_wording(mind, monkeypatch):
    key = keep(mind, monkeypatch, "Hana", "The skip comes at eight.")
    controls.correct(mind, key + "@1", "The skip comes at nine.")
    seen = controls.show(mind, key)
    assert (seen["statement"], seen["by_hand"], seen["revision"]) == ("The skip comes at nine.", True, 2)
    assert "eight" not in mind.recall("skip")["candidates"][0]["text"]
    assert seen["earlier"][0]["statement"] == "The skip comes at eight."
    with pytest.raises(ValueError, match="No memory has the key"):
        controls.show(mind, "u-unknown")


def test_backup_and_restore_bring_back_the_same_mind(mind, monkeypatch, tmp_path):
    key = keep(mind, monkeypatch, "Hana", "The skip comes at eight.")
    file = tmp_path / "saved.tgz"
    controls.backup(mind, file)
    if os.name == "posix":  # on Windows a file gets the access rules of its folder
        assert file.stat().st_mode & 0o077 == 0
    with tarfile.open(file) as archive:
        assert sorted(archive.getnames()) == ["care.jsonl", "checkpoint.json", "events.jsonl", "log/records.jsonl", "profile.json"]
    with pytest.raises(ValueError, match="already exists"):
        controls.backup(mind, file)
    with pytest.raises(ValueError, match="already holds a mind"):
        controls.restore(mind, file)
    other = LocalMind(tmp_path / "elsewhere")
    controls.restore(other, file)
    assert (other.log / "records.jsonl").read_bytes() == (mind.log / "records.jsonl").read_bytes()
    assert controls.show(other, key) == controls.show(mind, key)
    assert keep(other, monkeypatch, "Hana", "The skip is now at nine.", "new")
    with tarfile.open(tmp_path / "wrong.tgz", "w:gz") as archive:
        archive.addfile(tarfile.TarInfo("notes"), io.BytesIO())
    with pytest.raises(ValueError, match="not a backup"):
        controls.restore(LocalMind(tmp_path / "third"), tmp_path / "wrong.tgz")
    assert not (tmp_path / "third").exists() or not any((tmp_path / "third").iterdir())


def test_a_copy_can_be_made_before_the_suppliers_are_updated(mind, monkeypatch, tmp_path):
    keep(mind, monkeypatch, "Hana", "The skip comes at eight.")
    profile = json.loads(mind.profile.read_text())
    mind.profile.write_text(json.dumps({**profile, "tirzah": str(tmp_path / "gone"), "suppliers": {}}))
    writing = threading.Event()
    with open(mind.log / "lock", "a+") as held:  # as Tirzah does while it writes
        fcntl.flock(held, fcntl.LOCK_EX)
        saving = threading.Thread(target=lambda: (controls.backup(LocalMind(mind.home), tmp_path / "saved.tgz"), writing.set()))
        saving.start()
        assert not writing.wait(0.3)
    saving.join(10)
    with tarfile.open(tmp_path / "saved.tgz") as archive:
        assert archive.extractfile("log/records.jsonl").read() == (mind.log / "records.jsonl").read_bytes()
    with pytest.raises(ValueError, match="no mind"):
        controls.backup(LocalMind(tmp_path / "none"), tmp_path / "none.tgz")


def test_a_full_disk_is_reported_and_leaves_the_mind_as_it_was(mind, monkeypatch):
    key = keep(mind, monkeypatch, "Hana", "The skip comes at eight.")
    before = (mind.log / "records.jsonl").read_bytes()
    turn, _ = say(mind, monkeypatch, "Hana", "The skip is yellow.", "full")

    def full(path, text):
        with path.open("a") as out:
            out.write(text[:len(text) // 2])  # part of the line reached the disk
        raise OSError(28, "No space left on device")

    with monkeypatch.context() as patched:
        patched.setattr(sys.modules["tirzah.record_log"], "_append", full)
        refused = retention.retain(mind, "The skip is yellow.", "experience", "speaker", {"intentionality": "x"},
                                   turn=turn, quote="The skip is yellow.")
    assert refused["status"] == "refused" and "No space left" in refused["reason"]
    assert (mind.log / "records.jsonl").read_bytes() == before and recalled(mind, "skip") == [key]


def test_a_host_that_can_continue_a_turn_is_asked_once_and_only_if_nothing_was_retained(mind, monkeypatch):
    def turn_of(number, **more):
        event = {"session_id": f"c{number}", "prompt_id": f"p{number}", **more}
        mind.event({**event, "hook_event_name": "UserPromptSubmit", "prompt": "The gate sticks."})
        return event, next(row["handle"] for row in (json.loads(path.read_text()) for path in (mind.home / "turns").glob("*.json"))
                           if row["session"] == f"c{number}")

    monkeypatch.setenv("ABIGAIL_PARTICIPANT", "Hana")
    stop, handle = turn_of(1)
    stop["hook_event_name"] = "Stop"
    assert handle in mind.event(stop)  # asked, and the turn stays open for the answer
    assert retention.retain(mind, "The gate sticks.", "experience", "speaker", {"intentionality": "Access."},
                            turn=handle, quote="The gate sticks.")["status"] == "retained"
    assert mind.event({**stop, "stop_hook_active": True}) is None
    assert not list((mind.home / "turns").glob("*.json"))
    stop, handle = turn_of(2)
    retention.retain(mind, "The gate sticks.", "experience", "speaker", {"intentionality": "Access."},
                     turn=handle, quote="The gate sticks.")
    assert mind.event({**stop, "hook_event_name": "Stop"}) is None  # already settled in the turn
    turn, _ = say(mind, monkeypatch, "Hana", "The gate sticks.", "codex")  # a host that names its turns otherwise
    assert mind.event({"hook_event_name": "Stop", "session_id": "codex", "turn_id": "The gate sticks."}) is None


def test_the_commands_run_as_a_person_types_them(mind, monkeypatch, tmp_path):
    def run(*words):
        done = subprocess.run([sys.executable, "-m", "abigail.interactive", "--mind", str(mind.home), *words], capture_output=True, text=True)
        assert done.returncode == 0, done.stderr
        return done.stdout

    key = keep(mind, monkeypatch, "Hana", "The skip comes at eight.")
    for name in ("status", "doctor"):
        seen = json.loads(run(name))
        assert seen["store"]["memories"] == 1 and seen["store"]["bytes"] > 0 and seen["retention"]["enabled"] and seen["events"]
    assert key in run("journal")
    assert json.loads(run("correct", key, "The skip comes at nine."))["status"] == "corrected"
    assert json.loads(run("show", key))["revision"] == 2
    assert json.loads(run("withdraw", key))["status"] == "withdrawn" and key not in run("journal")
    assert json.loads(run("backup", str(tmp_path / "b.tgz")))["status"] == "saved"
