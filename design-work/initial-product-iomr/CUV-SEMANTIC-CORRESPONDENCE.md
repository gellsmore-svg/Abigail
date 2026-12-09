# CUV identity, system of record and semantic correspondence — open design questions

8 December 2026. Owner discussion, following SEMANTIC-RESOLUTION-CHANGE.md. This is an input to collaborative modelling and later SCL formalisation, not a settled ownership decision, a new runtime mandate or formal model approval.

## Owner direction

The owner identifies a likely substantial relationship between terms and words defined semantically in Mahalath and Conceptual Units of Value (CUVs). We need to establish the system of record for CUVs; Tirzah is the owner's tentative candidate, not a decision. The mapping is unlikely to be neat or tidy. Overlap and indistinction are themselves important information, because they can expose a lack of clarity. Preserve this rather than forcing a clean mapping.

## Working distinction for investigation (not owner-approved architecture)

- Abigail owns the cognitive purpose of a CUV, its derivation and contextual assessment of value, and the cognitive decision to propose a new or revised CUV. That does not necessarily make Abigail the authoritative persistence service.
- Tirzah is a candidate authoritative persistence service for CUV identity, exact revisions, evidence and contextual relationships. Its current public API already supports persistent typed entities and grounded relationships, but the first Abigail increment exposes gaps in typed attributes, scoped latest/list retrieval and attribution. Investigate how CUV-specific integrity/identity rules are owned and enforced, independently of storage layout. Tirzah should not be presumed to determine cognitive value.
- Mahalath governs differentiated semantic meaning identities, definitions, applicability contexts and their evolution. A surface expression (word, phrase or proposition) is a handle, not necessarily a meaning identity. A meaning is not automatically a CUV.
- Separate responsibility for cognitive decisions, semantic admission, authoritative record/revision, and physical storage. Even if Mahalath and Abigail ultimately use the same Tirzah engine, this must not silently merge their authorities, identities, access scopes or lifecycle rules.

## Semantic correspondence is evidence, not a tidy lookup

Investigate contextual, potentially many-to-many relationships between exact CUV revisions and exact Mahalath meaning/definition revisions. One CUV may integrate several meanings; one meaning may contribute to many CUVs; a CUV can have no sufficiently precise correspondence yet. Overlapping meanings or CUVs may be legitimate contextual variants, partial overlap, uncertain differentiation, or evidence of a gap. A relationship may concern a constituent of a CUV, its expression, a presupposition, or a whole conceptual contribution; do not equate these automatically.

Preserve provenance, context of applicability, grounds, uncertainty/disagreement, revision and authority for correspondence assertions. Treat ambiguity, unresolved candidate correspondences, partial overlap and indistinction as inspectable observations that can inform later enquiry, not errors to eliminate or grounds for automatic merging. Distinguish lack of evidence from evidence of indistinction and from a denial of access; do not disclose denied existence. Exact equivalence, if ever asserted, needs evidence within scope; similarity is not identity. Avoid mandatory numeric scores or threshold choices before semantic importance is investigated.

Semantic negotiation may reveal that existing meanings insufficiently distinguish a CUV, or that purportedly different CUVs might be expressing the same conceptual contribution. Either observation can motivate a candidate refinement, but neither entails automatic admission, identity merge, split or retirement. Retain historical interpretations and mapping revisions even when later understanding changes. CUV utility/pertinence and semantic correspondence are separate.

## Questions to formalise in the owning model's SCL question register

1. Which system has authority to allocate, revise, retrieve and retire the canonical CUV identity and content? Is Tirzah the system of record for CUVs, with Abigail governing their cognitive lifecycle, or is another arrangement justified? What is the minimum common identity/authority contract?
2. What constitutes sameness or material difference between CUVs, as distinct from sameness of terms, meanings, contextual use or recipient value? When should the same CUV gain a revision versus a distinct identity?
3. How should contextual semantic correspondence between CUVs and Mahalath meanings be represented and governed, including many-to-many relationships, constituent vs whole contribution, overlap, ambiguity, indistinction, and the absence of an adequate meaning? Which party is authorised to assert, challenge, accept or revise a mapping?
4. How should the system expose and use overlap or indistinction as potentially valuable evidence of semantic incompleteness, without forcing resolution, treating every overlap as a defect, conflating similarity with equivalence or triggering endless negotiation? Relate to the open semantic-importance question; no computational threshold agreed.
5. How should exact revisions, provenance, current/historical access, corrections and lifecycle changes propagate across independently owned records? Which contract gaps require a generic Tirzah extension versus product-level relationships? Which operation is needed by a real consumer rather than a speculative requirement?

Allocate identifiers through the SCL service; keep these questions local to their actual owning records/models, with qualified cross-model references when eligible. Do not make future optional integration a blocker for the existing first independent cognitive slice.

## Candidate learning exercise (for review, not a new build instruction)

Use existing synthetic release/verification concepts and/or the Mahalath 'field' fixture to show: a CUV composed from several meaning IDs; one meaning serving two genuinely different CUVs; differently worded equivalent candidate contributions; a pair with partial overlap or uncertain distinction; one no-adequate-meaning case; and revision of a meaning without silently changing an earlier CUV interpretation. Include evidence, conflicting grounds, access and historical controls. Compare a typed relation representation using the actual Tirzah v1 contract with alternative ownership arrangements. Do not hardcode conceptual identity conclusions into the model input or infer live cognition from a deterministic representation exercise.

## Coordination

Abigail owns the integration question; discuss with Mahalath (PR #29 / issue #28) and Tirzah (PR #88 / issue #90). Milcah may expose reasoning that depends on disputed distinctions, but does not become a CUV authority. Preserve the already approved isolated scope, semantic resolution direction and the still-open design of semantic importance. Return explicit options, consequences and evidence for the owner's decision rather than prematurely declaring a system of record.
