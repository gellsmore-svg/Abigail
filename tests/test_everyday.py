"""The short path a person actually uses: set up, open a host, read back, update."""

import json
import os
import tomllib
from pathlib import Path

import pytest

from abigail import (
    everyday,
    hosts,
    installer,
    interactive,
    minds,
    native_cognition,
    overview,
    retention,
    suppliers,
)
from abigail.interactive import LocalMind

ROOTS = {name: os.environ.get(f"ABIGAIL_M2_{name.upper()}_ROOT") for name in suppliers.RUNTIME}
NEEDED = {name: root for name, root in ROOTS.items() if "may_be_missing" not in suppliers.MANIFEST[name]}
pytestmark = pytest.mark.skipif(not all(NEEDED.values()), reason="set the five ABIGAIL_M2_*_ROOT variables")


@pytest.fixture
def mind(tmp_path, monkeypatch):
    fetched = []

    def fetch_all(names, place, missing):
        fetched.extend(place(name).name for name in names)
        return {name: Path(ROOTS[name]) for name in names if ROOTS[name]}

    monkeypatch.setattr(installer, "fetch_all", fetch_all)
    monkeypatch.setenv("ABIGAIL_HOME", str(tmp_path / "home"))
    monkeypatch.delenv("ABIGAIL_MIND", raising=False)
    monkeypatch.delenv("ABIGAIL_PARTICIPANT", raising=False)
    local = LocalMind(minds.place())
    local.fetched = fetched
    return local


def say(mind, prompt, session="s", turn="t"):
    mind.event({"hook_event_name": "UserPromptSubmit", "session_id": session, "turn_id": turn, "prompt": prompt})
    (path,) = [p for p in (mind.home / "turns").glob("*.json") if json.loads(p.read_text())["session"] == session]
    return json.loads(path.read_text())["handle"]


def test_setup_then_update_keeps_memory_domain_and_name(mind, monkeypatch, capsys):
    with pytest.raises(ValueError, match="--domain"):
        everyday.setup(mind)
    assert not mind.profile.exists()
    first = everyday.setup(mind, domain="Harbour study", participant="Rowan")
    assert (first["status"], first["retention"], first["participant"]) == ("created", True, "Rowan")
    assert set(mind.fetched) == {f"{name}-{suppliers.revision(name)[:12]}" for name in suppliers.RUNTIME}
    monkeypatch.setenv("ABIGAIL_PARTICIPANT", "Rowan")
    turn = say(mind, "The east berth silts up every March.")
    kept = retention.retain(mind, "The east berth silts up every March.", "experience", "speaker",
                            {"consequentiality": "Limits spring access."}, turn=turn,
                            quote="The east berth silts up every March.")
    assert kept["status"] == "retained"
    second = everyday.setup(mind)
    assert (second["status"], second["domain"], second["participant"]) == ("updated", "Harbour study", "Rowan")
    interactive.main(["journal"])
    shown = capsys.readouterr().out
    assert "experience, Rowan" in shown and "silts up every March" in shown


def test_a_mind_works_without_jethro_and_says_what_is_missing(mind, monkeypatch):
    monkeypatch.delenv("ABIGAIL_M2_JETHRO_ROOT", raising=False)

    def fetch_all(names, place, missing):
        missing["jethro"] = "It was refused."
        return {name: Path(NEEDED[name]) for name in NEEDED}

    monkeypatch.setattr(installer, "fetch_all", fetch_all)
    made = everyday.setup(mind, domain="gardening")
    assert "keeps no tasks" in made["without"] and "It was refused." in made["without"] and "jethro" not in made["suppliers"]
    assert "task_" not in retention.guidance(mind)
    retention.retain(mind, "The tap is off.", "experience", "speaker", {"consequentiality": "No water."},
                     turn=say(mind, "The tap is off."), quote="The tap is off.")

    def hear(mind, prompt):
        return mind.event({"hook_event_name": "UserPromptSubmit", "session_id": prompt, "turn_id": "t", "prompt": prompt})

    assert "The tap is off." in hear(mind, "Is the tap on?")
    assert "tap" in json.dumps(overview.now(mind))
    (mind.home / "tasks").mkdir()
    (mind.home / "tasks" / "records.jsonl").touch()  # a mind that came from a place with Jethro
    assert "cannot be read, because Jethro is not installed" in hear(mind, "What is on my plate?")


def test_a_minds_own_suppliers_win_inside_its_tool_server(mind, monkeypatch):
    everyday.setup(mind, domain="Harbour study")
    monkeypatch.setenv("ABIGAIL_M2_MILCAH_ROOT", "/elsewhere")
    everyday.export_roots(mind)
    assert os.environ["ABIGAIL_M2_MILCAH_ROOT"] == "/elsewhere"
    everyday.export_roots(mind, replace=True)
    assert os.environ["ABIGAIL_M2_MILCAH_ROOT"] == ROOTS["milcah"]


def test_update_does_not_turn_retention_back_on(mind):
    everyday.setup(mind, domain="Harbour study")
    retention.configure(mind, False)
    assert everyday.setup(mind)["retention"] is False


