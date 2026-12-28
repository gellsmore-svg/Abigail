"""One session of an AI host that nobody watches: how it is started, how long it may take, and what became of it.

Claude Code and Codex are given the same thing here: the same instructions, the same tools of Abigail's and no others, the same request,
and the same time. Neither is given a shell, the web, or the person's other connectors, because what it reads may come from anywhere.
Neither depends on hooks. Codex leaves out hooks that nobody has reviewed, and in such a session it does so without a word.

The person's own Codex settings are not loaded, so that a model or a server named there cannot make this fail. Their sign-in is used.
What Codex documents: https://developers.openai.com/codex/noninteractive and https://developers.openai.com/codex/hooks

Grok can be named after those two. A session is given to it when one can be given to it alone, with Abigail's tools and no shell, no web and no
other connectors. Until then it is skipped, and the next host does the work. No further model is asked to watch whether a host is there.
"""

from __future__ import annotations

import json
import os
import re
import signal
import subprocess
import sys
import threading
import time
from dataclasses import dataclass, field

from . import hosts, retention

WINDOWS = sys.platform == "win32"
NO_WINDOW, NEW_GROUP = 0x08000000, 0x00000200
SAID = 4000  # characters of its last message that are kept here

# What went wrong, what to look for in the host's own words, and what a person can do about it.
FAULTS = (
    ("model", r"model[^.\n]{0,120}(not supported|not exist|not available|not found|no longer)|issue with the selected model|model_not_found",
     "{host} does not offer the model that was asked for. Name another with 'abigail exchange automatic --model {name}=MODEL', or leave it to {host} with '--model {name}='."),
    ("limit", r"(usage|session|weekly|rate|spend\w*|monthly)[ -]?limit|hit your [^.\n]{0,40}limit|too many requests|quota|credit balance|out of credits|\b429\b",
     "The usage limit of {host} is reached. It is tried again later by itself."),
    ("signed out", r"not logged in|/login|codex login|log ?in again|sign ?in again|unauthori[sz]ed|authenticat|invalid api key|token (has |is )?(expired|revoked|invalid)|\b401\b",
     "{host} is not signed in. Open a terminal, run '{sign_in}', and sign in."),
    ("tools", r"mcp[^\n]{0,80}(fail|timed? ?out|error|initiali[sz])|required mcp", "{host} could not start Abigail's tools."),
    ("network", r"network|connect|dns|resolve|offline|unreachable|stream (error|disconnected)|timed? ?out|ENOTFOUND|ECONN|ETIMEDOUT|overloaded|unavailable|internal server error|\b5\d\d\b",
     "{host} could not reach its service. It is tried again by itself."),
)
MISSING = "{host} is not installed here, or cannot be found. Install it, or choose another host with 'abigail exchange automatic --host NAME'."
OF_THE_HOST = ("missing", "signed out", "limit", "model", "tools", "network", "stalled")  # the conversation is not to blame for these
FOR_THE_PERSON = ("missing", "signed out", "model")  # waiting does not mend these
CALLED = {"claude": "Claude Code", "codex": "Codex", "grok": "Grok"}
ADAPTERS = frozenset({"claude", "codex"})  # a session can be given to these alone. Grok is named, and waits for the same kind of session
SIGN_IN = {"claude": "claude auth login", "codex": "codex login"}
SIGNED_IN = {"claude": ("auth", "status"), "codex": ("login", "status")}  # neither uses a model
# Everything of Codex's that acts outside this conversation, or costs further requests.
LEFT_OUT = ("apps", "shell_tool", "unified_exec", "plugins", "multi_agent", "image_generation", "goals", "browser_use", "computer_use", "hooks")


@dataclass
class Ended:
    """What became of one session."""

    host: str
    why: str | None = None  # None if it ended as it should
    detail: str = ""  # the host's own words about a failure. They stay on this machine
    said: str = ""
    tokens: int = 0
    seconds: int = 0
    model: str | None = None  # the one that did most of it, if the host says
    refused: list[str] = field(default_factory=list)


def supported(host: str) -> bool:
    """Whether a session can be given to this host alone, with Abigail's tools and nothing else."""
    return host in ADAPTERS


def advice(host: str, why: str | None) -> str:
    """What a failure means, for a person. It holds nothing of what was read."""
    if why == "missing":
        text = MISSING
    elif why == "time":
        text = "{host} did not finish in the time that a session may take."
    elif why == "unfinished":
        text = "{host} ended before everything was read."
    elif why == "stopped":
        text = "The session was ended here before it had finished."
    elif why == "stalled":
        text = "{host} had started, and then neither spoke nor wrote anything further. Another host goes on from what was already kept."
    elif why == "no adapter":
        text = "That host can be named, and is used when a session can be given to it alone. That is not available for it yet."
    else:
        text = next((text for name, _, text in FAULTS if name == why), "{host} failed for a reason that is not known here. 'abigail exchange log' shows what it said.")
    return text.format(host=CALLED.get(host, host), name=host, sign_in=SIGN_IN.get(host, host))


