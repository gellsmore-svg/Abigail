"""Several independent minds, the hosts that reach them, and what a person reports. Real suppliers throughout."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
from test_tasks import keep, say, suggest

from abigail import (
    controls,
    everyday,
    hosts,
    installer,
    interactive,
    minds,
    refs,
    retention,
    suppliers,
    tasks,
    view,
)
from abigail.interactive import LocalMind

ROOTS = {name: os.environ.get(f"ABIGAIL_M2_{name.upper()}_ROOT") for name in suppliers.RUNTIME}
pytestmark = pytest.mark.skipif(not all(ROOTS[name] for name in ROOTS if name != "jethro"), reason="set the ABIGAIL_M2_*_ROOT variables")
with_tasks = pytest.mark.skipif(not ROOTS["jethro"], reason="set ABIGAIL_M2_JETHRO_ROOT")


@pytest.fixture
def home(tmp_path, monkeypatch):
    monkeypatch.setattr(installer, "fetch_all", lambda names, place, missing: {name: Path(ROOTS[name]) for name in names if ROOTS[name]})
    monkeypatch.setenv("ABIGAIL_HOME", str(tmp_path / "home"))
    monkeypatch.setenv("ABIGAIL_PARTICIPANT", "Hana")
    monkeypatch.delenv("ABIGAIL_MIND", raising=False)
    return tmp_path


def run(capsys, *arguments):
    interactive.main(list(arguments))
    return capsys.readouterr().out


def begin(name, domain="The garden", **rest):
    everyday.new(name, domain, "Hana", **rest)
    return LocalMind(minds.place(name))


@with_tasks
def test_two_minds_share_nothing(home):
    one, other = begin("garden"), begin("work", "My paid work")
    key = keep(one, "The tap by the shed is off.")
    task = suggest(tasks.open_tasks(one), "Open the tap.", ["speaker"], say(one, "Go on."), evidence=[key])["task"]
    assert refs.instance(one) != refs.instance(other)
    assert other.recall("tap shed")["candidates"] == [] and retention.retained(other) == [] and not tasks.begun(other)
    # The same key asked of the wrong mind is refused, also when that mind has something under the same key.
    same = keep(other, "The tap by the shed is off.")
    assert same == key
    seen = view.View(other).look(refs.of(one, "memory", key))
    assert seen["current"] is None and "The tap" not in json.dumps(seen)
    with pytest.raises(ValueError):
        controls.correct(other, refs.of(one, "memory", key), "It is on.")
    with pytest.raises(ValueError):
        tasks.open_tasks(other).change(refs.of(one, "task", task, service="jethro"), "decline", "No.", None, "speaker", by_hand="here")
    assert controls.show(other, key)["statement"] == "The tap by the shed is off."


def test_which_mind_opens_is_chosen_and_shown(home, capsys, monkeypatch):
    assert "no mind here yet" in run(capsys, "minds")
    begin("garden")
    assert minds.place().name == "garden"
    said = everyday.new("work", "My paid work", "Hana")
    assert not said["opens_by_default"] and "abigail use work" in said["next"] and minds.place().name == "garden"
    assert "Digital Mind: work, with Hana. It may remember: My paid work" in run(capsys, "use", "work")
    listed = run(capsys, "minds")
    assert "* work  (opens by default)" in listed and "  garden" in listed
    assert minds.place("garden").name == "garden" and minds.place(str(home / "x")) == home / "x"
    with pytest.raises(SystemExit, match="no mind called gardn. Here: garden, work"):
        interactive.main(["--mind", "gardn", "journal"])
    (minds.base() / "selected").unlink()
    with pytest.raises(SystemExit, match="Choose one with 'abigail use NAME'"):
        interactive.main(["journal"])
    with pytest.raises(ValueError, match="already something called work"):
        everyday.new("work", "x")
    for wrong in ("../work", "Work", "con", "", "a" * 41):
        with pytest.raises(ValueError, match="1 to 40"):
            everyday.new(wrong, "x")
    done = subprocess.run(LocalMind(minds.place("work")).command("hook"), text=True, capture_output=True,
                          input=json.dumps({"hook_event_name": "SessionStart", "session_id": "s"}))
    told = json.loads(done.stdout)
    assert told["systemMessage"].startswith("Digital Mind: work") and "called 'work'" in told["hookSpecificOutput"]["additionalContext"]


def test_a_copy_brought_back_is_the_same_mind_and_a_new_one_is_not(home, tmp_path, capsys):
    mind = begin("garden")
    key = keep(mind, "The tap by the shed is off.")
    controls.backup(mind, tmp_path / "copy.tgz")
    with pytest.raises(SystemExit, match="a copy of the mind called garden, which is here already"):
        interactive.main(["restore", str(tmp_path / "copy.tgz"), "--as", "second"])
    assert list(minds.known()) == ["garden"] and not (minds.base() / "minds" / "second").exists()
    (mind.home / "profile.json").rename(tmp_path / "aside.json")  # the present one is moved out of the way
    run(capsys, "restore", str(tmp_path / "copy.tgz"), "--as", "again")
    again = LocalMind(minds.place("again"))
    assert refs.instance(again) == json.loads((tmp_path / "aside.json").read_text())["instance"] and controls.show(again, key)["statement"].startswith("The tap")
    assert [row["what"] for row in minds.cared(again)] == ["begun", "saved", "brought back"]


def test_only_a_trial_can_be_deleted_by_command(home, capsys):
    real, trial = begin("garden"), begin("try", trial=True)
    with pytest.raises(SystemExit, match="not begun as a trial"):
        interactive.main(["discard", "garden"])
    if sys.platform == "win32":  # Windows keeps what is open
        trial.recall("anything")
        with pytest.raises(SystemExit, match="still open somewhere.*Nothing was deleted"):
            interactive.main(["discard", "try"])
        assert trial.recall("anything")["candidates"] == [] and "try" in minds.known()
        return
    run(capsys, "discard", "try")
    assert real.profile.exists() and not trial.home.exists()


def test_a_sealed_supplier_needs_no_git_and_notices_a_change(tmp_path, monkeypatch):
    root = tmp_path / "thing"
    (root / "src" / "thing").mkdir(parents=True)
    (root / "src" / "thing" / "a.py").write_text("one = 1\n")
    (root / suppliers.SEAL).write_text(json.dumps({"revision": "abc", "digest": suppliers.digest(root / "src")}))
    (root / "src" / "__pycache__").mkdir()
    (root / "src" / "__pycache__" / "a.pyc").write_bytes(b"compiled")
    assert suppliers.state(root) == ("abc", True)
    (root / "src" / "thing" / "b.py").write_text("")
    assert suppliers.state(root) == ("abc", False)
    with monkeypatch.context() as patched:  # a mind is opened hundreds of times in one look, so that must not read every file
        patched.setattr(suppliers, "digest", lambda source: pytest.fail("the source was read"))
        assert suppliers.at(root) == "abc"


def test_kiro_is_connected_through_its_documented_files(home, tmp_path, capsys):
    mind, project = begin("work", "My paid work"), tmp_path / "project"
    keep(mind, "The release goes out on Thursday.")
    (project / ".kiro" / "settings").mkdir(parents=True)
    (project / ".kiro" / "settings" / "mcp.json").write_text(json.dumps({"mcpServers": {"theirs": {"command": "x"}}, "powers": 1}))
    run(capsys, "--mind", "work", "kiro", "--project", str(project), "--ask-afterwards")
    servers = json.loads((project / ".kiro" / "settings" / "mcp.json").read_text())
    assert servers["mcpServers"]["theirs"] == {"command": "x"} and servers["powers"] == 1
    assert (project / ".kiro" / "steering" / "abigail.md").read_text().startswith("---\ninclusion: always\n---\n")
    hooks = {row["trigger"]: row["action"]["command"] for row in json.loads((project / ".kiro" / "hooks" / "abigail.json").read_text())["hooks"]}

    def hook(trigger, environment=None, **event):  # as Kiro runs it: a shell, the project's folder, and the event on standard input
        clean = {name: value for name, value in os.environ.items() if name != "ABIGAIL_PARTICIPANT"}
        done = subprocess.run(hooks[trigger], shell=True, cwd=project, text=True, capture_output=True, env={**clean, **(environment or {})},
                              input=json.dumps({"hook_event_name": trigger, "cwd": str(project), **event}))
        assert done.returncode == 0, done.stderr  # anything else would block the person's message in the editor
        return done.stdout.strip()

    assert "called 'work'" in hook("SessionStart", session_id="k1")
    given = hook("UserPromptSubmit", session_id="k1", prompt="When does the release go out?")
    assert "Thursday" in given and "current speaker is Hana" in given
    asked = json.loads(hook("Stop", session_id="k1"))
    assert asked["decision"] == "block" and "Now settle what this turn leaves to retain" in asked["reason"]
    assert hook("Stop", session_id="k1") == ""  # asked once, so that Kiro does not go round in circles
    assert "Thursday" in hook("UserPromptSubmit", {"USER_PROMPT": "When does the release go out?"})  # the editor, which names no session

    server = servers["mcpServers"]["abigail"]
    calls = [{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "k", "version": "1"}}},
             {"jsonrpc": "2.0", "method": "notifications/initialized"}, {"jsonrpc": "2.0", "id": 2, "method": "tools/list"}]
    said = subprocess.run([server["command"], *server["args"]], text=True, capture_output=True, input="".join(json.dumps(row) + "\n" for row in calls),
                          env={**os.environ, **server["env"]})
    names = {tool["name"] for tool in json.loads(said.stdout.splitlines()[-1])["result"]["tools"]}
    assert {"abigail.recall", "abigail.retain"} <= names and ("abigail.task_suggest" in names) == bool(ROOTS["jethro"])

    run(capsys, "--mind", "work", "kiro", "--project", str(project), "--remove")
    assert json.loads((project / ".kiro" / "settings" / "mcp.json").read_text()) == {"mcpServers": {"theirs": {"command": "x"}}, "powers": 1}
    assert not (project / ".kiro" / "hooks" / "abigail.json").exists()


def test_a_report_is_about_abigail_and_carries_nothing_from_the_mind(home, capsys):
    mind = begin("garden")
    key = keep(mind, "The tap by the shed is off.")
    before = (mind.log / "records.jsonl").read_bytes()
    run(capsys, "report", "kept-needlessly", "I only said it in passing.", "--about", refs.of(mind, "memory", key))
    assert view.View(mind).report("slow", "The first message took ages.")["speed"]["messages"] == 1
    assert (mind.log / "records.jsonl").read_bytes() == before
    text = run(capsys, "reports")
    assert "I only said it in passing. About a memory." in text and "## slow (1)" in text and key not in text and "tap" not in text
    with pytest.raises(SystemExit):
        interactive.main(["report", "slow", " "])


def test_the_view_says_which_mind_it_is_and_whether_its_parts_are_there(home):
    mind = begin("garden")
    said = view.View(mind).hello()
    assert said["name"] == "garden" and said["instances"]["abigail"] == [refs.instance(mind)]
    parts = {row["name"]: row for row in said["components"]}
    assert parts["tirzah"]["available"] and parts["jethro"]["available"] == bool(ROOTS["jethro"])
    profile = json.loads(mind.profile.read_text())
    mind.profile.write_text(json.dumps({**profile, "suppliers": {**profile["suppliers"], "milcah": "/nowhere"}}))
    parts = {row["name"]: row for row in view.View(mind).hello()["components"]}
    assert parts["milcah"]["why"] == "It cannot be read." and parts["tirzah"]["available"]


def test_the_commands_a_host_is_given_name_this_program(monkeypatch, tmp_path):
    assert hosts.program()[0] == sys.executable
    monkeypatch.setattr(suppliers, "bundled", lambda: {"tirzah": tmp_path})
    monkeypatch.setattr(hosts, "ENTRY", tmp_path / "versions" / "1")
    assert hosts.program()[-1] == str(tmp_path / "versions" / "1" / "abigail.py")
    assert hosts.program(lasting=True) == hosts.program()  # a folder that was only unpacked has no lasting place
    (tmp_path / "current").mkdir()
    assert hosts.program(lasting=True)[-1] == str(tmp_path / "current" / "abigail.py")


def test_kiro_is_given_whole_lines_that_fit(monkeypatch):
    lines = ["Who is speaking.", "A" * 1500, "B" * 1400, "C" * 900, "last"]
    given = hosts.for_kiro({"hook_event_name": "UserPromptSubmit"}, "\n".join(lines))
    assert len(given) <= hosts.KIRO_ROOM and given.splitlines() == [lines[0], lines[1], lines[3], lines[4], hosts.MORE]
    assert hosts.for_kiro({"hook_event_name": "UserPromptSubmit"}, "short") == "short"


@pytest.mark.skipif(sys.platform != "win32", reason="this is how Windows is locked")
def test_locking_leaves_nothing_behind(tmp_path):
    """The process that works by itself locks its records many thousand times a day. ctypes keeps every pointer type that was ever made."""
    import _ctypes

    from abigail import windows

    with open(tmp_path / "a.lock", "w") as held:
        windows.flock(held, windows.LOCK_EX)
        before = len(_ctypes._pointer_type_cache)
        for _ in range(50):
            windows.flock(held, windows.LOCK_UN)
            windows.flock(held, windows.LOCK_EX)
        assert len(_ctypes._pointer_type_cache) == before
