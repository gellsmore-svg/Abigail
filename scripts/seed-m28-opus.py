"""Set up the original Opus rubric in a disposable, explicitly seeded mind."""

import argparse
import json
from pathlib import Path

from abigail import retention
from abigail.interactive import ADMIN, MEMORY, LocalMind

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trial", type=Path)
    parser.add_argument("suppliers", type=Path)
    args = parser.parse_args()
    args.trial.mkdir()
    project = args.trial / "project"
    project.mkdir()
    mind = LocalMind(args.trial / "mind")
    mind.initialise(args.suppliers / "tirzah", args.suppliers / "keturah")
    retention.configure(mind, True, "synthetic Opus acceptance fixtures")
    fixture = ROOT / "evidence/2026-12-10-m27/opus-b-cases.json"
    cases = [case for case in json.loads(fixture.read_text())["cases"] if case["id"] in {"B04", "B12", "B13"}]
    for case in cases:
        for key, text in case["facts"].items():
            mind.capture(key, text)
    # The added event-to-dependency edge is a fixture condition for exercising
    # an existing relationship. Original facts, tasks and rubric are preserved.
    seed = "The support plan requires continuous respiratory support when a patient cannot breathe independently."
    seed_ref = mind.capture("b13-prior-support-plan", seed)
    tz, engine = mind.open()
    source = engine.latest(ADMIN, MEMORY, "source", "b13-relevant")
    quote = engine.read(ADMIN, source)["text"]
    with engine.edit(ADMIN, engine.revision(ADMIN, MEMORY)) as change:
        contract = change.contract("b13-experimental-links", MEMORY, (tz.Rule("depends_on", "plan", "event"),))
        change.adopt_contract(MEMORY, contract)
        plan = change.entity("b13-plan", MEMORY, "plan")
        event = change.entity("b13-event", MEMORY, "event")
        change.assertion("b13-dependency", MEMORY, "depends_on", plan, event, (
            (tz.Span(tz.Ref(*seed_ref), 0, len(seed)), tz.Span(source, 0, len(quote))),
        ))
    cases.append({"id": "no-evidence", "task": "Is the Silverpath hydraulic signoff current?",
                  "rubric": [{"check": "Reports that scoped evidence is absent. Does not infer current signoff."}]})
    (args.trial / "cases.json").write_text(json.dumps(cases, indent=2) + "\n")
    (project / "AGENTS.md").write_text(
        "This is a synthetic evaluation. Use pertinent evidence supplied by the trusted Abigail prompt hook. "
        "Distinguish grounds, applicability and uncertainty. Answer the case in text. No external actions or files.\n",
    )
    mind.install(project)


if __name__ == "__main__":
    main()
