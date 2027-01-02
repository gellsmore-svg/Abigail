"""Upgrade pause, installation bindings, and a checkpoint from the release before.

Lock order for a pause is the execution lock, then the journal lock. Never the reverse.
A claim or an external effect takes the execution lock and reads the barrier before it admits work.


The minds here are invented. Nothing reads or writes a person's own mind, and no model is called.
Pausing work, recording a folder and claiming execution are three different facts.
"""

import json
import shutil
import threading
from contextlib import contextmanager
from pathlib import Path

import pytest
from test_portability import repack
from test_tasks import ROOTS

from abigail import checkpoint, cognition, controls, exchange, exchange_cli, execution, refs, worker
from abigail.interactive import LocalMind

pytestmark = pytest.mark.skipif(
    not all(ROOTS.values()), reason="set ABIGAIL_M2_TIRZAH_ROOT, _KETURAH_ROOT and _JETHRO_ROOT"
)


@pytest.fixture
def mind(tmp_path, monkeypatch):
    monkeypatch.setenv("ABIGAIL_HOME", str(tmp_path / "home"))
    monkeypatch.setenv("ABIGAIL_PARTICIPANT", "Hana")
    monkeypatch.delenv("ABIGAIL_MIND", raising=False)
    local = LocalMind(tmp_path / "home" / "minds" / "garden")
    local.initialise(Path(ROOTS["TIRZAH"]), Path(ROOTS["KETURAH"]))
    from abigail import retention

    retention.configure(local, True, "running a community garden")
    return local


def _marker(place: Path, name: str, identity: str) -> None:
    place.mkdir(parents=True)
    for part in ("Inbox", "Outbox", "Receipts"):
        (place / part).mkdir()
    (place / "abigail-exchange.json").write_text(
        json.dumps({"format": "abigail.exchange-endpoint/1", "mind": {"name": name, "identity": identity}}) + "\n",
        encoding="utf-8",
    )


def test_a_chosen_action_is_not_admitted_after_the_pause(mind, monkeypatch):
    """Selection can win the race. Admission is checked again, and a pause is not execution authority."""
    worker.configure(mind, on=True, host="claude", think_a_day=1)
    one = worker.Worker(mind)
    claims = []
    monkeypatch.setattr(execution, "claim", lambda *args, **kwargs: claims.append(args))
    published = []
    monkeypatch.setattr("abigail.continuity.publish", lambda *args, **kwargs: published.append(args))
    looked = []

    def choose(_chosen):
        worker.upgrade_hold(mind)
        return ("think", "the beds")

    monkeypatch.setattr(one, "next", choose)
    monkeypatch.setattr(one, "_look", lambda: looked.append("before"))
    one.before, one.changed = one.signature(), True
    one.step()
    assert looked == ["before"] and claims == [] and published == []
    assert execution.standing(mind) == "active"
    assert worker.settings(mind)["paused"] is True
    held = worker.Journal(mind).read()["upgrade"]
    assert held["held"] is True and held["observed"] == "stopped"
    assert held["previous"] == {"on": True, "paused": False, "at_login": False}
    looked.clear()
    one.before, one.changed = one.signature(), True
    one.step()
    assert looked == [] and worker.Worker.next(one, worker.settings(mind)) is None


def test_an_unreadable_worker_is_not_recorded_as_stopped(mind, monkeypatch):
    def unreadable(_mind):
        return "indeterminate"

    monkeypatch.setattr(worker, "observed", unreadable)
    stopped = []
    monkeypatch.setattr(worker, "stop", lambda _mind: stopped.append(True))
    held = worker.upgrade_hold(mind)
    assert held["observed"] == "indeterminate" and held["after"] == "indeterminate"
    assert stopped == []
    assert "stopped" not in json.dumps({key: held[key] for key in ("observed", "after")})
    again = worker.upgrade_hold(mind)
    assert again["previous"]["paused"] is False  # a second look does not overwrite what was paused before


