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
| Proposal revision | `ad31ac0e9404780cfdf71b945b6ca68faf2559781e360636be404e242d7371ec` |
| Preview candidate revision | `2c6754e8f0268cbd2f49243c878267e85101d4107f5011ab20fd0ee7978203d3` |

The candidate revision is for the service's default preview reviewer. The
actual reviewer identity is part of the integrated provenance.

The proposal contains 37 records, 73 relationships, five source declarations
and ten questions. Four are resolved within first-fixture bounds and six
remain open. The initial review added three links for autonomous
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

## First-fixture decisions and research

Graham accepted the following decisions for the local synthetic fixture.
The pending proposal records the questions as resolved and preserves the
affected requirement IDs in their `Blocks` fields for traceability.
[Owner decision](https://github.com/gellsmore-svg/Abigail/pull/1#issuecomment-7488788837)

| Question | Accepted first-fixture criterion |
| --- | --- |
| `OQ-001` | Attribute an organisational position using evidence of an expression and a declared basis. Preserve unresolved attribution when the basis is missing or contested. |
| `OQ-002` | Keep denied input outside cognition and compare denied- and absent-input runs within the same authorised synthetic scope. |
| `OQ-004` | Judge the value of resolving an enquiry and the case for asking this participant now independently, with positive and restraint cases. |
| `OQ-005` | Separate acquisition and integration from relational discovery over already assimilated facts, attributable correction and an unchanged repeat. Evaluate warrants, evidence and adoption separately. |

The relational-discovery run starts from recorded facts with the relation
absent. Abigail receives a general reflection purpose and an opportunity to
originate an enquiry. The independent evaluator keeps the target relation and
expected result. These distinctions are experimental controls. The model
adds no progress ontology or mandatory scoring mechanism.
[Fixture controls and rubric](CUV-REASONING-FIXTURE.md)

`OQ-003`, `OQ-006`, `OQ-007`, `OQ-008`, `OQ-009` and `OQ-010` remain
open. They cover reflection timing and capacity, supplier boundaries,
independent evidence for later realisations, possible Ellensúly handoff, CUV
identity and retention, and how to represent a contested or unknown locus of
disagreement. [SCL readiness tracking](https://github.com/gellsmore-svg/SCL/issues/78)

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

## Federation and PR readiness

Graham requires eventual consumer-owned federation. Read-only provider
checks identified proposed supplier Intents and existing scaffolds. Every
supplier inspected lacks an eligible model identity, an integrated active
Intent, or both. The first fixture uses local evidence.
[Federated contribution matrix](FEDERATED-CONTRIBUTIONS.md)

GitHub reported PR #1 mergeable and clean against `main` at `dae36f9`, and
a local merge-tree check agreed. The PR remains a draft. The proposal and
the exact review revision are still pending human SCL approval.

## Next steps

1. Review the exact proposal revision above and record genuine approval
   and integration through SCL.
2. After approval, use the agreed local fixture and independent rubric
   for the bounded executable learning experiment.
3. Stage consumer-owned federation links once eligible supplier
   identities and active Intent records can be verified.
