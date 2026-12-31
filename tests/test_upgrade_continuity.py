"""Upgrade pause, installation bindings, and a checkpoint from the release before.

The minds here are invented. Nothing reads or writes a person's own mind, and no model is called.
Pausing work, recording a folder and claiming execution are three different facts.
"""

import json
from pathlib import Path

import pytest
from test_portability import repack
from test_tasks import ROOTS

from abigail import controls, exchange, execution, refs, worker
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
    monkeypatch.setattr("abigail.__version__", "0.8.5")
    restored = controls.restore(LocalMind(tmp_path / "other-home" / "minds" / "copy"), archive)
    assert restored["standing"] == "inactive" and execution.standing(LocalMind(tmp_path / "other-home" / "minds" / "copy")) == "inactive"
    older = tmp_path / "older.tgz"
    repack(archive, older, lambda described: described.__setitem__("abigail", "0.7.0"))
    monkeypatch.setenv("ABIGAIL_HOME", str(tmp_path / "older-home"))
    with pytest.raises(ValueError, match="Nothing was changed"):
        controls.restore(LocalMind(tmp_path / "older-home" / "minds" / "older"), older)
