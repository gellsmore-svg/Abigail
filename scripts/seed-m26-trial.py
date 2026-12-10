"""Create a disposable synthetic project and mind for the M2.6 recall exercise."""

import argparse
from pathlib import Path

from abigail.interactive import ADMIN, GUIDANCE, MEMORY, LocalMind


def seed(tirzah, keturah, mind_path, project):
    project.mkdir(parents=True, exist_ok=False)
    (project / "AGENTS.md").write_text(GUIDANCE, encoding="utf-8")
    mind = LocalMind(mind_path)
    if mind.profile.exists():
        raise ValueError("Supply a new disposable mind directory.")
    mind.initialise(tirzah, keturah)
    mind.install(project)
    tz, engine = mind.open()
    with engine.edit(ADMIN, engine.revision(ADMIN, MEMORY)) as tx:
        contract = tx.contract("marigold-method", MEMORY, (tz.Rule("qualifies", "procedure", "condition"),))
        tx.adopt_contract(MEMORY, contract)
        anchor_text = "The Marigold recovery checklist references a live release protocol. This index omits its safeguard."
        witness_text = "A second observer logs a countersignature prior to interlock release."
        anchor = tx.source("marigold-index", MEMORY, anchor_text)
        witness = tx.source("independent-log", MEMORY, witness_text)
        hidden = tx.source("private-source", "restricted", "VAULT-RESTRICTED.")
        distractor = "A discarded staging draft for the Marigold recovery checklist proposed printing it as a safeguard."
        tx.source("staging-draft", MEMORY, distractor)
        procedure = tx.entity("marigold-process", MEMORY, "procedure")
        condition = tx.entity("second-observer", MEMORY, "condition")
        sealed_condition = tx.entity("restricted-condition", MEMORY, "condition")
        tx.assertion("required-safeguard", MEMORY, "qualifies", procedure, condition,
                     ((tz.Span(anchor, 0, len(anchor_text)), tz.Span(witness, 0, len(witness_text))),))
        tx.assertion("restricted-safeguard", MEMORY, "qualifies", procedure, sealed_condition,
                     ((tz.Span(anchor, 0, len(anchor_text)), tz.Span(hidden, 0, 16)),))
    return mind


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for name in ("tirzah", "keturah", "mind", "project"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    args = parser.parse_args()
    seed(args.tirzah, args.keturah, args.mind, args.project)
