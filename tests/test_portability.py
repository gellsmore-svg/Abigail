"""Backup, restore and a move to another installation of the same version.

The minds here are invented. Nothing reads or writes a person's own mind. No model is called.
External effects are a function this test supplies, so a second call can be seen before any later
deduplication would hide it.
"""

import io
import json
import os
import tarfile
from pathlib import Path

import pytest
from test_tasks import ROOTS, keep, say, suggest

from abigail import controls, exchange, execution, minds, refs, tasks
from abigail.interactive import LocalMind
from abigail.worker import Journal, Worker

pytestmark = pytest.mark.skipif(
    not all(ROOTS.values()), reason="set ABIGAIL_M2_TIRZAH_ROOT, _KETURAH_ROOT and _JETHRO_ROOT"
)


def conversation() -> dict:
    return {
        "format": "abigail.exchange/1",
        "kind": "conversation",
        "id": "hull-1",
        "source": {"platform": "ChatGPT", "channel": "mobile voice"},
        "conversation": {"title": "The hull"},
        "participants": [
            {"id": "p", "name": "Hana", "role": "human"},
            {"id": "a", "name": "ChatGPT", "role": "assistant"},
        ],
        "contributions": [
            {"id": "1", "by": "p", "kind": "transcript", "text": "The hull is larch."},
            {"id": "2", "by": "a", "kind": "inference", "text": "It will rot at the stern."},
        ],
        "boundaries": {"may_leave_this_mind": False, "note": "This conversation stays in this mind."},
    }


def repack(source: Path, dest: Path, change) -> None:
    """A backup with its checkpoint altered, so a refusal can be told from a real one."""
    with tarfile.open(source, "r:gz") as archive:
        files = {
            name: archive.extractfile(name).read() for name in archive.getnames() if archive.extractfile(name)
        }
    described = json.loads(files["checkpoint.json"])
    change(described)
    files["checkpoint.json"] = (json.dumps(described, indent=2, ensure_ascii=False) + "\n").encode()
    with tarfile.open(dest, "w:gz") as archive:
        for name, data in sorted(files.items()):
            info = tarfile.TarInfo(name)
            info.size = len(data)
            archive.addfile(info, io.BytesIO(data))


def undertake(work, task, mind, promise, report, evidence):
    """One task, taken up and judged done, in the person's own words."""
    agreed = say(mind, promise)
    work.change(task, "undertake", "They agreed.", agreed, "speaker", quote=promise)
    told = say(mind, report)
    work.change(task, "done", "Reported.", told, "speaker", quote=report, found=report)
    work.change(task, "realised", "It holds.", told, "speaker", quote=report, found=report, evidence=evidence)
    return task


@pytest.fixture
def carried(tmp_path, monkeypatch):
    """A mind with history, a disagreement, a boundary, finished and waiting work, and one change the tasks have not followed."""
    monkeypatch.setenv("ABIGAIL_PARTICIPANT", "Hana")
    mind = LocalMind(tmp_path / "mind")
    mind.initialise(Path(ROOTS["TIRZAH"]), Path(ROOTS["KETURAH"]))
    from abigail import retention

    retention.configure(mind, True, "running a community garden")
    place = tmp_path / "exchange"
    exchange.connect(mind, place)
    (place / "Inbox" / "hull.json").write_text(json.dumps(conversation()), encoding="utf-8")
    assert exchange.take_in(mind)[0]["imported"]
    evidence = keep(mind, "The tap by the shed is off.")
    supports = keep(mind, "Watering waits on that tap.", relates=[{"key": evidence, "relation": "supports"}])
    conflict = keep(
        mind,
        "The tap has nothing to do with watering.",
        relates=[{"key": supports, "relation": "contradicts"}],
    )
    controls.correct(mind, supports, "Watering waited on that tap last week.")
    work = tasks.open_tasks(mind)
    pending = suggest(work, "Check the gate.", turn=say(mind, "What about the gate?"), evidence=[evidence])[
        "task"
    ]
    bench = keep(mind, "The bench was oiled in May.")
    finished = suggest(work, "Oil the bench.", turn=say(mind, "The bench is next."), evidence=[bench])["task"]
    undertake(work, finished, mind, "I'll oil the bench.", "The bench is oiled.", ["this turn"])
    waiting = suggest(work, "Turn the tap on.", turn=say(mind, "And the tap?"), evidence=[evidence])["task"]
    undertake(work, waiting, mind, "I'll turn the tap.", "The tap runs.", [evidence])
    controls.correct(mind, evidence, "The tap by the shed was off.")
    assert waiting in work.catch_up()
    controls.correct(mind, evidence, "The tap by the shed is off again.")
    assert work.behind() > 0
    sent = []
    assert execution.perform(mind, "letter:1", lambda: sent.append("sent") or {"sent": True})["sent"] is True
    with Journal(mind).changing() as held:
        held["runs"].append({"id": "read-hull", "kind": "read", "key": "hull-1", "why": None, "at": 0})
    return {
        "mind": mind,
        "work": work,
        "place": place,
        "evidence": evidence,
        "supports": supports,
        "conflict": conflict,
        "pending": pending,
        "finished": finished,
        "waiting": waiting,
        "sent": sent,
    }


