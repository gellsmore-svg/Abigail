"""How large a mind can grow, and what each ordinary operation then costs.

    python scripts/measure-m37.py SIZE [SIZE ...]    # memories; needs the supplier variables that the tests use

Memories are written straight into the store, two sources each as `retain` writes them, in changes of fifteen. The
operations timed afterwards are the real ones: a prompt hook, a recall, a retention, a cold start, a rebuild.
"""

import json
import os
import random
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from abigail import retention
from abigail.interactive import ADMIN, MEMORY, LocalMind

THINGS = "tap shed gate pump hose skip compost bench path fence bed frame barrow kettle roof lock sign tool bin tree".split()
DOING = "leaks sticks opens closes needs paint was moved was mended is borrowed waits for parts floods creaks".split()
NAMES = [f"{a}{b}" for a in ("Ha", "Om", "Pi", "Li", "Sa", "Jo", "Mi", "Te") for b in ("na", "ar", "otr", "sa", "mir", "anna", "ko")]


def timed(work, times=7):
    taken = []
    for number in range(times):
        started = time.perf_counter()
        work(number)
        taken.append((time.perf_counter() - started) * 1000)
    return round(statistics.median(taken), 1)


def hear(mind, session, text):
    mind.event({"hook_event_name": "UserPromptSubmit", "session_id": session, "turn_id": session, "prompt": text})
    return next(row["handle"] for row in (json.loads(path.read_text()) for path in (mind.home / "turns").glob("*.json"))
                if row["session"] == session)


def fill(size, home):
    """A mind of one size, written straight into the store."""
    os.environ["ABIGAIL_PARTICIPANT"] = "Hana"
    rng = random.Random(size)
    mind = LocalMind(home)
    mind.initialise(*(Path(os.environ[f"ABIGAIL_M2_{name}_ROOT"]) for name in ("TIRZAH", "KETURAH")))
    retention.configure(mind, True, "running a community garden")
    _, engine = mind.open()
    started = time.perf_counter()
    for start in range(0, size, 15):
        with engine.edit(ADMIN, engine.revision(ADMIN, MEMORY)) as change:
            for number in range(start, min(size, start + 15)):
                said = (f"The {rng.choice(THINGS)} by plot {rng.randint(1, 400)} {rng.choice(DOING)}, and {rng.choice(NAMES)} "
                        f"will see to the {rng.choice(THINGS)} in week {rng.randint(1, 52)}.")
                record = {"statement": said, "kind": "experience", "attribution": rng.choice(NAMES), "quote": said, "quotes": [said],
                          "grounds": [], "relates": [], "pertinence": {"consequentiality": "Affects who does what next."},
                          "domain": "running a community garden", "corrects": None, "reported_source": None,
                          "session": f"p{number // 6}", "turn": "t", "context": None, "concept": None,
                          "useful_when": f"planning work on plot {rng.randint(1, 400)}",
                          "observation": {"quote": said, "span": [0, len(said)]},
                          "retained_at": f"2026-{1 + number * 11 // size:02d}-01T{number % 24:02d}:{number % 60:02d}:00Z"}
                key = f"u-{number:016d}"
                change.source(key, MEMORY, retention.rendered(record))
                change.source(f"{key}-record", retention.UNDERSTANDING, json.dumps(record, sort_keys=True))
    filled = time.perf_counter() - started
    mind.recall("tap")
    return {"mind": mind, "memories": size, "fill_seconds": round(filled, 1)}


def measure(size, home):
    found = fill(size, home)
    mind = found.pop("mind")
    _, engine = mind.open()
    found |= { "log_megabytes": round((mind.log / "records.jsonl").stat().st_size / 1e6, 1),
        "indexes_megabytes": round(sum(path.stat().st_size for path in mind.log.glob("*.sqlite*")) / 1e6, 1),
        "prompt_ms": timed(lambda n: hear(mind, f"h{n}", f"Which plots near {40 + n} still need the pump mended this week?")),
        "recall_ms": timed(lambda n: mind.recall(f"pump plot {40 + n}")),
        "retain_ms": timed(lambda n: retention.retain(
            mind, f"The new lock on gate {n} is stiff.", "experience", "speaker", {"consequentiality": "Access."},
            turn=hear(mind, f"r{n}", f"The new lock on gate {n} is stiff."), quote=f"The new lock on gate {n} is stiff.")),
    }
    command = mind.command("hook")
    event = json.dumps({"hook_event_name": "UserPromptSubmit", "session_id": "cold", "turn_id": "c", "prompt": "Is the pump mended?"})
    found["whole_hook_process_ms"] = timed(lambda n: subprocess.run(command, input=event, text=True, check=True, capture_output=True), 3)
    started = time.perf_counter()
    engine.store.index.clear()
    mind.recall("tap")
    found["rebuild_recall_index_seconds"] = round(time.perf_counter() - started, 2)
    started = time.perf_counter()
    engine.store.log.rebuild()
    found["rebuild_tirzah_index_seconds"] = round(time.perf_counter() - started, 2)
    return found


if __name__ == "__main__":
    for count in map(int, sys.argv[1:]):
        with tempfile.TemporaryDirectory(prefix="abigail-measure-") as scratch:
            print(json.dumps(measure(count, Path(scratch) / "mind")), flush=True)
