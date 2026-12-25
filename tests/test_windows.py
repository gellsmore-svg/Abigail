"""Locks and durable writes between real processes. They run on every system, since the promise is the same on each."""

import json
import os
import subprocess
import sys
import textwrap
import time
from pathlib import Path

import pytest

import abigail  # noqa: F401  on Windows this offers fcntl
from abigail import hosts
from abigail.files import read_json

HOLD = """
import abigail, fcntl, sys, time
with open(sys.argv[1], "a+") as file:
    fcntl.flock(file, getattr(fcntl, sys.argv[2]))
    print("held", flush=True)
    time.sleep(float(sys.argv[3]))
"""


def start(program, *arguments):
    return subprocess.Popen([sys.executable, "-c", textwrap.dedent(program), *map(str, arguments)], stdout=subprocess.PIPE, text=True)


def free(path, kind):
    import fcntl

    with open(path, "a+") as file:
        try:
            fcntl.flock(file, kind | fcntl.LOCK_NB)
        except BlockingIOError:
            return False
        fcntl.flock(file, fcntl.LOCK_UN)
        return True


def test_shared_and_exclusive_locks_between_processes(tmp_path):
    import fcntl

    for held, shared, alone in (("LOCK_SH", True, False), ("LOCK_EX", False, False)):
        path = tmp_path / held
        other = start(HOLD, path, held, 60)
        assert other.stdout.readline() == "held\n"
        assert (free(path, fcntl.LOCK_SH), free(path, fcntl.LOCK_EX)) == (shared, alone)
        assert path.read_text() == ""  # a locked file can still be read
        other.kill()  # a process that dies lets go
        other.wait()
        other.stdout.close()
        until = time.monotonic() + 5
        while not free(path, fcntl.LOCK_EX):
            assert time.monotonic() < until


def test_a_lock_waits_and_can_become_another_kind(tmp_path):
    import fcntl

    path = tmp_path / "lock"
    other = start(HOLD, path, "LOCK_EX", 0.7)
    assert other.stdout.readline() == "held\n"
    began = time.monotonic()
    with open(path, "a+") as file:
        fcntl.flock(file, fcntl.LOCK_SH)
        assert time.monotonic() - began > 0.3 and not free(path, fcntl.LOCK_EX) and free(path, fcntl.LOCK_SH)
        fcntl.flock(file, fcntl.LOCK_EX)
        assert not free(path, fcntl.LOCK_SH)
        fcntl.flock(file, fcntl.LOCK_SH)
        assert free(path, fcntl.LOCK_SH)
    assert free(path, fcntl.LOCK_EX)  # closing lets go
    other.wait()
    other.stdout.close()


def test_a_command_line_is_read_back_as_it_was_written():
    for command in (["C:/a b/python.exe", "-I", "x y", "hook"], ["/usr/bin/python3", "-m", "abigail.interactive", "--mind", "/tmp/m", "hook"]):
        assert hosts.words(hosts.quoted(command)) == command
    assert hosts.words('"unfinished') != ["unfinished"]


COUNT = """
import abigail, sys
from pathlib import Path
from abigail.interactive import atomic, exclusive_lock
import json
home = Path(sys.argv[1])
for _ in range(int(sys.argv[2])):
    with exclusive_lock(home / "count.lock"):
        held = json.loads((home / "count.json").read_text())
        atomic(home / "count.json", {"n": held["n"] + 1})
"""


def test_no_write_is_lost_between_processes_while_others_read(tmp_path):
    (tmp_path / "count.json").write_text('{"n": 0}')
    writers = [start(COUNT, tmp_path, 40) for _ in range(6)]
    while any(writer.poll() is None for writer in writers):
        read_json(tmp_path / "count.json")  # never half written, and never refused
    assert [writer.returncode for writer in writers] == [0] * 6
    for writer in writers:
        writer.stdout.close()
    assert json.loads((tmp_path / "count.json").read_text()) == {"n": 240}


ROOTS = {name: os.environ.get(f"ABIGAIL_M2_{name}_ROOT") for name in ("TIRZAH", "KETURAH")}
WRITE = """
import sys
from pathlib import Path
from abigail.interactive import LocalMind
mind = LocalMind(Path(sys.argv[1]))
for number in range(int(sys.argv[3])):
    for attempt in range(200):
        try:
            mind.capture(f"{sys.argv[2]}-{number}", f"Note {number} from {sys.argv[2]}.")
            break
        except Exception as error:
            if type(error).__name__ != "Conflict":
                raise
    else:
        sys.exit("never got its turn")
    print(number, flush=True)
"""


@pytest.mark.skipif(not all(ROOTS.values()), reason="set ABIGAIL_M2_TIRZAH_ROOT and _KETURAH_ROOT")
def test_a_mind_survives_writers_that_compete_and_writers_that_are_killed(tmp_path):
    from abigail.interactive import LocalMind

    mind = LocalMind(tmp_path / "mind")
    mind.initialise(Path(ROOTS["TIRZAH"]), Path(ROOTS["KETURAH"]))
    writers = {name: start(WRITE, mind.home, name, 8) for name in ("a", "b", "c")}
    doomed = {name: start(WRITE, mind.home, name, 10000) for name in ("x", "y")}
    said = {}
    for name, writer in doomed.items():
        said[name] = [int(writer.stdout.readline()) for _ in range(3)]
        writer.kill()
        said[name] += [int(line) for line in writer.stdout.read().split()]
        writer.wait()
        writer.stdout.close()
    for writer in writers.values():
        assert writer.wait(timeout=120) == 0
        writer.stdout.close()
    _, engine = mind.open()
    assert engine.store.check()["index_matches_log"] is True
    held = {key for key in engine.store.whole()["entries"]["source"]}
    wanted = {f"{name}-{number}" for name in writers for number in range(8)} | {f"{name}-{number}" for name in said for number in said[name]}
    assert wanted <= held  # everything that was reported as written is there
    mind.capture("after", "It can still be written.")


@pytest.mark.skipif(not all(ROOTS.values()), reason="set ABIGAIL_M2_TIRZAH_ROOT and _KETURAH_ROOT")
def test_a_damaged_index_is_built_again_while_another_session_has_it_open(tmp_path):
    from abigail.interactive import LocalMind

    mind = LocalMind(tmp_path / "mind")
    mind.initialise(Path(ROOTS["TIRZAH"]), Path(ROOTS["KETURAH"]))
    mind.capture("one", "The boat leaks at the stern.")
    _, first = mind.open()
    with first.store.indexed():
        pass  # this session now has the files open
    index = next(path for path in mind.log.glob("index.sqlite"))
    with open(index, "r+b") as file:
        file.seek(0)
        file.write(b"this is not a database" * 50)
    other = LocalMind(mind.home)
    other.capture("two", "It was caulked on Monday.")
    _, engine = other.open()
    assert engine.store.check()["index_matches_log"] is True
    assert engine.store.count("source", "one") == engine.store.count("source", "two") == 1
    with first.store.indexed():
        assert first.store.count("source", "two") == 1  # and the session that had it open goes on