def test_a_backup_leaves_the_mind_and_a_failed_copy_does_not_say_it_was_saved(carried, tmp_path, monkeypatch):
    mind = carried["mind"]
    before = (mind.log / "records.jsonl").read_bytes()
    tasks_before = (mind.home / "tasks" / "records.jsonl").read_bytes()
    cared = [row["what"] for row in minds.cared(mind)]
    archive = tmp_path / "saved.tgz"
    publish = controls._publish

    def fail(partial, target, raw):
        raise OSError(28, "No space left on device")

    monkeypatch.setattr(controls, "_publish", fail)
    with pytest.raises(OSError):
        controls.backup(mind, archive)
    assert not archive.exists() and not Path(str(archive) + ".partial").exists()
    assert [row["what"] for row in minds.cared(mind)] == cared
    assert (mind.log / "records.jsonl").read_bytes() == before

    monkeypatch.setattr(controls, "_publish", publish)
    saved = controls.backup(mind, archive)
    assert saved["status"] == "saved" and saved["note"].endswith("unencrypted.")
    assert (mind.log / "records.jsonl").read_bytes() == before
    assert (mind.home / "tasks" / "records.jsonl").read_bytes() == tasks_before
    assert execution.standing(mind) == "active"
    if os.name == "posix":
        assert archive.stat().st_mode & 0o077 == 0
    with tarfile.open(archive) as packed:
        names = set(packed.getnames())
        described = json.loads(packed.extractfile("checkpoint.json").read())
    assert "log/index.sqlite" not in names and "log/recall.sqlite" not in names
    assert "checkpoint.json" in names and "exchange-worker/state.json" in names
    assert described["format"] == "abigail.checkpoint/1"
    assert described["stores"]["jethro_consumed"]["recorded"] is True
    assert described["stores"]["jethro_consumed"]["position"] == carried["work"]._followed()
    assert described["stores"]["cognitive_log"]["commit"]
    assert described["confidentiality"].startswith("This archive is not encrypted.")
    assert any(row["class"] == "derived" for row in described["exclusions"])
    assert any(row["class"] == "recoverable-external" for row in described["exclusions"])
    execution.claim(mind, "still-here")


def test_a_copy_opens_where_no_folder_for_minds_exists_yet(carried, tmp_path):
    """An upgrade looks at a copy in a fresh folder. The directory of minds is not there until this brings it back."""
    archive = tmp_path / "saved.tgz"
    controls.backup(carried["mind"], archive)
    dest = LocalMind(tmp_path / "fresh" / "minds" / "brought")
    restored = controls.restore(dest, archive)
    assert restored["standing"] == "inactive"
    assert (dest.log / "records.jsonl").read_bytes() == (carried["mind"].log / "records.jsonl").read_bytes()