def reason(text: str) -> str:
    """Which kind of failure a host's own words describe."""
    return next((name for name, form, _ in FAULTS if re.search(form, text, re.IGNORECASE)), "other")


def went_quiet(spoke, quiet_seconds, stall_minutes) -> bool:
    """Whether a session that had already spoken or written has since done neither, for as long as was set.

    Silence from the start is not this. Some hosts say nothing until they finish, and a host that is waiting on its own service can be quiet
    while it works. 0 and nothing turn this off.
    """
    return bool(stall_minutes) and bool(spoke) and quiet_seconds >= float(stall_minutes) * 60


def command(mind, host: str, ask: str, run: str, model: str | None = None) -> list[str]:
    """The whole command for one session with this mind, and nothing else, attached."""
    from . import everyday

    if not supported(host):
        raise FileNotFoundError(host)
    roots = everyday._ready(mind)
    program = hosts.find(host)
    if program is None:
        raise FileNotFoundError(host)
    tools = everyday.allowed(mind, unattended=True)
    if host == "claude":
        files = mind.claude_files(mind.home / "host" / "claude-unattended", afterwards=False, run=run, model=model, **roots)
        return [program, "-p", ask, "--output-format", "json", "--no-session-persistence", "--setting-sources", "", "--strict-mcp-config", "--tools", "",
                f"--mcp-config={files['mcp']}", f"--append-system-prompt-file={files['guidance']}",
                "--allowedTools=" + ",".join("mcp__abigail__abigail_" + name for name in tools), *([f"--model={model}"] if model else [])]
    server = mind.claude_config(cognition=True, run=run, host="Codex", model=model, **roots)["mcpServers"]["abigail"]
    settings = {
        "approval_policy": "never", "sandbox_mode": "read-only", "web_search": "disabled", **{f"features.{name}": False for name in LEFT_OUT},
        "developer_instructions": retention.guidance(mind), "mcp_servers.abigail.command": server["command"], "mcp_servers.abigail.args": server["args"],
        "mcp_servers.abigail.required": True, "mcp_servers.abigail.startup_timeout_sec": 60, "mcp_servers.abigail.tool_timeout_sec": 180,
        "mcp_servers.abigail.default_tools_approval_mode": "prompt",  # which nobody answers here, so it means no
    }
    options = [part for name, value in settings.items() for part in ("-c", f"{name}={json.dumps(value)}")]  # JSON strings, lists and booleans are valid TOML
    approved = ",".join(f'"abigail.{name}"={{approval_mode="approve"}}' for name in tools)
    return [program, "exec", "--json", "--ephemeral", "--ignore-user-config", "--ignore-rules", "--skip-git-repo-check", *options,
            "-c", "mcp_servers.abigail.tools={" + approved + "}", *(["-m", model] if model else []), ask]


def signed_in(host: str) -> bool | None:
    """Whether a host says that it is signed in. This uses no model. None if it does not say."""
    if host not in SIGNED_IN or (program := hosts.find(host)) is None:
        return None
    try:
        done = subprocess.run([program, *SIGNED_IN[host]], stdin=subprocess.DEVNULL, capture_output=True, timeout=30, **_hidden())
    except (OSError, subprocess.SubprocessError):
        return None
    said = (done.stdout + done.stderr).decode("utf-8", "replace")
    return False if re.search(r"not logged in|\"loggedIn\": *false", said, re.IGNORECASE) else True if done.returncode == 0 else None


def _touched(mind) -> float:
    """When this mind's own record was last written. The time is read, and the record is not opened."""
    latest = 0.0
    for path in (mind.log / "records.jsonl", mind.home / "tasks" / "records.jsonl", mind.log / "index.sqlite"):
        try:
            latest = max(latest, path.stat().st_mtime)
        except OSError:
            continue
    return latest


def _copy(stream, into: dict, name: str, activity: dict, lock: threading.Lock) -> None:
    """Read one pipe as it arrives, so a session that has begun to speak can be told from one that has not.

    A buffered ``read`` waits until the buffer is full or the process closes the pipe. A host can write a little and then sit, and that
    has to be visible while it is still sitting. One read from the pipe returns what has arrived, and nothing means the pipe has closed.
    """
    chunks = []
    fd = stream.fileno()
    while True:
        try:
            block = os.read(fd, 65536)
        except OSError:
            break
        if not block:
            break
        chunks.append(block)
        with lock:
            activity["io"] = time.monotonic()
            activity["spoke"] = True
    into[name] = b"".join(chunks)