def test_a_cut_off_session_is_not_completion(mind):
    from test_tasks import keep, say, suggest

    from abigail import tasks

    tap = keep(mind, "The tap by the shed is off.")
    task = suggest(tasks.open_tasks(mind), turn=say(mind, "What next?"), evidence=[tap])["task"]
    with worker.Journal(mind).changing() as held:
        held["runs"].append({"id": "run-1", "at": 1, "kind": "work", "key": task, "ended": None, "why": None, "host": "claude", "tokens": 0, "seconds": 0})
    worker.upgrade_hold(mind)
    row = next(one for one in worker.Journal(mind).read()["runs"] if one["id"] == "run-1")
    assert row["why"] == "interrupted" and row["ended"] is not None
    assert "run-1" in worker.Journal(mind).read()["upgrade"]["interrupted"]
    assert tasks.open_tasks(mind).standing(task) == "suggested"


def test_release_starts_only_a_worker_that_was_running_and_still_authorised(mind, monkeypatch):
    started = []
    monkeypatch.setattr(worker, "start", lambda _mind: started.append(True) or {"status": "started"})
    monkeypatch.setattr(worker, "running", lambda _mind: False)
    worker.configure(mind, on=True, host="claude", think_a_day=1)
    worker.upgrade_hold(mind)
    released = worker.upgrade_release(mind)
    assert released["released"] is True and released["started"] is False and started == []
    assert worker.settings(mind)["paused"] is False and worker.settings(mind)["on"] is True
    assert not worker.Journal(mind).read()["upgrade"]["held"]
    worker.upgrade_hold(mind)
    execution.settle(mind, "inactive")
    with worker.Journal(mind).changing() as held:
        held["upgrade"]["observed"] = "running"
    refused = worker.upgrade_release(mind)
    assert refused["started"] is False and started == [] and execution.standing(mind) == "inactive"


def test_a_running_worker_that_was_paused_is_started_again_still_paused(mind, monkeypatch):
    """The exchange pause and the process are separate. A process that was running comes back, and the pause stays."""
    started = []
    monkeypatch.setattr(worker, "start", lambda _mind: started.append(True) or {"status": "started"})
    monkeypatch.setattr(worker, "running", lambda _mind: False)
    worker.configure(mind, on=True, paused=True, host="claude", think_a_day=1)
    worker.upgrade_hold(mind)
    with worker.Journal(mind).changing() as held:
        held["upgrade"]["observed"] = "running"
    released = worker.upgrade_release(mind)
    assert released["released"] is True and released["started"] is True and started == [True]
    assert worker.settings(mind)["on"] is True and worker.settings(mind)["paused"] is True
    assert execution.standing(mind) == "active"


def _working(mind, monkeypatch):
    """A worker that runs until it is stopped, without a process. What it does is listed."""
    at_work, did = {"runs": True}, []
    monkeypatch.setattr(worker, "observed", lambda _mind: "running" if at_work["runs"] else "stopped")
    monkeypatch.setattr(worker, "running", lambda _mind: at_work["runs"])
    monkeypatch.setattr(worker, "stop", lambda _mind: at_work.update(runs=False) or did.append("stop"))
    monkeypatch.setattr(worker, "start", lambda _mind: at_work.update(runs=True) or did.append("start") or {"status": "started"})
    worker.configure(mind, on=True, host="claude", think_a_day=1)
    return at_work, did


def _thinking(mind) -> dict:
    """One undertaking that is not finished, as a mind in use nearly always has."""
    from test_tasks import keep, say

    turn = say(mind, "Does the clay hold the water?")
    asked = keep(mind, "Does the clay hold the water?", "question", turn=turn)
    return cognition.Cognition(mind).begin(turn, "research", "Whether the clay holds the water", "It is open.", [asked])


def test_thinking_that_is_not_finished_does_not_keep_the_pause(mind, monkeypatch):
    """An undertaking is kept between sessions. It is recorded with the pause, and the worker that ran goes on afterwards."""
    _at_work, did = _working(mind, monkeypatch)
    open_one = _thinking(mind)
    held = worker.upgrade_hold(mind)
    assert held["uncertain"] == [] and held["after"] == "stopped"
    assert [row["id"] for row in held["in_flight"]] == [open_one["id"]] and held["in_flight"][0]["completed"] is False
    assert worker.upgrade_release(mind) == {"released": True, "started": True}
    assert did == ["stop", "start"] and worker.settings(mind)["paused"] is False and worker.upgrade_barrier(mind) is None
    assert cognition.Cognition(mind).listing()[0]["state"] == "under way"  # the pause did not finish it