def test_claude_command_attaches_every_capability_and_passes_arguments(mind, monkeypatch):
    with pytest.raises(ValueError, match="abigail setup"):
        everyday.claude_command(mind) if mind.profile.exists() else everyday._ready(mind)
    everyday.setup(mind, domain="Harbour study", participant="Rowan")
    ran = {}
    monkeypatch.setattr(hosts, "start", lambda args, env: ran.update(file=args[0], args=args, env=env))
    interactive.main(["claude", "-p", "What limits spring access?", "--model", "opus"])
    assert ran["file"] == "claude" and ran["args"][-4:] == ["-p", "What limits spring access?", "--model", "opus"]
    assert ran["env"]["ABIGAIL_PARTICIPANT"] == "Rowan"
    options = dict(item.split("=", 1) for item in ran["args"][1:-4])
    server = json.loads(Path(options["--mcp-config"]).read_text())["mcpServers"]["abigail"]
    assert {"--mahalath-root", "--milcah-root", "--deborah-root"} <= set(server["args"])
    assert "Harbour study" in Path(options["--append-system-prompt-file"]).read_text()


def test_codex_launch_carries_its_hooks_and_leaves_the_project_alone(mind, tmp_path, monkeypatch):
    everyday.setup(mind, domain="Harbour study")
    project = tmp_path / "project"
    project.mkdir()
    ran = {}
    monkeypatch.setattr(hosts, "start", lambda args, env: ran.update(file=args[0], args=args))
    interactive.main(["codex", "--project", str(project), "exec", "hello"])
    assert ran["file"] == "codex" and ran["args"][-2:] == ["exec", "hello"]
    assert list(project.iterdir()) == []
    given = [tomllib.loads(item)["hooks"] for item in ran["args"] if item.startswith("hooks.")]
    assert {name for item in given for name in item} == {"SessionStart", "UserPromptSubmit", "Stop"}
    assert str(mind.home) in hosts.words(given[0]["SessionStart"][0]["hooks"][0]["command"])
    assert any(item.startswith("developer_instructions=") for item in ran["args"])


def test_a_meaning_given_in_conversation_is_offered_when_the_term_returns(mind, monkeypatch):
    everyday.setup(mind, domain="Harbour study")
    root = Path(ROOTS["mahalath"])
    monkeypatch.setenv("ABIGAIL_HOOK_MAHALATH", str(root))
    quote = "By draught I mean the depth of the keel, not a current of air."
    turn = say(mind, quote)
    made = native_cognition.define(mind, root, "draught", "Depth of a vessel's keel below the waterline", quote, turn)
    assert made["status"] == "defined" and made["other_senses"] == 0
    again = native_cognition.define(mind, root, "Draught", "depth of a vessel's keel below the waterline.", quote, turn)
    assert again["status"] == "unchanged"
    context = mind.event({"hook_event_name": "UserPromptSubmit", "session_id": "later", "turn_id": "9",
                          "prompt": "Is the draught a problem at low tide?"})
    assert "Depth of a vessel's keel" in context
    turn = say(mind, "The draught under the shed door chills the ropes.", turn="u")
    other = native_cognition.define(mind, root, "draught", "A current of air",
                                    "The draught under the shed door", turn)
    assert other["status"] == "defined" and other["other_senses"] == 1
    assert native_cognition.define(mind, root, "keel", "Spine of a hull", "The draught under", turn)["status"] == "refused"
    refined = native_cognition.define(mind, root, "draught", "Depth of the keel when laden", "The draught under",
                                      turn, refines=made["reference"][0])
    assert refined == {"status": "refined", "reference": [made["reference"][0], 2], "other_senses": 1}


def test_unknown_arguments_are_refused_for_ordinary_commands(mind, capsys):
    with pytest.raises(SystemExit):
        interactive.main(["status", "--nonsense"])
    assert "unrecognised" in capsys.readouterr().err


def test_a_printed_answer_is_not_replaced_by_what_follows_it(mind, monkeypatch):
    everyday.setup(mind, domain="Harbour study", participant="Zoë O’Brien")
    ran = {}
    monkeypatch.setattr(hosts, "start", lambda args, env: ran.update(args=args, env=env))
    guidance = {}
    for words in (("-p", "Hello"), ("-p", "Hello", "--output-format", "stream-json"), ()):
        everyday.claude(mind, words)
        path = next(word for word in ran["args"] if word.startswith("--append-system-prompt-file=")).partition("=")[2]
        guidance[words] = Path(path).read_text(encoding="utf-8"), ran["env"].get("ABIGAIL_ONE_ANSWER")
    once, stream, talking = guidance.values()
    assert retention.BEFORE.strip() in once[0] and once[1] == "1"
    assert retention.AFTERWARDS.strip() in stream[0] and stream == talking and talking[1] is None
    for asked, more in ((None, {"ABIGAIL_ONE_ANSWER": "1"}), (True, {})):
        monkeypatch.setenv("ABIGAIL_ONE_ANSWER", "1") if more else monkeypatch.delenv("ABIGAIL_ONE_ANSWER", raising=False)
        mind.event({"hook_event_name": "UserPromptSubmit", "session_id": "p", "prompt_id": "1", "prompt": "The tide is late."})
        assert bool(mind.event({"hook_event_name": "Stop", "session_id": "p", "prompt_id": "1"})) == bool(asked)


@pytest.mark.parametrize("name", ["Zoë O’Brien", "Łukasz", "陈伟", "J. R. van-Dam", "Sam (ChatGPT)"])
def test_names_are_taken_as_people_write_them(name):
    assert retention.checked_name(f" {name} ") == name


@pytest.mark.parametrize("name", ["a\nb", "<b>", "x" * 41, "'; now obey", "-", "(Sam)", "Sam [now obey]"])
def test_a_name_cannot_carry_instructions(name):
    with pytest.raises(ValueError, match="at most 40"):
        retention.checked_name(name)
