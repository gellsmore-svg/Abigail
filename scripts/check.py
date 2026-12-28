"""Run the regression checks concurrently: each test file, lint, replays and evidence checks.

    python scripts/check.py            # everything, as CI runs it
    python scripts/check.py --quick    # leaves out tests marked slow, and the replays

Every check runs in its own process with its own temporary directory. Nothing here
calls a model or the network.
"""

import argparse
import os
import re
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPLAYS = ("replay-m31", "replay-m32", "replay-m33", "replay-m331", "replay-m34")
EVIDENCE = ("verify-native-evidence", "verify-m26-evidence")
TIMEOUT = 600
PARTS = {"tests/test_worker.py": 5, "tests/test_pool.py": 2, "tests/test_exchange.py": 2, "tests/test_identity_and_evidence.py": 2, "tests/test_ontology.py": 2, "tests/test_consolidation.py": 2,
         "tests/test_bridge.py": 2, "tests/test_intent.py": 2, "tests/test_maturation.py": 2}  # files that would keep all others waiting


def plan(quick, temporary):
    """Commands by name, longest first so the pool is not left waiting on a late start."""
    python = [sys.executable]
    checks = {}
    for path in sorted(ROOT.glob("tests/**/test_*.py"), key=lambda item: -item.stat().st_size):
        name = path.relative_to(ROOT).as_posix()
        tests, parts = re.findall(r"^def (test_\w+)", path.read_text(encoding="utf-8"), re.M), PARTS.get(name, 1)
        for part in range(parts):
            called = f"{name} {part + 1}/{parts}" if parts > 1 else name
            chosen = [f"{name}::{test}" for test in tests[part::parts]] if parts > 1 else [name]
            command = [*python, "-m", "pytest", "-q", "-rs", "-p", "no:cacheprovider", *chosen,
                       "--basetemp", str(Path(temporary) / re.sub(r"\W", "_", called))]
            checks[called] = [*command, "-m", "not slow"] if quick else command
    for name in EVIDENCE if quick else (*REPLAYS, *EVIDENCE):
        checks[name] = [*python, f"scripts/{name}.py"]
    checks["ruff"] = [*python, "-m", "ruff", "check", "src", "tests", "scripts"]
    return checks


def execute(name, command):
    started = time.monotonic()
    try:
        done = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=TIMEOUT,
                              stdin=subprocess.DEVNULL, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
        code, output = done.returncode, done.stdout + done.stderr
    except subprocess.TimeoutExpired:
        code, output = 124, f"Exceeded {TIMEOUT} seconds."
    # Exit 5 means every test in the file was deselected.
    return name, code == 0 or (code == 5 and "not slow" in command), output, time.monotonic() - started


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--quick", action="store_true")
    parser.add_argument("--workers", type=int, default=max(1, min(8, (os.cpu_count() or 2) // 2)))
    args = parser.parse_args()
    started = time.monotonic()
    totals = {"passed": 0, "failed": 0, "skipped": 0, "error": 0}
    failures = []
    with tempfile.TemporaryDirectory(prefix="abigail-check-") as temporary, \
            ThreadPoolExecutor(args.workers) as pool:
        jobs = [pool.submit(execute, name, command)
                for name, command in plan(args.quick, temporary).items()]
        for job in jobs:
            name, passed, output, seconds = job.result()
            if name.startswith("tests/"):
                for count, word in re.findall(r"(\d+) (passed|failed|skipped|error)", output):
                    totals[word] += int(count)
            print(f"{'ok  ' if passed else 'FAIL'} {seconds:6.1f}s {name}", flush=True)
            if not passed:
                failures.append(name)
                print(output[-3000:], flush=True)
            for reason in re.findall(r"^SKIPPED.*$", output, re.M):
                print("     " + reason, flush=True)
    print(f"{totals} failures={failures} in {time.monotonic() - started:.1f}s")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