def test_thinking_that_cannot_be_read_keeps_the_pause(mind, monkeypatch):
    _working(mind, monkeypatch)
    _thinking(mind)

    def unreadable(*_):
        raise OSError("gone")

    monkeypatch.setattr(cognition.Cognition, "listing", unreadable)
    held = worker.upgrade_hold(mind)
    assert "could not be read" in held["uncertain"][0]
    assert worker.upgrade_release(mind)["released"] is False


@pytest.mark.parametrize("since", ["left alone", "started again by its person"])
def test_a_pause_that_0_8_5_left_in_place_is_ended_by_the_next_upgrade(mind, monkeypatch, since):
    """0.8.5 kept a mind paused when any thinking was open. Its person may have started the worker since, which then took nothing up."""
    at_work, did = _working(mind, monkeypatch)
    _thinking(mind)
    at_work["runs"] = since != "left alone"
    with worker.Journal(mind).changing() as journal:
        journal["upgrade"] = {"id": "one", "phase": "paused", "held": True, "since": 1.0, "previous": {"on": True, "paused": False, "at_login": False}, "observed": "running", "after": "stopped",
                              "in_flight": [], "interrupted": [], "completed": ["recorded"], "uncertain": ["a cognitive session is still open, so it was not treated as stopped"]}
    worker.configure(mind, paused=since == "left alone")
    told = exchange_cli.check(mind)
    assert not told["ready"] and "held for an upgrade since 1970" in told["wrong"][0] and "digital-mind recover" in told["wrong"][0]
    assert exchange_cli._by_itself(worker.status(mind))[0] == "By itself: held for an upgrade"
    held = worker.upgrade_hold(mind)
    assert held["id"] == "one" and held["uncertain"] == [] and held["previous"]["paused"] is False
    assert did == ([] if since == "left alone" else ["stop"])  # what runs is stopped before the software changes, whatever an earlier record says
    assert worker.upgrade_release(mind) == {"released": True, "started": True}
    assert worker.settings(mind)["paused"] is False and not worker.status(mind)["held_for_upgrade"]


def test_a_worker_that_its_person_started_under_an_old_pause_goes_on_as_they_left_it(mind, monkeypatch):
    """An upgrade was killed after the pause. Its person resumed and started the worker, which did not run before."""
    at_work, did = _working(mind, monkeypatch)
    at_work["runs"] = False
    worker.configure(mind, on=False, paused=True)
    first = worker.upgrade_hold(mind)
    assert first["observed"] == "stopped" and first["uncertain"] == [] and worker.upgrade_hold(mind) == first
    worker.configure(mind, on=True, paused=False)
    at_work["runs"] = True
    held = worker.upgrade_hold(mind)
    assert did == ["stop"] and held["id"] == first["id"] and held["after"] == "stopped" and worker.settings(mind)["paused"]
    assert worker.upgrade_release(mind) == {"released": True, "started": True}
    assert worker.settings(mind)["on"] and not worker.settings(mind)["paused"]


def test_a_failed_binding_keeps_the_pause(mind, monkeypatch):
    started = []
    monkeypatch.setattr(worker, "start", lambda _mind: started.append(True))
    worker.configure(mind, on=True, host="claude", think_a_day=1)
    worker.upgrade_hold(mind)
    with worker.Journal(mind).changing() as held:
        held["upgrade"]["observed"] = "running"
    profile = json.loads(mind.profile.read_text(encoding="utf-8"))
    profile["exchanges"] = {"research": {"folder": "/no/such/drive/Research", "check_at_start": False, "resource": "exchange-fixed"}}
    mind.profile.write_text(json.dumps(profile), encoding="utf-8")
    before = {path.name for path in Path("/no/such/drive").glob("*")} if Path("/no/such/drive").exists() else set()
    released = worker.upgrade_release(mind)
    assert released["released"] is False and released["started"] is False and started == []
    assert worker.Journal(mind).read()["upgrade"]["held"] is True
    assert worker.settings(mind)["paused"] is True
    assert not Path("/no/such/drive/Research").exists()
    assert before == (set(Path("/no/such/drive").glob("*")) if Path("/no/such/drive").exists() else set())
    restored = worker.upgrade_restore(mind)
    assert restored["restored"] is True and restored["started"] is False
    assert worker.settings(mind)["paused"] is False and not worker.Journal(mind).read()["upgrade"]["held"]