def session(mind, host: str, ask: str, run: str, *, minutes: float, model: str | None = None, stall_minutes: float | None = None, stop=lambda: False) -> Ended:
    """Start one session, wait for it, and say what became of it. ``stop`` is asked every second whether to end it.

    ``stall_minutes`` ends a session that had already spoken, or written into the mind, and then did neither for that long. It is off when
    nothing is passed, which is how a session that speaks only at the end is left to finish.
    """
    if not supported(host):
        return Ended(host, "no adapter")
    began = time.monotonic()
    try:
        line = command(mind, host, ask, run, model)
        hosts.fit(line)
    except FileNotFoundError:
        return Ended(host, "missing")
    except ValueError as error:
        return Ended(host, "missing", str(error))
    place = mind.home / "host" / "empty"  # so that no project's instructions are read
    place.mkdir(parents=True, exist_ok=True)
    environment = {**os.environ, "ABIGAIL_ONE_ANSWER": "1"}
    for name in ("CLAUDECODE", "CLAUDE_CODE_ENTRYPOINT"):  # as when this was started from inside a session
        environment.pop(name, None)
    last_write = _touched(mind)
    try:
        process = subprocess.Popen(line, cwd=place, env=environment, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                   **(_hidden() if WINDOWS else {"start_new_session": True}))
    except OSError as error:
        return Ended(host, "missing", str(error)[:300])
    out: dict[str, bytes] = {}
    activity = {"io": 0.0, "spoke": False}
    lock = threading.Lock()
    readers = [threading.Thread(target=_copy, args=(stream, out, name, activity, lock), daemon=True)
               for name, stream in (("out", process.stdout), ("err", process.stderr))]
    for reader in readers:
        reader.start()
    why = None
    while process.poll() is None:
        now_m = time.monotonic()
        fresh = _touched(mind)
        if fresh > last_write:
            last_write = fresh
            with lock:
                activity["io"] = now_m
                activity["spoke"] = True
        with lock:
            spoke, heard = activity["spoke"], activity["io"]
        if went_quiet(spoke, now_m - heard if spoke else 0, stall_minutes):
            why = "stalled"
        elif now_m - began > minutes * 60:
            why = "time"
        elif stop():
            why = "stopped"
        if why:
            end(process)
            break
        try:
            process.wait(timeout=1)
        except subprocess.TimeoutExpired:
            continue
    for reader in readers:
        reader.join(timeout=5)  # something it started may still hold the pipe
    text, errors = (out.get(name, b"").decode("utf-8", "replace") for name in ("out", "err"))
    ended = (_claude if host == "claude" else _codex)(text, errors, process.returncode)
    ended.seconds = round(time.monotonic() - began)
    if why:
        ended.why, ended.detail = why, ended.detail[:300]
    return ended


def _hidden() -> dict:
    return {"creationflags": NO_WINDOW | NEW_GROUP} if WINDOWS else {}


def end(process) -> None:
    """End a host and everything that it started."""
    if WINDOWS:
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(process.pid)], stdin=subprocess.DEVNULL, capture_output=True, **_hidden())
    else:
        for how in (signal.SIGTERM, signal.SIGKILL):
            try:
                os.killpg(process.pid, how)
                process.wait(timeout=5)
            except ProcessLookupError:
                break
            except subprocess.TimeoutExpired:
                continue
    try:
        process.wait(timeout=10)
    except subprocess.TimeoutExpired:
        process.kill()


def _failed(host: str, words: str, code) -> dict:
    words = " ".join(words.split())
    return {"why": reason(words), "detail": (words or f"It ended with code {code} and said nothing.")[-600:]}


def _most_used(usage) -> str | None:
    """A host can use a small model beside the one that answers. The one that wrote most is named."""
    rows = {name: row.get("outputTokens") or 0 for name, row in usage.items() if isinstance(row, dict)} if isinstance(usage, dict) else {}
    return max(rows, key=rows.get)[:80] if rows else None


def _claude(text: str, errors: str, code) -> Ended:
    data = {}
    for line in reversed(text.splitlines()):
        if line.startswith("{"):
            try:
                data = json.loads(line)
                break
            except ValueError:
                continue
    used = data.get("usage") or {}
    tokens = sum(used.get(name) or 0 for name in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens", "output_tokens"))
    said = str(data.get("result") or "")
    refused = sorted({str(row.get("tool_name")) for row in data.get("permission_denials") or [] if isinstance(row, dict)})
    if code == 0 and data and not data.get("is_error"):
        return Ended("claude", said=said[:SAID], tokens=tokens, refused=refused, model=_most_used(data.get("modelUsage")))
    return Ended("claude", **_failed("claude", f"{said} {data.get('api_error_status') or ''} {errors if not said else ''}", code), tokens=tokens, refused=refused)


def _codex(text: str, errors: str, code) -> Ended:
    said, wrong, tokens, whole = "", "", 0, False
    for line in text.splitlines():
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if not isinstance(row, dict):
            continue
        item, kind = row.get("item") or {}, row.get("type")
        if kind == "item.completed" and item.get("type") == "agent_message":
            said = str(item.get("text") or "")
        elif kind == "turn.failed":
            wrong = str((row.get("error") or {}).get("message") or "")
        elif kind == "error":
            wrong = wrong or str(row.get("message") or "")
        elif kind == "turn.completed":
            whole, used = True, row.get("usage") or {}
            tokens += (used.get("input_tokens") or 0) + (used.get("output_tokens") or 0)
    if code == 0 and whole:
        return Ended("codex", said=said[:SAID], tokens=tokens)
    kept = "\n".join(line for line in errors.splitlines() if not line.startswith(("Reading additional input", "WARNING", "- To ")))
    return Ended("codex", **_failed("codex", wrong or kept, code), tokens=tokens)
