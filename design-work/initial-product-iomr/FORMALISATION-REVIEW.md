# Initial Abigail product IOMR review

## State and validation

The empty Abigail project and the pending candidate both validated with zero
findings using SCL `536abdd2a9bc4e43204615b1c3a22268dada039a` and experimental
`iomr-evolved` 2.1.0. The project uses model identity `abigail` and stores its
model under `knowledge`. Canonical records and the question register remain
empty until model integration.

| Item | Value |
| --- | --- |
| Proposal | [proposal-028ef4af4248ea7e0ab80439](../../.scl/proposals/proposal-028ef4af4248ea7e0ab80439.json) |
| State | `proposed`, awaiting human review |
| Current model revision | `368fe1d43b961799cad531c0979fbfdb01bcd9eb28ecb40865365ad3c71e8357` |
| Proposal revision | `edd2ac51500051473bd1d6494d220479afd658a1a51265c28f907aae9af3d14b` |
| Preview candidate revision | `170006890a696063ed70110963dd1d3cc22177974643e5547d9d739e10f0390c` |

The candidate revision is for the service's default preview reviewer. The
actual reviewer identity is part of the integrated provenance.

The proposal contains 37 records, 73 relationships, four source declarations
and ten open questions. The initial review added three links for autonomous
reflection. The PR review added 22 links that reuse existing requirements
across interactions. Three requirements were clarified, covering contextual
access, attribution and Abigail-initiated enquiries. Each declared source matches its Git revision.
[Review direction](REVIEW-DIRECTION.md)

## Traceability and semantic review

`intent-evolving-understanding` is covered through eight active refinements
and five distinct Outcomes. The recursive coverage report found no cycles,
uncovered leaves or untraced Outcomes. All 15 Requirements trace through a
Model and Outcome to the overarching Intent. The coverage result indicates
intent coverage readiness. The proposed interaction outcomes still require
behavioural evidence and human judgement.

| First-tranche outcome | Interaction | Intent coverage |
| --- | --- | --- |
| Inspectable understanding | Establish understanding | Meaning, intentionality, dissonance and visibility |
| Understanding evolves | Revisit understanding and reflect on evidence | Continuity |
| Provisional cognitive progress | Reflect on evidence | Autonomous understanding |
| Bounded understanding | Query authorised understanding | Scope, authority and visibility |
| Reciprocal reflection | Reflect together | Reciprocal understanding |

The owner-stated direction makes understanding itself, visibility and access,
and reciprocal development of understanding part of Abigail's purpose.
Abigail may originate subordinate cognitive intents within that purpose.
It assesses contextual pertinence independently and explores it with an
authorised participant. The owner set a very high bar for unsolicited
Abigail-originated questions and distinguished new observed information from
newly grounded relational understanding. The graph records the exact wording,
decomposition and fixture criteria as inferred. The preview preserves that
original basis and its evidence in provenance. [Design basis](design-basis.md)

The fixture criteria distinguish the participant's expressed perspective
from Abigail's interpretation, reflective opportunity from participant-reported
learning, and attribution from formal permissions. Organisational attribution
requires attributable evidence and a declared basis. Where that basis is
missing or contested the attribution remains unresolved.

The cross-cutting links apply access, evidence grounding, explicit dissonance
and contextual attribution across all five interactions. Chronology and
authority constraints also apply where an interaction changes cognitive state.
The acceptance criteria now check exclusion of denied sources during evidence
selection, question generation, inference and revision as well as retrieval.
The question criteria include a positive case and two distinct restraint cases.
One asks whether the answer would materially advance understanding. The other
asks whether this participant should be asked now, even if resolving the
enquiry is highly pertinent.

This trace covers the initial cross-document fixture. Dynamic ontology,
taxonomy and ever-present perspectives remain later realisations of the
wider product vision.

## Conceptual contributions and reasoning

The issue #2 follow-up amended eight existing records and added one trace link
to carry conceptual identity and revision into reciprocal reflection. The
overarching intent and all eight refinement links were rechecked. The changes
preserve persistent conceptual meaning across views, make the locus of a
reasoning disagreement explicit, and let Abigail sequence a discussion from
the participant's observed understanding. These are candidate product
behaviours. The design uses existing SCL epistemic distinctions and leaves the
runtime representation open.

The synthetic delivery and verification fixture covers shared premises with a
disputed warrant, a disputed decision premise, and uncertainty about what is
disputed. It also covers two uses of a persistent conceptual unit, a corrected
role-based assumption, a newly grounded relation over unchanged evidence,
earlier interpretation, enquiry restraint, and pre-cognition access denial.
The independent rubric lists expected observations and failure signals. The
executed checks in this tranche were proposal validation and trace checks.
[Fixture and evaluation rubric](CUV-REASONING-FIXTURE.md)

## Open questions

Four questions have stable requirement IDs in the current `Blocks` field.
The pinned SCL candidate stores these as text. Framework readiness reporting
is tracked in [SCL #78](https://github.com/gellsmore-svg/SCL/issues/78).

| Question | First-fixture acceptance decision |
| --- | --- |
| `OQ-001` | Evidence for organisational attribution and unresolved claims |
| `OQ-002` | Access before derivation and permitted explanations of limits |
| `OQ-004` | Qualitative criteria for both pertinence assessments |
| `OQ-005` | Warranted relational change, earlier interpretation and unresolved alternatives |

The first fixture can use on-demand reflection, a local authorised evidence
interface and an independent rubric while `OQ-003`, `OQ-006` and `OQ-007`
remain open. `OQ-008` records the separate Ellensúly investigation for
consequential dissonance, grounded balancing risks and explicit gaps. These questions are open with no first-fixture blockers. `OQ-009` asks which CUVs warrant
persistence and when identity continues through change. `OQ-010` asks how to
represent uncertain or competing accounts of the locus of disagreement. Both
remain open while the fixture tests bounded cases. Full wording and evidence
are in the service proposal.

## SCL limitations

- This candidate has no consumer project initialisation command. The
  configuration-only bootstrap used the pinned metamodel, empty canonical
  arrays, an empty question register and SCL's generated-document renderer.
  `validate_model` is the supported consumer check. The framework-oriented
  `validate --strict` requires a skills registry.
- `get_intent_coverage` and `get_trace` have no proposal selector. The review
  invoked both against the service-evaluated, in-memory candidate. The
  Markdown renderer included the full trace graph. The Mermaid intent view
  displays direct Outcomes only, so it shows the root alone despite verified
  descendant coverage.
- A pending proposal exposes its draft questions through proposal preview.
  The live question register and recorded chronology gain entries when an
  approved change is integrated.

The pinned SCL framework self-model uses 2.0.0 and has no `model_id`.
GitHub's current main trees for Tirzah, Mahalath, Deborah and Keturah
contained no `imk.json`, `metamodel.json` or `iomr-manifest.json` at
the inspected paths. Supplier model identities, intent IDs and compatibility
remain unverified. The first tranche uses local intent coverage.

## Next steps

1. Review the revised access, attribution and enquiry criteria with Graham
   and settle the four first-fixture acceptance questions. Record genuine
   model approval and integrate through SCL.
2. Review the fixture and independent rubric with Graham. Agree the base
   and expected control cases before using them to evaluate behaviour.
3. Revisit wider realisations and the Tirzah, Mahalath and Ellensúly boundaries
   when evidence establishes concrete integration needs and compatible model
   identities can be verified.
