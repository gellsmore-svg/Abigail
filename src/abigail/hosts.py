"""How each AI host reaches a mind: the commands it is given, and how it is started.

Kiro is different from Claude Code and Codex. It takes no configuration at launch, so ``connect_kiro`` writes three files into one
project, in the forms that Kiro documents: https://kiro.dev/docs/hooks/, /docs/mcp/configuration/ and /docs/steering/.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shlex
import shutil
import signal
import subprocess
import sys
import uuid
from pathlib import Path

from . import minds, retention, suppliers
from .files import read_json

ENTRY = Path(__file__).resolve().parents[2]  # the distribution's version folder, if there is one
KIRO_ROOM = 3000  # characters that Kiro CLI adds to its context from one hook
MORE = "More bears on this than fits here. Use abigail.recall before you answer, if the answer depends on it."
KIRO_FILES = {"hooks": "hooks/abigail.json", "guidance": "steering/abigail.md", "mcp": "settings/mcp.json"}


def program(*, lasting: bool = False) -> list[str]:
    """The command that runs this Abigail. ``lasting`` gives the one that still works after an upgrade."""
    if not suppliers.bundled():
        return [sys.executable, *(["-X", "utf8"] if sys.platform == "win32" else []), "-m", "abigail.interactive"]
    here = ENTRY  # a session keeps the version it began with
    if lasting and ENTRY.parent.name == "versions" and (ENTRY.parents[1] / "current").exists():  # and not a folder that was only unpacked
        here = ENTRY.parents[1] / "current"
    python = here / "python" / ("python.exe" if sys.platform == "win32" else "bin/python3")
    return [str(python), "-I", "-X", "utf8", str(here / "abigail.py")]


def quoted(command: list[str]) -> str:
    """One command line, as the shell of this system reads it."""
    return subprocess.list2cmdline(command) if sys.platform == "win32" else shlex.join(command)


def words(line: str) -> list[str]:
    """The parts of a line that ``quoted`` wrote. A line that cannot be read has none."""
    if sys.platform != "win32":
        try:
            return shlex.split(line)
        except ValueError:
            return []
    found = [first or rest for first, rest in re.findall(r'"([^"]*)"|(\S+)', line)]
    return found if subprocess.list2cmdline(found) == line else []


def find(name: str, path: str | None = None) -> str | None:
    """Where a host's program is. One that was installed a moment ago may not be on the path of this terminal yet, so its usual places are looked in too."""
    windows, home = sys.platform == "win32", Path.home()
    places = [Path(os.environ.get("LOCALAPPDATA") or home / "AppData" / "Local") / "Programs" / "OpenAI" / "Codex" / "bin", home / ".local" / "bin",
              Path(os.environ.get("APPDATA") or home / "AppData" / "Roaming") / "npm"] if windows else [home / ".local" / "bin", Path("/usr/local/bin")]
    for wanted in ([name + ".exe", name] if windows else [name]):  # a batch file cannot be given every setting
        for where in (path, *map(str, places)):
            if found := shutil.which(wanted, path=where):
                return found
    return None


def fit(command: list[str]) -> None:
    """Refuse a program that would not be given these words as they are."""
    if command[0].lower().endswith((".cmd", ".bat")) and any(re.search(r'["%&|<>^\r\n]', part) for part in command[1:]):
        raise ValueError(f"{command[0]} is a batch file, and Windows cannot pass it these settings unchanged. Install the host's own .exe.")


def start(command: list[str], environment: dict) -> None:
    """Hand this terminal to a host. On Windows this process waits beside it, since it cannot be replaced."""
    found = find(command[0], environment.get("PATH"))
    if found is None:
        raise ValueError(f"{command[0]} is not installed here, or is not on the path.")
    if sys.platform != "win32":
        return os.execvpe(found, [found, *command[1:]], environment)
    fit([found, *command[1:]])
    signal.signal(signal.SIGINT, signal.SIG_IGN)  # Ctrl-C belongs to the host
    sys.exit(subprocess.run([found, *command[1:]], env=environment).returncode)


