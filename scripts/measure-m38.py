"""What the work costs beside the mind, and what each of Noah's pages costs.

    python scripts/measure-m38.py MEMORIES:TASKS [MEMORIES:TASKS ...]

The memories are written as `measure-m37.py` writes them. Half the tasks are Abigail's and finished, resting on one of 20 memories, and the
rest are suggested to a person. One correction then reaches a twentieth of the finished ones, through an inference that leans on it.
"""

import json
import os
import random
import runpy
import sys
import tempfile
import time
from pathlib import Path

from abigail import controls, refs, retention, tasks, view

BASE = runpy.run_path(str(Path(__file__).with_name("measure-m37.py")))
hear, timed = BASE["hear"], BASE["timed"]


def once(work):
    started = time.perf_counter()
    result = work()
    return round((time.perf_counter() - started) * 1000, 1), result


def measure(memories, count, home):
    found = BASE["fill"](memories, home)
    mind = found.pop("mind")
    os.environ["ABIGAIL_PARTICIPANT"] = "Hana"
    turn = hear(mind, "plan", "Please plan the work on the plots.")
    leaning = []
    for number in range(20):
        kept = retention.retain(mind, f"Plot group {number} can be worked as planned.", "inference", "self", {"consequentiality": "Decides the work."},
                                turn=turn, grounds=[f"u-{number:016d}"])
        leaning.append(kept["reference"][1])
    work, rng = tasks.open_tasks(mind), random.Random(count)
    started = time.perf_counter()
    for number in range(count):
        own = number % 2 == 0
        made = work.suggest(f"{rng.choice(BASE['THINGS']).title()} check number {number} by {rng.choice(BASE['NAMES'])}.", ["abigail"] if own else ["speaker"],
                            f"Reason {number}.", f"Aim {number % 12}", f"Enough {number}.", [leaning[number // 2 % 20] if own else f"u-{number % memories:016d}"],
                            turn=turn, distinct_because="Another place.", **({"found": f"Seen {number}."} if own else {}))
        if made["status"] != "recorded":
            raise ValueError(made)
    found |= {"tasks": count, "suggest_ms_mean": round((time.perf_counter() - started) * 1000 / max(count, 1), 1),
              "tasks_megabytes": round((mind.home / "tasks" / "records.jsonl").stat().st_size / 1e6, 1)}
    found["prompt_ms"] = timed(lambda n: hear(mind, f"h{n}", f"Which plots near {40 + n} still need the pump mended this week?"))
    found["correct_and_follow_ms"], _ = once(lambda: (controls.correct(mind, f"u-{0:016d}", "It was wrong all along."), work.catch_up()))
    found["tasks_it_reached"] = sum(work.standing(task) == "to reconsider" for task in work.held["tasks"])
    mind.__dict__.pop("_tasks", None)
    found["open_tasks_cold_ms"], _ = once(lambda: tasks.open_tasks(mind))
    shown = view.View(mind)
    task = next(iter(tasks.open_tasks(mind).held["tasks"]))
    task = refs.of(mind, "task", task, service="jethro")
    found["noah"] = {"mind_ms": timed(lambda n: shown.understanding(), 5), "mind_about_ms": timed(lambda n: shown.understanding("the pump by plot 41"), 5),
                     "work_ms": timed(lambda n: shown.work(), 3), "one_task_ms": timed(lambda n: shown.look(task), 5),
                     "within_two_steps_ms": timed(lambda n: shown.around(task, 2, 80), 3), "work_kilobytes": round(len(json.dumps(shown.work())) / 1e3)}
    return found


if __name__ == "__main__":
    for pair in sys.argv[1:]:
        with tempfile.TemporaryDirectory(prefix="abigail-measure-") as scratch:
            print(json.dumps(measure(*map(int, pair.split(":")), Path(scratch) / "mind")), flush=True)
