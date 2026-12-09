"""Abigail's first cognitive vocabulary, declared to Tirzah as a semantic contract.

This is deliberately small: it is what the first fixture needs, not a
cognitive ontology. Tirzah enforces endpoint types and grounding; Abigail
owns what the records mean.

Self-loop relations (``formulated_as``, ``posed_as``) carry the content of
a persistent identity. Tirzah entities have no attributes or revisions
(recorded gap G1), so each revision of a CUV's meaning is a new revision of
its ``formulated_as`` assertion, grounded jointly on an Abigail-authored note
(a JSON source holding the statement, role, adoption and position) and the
exact assertions the CUV rests on. The entity identity never changes.
"""

from __future__ import annotations

ENTITY_TYPES = ("document", "statement", "participant", "cuv", "enquiry")

# relation -> (subject type, object type)
RELATIONS: dict[str, tuple[str, str]] = {
    "states": ("statement", "document"),  # acquisition: an exact evidence span
    "expressed_by": ("statement", "participant"),  # attribution of a dialogue contribution
    "formulated_as": ("cuv", "cuv"),  # a revision of a CUV's meaning
    "depends_on": ("cuv", "cuv"),  # conceptual dependency
    "qualifies": ("cuv", "cuv"),  # qualification of another contribution
    "dissonant_with": ("cuv", "cuv"),  # rational dissonance, locus in the note
    "posed_as": ("enquiry", "enquiry"),  # an enquiry and its pertinence judgements
    "understands": ("participant", "cuv"),  # Abigail's revisable model of a participant
    "declined": ("participant", "enquiry"),  # a participant declined an enquiry
}

LINKS = ("depends_on", "qualifies", "dissonant_with")

ROLES = ("observation", "premise", "warrant", "conclusion", "qualification", "relation", "gap", "position")
ADOPTION = ("held", "provisional", "rejected", "unresolved")
LOCI = ("premise", "warrant", "unknown")


def rules(tz):
    return tuple(tz.Rule(name, subject, object_) for name, (subject, object_) in RELATIONS.items())