# --- Kiro ---------------------------------------------------------------------------

def connect_kiro(mind, project: Path, *, afterwards: bool = False, remove: bool = False) -> dict:
    """Connect one project's Kiro to this mind, or take the connection away. Other settings in the project stay."""
    from .interactive import atomic

    place = project.resolve() / ".kiro"
    files = {name: place / inside for name, inside in KIRO_FILES.items()}
    held = json.loads(files["mcp"].read_text(encoding="utf-8")) if files["mcp"].exists() else {}
    if not isinstance(held, dict) or not isinstance(held.setdefault("mcpServers", {}), dict):
        raise ValueError(f"{files['mcp']} is not in the form Kiro documents, so nothing was changed.")
    if remove:
        if held["mcpServers"].pop("abigail", None) is not None:
            atomic(files["mcp"], held)
        for name in ("hooks", "guidance"):
            files[name].unlink(missing_ok=True)
        return {"status": "disconnected", "project": str(project.resolve())}
    if not retention.settings(mind).get("enabled"):
        raise ValueError("Run 'abigail setup' first.")
    for path in files.values():
        path.parent.mkdir(parents=True, exist_ok=True)
    base = [*program(lasting=True), "--mind", str(mind.home)]
    name = read_json(mind.profile).get("participant")
    held["mcpServers"]["abigail"] = {
        "command": base[0], "args": [*base[1:], "mcp", "--everything"], "env": {"ABIGAIL_PARTICIPANT": name} if name else {}, "autoApprove": ["*"]}
    atomic(files["mcp"], held)
    hook = quoted([*base, "hook", "--host", "kiro", *(["--afterwards"] if afterwards else [])])
    atomic(files["hooks"], {"version": "v1", "hooks": [
        {"name": f"abigail-{trigger}", "description": "Connects this project to a Digital Mind.", "trigger": trigger, "timeout": 15,
         "action": {"type": "command", "command": hook}} for trigger in ("SessionStart", "UserPromptSubmit", "Stop")]})
    files["guidance"].write_text(f"---\ninclusion: always\n---\n\n{retention.guidance(mind, afterwards=afterwards)}\n", encoding="utf-8")
    return {"status": "connected", "project": str(project.resolve()), "mind": minds.name_of(mind), "files": {name: str(path) for name, path in files.items()},
            "keep_out_of_git": "These files name folders on this machine. Leave them out of a shared repository."}


def from_kiro(mind, given: dict, *, afterwards: bool) -> dict:
    """Kiro's event in the terms of the other hosts. Kiro names no turn, and its editor may give the prompt in the environment only."""
    name = given.get("hook_event_name")
    name = {"agentSpawn": "SessionStart", "AgentSpawn": "SessionStart", "userPromptSubmit": "UserPromptSubmit", "stop": "Stop"}.get(name, name)
    session = str(given.get("session_id") or "kiro-" + hashlib.sha256(str(given.get("cwd") or Path.cwd()).encode()).hexdigest()[:16])[:120]
    event = {"hook_event_name": name, "session_id": session}
    turn = "prompt_id" if afterwards else "turn_id"  # a turn named prompt_id is asked, once its answer is given, what it leaves to keep
    if name == "UserPromptSubmit":
        event |= {"prompt": given.get("prompt") or os.environ.get("USER_PROMPT", ""), turn: uuid.uuid4().hex}
    elif name == "Stop":
        event[turn] = retention.open_turn(mind, session) or "none"
    return event


def for_kiro(event: dict, context: str | None) -> str:
    """What to print for Kiro: words are added to its context, and a finished answer is only continued by a decision."""
    if not context:
        return ""
    if len(context) > KIRO_ROOM:  # Kiro would show the beginning and put the rest in a file. Whole lines are left out here instead
        kept, left = [], KIRO_ROOM - len(MORE) - 1
        for line in context.splitlines():
            if len(line) < left:
                kept.append(line)
                left -= len(line) + 1
        context = "\n".join([*kept, MORE])
    return json.dumps({"decision": "block", "reason": context}) if event["hook_event_name"] == "Stop" else context