def test_a_restored_copy_keeps_the_mind_and_does_not_claim_its_work(carried, tmp_path):
    mind, archive = carried["mind"], tmp_path / "saved.tgz"
    controls.backup(mind, archive)
    log, task_log = (
        (mind.log / "records.jsonl").read_bytes(),
        (mind.home / "tasks" / "records.jsonl").read_bytes(),
    )
    dest = LocalMind(tmp_path / "elsewhere")
    restored = controls.restore(dest, archive)
    assert restored["standing"] == "inactive" and restored["positions_recorded"] is True
    assert restored["indexes"]["checked"] is True
    assert (dest.log / "records.jsonl").read_bytes() == log
    assert (dest.home / "tasks" / "records.jsonl").read_bytes() == task_log
    assert refs.instance(dest) == refs.instance(mind)
    assert (
        controls.show(dest, carried["supports"])["earlier"][0]["statement"] == "Watering waits on that tap."
    )
    assert controls.show(dest, carried["conflict"])["statement"].startswith("The tap has nothing")
    assert exchange.conversations(dest)[0]["may_leave"] is False
    assert (dest.log / "recall.sqlite").is_file() and not (dest.home / "Inbox").exists()
    assert (
        json.loads((dest.home / "exchange-worker" / "state.json").read_text())["runs"][0]["id"] == "read-hull"
    )
    there = tasks.open_tasks(dest)
    assert there.behind() == carried["work"].behind() > 0
    assert there.standing(carried["waiting"]) == carried["work"].standing(carried["waiting"])
    control, followed = carried["work"].catch_up(), there.catch_up()
    assert control == followed
    assert there.behind() == 0
    for task in (carried["pending"], carried["finished"], carried["waiting"]):
        left, right = there.describe(task, full=True), carried["work"].describe(task, full=True)
        assert left["standing"] == right["standing"]
        assert left["rests_on"] == right["rests_on"]
        assert left.get("reconsider_because") == right.get("reconsider_because")
    with pytest.raises(execution.Refused):
        execution.perform(dest, "letter:1", lambda: carried["sent"].append("again") or {"sent": True})
    assert carried["sent"] == ["sent"]
    refused = [row["attempt"] for row in execution.attempts(dest) if row["effect"] == "letter:1"]
    assert refused[-2:] == ["claim", "refused"]
    controls.activate(dest, recovery=True)
    again = execution.perform(dest, "letter:1", lambda: carried["sent"].append("again") or {"sent": True})
    assert again["status"] == "already" and carried["sent"] == ["sent"]
    done = [row["attempt"] for row in execution.attempts(dest) if row["effect"] == "letter:1"]
    assert done[-2:] == ["claim", "duplicate"]
    assert execution.standing(mind) == "active"


def test_a_damaged_backup_is_refused_and_the_source_keeps_its_authority(carried, tmp_path):
    mind, archive = carried["mind"], tmp_path / "saved.tgz"
    before = (mind.log / "records.jsonl").read_bytes()
    controls.backup(mind, archive)
    broken = tmp_path / "broken.tgz"
    broken.write_bytes(archive.read_bytes()[:40])
    foreign = tmp_path / "foreign.tgz"
    repack(archive, foreign, lambda described: described.__setitem__("abigail", "0.0.0"))
    altered = tmp_path / "altered.tgz"
    repack(
        archive,
        altered,
        lambda described: described["files"]["log/records.jsonl"].__setitem__("sha256", "0" * 64),
    )
    for bad in (broken, foreign, altered):
        dest = LocalMind(tmp_path / f"restored-{bad.stem}")
        with pytest.raises(ValueError):
            controls.restore(dest, bad)
        assert not dest.home.exists() or not any(dest.home.iterdir())
    assert (mind.log / "records.jsonl").read_bytes() == before
    assert execution.standing(mind) == "active"
    execution.claim(mind, "still-mine")
    claims = [row["attempt"] for row in execution.attempts(mind) if row["effect"] == "still-mine"]
    assert claims == ["claim", "allowed"]


