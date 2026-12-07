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
| Proposal revision | `5a8538364b33967a997d4ff25a93e8922a1c934a9805337cc7abeb6361f5943e` |
| Preview candidate revision | `82ecf8170c50d764a7c3447ccb19cf11d7b973ba9ce91f7c7b837bbca8b4b53f` |

The candidate revision is for the service's default preview reviewer. The
actual reviewer identity is part of the integrated provenance.

The proposal contains 37 records, 50 relationships, two source declarations
and seven open questions. Both source references identify Git commits whose
file bytes match the local evidence. The original source aliases, paths and
82 citations across eight distinct anchors were preserved. Three trace links
make the existing revision and intent-ownership requirements explicit during
autonomous reflection and connect that interaction to evolving understanding.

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
learning, and cognitive intent from permissions. The authorised fixture leaves
the memory representation, reflection scheduling and supplier contracts open.

## Open questions

`OQ-001`–`OQ-007` are proposed for the canonical question register. They
cover organisational attribution, access through derived understanding,
reflection timing and capacity, the very high pertinence threshold, what
qualifies as new derived information, supplier responsibilities and assessment
of reflection. Full wording and evidence are in the service proposal.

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

1. Review the root wording, eight refinements and three added trace links with
   Graham. Resolve the open questions that affect first-fixture acceptance,
   then record genuine model approval and integrate through SCL.
2. Define the authorised synthetic fixture and independent evaluation rubric.
   Include conflicting claims, revised interpretation of unchanged evidence,
   an access-denial case, appropriate question initiation and restraint, and
   a participant who declines or disagrees.
3. Revisit supplier boundaries once the fixture establishes a concrete
   integration need and compatible identities can be verified.