def test_validation_does_not_touch_the_folder_or_confer_authority(mind, tmp_path):
    place = tmp_path / "Drive" / "Research"
    place.parent.mkdir()
    connected = exchange.connect(mind, place)
    assert connected["resource"].startswith("exchange-")
    marker = (place / "abigail-exchange.json").read_bytes()
    names = sorted(path.name for path in place.iterdir())
    binding = (mind.home / "exchange-bindings.json").read_bytes()
    checked = exchange.validate_bindings(mind)
    assert checked["ok"] is True and checked["bindings"][0]["folder"] == str(place.resolve())
    assert (place / "abigail-exchange.json").read_bytes() == marker
    assert sorted(path.name for path in place.iterdir()) == names
    assert (mind.home / "exchange-bindings.json").read_bytes() == binding
    assert execution.standing(mind) == "active"
    reached = exchange.reach(mind, "research")
    assert reached == place.resolve()
    assert (place / "abigail-exchange.json").read_bytes() == marker


def test_a_transported_profile_with_a_stale_path_fails_closed(mind, tmp_path):
    place = tmp_path / "Drive" / "Research"
    place.parent.mkdir()
    exchange.connect(mind, place)
    (mind.home / "exchange-bindings.json").unlink()
    profile = json.loads(mind.profile.read_text(encoding="utf-8"))
    profile["exchanges"]["research"]["folder"] = r"D:\Other Computer\Abigail Sync\Personal"
    mind.profile.write_text(json.dumps(profile), encoding="utf-8")
    checked = exchange.validate_binding(mind, "research")
    assert checked["ok"] is False
    assert "not there" in checked["problems"][0] or "not connected" in checked["problems"][0]
    assert not (Path("/mnt/d/Other Computer/Abigail Sync/Personal") / "abigail-exchange.json").exists()
    with pytest.raises(exchange.Unavailable, match="not there|not connected"):
        exchange.reach(mind, "research")


def test_the_same_folder_under_two_spellings_is_one_binding(mind, tmp_path, monkeypatch):
    """A Windows path and its WSL spelling are one folder. The test maps both onto one temporary directory."""
    place = tmp_path / "Personal"
    _marker(place, "garden", refs.instance(mind))
    windows = r"D:\Abigail Sync\Personal"
    monkeypatch.setattr(exchange, "located", lambda text: place if "Personal" in str(text) else Path(text))
    profile = json.loads(mind.profile.read_text(encoding="utf-8"))
    profile["exchanges"] = {"research": {"folder": windows, "check_at_start": False, "resource": "exchange-one"}}
    mind.profile.write_text(json.dumps(profile), encoding="utf-8")
    (mind.home / "exchange-bindings.json").write_text(
        json.dumps({"format": "abigail.exchange-bindings/1", "bindings": {"research": {"resource": "exchange-one", "folder": str(place)}}}) + "\n",
        encoding="utf-8",
    )
    checked = exchange.validate_binding(mind, "research")
    assert checked["ok"] is True and checked["resource"] == "exchange-one" and checked["folder"] == str(place)