def test_a_move_hands_over_and_a_restart_lets_only_the_destination_claim_work(carried, tmp_path):
    mind = carried["mind"]
    dest = LocalMind(tmp_path / "other-installation")
    moved = controls.migrate(mind, tmp_path / "move.tgz", dest)
    assert moved["status"] == "moved"
    assert tasks.open_tasks(LocalMind(dest.home)).behind() == 0
    assert execution.standing(LocalMind(mind.home)) == "handed-over"
    assert execution.standing(LocalMind(dest.home)) == "active"
    with pytest.raises(ValueError, match="handed this mind over"):
        controls.activate(LocalMind(mind.home), recovery=True)
    with pytest.raises(execution.Refused):
        execution.claim(LocalMind(mind.home), "work:gate")
    execution.claim(LocalMind(dest.home), "work:gate")
    source_attempts = [
        row["attempt"] for row in execution.attempts(LocalMind(mind.home)) if row["effect"] == "work:gate"
    ]
    destination_attempts = [
        row["attempt"] for row in execution.attempts(LocalMind(dest.home)) if row["effect"] == "work:gate"
    ]
    assert source_attempts == ["claim", "refused"]
    assert destination_attempts[:2] == ["claim", "allowed"]
    calls = []
    with pytest.raises(execution.Refused):
        execution.perform(LocalMind(mind.home), "letter:1", lambda: calls.append("source") or {"sent": True})
    assert (
        execution.perform(LocalMind(dest.home), "letter:1", lambda: calls.append("dest") or {"sent": True})[
            "status"
        ]
        == "already"
    )
    assert calls == []


def test_neither_installation_claims_work_if_the_move_stops_after_the_handover(carried, tmp_path):
    mind = carried["mind"]
    archive, dest = tmp_path / "half.tgz", LocalMind(tmp_path / "waiting")
    controls.backup(mind, archive)
    controls.restore(dest, archive)
    execution.settle(mind, "handed-over", because="migration", archive=archive.name)
    with pytest.raises(execution.Refused):
        execution.claim(LocalMind(mind.home), "work:half")
    with pytest.raises(execution.Refused):
        execution.claim(LocalMind(dest.home), "work:half")
    controls._activate(dest, because="migration")
    execution.claim(LocalMind(dest.home), "work:half")
    with pytest.raises(execution.Refused):
        execution.claim(LocalMind(mind.home), "work:half-again")


def test_the_worker_records_the_attempt_before_it_does_the_work(carried, monkeypatch):
    mind = carried["mind"]
    archive_home = mind.home.parent / "saved-for-worker.tgz"
    controls.backup(mind, archive_home)
    dest = LocalMind(mind.home.parent / "worker-dest")
    controls.restore(dest, archive_home)
    started = []
    worker = Worker(
        dest, session=lambda **kwargs: started.append(kwargs) or {"id": "x", "why": None, "said": ""}
    )
    assert worker.do(("read", "hull-1"), {})["why"] == "not authorised"
    assert started == []
    attempts = [row["attempt"] for row in execution.attempts(dest) if row["effect"] == "read:hull-1"]
    assert attempts == ["claim", "refused"]

    worker._row = lambda key: {"key": key, "revision": 4}
    monkeypatch.setattr(
        "abigail.briefing.send_answer", lambda *args, **kwargs: started.append("sent") or {"sent": True}
    )
    monkeypatch.setattr("abigail.exchange.receipts", lambda *args, **kwargs: None)
    assert worker._answer("hull-1", {"returns": "folder", "never": ()})["why"] == "not authorised"
    assert "sent" not in started
    controls.activate(dest, recovery=True)
    assert worker._answer("hull-1", {"returns": "folder", "never": ()})["sent"] is True
    assert worker._answer("hull-1", {"returns": "folder", "never": ()})["status"] == "already"
    assert started.count("sent") == 1
    sent = [row["attempt"] for row in execution.attempts(dest) if row["effect"] == "answer:hull-1:4"]
    assert sent == ["claim", "refused", "claim", "completed", "claim", "duplicate"]
