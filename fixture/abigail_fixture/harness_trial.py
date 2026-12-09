"""One authorised Codex trial through the harness and quiet-work seams."""

import argparse
import json
import tempfile
from pathlib import Path

from abigail.harness import HarnessTurns
from abigail.quiet_worker import PendingWork, run_once
from abigail.reflection import material
from abigail.tirzah_pin import dependency_record, load_consumer

from . import corpus, scenarios
from .frontier import FrontierReasoner


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", required=True)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    model = FrontierReasoner(args.model, "medium")
    with tempfile.TemporaryDirectory() as directory:
        world = scenarios.build(load_consumer(), Path(directory) / "trial.json", x1="withheld")
        scenarios.seed(world, ["a1", "a2", "a3"])
        mind = world.mind()
        gateway = world.gateway(["a1", "a2", "a3", "x1"])
        adapter = HarnessTurns()
        report = adapter.run("fixture-turn", mind, gateway, model, corpus.PURPOSE)
        duplicate = adapter.run("fixture-turn", mind, gateway, model, corpus.PURPOSE)

        revision = str(mind.engine.revision(mind.principal, mind.scope))
        job = PendingWork("reassess-release", mind.scope, revision, "reconsideration")
        # The fixture simulates the host publication callback. Its invocation alone
        # does not imply durable publication or governed adoption.
        published = {}

        def publish(pending, proposal):
            if pending.expected_revision != str(mind.engine.revision(mind.principal, mind.scope)):
                return False
            published[pending.key] = proposal
            return True

        quiet = run_once(
            job, foreground_active=lambda: False,
            read_current=lambda _: material(mind, gateway, "Review remaining release uncertainty."),
            runner=model, publish_current=publish,
        )
        evidence = {
            "supplier": dependency_record(), "model": model.name, "calls": model.calls,
            "turn": report.data(), "duplicate_suppressed": duplicate is None,
            "quiet_status": quiet, "fixture_publication": published,
        }
    args.output.write_text(json.dumps(evidence, indent=2) + "\n")


if __name__ == "__main__":
    main()