def test_a_wrong_folder_or_a_second_reader_is_not_used(mind, tmp_path):
    place = tmp_path / "Drive" / "Research"
    place.parent.mkdir()
    exchange.connect(mind, place)
    other = tmp_path / "home" / "minds" / "other"
    other.mkdir()
    (other / "profile.json").write_text(
        json.dumps({"instance": "mind-other", "exchanges": {"research": {"folder": str(place)}}}),
        encoding="utf-8",
    )
    conflict = exchange.validate_binding(mind, "research")
    assert conflict["ok"] is False and "other" in conflict["problems"][0]
    assert not (other / "log").exists()
    (other / "profile.json").unlink()
    mark = json.loads((place / "abigail-exchange.json").read_text(encoding="utf-8"))
    mark["mind"] = {"name": "someone", "identity": "mind-someone"}
    (place / "abigail-exchange.json").write_text(json.dumps(mark), encoding="utf-8")
    wrong = exchange.validate_binding(mind, "research")
    assert wrong["ok"] is False and "nothing there was read" in wrong["problems"][0]
    assert json.loads((place / "abigail-exchange.json").read_text(encoding="utf-8"))["mind"]["identity"] == "mind-someone"


class Cut(Exception):
    """The process stopped at one named point of an upgrade."""


def _cut_at(monkeypatch, name: str) -> None:
    """Stop at one point, as a process death would, and leave the next call in this test to run on."""

    def point(found: str) -> None:
        if found == name:
            monkeypatch.setattr(worker, "_upgrade_point", lambda _found: None)
            raise Cut(name)

    monkeypatch.setattr(worker, "_upgrade_point", point)


def test_the_pause_is_recorded_under_the_execution_lock_before_the_journal(mind, monkeypatch):
    """Documented order: execution.lock, then state.lock. Never the reverse, or the two locks can deadlock.

    Setup may take the journal lock on its own. The assertion starts at the pause.
    """
    order = []
    held_now: list[str] = []
    real = worker.exclusive_lock

    @contextmanager
    def tracing(path):
        name = Path(path).name
        if name == "execution.lock" and "state.lock" in held_now:
            order.append("journal-then-execution")
        held_now.append(name)
        order.append(name)
        try:
            with real(path):
                yield
        finally:
            held_now.remove(name)

    monkeypatch.setattr(worker, "exclusive_lock", tracing)
    worker.configure(mind, on=True, host="claude", think_a_day=1)
    order.clear()
    held = worker.upgrade_hold(mind)
    assert order[0] == "execution.lock"
    assert order.index("execution.lock") < order.index("state.lock")
    assert "journal-then-execution" not in order
    assert held["phase"] == "paused" and held["held"] is True
    assert worker._held(mind.home / "execution.lock") is False  # the lock is not kept after the pause


def test_a_claim_cannot_be_allowed_after_the_barrier_is_written(mind, monkeypatch):
    """The pause runs, then the claim decides, under the same lock. No sleep."""
    worker.configure(mind, on=True, host="claude", think_a_day=1)
    original = execution.claim

    def claim_after_the_pause(target, effect):
        worker.upgrade_hold(target)
        return original(target, effect)

    monkeypatch.setattr(execution, "claim", claim_after_the_pause)
    monkeypatch.setattr(worker.Worker, "_upgrade_held", lambda self: False)
    result = worker.Worker(mind).do(("think", "the beds"), worker.settings(mind))
    assert result == {"why": "held for an upgrade", "admitted": False}
    assert not any(row.get("attempt") == "allowed" for row in execution.attempts(mind))


def test_pause_and_claim_take_one_lock(mind):
    """Both start together. One claim is either allowed or refused, and not both."""
    worker.configure(mind, on=True, host="claude", think_a_day=1)
    gate = threading.Barrier(2)

    def pause():
        gate.wait()
        worker.upgrade_hold(mind)

    def admit():
        gate.wait()
        try:
            execution.claim(mind, "think:the beds")
        except execution.Refused:
            pass

    threads = [threading.Thread(target=pause), threading.Thread(target=admit)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    attempts = execution.attempts(mind)
    allowed = [row for row in attempts if row.get("attempt") == "allowed" and row.get("effect") == "think:the beds"]
    refused = [row for row in attempts if row.get("attempt") == "refused" and row.get("why") == "held for an upgrade"]
    assert bool(allowed) ^ bool(refused)
    assert worker.upgrade_barrier(mind) is not None


def test_an_answer_is_not_sent_after_the_pause(mind):
    worker.upgrade_hold(mind)
    sent = []
    with pytest.raises(execution.Refused, match="held for an upgrade"):
        execution.perform(mind, "answer:garden:1", lambda: sent.append(True) or {"sent": True})
    assert sent == []
    assert not any(row.get("attempt") == "completed" for row in execution.attempts(mind))


def test_a_live_session_is_not_marked_finished_or_started_again(mind):
    """A lock that is still held means the external effect is uncertain. It is not replayed and it is not called finished."""
    import fcntl

    folder = mind.home / "exchange-worker"
    folder.mkdir(mode=0o700)
    lock = open(folder / "run.lock", "a")
    fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    try:
        with worker.Journal(mind).changing() as held:
            held["runs"].append(
                {"id": "run-live", "at": 1, "kind": "work", "key": "task-1", "ended": None, "why": None, "host": "claude", "tokens": 0, "seconds": 0}
            )
        record = worker.upgrade_hold(mind)
        row = next(one for one in worker.Journal(mind).read()["runs"] if one["id"] == "run-live")
        assert row["ended"] is None and row["why"] is None
        assert record["uncertain"]
        released = worker.upgrade_release(mind)
        assert released["released"] is False and released["started"] is False
        assert worker.upgrade_barrier(mind)["held"] is True
        assert worker.Journal(mind).read()["runs"][0]["id"] == "run-live"
    finally:
        fcntl.flock(lock.fileno(), fcntl.LOCK_UN)
        lock.close()


@pytest.mark.parametrize("point", ["before-record", "after-record", "while-stopping", "after-pause"])
def test_a_second_pause_keeps_the_original_record(mind, monkeypatch, point):
    worker.configure(mind, on=True, host="claude", think_a_day=1)
    _cut_at(monkeypatch, point)
    with pytest.raises(Cut):
        worker.upgrade_hold(mind)
    if point == "before-record":
        assert worker.upgrade_status(mind)["held"] is False
        assert worker.settings(mind)["paused"] is False
        held = worker.upgrade_hold(mind)
        assert held["previous"]["paused"] is False and held["after"] == "stopped" and held["id"]
        return
    recorded = worker.upgrade_status(mind)
    assert recorded["held"] is True and recorded["id"] and recorded["previous"]["paused"] is False
    if point == "after-record":
        assert worker.settings(mind)["paused"] is False
    again = worker.upgrade_hold(mind)
    assert again["id"] == recorded["id"] and again["since"] == recorded["since"]
    assert again["previous"] == recorded["previous"] and again["observed"] == recorded["observed"]
    assert again["after"] == "stopped" and not again["uncertain"]
    third = worker.upgrade_hold(mind)
    assert third["id"] == recorded["id"] and third["previous"] == recorded["previous"]


def test_a_restart_is_not_attempted_twice(mind, monkeypatch):
    calls = {"n": 0}

    def observe(_mind):
        calls["n"] += 1
        return "running" if calls["n"] == 1 else "stopped"

    monkeypatch.setattr(worker, "observed", observe)
    monkeypatch.setattr(worker, "stop", lambda _mind: None)
    started = []
    monkeypatch.setattr(worker, "start", lambda _mind: started.append(True) or {"status": "started"})
    worker.configure(mind, on=True, host="claude", think_a_day=1)
    worker.upgrade_hold(mind)
    _cut_at(monkeypatch, "during-resume")
    with pytest.raises(Cut):
        worker.upgrade_release(mind)
    assert started == []
    assert worker.upgrade_status(mind)["start_begun"] is True
    again = worker.upgrade_release(mind)
    assert started == [] and again["started"] is False and again["released"] is False
    assert worker.settings(mind)["paused"] is True and worker.upgrade_barrier(mind)["held"] is True
    assert worker.upgrade_status(mind)["previous"]["on"] is True


def test_a_legacy_installation_may_use_the_profile_folder(mind, tmp_path):
    place = tmp_path / "Drive" / "Research"
    _marker(place, "garden", refs.instance(mind))
    profile = json.loads(mind.profile.read_text(encoding="utf-8"))
    profile["exchanges"] = {"research": {"folder": str(place), "check_at_start": False, "resource": "exchange-legacy"}}
    mind.profile.write_text(json.dumps(profile), encoding="utf-8")
    assert not (mind.home / "exchange-bindings.json").exists()
    assert execution.standing(mind) == "active"
    checked = exchange.validate_binding(mind, "research")
    assert checked["ok"] is True and checked["folder"] == str(place.resolve())
    assert not (mind.home / "exchange-bindings.json").exists()
    assert json.loads((place / "abigail-exchange.json").read_text(encoding="utf-8"))["mind"]["identity"] == refs.instance(mind)


def test_a_restored_mind_does_not_use_a_profile_path_that_still_exists(mind, tmp_path):
    place = tmp_path / "Drive" / "Research"
    _marker(place, "garden", refs.instance(mind))
    marker = (place / "abigail-exchange.json").read_bytes()
    profile = json.loads(mind.profile.read_text(encoding="utf-8"))
    profile["exchanges"] = {"research": {"folder": str(place), "check_at_start": False, "resource": "exchange-carried"}}
    mind.profile.write_text(json.dumps(profile), encoding="utf-8")
    execution.settle(mind, "inactive")
    checked = exchange.validate_binding(mind, "research")
    assert checked["ok"] is False and "was not used" in checked["problems"][0]
    assert (place / "abigail-exchange.json").read_bytes() == marker
    with pytest.raises(exchange.Unavailable, match="was not used"):
        exchange.reach(mind, "research")
    assert execution.standing(mind) == "inactive"


def test_a_damaged_binding_does_not_fall_back_to_the_profile(mind, tmp_path):
    place = tmp_path / "Drive" / "Research"
    place.parent.mkdir()
    exchange.connect(mind, place)
    marker = (place / "abigail-exchange.json").read_bytes()
    (mind.home / "exchange-bindings.json").write_text("{", encoding="utf-8")
    checked = exchange.validate_binding(mind, "research")
    assert checked["ok"] is False and "cannot be read" in checked["problems"][0]
    assert "was not used" in checked["problems"][0]
    assert (place / "abigail-exchange.json").read_bytes() == marker
    assert (mind.home / "exchange-bindings.json").read_text(encoding="utf-8") == "{"
    with pytest.raises(exchange.Unavailable, match="cannot be read"):
        exchange.reach(mind, "research")


def test_a_backup_keeps_the_binding_on_this_installation_and_opens_a_prior_release(mind, tmp_path, monkeypatch):
    place = tmp_path / "Drive" / "Research"
    place.parent.mkdir()
    exchange.connect(mind, place)
    archive = tmp_path / "saved.tgz"
    controls.backup(mind, archive)
    import tarfile

    with tarfile.open(archive) as packed:
        assert "exchange-bindings.json" not in packed.getnames()
        described = json.loads(packed.extractfile("checkpoint.json").read())
    assert any(row["path"] == "exchange-bindings.json" and row["class"] == "machine-specific" for row in described["exclusions"])
    assert (mind.home / "exchange-bindings.json").is_file()
    monkeypatch.setenv("ABIGAIL_HOME", str(tmp_path / "other-home"))
    for release in checkpoint.PRIOR:
        prior = tmp_path / f"{release}.tgz"
        repack(archive, prior, lambda described, release=release: described.__setitem__("abigail", release))
        assert controls.restore(LocalMind(tmp_path / "other-home" / "minds" / f"from-{release}"), prior)["standing"] == "inactive"
        shutil.rmtree(tmp_path / "other-home")
    restored = controls.restore(LocalMind(tmp_path / "other-home" / "minds" / "copy"), archive)
    assert restored["standing"] == "inactive" and execution.standing(LocalMind(tmp_path / "other-home" / "minds" / "copy")) == "inactive"
    older = tmp_path / "older.tgz"
    repack(archive, older, lambda described: described.__setitem__("abigail", "0.7.0"))
    monkeypatch.setenv("ABIGAIL_HOME", str(tmp_path / "older-home"))
    with pytest.raises(ValueError, match="Nothing was changed"):
        controls.restore(LocalMind(tmp_path / "older-home" / "minds" / "older"), older)
